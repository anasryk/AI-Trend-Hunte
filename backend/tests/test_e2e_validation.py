"""End-to-end validation suite for AI Trend Hunter: Research API, Career Intelligence, and Data Integrity."""

from __future__ import annotations

import csv
import json
import unittest
from pathlib import Path
from urllib.parse import urlparse

from fastapi.testclient import TestClient

from api.core.config import Settings
from api.main import create_app

BACKEND_ROOT = Path(__file__).resolve().parent.parent


class EndToEndValidationTests(unittest.TestCase):
    """Rigorous end-to-end validation of all routes, schemas, and data integrity."""

    @classmethod
    def setUpClass(cls) -> None:
        settings = Settings.from_environment()
        cls.client = TestClient(create_app(settings))
        cls.jobs_csv = BACKEND_ROOT / "data" / "processed" / "jobs" / "jobs.csv"

    # =========================================================================
    # 1. Core & Research API Routes Verification
    # =========================================================================

    def test_01_root_endpoint(self) -> None:
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["service"], "AI Trend Hunter API")
        self.assertIn("version", data)

    def test_02_health_endpoint(self) -> None:
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "ready")
        self.assertTrue(data["dataset_ready"])
        self.assertEqual(data["paper_count"], 5000)
        self.assertGreater(data["cluster_count"], 0)

    def test_03_research_overview_endpoint(self) -> None:
        res = self.client.get("/api/research/overview")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["total_papers"], 5000)
        self.assertIn("yearly_sample_counts", data)
        self.assertIn("top_categories", data)
        self.assertGreater(len(data["top_categories"]), 0)

    def test_04_research_topics_endpoint(self) -> None:
        res = self.client.get("/api/research/topics")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("topics", data)
        self.assertGreater(len(data["topics"]), 0)
        first = data["topics"][0]
        self.assertIn("topic_name", first)
        self.assertIn("representative_keywords", first)

    def test_05_research_trends_endpoint(self) -> None:
        res = self.client.get("/api/research/trends")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("topics", data)
        self.assertGreater(len(data["topics"]), 0)
        first = data["topics"][0]
        self.assertIn("yearly_paper_counts", first)
        self.assertIn("relative_growth_percent", first)

    def test_06_research_opportunities_endpoint(self) -> None:
        res = self.client.get("/api/research/opportunities")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("opportunities", data)
        self.assertGreater(len(data["opportunities"]), 0)
        first = data["opportunities"][0]
        self.assertIn("research_opportunity_score", first)
        self.assertIn("emerging_topic_score", first)

    def test_07_research_clusters_endpoint(self) -> None:
        res = self.client.get("/api/research/clusters")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("clusters", data)
        self.assertGreater(len(data["clusters"]), 0)

    def test_08_research_papers_endpoint_with_filters(self) -> None:
        # Test basic pagination
        res = self.client.get("/api/research/papers?page=1&page_size=10")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["total"], 5000)
        self.assertEqual(len(data["papers"]), 10)

        # Test search query filter
        res_search = self.client.get("/api/research/papers?search=transformer&page=1&page_size=5")
        self.assertEqual(res_search.status_code, 200)
        data_search = res_search.json()
        self.assertLessEqual(len(data_search["papers"]), 5)
        for p in data_search["papers"]:
            text = (p["title"] + " " + p["abstract"]).lower()
            self.assertIn("transformer", text)

    # =========================================================================
    # 2. Career Intelligence API Routes Verification
    # =========================================================================

    def test_09_career_skills_endpoint(self) -> None:
        res = self.client.get("/api/career/skills")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["total_vacancies"], 60)
        self.assertGreater(data["vacancies_with_skills"], 0)
        self.assertIn("top_skills", data)
        self.assertIn("skills_by_market", data)
        self.assertIn("pakistan_local", data["skills_by_market"])
        self.assertIn("international_remote", data["skills_by_market"])
        self.assertIn("salary_by_skill", data)
        self.assertIn("limitations", data)

    def test_10_career_rules_endpoint(self) -> None:
        res = self.client.get("/api/career/rules?min_support=0.01&min_confidence=0.1&min_lift=1.0")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("rules", data)
        self.assertGreater(len(data["rules"]), 0)
        first_rule = data["rules"][0]
        self.assertIn("antecedent", first_rule)
        self.assertIn("consequent", first_rule)
        self.assertIn("support", first_rule)
        self.assertIn("confidence", first_rule)
        self.assertIn("lift", first_rule)
        self.assertIn("explanation", first_rule)
        self.assertGreaterEqual(first_rule["lift"], 1.0)

    def test_11_career_recommend_user_journey(self) -> None:
        # Scenario 1: Python/SQL developer seeking to transition to remote
        payload = {
            "current_skills": ["Python", "SQL"],
            "experience_level": "Mid-Level",
            "target_role": "Software Engineer / Developer",
            "preferred_market": "international_remote",
            "career_goal": "Transition to remote",
            "top_k": 8,
        }
        res = self.client.post("/api/career/recommend", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["profile"]["preferred_market"], "international_remote")
        self.assertEqual(data["current_skills"], ["Python", "SQL"])
        self.assertNotIn("Python", data["identified_gaps"])
        self.assertNotIn("SQL", data["identified_gaps"])
        self.assertGreater(len(data["recommendations"]), 0)

        # Verify each recommendation has evidence and components
        for r in data["recommendations"]:
            self.assertIn("skill", r)
            self.assertIn("score", r)
            self.assertIn("learning_priority", r)
            self.assertIn("why_recommended", r)
            self.assertIn("demand_component", r)
            self.assertIn("role_component", r)
            self.assertIn("affinity_component", r)
            self.assertGreater(r["supporting_job_count"], 0)

    def test_12_career_match_jobs_user_journey(self) -> None:
        # Scenario: User with Kubernetes & Linux searching across both markets
        payload = {
            "user_skills": ["Kubernetes", "Linux"],
            "target_role": "All",
            "preferred_market": "both",
            "min_match_score": 0.0,
            "top_k": 15,
        }
        res = self.client.post("/api/career/match-jobs", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertGreater(data["total_matches_found"], 0)
        self.assertGreater(len(data["matches"]), 0)

        top_match = data["matches"][0]
        self.assertIn("Kubernetes", top_match["matching_skills"])
        self.assertIn("Linux", top_match["matching_skills"])
        self.assertGreater(top_match["match_score"], 0)
        self.assertIn("http", top_match["original_url"])

    def test_13_career_trends_endpoint(self) -> None:
        res = self.client.get("/api/career/trends")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("forecast_status", data)
        self.assertIn("research_trend_evaluation", data)
        self.assertIn("job_market_time_series_status", data)
        self.assertIn("cross_domain_momentum", data)

        eval_data = data["research_trend_evaluation"]
        self.assertGreater(eval_data["baseline_mae"], 0)
        self.assertGreater(eval_data["trend_mae"], 0)
        self.assertIsInstance(eval_data["percentage_improvement"], float)

        job_ts = data["job_market_time_series_status"]
        self.assertIn("Forecast-Ready", job_ts["time_series_readiness"])

    def test_14_career_extract_skills_endpoint(self) -> None:
        payload = {
            "text": "Senior SRE with extensive Docker, Kubernetes, Prometheus, and AWS cloud experience.",
            "source_field": "job_description",
        }
        res = self.client.post("/api/career/extract-skills", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("Docker", data["skills"])
        self.assertIn("Kubernetes", data["skills"])
        self.assertIn("AWS", data["skills"])
        self.assertGreater(len(data["evidence"]), 0)
        self.assertEqual(data["evidence"][0]["source_field"], "job_description")

    # =========================================================================
    # 3. Data Integrity & Safety Validations
    # =========================================================================

    def test_15_jobs_csv_integrity_and_url_validity(self) -> None:
        self.assertTrue(self.jobs_csv.exists(), "jobs.csv must exist")
        with self.jobs_csv.open("r", encoding="utf-8-sig") as f:
            reader = list(csv.DictReader(f))

        self.assertEqual(len(reader), 60, "jobs.csv should contain exactly 60 canonical pilot records")

        valid_markets = {"pakistan_local", "international_remote", "unknown"}
        valid_eligibilities = {"pk_eligible", "worldwide", "restricted_geo", "unknown"}
        valid_work_modes = {"remote", "onsite", "hybrid", "unknown"}

        for idx, row in enumerate(reader, start=1):
            job_id = row["job_id"]

            # 1. Validate Target Market & Eligibility
            self.assertIn(
                row["target_market"],
                valid_markets,
                f"Row {idx} ({job_id}) has invalid target_market: {row['target_market']}",
            )
            self.assertIn(
                row["applicant_eligibility"],
                valid_eligibilities,
                f"Row {idx} ({job_id}) has invalid applicant_eligibility: {row['applicant_eligibility']}",
            )
            self.assertIn(
                row["work_mode"],
                valid_work_modes,
                f"Row {idx} ({job_id}) has invalid work_mode: {row['work_mode']}",
            )

            # 2. Strict Pakistan eligibility check:
            # If international remote, eligibility must NOT be pk_eligible unless explicit Pakistan location is present
            if row["target_market"] == "international_remote":
                self.assertNotEqual(
                    row["applicant_eligibility"],
                    "pk_eligible",
                    f"Row {idx} ({job_id}) claimed pk_eligible on international_remote without local presence.",
                )

            # 3. Validate URLs
            orig_url = row["original_url"]
            self.assertTrue(orig_url.startswith("http"), f"Row {idx} ({job_id}) original_url must be valid HTTP/HTTPS: {orig_url}")
            parsed = urlparse(orig_url)
            self.assertTrue(parsed.netloc, f"Row {idx} ({job_id}) original_url must have valid host: {orig_url}")

            if row["canonical_url"]:
                canon_url = row["canonical_url"]
                self.assertTrue(canon_url.startswith("http"), f"Row {idx} ({job_id}) canonical_url must be valid HTTP/HTTPS: {canon_url}")

            # 4. Validate Skills JSON serialization
            skills_raw = row["skills"]
            try:
                skills_list = json.loads(skills_raw)
                self.assertIsInstance(skills_list, list)
            except Exception as e:
                self.fail(f"Row {idx} ({job_id}) invalid skills JSON: {e}")

            # 5. Salary constraints
            if row["salary_min"]:
                s_min = float(row["salary_min"])
                self.assertGreaterEqual(s_min, 0)
                if row["salary_max"]:
                    s_max = float(row["salary_max"])
                    self.assertGreaterEqual(s_max, s_min)


if __name__ == "__main__":
    unittest.main()
