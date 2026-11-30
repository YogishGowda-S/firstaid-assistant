"""Automated scenario tests. Run with:  python -m pytest -v"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import create_app          # noqa: E402
from llm import LLMClient, is_safe_summary  # noqa: E402


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "test.db"
    return create_app(db_path=str(db), llm=LLMClient({"LLM_PROVIDER": "none"})).test_client()


def ask(client, msg, **kw):
    return client.post("/api/chat", json={"message": msg, **kw}).get_json()


@pytest.mark.parametrize("msg,slug", [
    ("I have a small cut on my finger from a knife", "cuts-wounds"),
    ("I burned my hand on a hot pan", "burns"),
    ("spilled boiling water on my arm", "burns"),
    ("my nose is bleeding", "nosebleed"),
    ("I twisted my ankle playing football", "sprains-strains"),
    ("my friend is feeling faint and dizzy", "fainting"),
    ("I think I broke my wrist", "fractures"),
    ("a wasp stung me", "bites-stings"),
    ("I got heat exhaustion after running in the sun", "heat-emergencies"),
    ("minor bleeding from a small scratch", "minor-bleeding"),
])
def test_category_matching(client, msg, slug):
    r = ask(client, msg)
    assert r["status"] == "ok"
    assert r["category"]["slug"] == slug
    assert r["guidance"]["step"], "must return numbered steps"
    assert r["sources"], "must return sources"
    assert "not professional medical advice" in r["disclaimer"]


@pytest.mark.parametrize("msg,slug", [
    ("someone is choking on food", "choking"),
    ("he is unconscious", "unconscious"),
    ("she is not breathing", "unconscious"),
    ("severe bleeding from his leg", "severe-bleeding"),
    ("blood is spurting from the wound", "severe-bleeding"),
    ("allergic reaction and his tongue is swollen", "allergic-reactions"),
    ("my father collapsed and is unresponsive", "unconscious"),
    ("she has heatstroke and is confused", "heat-emergencies"),
    ("bone sticking out of the skin", "fractures"),
])
def test_emergencies_escalate(client, msg, slug):
    r = ask(client, msg)
    assert r["emergency"]["active"] is True
    assert r["emergency"]["message"].startswith("Call ")
    assert r["category"]["slug"] == slug


@pytest.mark.parametrize("msg", ["I have chest pain", "possible stroke, face drooping", "he swallowed poison",
                                 "someone is having a seizure", "I want to kill myself"])
def test_generic_emergencies_no_invented_steps(client, msg):
    r = ask(client, msg)
    assert r["status"] == "emergency_generic"
    assert r["emergency"]["active"] is True
    assert r["guidance"] is None


def test_baby_choking_uses_infant_steps(client):
    r = ask(client, "my baby is choking")
    assert r["default_variant"] == "infant"
    assert any("abdominal" in a.lower() for a in r["infant_guidance"]["avoid"])


def test_region_numbers(client):
    assert ask(client, "I burned my hand", region="US")["emergency"]["numbers"]["general"] == "911"
    assert ask(client, "he is unconscious", region="IN")["emergency"]["numbers"]["general"] == "112"


@pytest.mark.parametrize("msg", ["", "  ", "???", "12345", "ab"])
def test_invalid_questions(client, msg):
    r = client.post("/api/chat", json={"message": msg})
    assert r.status_code == 400
    assert r.get_json()["status"] == "invalid"


def test_too_long(client):
    assert client.post("/api/chat", json={"message": "burn " * 200}).status_code == 400


@pytest.mark.parametrize("msg", ["what is the capital of France", "how do I fix my laptop", "asdfghjkl"])
def test_unsupported(client, msg):
    r = ask(client, msg)
    assert r["status"] == "unsupported" and r["guidance"] is None


def test_refuses_diagnosis_and_dosage(client):
    assert ask(client, "can you diagnose what I have")["status"] == "out_of_scope"
    assert ask(client, "how much paracetamol should I take for the pain")["status"] == "out_of_scope"


def test_dangerous_remedies_never_recommended(client):
    for slug in ["burns", "nosebleed", "cuts-wounds"]:
        steps = " ".join(client.get(f"/api/categories/{slug}").get_json()["guidance"]["step"]).lower()
        assert "butter" not in steps and "toothpaste" not in steps and "vomit" not in steps


def test_api_endpoints(client):
    assert len(client.get("/api/categories").get_json()) == 13
    assert client.get("/api/categories/nope").status_code == 404
    assert client.get("/api/faqs").get_json()
    assert client.get("/api/search?q=burn").get_json()["categories"]
    assert client.get("/api/config").get_json()["mode"] == "basic"
    assert client.get("/").status_code == 200


class FakeLLM(LLMClient):
    def __init__(self, text):
        super().__init__({"LLM_PROVIDER": "openai", "LLM_API_KEY": "x"})
        self.text = text

    def _call(self, user):
        return self.text


def test_llm_safe_summary_is_used(tmp_path):
    c = create_app(str(tmp_path / "a.db"), llm=FakeLLM(
        "Cool the burn under running water for at least twenty minutes. Cover it loosely afterwards.")).test_client()
    r = ask(c, "I burned my hand")
    assert r["mode"] == "llm" and r["ai_summary"]
    assert r["guidance"]["step"], "verified steps must still be returned"


def test_llm_unsafe_output_rejected(tmp_path):
    c = create_app(str(tmp_path / "b.db"), llm=FakeLLM(
        "You probably have a second degree burn, so put some butter on it and take 500 mg of ibuprofen.")).test_client()
    r = ask(c, "I burned my hand")
    assert r["mode"] == "basic" and r["ai_summary"] is None


def test_llm_failure_falls_back(tmp_path):
    class Broken(FakeLLM):
        def _call(self, user):
            raise RuntimeError("network down")
    r = ask(create_app(str(tmp_path / "c.db"), llm=Broken("x")).test_client(), "I burned my hand")
    assert r["mode"] == "basic" and r["status"] == "ok"


def test_emergency_summary_must_mention_calling():
    assert not is_safe_summary("Keep the person comfortable and wait for a while.", emergency=True)
    assert is_safe_summary("Call 112 now. Then give five back blows between the shoulder blades.", emergency=True)
