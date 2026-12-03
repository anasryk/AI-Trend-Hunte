"""Live End-to-End Demo Verification Script.

Tests running FastAPI backend (http://127.0.0.1:8000) and
running Vite frontend (http://127.0.0.1:5173).
"""

import sys
import certifi
import requests

FRONTEND_URL = "http://127.0.0.1:5173"
BACKEND_URL = "http://127.0.0.1:8000"

session = requests.Session()
session.trust_env = False
session.verify = certifi.where()

def check_frontend():
    pages = [
        "/",
        "/career",
        "/explorer",
        "/topics",
        "/trends",
        "/opportunities",
        "/methodology",
    ]
    print("=== 1. VERIFYING FRONTEND ROUTES (Vite @ 5173) ===")
    for path in pages:
        url = f"{FRONTEND_URL}{path}"
        try:
            resp = session.get(url, timeout=5)
            status = resp.status_code
            body = resp.text
            has_root = '<div id="root">' in body
            has_vite = 'src="/src/main.tsx"' in body
            assert status == 200, f"Expected 200, got {status}"
            assert has_root and has_vite, "HTML does not mount root element or main.tsx"
            print(f"  [OK] {path:<16} -> HTTP {status} (HTML SPA bundle mounted)")
        except Exception as e:
            print(f"  [FAIL] {path:<16} -> {e}")
            return False
    return True

def check_backend_endpoints():
    print("\n=== 2. VERIFYING BACKEND REST ENDPOINTS (FastAPI @ 8000) ===")
    
    # 2.1 Health Check
    health_url = f"{BACKEND_URL}/api/health"
    resp = session.get(health_url, timeout=5)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] in ("ready", "healthy"), f"Health status invalid: {data}"
    assert data["dataset_ready"] is True, f"Dataset not ready: {data}"
    assert data["paper_count"] == 5000, f"Expected 5000 papers, got {data['paper_count']}"
    assert data["cluster_count"] == 12, f"Expected 12 clusters, got {data['cluster_count']}"
    print(f"  [OK] GET /api/health -> status: {data['status']}, papers: {data['paper_count']}, clusters: {data['cluster_count']}")

    # 2.2 Research Overview
    overview_url = f"{BACKEND_URL}/api/research/overview"
    resp = session.get(overview_url, timeout=5)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_papers"] == 5000
    drange = data["dataset_date_range"]
    print(f"  [OK] GET /api/research/overview -> total_papers: {data['total_papers']}, range: {drange['start'][:10]} to {drange['end'][:10]}")

    # 2.3 Research Topics (12 clusters)
    topics_url = f"{BACKEND_URL}/api/research/topics"
    resp = session.get(topics_url, timeout=5)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["topics"]) == 12, f"Expected 12 topics, got {len(data['topics'])}"
    print(f"  [OK] GET /api/research/topics -> {len(data['topics'])} topics verified")

    # 2.4 Research Trends
    trends_url = f"{BACKEND_URL}/api/research/trends"
    resp = session.get(trends_url, timeout=5)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["topics"]) > 0
    print(f"  [OK] GET /api/research/trends -> {len(data['topics'])} trend topic trajectories verified")

    # 2.5 Research Opportunities
    opps_url = f"{BACKEND_URL}/api/research/opportunities"
    resp = session.get(opps_url, timeout=5)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["opportunities"]) == 12
    print(f"  [OK] GET /api/research/opportunities -> {len(data['opportunities'])} ranked opportunity clusters")

    # 2.6 Research Papers
    papers_url = f"{BACKEND_URL}/api/research/papers?page_size=5"
    resp = session.get(papers_url, timeout=5)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["papers"]) == 5
    print(f"  [OK] GET /api/research/papers?page_size=5 -> returned {len(data['papers'])} papers, total {data['total']}")

    # 2.7 Career Skills
    skills_url = f"{BACKEND_URL}/api/career/skills"
    resp = session.get(skills_url, timeout=5)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_vacancies"] == 60
    assert len(data["top_skills"]) > 0
    print(f"  [OK] GET /api/career/skills -> {data['total_vacancies']} canonical jobs, {len(data['top_skills'])} top skills")

    # 2.8 Career Rules
    rules_url = f"{BACKEND_URL}/api/career/rules"
    resp = session.get(rules_url, timeout=5)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_rules"] > 0
    top_rule = data["rules"][0]
    print(f"  [OK] GET /api/career/rules -> {data['total_rules']} association rules (Top Lift: {top_rule['lift']}x for {top_rule['antecedent']} -> {top_rule['consequent']})")

    # 2.9 Career Trends & Momentum
    c_trends_url = f"{BACKEND_URL}/api/career/trends"
    resp = session.get(c_trends_url, timeout=5)
    assert resp.status_code == 200
    data = resp.json()
    assert "research_trend_evaluation" in data
    assert "job_market_time_series_status" in data
    readiness = data["job_market_time_series_status"]["time_series_readiness"]
    assert "Forecast-Ready" in readiness
    eval_m = data["research_trend_evaluation"]
    print(f"  [OK] GET /api/career/trends -> job market readiness: {readiness}")
    print(f"       Research forecast eval -> Naive MAE: {eval_m['baseline_mae']}, Linear Trend MAE: {eval_m['trend_mae']}")

    return True

