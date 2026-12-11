from fastapi.testclient import TestClient

from app.main import app, get_triager
from app.models import Enquiry, Triage
from app.rules import triage_rules

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_viewing_request_is_classified_and_details_extracted(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    r = client.post("/triage", json={
        "text": "Is the flat at DH1 1QS still available? Could I view it Saturday morning? Call me on 07712 345678",
        "sender_name": "Jess Smith",
    })
    assert r.status_code == 200
    body = r.json()
    assert body["category"] == "viewing_request"
    assert body["contact"]["phone"] == "07712 345678"
    assert body["property_reference"] == "DH1 1QS"
    assert body["reply_draft"].startswith("Hi Jess")
    assert body["engine"] == "rules"


def test_emergency_maintenance_is_high_and_flagged():
    out = triage_rules(Enquiry(text="I can smell gas in the hallway"))
    assert out.category == "maintenance"
    assert out.urgency == "high"
    assert out.needs_human is True


def test_complaint_always_needs_a_human():
    out = triage_rules(Enquiry(text="I want to make a formal complaint about my deposit"))
    assert out.category == "complaint"
    assert out.needs_human is True


def test_empty_text_is_rejected():
    r = client.post("/triage", json={"text": ""})
    assert r.status_code == 422


def test_api_key_is_enforced_when_set(monkeypatch):
    monkeypatch.setenv("TRIAGE_API_KEY", "secret")
    assert client.post("/triage", json={"text": "hello"}).status_code == 401
    assert client.post("/triage", json={"text": "hello"}, headers={"X-API-Key": "secret"}).status_code == 200


def test_any_triager_can_be_plugged_in():
    def fake(e: Enquiry) -> Triage:
        return Triage(category="other", urgency="low", needs_human=False, summary="x", reply_draft="y", confidence=1, engine="fake")

    app.dependency_overrides[get_triager] = lambda: fake
    try:
        assert client.post("/triage", json={"text": "anything"}).json()["engine"] == "fake"
    finally:
        app.dependency_overrides.clear()


def test_rules_baseline_on_eval_set_is_reasonable():
    import json
    from pathlib import Path

    rows = [json.loads(l) for l in Path("evals/enquiries.jsonl").read_text().splitlines() if l.strip()]
    hits = sum(triage_rules(Enquiry(text=r["text"])).category == r["category"] for r in rows)
    assert hits / len(rows) >= 0.6
