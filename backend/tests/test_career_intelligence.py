"""Comprehensive tests for Career Intelligence: NLP extraction, analytics, association mining, recommendations, job matching, and API endpoints."""

from __future__ import annotations

import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from api.core.config import Settings
from api.main import create_app
from src.job_market import (
    analyze_job_market,
    extract_skills_from_job,
    extract_skills_from_text,
    generate_career_recommendations,
    generate_predictive_intelligence,
    match_user_to_jobs,
    mine_skill_associations,
)

BACKEND_ROOT = Path(__file__).resolve().parent.parent


class CareerIntelligenceUnitTests(unittest.TestCase):
    """Unit tests for NLP skill extraction, analytics, and mining algorithms."""

    def test_nlp_skill_extraction_aliases_and_normalization(self) -> None:
        text = (
            "Seeking a Full-Stack Engineer skilled in React.js, Node.js, TypeScript, "
            "Postgres, and K8s orchestration on AWS."
        )
        res = extract_skills_from_text(text)
        expected = ["AWS", "Kubernetes", "Node.js", "PostgreSQL", "React", "TypeScript"]
        for exp in expected:
            self.assertIn(exp, res.skills)
        self.assertGreaterEqual(len(res.evidence), len(expected))

        # Check evidence span
        aws_ev = next(e for e in res.evidence if e.skill == "AWS")
        self.assertEqual(aws_ev.matched_alias, "AWS")
        self.assertEqual(aws_ev.confidence, 1.0)

    def test_nlp_skill_extraction_prevents_false_positives(self) -> None:
        # Non-technical text containing potential trigger substrings like 'mali', 'sweeper', 'send your cv'
        text = (
            "TEVTA Multan Jobs 2026 — Sweeper and Office Assistant. "
            "Please send your CV and portfolio before the deadline. We go above and beyond."
        )
        res = extract_skills_from_text(text)
        # Should NOT match Go, Computer Vision, or other tech skills
        self.assertEqual(len(res.skills), 0)

    def test_nlp_skill_extraction_go_language_context(self) -> None:
        # Test valid Go programming references
        text1 = "Senior Distributed Systems Engineer: Python / Go with microservices."
        res1 = extract_skills_from_text(text1)
        self.assertIn("Go", res1.skills)
        self.assertIn("Python", res1.skills)

        text2 = "Looking for a backend Golang developer."
        res2 = extract_skills_from_text(text2)
        self.assertIn("Go", res2.skills)

    def test_association_mining_calculation(self) -> None:
        baskets = [
            ["Python", "Docker", "AWS"],
            ["Python", "Docker", "Kubernetes"],
            ["Python", "AWS"],
            ["React", "TypeScript", "Node.js"],
            ["React", "TypeScript"],
        ]
        res = mine_skill_associations(baskets, min_support=0.1, min_confidence=0.2, min_lift=1.0)
        self.assertGreater(res.total_rules, 0)
        self.assertIn("support", res.definitions)
        self.assertIn("lift", res.definitions)

        # Python and Docker co-occur in 2/5 baskets (support 0.4)
        rule = next((r for r in res.rules if r["antecedent"] == "Docker" and r["consequent"] == "Python"), None)
        self.assertIsNotNone(rule)
        if rule:
            self.assertEqual(rule["support"], 0.4)
            self.assertEqual(rule["confidence"], 1.0)  # Whenever Docker appears (2 times), Python is present (2 times)
            self.assertGreaterEqual(rule["lift"], 1.0)

    def test_career_recommendation_scoring_and_gap_identification(self) -> None:
        records = [
            {
                "job_id": "j1",
                "title": "Backend Python Developer",
                "target_market": "international_remote",
                "skills": ["Python", "FastAPI", "Docker", "PostgreSQL"],
            },
            {
                "job_id": "j2",
                "title": "Senior Python Engineer",
                "target_market": "international_remote",
                "skills": ["Python", "Docker", "Kubernetes", "AWS"],
            },
            {
                "job_id": "j3",
                "title": "Frontend React Developer",
                "target_market": "pakistan_local",
                "skills": ["React", "TypeScript", "HTML/CSS"],
            },
        ]

        # User knows Python and wants to work as Backend Developer
        res = generate_career_recommendations(
            records,
            current_skills=["Python"],
            experience_level="Mid-Level",
            target_role="Software Engineer / Developer",
            preferred_market="international_remote",
            top_k=5,
        )

        # Identified gaps should NOT include Python (already known)
        self.assertNotIn("Python", res.identified_gaps)
        self.assertIn("Docker", res.identified_gaps)

        # Recommendations should be ranked
        recs = res.recommendations
        self.assertGreater(len(recs), 0)
        top_rec = recs[0]
        self.assertIn("score", top_rec)
        self.assertIn("why_recommended", top_rec)
        self.assertIn("learning_priority", top_rec)
        self.assertGreater(top_rec["supporting_job_count"], 0)

    def test_job_matching_calculation(self) -> None:
        records = [
            {
                "job_id": "j1",
                "source_job_id": "1",
                "source": "Jobicy",
                "title": "Cloud SRE Engineer",
                "company": "Cloud Co",
                "target_market": "international_remote",
                "applicant_eligibility": "worldwide",
                "work_mode": "remote",
                "skills": ["Kubernetes", "Docker", "Linux", "AWS"],
                "original_url": "https://example.com/apply/1",
            },
            {
                "job_id": "j2",
                "source_job_id": "2",
                "source": "SkillzDunya",
                "title": "Frontend Specialist",
                "company": "Local PK",
                "target_market": "pakistan_local",
                "applicant_eligibility": "pk_eligible",
                "work_mode": "onsite",
                "skills": ["React", "TypeScript"],
                "original_url": "https://example.com/apply/2",
            },
        ]

        # User has Kubernetes and Docker
        res = match_user_to_jobs(
            records,
            user_skills=["Kubernetes", "Docker"],
            preferred_market="both",
            top_k=5,
        )

        self.assertEqual(len(res.matches), 2)
        top_match = res.matches[0]
        self.assertEqual(top_match["job_id"], "j1")
        self.assertIn("Kubernetes", top_match["matching_skills"])
        self.assertIn("Docker", top_match["matching_skills"])
        self.assertIn("Linux", top_match["missing_skills"])
        self.assertIn("AWS", top_match["missing_skills"])
        self.assertEqual(top_match["match_score"], 60.0)  # (2/4)*80 = 40 + 20 role alignment = 60
        self.assertEqual(top_match["original_url"], "https://example.com/apply/1")

    def test_predictive_intelligence_research_and_job_status(self) -> None:
        records = [{"skills": ["Python", "Kubernetes"]}]
        report = generate_predictive_intelligence(BACKEND_ROOT, records)

        self.assertIn("forecast_status", report.to_dict())
        self.assertIn("job_market_time_series_status", report.to_dict())
        self.assertIn("research_trend_evaluation", report.to_dict())
        self.assertIn("cross_domain_momentum", report.to_dict())

        job_ts = report.job_market_time_series_status
        self.assertEqual(
            job_ts["time_series_readiness"],
            "Forecast-Ready Architecture (Awaiting Longitudinal Snapshots)",
        )


