"""
Provider-independent LLM layer (retrieval-grounded answers).

How it works
  1. The app retrieves a VERIFIED guide from the database (steps, things to avoid, warning signs).
  2. The LLM rewrites that guide as a friendly answer for the person's situation.
  3. The reply is checked strictly. It is accepted only if it:
       - is valid JSON with the expected lists,
       - has EXACTLY the same number of steps / avoid / see_doctor / call_emergency items as the verified guide,
       - contains no numbers that are missing from the verified text,
       - passes the safety filter (no diagnosis, doses, drugs, or recommended home remedies).
  4. If anything fails (or the provider errors), the app falls back to showing the verified guide itself.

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

SYSTEM_PROMPT = """You are a first-aid writing assistant inside a first-aid information app.
You receive VERIFIED first-aid guidance as JSON with four lists: steps, avoid, see_doctor, call_emergency.
Rewrite it in simple, calm, everyday English for the person's situation.

Return ONLY one JSON object (no markdown, no code fences) with these keys:
"answer": 2 to 3 short sentences speaking directly to the person's situation, using only facts from the guidance.
          If "emergency" is true, the first sentence must be: Call <emergency_number> now.
"steps": a list with EXACTLY the same number of items as guidance.steps, in the same order. Each item rewrites the matching step in simple words.
"avoid": a list with exactly the same number of items as guidance.avoid, same order.
"see_doctor": a list with exactly the same number of items as guidance.see_doctor, same order.
"call_emergency": a list with exactly the same number of items as guidance.call_emergency, same order.

Strict rules:
- Use ONLY information in the guidance. Do not add steps, tips, medicines, doses, numbers, home remedies, causes or explanations from your own knowledge.
- Never merge, split, drop, add or reorder items. Keep every number and duration exactly as written.
- Do not diagnose. Do not say what condition the person has.
- Each list item is plain text, one or two sentences, without numbering or bullets.
- If a list in the guidance is empty, return an empty list for it."""

LIST_KEYS = ("steps", "avoid", "see_doctor", "call_emergency")

# Always blocked: diagnoses, doses, drugs, vomiting advice.
BLOCKED_ALWAYS = re.compile(
    r"\b(induce vomiting|make (him|her|them|you) vomit|you (have|probably have|likely have|might have)\b|diagnos\w+|"
    r"\d+\s?(mg|ml|mcg|g|tablets?|pills?|capsules?)\b|dose|dosage|antibiotic\w*|"
    r"apply (oil|honey|turmeric|ghee))", re.I)
# Risky remedies: blocked unless the text clearly says NOT to use them (or the matching verified step uses the word).
REMEDY = re.compile(r"\b(butter|toothpaste|bleach|ice|home remed\w+)\b", re.I)
NEGATION = re.compile(r"\b(not|dont|don't|never|avoid|without|no|instead of)\b", re.I)


def safety_reason(text, emergency=False, min_len=20, max_words=110, source=None):
    """Return None if the text is safe, otherwise a short reason.
    `source` is the verified text this item was rewritten from; remedy words that the verified text itself uses
    (for example 'ice pack' in the sprain steps) are allowed."""
    if not text or not isinstance(text, str):
        return "empty reply"
    t = text.strip()
    if len(t.split()) > max_words or len(t) < min_len:
        return "wrong length"
    m = BLOCKED_ALWAYS.search(t)
    if m:
        return f"blocked phrase '{m.group(0)[:30]}'"
    for m in REMEDY.finditer(t):
        word = r"\b" + re.escape(m.group(0)) + r"\b"
        if source:
            sm = re.search(word, source, re.I)
            # allowed if the verified text itself recommends it (no warning next to it there)
            if sm and not NEGATION.search(source[max(0, sm.start() - 45):sm.start()]):
                continue
        before = t[max(0, m.start() - 45):m.start()]
        if not NEGATION.search(before):
            return f"remedy word '{m.group(0)}' without a warning"
    if emergency and not re.search(r"\b(call|emergency|ambulance|112|911|999|000|108)\b", t, re.I):
        return "emergency answer did not tell the reader to call"
    return None


def is_safe_summary(text, emergency=False):
    return safety_reason(text, emergency) is None


def extract_json(text):
    """Pull a JSON object out of a model reply (tolerates code fences and extra words)."""
    t = (text or "").strip()
    t = re.sub(r"^```(?:json)?|```$", "", t, flags=re.M).strip()
    start, end = t.find("{"), t.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        return json.loads(t[start:end + 1])
    except ValueError:
        return None


def _numbers(text):
    return set(re.findall(r"\d+", text))


def validate_answer(obj, payload):
    """Check the model's JSON against the verified guidance. Returns (answer_dict, None) or (None, reason)."""
    if not isinstance(obj, dict):
        return None, "reply was not valid JSON"
    guide = payload["guidance"]
    emergency = payload.get("emergency", False)

    answer = obj.get("answer")
    steps_source = " ".join(guide.get("steps", []))
    reason = safety_reason(answer, emergency, source=steps_source)
    if reason:
        return None, f"answer: {reason}"
    out = {"answer": answer.strip()}

    for key in LIST_KEYS:
        items, verified = obj.get(key), guide.get(key, [])
        if not isinstance(items, list) or not all(isinstance(i, str) for i in items):
            return None, f"{key}: missing or not a list"
        if len(items) != len(verified):
            return None, f"{key}: expected {len(verified)} items, got {len(items)}"
        for i, (text, src) in enumerate(zip(items, verified)):
            reason = safety_reason(text, False, min_len=5, max_words=80, source=src)
            if reason:
                return None, f"{key} #{i + 1}: {reason}"
        out[key] = [i.strip() for i in items]

    allowed = _numbers(json.dumps(guide)) | _numbers(str(payload.get("emergency_number", "")))
    produced = _numbers(out["answer"] + " " + " ".join(sum((out[k] for k in LIST_KEYS), [])))
    extra = produced - allowed
    if extra:
        return None, f"numbers not in verified text: {sorted(extra)}"
    return out, None


