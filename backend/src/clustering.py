"""Cluster arXiv papers from the existing sparse TF-IDF matrix."""

from __future__ import annotations

import hashlib
import json
import logging
import sys
from pathlib import Path
from typing import Any

import joblib
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.cluster import MiniBatchKMeans
from sklearn.metrics import silhouette_score
from sklearn.utils import check_random_state


LOGGER = logging.getLogger("ai_trend_hunter.clustering")
PROJECT_ROOT = Path(__file__).resolve().parents[1]
MATRIX_PATH = PROJECT_ROOT / "data" / "processed" / "tfidf_matrix.npz"
METADATA_PATH = PROJECT_ROOT / "data" / "processed" / "tfidf_matrix_metadata.json"
VECTORIZER_PATH = PROJECT_ROOT / "models" / "tfidf_vectorizer.joblib"
PAPERS_PATH = PROJECT_ROOT / "data" / "processed" / "arxiv_papers_cleaned.csv"
MODEL_PATH = PROJECT_ROOT / "models" / "research_cluster_model.joblib"
OUTPUT_PATH = PROJECT_ROOT / "data" / "processed" / "clustered_papers.csv"
REPORT_PATH = PROJECT_ROOT / "reports" / "clustering_report.md"
FIGURES_PATH = PROJECT_ROOT / "reports" / "figures"
K_VALUES = (5, 7, 8, 10, 12)
RANDOM_STATE = 42
SILHOUETTE_SAMPLE_SIZE = 600
TOP_TERMS = 15
REPRESENTATIVES_PER_CLUSTER = 3


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_inputs() -> tuple[sparse.csr_matrix, dict[str, Any], pd.DataFrame]:
    for path in (MATRIX_PATH, METADATA_PATH, VECTORIZER_PATH, PAPERS_PATH):
        if not path.is_file():
            raise FileNotFoundError(f"Required clustering input not found: {path}")

    matrix = sparse.load_npz(MATRIX_PATH)
    if not sparse.issparse(matrix):
        raise TypeError("The saved TF-IDF matrix is not sparse.")
    matrix = matrix.tocsr()
    metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
    papers = pd.read_csv(PAPERS_PATH, dtype={"paper_id": "string"})

    if matrix.shape[0] != 5_000 or len(papers) != 5_000:
        raise ValueError(
            f"Expected 5,000 matrix rows and papers; got {matrix.shape[0]} and {len(papers)}."
        )
    if matrix.shape[0] != metadata.get("row_count"):
        raise ValueError("Matrix row count does not match metadata.")
    if matrix.shape[1] != metadata.get("feature_count"):
        raise ValueError("Matrix feature count does not match metadata.")
    if papers["paper_id"].isna().any() or papers["paper_id"].duplicated().any():
        raise ValueError("Input paper IDs must be present and unique.")

    paper_ids = papers["paper_id"].astype(str).tolist()
    if metadata.get("paper_ids") != paper_ids:
        raise ValueError("Metadata paper IDs do not match the CSV row order.")
    if len(metadata.get("feature_names", [])) != matrix.shape[1]:
        raise ValueError("Feature-name count does not match matrix columns.")
    if not np.isfinite(matrix.data).all():
        raise ValueError("TF-IDF matrix contains non-finite values.")
    if np.any(np.diff(matrix.indptr) == 0):
        raise ValueError("TF-IDF matrix contains empty paper rows.")
    return matrix, metadata, papers


def make_model(cluster_count: int) -> MiniBatchKMeans:
    return MiniBatchKMeans(
        n_clusters=cluster_count,
        init="k-means++",
        n_init=3,
        max_iter=100,
        batch_size=512,
        max_no_improvement=10,
        reassignment_ratio=0.01,
        random_state=RANDOM_STATE,
        compute_labels=True,
        verbose=0,
    )


def evaluation_sample(matrix: sparse.csr_matrix) -> np.ndarray:
    random = check_random_state(RANDOM_STATE)
    size = min(SILHOUETTE_SAMPLE_SIZE, matrix.shape[0])
    return np.sort(random.choice(matrix.shape[0], size=size, replace=False))


