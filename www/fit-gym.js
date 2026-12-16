/* FIT gym — 2026-12-16, след тренировка в залата:
   • Маршрут с картинки: подредените уреди се виждат като карти с картинка — твоя снимка на уреда (от скенера или
     „📷 Моя снимка“) или ясна рисунка на машината. Не търсиш в интернет как изглежда.
   • Килограмите от миналия път по упражнение са заложени в серията; ±1 / ±5, „↺ като миналия път“ и въвеждане с пръст.
   • Сигнали: глас („Време е. Серия 3. Лег преса, 40 килограма.“), 3-2-1 бипове, „още 10 секунди“, по-силна вибрация.
   • Часовник: телефонът проверява дали FIT е на часовника и го отваря сам при старт; бутон „Отвори на часовника“.
   Чистата част (рисунки, текст за гласа, ключове) е тествана в tools/test_gym.mjs. */
(function (root) {
  "use strict";
  const FG = {};

  /* ---------- рисунки на уредите (64×64, бели линии върху цвета на мускулната група) ---------- */
  const ICON = {
    legpress: '<path d="M6 56h52"/><path d="M12 52l9-20M12 52h15"/><path d="M28 52L52 22"/><path d="M43 23l11 10"/><circle cx="19" cy="24" r="4"/><path d="M22 32l13 5 6-8"/>',
    lat: '<path d="M14 56V8h36v48"/><circle cx="32" cy="11" r="3"/><path d="M32 14v9"/><path d="M19 23h26"/><path d="M24 46h16M24 38h16M32 46v10"/>',
    row: '<path d="M6 54h52"/><path d="M10 44h18M19 44v10"/><path d="M50 54V32"/><path d="M30 38h18"/><path d="M30 33v10"/><path d="M50 32l6-8"/>',
    cable: '<path d="M10 56V8M54 56V8M6 56h52"/><circle cx="12" cy="14" r="3"/><circle cx="52" cy="14" r="3"/><path d="M14 16l14 18M50 16L36 34"/><circle cx="28" cy="36" r="2.5"/><circle cx="36" cy="36" r="2.5"/>',
    smith: '<path d="M16 56V8M48 56V8M12 8h40M8 56h48"/><path d="M8 28h48"/><rect x="5" y="22" width="5" height="12" rx="1"/><rect x="54" y="22" width="5" height="12" rx="1"/>',
    db: '<path d="M19 20h26"/><rect x="11" y="12" width="8" height="16" rx="2"/><rect x="45" y="12" width="8" height="16" rx="2"/><path d="M8 42h48M15 42v12M49 42v12"/>',
    pec: '<path d="M24 46h16M32 46v10M24 56h16"/><path d="M32 46V14"/><path d="M32 20H12v15M32 20h20v15"/>',
    curl: '<path d="M8 34h38M14 34v18M40 34v18M6 52h48"/><circle cx="51" cy="30" r="4.5"/><path d="M46 34l3-2"/><path d="M8 29h7"/>',
    ext: '<path d="M10 40h22M13 40V15M30 40v14M8 56h38"/><circle cx="33" cy="40" r="3"/><path d="M35 41l12 7"/><circle cx="51" cy="50" r="4.5"/>',
    chest: '<path d="M14 44h18M22 44v12M10 56h26"/><path d="M16 44V14"/><path d="M16 26h28M16 34h28"/><path d="M45 21v17"/>',
    abs: '<path d="M10 54L40 20M8 56h44M46 56L41 22"/><circle cx="42" cy="17" r="4.5"/><path d="M13 49h11"/>',
    tread: '<rect x="6" y="43" width="48" height="7" rx="3.5"/><path d="M50 43L44 15M37 13h13"/><path d="M8 56h48"/>',
    bike: '<path d="M19 17h11M25 17v21M25 38l17-14M39 17h9M44 17v7"/><circle cx="40" cy="44" r="8"/><path d="M12 56h40"/>',
    ellip: '<path d="M8 54h48M48 54L42 13"/><path d="M42 13l-8 21M42 13L28 30"/><path d="M13 46h12M29 50h12"/><circle cx="50" cy="45" r="5"/>',
    _strength: '<path d="M14 32h36"/><rect x="6" y="22" width="8" height="20" rx="2"/><rect x="50" y="22" width="8" height="20" rx="2"/>',
    _cardio: '<path d="M32 50S10 37 10 23a11 11 0 0 1 22-3 11 11 0 0 1 22 3c0 14-22 27-22 27z"/><path d="M14 31h10l4-7 5 13 4-6h13"/>',
    _mobility: '<circle cx="32" cy="12" r="5"/><path d="M32 18v18M32 24L14 16M32 24l18-8M32 36l-12 18M32 36l12 18"/>',
    _body: '<circle cx="32" cy="11" r="5"/><path d="M32 17v20M20 26h24M32 37l-9 18M32 37l9 18"/>',
  };
  const GCOL = { legs: "#2340E8", back: "#0E8F6A", chest: "#E0661B", shoulders: "#8A3FFC", arms: "#C2185B", core: "#A07400", cardio: "#D32F2F", mobility: "#00838F" };
  function iconKey(machineId, group) {
    const id = String(machineId || "");
    if (ICON[id] && id[0] !== "_") return id;
    if (/^bw-/.test(id)) return group === "cardio" ? "_cardio" : group === "mobility" ? "_mobility" : "_body";
    return group === "cardio" ? "_cardio" : group === "mobility" ? "_mobility" : "_strength";
  }
  function svg(machineId, group) {
    return '<svg viewBox="0 0 64 64" width="100%" height="100%" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + ICON[iconKey(machineId, group)] + "</svg>";
  }
  FG.iconKey = iconKey; FG.svg = svg; FG.color = (g) => GCOL[g] || "#37474F";

  /* ---------- текст за гласа ---------- */
  function kgWords(kg) { const v = Math.round((+kg || 0) * 2) / 2; return (v % 1 ? String(v).replace(".", ",") : String(v)) + " килограма"; }
  function cueText(kind, o) {
    o = o || {};
    const name = o.name || "следващия уред";
    if (kind === "end") return "Време е. Серия " + (o.setNo || 1) + ". " + name + (o.kg > 0 && !o.cardio ? ", " + kgWords(o.kg) : "") + ".";
    if (kind === "warn") return "Още 10 секунди.";
    if (kind === "next") return "Следва " + name + (o.kg > 0 && !o.cardio ? ", " + kgWords(o.kg) : "") + ".";
    if (kind === "done") return "Браво! Всички уреди са готови.";
    return "";
  }
  FG.cueText = cueText; FG.kgWords = kgWords;

  if (typeof document === "undefined") { root.FITGym = FG; return; } // тестове в Node

  /* ---------- сигнали ---------- */
  let actx = null;
  function audio() {
    try { if (!actx) actx = new (window.AudioContext || window.webkitAudioContext)(); if (actx.state === "suspended") actx.resume(); } catch (e) { actx = null; }
    return actx;
  }
  document.addEventListener("pointerdown", () => audio(), { passive: true });
  function beep(freq, ms, vol) {
    const a = audio(); if (!a) return;
    try {
      const o = a.createOscillator(), g = a.createGain();
      o.type = "sine"; o.frequency.value = freq; g.gain.value = 0.0001;
      o.connect(g); g.connect(a.destination);
      const t = a.currentTime; g.gain.exponentialRampToValueAtTime(vol || 0.5, t + 0.01); g.gain.exponentialRampToValueAtTime(0.0001, t + ms / 1000);
      o.start(t); o.stop(t + ms / 1000 + 0.05);
    } catch (e) {}
  }
  function sig() { const p = P(); const d = { voice: true, beep: true, vib: true }; return p ? Object.assign(d, p.sig || {}) : d; }
  const nativeAlerts = () => { try { return NATIVE && !!WB(); } catch (e) { return false; } };
  function vib(p) { try { if (sig().vib && navigator.vibrate) navigator.vibrate(p); } catch (e) {} }
  let ttsOk = true;
  async function say(text) {
    if (!text || !sig().voice) return false;
    const T = Plug("TextToSpeech");
    if (T && ttsOk) {
      try { await T.speak({ text, lang: "bg-BG", rate: 1.0, pitch: 1.0, volume: 1.0, category: "playback" }); return true; }
      catch (e) { ttsOk = false; }
    }
    try {
      if (window.speechSynthesis && window.SpeechSynthesisUtterance) {
        const u = new SpeechSynthesisUtterance(text); u.lang = "bg-BG"; u.rate = 1;
        const v = speechSynthesis.getVoices().find((x) => /^bg/i.test(x.lang)); if (v) u.voice = v;
        speechSynthesis.cancel(); speechSynthesis.speak(u); return true;
      }
    } catch (e) {}
    return false;
  }
  FG.say = say;

  function curInfo(s) {
    const e = s.exercises.find((x) => x.id === s.activeExerciseId) || s.exercises[0]; if (!e) return {};
    const done = FC.completedSets(s, e.id), prev = done[done.length - 1];
    return { e, name: String(e.machineId).startsWith("bw-") ? e.name : (e.machine || e.name), setNo: done.length + 1,
      kg: prev ? prev.weightKg : e.targetKg, cardio: e.group === "cardio" || e.group === "mobility" };
  }
  /** Краят на почивката (вика се от екрана „Тренировка на живо“). */
  FG.restEnd = function () {
    const s = liveSession(); if (!s) return;
    if (s.restUntil) { if (mark.end === s.restUntil) return; mark.end = s.restUntil; }
    const c = curInfo(s);
    if (!nativeAlerts()) { vib([500, 150, 500, 150, 800]); if (sig().beep) { beep(880, 450, 0.6); } }
    say(cueText("end", c));
  };
  function restEndOnce() { FG.restEnd(); }

  /* пазач: 10 сек, 3-2-1, смяна на уред, всичко готово — следи тренировката независимо от екрана */
  let mark = {};
  function watchdog() {
    let s = null; try { s = P() ? liveSession() : null; } catch (e) {}
    if (!s || s.state !== "active") { mark = {}; return; }
    const act = FC.activeSet(s);
    const left = s.restUntil && !act ? (Date.parse(s.restUntil) - Date.now()) / 1000 : -1;
    const rk = s.restUntil || "";
    if (left > 0) {
      if (left <= 10.3 && left > 9 && mark.warn !== rk) { mark.warn = rk; if (!nativeAlerts()) vib([140, 120, 140]); if (!say(cueText("warn")) && sig().beep) beep(660, 160, 0.4); }
      [3, 2, 1].forEach((n) => { if (left <= n + 0.15 && left > n - 0.85 && mark["b" + n] !== rk) { mark["b" + n] = rk; if (sig().beep) beep(n === 1 ? 990 : 770, 140, 0.45); } });
    } else if (rk && !act && left > -5) restEndOnce(); // почивката свърши, докато си на друг екран
    // смяна на уред след последната серия (FIT води) или с глас/бутон
    const c = curInfo(s);
    if (!act && c.e && mark.ex !== c.e.id) {
      if (mark.ex && !(left > 0)) say(cueText("next", c)); // по време на почивка името идва с „Време е“
      mark.ex = c.e.id;
    }
    const all = s.exercises.length && s.exercises.every((x) => FC.completedSets(s, x.id).length >= x.targetSets);
    if (all && !mark.all) { mark.all = true; say(cueText("done")); if (sig().beep) { beep(784, 160, 0.4); setTimeout(() => beep(1047, 260, 0.45), 180); } }
    if (!all) mark.all = false;
    if (act && mark.set !== act.id) { mark.set = act.id; if (sig().beep) beep(520, 90, 0.35); }
  }

  /* ---------- лични снимки на уредите ---------- */
  function photos() { const p = P(); if (!p) return {}; p.mphoto = p.mphoto || {}; return p.mphoto; }
  async function thumb(file) {
    const url = URL.createObjectURL(file);
    try {
      const img = await new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = url; });
      const side = 240, k = Math.max(side / img.naturalWidth, side / img.naturalHeight);
      const w = img.naturalWidth * k, h = img.naturalHeight * k;
      const c = document.createElement("canvas"); c.width = side; c.height = side;
      c.getContext("2d").drawImage(img, (side - w) / 2, (side - h) / 2, w, h);
      return c.toDataURL("image/jpeg", 0.7);
    } finally { URL.revokeObjectURL(url); }
  }
  async function savePhoto(machineId, file) {
    if (!machineId || !file) return;
    try {
      const d = await thumb(file); const m = photos(); m[machineId] = d;
      const keys = Object.keys(m); if (keys.length > 40) delete m[keys[0]];
      save();
    } catch (e) { toast("Снимка", "Не успях да запазя снимката — опитай с друга."); }
  }
  FG.pic = function (machineId, group, cls) {
    const ph = photos()[machineId];
    if (ph) return `<span class="fg-pic ${cls || ""}" style="background:#111"><img src="${ph}" alt=""></span>`;
    return `<span class="fg-pic ${cls || ""}" style="background:${FG.color(group)}">${svg(machineId, group)}</span>`;
  };
  function pickPhoto(machineId, then) {
    const i = document.createElement("input"); i.type = "file"; i.accept = "image/*"; i.setAttribute("capture", "environment");
    i.onchange = async () => { const f = i.files && i.files[0]; if (f) { await savePhoto(machineId, f); toast("Запазено ✓", "Така ще виждаш уреда в маршрута."); then && then(); } };
    i.click();
  }

  /* ---------- стилове ---------- */
  const css = `
  .fg-pic{display:inline-flex;align-items:center;justify-content:center;border-radius:14px;overflow:hidden;flex:0 0 auto;width:64px;height:64px;padding:8px;box-sizing:border-box}
  .fg-pic img{width:100%;height:100%;object-fit:cover;border-radius:10px}
  .fg-pic.big{width:100%;height:150px;padding:18px;border-radius:18px}.fg-pic.big img{border-radius:12px}.fg-pic.big svg{max-width:130px}
  .fg-pic.mid{width:76px;height:76px;padding:10px}
  .fg-route-h{display:flex;justify-content:space-between;align-items:baseline;gap:8px;margin:2px 0 -4px}
  .fg-route{display:flex;gap:10px;overflow-x:auto;padding:4px 2px 8px;scroll-snap-type:x mandatory}
  .fg-stop{position:relative;flex:0 0 112px;scroll-snap-align:start;display:flex;flex-direction:column;align-items:center;gap:6px;padding:10px 8px;border-radius:18px;border:2px solid var(--line);background:var(--surface);text-align:center;font:inherit;color:inherit}
  .fg-stop[aria-current=true]{border:3px solid var(--accent);box-shadow:0 6px 18px rgba(35,64,232,.25)}
  .fg-stop.done{opacity:.55}.fg-stop.done .fg-pic::after{content:"✓";position:absolute;top:14px;right:16px;background:#0FA958;color:#fff;border-radius:50%;width:24px;height:24px;font:900 15px/24px system-ui}
  .fg-stop b{font-size:13px;line-height:1.15;max-height:2.3em;overflow:hidden}
  .fg-stop .fg-n{position:absolute;top:6px;left:8px;background:var(--ink,#111);color:var(--bg,#fff);border-radius:10px;min-width:22px;height:22px;font:900 13px/22px system-ui}
  .fg-stop small{font:800 12px ui-monospace,monospace;color:var(--muted)}
  .fg-hero{position:relative;margin-bottom:6px}.fg-hero .fg-ph{position:absolute;right:8px;bottom:8px;border:0;border-radius:12px;padding:8px 12px;font-weight:800;background:rgba(0,0,0,.6);color:#fff}
  .fg-kg{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin:-2px 0 6px}
  .fg-kg button{border:1px solid var(--line);background:var(--surface-2);border-radius:14px;min-height:48px;min-width:56px;padding:0 12px;font:800 16px system-ui;color:inherit}
  .fg-kg .fg-last{flex-basis:100%;background:transparent;border-style:dashed;font-size:15px}
  #lvKg.fg-tap{text-decoration:underline dotted;cursor:pointer}
  .fg-sig{border:0;background:var(--surface-2);border-radius:12px;padding:8px 10px;font-size:18px}`;

  /* ---------- „Тренировка на живо“: маршрут с картинки, снимка на уреда, килограми ---------- */
  function enhanceLive() {
    const v = $("#v-live"); const s = liveSession(); if (!v || !s) return;
    const act = FC.activeSet(s);
    const e = s.exercises.find((x) => x.id === s.activeExerciseId) || s.exercises[0]; if (!e) return;
    // 1) маршрут
    const chips = v.querySelector("[data-lx]") && v.querySelector("[data-lx]").parentElement;
    if (chips) {
      const left = s.exercises.filter((x) => FC.completedSets(s, x.id).length < x.targetSets).length;
      const html = `<div class="fg-route-h"><p class="eyebrow" style="margin:0">Твоят маршрут · ${s.exercises.length} уреда</p><span class="muted" style="font-size:13px">${left ? "остават " + left : "всичко ✓"}</span></div>
        <div class="fg-route" role="list">${s.exercises.map((x, i) => { const c = FC.completedSets(s, x.id); const nm = String(x.machineId).startsWith("bw-") ? x.name : (x.machine || x.name); const kg = c.length ? c[c.length - 1].weightKg : x.targetKg; const cardio = x.group === "cardio" || x.group === "mobility";
          return `<button class="fg-stop ${c.length >= x.targetSets ? "done" : ""}" type="button" role="listitem" data-lx="${x.id}" aria-current="${x.id === e.id}" ${act ? "disabled" : ""}><span class="fg-n">${i + 1}</span>${FG.pic(x.machineId, x.group, "mid")}<b>${esc(nm)}</b><small>${c.length}/${x.targetSets}${!cardio && kg ? " · " + kg + " kg" : ""}</small></button>`; }).join("")}</div>`;
      chips.insertAdjacentHTML("afterend", html); chips.remove();
      v.querySelectorAll(".fg-stop[data-lx]").forEach((b) => (b.onclick = () => { if (b.dataset.lx !== e.id) { liveDo({ type: "SWITCH_EXERCISE", exerciseId: b.dataset.lx }); rLive(); } }));
      const cur = v.querySelector(".fg-stop[aria-current=true]"); if (cur) try { cur.scrollIntoView({ block: "nearest", inline: "center" }); } catch (x) {}
    }
    // 2) голяма картинка на уреда, с „моя снимка“
    const card = v.querySelector(".live-card");
    if (card && !card.querySelector(".fg-hero")) {
      const has = !!photos()[e.machineId];
      card.insertAdjacentHTML("afterbegin", `<div class="fg-hero">${FG.pic(e.machineId, e.group, "big")}${String(e.machineId).startsWith("bw-") ? "" : `<button class="fg-ph" type="button" id="fgPh">📷 ${has ? "Смени снимката" : "Моя снимка на уреда"}</button>`}</div>`);
      const ph = $("#fgPh"); if (ph) ph.onclick = () => pickPhoto(e.machineId, rLive);
    }
    // 3) килограми: миналия път, ±1/±5, въвеждане
    const kgEl = $("#lvKg");
    if (kgEl && !v.querySelector(".fg-kg")) {
      const last = FC.lastFor(wk().sessions.filter((z) => z.id !== s.id), e.machineId, e.name);
      const st = kgEl.closest(".stepper");
      const set = (val) => { liveKg = Math.max(0, Math.round(val * 2) / 2); kgEl.textContent = liveKg + " kg"; };
      st.insertAdjacentHTML("afterend", `<div class="fg-kg">${[-5, -1, 1, 5].map((d) => `<button type="button" data-fgk="${d}">${d > 0 ? "+" : "−"}${Math.abs(d)}</button>`).join("")}
        ${last ? `<button type="button" class="fg-last" id="fgLast">↺ Миналия път: ${last.weightKg} kg × ${last.reps}${last.at ? " · " + new Date(last.at).toLocaleDateString("bg-BG", { day: "numeric", month: "numeric" }) : ""}</button>` : ""}</div>`);
      v.querySelectorAll("[data-fgk]").forEach((b) => (b.onclick = () => set(liveKg + +b.dataset.fgk)));
      const lb = $("#fgLast"); if (lb) lb.onclick = () => { set(last.weightKg); liveReps = last.reps; const r = $("#lvReps"); if (r) r.textContent = liveReps; };
      kgEl.classList.add("fg-tap"); kgEl.title = "Докосни, за да въведеш";
      kgEl.onclick = () => sheet(`<div class="grab"></div><p class="eyebrow">Тежест</p><div class="h2">Колко килограма?</div>
          <input class="in" id="fgKgIn" type="number" inputmode="decimal" step="0.5" value="${liveKg}" style="font-size:28px;text-align:center">
          <button class="btn block" id="fgKgOk" type="button">Готово</button><button class="btn ghost block" data-close type="button">Затвори</button>`, (h) => {
        const inp = $("#fgKgIn"); setTimeout(() => { try { inp.focus(); inp.select(); } catch (x) {} }, 80);
        const ok = () => { const n = parseFloat(String(inp.value).replace(",", ".")); if (!isNaN(n)) set(n); closeSheet(); };
        $("#fgKgOk").onclick = ok; inp.onkeydown = (ev) => { if (ev.key === "Enter") ok(); };
      });
    }
    // 4) бутон за сигналите
    const clock = $("#lvClock");
    if (clock && !$("#fgSig")) {
      const g = sig();
      clock.insertAdjacentHTML("afterend", `<button class="fg-sig" id="fgSig" type="button" aria-label="Сигнали">${g.voice ? "🔊" : g.beep ? "🔔" : "🔕"}</button>`);
      $("#fgSig").onclick = sigSheet;
    }
  }
  function sigSheet() {
    const draw = () => { const g = sig();
      sheet(`<div class="grab"></div><p class="eyebrow">Сигнали в залата</p><div class="h2">Как да те викам?</div>
        <div class="chips">${[["voice", "🔊 Глас"], ["beep", "🔔 Бипове 3-2-1"], ["vib", "📳 Вибрация"]].map(([k, n]) => `<button class="chip" type="button" data-sg="${k}" aria-pressed="${g[k]}">${n}</button>`).join("")}</div>
        <p class="muted" style="margin:0">Гласът казва серията, уреда и килограмите. „Още 10 секунди“ преди края на почивката. На часовника — силна вибрация.</p>
        <button class="btn block" id="sgTest" type="button">Пробвай</button><button class="btn ghost block" data-close type="button">Готово</button>`, (h) => {
        h.querySelectorAll("[data-sg]").forEach((b) => (b.onclick = () => { const p = P(); p.sig = Object.assign(sig(), { [b.dataset.sg]: !g[b.dataset.sg] }); save(); draw(); }));
        $("#sgTest").onclick = () => { beep(770, 140, 0.45); setTimeout(() => beep(990, 140, 0.45), 300); vib([500, 150, 500]); const s = liveSession(); say(s ? cueText("end", curInfo(s)) : "Време е. Серия 2. Лег преса, 40 килограма.").then((ok) => { if (!ok && sig().voice) toast("Глас", "Няма български глас на телефона — инсталирай „Синтезиране на реч от Google“ и избери български."); }); };
      }); };
    draw();
  }

  /* ---------- часовник ---------- */
  function watchSheet2() {
    const paint = (st) => sheet(`<div class="grab"></div><p class="eyebrow">Часовник · Wear OS</p><div class="h2">FIT на Galaxy Watch</div>
      ${!NATIVE ? `<p style="margin:0">Часовникът работи с FIT за Android на телефона.</p>` : !st ? `<p style="margin:0">Проверявам…</p>` :
        `<p style="margin:0">${st.nodes ? `<b style="color:var(--go)">● Свързан: ${esc(st.names || "часовник")}</b>` : `<b style="color:var(--muted)">○ Няма свързан часовник</b>`}</p>
         ${st.withApp > 0 ? `<p style="margin:0"><b style="color:var(--go)">✓ FIT е инсталиран на часовника</b></p>` : st.withApp === 0 && st.nodes ? `<p style="margin:0"><b style="color:var(--hot)">✗ FIT не е на часовника (или е стара версия)</b> — инсталирай новия FIT-watch.apk по стъпките долу.</p>` : st.withApp == null ? `<p class="muted" style="margin:0">Обнови FIT на телефона, за да проверя часовника.</p>` : ""}`}
      ${NATIVE && st && st.withApp > 0 ? `<button class="btn hot block" id="wOpen" type="button" style="min-height:60px">⌚ Отвори FIT на часовника</button>` : ""}
      <div class="card" style="background:var(--surface-2)"><b>Ръчно от часовника</b>
        <ul style="margin:6px 0 0;padding-left:18px"><li>Натисни горния бутон → списък с приложения → <b>FIT</b>.</li><li>По-бързо: от циферблата плъзни наляво → „+ Добави плочка“ → <b>FIT</b>. После едно докосване на „▶ Тренировка“.</li><li>Когато започнеш тренировка на телефона, FIT се отваря на часовника сам.</li></ul></div>
      <details ${st && st.withApp > 0 ? "" : "open"}><summary style="font-weight:800">Инсталиране на часовника (Wear Installer 2)</summary>
      <ol style="margin:8px 0 0;padding-left:20px;display:flex;flex-direction:column;gap:6px">
        <li>На часовника: Настройки → За часовника → Софтуер → натисни 5 пъти „Версия на софтуера“.</li>
        <li>Настройки → Опции за разработчици → включи „ADB отстраняване на грешки“ и „Безжично отстраняване на грешки“.</li>
        <li>На телефона: „Wear Installer 2“ от Google Play и свали FIT-watch.apk (бутона долу).</li>
        <li>В Wear Installer въведи IP адреса от часовника, сдвои и избери FIT-watch.apk → Инсталирай. След всяко обновяване на часовника — пак така.</li>
      </ol>
      <p class="note" style="margin:8px 0 0;color:var(--hot);font-weight:800">Не инсталирай FIT-watch.apk на телефона — той ще замени FIT.</p>
      <a class="btn block" style="margin-top:8px" href="${WATCH_APK}" target="_blank" rel="noopener">Свали FIT-watch.apk</a></details>
      <p class="note" style="margin:0">Тренировката се записва на телефона. Без връзка действията се пазят на часовника и се изпращат после — без дублиране.</p>
      <button class="btn ghost block" data-close type="button">Затвори</button>`, (h) => {
        const o = $("#wOpen"); if (o) o.onclick = () => openWatch(true);
      });
    paint(null);
    if (!NATIVE || !WB()) return;
    const W = WB();
    (W.watchInfo ? W.watchInfo() : W.status().then((r) => Object.assign(r, { withApp: null }))).then(paint).catch(() => paint({ nodes: 0, withApp: null }));
  }
  function openWatch(loud) {
    try {
      const W = NATIVE && WB(); if (!W || !W.openOnWatch) { if (loud) toast("Часовник", "Обнови FIT на телефона — нужна е новата версия."); return; }
      W.openOnWatch().then((r) => { if (loud) toast("Часовник", r && r.opened ? "Отварям FIT на часовника ⌚" : "Не намирам FIT на часовника — виж стъпките."); }).catch(() => {});
    } catch (e) {}
  }

  FG.install = function () {
    const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
    const baseLive = root.rLive;
    root.rLive = function () { baseLive.apply(this, arguments); try { enhanceLive(); } catch (e) { console.error(e); } };
    const baseStart = root.startLive;
    root.startLive = function () { const r = baseStart.apply(this, arguments); setTimeout(() => openWatch(false), 400); return r; };
    root.watchSheet = watchSheet2;
    // снимката от скенера става картинката на уреда в маршрута
    const baseToggle = root.toggleGym;
    root.toggleGym = function (id, on) {
      const r = baseToggle.apply(this, arguments);
      try { if (on && typeof scanFile !== "undefined" && scanFile) savePhoto(id, scanFile); } catch (e) {}
      return r;
    };
    setInterval(watchdog, 250);
  };
  root.FITGym = FG;
})(typeof window !== "undefined" ? window : globalThis);
