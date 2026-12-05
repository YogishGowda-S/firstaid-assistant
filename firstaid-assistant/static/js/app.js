/* First-Aid Quick Guide - front end. All text is inserted with textContent (no innerHTML) to avoid XSS. */
(() => {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const state = { config: null, region: localStorage.getItem("region"), cats: [], busy: false };

  function el(tag, props = {}, ...kids) {
    const n = document.createElement(tag);
    for (const [k, v] of Object.entries(props)) {
      if (k === "class") n.className = v;
      else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
      else if (k.startsWith("aria-")) n.setAttribute(k, String(v));
      else if (v !== false && v != null) n.setAttribute(k, v === true ? "" : v);
    }
    for (const k of kids.flat()) if (k != null) n.append(k.nodeType ? k : document.createTextNode(k));
    return n;
  }
  const api = async (url, opts) => {
    const r = await fetch(url, opts);
    let data = null;
    try { data = await r.json(); } catch (_) { /* non-JSON error */ }
    if (!data) throw new Error("The server did not respond correctly.");
    return { ok: r.ok, data };
  };

  /* ---------------- routing ---------------- */
  const routes = ["home", "ask", "guides", "emergency", "search", "faq", "about"];
  function route() {
    const [name, arg] = (location.hash.slice(1) || "home").split("/");
    const r = routes.includes(name) ? name : "home";
    routes.forEach(x => { $("#view-" + x).hidden = x !== r; });
    $$(".nav [data-route]").forEach(a => a.classList.toggle("active", a.dataset.route === r));
    if (r === "guides" && arg) openGuide(arg);
    window.scrollTo(0, 0);
  }

  /* ---------------- config / region ---------------- */
  function applyRegion() {
    const nums = state.config.regions[state.region] || Object.values(state.config.regions)[0];
    $("#sos-call").textContent = "Call " + nums.general;
    $("#sos-call").href = "tel:" + nums.general;
    $("#em-call").textContent = "Call " + nums.general;
    $("#em-call").href = "tel:" + nums.general;
    const t = el("table", {}, el("thead", {}, el("tr", {}, ["Region", "Emergency", "Ambulance", "Note"].map(h => el("th", {}, h)))),
      el("tbody", {}, Object.values(state.config.regions).map(r =>
        el("tr", {}, el("td", {}, r.region_name), el("td", {}, el("strong", {}, r.general)), el("td", {}, r.ambulance), el("td", {}, r.note || "")))));
    $("#numbers").replaceChildren(t);
  }
  async function loadConfig() {
    const { data } = await api("/api/config");
    state.config = data;
    if (!state.region || !data.regions[state.region]) state.region = data.default_region;
    const sel = $("#region");
    sel.replaceChildren(...Object.values(data.regions).map(r => el("option", { value: r.region_code }, r.region_name)));
    sel.value = state.region;
    sel.addEventListener("change", () => { state.region = sel.value; localStorage.setItem("region", state.region); applyRegion(); });
    applyRegion();
    $("#mode-badge").textContent = data.mode === "llm"
      ? `AI summaries are on (${data.provider}). Steps always come from the verified database.`
      : "Basic mode: answers come directly from the verified database. No AI key is needed.";
  }

  /* ---------------- categories ---------------- */
  const sevLabel = { minor: "Usually minor", moderate: "Can be serious", emergency: "Emergency" };
  function catCard(c) {
    return el("button", { class: "card", type: "button", onclick: () => { location.hash = "guides/" + c.slug; } },
      el("div", { class: "icon", "aria-hidden": "true" }, c.icon), el("h3", {}, c.name), el("p", {}, c.summary),
      el("span", { class: "tag " + c.severity }, sevLabel[c.severity]));
  }
  async function loadCats() {
    const { data } = await api("/api/categories");
    state.cats = data;
    $("#home-cats").replaceChildren(...data.map(catCard));
    $("#guide-cats").replaceChildren(...data.map(catCard));
    $("#chips").replaceChildren(...["Burned my hand", "Nosebleed", "Twisted ankle", "Someone is choking", "Bee sting", "Feeling faint"]
      .map(t => el("button", { class: "chip", type: "button", onclick: () => ask(t) }, t)));
  }

  /* ---------------- guide rendering (shared) ---------------- */
  function stepsList(items) { return el("ol", { class: "steps" }, items.map(t => el("li", {}, el("span", {}, t)))); }
  function panel(cls, title, items) {
    if (!items || !items.length) return null;
    return el("div", { class: "panel " + cls }, el("h3", {}, title), el("ul", {}, items.map(t => el("li", {}, t))));
  }
  function guideBody(g, immediate) {
    return [immediate ? el("p", { class: "do-first" }, immediate) : null,
      el("h2", {}, "What to do"), stepsList(g.step),
      panel("avoid", "What to avoid", g.avoid),
      panel("doctor", "See a doctor or urgent care if", g.see_doctor),
      panel("call", "Call emergency services if", g.emergency)];
  }
  function sourcesBlock(list) {
    if (!list || !list.length) return null;
    return el("div", { class: "sources" }, el("h2", {}, "Sources"),
      el("ul", {}, list.map(s => el("li", {}, el("a", { href: s.url, target: "_blank", rel: "noopener noreferrer" }, s.title), " (" + s.organization + ")"))));
  }
  function speak(text) {
    if (!("speechSynthesis" in window)) return alert("Read aloud is not supported in this browser.");
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text); u.lang = navigator.language || "en-US"; u.rate = 0.95;
    speechSynthesis.speak(u);
  }
  function plainText(d, g) {
    return [d.emergency && d.emergency.active ? `Emergency. ${d.emergency.message}` : "",
      d.category ? d.category.immediate_action : "", ...(g ? g.step.map((s, i) => `Step ${i + 1}. ${s}`) : [])].join(" ");
  }

  function renderAnswer(d) {
    const nodes = [];
    if (d.emergency.active) {
      const n = d.emergency.numbers;
      nodes.push(el("div", { class: "em-banner", role: "alert" },
        el("strong", {}, "This may be an emergency. " + (d.emergency.message || "")),
        el("span", {}, (d.emergency.reason || "") + ". "), el("a", { href: "tel:" + n.general }, "Call " + n.general),
        n.ambulance !== n.general ? ` (ambulance ${n.ambulance})` : "", ". Do not wait for more questions."));
    }
    const body = el("div", { class: "answer-body" });
    if (d.status === "ok" && d.category) {
      let variant = d.default_variant;
      const holder = el("div");
      const draw = () => {
        const g = variant === "infant" ? d.infant_guidance : d.guidance;
        const parts = [];
        if (d.infant_guidance) parts.push(el("div", { class: "tabs", role: "group", "aria-label": "Age group" },
          el("button", { type: "button", "aria-pressed": variant === "general", onclick: () => { variant = "general"; draw(); } }, "Adult or child over 1"),
          el("button", { type: "button", "aria-pressed": variant === "infant", onclick: () => { variant = "infant"; draw(); } }, "Baby under 1 year")));
        parts.push(...guideBody(g, d.category.immediate_action));
        holder.replaceChildren(...parts.filter(Boolean));
        holder.dataset.speech = plainText(d, g);
      };
      draw();
      body.append(el("h2", {}, d.category.icon + " " + d.category.name));
      let speech = () => holder.dataset.speech;
      if (d.ai) {
        const a = d.ai;
        if (d.ai_variant === "infant") body.append(el("p", { class: "muted" }, "Guidance for a baby under 1 year"));
        body.append(el("div", { class: "ai-box big" }, el("p", {}, a.answer)),
          el("h2", {}, "What to do"), stepsList(a.steps),
          panel("avoid", "What to avoid", a.avoid),
          panel("doctor", "See a doctor or urgent care if", a.see_doctor),
          panel("call", "Call emergency services if", a.call_emergency),
          el("p", { class: "muted" }, "Written by AI from the verified guide below. If anything differs, follow the verified reference."),
          el("details", { class: "ref" }, el("summary", {}, "Verified reference steps (source text)"), holder));
        const aiText = [d.emergency.active ? "Emergency. " + d.emergency.message : "", a.answer, ...a.steps.map((s, i) => `Step ${i + 1}. ${s}`)].join(" ");
        speech = () => aiText;
      } else {
        body.append(holder);
      }
      body.append(sourcesBlock(d.sources));
      if (d.related.length) body.append(el("div", { class: "related" }, el("span", {}, "Related: "),
        d.related.map(r => el("a", { class: "chip", href: "#guides/" + r.slug }, r.name))));
      nodes.push(body);
      nodes.push(el("div", { class: "answer-foot" },
        el("button", { class: "btn small ghost", type: "button", onclick: () => speak(speech()) }, "Read aloud"),
        el("button", { class: "btn small ghost", type: "button", onclick: () => speechSynthesis && speechSynthesis.cancel() }, "Stop"),
        el("span", {}, d.mode === "llm" ? "AI answer, grounded in the verified guide" : "Verified guide" + (d.ai_note ? " (AI: " + d.ai_note + ")" : "")), " · ", d.disclaimer));
    } else {
      const cls = d.status === "emergency_generic" ? "notice error" : "notice";
      body.append(el("div", { class: cls }, d.message || "Something went wrong."));
      if (d.related && d.related.length) body.append(el("div", { class: "related" }, d.related.map(r => el("a", { class: "chip", href: "#guides/" + r.slug }, r.name))));
      if (d.status === "unsupported" || d.status === "out_of_scope") body.append(el("p", {}, el("a", { href: "#guides" }, "Browse all guides")));
      nodes.push(body, el("div", { class: "answer-foot" }, d.disclaimer));
    }
    return el("article", { class: "answer" }, nodes);
  }

  /* ---------------- chat ---------------- */
  async function ask(text) {
    text = (text || "").trim();
    if (!text || state.busy) return;
    if (location.hash !== "#ask") location.hash = "ask";
    const chat = $("#chat");
    $(".empty", chat)?.remove();
    chat.append(el("div", { class: "msg-user" }, text));
    const wait = el("div", { class: "typing", role: "status", "aria-label": "Finding guidance" }, el("i"), el("i"), el("i"));
    chat.append(wait);
    wait.scrollIntoView({ behavior: "smooth", block: "center" });
    state.busy = true; $$("[data-ask] .primary").forEach(b => (b.disabled = true));
    try {
      const { data } = await api("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, region: state.region }) });
      wait.replaceWith(data.error ? el("div", { class: "notice error" }, data.error) : renderAnswer(data));
    } catch (e) {
      wait.replaceWith(el("div", { class: "notice error", role: "alert" },
        "Could not reach the server. If this is an emergency, call " + (state.config ? state.config.regions[state.region].general : "your emergency number") + " now."));
    } finally {
      state.busy = false; $$("[data-ask] .primary").forEach(b => (b.disabled = false));
      chat.lastElementChild.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }
  $$("[data-ask]").forEach(f => f.addEventListener("submit", e => {
    e.preventDefault();
    const ta = $("textarea", f); const v = ta.value; ta.value = ""; ask(v);
  }));
  $$("[data-ask] textarea").forEach(ta => ta.addEventListener("keydown", e => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); ta.form.requestSubmit(); }
  }));

  /* ---------------- voice input ---------------- */
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  $$("[data-mic]").forEach(btn => {
    if (!SR) { btn.disabled = true; btn.title = "Voice input is not supported in this browser (try Chrome or Edge)."; btn.textContent = "Voice unavailable"; return; }
    btn.addEventListener("click", () => {
      const ta = $("textarea", btn.closest("form"));
      const rec = new SR(); rec.lang = navigator.language || "en-US"; rec.interimResults = false;
      btn.classList.add("listening"); btn.textContent = "Listening...";
      const stop = () => { btn.classList.remove("listening"); btn.textContent = "Speak"; };
      rec.onresult = e => { ta.value = (ta.value + " " + e.results[0][0].transcript).trim(); };
      rec.onerror = e => { stop(); alert("Voice input failed: " + e.error + ". You can type instead."); };
      rec.onend = stop;
      try { rec.start(); } catch (_) { stop(); }
    });
  });

  /* ---------------- guides page ---------------- */
  async function openGuide(slug) {
    const box = $("#guide-detail");
    box.replaceChildren(el("div", { class: "typing" }, el("i"), el("i"), el("i")));
    const { ok, data } = await api("/api/categories/" + encodeURIComponent(slug));
    if (!ok) return box.replaceChildren(el("div", { class: "notice error" }, data.error || "Guide not found."));
    const c = data.category; let variant = "general";
    const holder = el("div");
    const draw = () => {
      const g = variant === "infant" ? data.infant_guidance : data.guidance;
      holder.replaceChildren(...[data.infant_guidance ? el("div", { class: "tabs" },
        el("button", { type: "button", "aria-pressed": variant === "general", onclick: () => { variant = "general"; draw(); } }, "Adult or child over 1"),
        el("button", { type: "button", "aria-pressed": variant === "infant", onclick: () => { variant = "infant"; draw(); } }, "Baby under 1 year")) : null,
        ...guideBody(g, c.immediate_action)].filter(Boolean));
    };
    draw();
    box.replaceChildren(el("article", { class: "answer", id: "guide-open" },
      c.severity === "emergency" ? el("div", { class: "em-banner" }, el("strong", {}, "This can be life-threatening. Call your emergency number first.")) : null,
      el("div", { class: "answer-body" }, el("h2", {}, c.icon + " " + c.name), holder, sourcesBlock(data.sources)),
      el("div", { class: "answer-foot" }, data.disclaimer)));
    $("#guide-open").scrollIntoView({ behavior: "smooth" });
  }

  /* ---------------- search / faq / about ---------------- */
  $("#search-form").addEventListener("submit", async e => {
    e.preventDefault();
    const q = $("#search-input").value.trim(); const out = $("#search-results");
    if (q.length < 2) return out.replaceChildren(el("p", { class: "empty" }, "Type at least 2 letters."));
    const { data } = await api("/api/search?q=" + encodeURIComponent(q));
    const parts = [];
    if (data.categories.length) parts.push(el("h2", {}, "Guides"), el("div", { class: "grid" }, data.categories.map(c =>
      el("button", { class: "card", type: "button", onclick: () => { location.hash = "guides/" + c.slug; } }, el("div", { class: "icon" }, c.icon), el("h3", {}, c.name), el("p", {}, c.summary)))));
    if (data.steps.length) parts.push(el("h2", {}, "Matching steps"), ...data.steps.map(s => el("div", { class: "hit" }, el("strong", {}, s.name + ": "), s.text)));
    if (data.faqs.length) parts.push(el("h2", {}, "Questions"), ...data.faqs.map(f => el("div", { class: "hit" }, el("strong", {}, f.question), el("br"), f.answer)));
    out.replaceChildren(...(parts.length ? parts : [el("p", { class: "notice" }, "No matches. Try a simpler word such as \"burn\" or \"bleeding\", or ask the assistant.")]));
  });
  async function loadStatic() {
    const [faqs, srcs] = await Promise.all([api("/api/faqs"), api("/api/sources")]);
    $("#faq-list").replaceChildren(...faqs.data.map(f => el("details", {}, el("summary", {}, f.question), el("p", {}, f.answer),
      f.source_url ? el("p", { class: "sources" }, "Source: ", el("a", { href: f.source_url, target: "_blank", rel: "noopener noreferrer" }, f.source_title)) : null)));
    $("#about-sources").replaceChildren(...srcs.data.map(s => el("li", {}, el("a", { href: s.url, target: "_blank", rel: "noopener noreferrer" }, s.title), " (" + s.organization + ")")));
  }

  /* ---------------- start ---------------- */
  $("#chat").append(el("p", { class: "empty" }, "Describe what happened below. For example: \"my baby is choking\" or \"I cut my finger with a knife\"."));
  window.addEventListener("hashchange", route);
  Promise.all([loadConfig(), loadCats(), loadStatic()]).catch(() => {
    $("#main").prepend(el("div", { class: "notice error", role: "alert" }, "Could not load app data. Check that the server is running. If this is an emergency, call your emergency number now."));
  }).finally(route);
})();