def test_career_intelligence_user_journey():
    print("\n=== 3. TESTING CAREER INTELLIGENCE REALISTIC USER JOURNEY ===")
    
    # Candidate profile:
    # Python, SQL, Docker | Software Engineer | Both Markets
    profile = {
        "current_skills": ["Python", "SQL", "Docker"],
        "target_role": "Software Engineer",
        "preferred_market": "both"
    }
    
    # 3.1 Skill Recommendations
    rec_url = f"{BACKEND_URL}/api/career/recommend"
    resp = session.post(rec_url, json=profile, timeout=5)
    assert resp.status_code == 200
    rec_data = resp.json()
    recs = rec_data["recommendations"]
    gaps = rec_data["identified_gaps"]
    assert len(recs) > 0, "No recommendations returned"
    print(f"  Profile Input: Skills={profile['current_skills']}, Role='{profile['target_role']}', Market='{profile['preferred_market']}'")
    print(f"  Identified Gaps: {gaps[:5]}...")
    print(f"  [OK] POST /api/career/recommend returned {len(recs)} ranked skill recommendations:")
    for r in recs[:3]:
        print(f"       • {r['skill']} | Score: {r['score']} | Priority: {r['learning_priority']} | Preval: {r['market_prevalence_pct']}%")
        print(f"         Justification: {r['why_recommended'][:80]}...")

    # 3.2 Job Matches
    match_payload = {
        "user_skills": profile["current_skills"],
        "target_role": profile["target_role"],
        "preferred_market": profile["preferred_market"]
    }
    match_url = f"{BACKEND_URL}/api/career/match-jobs"
    resp = session.post(match_url, json=match_payload, timeout=5)
    assert resp.status_code == 200
    match_data = resp.json()
    matches = match_data["matches"]
    assert len(matches) > 0, "No job matches returned"
    print(f"\n  [OK] POST /api/career/match-jobs returned {len(matches)} matching vacancies:")
    for m in matches[:3]:
        assert m["original_url"].startswith("http"), f"Invalid original_url: {m['original_url']}"
        assert m["canonical_url"].startswith("http"), f"Invalid canonical_url: {m['canonical_url']}"
        print(f"       • [{m['match_score']}% Match] {m['title']} at {m['company']}")
        print(f"         Market: {m['target_market']} | Loc: {m['location']}")
        print(f"         Matching Skills (Green): {m['matching_skills']}")
        print(f"         Missing Skills to Acquire (Amber): {m['missing_skills']}")
        print(f"         Verified Apply URL: {m['canonical_url']}")

    # 3.3 Skill Extraction
    extract_url = f"{BACKEND_URL}/api/career/extract-skills"
    sample_text = {
        "text": "Seeking a Senior Python and Kubernetes Engineer with PostgreSQL, AWS, and Docker experience. Mali or Sweeper not required."
    }
    resp = session.post(extract_url, json=sample_text, timeout=5)
    assert resp.status_code == 200
    ext_data = resp.json()
    skills = ext_data["skills"]
    assert "Python" in skills
    assert "Kubernetes" in skills
    assert "Docker" in skills
    assert "PostgreSQL" in skills
    assert "AWS" in skills
    assert "Mali" not in skills and "Sweeper" not in skills
    print(f"\n  [OK] POST /api/career/extract-skills successfully extracted: {skills}")
    print(f"       False positive rejection verified (no 'mali' or 'sweeper').")

    return True

if __name__ == "__main__":
    f_ok = check_frontend()
    b_ok = check_backend_endpoints()
    c_ok = test_career_intelligence_user_journey()
    if f_ok and b_ok and c_ok:
        print("\n========================================================")
        print("ALL VERIFICATIONS PASSED: APPLICATION IS 100% DEMO-READY!")
        print("========================================================")
        sys.exit(0)
    else:
        print("\nVERIFICATION FAILED")
        sys.exit(1)