def evaluate_cluster_counts(
    matrix: sparse.csr_matrix, sample_indices: np.ndarray
) -> tuple[dict[int, MiniBatchKMeans], list[dict[str, object]]]:
    models: dict[int, MiniBatchKMeans] = {}
    evaluations: list[dict[str, object]] = []
    sample_matrix = matrix[sample_indices]

    for cluster_count in K_VALUES:
        LOGGER.info("Fitting MiniBatchKMeans for K=%d", cluster_count)
        model = make_model(cluster_count)
        labels = model.fit_predict(matrix)
        sample_labels = labels[sample_indices]
        silhouette: float | None = None
        silhouette_error: str | None = None
        if np.unique(sample_labels).size >= 2:
            try:
                silhouette = float(
                    silhouette_score(
                        sample_matrix,
                        sample_labels,
                        metric="cosine",
                        sample_size=None,
                    )
                )
            except (ValueError, MemoryError) as error:
                silhouette_error = f"{type(error).__name__}: {error}"
                LOGGER.warning("Cosine silhouette unavailable for K=%d: %s", cluster_count, error)
        else:
            silhouette_error = "Evaluation sample contains fewer than two clusters."

        counts = np.bincount(labels, minlength=cluster_count)
        if np.any(counts == 0):
            raise ValueError(f"K={cluster_count} produced an empty cluster.")
        row: dict[str, object] = {
            "k": cluster_count,
            "inertia": float(model.inertia_),
            "silhouette_cosine_sample": silhouette,
            "silhouette_error": silhouette_error,
            "min_cluster_size": int(counts.min()),
            "max_cluster_size": int(counts.max()),
            "smallest_cluster_percent": 100.0 * float(counts.min()) / len(labels),
            "largest_cluster_percent": 100.0 * float(counts.max()) / len(labels),
            "cluster_sizes": counts.tolist(),
        }
        LOGGER.info(
            "K=%d inertia=%.3f cosine_silhouette=%s cluster_sizes=%s",
            cluster_count,
            model.inertia_,
            f"{silhouette:.4f}" if silhouette is not None else "unavailable",
            counts.tolist(),
        )
        models[cluster_count] = model
        evaluations.append(row)
    return models, evaluations


def choose_cluster_count(evaluations: list[dict[str, object]]) -> int:
    """Choose using sampled cosine silhouette, with a balance tie-breaker."""
    valid = [item for item in evaluations if item["silhouette_cosine_sample"] is not None]
    if not valid:
        raise ValueError("No candidate K produced a valid cosine silhouette score.")

    # Prefer the highest silhouette. Among candidates within 0.01, prefer the
    # one with the larger smallest cluster, then fewer clusters for parsimony.
    best_score = max(float(item["silhouette_cosine_sample"]) for item in valid)
    competitive = [
        item
        for item in valid
        if best_score - float(item["silhouette_cosine_sample"]) <= 0.01
    ]
    selected = max(
        competitive,
        key=lambda item: (
            int(item["min_cluster_size"]),
            -int(item["k"]),
        ),
    )
    return int(selected["k"])


def extract_cluster_details(
    model: MiniBatchKMeans,
    matrix: sparse.csr_matrix,
    papers: pd.DataFrame,
    feature_names: list[str],
) -> list[dict[str, Any]]:
    labels = model.labels_
    distances = model.transform(matrix)
    details: list[dict[str, Any]] = []

    for cluster_id in range(model.n_clusters):
        center = model.cluster_centers_[cluster_id]
        term_indices = np.argsort(center)[::-1]
        top_terms = [
            {"term": feature_names[index], "weight": float(center[index])}
            for index in term_indices
            if center[index] > 0
        ][:TOP_TERMS]

        indices = np.flatnonzero(labels == cluster_id)
        nearest = indices[np.argsort(distances[indices, cluster_id])][
            :REPRESENTATIVES_PER_CLUSTER
        ]
        representatives = [
            {
                "paper_id": str(papers.iloc[index]["paper_id"]),
                "title": str(papers.iloc[index].get("title", "")),
                "distance": float(distances[index, cluster_id]),
            }
            for index in nearest
        ]

        # Labels are deterministic keyword summaries, not inferred semantic claims.
        unigrams = []
        for item in top_terms:
            feature = str(item["term"])
            term = feature.split("__", maxsplit=1)[-1]
            if " " not in term and term not in unigrams:
                unigrams.append(term)
            if len(unigrams) == 2:
                break
        cluster_name = " / ".join(unigrams) if unigrams else f"Cluster {cluster_id}"
        details.append(
            {
                "cluster_id": cluster_id,
                "cluster_name": cluster_name,
                "paper_count": int(len(indices)),
                "percentage": 100.0 * len(indices) / len(labels),
                "top_terms": top_terms,
                "representative_papers": representatives,
            }
        )
    return details


