import math, pathlib, sys
from fastapi.testclient import TestClient
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from api.app import app

c = TestClient(app)
STRONG = dict(industry="Real estate", budget="Above ₹1Cr", source="Referral", days=2, open=0.85, pages=15)
WEAK = dict(industry="Finance", budget="Under ₹20L", source="Cold campaign", days=40, open=0.05, pages=1)
MID = dict(industry="Real estate", budget="₹50L–1Cr", source="Website form", days=10, open=0.4, pages=6)
post = lambda body: c.post("/api/leads/score", json=body)

def test_health():
    r = c.get("/api/health"); assert r.status_code == 200 and r.json()["status"] == "ok"

def test_model_card_has_metrics_and_data_description():
    j = c.get("/api/model").json()
    assert j["metrics"]["test"]["roc_auc"] > 0.7 and "SIMULATED" in j["metrics"]["trained_on"]
    assert j["real_data_benchmark"]["rows"] == 45211

def test_strong_lead_is_hot_and_weak_lead_is_cold():
    s, w = post(STRONG).json(), post(WEAK).json()
    assert s["tier"] == "hot" and s["score"] >= 70 and w["tier"] == "cold" and w["score"] < 40 and s["score"] - w["score"] > 40

def test_response_shape_and_tier_consistency():
    r = post(MID).json()
    assert 0 <= r["score"] <= 100 and len(r["factors"]) == 6
    assert r["tier"] == ("hot" if r["score"] >= 70 else "warm" if r["score"] >= 40 else "cold")
    mags = [abs(f["v"]) for f in r["factors"]]; assert mags == sorted(mags, reverse=True)

def test_factors_add_up_to_the_score():  # TreeSHAP additivity: base + sum(contributions) = model output
    r = post(MID).json()
    p = 1 / (1 + math.exp(-(r["base_margin"] + sum(f["v"] for f in r["factors"]))))
    assert abs(p - r["probability"]) < 0.005

def test_batch_matches_single():
    leads = [STRONG, MID, WEAK]
    b = c.post("/api/leads/score-batch", json={"leads": leads}).json()["results"]
    assert [x["score"] for x in b] == [post(l).json()["score"] for l in leads]

def test_more_engagement_raises_score_and_staleness_lowers_it():
    assert post({**MID, "open": 0.9}).json()["score"] > post({**MID, "open": 0.1}).json()["score"]
    assert post({**MID, "days": 60}).json()["score"] < post({**MID, "days": 2}).json()["score"]

def test_same_input_same_output():
    assert post(MID).json() == post(MID).json()

def test_rejects_bad_input():
    assert post({**MID, "budget": "Free"}).status_code == 422
    assert post({**MID, "source": "Billboard"}).status_code == 422
    assert post({**MID, "open": 1.5}).status_code == 422
    assert post({**MID, "days": -1}).status_code == 422
    assert c.post("/api/leads/score-batch", json={"leads": []}).status_code == 422