class LLMClient:
    def __init__(self, env=None):
        env = env if env is not None else os.environ
        self.provider = (env.get("LLM_PROVIDER") or "none").strip().lower()
        self.api_key = (env.get("LLM_API_KEY") or "").strip()
        self.model = (env.get("LLM_MODEL") or "").strip()
        self.base_url = (env.get("LLM_BASE_URL") or "").strip().rstrip("/")
        self.timeout = float(env.get("LLM_TIMEOUT") or 25)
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
            local = any(h in self.base_url for h in ("localhost", "127.0.0.1"))  # Ollama needs no key
            return bool(self.api_key) or local
        if self.provider == "anthropic":
            return bool(self.api_key)
        return False

    @property
    def label(self):
        return f"{self.provider}:{self.model}" if self.enabled else "none"

    def answer(self, query, payload):
        """Return a validated dict {answer, steps, avoid, see_doctor, call_emergency}, or None (fall back)."""
        self.last_error = None
        if not self.enabled:
            return None
        user = (f"Person's description: {query}\n\n"
                f"VERIFIED GUIDANCE (JSON):\n{json.dumps(payload, ensure_ascii=False)}")
        try:
            text = self._call(user)
        except Exception as exc:  # network error, bad key, wrong model, timeout ...
            log.warning("LLM call failed, using verified guide: %s", exc)
            self.last_error = f"call failed ({str(exc)[:140]})"
            return None
        result, reason = validate_answer(extract_json(text), payload)
        if result:
            return result
        log.warning("LLM answer rejected (%s); using verified guide.", reason)
        self.last_error = f"answer rejected: {reason}"
        return None

    def _call(self, user, system=SYSTEM_PROMPT, max_tokens=2500):
        if self.provider == "openai":
            headers = {"Content-Type": "application/json"}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            body = {"model": self.model, "temperature": 0.2, "max_tokens": max_tokens,
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
            if "gpt-oss" in self.model:
                body["reasoning_effort"] = "low"  # keep thinking short so the answer is not cut off
            r = requests.post(f"{self.base_url}/chat/completions", headers=headers, timeout=self.timeout, json=body)
            if not r.ok:
                raise RuntimeError(f"HTTP {r.status_code}: {r.text[:120]}")
            return r.json()["choices"][0]["message"]["content"]
        if self.provider == "anthropic":
            r = requests.post(f"{self.base_url}/v1/messages", timeout=self.timeout, headers={
                "x-api-key": self.api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                json={"model": self.model, "max_tokens": max_tokens, "temperature": 0.2, "system": system,
                      "messages": [{"role": "user", "content": user}]})
            if not r.ok:
                raise RuntimeError(f"HTTP {r.status_code}: {r.text[:120]}")
            return "".join(b.get("text", "") for b in r.json().get("content", []))
        raise ValueError(f"Unknown LLM_PROVIDER '{self.provider}'")
