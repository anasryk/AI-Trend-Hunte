"""Identify cluster-derived research trends and research-opportunity signals."""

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


LOGGER = logging.getLogger("ai_trend_hunter.trend_analysis")
PROJECT_ROOT = Path(__file__).resolve().parents[1]
CLUSTERED_PATH = PROJECT_ROOT / "data" / "processed" / "clustered_papers.csv"
CLEANED_PATH = PROJECT_ROOT / "data" / "processed" / "arxiv_papers_cleaned.csv"
MODEL_PATH = PROJECT_ROOT / "models" / "research_cluster_model.joblib"
MATRIX_PATH = PROJECT_ROOT / "data" / "processed" / "tfidf_matrix.npz"
TREND_PATH = PROJECT_ROOT / "data" / "processed" / "trend_analysis.csv"
OPPORTUNITY_PATH = PROJECT_ROOT / "data" / "processed" / "opportunity_scores.csv"
REPORT_PATH = PROJECT_ROOT / "reports" / "trend_analysis_report.md"
FIGURES_PATH = PROJECT_ROOT / "reports" / "figures"
EXPECTED_PAPERS = 5_000
RANDOM_STATE = 42

# These are general academic words, not a manually specified topic catalogue.
GENERIC_LABEL_TERMS = {
    "approach",
    "based",
    "data",
    "framework",
    "learning",
    "method",
    "model",
    "models",
    "new",
    "paper",
    "proposed",
    "result",
    "results",
    "study",
    "task",
    "using",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_inputs() -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    for path in (CLUSTERED_PATH, CLEANED_PATH, MODEL_PATH, MATRIX_PATH):
        if not path.is_file():
            raise FileNotFoundError(f"Required trend-analysis input not found: {path}")

    clustered = pd.read_csv(CLUSTERED_PATH, dtype={"paper_id": "string"})
    cleaned = pd.read_csv(CLEANED_PATH, dtype={"paper_id": "string"})
    model_payload = joblib.load(MODEL_PATH)

    clustered_required = {
        "paper_id",
        "cluster_id",
        "cluster_name",
        "cluster_top_terms",
        "published",
        "title",
        "abstract",
        "cleaned_title",
        "cleaned_abstract",
    }
    cleaned_required = {
        "paper_id",
        "published",
        "title",
        "abstract",
        "cleaned_title",
        "cleaned_abstract",
    }
    missing_clustered = sorted(clustered_required - set(clustered.columns))
    missing_cleaned = sorted(cleaned_required - set(cleaned.columns))
    if missing_clustered or missing_cleaned:
        raise ValueError(
            "Input schema mismatch; "
            f"clustered missing={missing_clustered}, cleaned missing={missing_cleaned}"
        )
    if len(clustered) != EXPECTED_PAPERS or len(cleaned) != EXPECTED_PAPERS:
        raise ValueError(
            f"Expected {EXPECTED_PAPERS:,} records in each CSV; got "
            f"{len(clustered):,} clustered and {len(cleaned):,} cleaned."
        )
    if clustered["paper_id"].isna().any() or clustered["paper_id"].duplicated().any():
        raise ValueError("Clustered paper IDs must be present and unique.")
    if cleaned["paper_id"].isna().any() or cleaned["paper_id"].duplicated().any():
        raise ValueError("Cleaned paper IDs must be present and unique.")

    clustered_ids = clustered["paper_id"].astype(str).tolist()
    cleaned_ids = cleaned["paper_id"].astype(str).tolist()
    if clustered_ids != cleaned_ids:
        raise ValueError("Clustered and cleaned CSV paper IDs/order do not match.")

    if not isinstance(model_payload, dict) or "model" not in model_payload:
        raise ValueError("Saved research-cluster model has an unexpected structure.")
    expected_ids = model_payload.get("paper_ids")
    if expected_ids is not None and list(expected_ids) != clustered_ids:
        raise ValueError("Cluster-model paper IDs do not match the CSV row order.")
    n_clusters = int(model_payload.get("selected_k", 0))
    cluster_ids = set(clustered["cluster_id"].dropna().astype(int).unique())
    if not n_clusters or cluster_ids != set(range(n_clusters)):
        raise ValueError(
            f"Cluster labels {sorted(cluster_ids)} do not match model K={n_clusters}."
        )
    if clustered["cluster_id"].isna().any():
        raise ValueError("Clustered input contains missing cluster IDs.")
    matrix = sparse.load_npz(MATRIX_PATH).tocsr()
    if matrix.shape[0] != len(clustered):
        raise ValueError("TF-IDF row count does not match the clustered dataset.")
    predicted = model_payload["model"].predict(matrix)
    if not np.array_equal(
        np.asarray(predicted, dtype=int),
        clustered["cluster_id"].to_numpy(dtype=int),
    ):
        raise ValueError(
            "Saved clustering model predictions do not match clustered_papers.csv."
        )
    return clustered, cleaned, model_payload


def parse_feature_term(feature: object) -> str:
    """Drop the stored TF-IDF field prefix from a feature name."""
    term = str(feature)
    if "__" in term:
        term = term.split("__", maxsplit=1)[1]
    return term.strip().lower()


def derive_topic_names(
    model_payload: dict[str, Any], cluster_ids: list[int]
) -> dict[int, tuple[str, list[str]]]:
    """Name cluster-derived topics from the stored centroid terms."""
    details = {
        int(item["cluster_id"]): item
        for item in model_payload.get("cluster_details", [])
    }
    topics: dict[int, tuple[str, list[str]]] = {}
    for cluster_id in cluster_ids:
        detail = details.get(cluster_id)
        if detail is None:
            raise ValueError(f"Cluster {cluster_id} has no saved centroid details.")
        raw_terms = detail.get("top_terms", [])
        terms = [
            parse_feature_term(item.get("term", ""))
            for item in raw_terms
            if item.get("term")
        ]
        terms = list(dict.fromkeys(term for term in terms if term))

        labels: list[str] = []
        for term in terms:
            if " " not in term and term in GENERIC_LABEL_TERMS:
                continue
            if any(
                term == previous
                or term in previous.split()
                or previous in term.split()
                for previous in labels
            ):
                continue
            labels.append(term)
            if len(labels) == 2:
                break
        if not labels:
            labels = terms[:2]
        if not labels:
            labels = [str(detail.get("cluster_name", f"Cluster {cluster_id}"))]

        topics[cluster_id] = (
            " / ".join(labels),
            terms[:15],
        )
    return topics


def normalize_minmax(values: pd.Series) -> pd.Series:
    numeric = pd.to_numeric(values, errors="coerce").replace([np.inf, -np.inf], np.nan)
    if numeric.isna().all():
        return pd.Series(0.5, index=values.index, dtype=float)
    numeric = numeric.fillna(float(numeric.median()))
    low = float(numeric.min())
    high = float(numeric.max())
    if np.isclose(low, high):
        return pd.Series(0.5, index=values.index, dtype=float)
    return ((numeric - low) / (high - low)).clip(0.0, 1.0)


def contains_phrase(text: object, phrase: list[str]) -> bool:
    tokens = str(text).split()
    return any(
        tokens[index : index + len(phrase)] == phrase
        for index in range(max(0, len(tokens) - len(phrase) + 1))
    )


def calculate_trends(
    clustered: pd.DataFrame, model_payload: dict[str, Any]
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Aggregate cluster topics, yearly sample activity, and bounded scores."""
    data = clustered.copy()
    data["published_parsed"] = pd.to_datetime(
        data["published"], errors="coerce", utc=True
    )
    data["publication_year"] = data["published_parsed"].dt.year.astype("Int64")
    invalid_dates = int(data["published_parsed"].isna().sum())
    valid_years = sorted(
        int(year) for year in data["publication_year"].dropna().unique()
    )
    if len(valid_years) < 3:
        raise ValueError(
            f"At least three valid publication years are required, found {valid_years}."
        )

    # The latest observed year is treated as incomplete and displayed but never
    # used in growth or score calculations.
    incomplete_year = max(valid_years)
    complete_years = [year for year in valid_years if year < incomplete_year]
    if len(complete_years) < 3:
        raise ValueError(
            f"Need at least three complete years before {incomplete_year}; "
            f"found {complete_years}."
        )
    recent_years = complete_years[-2:]
    historical_years = complete_years[:-2]
    if not historical_years:
        raise ValueError("No historical baseline years available for comparison.")
    years = valid_years

    cluster_ids = sorted(data["cluster_id"].astype(int).unique().tolist())
    topics = derive_topic_names(model_payload, cluster_ids)
    yearly_totals = (
        data.dropna(subset=["publication_year"])
        .groupby("publication_year")
        .size()
        .to_dict()
    )
    topic_rows: list[dict[str, Any]] = []
    details_by_cluster = {
        int(item["cluster_id"]): item
        for item in model_payload.get("cluster_details", [])
    }

    for cluster_id in cluster_ids:
        subset = data[data["cluster_id"].astype(int).eq(cluster_id)]
        topic_name, keywords = topics[cluster_id]
        yearly_counts = {
            year: int(subset["publication_year"].eq(year).sum()) for year in years
        }
        historical_count = sum(yearly_counts[year] for year in historical_years)
        recent_count = sum(yearly_counts[year] for year in recent_years)
        incomplete_count = yearly_counts.get(incomplete_year, 0)
        dated_count = sum(yearly_counts.values())
        undated_count = int(len(subset) - dated_count)
        total_topic_count = int(len(subset))

        yearly_shares = {
            year: (
                yearly_counts[year] / int(yearly_totals[year])
                if yearly_totals.get(year, 0)
                else np.nan
            )
            for year in years
        }
        historical_shares = [
            yearly_shares[year]
            for year in historical_years
            if np.isfinite(yearly_shares[year])
        ]
        recent_shares = [
            yearly_shares[year]
            for year in recent_years
            if np.isfinite(yearly_shares[year])
        ]
        historical_share = (
            float(np.mean(historical_shares)) if historical_shares else 0.0
        )
        recent_share = float(np.mean(recent_shares)) if recent_shares else 0.0
        relative_growth = (
            100.0 * (recent_share / historical_share - 1.0)
            if historical_share > 0
            else np.nan
        )
        # A bounded log ratio is used for scoring so sparse/rare topics cannot
        # dominate due to a near-zero historical denominator.
        growth_log2 = (
            float(np.log2((recent_share + 1e-4) / (historical_share + 1e-4)))
            if historical_shares and recent_shares
            else 0.0
        )
        bounded_growth = float(np.clip(growth_log2, -2.0, 2.0))

        yoy: dict[int, float | None] = {}
        positive_changes: list[bool] = []
        valid_transitions = 0
        for previous_year, current_year in zip(
            complete_years[:-1], complete_years[1:], strict=True
        ):
            if current_year != previous_year + 1:
                yoy[current_year] = None
                continue
            previous = yearly_counts[previous_year]
            if yearly_totals.get(previous_year, 0) <= 0 or yearly_totals.get(
                current_year, 0
            ) <= 0 or previous <= 0:
                yoy[current_year] = None
                continue
            growth = 100.0 * (
                yearly_shares[current_year] / yearly_shares[previous_year] - 1.0
            )
            yoy[current_year] = float(growth)
            positive_changes.append(
                yearly_shares[current_year] > yearly_shares[previous_year]
            )
            valid_transitions += 1
        growth_consistency = (
            float(np.mean(positive_changes)) if positive_changes else 0.0
        )

        # Count papers matching extracted centroid terms in the recent window.
        recent_subset = subset[subset["publication_year"].isin(recent_years)]
        keyword_counts: dict[str, int] = {}
        for term in keywords:
            phrase = term.split()
            if not phrase:
                continue
            keyword_counts[term] = sum(
                contains_phrase(title, phrase) or contains_phrase(abstract, phrase)
                for title, abstract in zip(
                    recent_subset["cleaned_title"].fillna(""),
                    recent_subset["cleaned_abstract"].fillna(""),
                    strict=True,
                )
            )
        breadth_threshold = max(3, int(np.ceil(recent_count * 0.01)))
        recent_keyword_breadth = sum(
            count >= breadth_threshold for count in keyword_counts.values()
        )

        cluster_detail = details_by_cluster[cluster_id]
        topic_rows.append(
            {
                "cluster_id": cluster_id,
                "topic_name": topic_name,
                "representative_keywords": "; ".join(keywords),
                "yearly_paper_counts": json.dumps(
                    {str(year): yearly_counts[year] for year in years},
                    sort_keys=True,
                ),
                **{
                    (
                        f"papers_{year}_incomplete"
                        if year == incomplete_year
                        else f"papers_{year}"
                    ): yearly_counts[year]
                    for year in years
                },
                "historical_years": json.dumps(historical_years),
                "recent_complete_years": json.dumps(recent_years),
                "recent_paper_count": int(recent_count),
                "historical_paper_count": int(historical_count),
                "incomplete_year_paper_count": int(incomplete_count),
                "undated_paper_count": undated_count,
                "number_of_papers": total_topic_count,
                "dataset_frequency_percent": 100.0
                * total_topic_count
                / EXPECTED_PAPERS,
                "historical_average_yearly_sample_share": historical_share,
                "recent_average_yearly_sample_share": recent_share,
                "relative_growth_percent": (
                    float(relative_growth) if np.isfinite(relative_growth) else np.nan
                ),
                "bounded_growth_log2": bounded_growth,
                **{
                    f"yoy_growth_{year}_percent": yoy.get(year)
                    for year in complete_years[1:]
                },
                "growth_consistency": growth_consistency,
                "valid_growth_transitions": valid_transitions,
                "recent_keyword_breadth": int(recent_keyword_breadth),
                "recent_keyword_document_counts": json.dumps(
                    keyword_counts, sort_keys=True
                ),
                "cluster_original_name": str(cluster_detail.get("cluster_name", "")),
                "paper_ids": json.dumps(
                    subset["paper_id"].astype(str).tolist(), ensure_ascii=False
                ),
            }
        )

    topics_frame = pd.DataFrame(topic_rows)
    topics_frame["recent_activity_normalized"] = normalize_minmax(
        topics_frame["recent_paper_count"]
    )
    topics_frame["growth_normalized"] = normalize_minmax(
        topics_frame["bounded_growth_log2"]
    )
    topics_frame["consistency_normalized"] = normalize_minmax(
        topics_frame["growth_consistency"]
    )
    topics_frame["frequency_normalized"] = normalize_minmax(
        topics_frame["number_of_papers"] / EXPECTED_PAPERS
    )
    topics_frame["underexplored_normalized"] = normalize_minmax(
        1.0 - topics_frame["number_of_papers"] / EXPECTED_PAPERS
    )
    topics_frame["keyword_breadth_normalized"] = normalize_minmax(
        topics_frame["recent_keyword_breadth"]
    )

    topics_frame["emerging_topic_score"] = (
        30 * topics_frame["recent_activity_normalized"]
        + 30 * topics_frame["growth_normalized"]
        + 20 * topics_frame["consistency_normalized"]
        + 20 * topics_frame["frequency_normalized"]
    ).clip(0, 100)
    topics_frame["research_opportunity_score"] = (
        35 * (topics_frame["emerging_topic_score"] / 100)
        + 25 * topics_frame["underexplored_normalized"]
        + 20 * topics_frame["consistency_normalized"]
        + 20 * topics_frame["keyword_breadth_normalized"]
    ).clip(0, 100)

    score_columns = [
        "emerging_topic_score",
        "research_opportunity_score",
    ]
    if not np.isfinite(topics_frame[score_columns].to_numpy(dtype=float)).all():
        raise ValueError("Generated topic scores contain NaN or infinite values.")
    if not topics_frame[score_columns].apply(
        lambda column: column.between(0, 100).all()
    ).all():
        raise ValueError("Generated topic scores fall outside 0–100.")

    topics_frame["relative_growth_percent"] = topics_frame[
        "relative_growth_percent"
    ].replace([np.inf, -np.inf], np.nan)
    topics_frame["relative_growth_percent"] = topics_frame[
        "relative_growth_percent"
    ].round(2)
    for column in score_columns + [
        "historical_average_yearly_sample_share",
        "recent_average_yearly_sample_share",
        "growth_consistency",
        "recent_activity_normalized",
        "growth_normalized",
        "consistency_normalized",
        "frequency_normalized",
        "underexplored_normalized",
        "keyword_breadth_normalized",
    ]:
        topics_frame[column] = topics_frame[column].astype(float).round(4)

    # One row per source paper retains complete ID coverage and input ordering.
    topic_by_cluster = topics_frame.set_index("cluster_id")
    per_paper = data.copy()
    per_paper["cluster_id"] = per_paper["cluster_id"].astype(int)
    for column in topics_frame.columns:
        if column in {"cluster_id", "paper_ids"}:
            continue
        per_paper[column] = per_paper["cluster_id"].map(
            topic_by_cluster[column].to_dict()
        )
    per_paper["publication_year"] = per_paper["publication_year"].astype("Int64")

    validation = {
        "invalid_dates": invalid_dates,
        "valid_years": years,
        "complete_years": complete_years,
        "recent_years": recent_years,
        "historical_years": historical_years,
        "incomplete_year": incomplete_year,
        "yearly_totals": {str(year): int(yearly_totals.get(year, 0)) for year in years},
        "topic_counts_reconcile": int(topics_frame["number_of_papers"].sum())
        == len(data),
        "topic_year_counts_reconcile": int(
            topics_frame[
                [
                    (
                        f"papers_{year}_incomplete"
                        if year == incomplete_year
                        else f"papers_{year}"
                    )
                    for year in years
                ]
            ].to_numpy().sum()
        )
        + int(topics_frame["undated_paper_count"].sum())
        == len(data),
        "paper_ids_preserved": per_paper["paper_id"].astype(str).tolist()
        == data["paper_id"].astype(str).tolist(),
    }
    return topics_frame, per_paper, validation


def save_figures(topics: pd.DataFrame, years: list[int]) -> dict[str, Path]:
    FIGURES_PATH.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}

    growth_path = FIGURES_PATH / "trend_growth.png"
    selected = topics.sort_values("recent_paper_count", ascending=False).head(8)
    fig, ax = plt.subplots(figsize=(11, 6))
    for row in selected.itertuples(index=False):
        counts = json.loads(row.yearly_paper_counts)
        ax.plot(
            years,
            [counts.get(str(year), 0) for year in years],
            marker="o",
            linewidth=1.8,
            label=f"{row.topic_name} (C{row.cluster_id})",
        )
    if years:
        ax.axvspan(years[-1] - 0.5, years[-1] + 0.5, color="#f0ad4e", alpha=0.15)
    ax.set(
        title="Topic Activity in the Collected Sample",
        xlabel="Publication year",
        ylabel="Papers in sample",
    )
    ax.legend(loc="center left", bbox_to_anchor=(1, 0.5), fontsize=8)
    ax.text(
        0.01,
        0.98,
        f"{years[-1]} is incomplete; sample counts are not arXiv-wide totals.",
        transform=ax.transAxes,
        va="top",
        fontsize=8,
    )
    fig.tight_layout()
    fig.savefig(growth_path, bbox_inches="tight")
    plt.close(fig)
    paths["trend_growth"] = growth_path

    emerging_path = FIGURES_PATH / "emerging_topics.png"
    emerging = topics.sort_values("emerging_topic_score").tail(10)
    labels = [
        f"{row.topic_name} (C{row.cluster_id})"
        for row in emerging.itertuples(index=False)
    ]
    values = emerging["emerging_topic_score"].to_numpy()
    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.barh(labels, values, color="#4C9F70")
    ax.bar_label(bars, fmt="%.1f", padding=3)
    ax.set(
        title="Top Emerging Topic Scores",
        xlabel="Emerging Topic Score (0–100)",
        ylabel="Cluster-derived topic",
        xlim=(0, 105),
    )
    fig.tight_layout()
    fig.savefig(emerging_path, bbox_inches="tight")
    plt.close(fig)
    paths["emerging_topics"] = emerging_path

    opportunity_path = FIGURES_PATH / "opportunity_ranking.png"
    opportunities = topics.sort_values("research_opportunity_score").tail(10)
    labels = [
        f"{row.topic_name} (C{row.cluster_id})"
        for row in opportunities.itertuples(index=False)
    ]
    values = opportunities["research_opportunity_score"].to_numpy()
    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.barh(labels, values, color="#DD8452")
    ax.bar_label(bars, fmt="%.1f", padding=3)
    ax.set(
        title="Top Research-Based Opportunity Indicators",
        xlabel="Research Opportunity Score (0–100)",
        ylabel="Cluster-derived topic",
        xlim=(0, 105),
    )
    fig.tight_layout()
    fig.savefig(opportunity_path, bbox_inches="tight")
    plt.close(fig)
    paths["opportunity_ranking"] = opportunity_path
    return paths


def _markdown_table(rows: list[dict[str, object]], columns: list[str]) -> str:
    if not rows:
        return "_No results._"
    output = [
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join("---" for _ in columns) + " |",
    ]
    for row in rows:
        cells = [
            str(row[column]).replace("|", r"\|").replace("\n", " ")
            for column in columns
        ]
        output.append("| " + " | ".join(cells) + " |")
    return "\n".join(output)


def build_report(
    topics: pd.DataFrame, validation: dict[str, Any], figure_paths: dict[str, Path]
) -> str:
    top_emerging = topics.sort_values(
        ["emerging_topic_score", "recent_paper_count"],
        ascending=[False, False],
    ).head(10)
    top_opportunities = topics.sort_values(
        ["research_opportunity_score", "emerging_topic_score"],
        ascending=[False, False],
    ).head(10)

    def summary_rows(frame: pd.DataFrame) -> list[dict[str, object]]:
        return [
            {
                "topic": row.topic_name,
                "cluster": row.cluster_id,
                "score": f"{row.emerging_topic_score:.1f}",
                "opportunity": f"{row.research_opportunity_score:.1f}",
                "papers": row.number_of_papers,
                "recent " + "–".join(map(str, validation["recent_years"])):
                    row.recent_paper_count,
                "historical": row.historical_paper_count,
                "keywords": row.representative_keywords,
            }
            for row in frame.itertuples(index=False)
        ]

    annual_rows: list[dict[str, object]] = []
    for row in topics.itertuples(index=False):
        counts = json.loads(row.yearly_paper_counts)
        annual_rows.append(
            {
                "cluster": row.cluster_id,
                "topic": row.topic_name,
                **{str(year): counts.get(str(year), 0) for year in validation["valid_years"]},
                "undated": row.undated_paper_count,
            }
        )
    annual_columns = [
        "cluster",
        "topic",
        *[str(year) for year in validation["valid_years"]],
        "undated",
    ]

    score_components = [
        {
            "score": "Emerging Topic Score",
            "component": "Recent activity (complete "
            + "–".join(map(str, validation["recent_years"]))
            + " sample count)",
            "weight": "30%",
            "interpretation": "Higher recent sampled activity increases the score.",
        },
        {
            "score": "Emerging Topic Score",
            "component": "Bounded recent-vs-historical growth",
            "weight": "30%",
            "interpretation": "Log2 ratio of average annual sample shares; clipped to [-2, 2], then min-max normalized.",
        },
        {
            "score": "Emerging Topic Score",
            "component": "Growth consistency",
            "weight": "20%",
            "interpretation": "Share increases across valid consecutive complete-year transitions, excluding zero-baseline transitions.",
        },
        {
            "score": "Emerging Topic Score",
            "component": "Overall sample frequency",
            "weight": "20%",
            "interpretation": "Topic paper count divided by all 5,000 sampled papers.",
        },
        {
            "score": "Research Opportunity Score",
            "component": "Emerging Topic Score",
            "weight": "35%",
            "interpretation": "Carries forward the emergence signals above.",
        },
        {
            "score": "Research Opportunity Score",
            "component": "Inverse sample concentration",
            "weight": "25%",
            "interpretation": "Higher for topics with smaller shares of this sample; this is only an underexploration proxy.",
        },
        {
            "score": "Research Opportunity Score",
            "component": "Growth consistency",
            "weight": "20%",
            "interpretation": "Rewards sustained increases across observed complete-year transitions.",
        },
        {
            "score": "Research Opportunity Score",
            "component": "Recent representative-keyword breadth",
            "weight": "20%",
            "interpretation": "Number of cluster representative terms found in multiple recent complete-year papers.",
        },
    ]
    lines = [
        "# Research Trend Analysis and Opportunity Indicators",
        "",
        "## Scope and topic identification",
        "",
        f"- Records analyzed: **{EXPECTED_PAPERS:,}** clustered papers, one cluster-derived topic assignment per paper.",
        f"- Publication years found: **{', '.join(map(str, validation['valid_years']))}**; invalid/missing publication dates: **{validation['invalid_dates']:,}**.",
        f"- Topic groups are the saved K-Means clusters. Representative terms come from the fitted clustering model's TF-IDF centroid terms, with `title__`/`abstract__` field prefixes removed. Topic names are deterministic combinations of those observed terms; titles and abstracts remain the underlying paper evidence.",
        "- Technology names are not supplied as a hand-written topic catalogue. Term sets and topic labels are derived from the saved model's representative terms and the actual corpus.",
        f"- **Year {validation['incomplete_year']} is treated as incomplete** and shown for context only; it is excluded from historical/recent score calculations.",
        "",
        "## Sampling and temporal analysis",
        "",
        "The corpus contains a fixed quota of 1,000 papers per year selected from the earliest and latest submissions, not a representative sample of all arXiv publications. Annual counts below describe **activity within this collected sample only**. They do not measure total arXiv growth. Missing sampled records are not evidence that a topic declined.",
        "",
        f"- Historical baseline years: **{', '.join(map(str, validation['historical_years']))}**.",
        f"- Recent complete years: **{', '.join(map(str, validation['recent_years']))}**.",
        f"- Sample-wide valid-date counts: `{json.dumps(validation['yearly_totals'], sort_keys=True)}`.",
        "",
        _markdown_table(annual_rows, annual_columns),
        "",
        "### Growth metric definitions",
        "",
        "- Year-over-year growth compares each topic's share of that year's collected sample, rather than raw arXiv volume. It is undefined when the previous-year topic count is zero or dates/year denominators are unavailable.",
        "- Historical and recent activity are sums of topic papers across their respective complete-year windows. The relative growth metric compares the mean annual sample shares of those windows.",
        "- The scoring growth feature is `log2((recent_share + 0.0001) / (historical_share + 0.0001))`, clipped to [-2, 2]. The small smoothing term and clipping prevent zero baselines and extreme ratios from dominating.",
        "- Growth consistency is the fraction of valid consecutive complete-year transitions with increasing within-sample topic share. Zero-baseline transitions are omitted. No 2026 transition enters scoring.",
        "",
        "## Scoring formula",
        "",
        "For each component, values are min-max normalized across the identified cluster topics to [0, 1]. If all values are equal (or unavailable), the normalized value is 0.5. Final weighted sums are scaled to [0, 100].",
        "",
        _markdown_table(
            score_components,
            ["score", "component", "weight", "interpretation"],
        ),
        "",
        "The **Emerging Topic Score** is `100 × (0.30 × recent_activity + 0.30 × bounded_growth + 0.20 × growth_consistency + 0.20 × sample_frequency)`. The **Research Opportunity Score** is `100 × (0.35 × emerging_score/100 + 0.25 × inverse_sample_concentration + 0.20 × growth_consistency + 0.20 × recent_keyword_breadth)`. The opportunity score is a **research-based indicator only**, not commercial demand, guaranteed business potential, or evidence that a field is genuinely underexplored.",
        "",
        "### Top 10 emerging topics",
        "",
        _markdown_table(
            summary_rows(top_emerging),
            [
                "topic",
                "cluster",
                "score",
                "opportunity",
                "papers",
                "recent " + "–".join(map(str, validation["recent_years"])),
                "historical",
                "keywords",
            ],
        ),
        "",
        "### Top 10 research-based opportunities",
        "",
        _markdown_table(
            summary_rows(top_opportunities),
            [
                "topic",
                "cluster",
                "opportunity",
                "score",
                "papers",
                "recent " + "–".join(map(str, validation["recent_years"])),
                "historical",
                "keywords",
            ],
        ),
        "",
        "## Visualizations",
        "",
        f"- Sample activity by year: `reports/figures/{figure_paths['trend_growth'].name}`.",
        f"- Emerging Topic Scores: `reports/figures/{figure_paths['emerging_topics'].name}`.",
        f"- Research Opportunity Scores: `reports/figures/{figure_paths['opportunity_ranking'].name}`.",
        "",
        "## Validation",
        "",
        f"- One topic row per input paper and all paper IDs preserved in input order: **{validation['paper_ids_preserved']}**.",
        f"- Topic counts reconcile to {EXPECTED_PAPERS:,} papers: **{validation['topic_counts_reconcile']}**.",
        f"- Annual counts plus undated records reconcile to {EXPECTED_PAPERS:,}: **{validation['topic_year_counts_reconcile']}**.",
        f"- Invalid/missing publication dates: **{validation['invalid_dates']:,}**.",
        "- All score values are finite and constrained to [0, 100].",
        "- This pipeline uses fixed rules, saved cluster assignments, and deterministic normalization; it does not fit a new model or use an LLM.",
        "",
        "## Limitations and interpretation",
        "",
        "- The fixed 1,000-paper-per-year quota and earliest/latest-submission sampling create selection bias. Yearly topic counts and within-sample growth are descriptive of this sample, not the arXiv corpus.",
        "- The 2026 sample is incomplete; those counts are reported separately and excluded from scoring.",
        "- Cluster-derived topics inherit the limitations of K-Means and the prior TF-IDF representation. Broad or overlapping clusters can combine distinct research themes.",
        "- Min-max normalized scores are relative to the topics in this dataset and can change when the sample or candidate set changes. They are prioritization aids, not probabilities or significance tests.",
        "- Inverse sample concentration and keyword breadth are proxies only. They do not measure literature gaps, researcher competition, feasibility, funding, commercial demand, or societal value.",
        "- No trend is claimed based solely on a higher score. Review source papers and validate candidate areas with a more representative longitudinal corpus before making decisions.",
        "- No dashboard, clustering, or new paper collection is performed by this stage.",
        "",
    ]
    return "\n".join(lines)


def run_analysis() -> dict[str, Any]:
    input_hashes = {
        "clustered": sha256_file(CLUSTERED_PATH),
        "cleaned": sha256_file(CLEANED_PATH),
        "model": sha256_file(MODEL_PATH),
        "raw": sha256_file(PROJECT_ROOT / "data" / "raw" / "arxiv_papers.csv"),
        "tfidf": sha256_file(PROJECT_ROOT / "data" / "processed" / "tfidf_matrix.npz"),
    }
    clustered, cleaned, model_payload = load_inputs()
    model = model_payload["model"]
    if int(model.n_clusters) != int(model_payload["selected_k"]):
        raise ValueError("Saved cluster model and payload cluster count disagree.")

    topics, per_paper, validation = calculate_trends(clustered, model_payload)
    if not all(
        validation[key]
        for key in (
            "topic_counts_reconcile",
            "topic_year_counts_reconcile",
            "paper_ids_preserved",
        )
    ):
        raise ValueError(f"Trend analysis validation failed: {validation}")
    if per_paper["paper_id"].astype(str).tolist() != cleaned[
        "paper_id"
    ].astype(str).tolist():
        raise ValueError("Trend output paper IDs differ from cleaned input.")

    # Ensure no upstream assets were modified while analysis was running.
    for key, path in (
        ("clustered", CLUSTERED_PATH),
        ("cleaned", CLEANED_PATH),
        ("model", MODEL_PATH),
        ("raw", PROJECT_ROOT / "data" / "raw" / "arxiv_papers.csv"),
        ("tfidf", MATRIX_PATH),
    ):
        if sha256_file(path) != input_hashes[key]:
            raise ValueError(f"Trend analysis modified upstream input: {path}")

    FIGURES_PATH.mkdir(parents=True, exist_ok=True)
    TREND_PATH.parent.mkdir(parents=True, exist_ok=True)
    OPPORTUNITY_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    opportunity_columns = [
        "cluster_id",
        "topic_name",
        "representative_keywords",
        "number_of_papers",
        "dataset_frequency_percent",
        "recent_paper_count",
        "historical_paper_count",
        "incomplete_year_paper_count",
        "undated_paper_count",
        "historical_years",
        "recent_complete_years",
        "yearly_paper_counts",
        "relative_growth_percent",
        "bounded_growth_log2",
        "yoy_growth_2023_percent",
        "yoy_growth_2024_percent",
        "yoy_growth_2025_percent",
        "growth_consistency",
        "valid_growth_transitions",
        "recent_keyword_breadth",
        "recent_keyword_document_counts",
        "recent_activity_normalized",
        "growth_normalized",
        "consistency_normalized",
        "frequency_normalized",
        "underexplored_normalized",
        "keyword_breadth_normalized",
        "emerging_topic_score",
        "research_opportunity_score",
        "paper_ids",
    ]
    opportunity = topics[opportunity_columns].copy()
    opportunity = opportunity.sort_values(
        ["research_opportunity_score", "emerging_topic_score"],
        ascending=[False, False],
    )
    per_paper.to_csv(TREND_PATH, index=False, encoding="utf-8-sig")
    opportunity.to_csv(OPPORTUNITY_PATH, index=False, encoding="utf-8-sig")

    figure_paths = save_figures(topics, validation["valid_years"])
    report = build_report(topics, validation, figure_paths)
    REPORT_PATH.write_text(report, encoding="utf-8")
    LOGGER.info(
        "Analyzed %d papers into %d cluster-derived topics; invalid dates=%d.",
        len(per_paper),
        len(topics),
        validation["invalid_dates"],
    )
    LOGGER.info("Wrote %s", TREND_PATH)
    LOGGER.info("Wrote %s", OPPORTUNITY_PATH)
    LOGGER.info("Wrote %s", REPORT_PATH)
    return {
        "topics": topics,
        "per_paper": per_paper,
        "opportunity": opportunity,
        "validation": validation,
        "figure_paths": figure_paths,
        "report": report,
        "input_hashes": input_hashes,
    }


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    LOGGER.info("Running with Python %s", sys.executable)
    try:
        result = run_analysis()
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:
        LOGGER.error("Trend analysis failed: %s", error)
        return 1
    except Exception:
        LOGGER.exception("Unexpected trend-analysis failure")
        return 1

    print(
        f"Trend analysis completed: {len(result['per_paper']):,} papers, "
        f"{len(result['topics']):,} cluster-derived topics, "
        f"{result['validation']['invalid_dates']} invalid dates."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
