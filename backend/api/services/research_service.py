"""Cached access to the completed AI Trend Hunter artifacts."""

from __future__ import annotations

import json
import logging
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from fastapi import Request

from api.core.config import BACKEND_VERSION, Settings

LOGGER = logging.getLogger("ai_trend_hunter.api")

LIMITATIONS = [
    "The dataset is a fixed quota sample selected from early and late submissions, not a representative sample of all arXiv publications.",
    "Annual activity and growth describe the collected sample only; they do not measure total arXiv publication growth.",
    "The 2026 records are incomplete and excluded from complete-year score comparisons.",
    "Cluster labels are exploratory TF-IDF/MiniBatchKMeans groups; quality is limited and clusters may be broad or overlapping.",
    "Emerging Topic and Research Opportunity scores are relative research indicators, not commercial demand, probabilities, or guarantees.",
]
OPPORTUNITY_INTERPRETATION = (
    "The Research Opportunity Score is a relative, research-based prioritization "
    "indicator derived from this sample. It is not commercial demand, business "
    "potential, a probability, or proof that a field is underexplored."
)


class ArtifactError(RuntimeError):
    """Raised when required saved project artifacts cannot be used."""


class ResearchService:
    """Load project data once and serve read-only research queries."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._papers: pd.DataFrame | None = None
        self._opportunities: pd.DataFrame | None = None
        self._vectorizer: Any | None = None
        self._cluster_model: Any | None = None

    @property
    def required_artifact_status(self) -> dict[str, bool]:
        return {
            name: path.is_file()
            for name, path in self.settings.artifact_paths.items()
        }

    def _load(self) -> None:
        if self._papers is not None:
            return
        artifact_status = self.required_artifact_status
        missing = [name for name, exists in artifact_status.items() if not exists]
        if missing:
            paths = self.settings.artifact_paths
            details = ", ".join(f"{name}: {paths[name]}" for name in missing)
            raise ArtifactError(f"Required artifacts are missing ({details}).")

        paths = self.settings.artifact_paths
        try:
            raw = pd.read_csv(paths["raw_dataset"], dtype={"paper_id": "string"})
            cleaned = pd.read_csv(
                paths["cleaned_dataset"], dtype={"paper_id": "string"}
            )
            papers = pd.read_csv(
                paths["clustered_papers"], dtype={"paper_id": "string"}
            )
            trends = pd.read_csv(
                paths["trend_analysis"], dtype={"paper_id": "string"}
            )
            opportunities = pd.read_csv(paths["opportunity_scores"])
            vectorizer = joblib.load(paths["tfidf_vectorizer"])
            model_payload = joblib.load(paths["cluster_model"])

            required_paper_columns = {
                "paper_id",
                "title",
                "abstract",
                "published",
                "authors",
                "categories",
                "paper_url",
                "cluster_id",
                "cluster_name",
            }
            missing_columns = required_paper_columns - set(papers.columns)
            if missing_columns:
                raise ArtifactError(
                    f"Clustered papers are missing columns: {sorted(missing_columns)}."
                )
            for name, frame in (
                ("raw dataset", raw),
                ("cleaned dataset", cleaned),
                ("clustered papers", papers),
                ("trend analysis", trends),
            ):
                if "paper_id" not in frame.columns:
                    raise ArtifactError(f"{name} has no paper_id column.")
                if frame["paper_id"].isna().any() or frame["paper_id"].duplicated().any():
                    raise ArtifactError(f"{name} has missing or duplicate paper IDs.")
                if len(frame) != self.settings.expected_paper_count:
                    raise ArtifactError(
                        f"{name} has {len(frame)} records; expected "
                        f"{self.settings.expected_paper_count}."
                    )

            ids = papers["paper_id"].astype(str).tolist()
            for name, frame in (("raw dataset", raw), ("cleaned dataset", cleaned), ("trend analysis", trends)):
                if frame["paper_id"].astype(str).tolist() != ids:
                    raise ArtifactError(
                        f"Paper IDs or row order do not match in {name}."
                    )

            model = (
                model_payload.get("model")
                if isinstance(model_payload, dict)
                else None
            )
            selected_k = (
                int(model_payload.get("selected_k", 0))
                if isinstance(model_payload, dict)
                else 0
            )
            if model is None or selected_k < 1:
                raise ArtifactError("Saved clustering model has an invalid payload.")
            if int(getattr(model, "n_clusters", 0)) != selected_k:
                raise ArtifactError("Saved model K does not match its metadata.")
            if not hasattr(vectorizer, "transform"):
                raise ArtifactError("Saved TF-IDF vectorizer cannot transform text.")

            cluster_ids = set(papers["cluster_id"].dropna().astype(int).unique())
            expected_cluster_ids = set(range(selected_k))
            if cluster_ids != expected_cluster_ids:
                raise ArtifactError(
                    f"Cluster assignments {sorted(cluster_ids)} do not match "
                    f"saved model clusters {sorted(expected_cluster_ids)}."
                )
            if opportunities["cluster_id"].duplicated().any():
                raise ArtifactError("Opportunity scores have duplicate cluster IDs.")
            if set(opportunities["cluster_id"].astype(int)) != expected_cluster_ids:
                raise ArtifactError(
                    "Opportunity score clusters do not match saved assignments."
                )
            counts = papers.groupby("cluster_id")["paper_id"].nunique()
            opportunity_counts = opportunities.set_index("cluster_id")[
                "number_of_papers"
            ].astype(int)
            if int(counts.sum()) != len(papers) or not counts.sort_index().equals(
                opportunity_counts.sort_index().rename("paper_id")
            ):
                # Compare the values explicitly if Series names/dtypes differ.
                if counts.to_dict() != opportunity_counts.to_dict():
                    raise ArtifactError(
                        "Opportunity cluster counts do not match paper assignments."
                    )

            scores = opportunities[
                ["emerging_topic_score", "research_opportunity_score"]
            ].to_numpy(dtype=float)
            if not np.isfinite(scores).all() or np.any(scores < 0) or np.any(scores > 100):
                raise ArtifactError(
                    "Saved topic scores must be finite values between 0 and 100."
                )

            papers = papers.copy()
            papers["publication_date"] = pd.to_datetime(
                papers["published"], errors="coerce", utc=True
            )
            papers["publication_year"] = papers["publication_date"].dt.year.astype(
                "Int64"
            )
            if papers["publication_date"].isna().all():
                raise ArtifactError("No valid publication dates were found.")

            self._papers = papers
            self._opportunities = opportunities.copy()
            self._vectorizer = vectorizer
            self._cluster_model = model
        except ArtifactError:
            raise
        except (OSError, ValueError, TypeError, KeyError, EOFError, json.JSONDecodeError) as error:
            raise ArtifactError(
                f"Could not validate saved research artifacts: "
                f"{type(error).__name__}: {error}"
            ) from error
        except Exception as error:
            raise ArtifactError(
                f"Could not load a saved research model: "
                f"{type(error).__name__}: {error}"
            ) from error

    @property
    def papers(self) -> pd.DataFrame:
        self._load()
        assert self._papers is not None
        return self._papers

    @property
    def opportunities(self) -> pd.DataFrame:
        self._load()
        assert self._opportunities is not None
        return self._opportunities

    def health(self) -> dict[str, Any]:
        artifacts = self.required_artifact_status
        warnings: list[str] = []
        paper_count: int | None = None
        cluster_count: int | None = None
        try:
            papers = self.papers
            paper_count = len(papers)
            cluster_count = int(papers["cluster_id"].nunique())
        except ArtifactError as error:
            warnings.append(str(error))
        ready = not warnings and all(artifacts.values())
        return {
            "status": "ready" if ready else "degraded",
            "version": self.settings.version or BACKEND_VERSION,
            "dataset_ready": ready,
            "paper_count": paper_count,
            "cluster_count": cluster_count,
            "required_artifacts": artifacts,
            "warnings": warnings,
        }

    def topic_records(self) -> list[dict[str, Any]]:
        papers = self.papers
        opportunities = self.opportunities
        names = (
            papers.groupby("cluster_id")["cluster_name"]
            .agg(lambda values: str(values.iloc[0]))
            .to_dict()
        )
        result: list[dict[str, Any]] = []
        for row in opportunities.sort_values("cluster_id").to_dict("records"):
            cluster_id = int(row["cluster_id"])
            row["cluster_name"] = names[cluster_id]
            row["paper_count"] = int(row.pop("number_of_papers"))
            row["sample_share_percent"] = float(row.pop("dataset_frequency_percent"))
            row["representative_keywords"] = _split_keywords(
                row.get("representative_keywords")
            )
            row["emerging_topic_score"] = float(row["emerging_topic_score"])
            row["research_opportunity_score"] = float(
                row["research_opportunity_score"]
            )
            result.append(row)
        return result

    def overview(self) -> dict[str, Any]:
        papers = self.papers
        topics = self.topic_records()
        valid_dates = papers["publication_date"].dropna()
        year_counts = (
            papers.dropna(subset=["publication_year"])
            .groupby("publication_year")
            .size()
            .sort_index()
        )
        category_counts = _category_counts(papers)
        top_emerging = max(
            topics,
            key=lambda item: (item["emerging_topic_score"], item["paper_count"]),
            default=None,
        )
        top_opportunity = max(
            topics,
            key=lambda item: (
                item["research_opportunity_score"],
                item["emerging_topic_score"],
            ),
            default=None,
        )
        return {
            "total_papers": len(papers),
            "dataset_date_range": {
                "start": valid_dates.min().date().isoformat() if len(valid_dates) else None,
                "end": valid_dates.max().date().isoformat() if len(valid_dates) else None,
            },
            "cluster_count": int(papers["cluster_id"].nunique()),
            "topic_count": len(topics),
            "yearly_sample_counts": {
                str(int(year)): int(count) for year, count in year_counts.items()
            },
            "top_categories": category_counts[:15],
            "top_emerging_topic": top_emerging,
            "top_research_opportunity": top_opportunity,
            "limitations": LIMITATIONS,
        }

    def trends(self) -> dict[str, Any]:
        records: list[dict[str, Any]] = []
        by_cluster = {
            int(row["cluster_id"]): row
            for row in self.opportunities.to_dict("records")
        }
        cluster_names = (
            self.papers.groupby("cluster_id")["cluster_name"]
            .agg(lambda values: str(values.iloc[0]))
            .to_dict()
        )
        for cluster_id, row in by_cluster.items():
            yearly_counts = _parse_json_dict(row.get("yearly_paper_counts"))
            historical_years = _parse_json_list(row.get("historical_years"))
            recent_years = _parse_json_list(row.get("recent_complete_years"))
            records.append(
                {
                    "cluster_id": cluster_id,
                    "topic_name": str(row["topic_name"]),
                    "representative_keywords": _split_keywords(
                        row.get("representative_keywords")
                    ),
                    "yearly_paper_counts": yearly_counts,
                    "historical_years": historical_years,
                    "recent_complete_years": recent_years,
                    "historical_paper_count": int(row["historical_paper_count"]),
                    "recent_paper_count": int(row["recent_paper_count"]),
                    "incomplete_year_paper_count": int(
                        row["incomplete_year_paper_count"]
                    ),
                    "relative_growth_percent": _optional_float(
                        row.get("relative_growth_percent")
                    ),
                    "growth_consistency": _finite_float(
                        row.get("growth_consistency"), default=0.0
                    ),
                    "emerging_topic_score": float(row["emerging_topic_score"]),
                    "cluster_name": cluster_names.get(cluster_id, ""),
                }
            )
        years = sorted(
            {
                int(year)
                for record in records
                for year in record["yearly_paper_counts"]
            }
        )
        return {
            "topics": sorted(records, key=lambda item: item["cluster_id"]),
            "total": len(records),
            "incomplete_year": max(years) if years else None,
            "limitations": LIMITATIONS,
        }

    def opportunities_ranked(self) -> list[dict[str, Any]]:
        topics = self.topic_records()
        topics.sort(
            key=lambda item: (
                item["research_opportunity_score"],
                item["emerging_topic_score"],
            ),
            reverse=True,
        )
        return [
            {
                "rank": rank,
                "cluster_id": int(topic["cluster_id"]),
                "topic_name": topic["topic_name"],
                "description": (
                    f"Cluster-derived topic based on saved centroid terms: "
                    f"{'; '.join(topic['representative_keywords'][:5])}."
                ),
                "representative_keywords": topic["representative_keywords"],
                "paper_count": topic["paper_count"],
                "sample_share_percent": topic["sample_share_percent"],
                "recent_paper_count": int(topic["recent_paper_count"]),
                "historical_paper_count": int(topic["historical_paper_count"]),
                "emerging_topic_score": topic["emerging_topic_score"],
                "research_opportunity_score": topic["research_opportunity_score"],
            }
            for rank, topic in enumerate(topics, start=1)
        ]

    def clusters(self) -> dict[str, Any]:
        papers = self.papers
        topics = {item["cluster_id"]: item for item in self.topic_records()}
        grouped = (
            papers.groupby(["cluster_id", "cluster_name"], as_index=False)
            .agg(paper_count=("paper_id", "nunique"))
            .sort_values("cluster_id")
        )
        total = len(papers)
        clusters = []
        for row in grouped.to_dict("records"):
            topic = topics[int(row["cluster_id"])]
            clusters.append(
                {
                    "cluster_id": int(row["cluster_id"]),
                    "cluster_name": str(row["cluster_name"]),
                    "topic_name": topic["topic_name"],
                    "paper_count": int(row["paper_count"]),
                    "sample_share_percent": 100.0 * int(row["paper_count"]) / total,
                    "representative_keywords": topic["representative_keywords"],
                    "emerging_topic_score": topic["emerging_topic_score"],
                    "research_opportunity_score": topic[
                        "research_opportunity_score"
                    ],
                    "recent_paper_count": int(topic["recent_paper_count"]),
                    "historical_paper_count": int(topic["historical_paper_count"]),
                }
            )
        return {
            "clusters": clusters,
            "total_clusters": len(clusters),
            "total_papers": total,
        }

    def papers_page(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None,
        year: int | None,
        category: str | None,
        cluster_id: int | None,
    ) -> dict[str, Any]:
        frame = self.papers
        mask = pd.Series(True, index=frame.index)
        if search:
            query = search.strip()
            if query:
                mask &= frame["title"].fillna("").str.contains(
                    query, case=False, regex=False
                ) | frame["abstract"].fillna("").str.contains(
                    query, case=False, regex=False
                )
        if year is not None:
            mask &= frame["publication_year"].eq(year)
        if category:
            mask &= frame["categories"].fillna("").map(
                lambda value: category
                in {item.strip() for item in str(value).split(";") if item.strip()}
            )
        if cluster_id is not None:
            mask &= frame["cluster_id"].eq(cluster_id)

        selected = frame.loc[mask].sort_values(
            ["published", "paper_id"], ascending=[False, True]
        )
        total = len(selected)
        start = (page - 1) * page_size
        page_rows = selected.iloc[start : start + page_size]
        topic_names = {
            item["cluster_id"]: item["topic_name"] for item in self.topic_records()
        }
        records = []
        for row in page_rows.to_dict("records"):
            records.append(
                {
                    "paper_id": str(row["paper_id"]),
                    "title": _text(row.get("title")),
                    "abstract": _text(row.get("abstract")),
                    "published": _text(row.get("published")),
                    "publication_year": (
                        int(row["publication_year"])
                        if pd.notna(row["publication_year"])
                        else None
                    ),
                    "authors": _split_values(row.get("authors")),
                    "categories": _split_values(row.get("categories")),
                    "paper_url": _optional_text(row.get("paper_url")),
                    "cluster_id": int(row["cluster_id"]),
                    "cluster_name": _text(row.get("cluster_name")),
                    "topic_name": topic_names[int(row["cluster_id"])],
                }
            )
        return {
            "papers": records,
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": (total + page_size - 1) // page_size,
        }


def _text(value: object) -> str:
    return "" if pd.isna(value) else str(value)


def _optional_text(value: object) -> str | None:
    text = _text(value).strip()
    return text or None


def _split_values(value: object) -> list[str]:
    return [part.strip() for part in _text(value).split(";") if part.strip()]


def _split_keywords(value: object) -> list[str]:
    return [part.strip() for part in _text(value).split(";") if part.strip()]


def _category_counts(papers: pd.DataFrame) -> list[dict[str, Any]]:
    assignments = (
        papers[["paper_id", "categories"]]
        .assign(
            category=lambda frame: frame["categories"]
            .fillna("")
            .str.split(";")
        )
        .explode("category")
    )
    assignments["category"] = assignments["category"].fillna("").str.strip()
    counts = (
        assignments[assignments["category"].ne("")]
        .groupby("category")["paper_id"]
        .nunique()
        .sort_values(ascending=False)
    )
    return [
        {"category": str(category), "papers": int(count)}
        for category, count in counts.items()
    ]


def _parse_json_dict(value: object) -> dict[str, int]:
    if isinstance(value, dict):
        parsed = value
    elif pd.isna(value):
        parsed = {}
    else:
        parsed = json.loads(str(value))
    return {str(year): int(count) for year, count in parsed.items()}


def _parse_json_list(value: object) -> list[int]:
    if isinstance(value, list):
        parsed = value
    elif pd.isna(value):
        parsed = []
    else:
        parsed = json.loads(str(value))
    return [int(year) for year in parsed]


def _optional_float(value: object) -> float | None:
    if pd.isna(value):
        return None
    number = float(value)
    return number if np.isfinite(number) else None


def _finite_float(value: object, default: float) -> float:
    if pd.isna(value):
        return default
    number = float(value)
    return number if np.isfinite(number) else default


@lru_cache(maxsize=4)
def _service_for_settings(settings: Settings) -> ResearchService:
    return ResearchService(settings)


def get_research_service(request: Request) -> ResearchService:
    """Return one cached service for the current application's settings."""
    settings = getattr(request.app.state, "settings", None)
    if not isinstance(settings, Settings):
        settings = Settings.from_environment()
    return _service_for_settings(settings)
