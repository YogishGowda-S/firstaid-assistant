"""
Retrieval layer: understands the user's text and fetches VERIFIED guidance.

Pipeline used by the app
  1. normalize()          clean the text
  2. detect_emergency()   regex rules from the database (runs FIRST, never blocked)
  3. detect_out_of_scope() diagnosis / medicine-dose requests are refused
  4. rank()               keyword match + BM25 text search -> best category
  5. get_guide()          load steps/avoid/warnings/sources from SQLite

No AI model is involved in any of these steps, so safety never depends on an LLM.
"""
import math
import re

from database import get_conn

STOP = set("""a an the and or but if of to in on at for with from by is are was were be been am i me my mine we our you your he him his
she her it its they them their this that these those there here what how do does did can could should would will just so very
really please help need want have has had got get as into out up down about than then when while t s it's im ive""".split())


def normalize(text):
    t = (text or "").lower().replace("\u2019", "'").replace("`", "'")
    t = re.sub(r"(\w)'(\w)", r"\1\2", t)          # can't -> cant
    t = re.sub(r"[^a-z0-9\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def stem(w):
    for suf, rep in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[: len(w) - len(suf)] + rep
    return w


def tokenize(text):
    return [stem(w) for w in normalize(text).split() if w not in STOP and len(w) > 1]


def _contains(seq, sub):
    n = len(sub)
    return n > 0 and any(seq[i:i + n] == sub for i in range(len(seq) - n + 1))


class Retriever:
    def __init__(self, db_path):
        self.db_path = db_path
        self.reload()

    # ------------------------------------------------------------ loading
    def reload(self):
        conn = get_conn(self.db_path)
        self.categories = {r["slug"]: dict(r) for r in conn.execute("SELECT * FROM categories ORDER BY id")}
        self.keywords = {s: [] for s in self.categories}
        for r in conn.execute("""SELECT c.slug, k.keyword, k.weight FROM category_keywords k
                                 JOIN categories c ON c.id = k.category_id"""):
            self.keywords[r["slug"]].append((tokenize(r["keyword"]), r["weight"]))
        self.rules = [(r["category_slug"], re.compile(r["pattern"], re.I), r["reason"], r["level"])
                      for r in conn.execute("SELECT * FROM emergency_rules ORDER BY id")]
        self.oos = [(r["intent"], re.compile(r["pattern"], re.I))
                    for r in conn.execute("SELECT * FROM out_of_scope_rules")]
        # BM25 corpus: one document per category
        self.docs = {}
        for slug, c in self.categories.items():
            texts = [c["name"], c["summary"], c["immediate_action"]]
            texts += [r["text"] for r in conn.execute(
                "SELECT text FROM instructions WHERE category_id=? AND section IN ('step','avoid')", (c["id"],))]
            self.docs[slug] = tokenize(" ".join(texts)) + tokenize(c["name"]) * 3
        self.avgdl = sum(len(d) for d in self.docs.values()) / max(len(self.docs), 1)
        self.df = {}
        for d in self.docs.values():
            for w in set(d):
                self.df[w] = self.df.get(w, 0) + 1
        conn.close()

    # ---------------------------------------------------------- safety
    def detect_emergency(self, text):
        """Return list of matched emergency rules (most specific first)."""
        t = normalize(text)
        hits = []
        for slug, rx, reason, level in self.rules:
            if rx.search(t):
                hits.append({"category": slug, "reason": reason, "level": level})
        # Prefer rules tied to a guide over generic ones
        hits.sort(key=lambda h: h["category"] is None)
        return hits

    def detect_out_of_scope(self, text):
        t = normalize(text)
        for intent, rx in self.oos:
            if rx.search(t):
                return intent
        return None

    ILLNESS = re.compile(
        r"\b(cold|cough|coughing|fever|flu|headache|migraine|sore throat|runny nose|stomach ?ache|"
        r"stomach pain|diarrhoea|diarrhea|nausea|vomiting|toothache|constipation|acidity|body ?ache)\b")

    def detect_illness(self, text):
        """Everyday illnesses are outside the scope of a first-aid injury guide."""
        return bool(self.ILLNESS.search(normalize(text)))

    @staticmethod
    def detect_age_group(text):
        t = normalize(text)
        if re.search(r"\b(baby|infant|newborn|\d+ months? old|months old|under (1|one) year)\b", t):
            return "infant"
        if re.search(r"\b(child|kid|toddler|son|daughter|boy|girl)\b", t):
            return "child"
        return "adult"

    # --------------------------------------------------------- ranking
    def _bm25(self, qtokens, slug):
        doc = self.docs[slug]
        n = len(self.docs)
        score, k1, b = 0.0, 1.5, 0.75
        for w in set(qtokens):
            f = doc.count(w)
            if not f:
                continue
            idf = math.log(1 + (n - self.df.get(w, 0) + 0.5) / (self.df.get(w, 0) + 0.5))
            score += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * len(doc) / self.avgdl))
        return score

    def rank(self, text):
        """Return ranked [(slug, score, keyword_hits)] with score > 0."""
        q = tokenize(text)
        if not q:
            return []
        out = []
        for slug in self.categories:
            kw = sum(w for toks, w in self.keywords[slug] if _contains(q, toks))
            bm = self._bm25(q, slug)
            if kw > 0:  # text similarity alone is not enough: avoids false matches like 'cough' -> choking
                out.append((slug, kw + 0.4 * bm, kw))
        out.sort(key=lambda x: -x[1])
        return out

    # ------------------------------------------------------- retrieval
    def get_guide(self, slug):
        conn = get_conn(self.db_path)
        c = self.categories[slug]
        guide = {"general": {"step": [], "avoid": [], "see_doctor": [], "emergency": []},
                 "infant": {"step": [], "avoid": [], "see_doctor": [], "emergency": []}}
        for r in conn.execute("""SELECT section, variant, text FROM instructions
                                 WHERE category_id=? ORDER BY variant, section, position""", (c["id"],)):
            guide[r["variant"]][r["section"]].append(r["text"])
        sources = [dict(r) for r in conn.execute("""SELECT s.title, s.organization, s.url FROM sources s
                   JOIN category_sources cs ON cs.source_id = s.id WHERE cs.category_id=? ORDER BY s.id""", (c["id"],))]
        conn.close()
        has_infant = bool(guide["infant"]["step"])
        return {"category": c, "guide": guide["general"],
                "infant_guide": guide["infant"] if has_infant else None, "sources": sources}

    def emergency_numbers(self):
        conn = get_conn(self.db_path)
        rows = {r["region_code"]: dict(r) for r in conn.execute("SELECT * FROM emergency_numbers")}
        conn.close()
        return rows