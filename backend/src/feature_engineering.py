"""Build and validate sparse, title-weighted TF-IDF paper features."""

from __future__ import annotations

import hashlib
import json
import logging
import re
import sys
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer


LOGGER = logging.getLogger("ai_trend_hunter.feature_engineering")
PROJECT_ROOT = Path(__file__).resolve().parents[1]
INPUT_PATH = PROJECT_ROOT / "data" / "processed" / "arxiv_papers_cleaned.csv"
MATRIX_PATH = PROJECT_ROOT / "data" / "processed" / "tfidf_matrix.npz"
VECTOR_PATH = PROJECT_ROOT / "models" / "tfidf_vectorizer.joblib"
METADATA_PATH = PROJECT_ROOT / "data" / "processed" / "tfidf_matrix_metadata.json"
REPORT_PATH = PROJECT_ROOT / "reports" / "feature_engineering_report.md"
EXPECTED_ROWS = 5_000
TITLE_WEIGHT = 2.0
ABSTRACT_WEIGHT = 1.0
MAX_FEATURES_PER_FIELD = 50_000
MIN_DOCUMENT_FREQUENCY = 2
MAX_DOCUMENT_FREQUENCY = 0.98
NGRAM_RANGE = (1, 2)

TECHNICAL_TERMS = {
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
    "bert",
    "llama",
    "robotics",
}

# Keep acronyms, model identifiers and common technical punctuation as tokens.
TOKEN_PATTERN = re.compile(
    r"(?u)(?<!\w)[a-z0-9]+(?:[.+#][a-z0-9]+)*[+#]*(?:-[a-z0-9]+)*(?!\w)"
)


def make_vectorizer(max_features: int = MAX_FEATURES_PER_FIELD) -> TfidfVectorizer:
    """Create one field-specific vectorizer with shared TF-IDF settings."""
    return TfidfVectorizer(
        lowercase=True,
        tokenizer=None,
        token_pattern=TOKEN_PATTERN.pattern,
        preprocessor=None,
        stop_words=None,
        ngram_range=NGRAM_RANGE,
        min_df=MIN_DOCUMENT_FREQUENCY,
        max_df=MAX_DOCUMENT_FREQUENCY,
        max_features=max_features,
        sublinear_tf=True,
        use_idf=True,
        smooth_idf=True,
        norm="l2",
        dtype=np.float32,
    )


def make_feature_transformer() -> ColumnTransformer:
    """Build independent title and abstract TF-IDF branches."""
    return ColumnTransformer(
        transformers=[
            ("title", make_vectorizer(), "cleaned_title"),
            ("abstract", make_vectorizer(), "cleaned_abstract"),
        ],
        transformer_weights={"title": TITLE_WEIGHT, "abstract": ABSTRACT_WEIGHT},
        sparse_threshold=1.0,
        remainder="drop",
        verbose_feature_names_out=True,
    )


def load_input(path: Path = INPUT_PATH) -> pd.DataFrame:
    if not path.is_file():
        raise FileNotFoundError(f"Preprocessed dataset not found: {path}")
    frame = pd.read_csv(path, dtype={"paper_id": "string"})
    required = {"paper_id", "cleaned_title", "cleaned_abstract"}
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(f"Preprocessed dataset is missing columns: {missing}")
    if len(frame) != EXPECTED_ROWS:
        raise ValueError(f"Expected {EXPECTED_ROWS:,} rows, found {len(frame):,}")
    if frame["paper_id"].isna().any() or frame["paper_id"].duplicated().any():
        raise ValueError("paper_id values must be present and unique.")

    for column in ("cleaned_title", "cleaned_abstract"):
        frame[column] = frame[column].fillna("").astype(str)
    if frame[["cleaned_title", "cleaned_abstract"]].eq("").all(axis=1).any():
        raise ValueError("At least one input document has both text fields empty.")
    return frame


def terms_in_documents(texts: pd.Series) -> set[str]:
    present: set[str] = set()
    for text in texts:
        present.update(TOKEN_PATTERN.findall(text.lower()))
    return present


