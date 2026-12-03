import unittest
from fastapi.testclient import TestClient
from api.main import create_app


class CandidateProfilesValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(create_app())

    def test_profile_1_fullstack_backend_both_markets(self):
        p1_payload = {
            "current_skills": ["Python", "SQL", "Docker"],
            "target_role": "Software Engineer / Developer",
            "preferred_market": "both",
            "experience_level": "Mid-Level",
            "career_goal": "Targeted Upskilling",
        }
        res = self.client.post("/api/career/recommend", json=p1_payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        recs = [item["skill"] for item in data["recommendations"]]
        self.assertGreater(len(recs), 0)
        for s in p1_payload["current_skills"]:
            self.assertNotIn(s, recs)

    def test_profile_2_pakistan_domestic_specialist(self):
        p2_payload = {
            "current_skills": ["SQL", "JavaScript"],
            "target_role": "Software Engineer / Developer",
            "preferred_market": "pakistan_local",
            "experience_level": "Entry-Level",
            "career_goal": "Job Search",
        }
        res = self.client.post("/api/career/recommend", json=p2_payload)
        self.assertEqual(res.status_code, 200)
        recs = [item["skill"] for item in res.json()["recommendations"]]
        for s in p2_payload["current_skills"]:
            self.assertNotIn(s, recs)

        # Verify job matches are strictly domestic
        jm = self.client.post(
            "/api/career/match-jobs",
            json={
                "current_skills": ["SQL", "JavaScript"],
                "target_role": "Software Engineer / Developer",
                "preferred_market": "pakistan_local",
                "page_size": 5,
            },
        )
        self.assertEqual(jm.status_code, 200)
        matches = jm.json()["matches"]
        self.assertGreater(len(matches), 0)
        for m in matches:
            self.assertEqual(m["target_market"], "pakistan_local")

    def test_profile_3_international_remote_devops(self):
        p3_payload = {
            "current_skills": ["Kubernetes", "Linux", "Git"],
            "target_role": "DevOps & Infrastructure",
            "preferred_market": "international_remote",
            "experience_level": "Senior-Level",
            "career_goal": "Market Pivot",
        }
        res = self.client.post("/api/career/recommend", json=p3_payload)
        self.assertEqual(res.status_code, 200)
        recs = [item["skill"] for item in res.json()["recommendations"]]
        for s in p3_payload["current_skills"]:
            self.assertNotIn(s, recs)

        # Verify job matches are strictly international remote
        jm = self.client.post(
            "/api/career/match-jobs",
            json={
                "current_skills": ["Kubernetes", "Linux", "Git"],
                "target_role": "DevOps & Infrastructure",
                "preferred_market": "international_remote",
                "page_size": 5,
            },
        )
        self.assertEqual(jm.status_code, 200)
        matches = jm.json()["matches"]
        self.assertGreater(len(matches), 0)
        for m in matches:
            self.assertEqual(m["target_market"], "international_remote")


if __name__ == "__main__":
    unittest.main()
