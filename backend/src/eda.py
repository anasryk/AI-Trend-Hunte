"""Exploratory analysis for the collected arXiv paper metadata."""

from __future__ import annotations

import logging
import re
from calendar import month_name
from collections import Counter
from pathlib import Path
from typing import Iterable

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
from wordcloud import WordCloud


LOGGER = logging.getLogger("ai_trend_hunter.eda")
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "data" / "raw" / "arxiv_papers.csv"
REPORT_PATH = PROJECT_ROOT / "reports" / "eda_report.md"
FIGURES_PATH = PROJECT_ROOT / "reports" / "figures"
EXPECTED_COLUMNS = (
    "paper_id",
    "title",
    "abstract",
    "published",
    "updated",
    "authors",
    "categories",
    "paper_url",
)
FOCUS_CATEGORIES = ("cs.AI", "cs.LG", "cs.CV", "cs.RO", "cs.CL", "cs.IR")
YEAR_MIN = 2022
YEAR_MAX = 2026

TOKEN_PATTERN = re.compile(r"(?u)\b[a-z0-9]+(?:[.+/#-][a-z0-9]+)*\b")
PAPER_ID_PATTERN = re.compile(
    r"^(?:\d{4}\.\d{4,5}|[A-Za-z.-]+/\d{7})(?:v\d+)?$"
)
STOPWORDS = set(ENGLISH_STOP_WORDS)
STOPWORDS.update(
    {
        "approach",
        "approaches",
        "based",
        "demonstrate",
        "different",
        "existing",
        "experiment",
        "experiments",
        "method",
        "methods",
        "novel",
        "paper",
        "performance",
        "present",
        "propose",
        "proposed",
        "result",
        "results",
        "show",
        "study",
        "task",
        "tasks",
        "use",
        "used",
        "using",
        "work",
    }
)
# Keep domain terms even if a future stopword-list update happens to include one.
STOPWORDS.difference_update(
    {
        "ai",
        "ml",
        "nlp",
        "llm",
        "llms",
        "gpt",
        "cnn",
        "rnn",
        "transformer",
        "transformers",
        "vision",
        "robotics",
        "retrieval",
        "learning",
        "neural",
        "deep",
        "machine",
        "language",
        "model",
        "models",
        "diffusion",
        "generative",
        "reinforcement",
    }
)

sns.set_theme(style="whitegrid", context="notebook", palette="deep")
plt.rcParams.update({"figure.dpi": 120, "savefig.dpi": 180, "axes.titleweight": "bold"})


def load_dataset(path: Path = DATA_PATH) -> pd.DataFrame:
    """Load source records without rewriting or normalizing their text."""
    if not path.is_file():
        raise FileNotFoundError(f"Dataset not found: {path}")

    frame = pd.read_csv(path, dtype={"paper_id": "string"})
    missing_columns = [column for column in EXPECTED_COLUMNS if column not in frame]
    if missing_columns:
        raise ValueError(f"Dataset is missing required columns: {missing_columns}")

    for column in ("title", "abstract", "authors", "categories", "paper_url"):
        frame[column] = frame[column].astype("string")
    frame["published_parsed"] = pd.to_datetime(
        frame["published"], errors="coerce", utc=True
    )
    frame["updated_parsed"] = pd.to_datetime(
        frame["updated"], errors="coerce", utc=True
    )
    frame["year"] = frame["published_parsed"].dt.year.astype("Int64")
    frame["month"] = frame["published_parsed"].dt.month.astype("Int64")
    return frame


def missing_value_table(frame: pd.DataFrame) -> pd.DataFrame:
    """Count both parsed nulls and whitespace-only values in source columns."""
    rows = []
    for column in EXPECTED_COLUMNS:
        values = frame[column]
        missing = values.isna() | values.astype("string").str.strip().eq("").fillna(True)
        count = int(missing.sum())
        rows.append(
            {
                "field": column,
                "missing": count,
                "percent": 100 * count / len(frame) if len(frame) else 0.0,
            }
        )
    return pd.DataFrame(rows)


