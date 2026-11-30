# First-Aid Quick-Guide Assistant (P09)

A safety-first web app that turns a plain-language description of an injury ("my son burned his hand on a hot pan")
into numbered first-aid steps, taken from a verified knowledge base, with sources and emergency escalation.

**Works without any API key.** An AI model is optional and can only rewrite verified steps as a short summary.

> **Disclaimer:** general first-aid information only. Not medical advice, not a diagnosis, not a substitute for emergency services or a first-aid course.

---

## 1. Folder structure

```
firstaid-assistant/
├── app.py              Flask server + API + chat pipeline
├── retriever.py        Emergency detection, category matching (keywords + BM25), guide retrieval
├── llm.py              Optional, provider-independent LLM client + output safety filter
├── database.py         SQLite schema + loader
├── seed_data.py        THE KNOWLEDGE BASE (categories, steps, sources, rules, FAQs)
├── init_db.py          Creates the database: python init_db.py --reset
├── requirements.txt    .env.example    README.md
├── templates/index.html            single-page UI
├── static/css/style.css  static/js/app.js
├── tests/test_scenarios.py         42 automated tests
└── data/firstaid.db                created automatically
```

## 2. Install (step by step)

1. Install **Python 3.10+** from python.org (tick "Add to PATH" on Windows).
2. Open a terminal in the project folder.
3. Create a virtual environment:
   - Windows: `python -m venv venv` then `venv\Scripts\activate`
   - Mac/Linux: `python3 -m venv venv` then `source venv/bin/activate`
4. Install packages: `pip install -r requirements.txt`
5. Create your settings file: copy `.env.example` to `.env` (Windows: `copy .env.example .env`).
   Set `DEFAULT_REGION` (IN, UK, US, EU, AU). Leave `LLM_PROVIDER=none` for now.

## 3. Run

```
python init_db.py --reset     # optional; the app also creates the DB on first start
python app.py
```
Open **http://127.0.0.1:5000**. Basic mode is active, which is fully functional.

## 4. Optional: turn on AI summaries

Edit `.env` (never put keys in frontend code):

| Provider | Settings |
|---|---|
| OpenAI | `LLM_PROVIDER=openai`, `LLM_API_KEY=sk-...` |
| Anthropic | `LLM_PROVIDER=anthropic`, `LLM_API_KEY=...` |
| **Free, local (Ollama)** | install Ollama, run `ollama pull llama3.2`, then `LLM_PROVIDER=openai`, `LLM_BASE_URL=http://localhost:11434/v1`, `LLM_MODEL=llama3.2` |
| Groq / OpenRouter / others | `LLM_PROVIDER=openai` + their `LLM_BASE_URL`, key and model |

Restart the app. The Home page badge shows "AI summaries are on". Model names change over time; check your provider's docs.

## 5. Testing

```
python -m pytest -v
```
The 42 tests cover: minor cuts, burns, nosebleeds, sprains, fainting, fractures, stings, heat; **emergencies** (choking, unconsciousness, severe bleeding, allergic reaction, heatstroke, open fracture); generic emergencies (chest pain, stroke, poisoning, seizure, self-harm); baby choking; regional numbers; invalid, too-long and unsupported questions; refusal of diagnosis and dosage; and the LLM path (safe output used, unsafe output rejected, provider failure falls back).

Manual checks to try in the browser: "I burned my hand", "my nose is bleeding", "he is unconscious", "my baby is choking", "bee sting and his tongue is swollen", "what is the capital of France", "asdfgh".

**Honest testing status:** the backend, API and logic are covered by automated tests. The browser UI (layout, voice input, read-aloud) was only syntax-checked in the build environment, not opened in a real browser. Test it on your machine in Chrome or Edge (voice input needs one of these) and on a phone-size window before your evaluation.

## 6. Architecture

```
Browser (HTML/CSS/JS, Web Speech API)
      │  POST /api/chat
      ▼
Flask (app.py)
  1 validate input
  2 retriever.detect_emergency()   regex rules from DB  ── always first, no AI
  3 retriever.detect_out_of_scope() refuses diagnosis / medicine doses
  4 retriever.rank()               keyword weights + BM25 over the knowledge base
  5 retriever.get_guide()          steps, avoid, warning signs, sources from SQLite
  6 llm.summarise() (optional)     short summary of step 5 only, then is_safe_summary() filter
  7 JSON response ─────────────►  UI shows banner → steps → avoid → warnings → sources
```
Database tables: `categories`, `category_keywords`, `instructions`, `sources`, `category_sources`, `emergency_rules`, `out_of_scope_rules`, `emergency_numbers`, `faqs`, `query_log`.

### Why this is real AI-assisted retrieval, not a canned chatbot
- Free-text input is understood by tokenising, stemming, weighted keyword matching and BM25 ranking over the knowledge base, so many phrasings map to the right guide.
- Optional RAG-style step: the LLM receives the retrieved guide and rewrites it. It is prompted to use only that text, and its output is rejected if it contains doses, diagnoses, banned remedies or lacks a call-for-help in emergencies.
- Unmatched questions get an honest "no verified guide" reply instead of invented advice.

## 7. Safety design (explain this to faculty)

- Emergency detection is deterministic and runs before everything else. It never asks questions first.
- LLM cannot override verified steps: steps are always read from the database and shown unchanged.
- No diagnosis, no medicine doses (refused), no home remedies, vomiting or moving injured people unless the guide says so.
- Generic emergencies without a verified guide (chest pain, stroke, poisoning, seizure, drowning, self-harm) only advise calling emergency services. No steps are invented.
- Over-triage is deliberate: words like "not breathing" or "collapsed" trigger the emergency banner even in ambiguous sentences, because a false alarm is safer than a missed one.
- Visible disclaimers on every answer, and a persistent emergency bar with a one-tap call link.

## 8. Limitations (be upfront about these)

1. **Verify the content.** `seed_data.py` summarises published guidance from NHS, British Red Cross, St John Ambulance, WHO and Better Health Victoria. Source links point to each organisation's main first-aid pages. Before your demo, check every guide against the linked pages and adjust wording. Guidelines differ slightly by country (for example, UK back-blows-first versus other national protocols). Have a qualified first-aid trainer review it if possible.
2. Keyword matching can misread unusual phrasing, negation ("not bleeding") or multi-injury descriptions. The top match is shown with related guides.
3. Child and baby coverage is limited to baby choking steps; other cases tell users to call emergency services.
4. The Tele-MANAS number (India, 14416) and emergency numbers should be re-checked before use.
5. Question logging stores only the text and category. Set `LOG_QUERIES=false` to disable it.
6. Development server only. For real deployment use gunicorn behind HTTPS and add rate limiting.

## 9. Future enhancements

Multilingual UI (Hindi, Kannada, etc.); embedding-based retrieval; offline PWA; location-based nearest hospital; photo input for wounds with strict safeguards; admin panel for clinicians to review content; CPR metronome; rate limiting and analytics dashboard; clinical review workflow with version history for each guide.

## 10. Quick demo script

1. Show the persistent emergency bar and region switch.
2. Ask "I burned my hand on a hot pan" → steps, avoid, sources.
3. Ask "my baby is choking" → emergency banner, baby tab.
4. Ask "I have chest pain" → no invented steps, call now.
5. Ask "what is the capital of France" → honest refusal.
6. Show `seed_data.py` and the DB to explain grounding; run `python -m pytest`.