class CareerAPIRoutesIntegrationTests(unittest.TestCase):
    """Integration tests for Career Intelligence FastAPI endpoints."""

    @classmethod
    def setUpClass(cls) -> None:
        settings = Settings.from_environment()
        cls.client = TestClient(create_app(settings))

    def test_get_career_skills_endpoint(self) -> None:
        response = self.client.get("/api/career/skills")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("total_vacancies", data)
        self.assertIn("top_skills", data)
        self.assertIn("skills_by_market", data)
        self.assertIn("limitations", data)

    def test_get_career_rules_endpoint(self) -> None:
        response = self.client.get("/api/career/rules?min_support=0.01&min_confidence=0.1")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("total_rules", data)
        self.assertIn("rules", data)
        self.assertIn("definitions", data)

    def test_post_career_recommend_endpoint(self) -> None:
        payload = {
            "current_skills": ["Python", "SQL"],
            "experience_level": "Mid-Level",
            "target_role": "Software Engineer / Developer",
            "preferred_market": "both",
            "career_goal": "Transition to remote",
            "top_k": 5,
        }
        response = self.client.post("/api/career/recommend", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("recommendations", data)
        self.assertIn("identified_gaps", data)
        self.assertIn("scoring_formula", data)

    def test_post_career_match_jobs_endpoint(self) -> None:
        payload = {
            "user_skills": ["Python", "Kubernetes", "Linux"],
            "target_role": "All",
            "preferred_market": "both",
            "min_match_score": 0.0,
            "top_k": 10,
        }
        response = self.client.post("/api/career/match-jobs", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("matches", data)
        self.assertIn("total_matches_found", data)
        if data["matches"]:
            m = data["matches"][0]
            self.assertIn("match_score", m)
            self.assertIn("original_url", m)

    def test_get_career_trends_endpoint(self) -> None:
        response = self.client.get("/api/career/trends")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("forecast_status", data)
        self.assertIn("cross_domain_momentum", data)
        self.assertIn("research_trend_evaluation", data)

    def test_post_extract_skills_endpoint(self) -> None:
        payload = {
            "text": "Experienced in React, TypeScript, Docker, and PostgreSQL on AWS.",
            "source_field": "resume",
        }
        response = self.client.post("/api/career/extract-skills", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("skills", data)
        self.assertIn("evidence", data)
        self.assertIn("categories", data)
        self.assertIn("React", data["skills"])
        self.assertIn("TypeScript", data["skills"])


if __name__ == "__main__":
    unittest.main()
