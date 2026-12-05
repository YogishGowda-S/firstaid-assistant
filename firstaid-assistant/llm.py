"""
Provider-independent LLM layer.

The LLM is OPTIONAL and has a deliberately small job: rewrite the already-verified
guidance as a short, friendly, plain-language summary. It never creates or changes steps.
Every output is checked by `is_safe_summary()`; if the check fails (or the provider errors /
times out) the app silently falls back to basic mode, which shows only verified content.

Supported providers (set LLM_PROVIDER in .env):
  none       basic mode, no AI (default)
  openai     any OpenAI-compatible chat API: OpenAI, Groq, OpenRouter, Ollama (free, local), LM Studio...
  anthropic  Anthropic Messages API
"""
import json
import logging
import os
import re

import requests

log = logging.getLogger("firstaid.llm")

SYSTEM_PROMPT = """You are a plain-language writing assistant inside a first-aid information app.
You are given VERIFIED first-aid guidance as JSON. Write a short summary for the person.

Rules you must follow:
- Use ONLY facts that appear in the JSON. Do not add steps, tips, medicines, doses, home remedies or explanations from your own knowledge.
- Do not diagnose. Do not say what condition the person has.
- Do not contradict or reorder the verified steps.
- If "emergency" is true, the first sentence must tell the reader to call the emergency number given in the JSON right away.
- Write at most 70 words, in simple everyday English, in 2 to 4 short sentences.
- Plain text only. No lists, no markdown, no headings.
- If the person describes a baby or child, keep to the guidance for that age group in the JSON."""

# Always blocked: diagnoses, doses, drugs, vomiting advice.
BLOCKED_ALWAYS = re.compile(
    r"\b(induce vomiting|make (him|her|them|you) vomit|you (have|probably have|likely have|might have)\b|diagnos\w+|"
    r"\d+\s?(mg|ml|mcg|g|tablets?|pills?|capsules?)\b|dose|dosage|antibiotic\w*|"
    r"apply (oil|honey|turmeric|ghee))", re.I)
# Risky remedies: blocked unless the text clearly says NOT to use them.
REMEDY = re.compile(r"\b(butter|toothpaste|bleach|ice|home remed\w+)\b", re.I)
NEGATION = re.compile(r"\b(not|dont|don't|never|avoid|without|no|instead of)\b", re.I)


def safety_reason(text, emergency=False):
    """Return None if the summary is safe, otherwise a short reason."""
    if not text or not isinstance(text, str):
        return "empty reply"
    t = text.strip()
    if len(t.split()) > 110 or len(t) < 20:
        return "wrong length"
    m = BLOCKED_ALWAYS.search(t)
    if m:
        return f"blocked phrase '{m.group(0)[:30]}'"
    for m in REMEDY.finditer(t):
        before = t[max(0, m.start() - 45):m.start()]
        if not NEGATION.search(before):
            return f"remedy word '{m.group(0)}' without a warning"
    if emergency and not re.search(r"\b(call|emergency|ambulance|112|911|999|000|108)\b", t, re.I):
        return "emergency summary did not tell the reader to call"
    return None


def is_safe_summary(text, emergency=False):
    return safety_reason(text, emergency) is None


class LLMClient:
    def __init__(self, env=None):
        env = env if env is not None else os.environ
        self.provider = (env.get("LLM_PROVIDER") or "none").strip().lower()
        self.api_key = (env.get("LLM_API_KEY") or "").strip()
        self.model = (env.get("LLM_MODEL") or "").strip()
        self.base_url = (env.get("LLM_BASE_URL") or "").strip().rstrip("/")
        self.timeout = float(env.get("LLM_TIMEOUT") or 20)
        self.last_error = None
        if self.provider == "openai":
            self.base_url = self.base_url or "https://api.openai.com/v1"
            self.model = self.model or "gpt-4o-mini"
        elif self.provider == "anthropic":
            self.base_url = self.base_url or "https://api.anthropic.com"
            self.model = self.model or "claude-haiku-4-5"

    @property
    def enabled(self):
        if self.provider == "openai":
            # Local servers such as Ollama do not need a key.
            local = any(h in self.base_url for h in ("localhost", "127.0.0.1"))
            return bool(self.api_key) or local
        if self.provider == "anthropic":
            return bool(self.api_key)
        return False

    @property
    def label(self):
        return f"{self.provider}:{self.model}" if self.enabled else "none"

    def summarise(self, query, payload):
        """Return a safe plain-language summary, or None (caller falls back to basic mode)."""
        self.last_error = None
        if not self.enabled:
            return None
        user = f"Person's description: {query}\n\nVERIFIED GUIDANCE (JSON):\n{json.dumps(payload, ensure_ascii=False)}"
        try:
            text = self._call(user)
        except Exception as exc:  # network error, bad key, timeout ...
            log.warning("LLM call failed, using basic mode: %s", exc)
            self.last_error = f"call failed ({str(exc)[:140]})"
            return None
        text = (text or "").strip()
        reason = safety_reason(text, payload.get("emergency", False))
        if reason is None:
            return text
        log.warning("LLM output rejected by safety filter (%s); using basic mode.", reason)
        self.last_error = f"summary rejected: {reason}"
        return None

    def _call(self, user):
        if self.provider == "openai":
            headers = {"Content-Type": "application/json"}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            body = {"model": self.model, "temperature": 0.2, "max_tokens": 800,
                    "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}]}
            if "gpt-oss" in self.model:
                body["reasoning_effort"] = "low"  # keep thinking short so the summary is not cut off
            r = requests.post(f"{self.base_url}/chat/completions", headers=headers, timeout=self.timeout, json=body)
            if not r.ok:
                raise RuntimeError(f"HTTP {r.status_code}: {r.text[:120]}")
            return r.json()["choices"][0]["message"]["content"]
        if self.provider == "anthropic":
            r = requests.post(f"{self.base_url}/v1/messages", timeout=self.timeout, headers={
                "x-api-key": self.api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                json={"model": self.model, "max_tokens": 400, "temperature": 0.2, "system": SYSTEM_PROMPT,
                      "messages": [{"role": "user", "content": user}]})
            if not r.ok:
                raise RuntimeError(f"HTTP {r.status_code}: {r.text[:120]}")
            return "".join(b.get("text", "") for b in r.json().get("content", []))
        raise ValueError(f"Unknown LLM_PROVIDER '{self.provider}'")
