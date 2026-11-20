"""Centralized backend configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


BACKEND_VERSION = "1.0.0"
DEFAULT_BACKEND_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CORS_ORIGINS = (
    "http://localhost:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
)


@dataclass(frozen=True)
class Settings:
    """Filesystem and HTTP settings for one backend instance."""

    backend_root: Path
    cors_origins: tuple[str, ...]
    expected_paper_count: int = 5_000
    version: str = BACKEND_VERSION

    @classmethod
    def from_environment(cls) -> Settings:
        root = Path(
            os.environ.get("AI_TREND_HUNTER_BACKEND_ROOT", DEFAULT_BACKEND_ROOT)
        ).expanduser().resolve()
        configured_origins = os.environ.get("AI_TREND_HUNTER_CORS_ORIGINS")
        origins = (
            tuple(origin.strip() for origin in configured_origins.split(",") if origin.strip())
            if configured_origins
            else DEFAULT_CORS_ORIGINS
        )
        return cls(backend_root=root, cors_origins=origins)

    @property
    def artifact_paths(self) -> dict[str, Path]:
        data = self.backend_root / "data"
        processed = data / "processed"
        models = self.backend_root / "models"
        return {
            "raw_dataset": data / "raw" / "arxiv_papers.csv",
            "cleaned_dataset": processed / "arxiv_papers_cleaned.csv",
            "tfidf_matrix": processed / "tfidf_matrix.npz",
            "tfidf_metadata": processed / "tfidf_matrix_metadata.json",
            "clustered_papers": processed / "clustered_papers.csv",
            "trend_analysis": processed / "trend_analysis.csv",
            "opportunity_scores": processed / "opportunity_scores.csv",
            "tfidf_vectorizer": models / "tfidf_vectorizer.joblib",
            "cluster_model": models / "research_cluster_model.joblib",
        }

    @property
    def expected_reports(self) -> tuple[Path, ...]:
        reports = self.backend_root / "reports"
        return (
            reports / "eda_report.md",
            reports / "preprocessing_report.md",
            reports / "feature_engineering_report.md",
            reports / "clustering_report.md",
            reports / "trend_analysis_report.md",
        )