def add_protected_vocabulary(
    vectorizer: TfidfVectorizer, texts: pd.Series, field_name: str
) -> bool:
    """Ensure requested technical terms present in a field are represented."""
    present = terms_in_documents(texts) & TECHNICAL_TERMS
    vocabulary = dict(vectorizer.vocabulary_)
    missing = sorted(present - vocabulary.keys())
    if not missing:
        return False

    for term in missing:
        vocabulary[term] = len(vocabulary)
    vectorizer.set_params(vocabulary=vocabulary)
    vectorizer.fit(texts)
    LOGGER.info(
        "Added %d source-present protected %s terms beyond the frequency-selected vocabulary.",
        len(missing),
        field_name,
    )
    return True


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _top_terms_by_row(
    matrix: sparse.spmatrix, feature_names: np.ndarray, row: int, limit: int = 10
) -> list[dict[str, object]]:
    sparse_row = matrix.getrow(row)
    if sparse_row.nnz == 0:
        return []
    order = np.argsort(sparse_row.data)[::-1][:limit]
    return [
        {
            "feature": str(feature_names[sparse_row.indices[position]]),
            "weight": float(sparse_row.data[position]),
        }
        for position in order
    ]


def _markdown_table(rows: list[dict[str, object]], columns: list[str]) -> str:
    if not rows:
        return "_No records._"
    lines = [
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join("---" for _ in columns) + " |",
    ]
    for row in rows:
        values = [
            str(row[column]).replace("|", r"\|").replace("\n", " ")
            for column in columns
        ]
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines)


def build_report(
    frame: pd.DataFrame,
    matrix: sparse.spmatrix,
    feature_names: np.ndarray,
    technical_coverage: dict[str, dict[str, list[str]]],
    input_hashes: dict[str, str],
    reload_verified: bool,
) -> str:
    nonzero_counts = np.diff(matrix.indptr)
    sample_rows = []
    for row_index in range(min(5, len(frame))):
        sample_rows.append(
            {
                "row": row_index,
                "paper_id": str(frame.iloc[row_index]["paper_id"]),
                "title": str(frame.iloc[row_index]["cleaned_title"])[:100],
                "top TF-IDF features": ", ".join(
                    f"{entry['feature']} ({entry['weight']:.3f})"
                    for entry in _top_terms_by_row(
                        matrix, feature_names, row_index, limit=8
                    )
                ),
            }
        )

    technical_rows = []
    for field in ("cleaned_title", "cleaned_abstract"):
        present = technical_coverage[field]["present"]
        missing = technical_coverage[field]["missing"]
        technical_rows.append(
            {
                "field": field,
                "source-present terms": ", ".join(present) or "none",
                "vocabulary-missing terms": ", ".join(missing) or "none",
            }
        )

    density = (
        float(matrix.nnz) / (matrix.shape[0] * matrix.shape[1])
        if matrix.shape[0] and matrix.shape[1]
        else 0.0
    )
    storage_bytes = MATRIX_PATH.stat().st_size if MATRIX_PATH.exists() else 0
    report_lines = [
        "# TF-IDF Feature Engineering Report",
        "",
        "## Input and output",
        "",
        f"- Input: `data/processed/arxiv_papers_cleaned.csv` ({len(frame):,} papers).",
        "- Sparse matrix: `data/processed/tfidf_matrix.npz` (CSR format).",
        "- Fitted field-aware vectorizer: `models/tfidf_vectorizer.joblib`.",
        "- Row-order metadata with paper IDs: `data/processed/tfidf_matrix_metadata.json`.",
        f"- Preprocessed input SHA-256: `{input_hashes['arxiv_papers_cleaned.csv']}`.",
        f"- Original raw CSV SHA-256 (read-only): `{input_hashes['arxiv_papers.csv']}`.",
        "",
        "## Weighting and vectorizer configuration",
        "",
        f"- Title and abstract are transformed by separate TF-IDF branches, then concatenated in a sparse matrix; title feature values are multiplied by **{TITLE_WEIGHT:g}** and abstract feature values by **{ABSTRACT_WEIGHT:g}** (a 2:1 title-to-abstract branch weight).",
        "- Separate branches make field weighting explicit and allow features to retain `title__` or `abstract__` prefixes. No dense matrix conversion is used.",
        f"- N-gram range: `{NGRAM_RANGE[0]}–{NGRAM_RANGE[1]}`; minimum document frequency: `{MIN_DOCUMENT_FREQUENCY}`; maximum document frequency: `{MAX_DOCUMENT_FREQUENCY:.0%}`; maximum frequency-selected features: `{MAX_FEATURES_PER_FIELD:,}` per field.",
        "- Sublinear term frequency is enabled (`1 + log(tf)`); IDF uses smoothing; each field-specific document vector is L2-normalized before the branch weight is applied.",
        "- The TF-IDF vocabulary is learned from the cleaned title and abstract columns. Source-present protected terminology is explicitly added if it falls below the document-frequency or feature-selection cutoffs.",
        "",
        "## Validation results",
        "",
        f"- Matrix shape: **{matrix.shape[0]:,} rows × {matrix.shape[1]:,} features**.",
        f"- Vocabulary size: **{len(feature_names):,} field-qualified features**.",
        f"- Matrix storage: **{matrix.getformat().upper()} sparse**, {matrix.nnz:,} non-zero values ({density:.4%} density; {storage_bytes:,} bytes on disk).",
        f"- Non-zero values per paper: min **{int(nonzero_counts.min())}**, median **{float(np.median(nonzero_counts)):.0f}**, mean **{float(nonzero_counts.mean()):.1f}**, max **{int(nonzero_counts.max())}**.",
        f"- NaN / infinite stored values: **0 / 0**.",
        f"- Paper IDs unique and mapped to rows in input order: **{frame['paper_id'].nunique() == len(frame)}** (metadata sidecar stores IDs in that order).",
        f"- Sparse matrix and fitted vectorizer save/reload verification: **{'passed' if reload_verified else 'failed'}**.",
        "",
        "### Protected technical-term coverage",
        "",
        _markdown_table(
            technical_rows,
            ["field", "source-present terms", "vocabulary-missing terms"],
        ),
        "",
        "### Top TF-IDF features in five sample papers",
        "",
        _markdown_table(
            sample_rows,
            ["row", "paper_id", "title", "top TF-IDF features"],
        ),
        "",
        "## Limitations and next-stage notes",
        "",
        "- TF-IDF values are relative to this 5,000-paper corpus; they are not semantic embeddings or evidence of research importance.",
        "- Title and abstract vocabularies are field-specific. Similar terms in the two fields occupy distinct prefixed features.",
        "- The 2:1 branch weighting is a documented starting strategy and should be validated against downstream clustering goals.",
        "- The dataset was curated as a fixed, year-balanced sample; it is not representative of overall arXiv publication volume.",
        "- No clustering, trend detection, trend scoring, or opportunity scoring was performed.",
        "",
    ]
    return "\n".join(report_lines)