def save_figures(details: list[dict[str, Any]]) -> tuple[Path, Path]:
    FIGURES_PATH.mkdir(parents=True, exist_ok=True)

    ordered = sorted(details, key=lambda item: item["paper_count"], reverse=True)
    fig, ax = plt.subplots(figsize=(10, max(4.5, 0.55 * len(ordered))))
    names = [f"{item['cluster_id']}: {item['cluster_name']}" for item in ordered]
    sizes = [item["paper_count"] for item in ordered]
    bars = ax.barh(names[::-1], sizes[::-1], color="#4472C4")
    ax.set(
        title="Research Papers by Cluster",
        xlabel="Papers",
        ylabel="Keyword-derived cluster label",
    )
    ax.bar_label(bars, padding=3, fmt="%d")
    fig.tight_layout()
    distribution_path = FIGURES_PATH / "cluster_distribution.png"
    fig.savefig(distribution_path, bbox_inches="tight")
    plt.close(fig)

    fig, axes = plt.subplots(
        nrows=len(details),
        ncols=1,
        figsize=(11, max(5.5, 2.8 * len(details))),
        squeeze=False,
    )
    for ax, item in zip(axes[:, 0], details, strict=True):
        terms = item["top_terms"][:10]
        labels = [str(term["term"]) for term in terms][::-1]
        weights = [float(term["weight"]) for term in terms][::-1]
        ax.barh(labels, weights, color="#55A868")
        ax.set_title(
            f"Cluster {item['cluster_id']}: {item['cluster_name']} "
            f"(n={item['paper_count']})",
            loc="left",
        )
        ax.set_xlabel("Centroid TF-IDF weight")
        ax.set_ylabel("Feature")
    fig.tight_layout()
    keywords_path = FIGURES_PATH / "cluster_keywords.png"
    fig.savefig(keywords_path, bbox_inches="tight")
    plt.close(fig)
    return distribution_path, keywords_path


