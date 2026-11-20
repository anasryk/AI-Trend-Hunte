"""Clean arXiv paper text while preserving the original source fields."""

from __future__ import annotations

import html
import json
import logging
import re
import sys
import unicodedata
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path

import nltk
import pandas as pd
from nltk.stem import WordNetLemmatizer
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS


LOGGER = logging.getLogger("ai_trend_hunter.preprocessing")
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = PROJECT_ROOT / "data" / "raw" / "arxiv_papers.csv"
OUTPUT_PATH = PROJECT_ROOT / "data" / "processed" / "arxiv_papers_cleaned.csv"
REPORT_PATH = PROJECT_ROOT / "reports" / "preprocessing_report.md"
EXPECTED_SOURCE_COLUMNS = (
    "paper_id",
    "title",
    "abstract",
    "published",
    "updated",
    "authors",
    "categories",
    "paper_url",
)

URL_PATTERN = re.compile(r"(?i)\b(?:https?://|www\.)[^\s<>]+")
LATEX_COMMAND_PATTERN = re.compile(r"\\[a-zA-Z]+")
TOKEN_PATTERN = re.compile(
    r"(?u)[a-z]+(?:\+\+|#)?(?:-[a-z0-9]+)*(?:[0-9]+[a-z]*)?"
    r"|[0-9]+(?:\.[0-9]+)*(?:[a-z]+)?"
)
ACADEMIC_STOPWORDS = {
    "abstract",
    "approach",
    "approaches",
    "demonstrate",
    "demonstrated",
    "experiment",
    "experiments",
    "method",
    "methods",
    "paper",
    "present",
    "presented",
    "propose",
    "proposed",
    "result",
    "results",
    "show",
    "shown",
    "study",
    "task",
    "tasks",
    "use",
    "used",
    "using",
    "work",
}
PROTECTED_TERMS = {
    "ai",
    "ml",
    "nlp",
    "llm",
    "llms",
    "gpt",
    "gpt-4",
    "cnn",
    "cnns",
    "rnn",
    "rnns",
    "yolo",
    "yolov8",
    "transformer",
    "transformers",
    "diffusion",
    "retrieval",
    "machine",
    "learning",
    "deep",
    "neural",
    "vision",
    "robotics",
    "reinforcement",
    "bert",
    "llama",
}
STOPWORDS = (set(ENGLISH_STOP_WORDS) | ACADEMIC_STOPWORDS) - PROTECTED_TERMS
EXCESSIVE_REMOVAL_THRESHOLD = 0.80
VOID_HTML_TAGS = {
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "param",
    "source",
    "track",
    "wbr",
}


