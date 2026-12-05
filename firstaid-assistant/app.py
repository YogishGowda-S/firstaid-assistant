"""Flask backend for the First-Aid Quick-Guide Assistant."""
import logging
import os

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from database import get_conn, init_db
from llm import LLMClient
from retriever import Retriever

load_dotenv()
logging.basicConfig(level=logging.INFO)

DISCLAIMER = ("This is general first-aid information, not professional medical advice and not a diagnosis. "
              "In an emergency, call your local emergency number first.")
MAX_QUERY = 500


def create_app(db_path=None, llm=None):
    app = Flask(__name__)
    db_path = db_path or os.getenv("DATABASE_PATH", os.path.join("data", "firstaid.db"))
    init_db(db_path)
    retriever = Retriever(db_path)
    llm_client = llm if llm is not None else LLMClient()
    default_region = os.getenv("DEFAULT_REGION", "IN")
    log_queries = os.getenv("LOG_QUERIES", "true").lower() == "true"

    def numbers_for(region):
        nums = retriever.emergency_numbers()
        return nums.get(region) or nums.get(default_region) or next(iter(nums.values()))

    def log(query, status, category, emergency, mode):
        if not log_queries:
            return
        conn = get_conn(db_path)
        conn.execute("INSERT INTO query_log(query,status,category,emergency,mode) VALUES (?,?,?,?,?)",
                     (query[:MAX_QUERY], status, category, int(emergency), mode))
        conn.commit()
        conn.close()

    def base(query, status, region):
        nums = numbers_for(region)
        return {"query": query, "status": status, "mode": "basic",
                "emergency": {"active": False, "reason": None, "message": None, "numbers": nums},
                "category": None, "guidance": None, "infant_guidance": None, "default_variant": "general",
                "ai": None, "related": [], "sources": [], "message": None, "disclaimer": DISCLAIMER}

    # ------------------------------------------------------------------ pages
    @app.get("/")
    def index():
        return render_template("index.html")

    # -------------------------------------------------------------------- API
    @app.get("/api/config")
    def config():
        return jsonify({"mode": "llm" if llm_client.enabled else "basic",
                        "provider": llm_client.label, "default_region": default_region,
                        "regions": retriever.emergency_numbers(), "disclaimer": DISCLAIMER,
                        "max_query": MAX_QUERY})

    @app.get("/api/categories")
    def categories():
        return jsonify([{k: c[k] for k in ("slug", "name", "icon", "severity", "summary", "immediate_action")}
                        for c in retriever.categories.values()])

    @app.get("/api/categories/<slug>")
    def category(slug):
        if slug not in retriever.categories:
            return jsonify({"error": "Category not found."}), 404
        g = retriever.get_guide(slug)
        return jsonify({"category": g["category"], "guidance": g["guide"],
                        "infant_guidance": g["infant_guide"], "sources": g["sources"], "disclaimer": DISCLAIMER})

    @app.get("/api/faqs")
    def faqs():
        conn = get_conn(db_path)
        rows = [dict(r) for r in conn.execute("""SELECT f.question, f.answer, s.title AS source_title, s.url AS source_url
                                                  FROM faqs f LEFT JOIN sources s ON s.id = f.source_id ORDER BY f.id""")]
        conn.close()
        return jsonify(rows)

    @app.get("/api/sources")
    def sources():
        conn = get_conn(db_path)
        rows = [dict(r) for r in conn.execute("SELECT title, organization, url FROM sources ORDER BY id")]
        conn.close()
        return jsonify(rows)

    @app.get("/api/search")
    def search():
        q = (request.args.get("q") or "").strip()[:MAX_QUERY]
        if len(q) < 2:
            return jsonify({"query": q, "categories": [], "steps": [], "faqs": []})
        conn = get_conn(db_path)
        like = f"%{q}%"
        ranked = [s for s, _, _ in retriever.rank(q)]
        steps = [dict(r) for r in conn.execute("""SELECT c.slug, c.name, i.section, i.text FROM instructions i
            JOIN categories c ON c.id = i.category_id WHERE i.text LIKE ? AND i.variant='general' LIMIT 12""", (like,))]
        faq_rows = [dict(r) for r in conn.execute(
            "SELECT question, answer FROM faqs WHERE question LIKE ? OR answer LIKE ? LIMIT 5", (like, like))]
        conn.close()
        for s in steps:
            if s["slug"] not in ranked:
                ranked.append(s["slug"])
        cats = [{k: retriever.categories[s][k] for k in ("slug", "name", "icon", "summary")} for s in ranked[:6]]
        return jsonify({"query": q, "categories": cats, "steps": steps, "faqs": faq_rows})

    @app.post("/api/chat")
    def chat():
        data = request.get_json(silent=True) or {}
        query = str(data.get("message", "")).strip()
        region = str(data.get("region", default_region))
        res = base(query, "ok", region)

        if len(query) > MAX_QUERY:
            res.update(status="invalid", message=f"Please keep your description under {MAX_QUERY} characters.")
            return jsonify(res), 400
        if not any(ch.isalpha() for ch in query) or len(query) < 3:
            res.update(status="invalid", message="Please describe what happened in a few words, for example: \"burned my hand on a hot pan\".")
            return jsonify(res), 400

        nums = res["emergency"]["numbers"]
        emerg = retriever.detect_emergency(query)
        ranked = retriever.rank(query)
        age = retriever.detect_age_group(query)

        # 1. EMERGENCY FIRST - no questions, no delay.
        slug = None
        if emerg:
            top = emerg[0]
            res["emergency"].update(active=True, reason=top["reason"])
            if top["category"] == "__mental__":
                res.update(status="emergency_generic", message=(
                    "You may be in danger, or someone you are with may be. Please contact emergency services now, "
                    "or go to the nearest emergency department. If you can, stay with someone you trust. "
                    "In India you can also call Tele-MANAS on 14416 (free, 24/7). Please check that this number is current for your area."))
            elif top["category"] is None:
                res.update(status="emergency_generic", message=(
                    "This may be life-threatening, and this app has no verified step-by-step guide for it. "
                    "Do not wait. Call emergency services now, stay with the person, and follow the call-taker's instructions."))
            else:
                slug = top["category"]
        elif retriever.detect_out_of_scope(query):
            intent = retriever.detect_out_of_scope(query)
            msg = {"diagnosis": "I can't diagnose medical conditions. A doctor or nurse can examine you and tell you what is wrong. If you describe an injury, I can share first-aid steps.",
                   "dosage": "I can't give medicine doses. Please follow the instructions on the pack, or ask a pharmacist or doctor."}[intent]
            res.update(status="out_of_scope", message=msg)
            log(query, "out_of_scope", None, False, "basic")
            return jsonify(res)
        elif ranked:
            slug = ranked[0][0]
        elif retriever.detect_illness(query):
            res.update(status="out_of_scope", message=(
                "That sounds like an everyday illness rather than an injury or emergency, so I don't have a first-aid guide for it. "
                "A pharmacist or doctor can advise you. If symptoms are severe, or someone has trouble breathing, call your emergency number."))
            log(query, "out_of_scope", None, False, "basic")
            return jsonify(res)
        else:
            res.update(status="unsupported", message=(
                "I couldn't match that to a verified first-aid guide. I only cover the topics listed under Guides. "
                "If someone is in danger or you are worried, call your emergency number or speak to a doctor."))
            log(query, "unsupported", None, False, "basic")
            return jsonify(res)

        if res["status"] == "emergency_generic":
            res["emergency"]["message"] = f"Call {nums['general']} now."
            res["related"] = []  # never suggest unrelated guides during an emergency without a verified guide
            log(query, "emergency_generic", None, True, "basic")
            return jsonify(res)

        # 2. Retrieve verified guidance
        g = retriever.get_guide(slug)
        cat = g["category"]
        if cat["severity"] == "emergency" and not res["emergency"]["active"]:
            res["emergency"].update(active=True, reason="This situation can be life-threatening")
        if res["emergency"]["active"]:
            res["emergency"]["message"] = f"Call {nums['general']} now."
        res.update(category={k: cat[k] for k in ("slug", "name", "icon", "severity", "summary", "immediate_action")},
                   guidance=g["guide"], infant_guidance=g["infant_guide"], sources=g["sources"],
                   default_variant="infant" if (age == "infant" and g["infant_guide"]) else "general")
        res["related"] = [{k: retriever.categories[s][k] for k in ("slug", "name", "icon")}
                          for s, _, _ in ranked if s != slug][:3]
        res["age_group"] = age

        # 3. Optional LLM: rewrites the verified guide as the main answer (strictly validated, else fallback).
        used = res["infant_guidance"] if res["default_variant"] == "infant" else res["guidance"]
        payload = {"category": cat["name"], "emergency": res["emergency"]["active"],
                   "emergency_number": nums["general"], "age_group": age,
                   "guidance": {"steps": used["step"], "avoid": used["avoid"],
                                "see_doctor": used["see_doctor"], "call_emergency": used["emergency"]}}
        ai = llm_client.answer(query, payload)
        if ai:
            res.update(ai=ai, ai_variant=res["default_variant"], mode="llm")
        elif llm_client.enabled:
            res["ai_note"] = getattr(llm_client, "last_error", None) or "answer unavailable"
        log(query, "ok", slug, res["emergency"]["active"], res["mode"])
        return jsonify(res)

    @app.errorhandler(404)
    def nf(_):
        return jsonify({"error": "Not found."}), 404

    @app.errorhandler(500)
    def err(_):
        return jsonify({"error": "Something went wrong. If this is an emergency, call your emergency number now."}), 500

    return app


if __name__ == "__main__":
    create_app().run(host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", 5000)),
                     debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