def _markdown_table(rows: list[dict[str, object]], columns: list[str]) -> str:
    if not rows:
        return "_No results._"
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
    evaluations: list[dict[str, object]],
    selected_k: int,
    details: list[dict[str, Any]],
    sample_size: int,
    reload_verified: bool,
    input_hashes: dict[str, str],
) -> str:
    evaluation_rows = [
        {
            "K": item["k"],
            "inertia": f"{float(item['inertia']):,.2f}",
            "cosine silhouette (sample)": (
                f"{float(item['silhouette_cosine_sample']):.4f}"
                if item["silhouette_cosine_sample"] is not None
                else f"unavailable ({item['silhouette_error']})"
            ),
            "smallest cluster": item["min_cluster_size"],
            "largest cluster": item["max_cluster_size"],
        }
        for item in evaluations
    ]
    cluster_rows = [
        {
            "cluster": detail["cluster_id"],
            "name": detail["cluster_name"],
            "papers": detail["paper_count"],
            "percent": f"{detail['percentage']:.2f}%",
            "top 15 centroid terms": ", ".join(
                f"{term['term']} ({term['weight']:.3f})"
                for term in detail["top_terms"]
            ),
        }
        for detail in details
    ]

    lines = [
        "# Research Paper Clustering Report",
        "",
        "## Method and evaluation",
        "",
        "- Input: the existing sparse TF-IDF matrix; it was loaded as CSR and not regenerated.",
        "- Algorithm: Scikit-learn `MiniBatchKMeans` with k-means++ initialization, fixed random seed 42, batch size 512, and 3 initializations.",
        f"- Candidate cluster counts: {', '.join(map(str, K_VALUES))}.",
        f"- Cosine silhouette is computed on a deterministic, fixed sample of {sample_size:,} papers; it is a sample estimate, not the full-dataset score.",
        "- Inertia is reported for each fit. It is expected to decrease as K increases and is not directly comparable as a standalone quality score.",
        "",
        _markdown_table(
            evaluation_rows,
            [
                "K",
                "inertia",
                "cosine silhouette (sample)",
                "smallest cluster",
                "largest cluster",
            ],
        ),
        "",
        f"### Final K: {selected_k}",
        "",
        "The selected value maximizes sampled cosine silhouette, subject to a 0.01 score tolerance; within that tolerance, the candidate with the largest smallest cluster is preferred, then the smaller K. This balances sample separation with avoiding unnecessarily fragmented, tiny clusters. It is a transparent heuristic rather than proof of a uniquely correct topic count.",
        "",
        "## Final clusters",
        "",
        "Cluster names are deterministic keyword labels made from the first two unigram features among the highest-weight centroid terms. They are concise descriptors, not human- or LLM-invented topic claims.",
        "",
        _markdown_table(
            cluster_rows,
            ["cluster", "name", "papers", "percent", "top 15 centroid terms"],
        ),
        "",
        "### Representative papers nearest each centroid",
        "",
    ]
    for detail in details:
        lines.extend(
            [
                f"#### Cluster {detail['cluster_id']}: {detail['cluster_name']}",
                "",
            ]
        )
        lines.extend(
            f"- `{paper['paper_id']}` — {paper['title']} (distance {paper['distance']:.4f})"
            for paper in detail["representative_papers"]
        )
        lines.append("")

    lines.extend(
        [
            "## Validation",
            "",
            "- Every input paper receives exactly one integer cluster label.",
            "- Cluster labels have no missing values and all final clusters are non-empty.",
            "- Paper IDs and matrix row order are preserved in `data/processed/clustered_papers.csv`.",
            f"- Reloaded saved model reproduces all final assignments: **{reload_verified}**.",
            f"- Input matrix SHA-256: `{input_hashes['matrix']}`.",
            f"- Metadata SHA-256: `{input_hashes['metadata']}`.",
            f"- Raw dataset SHA-256 (unchanged): `{input_hashes['raw']}`.",
            f"- Preprocessed dataset SHA-256 (unchanged): `{input_hashes['preprocessed']}`.",
            "",
            "## Visualizations",
            "",
            "- Cluster counts and percentages: `reports/figures/cluster_distribution.png`.",
            "- Top centroid keywords by cluster: `reports/figures/cluster_keywords.png`.",
            "",
            "## Limitations",
            "",
            "- The source corpus is a fixed 5,000-paper sample with a quota per publication year, assembled from records at the start and end of each year's submission ordering. It is not a representative random sample of all arXiv papers.",
            "- 2026 is incomplete, so comparisons that use its papers should not be interpreted as full-year distributions.",
            "- K-means optimizes Euclidean within-cluster distances on weighted TF-IDF vectors. Cosine silhouette is only estimated on a sample and may vary with sample composition.",
            "- TF-IDF clusters describe lexical similarity. Top terms and nearest-centroid examples support interpretation but do not establish causal themes, novelty, importance, or emerging trends.",
            "- The selected K and keyword-derived names are exploratory. Validate stability and domain coherence before using clusters downstream.",
            "- No trend detection or opportunity scoring was performed.",
            "",
        ]
    )
    return "\n".join(lines)


