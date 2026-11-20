"""Automated tests for the saved-artifact research API."""

from __future__ import annotations

import unittest
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from api.core.config import Settings
from api.main import create_app
from api.services.research_service import ResearchService


class ResearchAPITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.settings = Settings.from_environment()
        cls.client_context = TestClient(create_app(cls.settings))
        cls.client = cls.client_context.__enter__()
        with (
            cls.settings.backend_root / "data" / "raw" / "arxiv_papers.csv"
        ).open(encoding="utf-8-sig", newline="") as file:
            cls.raw_ids = {row["paper_id"] for row in csv.DictReader(file)}

    @classmethod
    def tearDownClass(cls) -> None:
        cls.client_context.__exit__(None, None, None)

    def test_health_reports_ready_artifacts(self) -> None:
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "ready")
        self.assertTrue(body["dataset_ready"])
        self.assertEqual(body["paper_count"], 5_000)
        self.assertEqual(body["cluster_count"], 12)
        self.assertTrue(all(body["required_artifacts"].values()))

    def test_overview_uses_saved_dataset_statistics(self) -> None:
        response = self.client.get("/api/research/overview")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["total_papers"], 5_000)
        self.assertEqual(body["cluster_count"], 12)
        self.assertEqual(body["topic_count"], 12)
        self.assertEqual(
            body["yearly_sample_counts"],
            {"2022": 1_000, "2023": 1_000, "2024": 1_000, "2025": 1_000, "2026": 1_000},
        )
        self.assertIn("not a representative sample", " ".join(body["limitations"]))
        self.assertTrue(body["top_emerging_topic"]["topic_name"])
        self.assertTrue(body["top_research_opportunity"]["topic_name"])

    def test_topics_return_all_saved_clusters(self) -> None:
        response = self.client.get("/api/research/topics")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["total"], 12)
        self.assertEqual(len(body["topics"]), 12)
        self.assertEqual(sum(topic["paper_count"] for topic in body["topics"]), 5_000)
        self.assertTrue(all(topic["representative_keywords"] for topic in body["topics"]))

    def test_trends_return_existing_yearly_activity(self) -> None:
        response = self.client.get("/api/research/trends")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["total"], 12)
        self.assertEqual(body["incomplete_year"], 2026)
        self.assertEqual(len(body["topics"]), 12)
        for year in ("2022", "2023", "2024", "2025", "2026"):
            self.assertEqual(
                sum(topic["yearly_paper_counts"][year] for topic in body["topics"]),
                1_000,
            )

    def test_opportunities_are_ranked_and_disclaimed(self) -> None:
        response = self.client.get("/api/research/opportunities")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["total"], 12)
        rows = body["opportunities"]
        self.assertEqual([row["rank"] for row in rows], list(range(1, 13)))
        self.assertEqual(
            [row["research_opportunity_score"] for row in rows],
            sorted(
                (row["research_opportunity_score"] for row in rows),
                reverse=True,
            ),
        )
        self.assertIn("not commercial demand", body["interpretation"])

    def test_papers_pagination_preserves_real_ids(self) -> None:
        first = self.client.get(
            "/api/research/papers", params={"page": 1, "page_size": 7}
        )
        second = self.client.get(
            "/api/research/papers", params={"page": 2, "page_size": 7}
        )
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        page_one = first.json()
        page_two = second.json()
        self.assertEqual(page_one["total"], 5_000)
        self.assertEqual(len(page_one["papers"]), 7)
        self.assertEqual(page_one["pages"], 715)
        self.assertEqual(len(page_two["papers"]), 7)
        first_ids = [paper["paper_id"] for paper in page_one["papers"]]
        second_ids = [paper["paper_id"] for paper in page_two["papers"]]
        self.assertFalse(set(first_ids).intersection(second_ids))
        self.assertTrue(set(first_ids + second_ids).issubset(self.raw_ids))

    def test_papers_search_year_category_and_cluster_filters_combine(self) -> None:
        sample = self.client.get(
            "/api/research/papers",
            params={"page_size": 1, "year": 2025, "category": "cs.CV"},
        ).json()["papers"][0]
        response = self.client.get(
            "/api/research/papers",
            params={
                "search": sample["title"].split()[0],
                "year": 2025,
                "category": "cs.CV",
                "cluster_id": sample["cluster_id"],
                "page_size": 100,
            },
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertGreater(body["total"], 0)
        for paper in body["papers"]:
            self.assertEqual(paper["publication_year"], 2025)
            self.assertIn("cs.CV", paper["categories"])
            self.assertEqual(paper["cluster_id"], sample["cluster_id"])
            self.assertIn(
                sample["title"].split()[0].casefold(),
                paper["title"].casefold() + paper["abstract"].casefold(),
            )
            self.assertIn(paper["paper_id"], self.raw_ids)

    def test_empty_search_returns_empty_page(self) -> None:
        response = self.client.get(
            "/api/research/papers", params={"search": "term_not_in_real_corpus_zzq"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total"], 0)
        self.assertEqual(response.json()["papers"], [])
        self.assertEqual(response.json()["pages"], 0)

    def test_clusters_reconcile_to_all_papers(self) -> None:
        response = self.client.get("/api/research/clusters")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["total_clusters"], 12)
        self.assertEqual(body["total_papers"], 5_000)
        self.assertEqual(sum(cluster["paper_count"] for cluster in body["clusters"]), 5_000)

    def test_invalid_query_parameters_return_422(self) -> None:
        for params in (
            {"page": 0},
            {"page_size": 101},
            {"year": 2021},
            {"cluster_id": 12},
            {"search": ""},
        ):
            with self.subTest(params=params):
                response = self.client.get("/api/research/papers", params=params)
                self.assertEqual(response.status_code, 422)

    def test_cors_preflight_allows_local_react_origins(self) -> None:
        response = self.client.options(
            "/api/health",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "GET",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers["access-control-allow-origin"], "http://localhost:5173"
        )
        self.assertIn("GET", response.headers["access-control-allow-methods"])

    def test_missing_artifacts_degrade_health_and_fail_data_routes(self) -> None:
        with TemporaryDirectory() as temp_dir:
            missing_settings = Settings(
                backend_root=Path(temp_dir),
                cors_origins=self.settings.cors_origins,
            )
            client = TestClient(create_app(missing_settings))
            health = client.get("/api/health")
            self.assertEqual(health.status_code, 200)
            self.assertEqual(health.json()["status"], "degraded")
            self.assertFalse(health.json()["dataset_ready"])
            self.assertFalse(all(health.json()["required_artifacts"].values()))
            papers = client.get("/api/research/papers")
            self.assertEqual(papers.status_code, 503)
            self.assertIn("Required artifacts are missing", papers.json()["error"])
            client.close()

    def test_cluster_model_and_vectorizer_are_loaded(self) -> None:
        service = ResearchService(self.settings)
        self.assertEqual(service.health()["cluster_count"], 12)
        self.assertIsNotNone(service._cluster_model)
        self.assertIsNotNone(service._vectorizer)


if __name__ == "__main__":
    unittest.main()