def inspect_data_quality(frame: pd.DataFrame) -> dict[str, object]:
    """Compute record, date, and field-level quality checks."""
    missing = missing_value_table(frame)
    parsed_id = frame["paper_id"].fillna("").astype(str).str.strip()
    invalid_id = ~parsed_id.str.fullmatch(PAPER_ID_PATTERN)
    required_blank = pd.Series(False, index=frame.index)
    for column in ("paper_id", "title", "abstract", "published", "updated", "categories"):
        values = frame[column]
        required_blank |= values.isna() | values.astype("string").str.strip().eq("").fillna(True)

    invalid_published = int(frame["published_parsed"].isna().sum())
    invalid_updated = int(frame["updated_parsed"].isna().sum())
    out_of_range = frame["published_parsed"].notna() & ~frame["year"].between(
        YEAR_MIN, YEAR_MAX
    )
    malformed = (
        required_blank
        | invalid_id
        | frame["published_parsed"].isna()
        | frame["updated_parsed"].isna()
        | out_of_range
    )

    return {
        "missing": missing,
        "duplicate_rows": int(frame.duplicated(subset=list(EXPECTED_COLUMNS)).sum()),
        "duplicate_ids": int(frame["paper_id"].duplicated(keep=False).sum()),
        "invalid_ids": int(invalid_id.sum()),
        "invalid_published_dates": invalid_published,
        "invalid_updated_dates": invalid_updated,
        "out_of_range_dates": int(out_of_range.sum()),
        "malformed_records": int(malformed.sum()),
    }


def category_table(frame: pd.DataFrame) -> pd.DataFrame:
    """Explode semicolon-delimited category labels into paper/category rows."""
    categories = (
        frame[["paper_id", "year", "categories"]]
        .assign(category=lambda data: data["categories"].fillna("").str.split(";"))
        .explode("category")
    )
    categories["category"] = categories["category"].astype("string").str.strip()
    categories = categories[categories["category"].ne("")]
    return categories.drop_duplicates(["paper_id", "category"])


def tokenize(text: object) -> list[str]:
    """Tokenize text while retaining useful technical abbreviations and terms."""
    if not isinstance(text, str):
        return []
    return [
        token
        for token in TOKEN_PATTERN.findall(text.lower())
        if any(character.isalpha() for character in token)
        and token not in STOPWORDS
        and len(token) > 1
    ]


def token_documents(frame: pd.DataFrame) -> pd.Series:
    """Create analysis-only token lists from titles and abstracts."""
    combined = (
        frame["title"].fillna("").astype(str)
        + " "
        + frame["abstract"].fillna("").astype(str)
    )
    return combined.map(tokenize)


def count_ngrams(documents: Iterable[list[str]], size: int) -> Counter[tuple[str, ...]]:
    counts: Counter[tuple[str, ...]] = Counter()
    for tokens in documents:
        counts.update(zip(*(tokens[offset:] for offset in range(size))))
    return counts


def format_table(frame: pd.DataFrame, columns: list[str] | None = None) -> str:
    """Return a compact Markdown table with escaped pipe characters."""
    view = frame[columns] if columns else frame
    if view.empty:
        return "_No records available._"
    clean = view.copy()
    for column in clean.columns:
        clean[column] = clean[column].map(
            lambda value: str(value).replace("|", r"\|")
        )
    headers = [str(column) for column in clean.columns]
    lines = ["| " + " | ".join(headers) + " |"]
    lines.append("| " + " | ".join("---" for _ in headers) + " |")
    for values in clean.itertuples(index=False, name=None):
        lines.append("| " + " | ".join(str(value) for value in values) + " |")
    return "\n".join(lines)


def save_figure(fig: plt.Figure, filename: str) -> str:
    path = FIGURES_PATH / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return f"figures/{filename}"


def plot_yearly_counts(frame: pd.DataFrame) -> str:
    counts = frame["year"].dropna().astype(int).value_counts().reindex(
        range(YEAR_MIN, YEAR_MAX + 1), fill_value=0
    )
    fig, ax = plt.subplots(figsize=(8, 4.5))
    positions = counts.index.to_numpy()
    ax.bar(positions, counts.values, color="#4472C4")
    ax.set_xticks(positions, counts.index.astype(str))
    ax.set(title="Papers in the Dataset by Publication Year", xlabel="Publication year", ylabel="Papers")
    for index, value in enumerate(counts.values):
        ax.text(positions[index], value, f"{value:,}", ha="center", va="bottom")
    ax.text(
        0.99,
        0.98,
        "2026 is partial; the dataset is intentionally balanced by year.",
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=8,
        color="#555555",
    )
    return save_figure(fig, "yearly_publications.png")