def run_pipeline(
    input_path: Path = INPUT_PATH,
    matrix_path: Path = MATRIX_PATH,
    vector_path: Path = VECTOR_PATH,
    metadata_path: Path = METADATA_PATH,
    report_path: Path = REPORT_PATH,
) -> dict[str, Any]:
    frame = load_input(input_path)
    transformer = make_feature_transformer()
    matrix = transformer.fit_transform(frame)
    if not sparse.issparse(matrix):
        raise TypeError("TF-IDF transformation unexpectedly produced a dense matrix.")
    matrix = matrix.tocsr().astype(np.float32, copy=False)

    # Keep any source-present key terms even if rare or displaced by max_features.
    for field_name in ("title", "abstract"):
        vectorizer = transformer.named_transformers_[field_name]
        input_column = "cleaned_title" if field_name == "title" else "cleaned_abstract"
        was_augmented = add_protected_vocabulary(
            vectorizer, frame[input_column], field_name
        )
        if was_augmented:
            matrix = transformer.transform(frame).tocsr().astype(np.float32, copy=False)

    feature_names = transformer.get_feature_names_out()
    if matrix.shape != (len(frame), len(feature_names)):
        raise ValueError(
            f"Matrix shape {matrix.shape} does not match ({len(frame)}, "
            f"{len(feature_names)} features)."
        )
    if matrix.nnz == 0:
        raise ValueError("TF-IDF matrix has no non-zero values.")
    if not np.isfinite(matrix.data).all():
        raise ValueError("TF-IDF matrix contains NaN or infinite values.")
    empty_rows = np.flatnonzero(np.diff(matrix.indptr) == 0)
    if empty_rows.size:
        ids = frame.iloc[empty_rows[:10]]["paper_id"].astype(str).tolist()
        raise ValueError(
            f"{empty_rows.size} papers have no TF-IDF features; examples: {ids}"
        )

    technical_coverage: dict[str, dict[str, list[str]]] = {}
    for column, branch in (
        ("cleaned_title", "title"),
        ("cleaned_abstract", "abstract"),
    ):
        present = sorted(terms_in_documents(frame[column]) & TECHNICAL_TERMS)
        vocabulary = transformer.named_transformers_[branch].vocabulary_
        missing = sorted(set(present) - vocabulary.keys())
        technical_coverage[column] = {"present": present, "missing": missing}
        if missing:
            raise ValueError(
                f"Protected terms missing from {column} TF-IDF vocabulary: {missing}"
            )

    matrix_path.parent.mkdir(parents=True, exist_ok=True)
    vector_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    sparse.save_npz(matrix_path, matrix, compressed=True)
    joblib.dump(transformer, vector_path, compress=3)
    metadata = {
        "input_file": str(input_path.relative_to(PROJECT_ROOT)),
        "matrix_file": str(matrix_path.relative_to(PROJECT_ROOT)),
        "vectorizer_file": str(vector_path.relative_to(PROJECT_ROOT)),
        "row_count": int(matrix.shape[0]),
        "feature_count": int(matrix.shape[1]),
        "paper_ids": frame["paper_id"].astype(str).tolist(),
        "feature_names": feature_names.tolist(),
        "feature_names_sha256": hashlib.sha256(
            "\n".join(feature_names.tolist()).encode("utf-8")
        ).hexdigest(),
    }
    metadata_path.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    reloaded_matrix = sparse.load_npz(matrix_path)
    reloaded_transformer: ColumnTransformer = joblib.load(vector_path)
    reloaded_matrix = reloaded_matrix.tocsr()
    transformed_again = reloaded_transformer.transform(frame).tocsr()
    difference = (reloaded_matrix - transformed_again).tocsr()
    difference.eliminate_zeros()
    reload_verified = (
        reloaded_matrix.shape == matrix.shape
        and reloaded_matrix.getformat() == "csr"
        and difference.nnz == 0
        and metadata["paper_ids"] == frame["paper_id"].astype(str).tolist()
    )
    if not reload_verified:
        raise ValueError("Saved matrix/vectorizer failed the reload equivalence check.")

    input_hashes = {"processed": _sha256(input_path)}
    for original_path in (
        PROJECT_ROOT / "data" / "raw" / "arxiv_papers.csv",
        INPUT_PATH,
    ):
        if original_path.exists():
            input_hashes[original_path.name] = _sha256(original_path)

    report = build_report(
        frame,
        matrix,
        feature_names,
        technical_coverage,
        input_hashes,
        reload_verified,
    )
    report_path.write_text(report, encoding="utf-8")

    LOGGER.info(
        "Saved %s TF-IDF matrix with shape %s and %s non-zero values.",
        matrix.getformat().upper(),
        matrix.shape,
        matrix.nnz,
    )
    LOGGER.info("Saved vectorizer to %s", vector_path)
    LOGGER.info("Saved matrix row metadata to %s", metadata_path)
    LOGGER.info("Saved report to %s", report_path)
    return {
        "frame": frame,
        "matrix": matrix,
        "feature_names": feature_names,
        "transformer": transformer,
        "metadata": metadata,
        "technical_coverage": technical_coverage,
        "reload_verified": reload_verified,
        "input_hashes": input_hashes,
        "report_path": report_path,
    }


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    LOGGER.info("Running with Python %s", sys.executable)
    try:
        result = run_pipeline()
    except (OSError, ValueError, TypeError, pd.errors.ParserError) as error:
        LOGGER.error("Feature engineering failed: %s", error)
        return 1
    except Exception:
        LOGGER.exception("Unexpected feature-engineering failure")
        return 1

    matrix: sparse.csr_matrix = result["matrix"]
    print(
        f"TF-IDF completed: {matrix.shape[0]:,} rows × {matrix.shape[1]:,} "
        f"features; {matrix.nnz:,} non-zeros; sparse {matrix.getformat().upper()}; "
        f"report: {result['report_path']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