class _VisibleTextParser(HTMLParser):
    """Extract visible text and omit script/style contents."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._ignored_tags: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {name.lower(): value or "" for name, value in attrs}
        style = attributes.get("style", "").replace(" ", "").lower()
        hidden = (
            "hidden" in attributes
            or attributes.get("aria-hidden", "").lower() == "true"
            or "display:none" in style
            or "visibility:hidden" in style
        )
        if tag.lower() in {"script", "style"} or (
            hidden and tag.lower() not in VOID_HTML_TAGS
        ):
            self._ignored_tags.append(tag.lower())

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if self._ignored_tags and self._ignored_tags[-1] == tag:
            self._ignored_tags.pop()

    def handle_data(self, data: str) -> None:
        if not self._ignored_tags:
            self.parts.append(data)


@dataclass(frozen=True)
class PreprocessedText:
    cleaned_text: str
    tokens: list[str]
    original_token_count: int
    stopword_fallback_used: bool
    lemmatization_fallback_used: bool


class TextPreprocessor:
    """Normalize, tokenize, filter, and optionally lemmatize paper text."""

    def __init__(self, use_wordnet: bool) -> None:
        self.use_wordnet = use_wordnet
        self.lemmatizer = WordNetLemmatizer() if use_wordnet else None

    @staticmethod
    def strip_html(text: str) -> str:
        decoded = html.unescape(text)
        parser = _VisibleTextParser()
        parser.feed(decoded)
        parser.close()
        return " ".join(parser.parts)

    @classmethod
    def normalize_for_tokenization(cls, text: str) -> str:
        text = unicodedata.normalize("NFKC", text)
        text = cls.strip_html(text)
        text = URL_PATTERN.sub(" ", text)
        text = LATEX_COMMAND_PATTERN.sub(" ", text)
        text = text.lower()
        return text

    @staticmethod
    def tokenize(text: str) -> list[str]:
        return TOKEN_PATTERN.findall(text)

    def _lemmatize(self, token: str) -> tuple[str, bool]:
        if not self.use_wordnet or self.lemmatizer is None or token in PROTECTED_TERMS:
            return token, not self.use_wordnet
        try:
            return self.lemmatizer.lemmatize(token), False
        except LookupError:
            return token, True

    def process(self, value: object) -> PreprocessedText:
        if value is None or pd.isna(value):
            return PreprocessedText("", [], 0, False, False)

        source_text = str(value)
        normalized = self.normalize_for_tokenization(source_text)
        source_tokens = self.tokenize(normalized)
        filtered_tokens = [token for token in source_tokens if token not in STOPWORDS]
        stopword_fallback = False

        # Do not erase a non-empty source field merely because every token is
        # classified as a stopword; retain its normalized tokens in that case.
        if source_text.strip() and not filtered_tokens:
            filtered_tokens = source_tokens
            stopword_fallback = True

        lemmatized: list[str] = []
        lemmatization_fallback = False
        for token in filtered_tokens:
            lemma, fallback = self._lemmatize(token)
            lemmatized.append(lemma)
            lemmatization_fallback |= fallback

        # Punctuation-only non-empty fields have no lexical tokens. Retain the
        # normalized visible text rather than fabricate a replacement token.
        cleaned_text = " ".join(lemmatized)
        if source_text.strip() and not cleaned_text:
            cleaned_text = normalized.strip()

        return PreprocessedText(
            cleaned_text=cleaned_text,
            tokens=lemmatized,
            original_token_count=len(source_tokens),
            stopword_fallback_used=stopword_fallback,
            lemmatization_fallback_used=lemmatization_fallback,
        )


def _wordnet_available() -> tuple[bool, str | None]:
    """Check WordNet and download it only if it is missing and reachable."""
    lemmatizer = WordNetLemmatizer()
    try:
        lemmatizer.lemmatize("papers")
        LOGGER.info("NLTK WordNet data is available.")
        return True, None
    except LookupError:
        LOGGER.warning("NLTK WordNet data is missing; attempting the official NLTK download.")

    try:
        downloaded = nltk.download(
            "wordnet",
            quiet=True,
            raise_on_error=True,
        )
        if downloaded:
            lemmatizer.lemmatize("papers")
            LOGGER.info("Downloaded NLTK WordNet data successfully.")
            return True, None
        issue = "NLTK downloader returned False without additional diagnostics."
    except (LookupError, OSError, ValueError) as error:
        issue = str(error)
    except Exception as error:
        issue = f"{type(error).__name__}: {error}"
    LOGGER.warning("Could not obtain NLTK WordNet data: %s", issue)
    return False, issue


def _safe_percent(numerator: int | float, denominator: int | float) -> float:
    return 100.0 * numerator / denominator if denominator else 0.0


def _markdown_table(rows: list[dict[str, object]], columns: list[str]) -> str:
    if not rows:
        return "_No records._"
    lines = [
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join("---" for _ in columns) + " |",
    ]
    for row in rows:
        values = [str(row[column]).replace("|", r"\|").replace("\n", " ") for column in columns]
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines)


def _length_stats(
    source: pd.Series, cleaned: pd.Series
) -> dict[str, int | float]:
    source_lengths = source.fillna("").astype(str).str.len()
    cleaned_lengths = cleaned.fillna("").astype(str).str.len()
    source_tokens = source.fillna("").astype(str).map(
        lambda value: len(TextPreprocessor.tokenize(TextPreprocessor.normalize_for_tokenization(value)))
    )
    cleaned_tokens = cleaned.fillna("").astype(str).map(
        lambda value: len(TextPreprocessor.tokenize(value))
    )
    source_chars = int(source_lengths.sum())
    cleaned_chars = int(cleaned_lengths.sum())
    source_token_total = int(source_tokens.sum())
    cleaned_token_total = int(cleaned_tokens.sum())
    return {
        "source_characters": source_chars,
        "cleaned_characters": cleaned_chars,
        "character_retention_percent": round(_safe_percent(cleaned_chars, source_chars), 2),
        "source_tokens": source_token_total,
        "cleaned_tokens": cleaned_token_total,
        "token_retention_percent": round(
            _safe_percent(cleaned_token_total, source_token_total), 2
        ),
        "source_median_chars": int(source_lengths.median()),
        "cleaned_median_chars": int(cleaned_lengths.median()),
    }


def _validate_frame(original: pd.DataFrame, processed: pd.DataFrame) -> dict[str, object]:
    original_columns = list(original.columns)
    missing_columns = [column for column in original_columns if column not in processed]
    duplicate_ids = int(processed["paper_id"].duplicated(keep=False).sum())
    ids_match = processed["paper_id"].fillna("").astype(str).tolist() == original[
        "paper_id"
    ].fillna("").astype(str).tolist()
    original_abstract = original["abstract"].fillna("").astype(str).str.strip()
    cleaned_abstract = processed["cleaned_abstract"].fillna("").astype(str).str.strip()
    empty_cleaned_abstracts = int(
        (original_abstract.ne("") & cleaned_abstract.eq("")).sum()
    )

    protected_values = {
        "ai",
        "ml",
        "nlp",
        "llm",
        "gpt",
        "cnn",
        "rnn",
        "yolo",
        "transformer",
        "diffusion",
        "retrieval",
    }
    all_tokens = {
        token
        for column in ("title_tokens", "abstract_tokens")
        for token_list in processed[column].map(json.loads)
        for token in token_list
    }
    source_protected_terms = {
        token
        for column in ("title", "abstract")
        for value in original[column].fillna("").astype(str)
        for token in TextPreprocessor.tokenize(
            TextPreprocessor.normalize_for_tokenization(value)
        )
        if token in protected_values
    }
    missing_protected_terms = sorted(source_protected_terms - all_tokens)

    return {
        "rows_match": len(original) == len(processed),
        "original_columns_preserved": not missing_columns,
        "missing_original_columns": missing_columns,
        "ids_unique": duplicate_ids == 0,
        "ids_match_in_order": ids_match,
        "duplicate_id_rows": duplicate_ids,
        "empty_cleaned_abstracts": empty_cleaned_abstracts,
        "missing_protected_terms": missing_protected_terms,
    }


def build_report(
    original: pd.DataFrame,
    processed: pd.DataFrame,
    title_results: list[PreprocessedText],
    abstract_results: list[PreprocessedText],
    wordnet_enabled: bool,
    wordnet_issue: str | None,
    validation: dict[str, object],
) -> str:
    title_stats = _length_stats(original["title"], processed["cleaned_title"])
    abstract_stats = _length_stats(original["abstract"], processed["cleaned_abstract"])
    retained_counts = []
    high_removal = []

    for row_index, (title_result, abstract_result) in enumerate(
        zip(title_results, abstract_results, strict=True)
    ):
        for field_name, source, result in (
            ("title", original.iloc[row_index]["title"], title_result),
            ("abstract", original.iloc[row_index]["abstract"], abstract_result),
        ):
            source_text = "" if pd.isna(source) else str(source)
            source_token_count = result.original_token_count
            output_token_count = len(result.tokens)
            if source_token_count:
                retained_counts.append(output_token_count / source_token_count)
                removed_ratio = 1 - output_token_count / source_token_count
                if removed_ratio > EXCESSIVE_REMOVAL_THRESHOLD:
                    high_removal.append(
                        {
                            "paper_id": str(original.iloc[row_index]["paper_id"]),
                            "field": field_name,
                            "removed_percent": round(100 * removed_ratio, 1),
                            "source_tokens": source_token_count,
                            "cleaned_tokens": output_token_count,
                            "source_excerpt": source_text[:180].replace("\n", " "),
                            "cleaned_excerpt": result.cleaned_text[:180],
                        }
                    )

    examples = []
    for row_index in range(min(5, len(original))):
        examples.append(
            {
                "paper_id": str(original.iloc[row_index]["paper_id"]),
                "title before": str(original.iloc[row_index]["title"])[:140],
                "title after": title_results[row_index].cleaned_text[:140],
                "abstract before": str(original.iloc[row_index]["abstract"])[:220],
                "abstract after": abstract_results[row_index].cleaned_text[:220],
                "abstract chars before": len(str(original.iloc[row_index]["abstract"])),
                "abstract chars after": len(abstract_results[row_index].cleaned_text),
            }
        )

    stopword_fallback_count = sum(
        item.stopword_fallback_used for item in title_results + abstract_results
    )
    lemmatization_fallback_count = sum(
        item.lemmatization_fallback_used for item in title_results + abstract_results
    )
    total_fields = len(title_results) + len(abstract_results)

    lines = [
        "# Text Preprocessing Report",
        "",
        "## Dataset and output",
        "",
        f"- Input: `data/raw/arxiv_papers.csv` ({len(original):,} source records).",
        "- Output: `data/processed/arxiv_papers_cleaned.csv`.",
        f"- Source columns retained in order: {', '.join(f'`{column}`' for column in original.columns)}.",
        "- Added columns: `cleaned_title`, `cleaned_abstract`, `title_tokens`, `abstract_tokens`.",
        "- Token columns are JSON arrays of normalized, stopword-filtered, lemmatized tokens; cleaned text columns are those tokens joined with spaces.",
        "",
        "## Methods",
        "",
        "- Text is normalized with Unicode NFKC and lowercase conversion; HTML entities and visible HTML text are decoded/extracted, script/style content and URL strings are removed, and LaTeX command names are dropped.",
        "- Tokenization retains alphanumeric technical tokens, numbers, acronyms and selected internal forms such as `C++`, `C#`, and hyphenated model names. Other punctuation is used as a separator.",
        "- English stopwords and common academic filler words are removed. A protected terminology set prevents the requested AI/ML/NLP/LLM/GPT/CNN/RNN/YOLO/transformer/diffusion/retrieval terms from being discarded or altered by lemmatization.",
        f"- WordNet lemmatization: **{'enabled' if wordnet_enabled else 'unavailable; safe identity fallback used'}**.",
        f"- WordNet availability detail: {wordnet_issue or 'WordNet corpus lookup succeeded.'}",
        f"- WordNet fallback occurred for {lemmatization_fallback_count:,} of {total_fields:,} text fields.",
        f"- Stopword-empty fallback retained original normalized tokens in {stopword_fallback_count:,} fields rather than producing an empty cleaned value.",
        "- Source text columns were copied through unchanged; all normalization is stored in separate derived columns.",
        "",
        "## Validation",
        "",
        f"- Exactly 5,000 rows preserved: **{validation['rows_match']}** ({len(processed):,} output rows).",
        f"- All paper IDs unique: **{validation['ids_unique']}** ({validation['duplicate_id_rows']:,} duplicate-ID rows).",
        f"- Paper IDs preserved in original order: **{validation['ids_match_in_order']}**.",
        f"- All original columns retained: **{validation['original_columns_preserved']}**.",
        f"- Empty cleaned abstracts with non-empty source: **{validation['empty_cleaned_abstracts']:,}**.",
        f"- Requested technical terms missing from produced tokens, when present in the normalized input vocabulary: **{', '.join(validation['missing_protected_terms']) if validation['missing_protected_terms'] else 'none'}**.",
        "",
        "### Text-length comparison",
        "",
        "| Field | Source characters | Cleaned characters | Character retention | Source tokens | Cleaned tokens | Token retention | Median source chars | Median cleaned chars |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for label, stats in (("Title", title_stats), ("Abstract", abstract_stats)):
        lines.append(
            f"| {label} | {stats['source_characters']:,} | {stats['cleaned_characters']:,} | "
            f"{stats['character_retention_percent']}% | {stats['source_tokens']:,} | "
            f"{stats['cleaned_tokens']:,} | {stats['token_retention_percent']}% | "
            f"{stats['source_median_chars']} | {stats['cleaned_median_chars']} |"
        )
    lines.extend(
        [
            "",
            "### Excessive-removal check",
            "",
            f"- Text fields with more than {EXCESSIVE_REMOVAL_THRESHOLD:.0%} of lexical tokens removed: **{len(high_removal):,}**.",
        ]
    )
    if high_removal:
        lines.append("")
        lines.append(
            _markdown_table(
                high_removal[:10],
                [
                    "paper_id",
                    "field",
                    "removed_percent",
                    "source_tokens",
                    "cleaned_tokens",
                    "source_excerpt",
                    "cleaned_excerpt",
                ],
            )
        )
    else:
        lines.append("- No field crossed the excessive-removal threshold.")

    lines.extend(["", "## Before/after examples", ""])
    for number, example in enumerate(examples, start=1):
        lines.extend(
            [
                f"### Example {number}: `{example['paper_id']}`",
                "",
                f"- **Title before:** {example['title before']}",
                f"- **Title after:** {example['title after']}",
                f"- **Abstract before ({example['abstract chars before']:,} characters):** {example['abstract before']}",
                f"- **Abstract after ({example['abstract chars after']:,} characters):** {example['abstract after']}",
                "",
            ]
        )

    lines.extend(
        [
            "## Limitations",
            "",
            "- WordNet is a general English lexical resource and may lemmatize domain-specific words imperfectly; explicitly protected technical terms are left intact.",
            "- The NLTK WordNet corpus may need a one-time network download. If unavailable, preprocessing continues with identity lemmatization and this report records the fallback.",
            "- Cleaning is intended for future text analysis, not human-readable abstract presentation. Original title and abstract fields remain available in the output.",
            "- Stopword removal and lemmatization can discard distinctions that matter for specialized tasks; the produced token arrays make the transformation auditable.",
            "",
        ]
    )
    return "\n".join(lines)


def preprocess_dataset(
    source_path: Path = SOURCE_PATH,
    output_path: Path = OUTPUT_PATH,
    report_path: Path = REPORT_PATH,
) -> dict[str, object]:
    if not source_path.is_file():
        raise FileNotFoundError(f"Source dataset not found: {source_path}")

    original = pd.read_csv(source_path, dtype={"paper_id": "string"})
    missing_columns = [
        column for column in EXPECTED_SOURCE_COLUMNS if column not in original.columns
    ]
    if missing_columns:
        raise ValueError(f"Source dataset is missing required columns: {missing_columns}")
    if len(original) != 5_000:
        raise ValueError(f"Expected 5,000 source records, found {len(original):,}")
    if original["paper_id"].isna().any() or original["paper_id"].duplicated().any():
        raise ValueError("Source paper IDs must be present and unique.")

    wordnet_enabled, wordnet_issue = _wordnet_available()
    preprocessor = TextPreprocessor(use_wordnet=wordnet_enabled)
    title_results = [preprocessor.process(value) for value in original["title"]]
    abstract_results = [preprocessor.process(value) for value in original["abstract"]]

    processed = original.copy()
    processed["cleaned_title"] = [item.cleaned_text for item in title_results]
    processed["cleaned_abstract"] = [item.cleaned_text for item in abstract_results]
    processed["title_tokens"] = [
        json.dumps(item.tokens, ensure_ascii=False) for item in title_results
    ]
    processed["abstract_tokens"] = [
        json.dumps(item.tokens, ensure_ascii=False) for item in abstract_results
    ]

    validation = _validate_frame(
        original,
        processed,
    )
    failed_checks = [
        name
        for name in ("rows_match", "original_columns_preserved", "ids_unique", "ids_match_in_order")
        if not validation[name]
    ]
    if validation["empty_cleaned_abstracts"]:
        failed_checks.append("empty_cleaned_abstracts")
    if validation["missing_protected_terms"]:
        failed_checks.append("missing_protected_terms")
    if failed_checks:
        raise ValueError(f"Preprocessing validation failed: {failed_checks}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    processed.to_csv(output_path, index=False, encoding="utf-8-sig")
    report = build_report(
        original,
        processed,
        title_results,
        abstract_results,
        wordnet_enabled,
        wordnet_issue,
        validation,
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report, encoding="utf-8")

    LOGGER.info("Processed %s records into %s", len(processed), output_path)
    LOGGER.info("Wrote preprocessing report to %s", report_path)
    return {
        "original": original,
        "processed": processed,
        "validation": validation,
        "wordnet_enabled": wordnet_enabled,
        "title_results": title_results,
        "abstract_results": abstract_results,
        "output_path": output_path,
        "report_path": report_path,
    }


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    LOGGER.info("Running with Python %s", sys.executable)
    try:
        result = preprocess_dataset()
    except (OSError, ValueError, pd.errors.ParserError) as error:
        LOGGER.error("Preprocessing failed: %s", error)
        return 1
    except Exception:
        LOGGER.exception("Unexpected preprocessing failure")
        return 1

    print(
        f"Preprocessing completed: {len(result['processed']):,} records; "
        f"WordNet lemmatization {'enabled' if result['wordnet_enabled'] else 'fallback'}; "
        f"output: {result['output_path']}; report: {result['report_path']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