def plot_category_distribution(categories: pd.DataFrame) -> str:
    counts = categories["category"].value_counts().head(15).sort_values()
    fig, ax = plt.subplots(figsize=(9, 6))
    counts.plot(kind="barh", ax=ax, color="#4C9F70")
    ax.set(title="Most Frequent Categories (Multi-label Paper Counts)", xlabel="Papers", ylabel="arXiv category")
    return save_figure(fig, "category_distribution.png")


def plot_category_by_year(categories: pd.DataFrame) -> str:
    top_categories = categories["category"].value_counts().head(12).index
    subset = categories[categories["category"].isin(top_categories)]
    matrix = pd.crosstab(subset["category"], subset["year"]).reindex(
        columns=range(YEAR_MIN, YEAR_MAX + 1), fill_value=0
    )
    matrix = matrix.loc[matrix.sum(axis=1).sort_values(ascending=False).index]
    fig, ax = plt.subplots(figsize=(9, 6))
    sns.heatmap(matrix, annot=True, fmt="g", cmap="Blues", linewidths=0.4, ax=ax)
    ax.set(title="Top Categories by Publication Year", xlabel="Publication year", ylabel="arXiv category")
    return save_figure(fig, "category_by_year.png")


def plot_monthly_counts(frame: pd.DataFrame) -> str:
    valid = frame.dropna(subset=["published_parsed"]).copy()
    monthly = (
        valid.set_index("published_parsed")
        .resample("MS")
        .size()
        .rename("papers")
        .reset_index()
    )
    fig, ax = plt.subplots(figsize=(11, 4.8))
    sns.lineplot(data=monthly, x="published_parsed", y="papers", marker="o", ax=ax, color="#4472C4")
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=6))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    ax.set(title="Monthly Publication Dates in the Collected Sample", xlabel="Publication month", ylabel="Papers")
    ax.tick_params(axis="x", rotation=45)
    ax.text(
        0.99,
        0.98,
        "Sample selection is not representative; 2026 is partial.",
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=8,
        color="#555555",
    )
    return save_figure(fig, "monthly_publications.png")


def plot_length_distribution(frame: pd.DataFrame, field: str, label: str, filename: str) -> str:
    lengths = frame[field].fillna("").astype(str).str.len()
    fig, ax = plt.subplots(figsize=(8, 4.5))
    sns.histplot(lengths, bins=40, kde=True, ax=ax, color="#8172B2")
    ax.set(title=f"{label} Length Distribution", xlabel=f"{label} length (characters)", ylabel="Papers")
    return save_figure(fig, filename)


def plot_frequency_chart(
    counts: Counter[tuple[str, ...]], size: int, filename: str, top_n: int = 20
) -> str:
    top = counts.most_common(top_n)
    labels = [" ".join(ngram) for ngram, _ in reversed(top)]
    values = [count for _, count in reversed(top)]
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.barh(labels, values, color="#DD8452")
    measure = {1: "Keywords", 2: "Bigrams", 3: "Trigrams"}[size]
    ax.set(
        title=f"Most Frequent Meaningful {measure}",
        xlabel="Occurrences",
        ylabel=measure.rstrip("s") if size == 1 else "N-gram",
    )
    return save_figure(fig, filename)


def plot_word_cloud(counts: Counter[str]) -> str:
    if not counts:
        raise ValueError("No meaningful tokens available for word cloud.")
    cloud = WordCloud(
        width=1400,
        height=800,
        background_color="white",
        colormap="viridis",
        collocations=False,
        max_words=150,
        random_state=42,
    ).generate_from_frequencies(dict(counts))
    fig, ax = plt.subplots(figsize=(12, 7))
    ax.imshow(cloud, interpolation="bilinear")
    ax.axis("off")
    ax.set_title("Frequent Meaningful Terms in Titles and Abstracts")
    return save_figure(fig, "word_cloud.png")


def build_text_analyses(
    frame: pd.DataFrame,
) -> tuple[pd.Series, Counter[str], Counter[tuple[str, ...]], Counter[tuple[str, ...]]]:
    documents = token_documents(frame)
    unigrams: Counter[str] = Counter()
    for tokens in documents:
        unigrams.update(tokens)
    bigrams = count_ngrams(documents, 2)
    trigrams = count_ngrams(documents, 3)
    return documents, unigrams, bigrams, trigrams