def run_clustering() -> dict[str, Any]:
    input_hashes = {
        "matrix": _sha256(MATRIX_PATH),
        "metadata": _sha256(METADATA_PATH),
        "raw": _sha256(PROJECT_ROOT / "data" / "raw" / "arxiv_papers.csv"),
        "preprocessed": _sha256(PAPERS_PATH),
    }
    matrix, metadata, papers = load_inputs()
    sample_indices = evaluation_sample(matrix)
    models, evaluations = evaluate_cluster_counts(matrix, sample_indices)
    selected_k = choose_cluster_count(evaluations)
    final_model = models[selected_k]
    labels = final_model.labels_.astype(np.int32, copy=False)

    if len(labels) != len(papers) or np.any(labels < 0):
        raise ValueError("Final model did not assign every paper a valid cluster label.")
    cluster_sizes = np.bincount(labels, minlength=selected_k)
    if np.any(cluster_sizes == 0):
        raise ValueError("Final model produced an empty cluster.")

    feature_names = metadata["feature_names"]
    details = extract_cluster_details(final_model, matrix, papers, feature_names)
    output = papers.copy()
    output.insert(0, "matrix_row", np.arange(len(output), dtype=np.int32))
    output["cluster_id"] = labels
    name_by_id = {item["cluster_id"]: item["cluster_name"] for item in details}
    output["cluster_name"] = output["cluster_id"].map(name_by_id)
    top_terms_by_id = {
        item["cluster_id"]: "; ".join(
            str(term["term"]) for term in item["top_terms"]
        )
        for item in details
    }
    output["cluster_top_terms"] = output["cluster_id"].map(top_terms_by_id)

    if output["cluster_id"].isna().any() or output["cluster_name"].isna().any():
        raise ValueError("Some papers have missing cluster assignments or names.")
    if output["paper_id"].astype(str).tolist() != metadata["paper_ids"]:
        raise ValueError("Output paper IDs are not in the original matrix row order.")

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    FIGURES_PATH.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "model": final_model,
            "selected_k": selected_k,
            "random_state": RANDOM_STATE,
            "candidate_k": list(K_VALUES),
            "input_matrix_sha256": input_hashes["matrix"],
            "feature_names": feature_names,
            "paper_ids": metadata["paper_ids"],
            "cluster_details": details,
        },
        MODEL_PATH,
        compress=3,
    )
    output.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

    reloaded_payload = joblib.load(MODEL_PATH)
    reloaded_model: MiniBatchKMeans = reloaded_payload["model"]
    reloaded_labels = reloaded_model.predict(matrix)
    reload_verified = bool(np.array_equal(labels, reloaded_labels))
    if not reload_verified:
        raise ValueError("Reloaded model does not reproduce the saved assignments.")
    if _sha256(MATRIX_PATH) != input_hashes["matrix"]:
        raise ValueError("Clustering modified the source TF-IDF matrix.")
    for key, path in (
        ("metadata", METADATA_PATH),
        ("raw", PROJECT_ROOT / "data" / "raw" / "arxiv_papers.csv"),
        ("preprocessed", PAPERS_PATH),
    ):
        if _sha256(path) != input_hashes[key]:
            raise ValueError(f"Clustering modified an input file: {path}")

    distribution_path, keywords_path = save_figures(details)
    report = build_report(
        evaluations,
        selected_k,
        details,
        len(sample_indices),
        reload_verified,
        input_hashes,
    )
    REPORT_PATH.write_text(report, encoding="utf-8")

    LOGGER.info(
        "Selected K=%d; assigned %d papers to %d non-empty clusters.",
        selected_k,
        len(labels),
        selected_k,
    )
    LOGGER.info("Saved model: %s", MODEL_PATH)
    LOGGER.info("Saved assignments: %s", OUTPUT_PATH)
    LOGGER.info("Saved report: %s", REPORT_PATH)
    LOGGER.info("Saved figures: %s, %s", distribution_path, keywords_path)
    return {
        "model": final_model,
        "labels": labels,
        "selected_k": selected_k,
        "evaluations": evaluations,
        "details": details,
        "output": output,
        "reload_verified": reload_verified,
        "report": report,
        "input_hashes": input_hashes,
    }


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    LOGGER.info("Running with Python %s", sys.executable)
    try:
        result = run_clustering()
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:
        LOGGER.error("Clustering failed: %s", error)
        return 1
    except Exception:
        LOGGER.exception("Unexpected clustering failure")
        return 1

    print(
        f"Clustering completed: K={result['selected_k']}; "
        f"{len(result['labels']):,} papers assigned; "
        f"model reload reproducibility={result['reload_verified']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
