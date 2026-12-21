import os, hashlib, sys
os.environ["DATABASE_URL"] = "sqlite:///./test_sarkari.db"
os.environ["ADMIN_USERNAME"] = "admin"
os.environ["ADMIN_PASSWORD_HASH"] = hashlib.sha256(b"testpass").hexdigest()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core import detect_language, extract_profile, evaluate, explain_document_text

@pytest.fixture(scope="module")
def client():
    if os.path.exists("test_sarkari.db"): os.remove("test_sarkari.db")
    with TestClient(app) as c: yield c

def test_language_detection():
    assert detect_language("मेरी उम्र 58 साल है") == "hi"
    assert detect_language("meri umar 58 saal hai, pension milegi kya") == "hinglish"
    assert detect_language("What schemes can I get?") == "en"

def test_entity_extraction():
    p = extract_profile("मेरी उम्र 58 साल है और मैं यूपी में रहता हूँ")
    assert p["age"] == 58 and p["state"] == "Uttar Pradesh"
    assert extract_profile("I am a farmer, age 40")["occupation"] == "farmer"

def test_eligibility_age58_up_pension_not_guaranteed():
    scheme = {"states": ["Uttar Pradesh"], "eligibility": {"age_min": 60}}
    r = evaluate(scheme, {"age": 58, "state": "Uttar Pradesh"})
    assert r["label"] == "not_eligible"  # below 60 — must not declare eligible
    r2 = evaluate(scheme, {"state": "Uttar Pradesh"})
    assert r2["label"] == "more_info_required" and "age" in r2["missing"]
    r3 = evaluate(scheme, {"age": 65, "state": "Uttar Pradesh"})
    assert r3["label"] == "potentially_eligible"  # never "guaranteed"

def test_health_and_schemes_seeded(client):
    assert client.get("/api/health").json()["status"] == "ok"
    d = client.get("/api/schemes").json()
    assert d["count"] >= 8
    slugs = {s["slug"] for s in d["schemes"]}
    assert {"pm-kisan", "ayushman-bharat-pmjay", "up-old-age-pension"} <= slugs
    for s in d["schemes"]:
        assert s["source_url"].startswith("https://") and s["verification_status"]

def test_chat_hindi_age58(client):
    r = client.post("/api/chat", json={"message": "मेरी उम्र 58 साल है और मैं यूपी में रहता हूँ। मुझे वृद्धावस्था पेंशन मिल सकती है?"})
    d = r.json(); assert r.status_code == 200 and d["language"] == "hi"
    pension = [x for x in d["results"] if x["slug"] == "up-old-age-pension"]
    assert pension and pension[0]["eligibility_result"]["label"] == "not_eligible"
    assert "सरकारी वेबसाइट नहीं" in d["disclaimer"]

def test_chat_ai_unavailable_fallback(client):
    d = client.post("/api/chat", json={"message": "I am a farmer, what schemes?"}).json()
    assert d["ai_available"] is False and d["ai_used"] is False
    assert d["results"]  # deterministic search still works

def test_chat_followup_questions(client):
    d = client.post("/api/chat", json={"message": "pension chahiye"}).json()
    assert d["follow_up_questions"]

def test_admin_auth_protection_and_crud_audit(client):
    assert client.get("/api/admin/stale").status_code == 401
    assert client.post("/api/admin/login", json={"username": "admin", "password": "wrong"}).status_code == 401
    token = client.post("/api/admin/login", json={"username": "admin", "password": "testpass"}).json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    body = {"slug": "test-scheme", "name": "Test Scheme", "category": "general",
            "source_url": "https://www.myscheme.gov.in/", "application_url": "https://www.myscheme.gov.in/"}
    assert client.post("/api/admin/schemes", json=body, headers=h).status_code == 200
    assert client.post("/api/admin/schemes/test-scheme/verify", headers=h).json()["verification_status"] == "verified"
    audit = client.get("/api/admin/audit", headers=h).json()["audit"]
    assert any(a["action"] == "create" for a in audit) and any(a["action"] == "verify" for a in audit)
    assert client.get("/api/admin/sources", headers=h).json()["sources"]

def test_document_explanation(client):
    d = client.post("/api/documents/explain", json={"text": "Your application is rejected. Appeal by 15/01/2027. Amount Rs 5000 due."}).json()
    assert d["kind"] == "rejection_letter" and d["dates_mentioned"] and d["suggested_actions"]
    assert explain_document_text("Payment due notice")["kind"] == "payment_notice"