def category_keyword_table(
    frame: pd.DataFrame, categories: pd.DataFrame, documents: pd.Series
) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    available_categories = set(categories["category"])
    major_categories = [
        category for category in FOCUS_CATEGORIES if category in available_categories
    ]
    for category in major_categories:
        paper_ids = set(categories.loc[categories["category"].eq(category), "paper_id"])
        relevant = frame["paper_id"].isin(paper_ids)
        terms: Counter[str] = Counter()
        for tokens in documents.loc[relevant]:
            terms.update(tokens)
        rows.append(
            {
                "category": category,
                "sample papers": len(paper_ids),
                "common terms": ", ".join(term for term, _ in terms.most_common(8)),
            }
        )
    return pd.DataFrame(rows)


def keyword_year_table(frame: pd.DataFrame, documents: pd.Series) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for year in range(YEAR_MIN, YEAR_MAX + 1):
        terms: Counter[str] = Counter()
        for tokens in documents.loc[frame["year"].eq(year)]:
            terms.update(tokens)
        rows.append(
            {
                "year": year,
                "most frequent terms": ", ".join(term for term, _ in terms.most_common(8)),
            }
        )
    return pd.DataFrame(rows)


def candidate_keyword_changes(frame: pd.DataFrame, documents: pd.Series) -> pd.DataFrame:
    """Compare sampled-paper keyword prevalence from 2022 with 2025."""
    counts_by_year: dict[int, Counter[str]] = {}
    papers_by_year: dict[int, int] = {}
    for year in (2022, 2025):
        year_documents = documents.loc[frame["year"].eq(year)]
        counts: Counter[str] = Counter()
        for tokens in year_documents:
            counts.update(set(tokens))
        counts_by_year[year] = counts
        papers_by_year[year] = int(len(year_documents))

    if not papers_by_year[2022] or not papers_by_year[2025]:
        return pd.DataFrame(columns=["term", "2022 papers", "2025 papers", "change (pp)"])

    candidates = []
    for term in set(counts_by_year[2022]) | set(counts_by_year[2025]):
        first = counts_by_year[2022][term]
        last = counts_by_year[2025][term]
        if first < 5 or last < 10:
            continue
        first_rate = 100 * first / papers_by_year[2022]
        last_rate = 100 * last / papers_by_year[2025]
        candidates.append(
            {
                "term": term,
                "2022 papers": first,
                "2025 papers": last,
                "change (pp)": last_rate - first_rate,
            }
        )
    result = pd.DataFrame(candidates)
    if result.empty:
        return result
    return result.sort_values("change (pp)", ascending=False).head(12).round(
        {"change (pp)": 2}
    )


