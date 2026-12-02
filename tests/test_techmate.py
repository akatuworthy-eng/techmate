import os

# Ensure no API key is present so tests exercise the deterministic classifier
os.environ.pop("OPENAI_API_KEY", None)

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_root_serves_page():
    resp = client.get("/")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]
    assert "TechMate" in resp.text


def test_help_slow_computer():
    resp = client.post("/help", json={"issue": "My computer is really slow and takes ages to boot"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["category"] == "Performance Tuning"
    assert len(data["steps"]) > 0
    assert any("Task Manager" in s for s in data["steps"])


def test_help_printer():
    resp = client.post("/help", json={"issue": "My printer is not printing at all"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["category"] == "Hardware Troubleshooting"
    assert any("Print Spooler" in s for s in data["steps"])


def test_help_wifi_network():
    resp = client.post("/help", json={"issue": "My wifi keeps disconnecting every few minutes"})
    assert resp.status_code == 200
    data = resp.json()
    assert "Network & Connectivity" in data["category"]
    assert len(data["steps"]) > 0


def test_help_virus():
    resp = client.post("/help", json={"issue": "I think I have a virus or malware on my pc"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["category"] == "Security & Malware Removal"
    assert any("Malwarebytes" in s for s in data["steps"])


def test_help_unknown_issue_returns_default():
    resp = client.post("/help", json={"issue": "something completely unrelated like recipes"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["category"] == "General IT Support Consultation"


def test_help_issue_specific_reply():
    # Each issue string must produce a reply whose category is specific to it
    cases = {
        "install": "I need help installing new software",
        "lockout": "I am locked out of my account and cannot login",
    }
    for expected_substr, issue in cases.items():
        resp = client.post("/help", json={"issue": issue})
        assert resp.status_code == 200
        data = resp.json()
        # Category text must reference the matching service area
        assert any(expected_substr in kw for kw in data["category"].lower().split())


def test_help_rejects_blank_issue():
    resp = client.post("/help", json={"issue": "   "})
    assert resp.status_code == 422


def test_help_rejects_issue_that_is_too_short():
    resp = client.post("/help", json={"issue": "ok"})
    assert resp.status_code == 422


def test_help_rejects_issue_over_2000_characters():
    resp = client.post("/help", json={"issue": "x" * 2001})
    assert resp.status_code == 422