def generate_report(frame: pd.DataFrame) -> tuple[str, dict[str, object]]:
    """Generate figures and a findings report from the input records."""
    quality = inspect_data_quality(frame)
    categories = category_table(frame)
    documents, unigrams, bigrams, trigrams = build_text_analyses(frame)

    FIGURES_PATH.mkdir(parents=True, exist_ok=True)
    figures = {
        "Yearly publication count": plot_yearly_counts(frame),
        "Category distribution": plot_category_distribution(categories),
        "Category-by-year comparison": plot_category_by_year(categories),
        "Monthly publication pattern": plot_monthly_counts(frame),
        "Title length distribution": plot_length_distribution(
            frame, "title", "Title", "title_length_distribution.png"
        ),
        "Abstract length distribution": plot_length_distribution(
            frame, "abstract", "Abstract", "abstract_length_distribution.png"
        ),
        "Top keywords": plot_frequency_chart(
            Counter({(term,): count for term, count in unigrams.items()}),
            1,
            "top_keywords.png",
        ),
        "Top bigrams": plot_frequency_chart(bigrams, 2, "top_bigrams.png"),
        "Top trigrams": plot_frequency_chart(trigrams, 3, "top_trigrams.png"),
        "Word cloud": plot_word_cloud(unigrams),
    }

    years = frame["year"].dropna().astype(int).value_counts().reindex(
        range(YEAR_MIN, YEAR_MAX + 1), fill_value=0
    )
    category_counts = categories["category"].value_counts()
    top_category_table = (
        category_counts.head(15)
        .rename_axis("category")
        .reset_index(name="paper-category assignments")
    )
    author_counts: Counter[str] = Counter()
    for author_cell in frame["authors"].fillna("").astype(str):
        author_counts.update(
            author.strip() for author in author_cell.split(";") if author.strip()
        )
    author_table = pd.DataFrame(
        author_counts.most_common(10), columns=["author name", "paper count"]
    )

    title_lengths = frame["title"].fillna("").astype(str).str.len()
    abstract_lengths = frame["abstract"].fillna("").astype(str).str.len()
    length_stats = pd.DataFrame(
        [
            {
                "text field": "Title",
                "mean characters": round(float(title_lengths.mean()), 1),
                "median characters": int(np.median(title_lengths)),
                "90th percentile": int(np.percentile(title_lengths, 90)),
            },
            {
                "text field": "Abstract",
                "mean characters": round(float(abstract_lengths.mean()), 1),
                "median characters": int(np.median(abstract_lengths)),
                "90th percentile": int(np.percentile(abstract_lengths, 90)),
            },
        ]
    )

    valid_dates = frame["published_parsed"].dropna()
    date_range = (
        f"{valid_dates.min().date()} to {valid_dates.max().date()}"
        if not valid_dates.empty
        else "unavailable"
    )
    month_counts = frame.loc[frame["published_parsed"].notna(), "published_parsed"].dt.month.value_counts()
    peak_month = month_name[int(month_counts.idxmax())] if not month_counts.empty else "unavailable"
    missing_percent = quality["missing"]
    assert isinstance(missing_percent, pd.DataFrame)
    duplicate_id_count = int(frame["paper_id"].duplicated(keep=False).sum())
    duplicate_extra_count = int(frame["paper_id"].duplicated().sum())
    category_keyword = category_keyword_table(frame, categories, documents)
    year_keyword = keyword_year_table(frame, documents)
    changes = candidate_keyword_changes(frame, documents)

    summary = [
        "# Exploratory Data Analysis: arXiv Research Papers",
        "",
        "## Dataset overview",
        "",
        f"- **Source file:** `data/raw/arxiv_papers.csv` (read-only during this analysis).",
        f"- **Records and fields:** {len(frame):,} rows × {len(EXPECTED_COLUMNS)} source fields.",
        f"- **Publication date range:** {date_range}.",
        f"- **Parsed source dtypes:** {', '.join(f'`{name}`: {frame[name].dtype}' for name in EXPECTED_COLUMNS)}.",
        "- `paper_id` was loaded as text to preserve identifiers exactly; parsed date columns and analysis-only year/month columns were added in memory.",
        "- Sample records: "
        + "; ".join(
            f"`{row.paper_id}` — {str(row.title)[:100].replace('|', '/').replace(chr(10), ' ')}"
            for row in frame.loc[:, ["paper_id", "title"]].head(3).itertuples(index=False)
        )
        + ".",
        "",
        "## Data quality",
        "",
        f"- Exact duplicate rows across source fields: **{quality['duplicate_rows']:,}**.",
        f"- Duplicate paper IDs (records participating): **{duplicate_id_count:,}**; duplicate rows beyond the first ID occurrence: **{duplicate_extra_count:,}**.",
        f"- Invalid-format paper IDs: **{quality['invalid_ids']:,}**.",
        f"- Invalid `published` / `updated` timestamps: **{quality['invalid_published_dates']:,} / {quality['invalid_updated_dates']:,}**.",
        f"- Publication dates outside {YEAR_MIN}–{YEAR_MAX}: **{quality['out_of_range_dates']:,}**.",
        f"- Malformed records (missing required content, malformed ID, invalid date, or out-of-range year): **{quality['malformed_records']:,}**.",
        "",
        format_table(missing_percent.round({"percent": 2})),
        "",
        "## Research activity",
        "",
        "### Papers by publication year",
        "",
        format_table(years.rename_axis("year").reset_index(name="papers")),
        "",
        "The yearly counts describe this curated sample, not the full arXiv publication volume. The collector selected a fixed quota per year, and **2026 is incomplete** through the latest records in this dataset; neither yearly counts nor monthly totals should be interpreted as population growth.",
        "",
        "### Category activity",
        "",
        "Category counts are multi-label paper assignments: one paper may count in several categories, so category totals can exceed the dataset size.",
        "",
        format_table(top_category_table),
        "",
        "### Monthly publication pattern",
        "",
        f"The highest-count calendar month in the sampled records is **{peak_month}** (the sample design and incomplete 2026 limit seasonality inference).",
        "",
        "### Authors",
        "",
        format_table(author_table),
        "",
        "Author counts split the API's semicolon-delimited names and do not resolve homonyms, spelling variants, initials, or name changes; treat rankings as approximate.",
        "",
        "## Text analysis",
        "",
        "Title and abstract lengths below are character counts. Token analysis lowercases text, removes English stopwords plus common abstract boilerplate, and preserves domain vocabulary (for example AI/ML, neural, transformer, diffusion, and retrieval). The source titles and abstracts were not edited.",
        "",
        format_table(length_stats),
        "",
        "### Most frequent meaningful terms",
        "",
        format_table(
            pd.DataFrame(
                [
                    {"term": term, "occurrences": count}
                    for term, count in unigrams.most_common(20)
                ]
            )
        ),
        "",
        "### Most frequent bigrams",
        "",
        format_table(
            pd.DataFrame(
                [
                    {"bigram": " ".join(gram), "occurrences": count}
                    for gram, count in bigrams.most_common(15)
                ]
            )
        ),
        "",
        "### Most frequent trigrams",
        "",
        format_table(
            pd.DataFrame(
                [
                    {"trigram": " ".join(gram), "occurrences": count}
                    for gram, count in trigrams.most_common(15)
                ]
            )
        ),
        "",
        "## Category and keyword insights",
        "",
        "### Frequent terms within the six focus categories",
        "",
        format_table(category_keyword),
        "",
        "### Frequent terms by year",
        "",
        format_table(year_keyword),
        "",
        "### Terms with higher sample prevalence in 2025 than 2022",
        "",
        format_table(changes),
        "",
        "This exploratory comparison counts how many sampled papers contain each token (rather than raw repetitions); only terms occurring in at least 5 sampled 2022 papers and 10 sampled 2025 papers are shown. These are **candidates for later validation, not evidence that a technology is emerging**. Equal-sized yearly quotas help the descriptive comparison, but selection from the earliest and latest submissions within each year remains biased and 2026 is excluded because it is partial.",
        "",
        "## Visualizations",
        "",
    ]
    summary.extend(f"- {name}: [`reports/{path}`]({path})." for name, path in figures.items())
    summary.extend(
        [
            "",
            "## Limitations and possible data bias",
            "",
            "- The 5,000 records are a deliberately fixed, year-balanced sample, not a census or random sample of arXiv papers. The collector takes records from both ends of each year's submission-date ordering, which over-represents temporal extremes and omits much of the middle of each year.",
            "- Category membership is multi-label. Included entries may also carry categories outside the six target categories.",
            "- `cs.*` categories are arXiv subject classifications and do not capture every relevant paper from other disciplines or every AI-related paper.",
            "- 2026 contains only records available in this snapshot through the maximum observed publication date and is not a complete year.",
            "- Author strings are not disambiguated; keyword counts depend on tokenization, stopword selection, and the sampled titles/abstracts. Repeated terms do not establish novelty, quality, or research impact.",
            "- This report is descriptive only. No preprocessing corpus, TF-IDF, clustering, trend scoring, or inferential claims are produced.",
            "",
            "## Guidance for subsequent stages",
            "",
            "- Keep the original metadata and abstract text immutable; create any normalized text in derived columns or separate outputs.",
            "- Preserve paper IDs as strings and parse timestamps with explicit UTC handling.",
            "- Expand or stratify the sample before treating yearly rates or seasonal/category differences as representative of arXiv-wide activity.",
            "- Normalize author identities and validate candidate technical terms against context before trend analysis.",
            "",
        ]
    )

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(summary), encoding="utf-8")
    LOGGER.info("Wrote report to %s", REPORT_PATH)
    LOGGER.info("Generated %d figures in %s", len(figures), FIGURES_PATH)
    return "\n".join(summary), {
        "quality": quality,
        "missing": missing_percent,
        "years": years,
        "categories": category_counts,
        "unigrams": unigrams,
        "bigrams": bigrams,
        "trigrams": trigrams,
        "figures": figures,
        "report": REPORT_PATH,
    }


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        frame = load_dataset()
        if frame.empty:
            raise ValueError(f"Dataset contains no records: {DATA_PATH}")
        report, results = generate_report(frame)
    except (OSError, ValueError, pd.errors.ParserError) as error:
        LOGGER.error("EDA failed: %s", error)
        return 1
    except Exception:
        LOGGER.exception("Unexpected EDA failure")
        return 1

    print(
        f"EDA completed for {len(frame):,} records; "
        f"{len(results['figures'])} charts generated; report: {results['report']}"
    )
    print("\n".join(report.splitlines()[0:4]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
