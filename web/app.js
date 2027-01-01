/* OLFACTRA — static workbench (100% client-side).
 * Data: data.js (generated from the Python engine by tools/build_web_data.py).
 * Everything below mirrors olfactra_core/*.py; if you change the engine, regenerate. */
(function () {
  "use strict";

  var D = window.OLFACTRA_DATA;
  if (!D) {
    document.body.insertAdjacentHTML("afterbegin",
      '<p style="padding:24px;font:14px sans-serif">data.js를 불러오지 못했습니다. 같은 폴더에 data.js가 있는지 확인하세요.</p>');
    return;
  }

  var FAMILIES = D.meta.families;               // [{id,label}]
  var NOTES = D.meta.notes;                     // [{id,label}]
  var FAM_LABEL = {}, NOTE_LABEL = {}, NOTE_ORDER = {};
  FAMILIES.forEach(function (f) { FAM_LABEL[f.id] = f.label; });
  NOTES.forEach(function (n, i) { NOTE_LABEL[n.id] = n.label; NOTE_ORDER[n.id] = i; });

  var FAM_COLOR = {
    citrus: "#C9A227", green: "#6E8B57", floral: "#C4707F", fruity: "#D98E5A",
    sweet: "#B0813F", spicy: "#A2532F", woody: "#7A6248", resinous: "#8B6F3E",
    earthy: "#6B5B45", camphor: "#5E7F82", musky: "#8C7A8C", smoky: "#5B5550",
    powdery: "#A79C8E"
  };

  var MOL = {}, MOL_LIST = D.molecules.slice();
  MOL_LIST.forEach(function (m) { MOL[m.id] = m; });
  var PRODUCT = {};
  D.products.forEach(function (p) { PRODUCT[p.id] = p; });
  var ACCORD = {};
  D.accords.forEach(function (a) { ACCORD[a.id] = a; });

  var state = {
    tab: "id",
    lang: "ko",
    id: { mood: null, season: null, space: null, style: null },
    studio: { product: "reed_diffuser", volume: 100, load: null, items: [], source: "", scenario: null },
    compare: { accord: null, product: null, volume: 50, load: null },
    gcms: { demo: null, product: "reed_diffuser", volume: 100, load: null, label: "", result: null,
            column: "db5" },
    atlas: { q: "", cat: null, selected: null },
    mol: { selected: "alpha-pinene", family: null, cell: null }
  };

  /* ------------------------------------------------------------------ utils */
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function fmt(n, d) {
    if (n == null || isNaN(n)) return "—";
    var v = Number(n);
    var s = v.toFixed(d == null ? 2 : d);
    return s.replace(/\.?0+$/, function (m) { return m.indexOf(".") === 0 ? "" : m; });
  }
  function pct(n, d) { return fmt(n, d == null ? 0 : d) + "%"; }
  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function rounded(n) { return Math.round(n * 10) / 10; }
  // Korean subject particle: pick by whether the last syllable has a final consonant
  function josa(word, withFinal, withoutFinal) {
    var w = String(word || "").trim();
    if (!w) return withoutFinal;
    var code = w.charCodeAt(w.length - 1);
    if (code < 0xAC00 || code > 0xD7A3) return withoutFinal;
    return ((code - 0xAC00) % 28) ? withFinal : withoutFinal;
  }
  function byId(id) { return document.getElementById(id); }
  function on(el, ev, fn) { if (el) el.addEventListener(ev, fn); }

  /* ------------------------------------------------------------ i18n (v0.5) */
  var LANG_KEY = "olfactra.lang";
  var NOTE_EN = { top: "Top", middle: "Middle", base: "Base" };
  var STATUS_EN = { ok: "OK", caution: "Caution", over: "Over ceiling" };
  var STATUS_SHORT_EN = { ok: "OK", caution: "Caution", over: "Over" };
  var RI_STATUS_EN = { verified: "Verified", caution: "Caution", mismatch: "Mismatch", no_ref: "No reference" };
  var FAM_EN = { citrus: "Citrus", green: "Green", floral: "Floral", fruity: "Fruity", sweet: "Sweet",
    spicy: "Spicy", woody: "Woody", resinous: "Resinous", earthy: "Earthy", camphor: "Camphor",
    musky: "Musky", smoky: "Smoky", powdery: "Powdery" };
  var BOUNDARY_EN = {
    science: "OLFACTRA proposes candidate blends from public molecule and odour data. It does not predict how a finished mixture smells and does not replace sensory evaluation, GC-MS analysis or stability testing.",
    safety: "Working ceilings are conservative working limits assembled from public cosmetic/fragrance guidance. They are not IFRA certificates or a regulatory opinion; a separate cosmetics safety assessment is required before any sale or distribution.",
    model: "Heuristic indicators (odour-family weights, harmony, volatility, schematic docking) are ranking aids, not measurements. Where no measured value exists it is left as 'not measured' rather than filled with an estimate.",
    clean_room: "All inputs are public data (SMILES, PubChem, Pyrfume, public-domain literature). No commercial formulas, captive materials or proprietary SDKs are used. MIT license.",
    compare: "Property means are mass-weighted over the fragrance concentrate. LogP and TPSA are estimates calculated from structure; the note shares and safety headroom inherit the boundary of each indicator.",
    version: "A version diff is arithmetic between two snapshots recomputed with the same dilution model. The safety verdict, headroom and max load come from a heuristic working ceiling, the note bands are a heuristic, and mean MW / LogP / TPSA are derived descriptors. A history is a record of changes, not evidence that a later version is better or safer, and it is not an IFRA certificate, stability log or regulatory record.",
    scenario: "The three routes apply the same dilution model to the same composition with different exposure routes only. Verdicts, ceilings and max load all come from the heuristic safety gate and note working bands; they are not IFRA certification, a regulatory judgement or a cosmetics safety assessment. A composition that passes on a 1% scent card is not thereby safe at 20% on skin."
  };
  var PRODUCT_CAUTIONS_EN = {
    reed_diffuser: ["Flammable liquid — keep away from flames and direct sunlight", "May stain wood or furniture surfaces"],
    room_spray: ["Ethanol is flammable — do not use near smoking or open flames", "At high water content terpenes may turn cloudy or separate"],
    linen_mist: ["Oils stain and go rancid — no carrier oils", "Do not spray directly on pillows for sensitive skin"],
    eau_de_cologne: [],
    edt: [],
    edp: ["High concentration — a 24 h patch test on the inner arm is recommended"],
    body_oil: ["Oil can go rancid — keep in the dark, use within 6 months", "May stain fabrics"],
    solid_perfume: ["Burn risk when melting wax", "Pre-crush and dissolve solid materials first"],
    scent_card: ["Do not touch the liquid on a scent strip to your skin", "Keep sealed and away from direct sunlight; never reuse a strip", "Sniff briefly, not for long periods (olfactory fatigue)"]
  };
  function isEn() { return state.lang === "en"; }
  function T(ko, en) { return isEn() ? en : ko; }
  function noteLabel(id) { return isEn() ? (NOTE_EN[id] || id) : (NOTE_LABEL[id] || id); }
  function famLabel(id) { return isEn() ? (FAM_EN[id] || id) : (FAM_LABEL[id] || id); }
  function molName(m) { return isEn() ? m.name : m.name_ko; }
  function prodName(p) { return isEn() ? p.name_en : p.name_ko; }
  function boundaryText(key, ko) { return isEn() ? (BOUNDARY_EN[key] || ko) : ko; }

  function applyStaticLanguage() {
    document.documentElement.lang = state.lang;
    $$("[data-en]").forEach(function (el) {
      if (el.getAttribute("data-ko") == null) el.setAttribute("data-ko", el.innerHTML);
      el.innerHTML = isEn() ? el.getAttribute("data-en") : el.getAttribute("data-ko");
    });
    $$("[data-en-placeholder]").forEach(function (el) {
      if (el.getAttribute("data-ko-placeholder") == null) el.setAttribute("data-ko-placeholder", el.getAttribute("placeholder") || "");
      el.setAttribute("placeholder", isEn() ? el.getAttribute("data-en-placeholder") : el.getAttribute("data-ko-placeholder"));
    });
    $$("[data-en-aria-label]").forEach(function (el) {
      if (el.getAttribute("data-ko-aria-label") == null) el.setAttribute("data-ko-aria-label", el.getAttribute("aria-label") || "");
      el.setAttribute("aria-label", isEn() ? el.getAttribute("data-en-aria-label") : el.getAttribute("data-ko-aria-label"));
    });
    $$(".lang-opt").forEach(function (b) {
      var on = b.getAttribute("data-lang") === state.lang;
      b.classList.toggle("is-active", on);
      b.setAttribute("aria-pressed", on ? "true" : "false");
    });
  }

  function renderAll() {
    renderIdControls(); renderIdResults();
    renderStudioProducts(); renderPresets(); renderSavedAccords();
    renderStudio(); renderCompareControls(); renderVersions();
    renderGcmsControls(); gcmsRender();
    renderMethod(); renderAtlasCats(); renderAtlasGrid(); renderAtlasTimeline();
    renderLegend(); renderMoleculeDetail(); drawMoleculeViews();
  }

  function setLang(lang, opts) {
    state.lang = (lang === "en") ? "en" : "ko";
    try { localStorage.setItem(LANG_KEY, state.lang); } catch (e) { /* private mode */ }
    applyStaticLanguage();
    if (!(opts && opts.initial)) renderAll();
  }

  function download(filename, text, mime) {
    var blob = new Blob([text], { type: mime || "text/plain;charset=utf-8" });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url; a.download = filename;
    document.body.appendChild(a); a.click();
    setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 400);
  }

  /* ------------------------------------------------------- odour mathematics */
  function odorVector(m) {
    return FAMILIES.map(function (f) { return m.families[f.id] || 0; });
  }
  function cosine(a, b) {
    var dot = 0, na = 0, nb = 0;
    for (var i = 0; i < a.length; i++) { dot += a[i] * b[i]; na += a[i] * a[i]; nb += b[i] * b[i]; }
    if (!na || !nb) return 0;
    return dot / Math.sqrt(na * nb);
  }
  function similarity(a, b) { return cosine(odorVector(a), odorVector(b)); }
  function familyOverlap(a, b) {
    var sum = 0;
    FAMILIES.forEach(function (f) {
      sum += Math.min(a.families[f.id] || 0, b.families[f.id] || 0);
    });
    return Math.min(1, sum);
  }
  var COMPLEMENT = [
    [["floral", "woody"], 0.12], [["citrus", "resinous"], 0.10], [["green", "woody"], 0.08],
    [["sweet", "spicy"], 0.08], [["smoky", "sweet"], 0.07], [["musky", "floral"], 0.09],
    [["floral", "citrus"], 0.07], [["woody", "spicy"], 0.06]
  ];
  function blendScore(a, b) {
    var overlap = familyOverlap(a, b);
    var sim = similarity(a, b);
    var span = Math.abs(NOTE_ORDER[a.note] - NOTE_ORDER[b.note]);
    var noteFactor = span === 0 ? 0.85 : (span === 1 ? 1.0 : 0.75);
    var lift = 0;
    var domA = Object.keys(a.families).filter(function (f) { return a.families[f] >= 0.2; });
    var domB = Object.keys(b.families).filter(function (f) { return b.families[f] >= 0.2; });
    COMPLEMENT.forEach(function (pair) {
      var p = pair[0];
      if (p.some(function (f) { return domA.indexOf(f) >= 0; }) &&
          p.some(function (f) { return domB.indexOf(f) >= 0; })) {
        lift = Math.max(lift, pair[1]);
      }
    });
    return clamp((0.55 * overlap + 0.30 * sim + lift) * noteFactor, 0, 1);
  }

  function normalisedItems(items) {
    var total = items.reduce(function (s, it) { return s + (Number(it.share) || 0); }, 0);
    if (total <= 0) return [];
    return items.map(function (it) {
      return { id: it.id, share: (Number(it.share) || 0) / total * 100 };
    });
  }

  function noteBalance(items) {
    var bal = { top: 0, middle: 0, base: 0 };
    normalisedItems(items).forEach(function (it) {
      var m = MOL[it.id]; if (!m) return;
      bal[m.note] += it.share / 100;
    });
    return bal;
  }

  function familyProfile(items) {
    var prof = {};
    FAMILIES.forEach(function (f) { prof[f.id] = 0; });
    normalisedItems(items).forEach(function (it) {
      var m = MOL[it.id]; if (!m) return;
      Object.keys(m.families).forEach(function (f) {
        if (prof[f] != null) prof[f] += m.families[f] * it.share / 100;
      });
    });
    return prof;
  }

  function blendReport(items) {
    var norm = normalisedItems(items);
    var mats = norm.map(function (it) { return MOL[it.id]; }).filter(Boolean);
    var warnings = [];
    var bal = noteBalance(items);
    var pairs = 0, sum = 0, low = [];
    for (var i = 0; i < mats.length; i++) {
      for (var j = i + 1; j < mats.length; j++) {
        var sc = blendScore(mats[i], mats[j]);
        sum += sc; pairs++;
        if (sc < 0.10) low.push(mats[i].name_ko + "·" + mats[j].name_ko);
      }
    }
    if (mats.length === 1) warnings.push("한 가지 원료만으로는 향의 층(탑·미들·베이스)이 만들어지지 않습니다.");
    if (bal.top === 0) warnings.push("탑 노트가 없습니다 — 첫인상이 무거울 수 있습니다.");
    if (bal.base === 0) warnings.push("베이스 노트가 없습니다 — 지속력이 짧아집니다.");
    if (bal.top > 0.6) warnings.push("탑 노트 비중이 높습니다 — 휘발이 빠르고 잔향이 약해집니다.");
    if (low.length) warnings.push("향조가 거의 겹치지 않는 조합: " + low.slice(0, 3).join(", ") +
      " — 소량으로 두거나 사이를 잇는 원료를 하나 두세요");
    return { harmony: pairs ? sum / pairs : 1, balance: bal, profile: familyProfile(items), warnings: warnings };
  }

  /* ------------------------------------------------------------- recommender */
  function scoreAccord(accord, sel) {
    var score = 0, total = 0, reasons = [];
    if (sel.mood) {
      total += 3; score += (accord.moods[sel.mood] || 0) * 3;
      if (accord.moods[sel.mood]) reasons.push(LABELS.mood[sel.mood] + " 기분에 " + accord.moods[sel.mood].toFixed(1) + " 만큼 맞습니다");
    }
    if (sel.season) {
      total += 1.5; score += (accord.seasons[sel.season] || 0) * 1.5;
      if ((accord.seasons[sel.season] || 0) >= 0.7) reasons.push(LABELS.season[sel.season] + "에 잘 어울리는 향조 구성");
    }
    if (sel.space) {
      total += 2; score += (accord.spaces[sel.space] || 0) * 2;
      if ((accord.spaces[sel.space] || 0) >= 0.7) reasons.push(LABELS.space[sel.space] + " 공간의 발향 거리·환기에 맞습니다");
    }
    if (sel.style) {
      total += 2; score += (accord.styles[sel.style] || 0) * 2;
      if ((accord.styles[sel.style] || 0) >= 0.7) reasons.push(LABELS.style[sel.style] + " 스타일에 맞는 향조 축");
    }
    var items = Object.keys(accord.materials).map(function (id) { return { id: id, share: accord.materials[id] }; });
    if (sel.style) {
      var prof = familyProfile(items);
      var norm = 0;
      Object.keys(prof).forEach(function (k) { norm += prof[k]; });
      norm = norm || 1;
      var fit = 0;
      var sf = D.meta.style_families[sel.style] || {};
      Object.keys(sf).forEach(function (f) { fit += (prof[f] || 0) / norm * sf[f]; });
      score += fit * 4; total += 4;
    }
    if (sel.space) {
      var bal = noteBalance(items);
      var sn = D.meta.space_notes[sel.space] || {};
      var noteFit = 0;
      Object.keys(sn).forEach(function (n) { noteFit += (bal[n] || 0) * sn[n]; });
      score += Math.max(0, noteFit) * 1.5; total += 1.5;
    }
    // measured pleasantness of the single molecules (Pyrfume / Keller 2016) —
    // the same small, documented prior the Python engine applies
    var prior = hedonicPrior(accord.materials);
    if (prior) {
      total += HEDONIC_WEIGHT;
      score += prior.value * HEDONIC_WEIGHT;
      reasons.push("구성 분자 " + prior.measured.length + "종(비중 " + Math.round(prior.coverage * 100) +
        "%)의 실측 쾌적도 평균 " + Math.round(prior.mean) + "/100 — Keller & Vosshall 2016");
    }
    return { score: total ? Math.min(100, 100 * score / total) : 0, reasons: reasons, prior: prior };
  }

  var HEDONIC_WEIGHT = 1.2;
  var HEDONIC_MIN_COVERAGE = 0.15;

  /** weighted pleasantness prior over the measured single molecules (Pyrfume) */
  function hedonicPrior(materials) {
    var total = 0, weighted = 0, weight = 0, measured = [];
    Object.keys(materials).forEach(function (mid) {
      var sh = Number(materials[mid]) || 0;
      if (sh <= 0) return;
      total += sh;
      var m = MOL[mid];
      var pyr = m && m.pyrfume;
      if (!pyr || pyr.pleasantness == null) return;
      measured.push({ id: mid, share: sh, pleasantness: pyr.pleasantness });
      weighted += pyr.pleasantness * sh; weight += sh;
    });
    if (!weight || !total) return null;
    var cov = weight / total;
    if (cov < HEDONIC_MIN_COVERAGE) return null;
    var mean = weighted / weight;
    return {
      value: clamp((mean - 30) / 60, 0, 1),
      mean: mean,
      coverage: cov,
      measured: measured
    };
  }

  function recommend(sel, limit, exclude) {
    var ranked = D.accords.map(function (a) {
      if (exclude && exclude.indexOf(a.id) >= 0) return null;
      var s = scoreAccord(a, sel);
      var items = Object.keys(a.materials).map(function (id) { return { id: id, share: a.materials[id] }; });
      var rep = blendReport(items);
      return { accord: a, score: s.score, reasons: s.reasons, report: rep, prior: s.prior };
    }).filter(Boolean);
    ranked.sort(function (a, b) { return (b.score - a.score) || (b.report.harmony - a.report.harmony); });
    var picked = [], seen = [];
    ranked.forEach(function (r) {
      if (picked.length >= limit) return;
      var sig = Object.keys(r.accord.materials).filter(function (k) { return r.accord.materials[k] >= 15; });
      var clash = seen.some(function (s) {
        return sig.filter(function (x) { return s.indexOf(x) >= 0; }).length >= 3;
      });
      if (clash) return;
      picked.push(r); seen.push(sig);
    });
    return picked;
  }

  /* ---------------------------------------------------------------- studio */
  function densityOf(m) { return (m.state === "liquid") ? m.density_g_ml : 1.0; }

  function buildFormula(product, volume, loadPct, items) {
    var pt = PRODUCT[product];
    if (!pt) return null;
    var vol = Number(volume) || 0;
    var load = (loadPct == null) ? pt.load_default : Number(loadPct);
    var norm = normalisedItems(items);
    if (!norm.length || vol <= 0 || load <= 0) return null;

    var fragVol = vol * load / 100;
    var baseVol = vol - fragVol;
    var rows = [], fragMass = 0, capScale = pt.cap_scale || 1;

    norm.forEach(function (it) {
      var m = MOL[it.id]; if (!m) return;
      var neatVol = fragVol * it.share / 100;
      var neatMass = neatVol * densityOf(m);
      fragMass += neatMass;
      rows.push({
        m: m, share: it.share, neatVol: neatVol, neatMass: neatMass,
        finished: 0, cap: (m.working_cap_pct || 0) * capScale, capBase: m.working_cap_pct, ratio: 0, status: "ok"
      });
    });

    var carriers = [], baseMass = 0;
    pt.carriers.forEach(function (c) {
      var v = baseVol * c.ratio, mass = v * c.density_g_ml;
      baseMass += mass;
      carriers.push({ c: c, vol: v, mass: mass });
    });

    var total = fragMass + baseMass;
    var worstOver = false, anyCaution = false, allergens = [];
    rows.forEach(function (r) {
      r.finished = total ? r.neatMass / total * 100 : 0;
      r.ratio = r.cap ? r.finished / r.cap : 0;
      if (r.ratio > 1) { r.status = "over"; worstOver = true; }
      else if (r.ratio >= 0.6) { r.status = "caution"; anyCaution = true; }
      if (D.allergens.indexOf(r.m.id) >= 0 && r.finished >= 0.001) allergens.push(molName(r.m));
    });

    var warnings = [];
    if (load > pt.load_max) warnings.push(T("부향률 " + fmt(load) + "%가 " + pt.name_ko + " 권장 상한(" + fmt(pt.load_max) + "%)을 넘습니다 — 향이 뭉개지고 자극 위험이 커집니다.",
      "Load " + fmt(load) + "% exceeds the recommended ceiling for " + pt.name_en + " (" + fmt(pt.load_max) + "%) — the scent flattens and irritation risk rises."));
    if (load < pt.load_min) warnings.push(T("부향률 " + fmt(load) + "%는 " + pt.name_ko + " 권장 하한(" + fmt(pt.load_min) + "%)보다 낮습니다 — 잔향이 거의 없습니다.",
      "Load " + fmt(load) + "% is below the recommended floor for " + pt.name_en + " (" + fmt(pt.load_min) + "%) — almost no lasting scent."));
    if (capScale !== 1) warnings.push(T("노출 경로 보정: " + pt.name_ko + josa(pt.name_ko, "은", "는") + " 피부 도포 제품이 아니라 공간 확산·분무 제형이므로 상한을 ×" + fmt(capScale) + "로 완화해 판정했습니다. 환기·영유아·반려동물 주의는 완화되지 않습니다.",
      "Exposure-route factor: " + pt.name_en + " is an ambient / spray format rather than a leave-on skin product, so the ceiling was multiplied by ×" + fmt(capScale) + ". Ventilation, infant and pet cautions are not relaxed."));
    rows.forEach(function (r) {
      if (r.status === "over") warnings.push(T(r.m.name_ko + ": 완성품 " + fmt(r.finished, 3) + "% (적용 상한 " + fmt(r.cap) + "% = 피부 기준 " + fmt(r.capBase) + "% × " + fmt(capScale) + ") — " + fmt(r.ratio, 1) + "배 초과. 배합비를 줄이거나 부향률을 낮추세요.",
        r.m.name + ": " + fmt(r.finished, 3) + "% of finished product (effective cap " + fmt(r.cap) + "% = skin basis " + fmt(r.capBase) + "% × " + fmt(capScale) + ") — " + fmt(r.ratio, 1) + "× the ceiling. Reduce its share or lower the load."));
      else if (r.status === "caution") warnings.push(T(r.m.name_ko + ": 완성품 " + fmt(r.finished, 3) + "% — 적용 상한의 " + Math.round(r.ratio * 100) + "%. (" + r.m.cap_basis + ")",
        r.m.name + ": " + fmt(r.finished, 3) + "% of finished product — " + Math.round(r.ratio * 100) + "% of the effective cap. (" + r.m.cap_basis + ")"));
    });
    var petRows = rows.filter(function (r) { return D.pet_flags[r.m.id]; });
    if (petRows.length) warnings.push(T("영유아·반려동물 주의 성분: " + petRows.map(function (r) { return D.pet_flags[r.m.id]; }).join("; "),
      "Caution around infants and pets: " + petRows.map(function (r) { return r.m.name; }).join(", ") + "."));

    var alcohol = pt.carriers.reduce(function (s2, c) { return s2 + (/에탄올/.test(c.name) ? c.ratio : 0); }, 0);
    if (alcohol > 0.3) warnings.push(T("에탄올 비율이 높습니다 — 인화성 액체이므로 화기·정전기·직사광선을 피하세요.", "High ethanol share — flammable liquid; keep away from flames, static and direct sunlight."));
    var water = pt.carriers.reduce(function (s2, c) { return s2 + (/수/.test(c.name) ? c.ratio : 0); }, 0);
    if (water >= 0.5 && load >= 3) warnings.push(T("물 비율이 높습니다 — 테르펜이 뿌옇게 분리될 수 있어 사용 전 흔들어 쓰는 제형으로 설계하세요.", "High water share — terpenes may turn cloudy or separate; design it as a shake-before-use format."));
    var solids = rows.filter(function (r) { return r.m.state !== "liquid"; });
    if (solids.length) warnings.push(T("고체 원료(" + solids.map(function (r) { return r.m.name_ko; }).join(", ") + ")는 부피 대신 무게로 달아 에탄올이나 오일에 먼저 녹인 뒤 섞으세요. 시간이 지나면 결정이 석출될 수 있습니다.",
      "Weigh solid materials (" + solids.map(function (r) { return r.m.name; }).join(", ") + ") instead of measuring volume, dissolve them in ethanol or oil first, then mix. Crystals may precipitate over time."));

    var finishedLoad = total ? fragMass / total * 100 : 0;
    if (finishedLoad > load * 1.02) warnings.push(T("캐리어 밀도가 낮아 향의 질량 비율(w/w)이 부피 기준(w/v)보다 높습니다 — 라벨에는 w/w를 쓰세요.", "Because the carrier density is lower, the mass share (w/w) is higher than the volume basis (w/v) — quote w/w on the label."));
    (isEn() ? (PRODUCT_CAUTIONS_EN[pt.id] || []) : (pt.cautions || [])).forEach(function (c) { warnings.push(c); });

    rows.sort(function (a, b) { return (NOTE_ORDER[a.m.note] - NOTE_ORDER[b.m.note]) || (b.share - a.share); });

    return {
      pt: pt, vol: vol, load: load, rows: rows, carriers: carriers,
      total: total, fragMass: fragMass, fragVol: fragVol, finishedLoad: finishedLoad,
      status: (worstOver || load > pt.load_max) ? "over" : (anyCaution ? "caution" : "ok"),
      warnings: warnings, allergens: allergens, balance: noteBalance(items),
      label: pt.name_ko + " " + fmt(vol) + " mL"
    };
  }

  function formulate() {
    var s = state.studio;
    return buildFormula(s.product, s.volume, s.load, s.items);
  }

  /* ------------------------------------------------ property profile (v0.2) */
  // Mirrors olfactra_core.compare.property_profile: mass-weighted means over the
  // concentrate. LogP and TPSA are *derived* descriptors (Crippen / Ertl), not
  // measurements — the METHOD tab says so in words.
  function propProfile(f) {
    var wsum = 0, mw = 0, logp = 0, tpsa = 0, solid = 0;
    var minMw = Infinity, maxMw = 0, minLp = Infinity, maxLp = -Infinity, maxTpsa = 0;
    var maxRatio = 0, over = [], caution = [];
    f.rows.forEach(function (r) {
      var w = r.neatMass;
      var lp = (r.m.logp == null ? 0 : r.m.logp), tp = (r.m.tpsa == null ? 0 : r.m.tpsa);
      wsum += w;
      mw += r.m.molecular_weight * w; logp += lp * w; tpsa += tp * w;
      minMw = Math.min(minMw, r.m.molecular_weight); maxMw = Math.max(maxMw, r.m.molecular_weight);
      minLp = Math.min(minLp, lp); maxLp = Math.max(maxLp, lp); maxTpsa = Math.max(maxTpsa, tp);
      if (r.m.state !== "liquid") solid += r.share;
      maxRatio = Math.max(maxRatio, r.ratio);
      if (r.status === "over") over.push(r.m.name_ko);
      if (r.status === "caution") caution.push(r.m.name_ko);
    });
    var mean = function (v) { return wsum ? v / wsum : 0; };
    return {
      materials: f.rows.length,
      mean_mw: rounded(mean(mw)), min_mw: rounded(minMw === Infinity ? 0 : minMw), max_mw: rounded(maxMw),
      mean_logp: Math.round(mean(logp) * 100) / 100,
      min_logp: Math.round((minLp === Infinity ? 0 : minLp) * 100) / 100,
      max_logp: Math.round((maxLp === -Infinity ? 0 : maxLp) * 100) / 100,
      mean_tpsa: Math.round(mean(tpsa) * 100) / 100, max_tpsa: maxTpsa,
      solid_share_pct: rounded(solid),
      note_share_pct: {
        top: rounded((f.balance.top || 0) * 100), middle: rounded((f.balance.middle || 0) * 100),
        base: rounded((f.balance.base || 0) * 100)
      },
      fragrance_mass_g: f.fragMass, total_mass_g: f.total,
      finished_load_pct_ww: f.finishedLoad,
      max_cap_ratio: Math.round(maxRatio * 1000) / 1000,
      headroom_pct: Math.round(Math.max(0, 1 - maxRatio) * 1000) / 10,
      status: f.status, over: over, caution: caution, allergens: f.allergens.slice()
    };
  }

  function statusKo(s) { return s === "ok" ? T("적합", "OK") : (s === "caution" ? T("주의", "Caution") : T("상한 초과", "Over ceiling")); }
  function statusShort(s) { return isEn() ? (STATUS_SHORT_EN[s] || s) : (s === "ok" ? "ok" : (s === "caution" ? "주의" : "초과")); }

  function compareFormulas(fa, fb, labelA, labelB) {
    var pa = propProfile(fa), pb = propProfile(fb);
    var d = {
      mean_mw: rounded(pb.mean_mw - pa.mean_mw),
      mean_logp: Math.round((pb.mean_logp - pa.mean_logp) * 100) / 100,
      mean_tpsa: Math.round((pb.mean_tpsa - pa.mean_tpsa) * 100) / 100,
      finished_load_pct_ww: Math.round((pb.finished_load_pct_ww - pa.finished_load_pct_ww) * 100) / 100,
      headroom_pct: Math.round((pb.headroom_pct - pa.headroom_pct) * 10) / 10,
      max_cap_ratio: Math.round((pb.max_cap_ratio - pa.max_cap_ratio) * 1000) / 1000
    };
    var summary = [];
    if (pa.status !== pb.status) {
      summary.push(T("안전 판정이 다릅니다 — " + labelA + " '" + statusKo(pa.status) + "', " + labelB + " '" + statusKo(pb.status) + "'.",
        "Safety verdicts differ — " + labelA + " '" + statusKo(pa.status) + "', " + labelB + " '" + statusKo(pb.status) + "'."));
    }
    if (Math.abs(d.headroom_pct) >= 5) {
      var tighter = d.headroom_pct < 0 ? labelB : labelA;
      summary.push(T("상한 여유분은 " + labelB + josa(labelB, "이", "가") + " " + fmt(pb.headroom_pct, 1) + "%, " + labelA + josa(labelA, "이", "가") + " " + fmt(pa.headroom_pct, 1) +
        "% — " + tighter + " 쪽이 상한에 더 가깝습니다 (" + fmt(Math.abs(d.headroom_pct), 1) + "%p 차이).",
        "Ceiling headroom is " + fmt(pb.headroom_pct, 1) + "% for " + labelB + " and " + fmt(pa.headroom_pct, 1) + "% for " + labelA +
        " — " + tighter + " sits closer to its ceiling (" + fmt(Math.abs(d.headroom_pct), 1) + " pp apart)."));
    }
    var dom = "top", domv = 0;
    NOTES.forEach(function (n) {
      var v = pb.note_share_pct[n.id] - pa.note_share_pct[n.id];
      if (Math.abs(v) > Math.abs(domv)) { dom = n.id; domv = v; }
    });
    if (Math.abs(domv) >= 3) {
      summary.push(T(noteLabel(dom) + " 노트가 " + (domv > 0 ? "+" : "") + fmt(domv, 1) + "%p (" +
        labelA + " " + fmt(pa.note_share_pct[dom], 0) + "% → " + labelB + " " + fmt(pb.note_share_pct[dom], 0) + "%).",
        noteLabel(dom) + " note " + (domv > 0 ? "+" : "") + fmt(domv, 1) + " pp (" +
        labelA + " " + fmt(pa.note_share_pct[dom], 0) + "% → " + labelB + " " + fmt(pb.note_share_pct[dom], 0) + "%)."));
    }
    if (Math.abs(d.mean_mw) >= 5) {
      summary.push(T("평균 분자량은 " + fmt(pa.mean_mw, 1) + " → " + fmt(pb.mean_mw, 1) + " g/mol (" +
        (d.mean_mw > 0 ? "+" : "") + fmt(d.mean_mw, 1) + ") — " + (d.mean_mw > 0 ? "무거운" : "가벼운") + " 쪽으로 이동.",
        "Mean molecular weight " + fmt(pa.mean_mw, 1) + " → " + fmt(pb.mean_mw, 1) + " g/mol (" +
        (d.mean_mw > 0 ? "+" : "") + fmt(d.mean_mw, 1) + ") — moving " + (d.mean_mw > 0 ? "heavier" : "lighter") + "."));
    }
    if (Math.abs(d.mean_logp) >= 0.2) {
      summary.push(T("평균 계산 LogP " + fmt(pa.mean_logp, 2) + " → " + fmt(pb.mean_logp, 2) + " (" +
        (d.mean_logp > 0 ? "+" : "") + fmt(d.mean_logp, 2) + ") — " + (d.mean_logp > 0 ? "더 소수성" : "더 극성") + "인 조성.",
        "Mean calculated LogP " + fmt(pa.mean_logp, 2) + " → " + fmt(pb.mean_logp, 2) + " (" +
        (d.mean_logp > 0 ? "+" : "") + fmt(d.mean_logp, 2) + ") — a more " + (d.mean_logp > 0 ? "hydrophobic" : "polar") + " composition."));
    }
    if (Math.abs(d.mean_tpsa) >= 1.0) {
      summary.push(T("평균 TPSA " + fmt(pa.mean_tpsa, 1) + " → " + fmt(pb.mean_tpsa, 1) + " Å² (" +
        (d.mean_tpsa > 0 ? "+" : "") + fmt(d.mean_tpsa, 1) + ").",
        "Mean TPSA " + fmt(pa.mean_tpsa, 1) + " → " + fmt(pb.mean_tpsa, 1) + " Å² (" +
        (d.mean_tpsa > 0 ? "+" : "") + fmt(d.mean_tpsa, 1) + ")."));
    }
    var added = pb.allergens.filter(function (x) { return pa.allergens.indexOf(x) < 0; });
    var removed = pa.allergens.filter(function (x) { return pb.allergens.indexOf(x) < 0; });
    if (added.length || removed.length) {
      var bits = [];
      if (added.length) bits.push(T(labelB + "에 새로 표시 대상: " + added.join(", "), "Newly declarable in " + labelB + ": " + added.join(", ")));
      if (removed.length) bits.push(T(labelA + "에만 있던 표시 대상: " + removed.join(", "), "Only in " + labelA + " before: " + removed.join(", ")));
      summary.push(T("알레르겐 표시 — " + bits.join("; ") + ".", "Allergen labelling — " + bits.join("; ") + "."));
    }
    if (!summary.length) summary.push(T("두 배합의 노트 구조·물성·안전 여유분이 거의 같습니다.", "The two blends are nearly identical in note structure, properties and safety headroom."));
    return { a: { label: labelA, formula: fa, profile: pa }, b: { label: labelB, formula: fb, profile: pb }, deltas: d, summary: summary };
  }

  function compareTableHtml(cmp) {
    var rows = [];
    function add(label, a, b, delta, evidence) {
      rows.push("<tr><td>" + esc(label) + '</td><td class="num">' + a + '</td><td class="num">' + b +
        '</td><td class="num">' + (delta || "") + "</td><td>" + esc(evidence || "") + "</td></tr>");
    }
    var pa = cmp.a.profile, pb = cmp.b.profile, d = cmp.deltas;
    var heur = T("휴리스틱", "heuristic");
    NOTES.forEach(function (n) {
      var dv = rounded(pb.note_share_pct[n.id] - pa.note_share_pct[n.id]);
      add(noteLabel(n.id) + T(" 노트 %", " note %"), fmt(pa.note_share_pct[n.id], 1), fmt(pb.note_share_pct[n.id], 1),
        (dv > 0 ? "+" : "") + fmt(dv, 1), heur);
    });
    add(T("원료 수", "Materials"), pa.materials, pb.materials, "", "—");
    add(T("평균 분자량 (g/mol)", "Mean MW (g/mol)"), fmt(pa.mean_mw, 2), fmt(pb.mean_mw, 2), (d.mean_mw > 0 ? "+" : "") + fmt(d.mean_mw, 2), T("측정(PubChem)", "measured (PubChem)"));
    add(T("평균 LogP", "Mean LogP"), fmt(pa.mean_logp, 2), fmt(pb.mean_logp, 2), (d.mean_logp > 0 ? "+" : "") + fmt(d.mean_logp, 2), T("유도(Crippen)", "derived (Crippen)"));
    add(T("평균 TPSA (Å²)", "Mean TPSA (Å²)"), fmt(pa.mean_tpsa, 1), fmt(pb.mean_tpsa, 1), (d.mean_tpsa > 0 ? "+" : "") + fmt(d.mean_tpsa, 1), T("유도(Ertl)", "derived (Ertl)"));
    add(T("완성품 부향률 (% w/w)", "Finished load (% w/w)"), fmt(pa.finished_load_pct_ww, 2), fmt(pb.finished_load_pct_ww, 2),
      (d.finished_load_pct_ww > 0 ? "+" : "") + fmt(d.finished_load_pct_ww, 2), T("유도(계량)", "derived (arithmetic)"));
    add(T("최대 상한 사용률", "Max ceiling used"), pct(pa.max_cap_ratio * 100), pct(pb.max_cap_ratio * 100),
      (d.max_cap_ratio > 0 ? "+" : "") + fmt(d.max_cap_ratio * 100, 0) + "%p", heur);
    add(T("남은 여유분", "Headroom left"), fmt(pa.headroom_pct, 1) + "%", fmt(pb.headroom_pct, 1) + "%",
      (d.headroom_pct > 0 ? "+" : "") + fmt(d.headroom_pct, 1) + "%p", heur);
    add(T("판정", "Verdict"), statusKo(pa.status), statusKo(pb.status), "", heur);
    add(T("표시 대상 알레르겐", "Declarable allergens"), pa.allergens.join(", ") || "—", pb.allergens.join(", ") || "—", "", T("측정(EU 목록)", "measured (EU list)"));
    return rows.join("");
  }

  /* --------------------------------------------------------------- labels */
  var LABELS = { mood: {}, season: {}, space: {}, style: {} };
  D.meta.dimensions.moods.forEach(function (d) { LABELS.mood[d.id] = d.label; });
  D.meta.dimensions.seasons.forEach(function (d) { LABELS.season[d.id] = d.label; });
  D.meta.dimensions.spaces.forEach(function (d) { LABELS.space[d.id] = d.label; });
  D.meta.dimensions.styles.forEach(function (d) { LABELS.style[d.id] = d.label; });

  /* --------------------------------------------------------------- routing */
  function setTab(tab, push) {
    state.tab = tab;
    $$(".nav-btn").forEach(function (b) {
      var on = b.getAttribute("data-tab") === tab;
      b.classList.toggle("is-active", on);
      b.setAttribute("aria-pressed", on ? "true" : "false");
    });
    ["id", "studio", "gcms", "atlas", "molecule", "method"].forEach(function (t) {
      var panel = byId("panel-" + t);
      if (panel) panel.hidden = (t !== tab);
    });
    if (tab === "molecule") { requestAnimationFrame(drawMoleculeViews); }
    if (tab === "atlas") { requestAnimationFrame(function () { if (state.atlas.selected) scrollToDetail(); }); }
    if (tab === "studio") { requestAnimationFrame(renderCompare); }
    if (tab === "gcms") { requestAnimationFrame(gcmsRender); }
    if (push !== false) {
      try { history.replaceState(null, "", "#" + tab); } catch (e) { /* file:// */ }
    }
    window.scrollTo({ top: 0, behavior: "auto" });
  }

  /* ================================================================ ID tab */
  function renderIdControls() {
    var host = byId("id-controls");
    var groups = [["mood", T("기분", "Mood")], ["season", T("계절", "Season")], ["space", T("공간", "Space")], ["style", T("스타일", "Style")]];
    host.innerHTML = groups.map(function (g) {
      var key = g[0];
      var dim = D.meta.dimensions[key === "mood" ? "moods" : key + "s"];
      return '<div class="field-group"><span class="group-label">' + esc(g[1]) + "</span>" +
        '<div class="chips" data-group="' + key + '">' +
        dim.map(function (d) {
          var on = state.id[key] === d.id;
          return '<button type="button" class="chip' + (on ? " is-on" : "") + '" data-value="' + esc(d.id) +
            '" aria-pressed="' + (on ? "true" : "false") + '">' + esc(d.label) + "</button>";
        }).join("") + "</div></div>";
    }).join("");

    $$("#id-controls .chip").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var group = btn.closest("[data-group]").getAttribute("data-group");
        var value = btn.getAttribute("data-value");
        state.id[group] = (state.id[group] === value) ? null : value;
        renderIdControls();
        renderIdResults();
      });
    });
  }

  /* ------------------------------------------------------- Pyrfume evidence */
  function numOrNa(v) {
    return (v == null) ? '<span class="na">미측정</span>' : '<span class="num">' + fmt(v, 1) + "</span>";
  }

  function doiLinks() {
    var src = (D.meta.pyrfume && D.meta.pyrfume.sources) || {};
    return Object.keys(src).map(function (k) {
      var s = src[k];
      return '<a href="https://doi.org/' + esc(s.doi) + '" target="_blank" rel="noopener">' +
        esc(s.label) + "</a>";
    }).join("") + '<a href="https://github.com/pyrfume/pyrfume-data" target="_blank" rel="noopener">Pyrfume (MIT)</a>';
  }

  function accordEvidenceHtml(a, prior) {
    var ids = Object.keys(a.materials).filter(function (id) { return a.materials[id] > 0 && MOL[id]; });
    if (!ids.length) return "";
    var total = ids.reduce(function (s, id) { return s + a.materials[id]; }, 0) || 1;
    var rows = ids.map(function (id) {
      var m = MOL[id], p = m.pyrfume || {};
      var share = a.materials[id] / total;
      var terms = (p.dravnieks || []).slice(0, 3).map(function (t) {
        return t.term_ko ? t.term_ko : t.term.toLowerCase();
      }).join(" · ");
      return '<div class="pyr-row"><b>' + esc(m.name_ko) +
        (terms ? '<span class="pyr-terms">' + esc(terms) + "</span>" : "") + "</b>" +
        '<span class="num">' + Math.round(share * 100) + "%</span>" +
        numOrNa(p.pleasantness) + numOrNa(p.intensity) + numOrNa(p.familiarity) + "</div>";
    }).join("");
    var measured = ids.filter(function (id) { var p = MOL[id].pyrfume || {}; return p.pleasantness != null; }).length;
    var summary = measured ?
      "Keller 실측 " + measured + "/" + ids.length + "분자" + (prior ? " · 평균 " + Math.round(prior.mean) + "/100" : "") :
      "실측값 없음";
    return '<details class="pyr"><summary><span class="pyr-badge">학술 데이터 근거</span>' +
      '<span class="pyr-cov">Pyrfume · ' + summary + '</span></summary>' +
      '<div class="pyr-body">' +
      '<div class="pyr-row head"><span>구성 분자</span><span class="num">비중</span>' +
      '<span class="num">쾌적도</span><span class="num">강도</span><span class="num">친숙도</span></div>' +
      rows +
      '<p class="pyr-note">쾌적도·강도·친숙도는 Keller & Vosshall 2016의 <b>단품</b> 평균 평점(0–100)이고,' +
      ' 기술어는 Dravnieks 1985 프로파일입니다. 혼합물의 향은 성분의 합이 아니므로(마스킹·상승·적응)' +
      ' 이 값은 완성된 아코드의 냄새·쾌적도를 예측하지 않습니다. 측정값이 없는 분자는 <b>미측정</b>으로 두었습니다.</p>' +
      '<div class="pyr-src">' + doiLinks() + "</div></div></details>";
  }

  function moleculePyrfumeHtml(m) {
    var p = m.pyrfume || {};
    if (!p.measured) {
      return '<div class="ad-section"><h4>학술 후각 데이터 · Pyrfume</h4>' +
        '<p class="tiny-note">Pyrfume 공개 데이터와 PubChem CID로 매칭되는 <b>실측값이 없습니다</b> ' +
        '(43개 중 23개가 매칭됨). 이 분자의 향 설명은 일반 정유·화학 문헌과 조향 관행에 근거한 서술입니다.</p>' +
        '<div class="pyr-src">' + doiLinks() + "</div></div>";
    }
    var bars = "";
    [["쾌적도", p.pleasantness], ["강도", p.intensity], ["친숙도", p.familiarity]].forEach(function (kv) {
      if (kv[1] == null) return;
      bars += '<div class="pyr-metric"><span>' + kv[0] + '</span><div class="bar"><i style="width:' +
        Math.max(2, kv[1]) + '%"></i></div><em>' + Math.round(kv[1]) + "</em></div>";
    });
    var terms = (p.dravnieks || []).slice(0, 5).map(function (t) {
      return '<span class="pyr-term">' + esc(t.term_ko || t.term.toLowerCase()) + " " + Math.round(t.use) + "</span>";
    }).join("");
    var ors = (p.receptors || []).slice(0, 6).map(function (r) {
      return '<span class="pyr-term"' + (r.dose_response ? ' style="border-color:var(--accent)"' : "") +
        ">" + esc(r.gene) + (r.dose_response ? " ✓" : "") + "</span>";
    }).join("");
    return '<div class="ad-section"><h4>학술 후각 데이터 · Pyrfume</h4>' + bars +
      (terms ? '<p class="tiny-note" style="margin-top:8px">Dravnieks 1985 대표 기술어 (사용도 %)</p><div class="pyr-terms">' + terms + "</div>" : "") +
      (ors ? '<p class="tiny-note" style="margin-top:8px">Mainland 2015 반응 수용체 (' + p.receptors_tested + '개 중, ✓ = 농도–반응 통과)</p><div class="pyr-terms">' + ors + "</div>" : "") +
      '<p class="tiny-note">' + (p.raters ? "Keller 2016 평정자 최대 " + p.raters + "명 · " : "") +
      "단품 측정값이며 혼합물의 향을 예측하지 않습니다.</p>" +
      '<div class="pyr-src">' + doiLinks() + "</div></div>";
  }

  function notePyramidHtml(balance) {
    return '<div class="note-pyramid">' + NOTES.map(function (n) {
      var v = (balance[n.id] || 0) * 100;
      return '<div class="note-row" data-note="' + n.id + '"><span>' + esc(noteLabel(n.id)) + "</span>" +
        '<div class="bar"><i style="width:' + v.toFixed(1) + '%"></i></div><em>' + Math.round(v) + "%</em></div>";
    }).join("") + "</div>";
  }

  function accordItems(accord) {
    return Object.keys(accord.materials).map(function (id) { return { id: id, share: accord.materials[id] }; });
  }

  function renderIdResults() {
    var host = byId("id-results");
    var picks = recommend(state.id, 3);
    if (!picks.length) { host.innerHTML = '<p class="placeholder">조건을 골라 주세요.</p>'; return; }
    host.innerHTML = picks.map(function (p, i) {
      var a = p.accord;
      var pt = PRODUCT[a.product_hint];
      var norm = normalisedItems(accordItems(a));
      var rows = norm.map(function (it) {
        var m = MOL[it.id];
        return '<li><span class="share">' + fmt(it.share) + "%</span><b>" + esc(m.name_ko) + "</b>" +
          '<span class="note-tag" data-note="' + m.note + '">' + esc(NOTE_LABEL[m.note]) + "</span>" +
          '<span class="desc">' + esc(m.descriptor_ko) + "</span></li>";
      }).join("");
      var warns = p.report.warnings.slice();
      if (a.caution) warns.push(a.caution);
      var reasons = p.reasons.length ? p.reasons : ["조건이 지정되지 않아 향조 균형과 노트 구조를 기준으로 제안했습니다"];
      var hasScore = p.score > 0.5;
      var scoreText = hasScore ? String(Math.round(p.score)) : "—";
      return '<article class="result-card' + (i === 0 ? " is-first" : "") + '">' +
        '<div class="result-head"><div>' +
        '<p class="result-kicker">' + (hasScore ? "추천 " + (i + 1) : "균형 추천 " + (i + 1)) + " · " + esc(pt ? pt.name_ko : a.product_hint) + "</p>" +
        "<h3>" + esc(a.name_ko) + "<span>" + esc(a.name_en) + "</span></h3>" +
        '<p class="result-tagline">' + esc(a.tagline) + "</p></div>" +
        '<div class="score"><b>' + scoreText + '</b><span>' + (hasScore ? "fit" : "harmony") + '</span>' +
        '<div class="score-bar"><i style="width:' + (hasScore ? p.score.toFixed(0) : "0") + '%"></i></div></div></div>' +
        notePyramidHtml(p.report.balance) +
        '<ul class="mat-list">' + rows + "</ul>" +
        '<ul class="reasons">' + reasons.map(function (r) { return "<li>" + esc(r) + "</li>"; }).join("") + "</ul>" +
        accordEvidenceHtml(a, p.prior) +
        (warns.length ? '<details class="warn"><summary>주의 ' + warns.length + "건</summary><ul>" +
          warns.map(function (w) { return "<li>" + esc(w) + "</li>"; }).join("") + "</ul></details>" : "") +
        '<p class="tiny-note">조화 지수 ' + p.report.harmony.toFixed(2) + " · " + esc(a.story) + "</p>" +
        '<div class="row tight"><button type="button" class="btn small primary" data-to-studio="' + esc(a.id) + '">STUDIO에서 계산</button>' +
        '<button type="button" class="btn small ghost" data-copy="' + esc(a.id) + '">배합 복사</button></div>' +
        "</article>";
    }).join("");

    $$("#id-results [data-to-studio]").forEach(function (b) {
      b.addEventListener("click", function () { loadAccord(b.getAttribute("data-to-studio")); });
    });
    $$("#id-results [data-copy]").forEach(function (b) {
      b.addEventListener("click", function () { copyAccord(b.getAttribute("data-copy"), b); });
    });
  }

  function copyAccord(id, btn) {
    var a = ACCORD[id];
    var norm = normalisedItems(accordItems(a));
    var text = a.name_ko + " (" + a.name_en + ")\n" + norm.map(function (it) {
      return "  " + MOL[it.id].name_ko + " (" + MOL[it.id].name + ") " + fmt(it.share) + "%";
    }).join("\n") + "\n— OLFACTRA · FEI · HEL Lab (MIT)";
    var done = function () {
      if (!btn) return;
      var old = btn.textContent; btn.textContent = "복사됨";
      setTimeout(function () { btn.textContent = old; }, 1400);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, function () { download("olfactra-accord.txt", text); });
    } else { download("olfactra-accord.txt", text); }
  }

  function loadAccord(id, opts) {
    var a = ACCORD[id];
    if (!a) return;
    state.studio.source = a.name_ko;
    state.studio.items = accordItems(a).map(function (it) { return { id: it.id, share: it.share }; });
    if (!opts || opts.keepProduct !== true) {
      state.studio.product = a.product_hint;
      state.studio.load = null;
    }
    saveStudio();
    renderStudio();
    setTab("studio");
  }

  /* ============================================================ STUDIO tab */
  function saveStudio() {
    try {
      localStorage.setItem("olfactra.studio.v1", JSON.stringify({
        product: state.studio.product, volume: state.studio.volume,
        load: state.studio.load, items: state.studio.items, source: state.studio.source
      }));
    } catch (e) { /* private mode */ }
  }

  function restoreStudio() {
    try {
      var raw = localStorage.getItem("olfactra.studio.v1");
      if (!raw) return false;
      var saved = JSON.parse(raw);
      if (!saved || !Array.isArray(saved.items)) return false;
      state.studio.product = PRODUCT[saved.product] ? saved.product : state.studio.product;
      state.studio.volume = Number(saved.volume) || state.studio.volume;
      state.studio.load = (saved.load == null) ? null : Number(saved.load);
      state.studio.items = saved.items.filter(function (it) { return MOL[it.id]; });
      state.studio.source = saved.source || "";
      return true;
    } catch (e) { return false; }
  }

  function renderStudioProducts() {
    var sel = byId("studio-product");
    sel.innerHTML = D.products.map(function (p) {
      return '<option value="' + esc(p.id) + '">' + esc(isEn() ? p.name_en : p.name_ko + " · " + p.name_en) + "</option>";
    }).join("");
    sel.value = state.studio.product;
  }

  function renderStudioAddOptions() {
    var sel = byId("studio-add-select");
    var have = state.studio.items.map(function (i) { return i.id; });
    var sorted = MOL_LIST.slice().sort(function (a, b) {
      return (NOTE_ORDER[a.note] - NOTE_ORDER[b.note]) || a.name_ko.localeCompare(b.name_ko, "ko");
    });
    sel.innerHTML = '<option value="">' + T("원료 추가…", "Add material…") + '</option>' + sorted.filter(function (m) {
      return have.indexOf(m.id) < 0;
    }).map(function (m) {
      return '<option value="' + esc(m.id) + '">' + esc(noteLabel(m.note)) + " · " + esc(molName(m)) + " (" + esc(m.formula) + ")</option>";
    }).join("");
  }

  function renderStudioItems() {
    var host = byId("studio-items");
    var items = state.studio.items;
    byId("studio-source").textContent = state.studio.source
      ? T("불러온 아코드: ", "Loaded accord: ") + state.studio.source : T("직접 배합", "Custom blend");
    if (!items.length) {
      host.innerHTML = '<p class="empty-note">' + T("원료가 없습니다. ID 탭에서 아코드를 불러오거나 아래에서 원료를 추가하세요.", "No materials yet. Load an accord from the ID tab or add materials below.") + '</p>';
    } else {
      host.innerHTML = items.map(function (it, idx) {
        var m = MOL[it.id];
        var cap = m.working_cap_pct;
        return '<div class="item" data-idx="' + idx + '">' +
          '<div class="item-head"><b>' + esc(molName(m)) + "</b>" +
          '<span class="note-tag" data-note="' + m.note + '">' + esc(noteLabel(m.note)) + "</span>" +
          '<span class="item-cap">' + T("상한 ", "cap ") + fmt(cap) + "%</span>" +
          '<button type="button" class="icon-btn" data-remove="' + idx + '" aria-label="' + esc(molName(m)) + ' ' + T("삭제", "remove") + '">×</button></div>' +
          '<div class="item-body"><input type="range" min="0" max="100" step="1" value="' +
          Math.round(it.share) + '" data-share="' + idx + '" aria-label="' + esc(molName(m)) + ' ' + T("비중", "share") + '">' +
          "<output>" + fmt(it.share) + "%</output></div></div>";
      }).join("");
      $$("#studio-items [data-share]").forEach(function (input) {
        input.addEventListener("input", function () {
          var idx = Number(input.getAttribute("data-share"));
          state.studio.items[idx].share = Number(input.value);
          input.nextElementSibling.textContent = fmt(input.value) + "%";
          renderStudioResults();
          saveStudio();
        });
      });
      $$("#studio-items [data-remove]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          state.studio.items.splice(Number(btn.getAttribute("data-remove")), 1);
          state.studio.source = state.studio.source ? state.studio.source + " (편집)" : "직접 배합";
          renderStudioItems(); renderStudioAddOptions(); renderStudioResults(); saveStudio();
        });
      });
    }
    var sum = state.studio.items.reduce(function (s, it) { return s + Number(it.share); }, 0);
    var note = byId("studio-load-note");
    var pt = PRODUCT[state.studio.product];
    note.textContent = T("권장 ", "Recommended ") + fmt(pt.load_min) + "–" + fmt(pt.load_max) + T("% · 배합 합계 ", "% · blend total ") + fmt(sum) + "%";
    note.style.color = (Math.abs(sum - 100) > 0.5 && state.studio.items.length) ? "var(--warn)" : "";
  }

  function renderStudioResults() {
    var f = formulate();
    var summary = byId("studio-summary");
    var tbody = $("#studio-table tbody");
    var cbody = $("#studio-carriers tbody");
    var safety = byId("studio-safety");
    if (!f) {
      summary.innerHTML = "";
      tbody.innerHTML = '<tr><td colspan="8" class="placeholder">' + T("원료를 추가하면 계산됩니다.", "Add materials to see the calculation.") + '</td></tr>';
      cbody.innerHTML = "";
      safety.className = "safety";
      safety.innerHTML = "<h4>" + T("안전 판정", "Safety verdict") + "</h4><p>" + T("계산할 배합이 없습니다.", "No blend to calculate.") + "</p>";
      renderBalance(null);
      renderScenarios(null);
      renderSweep(null);
      return;
    }
    summary.innerHTML = [
      [T("총 용량", "Total volume"), fmt(f.vol), "mL"],
      [T("부향률", "Fragrance load"), fmt(f.load), "%"],
      [T("완성품 부향률", "Finished load"), fmt(f.finishedLoad, 2), "% w/w"],
      [T("향 농축액", "Fragrance concentrate"), fmt(f.fragMass, 2), "g"],
      [T("총 무게", "Total mass"), fmt(f.total, 2), "g"],
      [T("판정", "Verdict"), statusKo(f.status), ""]
    ].map(function (row) {
      return '<div class="stat"><div class="k">' + esc(row[0]) + '</div><div class="v">' +
        esc(row[1]) + (row[2] ? '<span class="u">' + esc(row[2]) + "</span>" : "") + "</div></div>";
    }).join("");

    tbody.innerHTML = f.rows.map(function (r) {
      return "<tr><td><b>" + esc(molName(r.m)) + "</b><br><span class=\"mono\" style=\"color:var(--muted)\">" +
        esc(r.m.formula) + (r.m.state !== "liquid" ? " · " + T("고체", "solid") : "") + "</span></td>" +
        '<td><span class="note-tag" data-note="' + r.m.note + '">' + esc(noteLabel(r.m.note)) + "</span></td>" +
        '<td class="num">' + fmt(r.share) + '</td><td class="num">' + fmt(r.neatVol, 3) +
        '</td><td class="num">' + fmt(r.neatMass, 3) +
        '</td><td class="num">' + fmt(r.finished, 3) +
        '</td><td class="num">' + fmt(r.capBase) + (f.pt.cap_scale !== 1 ?
          ' <span style="color:var(--muted)">×' + fmt(f.pt.cap_scale) + "</span>" : "") + '</td>' +
        '<td><span class="status-pill ' + r.status + '">' + esc(statusShort(r.status)) + "</span></td></tr>";
    }).join("");

    cbody.innerHTML = f.carriers.map(function (c) {
      var cname = T(c.c.name, CARRIER_EN[c.c.name] || c.c.name);
      var crole = T(c.c.role, CARRIER_ROLE_EN[c.c.role] || c.c.role);
      return "<tr><td>" + esc(cname) + "</td><td>" + esc(crole) + '</td><td class="num">' +
        fmt(c.c.ratio * 100) + '%</td><td class="num">' + fmt(c.vol, 3) + '</td><td class="num">' +
        fmt(c.mass, 3) + "</td></tr>";
    }).join("");

    safety.className = "safety" + (f.status === "ok" ? " clean" : "");
    safety.innerHTML = "<h4>" + T("안전 판정 · ", "Safety verdict · ") + statusKo(f.status) + "</h4>" +
      (f.allergens.length ? '<p style="margin-bottom:8px">' + T("라벨 표시 대상 알레르겐(EU 기준 0.001% 이상): ", "Allergens requiring a label (EU, ≥ 0.001%): ") + "<b>" +
        esc(f.allergens.join(", ")) + "</b></p>" : "") +
      "<ul>" + f.warnings.map(function (w) { return "<li>" + esc(w) + "</li>"; }).join("") + "</ul>";

    renderBalance(f);
    renderScenarios(f);
    renderSweep(f);

    var p = propProfile(f);
    var propHost = byId("studio-properties");
    if (propHost) {
      propHost.innerHTML = [
        [T("평균 분자량", "Mean MW"), fmt(p.mean_mw, 1), "g/mol"],
        [T("평균 LogP", "Mean LogP"), fmt(p.mean_logp, 2), T("계산", "calc")],
        [T("평균 TPSA", "Mean TPSA"), fmt(p.mean_tpsa, 1), "Å²"],
        [T("상한 여유분", "Ceiling headroom"), fmt(p.headroom_pct, 1), "%"]
      ].map(function (row) {
        return '<div class="stat prop"><div class="k">' + esc(row[0]) + '</div><div class="v">' +
          esc(row[1]) + '<span class="u">' + esc(row[2]) + "</span></div></div>";
      }).join("");
    }
    renderCompare();
  }

  function recipeRows(f) {
    return f.rows.map(function (r, i) {
      return {
        no: i + 1, material: r.m.name, material_ko: r.m.name_ko, cas: r.m.cas || "",
        formula: r.m.formula, note: NOTE_LABEL[r.m.note],
        share: fmt(r.share), volume_ml: fmt(r.neatVol, 3), mass_g: fmt(r.neatMass, 3),
        finished_pct_ww: fmt(r.finished, 4), cap_pct: fmt(r.cap), cap_ratio: r.ratio.toFixed(3),
        status: r.status, allergen: D.allergens.indexOf(r.m.id) >= 0 ? "Y" : "", state: r.m.state
      };
    });
  }

  function studioCsv(f) {
    var cols = ["no", "material", "material_ko", "cas", "formula", "note", "share_of_concentrate_pct",
      "volume_ml", "mass_g", "finished_pct_ww", "cap_pct", "cap_ratio", "status", "allergen_label", "state"];
    var lines = [cols.join(",")];
    recipeRows(f).forEach(function (r) {
      lines.push([r.no, q(r.material), q(r.material_ko), q(r.cas), q(r.formula), q(r.note), r.share,
        r.volume_ml, r.mass_g, r.finished_pct_ww, r.cap_pct, r.cap_ratio, r.status, r.allergen, r.state].join(","));
    });
    lines.push("");
    lines.push(["# product_type", q(f.pt.name_ko), f.pt.id].join(","));
    lines.push(["# volume_ml", f.vol].join(","));
    lines.push(["# load_pct", f.load].join(","));
    lines.push(["# finished_load_pct_ww", fmt(f.finishedLoad, 3)].join(","));
    lines.push(["# total_mass_g", fmt(f.total, 3)].join(","));
    lines.push(["# status", f.status].join(","));
    lines.push(["# license", "MIT", q(D.meta.copyright)].join(","));
    lines.push(["# warning", q(f.warnings.join(" | "))].join(","));
    return "\ufeff" + lines.join("\n") + "\n";
  }
  function q(s) {
    s = String(s == null ? "" : s);
    return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  }

  // numeric material rows — the shape olfactra_core.exporter.formula_to_dict writes
  function materialDicts(f) {
    return f.rows.map(function (r) {
      return {
        id: r.m.id, name: r.m.name, name_ko: r.m.name_ko, note: r.m.note,
        share_pct: Number(fmt(r.share, 2)), volume_ml: Number(fmt(r.neatVol, 3)),
        mass_g: Number(fmt(r.neatMass, 3)), finished_pct_ww: Number(fmt(r.finished, 4)),
        cap_pct: Number(fmt(r.cap, 3)), cap_base_pct: r.capBase,
        cap_ratio: Number(fmt(r.ratio, 3)), status: r.status,
        is_solid: r.m.state !== "liquid",
        allergen: D.allergens.indexOf(r.m.id) >= 0
      };
    });
  }

  function studioJson(f) {
    var bundle = {
      schema_version: D.meta.schema_version,
      meta: {
        project: "OLFACTRA", version: D.meta.version, schema_version: D.meta.schema_version, license: "MIT",
        copyright: D.meta.copyright, generated: new Date().toISOString().slice(0, 10),
        science_boundary: D.meta.science_boundary, safety_boundary: D.meta.safety_boundary
      },
      formula: {
        product_type: f.pt.id, product_type_ko: f.pt.name_ko, volume_ml: f.vol,
        load_pct: f.load, total_mass_g: Number(fmt(f.total, 3)),
        fragrance_mass_g: Number(fmt(f.fragMass, 3)), fragrance_volume_ml: Number(fmt(f.fragVol, 3)),
        finished_load_pct_ww: Number(fmt(f.finishedLoad, 3)), status: f.status
      },
      materials: materialDicts(f),
      carriers: f.carriers.map(function (c) {
        return { name: c.c.name, role: c.c.role, ratio: c.c.ratio, volume_ml: Number(fmt(c.vol, 3)), mass_g: Number(fmt(c.mass, 3)) };
      }),
      note_balance: {
        top: rounded(f.balance.top || 0), middle: rounded(f.balance.middle || 0), base: rounded(f.balance.base || 0)
      },
      property_profile: propProfile(f),
      allergens: f.allergens,
      warnings: f.warnings,
      scenarios: evaluateScenarios(state.studio.items),
      sensitivity: {
        load_sweep: loadSweep(state.studio.items),
        material: materialSensitivity(state.studio.items, "skin_edp", 15.0, 1.0)
      }
    };
    if (D.provenance) bundle.methodology = D.provenance;
    return JSON.stringify(bundle, null, 2);
  }

  /* ------------------------------------------------- Markdown research report */
  var PROV_TABLE_ROWS = [
    ["pubchem_record", "측정"], ["dilution_arithmetic", "유도"], ["safety_gate", "휴리스틱"],
    ["note_pyramid", "휴리스틱"], ["logp_crippen", "유도"], ["tpsa_ertl", "유도"],
    ["odour_family_vector", "휴리스틱"], ["blend_harmony", "휴리스틱"],
    ["multi_scenario_evaluation", "휴리스틱"], ["load_sweep_sensitivity", "휴리스틱"],
    ["material_sensitivity", "휴리스틱"]
  ];

  function provOf(id) {
    var list = (D.provenance && D.provenance.indicators) || [];
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  }

  function provTableMarkdown(ids) {
    var lines = ["| 지표 | 근거 등급 | 수식·방법 | 경계 |", "| --- | --- | --- | --- |"];
    ids.forEach(function (id) {
      var ind = provOf(id); if (!ind) return;
      lines.push("| **" + ind.label_ko + "** (" + ind.unit + ") | " + ind.kind_label + " | " +
        String(ind.formula).replace(/\|/g, "\\|") + " | " + String(ind.boundary_ko).replace(/\|/g, "\\|") + " |");
    });
    return lines.join("\n");
  }

  function provRefsMarkdown() {
    var refs = (D.provenance && D.provenance.references) || [];
    return refs.map(function (r) {
      return "- **" + r.label + "** — " + r.detail + (r.link ? " <" + r.link + ">" : "");
    }).join("\n");
  }

  function boundary(name) {
    return (D.provenance && D.provenance.boundaries && D.provenance.boundaries[name]) || "";
  }

  function studioMarkdown(f) {
    var p = propProfile(f);
    var out = [];
    out.push("# OLFACTRA 배합 보고서 — " + f.pt.name_ko, "");
    out.push("- 버전: **OLFACTRA " + D.meta.version + "** · JSON schema `" + D.meta.schema_version + "` · MIT License");
    out.push("- 생성일: " + new Date().toISOString().slice(0, 10));
    out.push("- 제형: **" + f.pt.name_ko + "** (" + f.pt.id + ") · " + fmt(f.vol) + " mL · 부향률 " +
      fmt(f.load) + "% (완성품 " + fmt(f.finishedLoad, 2) + "% w/w)");
    out.push("- 총 무게 " + fmt(f.total, 2) + " g (향 농축액 " + fmt(f.fragMass, 2) + " g)");
    out.push("- 안전 판정: **" + statusKo(f.status) + "**", "");
    out.push("> 이 보고서는 **후보 배합**을 계산한 것입니다. 완성된 혼합물의 냄새를 예측하지 않으며, " +
      "관능평가·GC-MS 분석·안전성 평가를 대체하지 않습니다.", "");
    out.push("## 1. 계량표", "");
    out.push("| No | 원료 | CAS | 노트 | 비중 (%) | mL | g | 완성품 (% w/w) | 적용 상한 (%) | 판정 |");
    out.push("| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |");
    f.rows.forEach(function (r, i) {
      out.push("| " + (i + 1) + " | " + r.m.name_ko + " (" + r.m.name + ") | " + (r.m.cas || "—") + " | " +
        NOTE_LABEL[r.m.note] + " | " + fmt(r.share, 1) + " | " + fmt(r.neatVol, 3) + " | " +
        fmt(r.neatMass, 3) + " | " + fmt(r.finished, 4) + " | " + fmt(r.capBase) +
        (f.pt.cap_scale !== 1 ? " ×" + fmt(f.pt.cap_scale) : "") + " | " +
        (r.status === "ok" ? "적합" : (r.status === "caution" ? "주의" : "초과")) + " |");
    });
    out.push("", "### 캐리어", "", "| 캐리어 | 역할 | 비율 (%) | mL | g |", "| --- | --- | ---: | ---: | ---: |");
    f.carriers.forEach(function (c) {
      out.push("| " + c.c.name + " | " + (c.c.role || "") + " | " + fmt(c.c.ratio * 100, 1) + " | " +
        fmt(c.vol, 3) + " | " + fmt(c.mass, 3) + " |");
    });
    out.push("", "## 2. 노트 피라미드", "", "| 노트 | 비중 (%) |", "| --- | ---: |");
    NOTES.forEach(function (n) { out.push("| " + n.label + " | " + fmt(p.note_share_pct[n.id], 1) + " |"); });
    out.push("", "## 3. 물성 프로파일 (질량 가중 평균, 유도 지표)", "",
      "| 지표 | 값 | 근거 등급 |", "| --- | ---: | --- |",
      "| 원료 수 | " + p.materials + " | — |",
      "| 평균 분자량 (g/mol) | " + fmt(p.mean_mw, 2) + " | 측정(PubChem) |",
      "| 분자량 범위 (g/mol) | " + fmt(p.min_mw, 2) + "–" + fmt(p.max_mw, 2) + " | 측정(PubChem) |",
      "| 평균 계산 LogP | " + fmt(p.mean_logp, 2) + " | 유도(Crippen) |",
      "| LogP 범위 | " + fmt(p.min_logp, 2) + "–" + fmt(p.max_logp, 2) + " | 유도(Crippen) |",
      "| 평균 TPSA (Å²) | " + fmt(p.mean_tpsa, 2) + " | 유도(Ertl) |",
      "| 고체 원료 비중 (%) | " + fmt(p.solid_share_pct, 1) + " | — |", "",
      "LogP와 TPSA는 공개 SMILES에서 계산한 **추정치**이며 실측값이 아닙니다. " +
      "휘발성·발향 지속시간의 대리값으로 쓰지 마세요(METHOD 탭의 지표 경계 참고).", "");
    out.push("## 4. 안전 판정", "",
      "- 판정: **" + statusKo(f.status) + "**",
      "- 최대 상한 사용률: " + Math.round(p.max_cap_ratio * 100) + "% · 남은 여유분 " + fmt(p.headroom_pct, 1) + "%",
      "- 표시 대상 알레르겐(EU 0.001% 이상): " + (f.allergens.join(", ") || "없음"), "");
    if (f.warnings.length) {
      out.push("### 주의 사항", "");
      f.warnings.forEach(function (w) { out.push("- " + w); });
      out.push("");
    } else { out.push("주의 사항이 없습니다.", ""); }
    // v0.6.0 — load sweep & one-material sensitivity (same numbers as the STUDIO card)
    var sweep = loadSweep(state.studio.items);
    var mat = materialSensitivity(state.studio.items, "skin_edp", 15.0, 1.0);
    out.push("## 6. 부향률 스윕 · 원료 민감도 (휴리스틱)", "",
      "### 6.1 부향률 스윕 — 세 노선 판정·상한 여유", "",
      "| 노선 | 최대 부향률 % | 주의 전환 부향률 % | 초과 전환 부향률 % | 제약 원료 |",
      "| --- | ---: | ---: | ---: | --- |");
    sweep.scenarios.forEach(function (s) {
      var tp = s.transition_points;
      function thr(v) { return v == null ? "없음(40%까지 전환 없음)" : fmt(v); }
      out.push("| " + s.label_ko + " | " + fmt(s.max_load_pct, 1) + " | " + thr(tp.ok_to_caution) + " | " + thr(tp.caution_to_over) + " | " + (s.bottleneck_material || "—") + " |");
    });
    out.push("", "| 부향률 % | " + sweep.scenarios.map(function (s) { return s.label_ko; }).join(" | ") + " |",
      "| ---: | " + sweep.scenarios.map(function () { return "---"; }).join(" | ") + " |");
    sweep.loads.forEach(function (load, i) {
      var cells = sweep.scenarios.map(function (s) {
        var p = s.points[i];
        return p.status_ko + " · 사용률 " + fmt(p.max_cap_ratio, 2) + " · 여유 " + fmt(p.headroom_pct, 1) + "%";
      });
      out.push("| " + fmt(load) + " | " + cells.join(" | ") + " |");
    });
    out.push("", sweep.summary.summary_ko, "", "> **부향률 스윕 경계** — " + sweep.boundary_ko, "");
    if (mat) {
      var b0 = mat.base;
      out.push("### 6.2 원료 민감도 — 원료 1종 ±" + fmt(mat.delta_pct) + " %p 섭동", "",
        "기준: " + mat.scenario_label_ko + " · 부향률 " + fmt(mat.load_pct) + "% · 최대 상한 사용률 " + fmt(b0.max_cap_ratio, 3) +
        " · 상한 여유 " + fmt(b0.headroom_pct, 1) + "% · 제약 원료 " + (b0.bottleneck_material || "—") +
        " · 평균 MW " + fmt(b0.mean_mw, 2) + " · LogP " + fmt(b0.mean_logp, 2) + " · TPSA " + fmt(b0.mean_tpsa, 2) +
        " · 평균 휘발성 " + fmt(b0.mean_volatility, 4), "",
        "| 원료 | 비중 % | 노트 | Δ상한 사용률 (+/−) | Δ상한 여유 %p (+/−) | Δ탑/미들/베이스 %p (+) | ΔMW (+) | ΔLogP (+) | ΔTPSA (+) | Δ휘발성 (+) |",
        "| --- | ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: |");
      mat.rows.forEach(function (r) {
        if (!r.plus) return;
        var dp = r.plus.delta, dm = r.minus ? r.minus.delta : null;
        out.push("| " + r.name_ko + " (" + r.name + ") | " + fmt(r.share_pct) + " | " + NOTE_LABEL[r.note] + " | " +
          fmtSigned(dp.max_cap_ratio, 3) + " / " + fmtSigned(dm ? dm.max_cap_ratio : null, 3) + " | " +
          fmtSigned(dp.headroom_pct, 1) + " / " + fmtSigned(dm ? dm.headroom_pct : null, 1) + " | " +
          fmtSigned(dp.note_share_pct.top, 2) + " / " + fmtSigned(dp.note_share_pct.middle, 2) + " / " + fmtSigned(dp.note_share_pct.base, 2) + " | " +
          fmtSigned(dp.mean_mw, 2) + " | " + fmtSigned(dp.mean_logp, 2) + " | " + fmtSigned(dp.mean_tpsa, 2) + " | " + fmtSigned(dp.mean_volatility, 4) + " |");
      });
      out.push("", "최대 상한 사용률을 가장 크게 바꾸는 원료: **" + (mat.summary.driver_material || "—") + "** (±" + fmt(mat.delta_pct) + " %p에서 |Δ| " + fmt(mat.summary.driver_abs_max_cap_ratio_delta, 3) + ").", "",
        "> **원료 민감도 경계** — " + mat.boundary_ko, "");
    }
    out.push("## 7. 방법론·출처·경계", "",
      "근거 등급: **측정** = 공개 데이터셋·레코드의 실측값, **유도·계산** = 공개 입력에서 정해진 방법으로 계산한 값, " +
      "**휴리스틱** = 측정 대상이 없는 규칙 기반 지표.", "",
      provTableMarkdown(PROV_TABLE_ROWS.map(function (x) { return x[0]; })), "");
    if (boundary("science")) out.push("> **과학적 경계** — " + boundary("science"), "");
    if (boundary("safety")) out.push("> **안전 경계** — " + boundary("safety"), "");
    if (boundary("model")) out.push("> **모델 경계** — " + boundary("model"), "");
    out.push("### 참고문헌", "", provRefsMarkdown(), "");
    out.push("## 8. 재현", "", "```bash",
      "python -m olfactra_core formulate --product " + f.pt.id + " --volume " + fmt(f.vol) +
      " --load " + fmt(f.load) + " --accord \"" +
      f.rows.map(function (r) { return r.m.id + "=" + fmt(r.share, 2); }).join(",") + "\" --out report.md",
      "```", "", "---", "",
      "경상국립대학교 환경산림과학부 산림환경자원학과 **FEI · HEL 인간환경연구실** · " +
      "`Copyright (c) 2026 FEI · HEL Lab, Gyeongsang National University` · MIT License");
    return out.join("\n") + "\n";
  }

  function compareMarkdown(cmp) {
    var pa = cmp.a.profile, pb = cmp.b.profile, d = cmp.deltas;
    var out = [];
    out.push("# OLFACTRA — 배합 비교 보고서", "",
      "- 버전: **" + D.meta.version + "** · schema " + D.meta.schema_version + " · MIT",
      "- A: **" + cmp.a.label + "** — " + cmp.a.formula.pt.name_ko + " " + fmt(cmp.a.formula.vol) + " mL, 부향률 " + fmt(cmp.a.formula.load) + "%",
      "- B: **" + cmp.b.label + "** — " + cmp.b.formula.pt.name_ko + " " + fmt(cmp.b.formula.vol) + " mL, 부향률 " + fmt(cmp.b.formula.load) + "%",
      "", "## 1. 요약", "");
    cmp.summary.forEach(function (line) { out.push("- " + line); });
    out.push("", "## 2. 노트 피라미드", "", "| 노트 | A (%) | B (%) | 차이 (%p) |", "| --- | ---: | ---: | ---: |");
    NOTES.forEach(function (n) {
      out.push("| " + n.label + " | " + fmt(pa.note_share_pct[n.id], 1) + " | " + fmt(pb.note_share_pct[n.id], 1) +
        " | " + (pb.note_share_pct[n.id] - pa.note_share_pct[n.id] > 0 ? "+" : "") +
        fmt(pb.note_share_pct[n.id] - pa.note_share_pct[n.id], 1) + " |");
    });
    out.push("", "## 3. 물성 프로파일 (질량 가중 평균)", "",
      "| 지표 | A | B | 차이 | 근거 등급 |", "| --- | ---: | ---: | ---: | --- |",
      "| 평균 분자량 (g/mol) | " + fmt(pa.mean_mw, 2) + " | " + fmt(pb.mean_mw, 2) + " | " + fmt(d.mean_mw, 2) + " | 측정(PubChem) |",
      "| 평균 LogP | " + fmt(pa.mean_logp, 2) + " | " + fmt(pb.mean_logp, 2) + " | " + fmt(d.mean_logp, 2) + " | 유도(Crippen) |",
      "| 평균 TPSA (Å²) | " + fmt(pa.mean_tpsa, 1) + " | " + fmt(pb.mean_tpsa, 1) + " | " + fmt(d.mean_tpsa, 1) + " | 유도(Ertl) |",
      "| 완성품 부향률 (% w/w) | " + fmt(pa.finished_load_pct_ww, 2) + " | " + fmt(pb.finished_load_pct_ww, 2) + " | " +
      fmt(d.finished_load_pct_ww, 2) + " | 유도(계량) |",
      "", "## 4. 안전 여유분", "", "| 항목 | A | B | 차이 |", "| --- | ---: | ---: | ---: |",
      "| 판정 | " + statusKo(pa.status) + " | " + statusKo(pb.status) + " | |",
      "| 최대 상한 사용률 | " + Math.round(pa.max_cap_ratio * 100) + "% | " + Math.round(pb.max_cap_ratio * 100) + "% | " +
      fmt(d.max_cap_ratio * 100, 0) + "%p |",
      "| 남은 여유분 | " + fmt(pa.headroom_pct, 1) + "% | " + fmt(pb.headroom_pct, 1) + "% | " + fmt(d.headroom_pct, 1) + "%p |",
      "| 초과 원료 | " + (pa.over.join(", ") || "—") + " | " + (pb.over.join(", ") || "—") + " | |",
      "| 주의 원료 | " + (pa.caution.join(", ") || "—") + " | " + (pb.caution.join(", ") || "—") + " | |",
      "| 표시 대상 알레르겐 | " + (pa.allergens.join(", ") || "—") + " | " + (pb.allergens.join(", ") || "—") + " | |",
      "", "## 5. 방법론·출처·경계", "",
      "이 보고서의 수치는 다음 지표들로 만들어졌습니다. 근거 등급이 '휴리스틱'인 값은 측정값이 아니라 순위·비교를 돕는 규칙입니다.", "",
      provTableMarkdown(["pubchem_record", "logp_crippen", "tpsa_ertl", "dilution_arithmetic",
        "safety_gate", "note_pyramid", "blend_harmony", "volatility_index"]), "");
    if (boundary("science")) out.push("> **과학적 경계** — " + boundary("science"), "");
    if (boundary("safety")) out.push("> **안전 경계** — " + boundary("safety"), "");
    out.push("### 참고문헌", "", provRefsMarkdown(), "", "---", "",
      "경상국립대학교 환경산림과학부 산림환경자원학과 **FEI · HEL 인간환경연구실** · MIT License");
    return out.join("\n") + "\n";
  }

  function copyRecipe(f) {
    var text = "OLFACTRA 레시피 — " + f.pt.name_ko + " " + fmt(f.vol) + " mL · 부향률 " + fmt(f.load) + "%\n" +
      f.rows.map(function (r) {
        return "  " + r.m.name_ko + " (" + r.m.name + ") " + fmt(r.share) + "%  " + fmt(r.neatMass, 3) + " g";
      }).join("\n") +
      "\n캐리어: " + f.carriers.map(function (c) { return c.c.name + " " + fmt(c.vol, 1) + " mL"; }).join(", ") +
      "\n판정: " + f.status + " · 완성품 " + fmt(f.finishedLoad, 2) + "% w/w\n— OLFACTRA · FEI · HEL Lab (MIT)";
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text);
    } else {
      download("olfactra-recipe.txt", text);
    }
  }

  function renderCompareControls() {
    var accSel = byId("compare-accord");
    var prodSel = byId("compare-product");
    if (!accSel || !prodSel) return;
    accSel.innerHTML = D.accords.map(function (a) {
      return '<option value="' + esc(a.id) + '">' + esc(a.name_ko) + " · " + esc(a.name_en) + "</option>";
    }).join("");
    prodSel.innerHTML = D.products.map(function (p) {
      return '<option value="' + esc(p.id) + '">' + esc(prodName(p)) + "</option>";
    }).join("");
    if (!ACCORD[state.compare.accord]) {
      state.compare.accord = (D.accords[1] || D.accords[0]).id;
    }
    var acc = ACCORD[state.compare.accord];
    state.compare.product = state.compare.product && PRODUCT[state.compare.product]
      ? state.compare.product : acc.product_hint;
    accSel.value = state.compare.accord;
    prodSel.value = state.compare.product;

    var volEl = byId("compare-volume");
    volEl.value = state.compare.volume;
    byId("compare-volume-out").textContent = fmt(state.compare.volume);
    var pt = PRODUCT[state.compare.product];
    var load = (state.compare.load == null) ? pt.load_default : state.compare.load;
    var loadEl = byId("compare-load");
    loadEl.value = load;
    byId("compare-load-out").textContent = fmt(load);

    on(accSel, "change", function (e) {
      state.compare.accord = e.target.value;
      var a = ACCORD[state.compare.accord];
      state.compare.product = a.product_hint;
      state.compare.load = null;
      renderCompareControls();
      renderCompare();
    });
    on(prodSel, "change", function (e) {
      state.compare.product = e.target.value;
      state.compare.load = null;
      renderCompareControls();
      renderCompare();
    });
    on(volEl, "input", function (e) {
      state.compare.volume = Number(e.target.value);
      byId("compare-volume-out").textContent = fmt(state.compare.volume);
      renderCompare();
    });
    on(loadEl, "input", function (e) {
      state.compare.load = Number(e.target.value);
      byId("compare-load-out").textContent = fmt(state.compare.load);
      renderCompare();
    });
  }

  function renderStudio() {
    var pt = PRODUCT[state.studio.product];
    byId("studio-product").value = state.studio.product;
    byId("studio-product-note").textContent = (isEn() ? pt.name_en : pt.description) + T(" (권장 ", " (recommended ") + fmt(pt.load_min) + "–" + fmt(pt.load_max) + "%, " +
      (pt.exposure === "skin" ? T("피부 도포", "skin leave-on") : T("공간 확산 ×", "ambient ×") + fmt(pt.cap_scale)) + ")";
    var vol = byId("studio-volume");
    vol.value = state.studio.volume;
    byId("studio-volume-out").textContent = fmt(state.studio.volume);
    var loadEl = byId("studio-load");
    var load = (state.studio.load == null) ? pt.load_default : state.studio.load;
    loadEl.value = load;
    byId("studio-load-out").textContent = fmt(load);
    renderStudioItems();
    renderStudioAddOptions();
    renderStudioResults();
  }

  /* =========================================================== COMPARE (v0.2) */
  function compareFormulaB() {
    var s = state.compare;
    var acc = ACCORD[s.accord] || D.accords[1] || D.accords[0];
    var product = s.product || acc.product_hint;
    return {
      accord: acc,
      formula: buildFormula(product, s.volume, s.load, accordItems(acc))
    };
  }

  function renderCompare() {
    var tbody = $("#compare-table tbody");
    if (!tbody) return;
    var a = formulate();
    if (!a) {
      tbody.innerHTML = '<tr><td colspan="5" class="placeholder">배합 A를 먼저 만들어 주세요.</td></tr>';
      byId("compare-summary").innerHTML = "";
      byId("compare-notes").innerHTML = "";
      state.compare.last = null;
      return;
    }
    var bSide = compareFormulaB();
    var b = bSide.formula;
    if (!b) { tbody.innerHTML = '<tr><td colspan="5" class="placeholder">비교 배합 B를 만들 수 없습니다.</td></tr>'; return; }
    var labelA = "A · " + (state.studio.source || prodName(a.pt));
    var labelB = "B · " + T(bSide.accord.name_ko, bSide.accord.name_en);
    var cmp = compareFormulas(a, b, labelA, labelB);
    state.compare.last = cmp;

    tbody.innerHTML = compareTableHtml(cmp);
    byId("compare-summary").innerHTML = cmp.summary.map(function (line) {
      return '<p class="cmp-line">' + esc(line) + "</p>";
    }).join("");
    byId("compare-notes").innerHTML =
      '<div class="cmp-head">' + esc(labelA) + " · " + esc(prodName(a.pt)) + " " + fmt(a.vol) + " mL, " + T("부향률 ", "load ") + fmt(a.load) + "%</div>" +
      notePyramidHtml(a.balance) +
      '<div class="cmp-head">' + esc(labelB) + " · " + esc(prodName(b.pt)) + " " + fmt(b.vol) + " mL, " + T("부향률 ", "load ") + fmt(b.load) + "%</div>" +
      notePyramidHtml(b.balance);
    var bd = byId("compare-boundary");
    if (bd) {
      bd.innerHTML = boundaryText("compare",
        "물성 평균은 향 농축액의 질량 가중 평균입니다. LogP·TPSA는 구조에서 계산한 추정치이고, " +
        "노트 비중·안전 여유분은 각 지표의 경계를 그대로 물려받습니다 — <b>METHOD</b> 탭에서 근거 등급과 출처를 확인하세요.") +
        (isEn() ? " Check evidence grades and sources in the <b>METHOD</b> tab." : "");
    }
  }

  function downloadCompare(kind) {
    var cmp = state.compare.last;
    if (!cmp) return;
    var base = "olfactra-compare-" + cmp.a.formula.pt.id + "-vs-" + cmp.b.formula.pt.id;
    if (kind === "md") {
      download(base + ".md", compareMarkdown(cmp), "text/markdown;charset=utf-8");
    } else {
      download(base + ".json", JSON.stringify({
        schema_version: D.meta.schema_version,
        labels: { a: cmp.a.label, b: cmp.b.label },
        a: { product_type: cmp.a.formula.pt.id, volume_ml: cmp.a.formula.vol, load_pct: cmp.a.formula.load,
             status: cmp.a.formula.status, profile: cmp.a.profile },
        b: { product_type: cmp.b.formula.pt.id, volume_ml: cmp.b.formula.vol, load_pct: cmp.b.formula.load,
             status: cmp.b.formula.status, profile: cmp.b.profile },
        deltas: cmp.deltas, summary: cmp.summary
      }, null, 2), "application/json");
    }
  }

  /* ============================================================ METHOD (v0.2) */
  function kindChip(kind) {
    var labels = { measured: T("측정", "measured"), derived: T("유도·계산", "derived"), heuristic: T("휴리스틱", "heuristic") };
    return '<span class="kind-chip ' + esc(kind) + '">' + esc(labels[kind] || kind) + "</span>";
  }
  var KIND_DESC_EN = {
    measured: "Measured values published in a public dataset or record; the original source (DOI) can be checked directly.",
    derived: "Values calculated from public inputs by a stated, reproducible method; the method and inputs are recorded alongside.",
    heuristic: "Rule-based, curated indicators with no measured target. They are ranking aids, not measurements or predictions."
  };

  function renderMethod() {
    var prov = D.provenance;
    if (!prov) return;
    var host = byId("method-kinds");
    if (host) {
      host.innerHTML = prov.kinds.map(function (k) {
        return '<div class="kind-card ' + esc(k.id) + '">' + kindChip(k.id) +
          '<b>' + esc(String(prov.counts[k.id] || 0)) + T("개 지표", " indicators") + '</b>' +
          '<p>' + esc(T(k.description_ko, KIND_DESC_EN[k.id] || k.description_ko)) + "</p></div>";
      }).join("");
    }
    var list = byId("method-list");
    if (list) {
      list.innerHTML = prov.indicators.map(function (ind, i) {
        var refs = (ind.references || []).map(function (r) {
          return r.link ? '<a href="' + esc(r.link) + '" target="_blank" rel="noopener">' + esc(r.label) + "</a>" : esc(r.label);
        }).join(" · ");
        return '<details class="method-item ' + esc(ind.kind) + '"' + (i < 2 ? " open" : "") + ">" +
          "<summary>" + kindChip(ind.kind) + "<b>" + esc(T(ind.label_ko, ind.label_en)) + "</b>" +
          '<span class="mi-en">' + esc(T(ind.label_en, ind.label_ko)) + "</span>" +
          '<span class="mi-unit mono">' + esc(ind.unit) + "</span></summary>" +
          '<div class="mi-body">' +
          '<p class="mi-formula mono">' + esc(ind.formula) + "</p>" +
          '<p><span class="mi-k">' + T("근거", "Basis") + '</span>' + esc(ind.basis_ko) + "</p>" +
          '<p class="mi-boundary"><span class="mi-k">' + T("경계", "Boundary") + '</span>' + esc(ind.boundary_ko) + "</p>" +
          (ind.inputs && ind.inputs.length ? '<p class="mi-used"><span class="mi-k">' + T("입력", "Inputs") + '</span>' + esc(ind.inputs.join(" · ")) + "</p>" : "") +
          (ind.used_in && ind.used_in.length ? '<p class="mi-used"><span class="mi-k">' + T("쓰이는 곳", "Used in") + '</span>' + esc(ind.used_in.join(" · ")) + "</p>" : "") +
          (refs ? '<p class="mi-refs"><span class="mi-k">' + T("참고", "Reference") + '</span>' + refs + "</p>" : "") +
          "</div></details>";
      }).join("");
    }
    var bounds = byId("method-boundaries");
    if (bounds) {
      var names = [["science", T("과학", "Scientific")], ["safety", T("안전", "Safety")], ["model", T("모델", "Model")], ["clean_room", T("클린룸", "Clean-room")]];
      bounds.innerHTML = names.filter(function (n) { return prov.boundaries[n[0]]; }).map(function (n) {
        return '<div class="bound-item"><b>' + esc(n[1]) + T(" 경계", " boundary") + '</b><p>' + esc(boundaryText(n[0], prov.boundaries[n[0]])) + "</p></div>";
      }).join("");
    }
    var refsHost = byId("method-refs");
    if (refsHost) {
      refsHost.innerHTML = (prov.references || []).map(function (r) {
        return '<div class="ref-item"><b>' + esc(r.label) + "</b><p>" + esc(r.detail) + "</p>" +
          (r.link ? '<a href="' + esc(r.link) + '" target="_blank" rel="noopener" class="mono">' + esc(r.link) + "</a>" : "") + "</div>";
      }).join("");
    }
  }

  /* ============================================================= ATLAS tab */
  function renderAtlasCats() {
    var host = byId("atlas-cats");
    host.innerHTML = '<button type="button" class="chip' + (state.atlas.cat ? "" : " is-on") +
      '" data-cat="">전체</button>' + D.meta.categories.map(function (c) {
        return '<button type="button" class="chip' + (state.atlas.cat === c.id ? " is-on" : "") +
          '" data-cat="' + esc(c.id) + '">' + esc(c.label) + "</button>";
      }).join("");
    $$("#atlas-cats .chip").forEach(function (b) {
      b.addEventListener("click", function () {
        state.atlas.cat = b.getAttribute("data-cat") || null;
        renderAtlasCats(); renderAtlasGrid(); renderAtlasTimeline();
      });
    });
  }

  function atlasFiltered() {
    var qy = state.atlas.q.trim().toLowerCase();
    return D.atlas.filter(function (e) {
      if (state.atlas.cat && e.category !== state.atlas.cat) return false;
      if (!qy) return true;
      var hay = [e.name_ko, e.name_en, e.botanical, e.region, e.material_part, e.story, e.science,
        e.use_ko, e.category_label].concat(e.molecules.map(function (id) { return MOL[id] ? MOL[id].name_ko + " " + MOL[id].name : id; }))
        .join(" ").toLowerCase();
      return hay.indexOf(qy) >= 0;
    });
  }

  function yearLabel(y) {
    return y < 0 ? "기원전 " + Math.abs(y) : (y >= 1000 ? String(y) : "기원후 " + y);
  }

  function renderAtlasTimeline() {
    var host = byId("atlas-timeline");
    var list = atlasFiltered();
    var max = Math.max.apply(null, list.map(function (e) { return e.year; }).concat([1]));
    host.innerHTML = list.map(function (e) {
      var left = clamp((e.year + 3000) / (max + 3000) * 100, 0, 100);
      return '<button type="button" class="tl-item' + (state.atlas.selected === e.id ? " is-on" : "") +
        '" data-entry="' + esc(e.id) + '" title="' + esc(e.name_ko + " · " + e.era_label) + '">' +
        '<span class="tl-year">' + esc(yearLabel(e.year)) + '</span><i class="tl-dot"></i>' +
        '<span class="tl-name">' + esc(e.name_ko.split(" · ")[0]) + "</span></button>";
    }).join("") || '<p class="placeholder">해당 조건의 항목이 없습니다.</p>';
    $$("#atlas-timeline [data-entry]").forEach(function (b) {
      b.addEventListener("click", function () { openEntry(b.getAttribute("data-entry")); });
    });
  }

  function renderAtlasGrid() {
    var host = byId("atlas-grid");
    var list = atlasFiltered();
    host.innerHTML = list.map(function (e) {
      var mols = e.molecules.slice(0, 3).map(function (id) { return MOL[id] ? MOL[id].name_ko : id; }).join(" · ");
      return '<button type="button" class="atlas-card' + (state.atlas.selected === e.id ? " is-on" : "") +
        '" data-entry="' + esc(e.id) + '"><span class="ac-top"><span class="ac-cat">' + esc(e.category_label) +
        '</span><span>' + esc(yearLabel(e.year)) + "</span></span><b>" + esc(e.name_ko) + "</b>" +
        (e.botanical && e.botanical !== "—" ? "<em>" + esc(e.botanical) + "</em>" : "") +
        '<span class="ac-region">' + esc(e.region) + "</span>" +
        '<span class="ac-mol">' + esc(mols) + "</span></button>";
    }).join("") || '<p class="placeholder">검색 결과가 없습니다.</p>';
    $$("#atlas-grid [data-entry]").forEach(function (b) {
      b.addEventListener("click", function () { openEntry(b.getAttribute("data-entry")); });
    });
  }

  function scrollToDetail() {
    var el = byId("atlas-detail");
    if (el && !el.hidden) el.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function openEntry(id) {
    state.atlas.selected = id;
    var e = D.atlas.filter(function (x) { return x.id === id; })[0];
    var host = byId("atlas-detail");
    if (!e) { host.hidden = true; return; }
    var mols = e.molecules.map(function (mid) {
      var m = MOL[mid];
      return '<button type="button" class="mol-chip" data-mol="' + esc(mid) + '">' +
        esc(m ? m.name_ko : mid) + " · " + esc(m ? m.formula : "") + "</button>";
    }).join("");
    host.hidden = false;
    host.innerHTML = '<div class="ad-head"><div><h3>' + esc(e.name_ko) + '</h3><p class="bot">' + esc(e.botanical) +
      '</p></div><div><p class="mono" style="color:var(--muted)">' + esc(e.name_en) + "</p></div></div>" +
      '<div class="ad-meta"><span>' + esc(e.category_label) + "</span><span>" + esc(e.era_label) +
      "</span><span>" + esc(e.region) + "</span><span>" + esc(e.material_part) + "</span></div>" +
      '<div class="ad-section"><h4>이야기</h4><p>' + esc(e.story) + "</p></div>" +
      '<div class="ad-section"><h4>과학</h4><p>' + esc(e.science) + "</p></div>" +
      '<div class="ad-section"><h4>향 분자</h4><div class="ad-mols">' + mols + "</div>" +
      '<p class="tiny-note">분자를 누르면 MOLECULE 탭에서 구조와 유사 분자를 볼 수 있습니다.</p></div>' +
      '<div class="ad-section"><h4>쓰임</h4><p>' + esc(e.use_ko) + "</p></div>" +
      '<div class="ad-section"><h4>근거 문헌</h4><ul>' + e.sources.map(function (s) {
        return "<li><b>" + esc(s.label) + "</b> — " + esc(s.detail) + "</li>";
      }).join("") + "</ul></div>" +
      (e.caution ? '<div class="ad-caution"><b>주의</b> · ' + esc(e.caution) + "</div>" : "") +
      (e.conservation ? '<div class="ad-cons"><b>보전</b> · ' + esc(e.conservation) + "</div>" : "") +
      '<div class="row"><button type="button" class="btn small" id="ad-close">닫기</button></div>';
    $$("#atlas-detail [data-mol]").forEach(function (b) {
      b.addEventListener("click", function () { selectMolecule(b.getAttribute("data-mol")); });
    });
    on(byId("ad-close"), "click", function () { host.hidden = true; state.atlas.selected = null; renderAtlasGrid(); renderAtlasTimeline(); });
    renderAtlasGrid(); renderAtlasTimeline();
    scrollToDetail();
  }

  /* ========================================================== MOLECULE tab */
  function selectMolecule(id) {
    state.mol.selected = id;
    state.mol.cell = null;
    setTab("molecule");
    renderMoleculeDetail();
    drawMoleculeViews();
  }

  function renderMoleculeDetail() {
    var host = byId("mol-detail");
    var m = MOL[state.mol.selected];
    if (!m) { host.innerHTML = '<p class="placeholder">지도에서 분자를 선택하세요.</p>'; return; }
    var fam = Object.keys(m.families).sort(function (a, b) { return m.families[b] - m.families[a]; });
    var sims = MOL_LIST.filter(function (x) { return x.id !== m.id; }).map(function (x) {
      return { m: x, s: similarity(m, x), b: blendScore(m, x) };
    }).sort(function (a, b) { return b.s - a.s; }).slice(0, 5);
    var blends = MOL_LIST.filter(function (x) { return x.id !== m.id; }).map(function (x) {
      return { m: x, b: blendScore(m, x) };
    }).sort(function (a, b) { return b.b - a.b; }).slice(0, 4);
    var atlasLinks = D.atlas.filter(function (e) { return e.molecules.indexOf(m.id) >= 0; });

    host.innerHTML = '<div class="mol-head"><div class="mol-svg">' + (m.svg || "") + "</div><div>" +
      "<h3>" + esc(m.name) + '</h3><p class="ko">' + esc(m.name_ko) + " · " + esc(NOTE_LABEL[m.note]) +
      " 노트</p><p class=\"mol-id\">" + esc(m.smiles) + "</p></div></div>" +
      '<div class="fam-bars">' + fam.map(function (f) {
        return '<div class="fam-row"><span>' + esc(FAM_LABEL[f]) + '</span><div class="bar"><i style="width:' +
          (m.families[f] * 100).toFixed(0) + '%"></i></div><em>' + m.families[f].toFixed(2) + "</em></div>";
      }).join("") + "</div>" +
      '<dl class="kv">' +
      "<dt>분자식</dt><dd class=\"mono\">" + esc(m.formula) + "</dd>" +
      "<dt>분자량</dt><dd class=\"mono\">" + fmt(m.molecular_weight) + " g/mol</dd>" +
      "<dt>계산 LogP</dt><dd class=\"mono\">" + (m.logp == null ? "—" : fmt(m.logp, 2)) +
      " <span style=\"color:var(--muted)\">유도(Crippen)</span></dd>" +
      "<dt>TPSA</dt><dd class=\"mono\">" + (m.tpsa == null ? "—" : fmt(m.tpsa, 1)) +
      " Å² <span style=\"color:var(--muted)\">유도(Ertl)</span></dd>" +
      "<dt>CAS</dt><dd class=\"mono\">" + esc(m.cas || "—") + "</dd>" +
      "<dt>작용기</dt><dd>" + esc(m.functional_group) + "</dd>" +
      "<dt>휘발성</dt><dd class=\"mono\">" + m.volatility.toFixed(2) + " (1=가장 빠름)</dd>" +
      "<dt>밀도</dt><dd class=\"mono\">" + fmt(m.density_g_ml, 2) + " g/mL · " + (m.state === "liquid" ? "액체" : "고체") + "</dd>" +
      "<dt>향</dt><dd>" + esc(m.descriptor_ko) + "<br><span style=\"color:var(--muted)\">" + esc(m.descriptor_en) + "</span></dd>" +
      "<dt>급원</dt><dd>" + esc(m.natural_sources.join(", ")) + "</dd>" +
      "<dt>실무 상한</dt><dd>" + fmt(m.working_cap_pct) + "% <span style=\"color:var(--muted)\">— " + esc(m.cap_basis) + "</span></dd>" +
      "<dt>PubChem</dt><dd><a href=\"https://pubchem.ncbi.nlm.nih.gov/compound/" + m.pubchem_cid +
      "\" target=\"_blank\" rel=\"noopener\">CID " + m.pubchem_cid + "</a></dd>" +
      "</dl>" +
      moleculePyrfumeHtml(m) +
      '<div class="ad-section"><h4>유사 향조</h4><ul class="similar">' + sims.map(function (s) {
        return "<li><span class=\"sc\">" + s.s.toFixed(2) + '</span><button type="button" data-sim="' + esc(s.m.id) +
          '">' + esc(s.m.name_ko) + "</button><span class=\"mono\" style=\"color:var(--muted)\">" + esc(NOTE_LABEL[s.m.note]) + "</span></li>";
      }).join("") + "</ul></div>" +
      '<div class="ad-section"><h4>블렌딩 조화 상위</h4><ul class="similar">' + blends.map(function (s) {
        return "<li><span class=\"sc\">" + s.b.toFixed(2) + '</span><button type="button" data-sim="' + esc(s.m.id) +
          '">' + esc(s.m.name_ko) + "</button><span class=\"mono\" style=\"color:var(--muted)\">" + esc(NOTE_LABEL[s.m.note]) + "</span></li>";
      }).join("") + "</ul><p class=\"tiny-note\">조화 점수는 향조 겹침·노트 거리·보완 관계의 합성 지표입니다. 실제 혼합의 냄새를 보장하지 않습니다.</p></div>" +
      (atlasLinks.length ? '<div class="ad-section"><h4>관련 아카이브</h4><div class="ad-mols">' + atlasLinks.map(function (e) {
        return '<button type="button" class="mol-chip" data-entry="' + esc(e.id) + '">' + esc(e.name_ko) + "</button>";
      }).join("") + "</div></div>" : "") +
      '<div class="row tight"><button type="button" class="btn small" id="mol-add-studio">STUDIO에 추가</button></div>';

    $$("#mol-detail [data-sim]").forEach(function (b) {
      b.addEventListener("click", function () { state.mol.selected = b.getAttribute("data-sim"); renderMoleculeDetail(); drawMoleculeViews(); });
    });
    $$("#mol-detail [data-entry]").forEach(function (b) {
      b.addEventListener("click", function () { setTab("atlas"); openEntry(b.getAttribute("data-entry")); });
    });
    on(byId("mol-add-studio"), "click", function () {
      if (!state.studio.items.some(function (i) { return i.id === m.id; })) {
        state.studio.items.push({ id: m.id, share: 10 });
        state.studio.source = state.studio.source ? state.studio.source + " (편집)" : "직접 배합";
      }
      saveStudio(); renderStudio(); setTab("studio");
    });

    if (window.OLFACTRA3D) window.OLFACTRA3D.select(m.id);
  }

  /* --------------------------------------------------------- canvas: map */
  var mapHit = [];
  function setupCanvas(canvas, cssHeight) {
    var dpr = window.devicePixelRatio || 1;
    var rect = canvas.getBoundingClientRect();
    var w = rect.width || canvas.clientWidth || 640;
    var h = cssHeight || rect.height || canvas.clientHeight || 360;
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    canvas.style.height = h + "px";
    var ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { ctx: ctx, w: w, h: h };
  }

  function drawMap() {
    var canvas = byId("mol-map");
    if (!canvas || canvas.offsetParent === null) return;
    var cssH = window.innerWidth < 700 ? 320 : 420;
    var s = setupCanvas(canvas, cssH);
    var ctx = s.ctx, W = s.w, H = s.h;
    var pad = { l: 52, r: 16, t: 26, b: 38 };
    var minW = 96, maxW = 260;
    var x = function (mw) { return pad.l + (clamp(mw, minW, maxW) - minW) / (maxW - minW) * (W - pad.l - pad.r); };
    var y = function (v) { return pad.t + (1 - clamp(v, 0, 1)) * (H - pad.t - pad.b); };

    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = "#FAF9F5";
    ctx.fillRect(0, 0, W, H);

    // grid
    ctx.strokeStyle = "#E4E1D8";
    ctx.lineWidth = 1;
    ctx.font = "10px ui-monospace, monospace";
    ctx.fillStyle = "#6B6A64";
    ctx.textAlign = "right";
    [0, 0.25, 0.5, 0.75, 1].forEach(function (v) {
      var yy = y(v);
      ctx.beginPath(); ctx.moveTo(pad.l, yy); ctx.lineTo(W - pad.r, yy); ctx.stroke();
      ctx.fillText(v.toFixed(2), pad.l - 8, yy + 3);
    });
    ctx.textAlign = "left";
    [100, 136, 170, 204, 238].forEach(function (mw) {
      if (mw > maxW) return;
      var xx = x(mw);
      ctx.beginPath(); ctx.moveTo(xx, pad.t); ctx.lineTo(xx, H - pad.b); ctx.stroke();
      ctx.fillText(String(mw), xx - 8, H - pad.b + 14);
    });
    // note bands
    var bands = [["base", 0, 0.34, "#EEF2EC"], ["middle", 0.34, 0.68, "#FBF0EA"], ["top", 0.68, 1, "#FBF6E7"]];
    bands.forEach(function (b) {
      ctx.fillStyle = b[3];
      ctx.globalAlpha = 0.5;
      ctx.fillRect(pad.l, y(b[2]), W - pad.l - pad.r, y(b[1]) - y(b[2]));
      ctx.globalAlpha = 1;
      ctx.fillStyle = "#9A968B";
      ctx.fillText(NOTE_LABEL[b[0]], W - pad.r - 26, y(b[2]) + 12);
    });

    ctx.fillStyle = "#6B6A64";
    ctx.textAlign = "center";
    ctx.fillText("분자량 (g/mol) →", pad.l + (W - pad.l - pad.r) / 2, H - 6);
    ctx.textAlign = "left";
    ctx.fillStyle = "#6B6A64";
    ctx.fillText("↑ 휘발성 (1 = 빠름)", 6, 13);

    mapHit = [];
    var sel = state.mol.selected;
    MOL_LIST.forEach(function (m) {
      var dim = state.mol.family && !(m.families[state.mol.family] >= 0.2);
      var cx = x(m.molecular_weight), cy = y(m.volatility);
      var r = 5 + (m.molecular_weight - 100) / 160 * 7;
      var color = FAM_COLOR[Object.keys(m.families).sort(function (a, b) { return m.families[b] - m.families[a]; })[0]] || "#7A6248";
      ctx.globalAlpha = dim ? 0.16 : 1;
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
      ctx.fillStyle = color;
      ctx.fill();
      if (m.id === sel) {
        ctx.strokeStyle = "#141413"; ctx.lineWidth = 2; ctx.stroke();
      } else {
        ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 1; ctx.stroke();
      }
      ctx.globalAlpha = 1;
      mapHit.push({ id: m.id, x: cx, y: cy, r: r + 3, m: m });
    });

    if (sel && MOL[sel]) {
      var mm = MOL[sel];
      var sx = x(mm.molecular_weight), sy = y(mm.volatility);
      ctx.font = "600 11px 'Noto Sans KR', sans-serif";
      var label = mm.name_ko;
      var tw = ctx.measureText(label).width;
      var bx = clamp(sx + 10, pad.l, W - tw - 18);
      var byy = clamp(sy - 8, 14, H - pad.b - 4);
      ctx.fillStyle = "rgba(20,20,19,.92)";
      ctx.fillRect(bx - 5, byy - 12, tw + 10, 17);
      ctx.fillStyle = "#FAF9F5";
      ctx.fillText(label, bx, byy);
    }
  }

  function bindMap() {
    var canvas = byId("mol-map");
    if (!canvas) return;
    var tip = null;
    function nearest(ev) {
      var rect = canvas.getBoundingClientRect();
      var px = ev.clientX - rect.left, py = ev.clientY - rect.top;
      var best = null, bd = 1e9;
      mapHit.forEach(function (h) {
        var d = Math.hypot(h.x - px, h.y - py);
        if (d < h.r && d < bd) { bd = d; best = h; }
      });
      return best;
    }
    canvas.addEventListener("click", function (ev) {
      var hit = nearest(ev);
      if (hit) { state.mol.selected = hit.id; renderMoleculeDetail(); drawMap(); }
    });
    canvas.addEventListener("mousemove", function (ev) {
      var hit = nearest(ev);
      canvas.style.cursor = hit ? "pointer" : "crosshair";
      canvas.title = hit ? (hit.m.name_ko + " · " + hit.m.name + " · " + hit.m.formula + " · " + hit.m.descriptor_ko) : "";
    });
  }

  /* ------------------------------------------------------ canvas: matrix */
  var matrixHit = [];
  function drawMatrix() {
    var canvas = byId("mol-matrix");
    if (!canvas || canvas.offsetParent === null) return;
    var cssH = window.innerWidth < 700 ? 380 : 340;
    var s = setupCanvas(canvas, cssH);
    var ctx = s.ctx, W = s.w, H = s.h;
    var padL = 74, padT = 26, padR = 12, padB = 14;
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = "#FAF9F5"; ctx.fillRect(0, 0, W, H);
    var cols = NOTES.length, rows = FAMILIES.length;
    var cw = (W - padL - padR) / cols;
    var ch = (H - padT - padB) / rows;
    var counts = {};
    FAMILIES.forEach(function (f) { NOTES.forEach(function (n) { counts[f.id + "|" + n.id] = []; }); });
    MOL_LIST.forEach(function (m) {
      Object.keys(m.families).forEach(function (f) { if (m.families[f] >= 0.2) counts[f + "|" + m.note].push(m.id); });
    });
    var maxC = 1;
    Object.keys(counts).forEach(function (k) { maxC = Math.max(maxC, counts[k].length); });

    matrixHit = [];
    ctx.font = "11px 'Noto Sans KR', sans-serif";
    NOTES.forEach(function (n, j) {
      ctx.fillStyle = "#6B6A64";
      ctx.fillText(n.label, padL + j * cw + cw / 2 - 8, padT - 8);
    });
    FAMILIES.forEach(function (f, i) {
      ctx.fillStyle = "#3C3A35";
      ctx.fillText(f.label, 10, padT + i * ch + ch / 2 + 4);
      NOTES.forEach(function (n, j) {
        var ids = counts[f.id + "|" + n.id];
        var c = ids.length / maxC;
        var xx = padL + j * cw, yy = padT + i * ch;
        ctx.fillStyle = ids.length
          ? "rgba(217,119,87," + (0.10 + c * 0.72).toFixed(2) + ")"
          : "#F4F2EB";
        if (state.mol.cell && state.mol.cell === f.id + "|" + n.id) ctx.fillStyle = "#141413";
        ctx.fillRect(xx + 2, yy + 2, cw - 4, ch - 4);
        ctx.fillStyle = (c > 0.55 || (state.mol.cell === f.id + "|" + n.id)) ? "#FAF9F5" : "#3C3A35";
        if (ids.length) ctx.fillText(String(ids.length), xx + cw / 2 - 3, yy + ch / 2 + 4);
        matrixHit.push({ key: f.id + "|" + n.id, x: xx, y: yy, w: cw, h: ch, ids: ids, fam: f.id, note: n.id });
      });
    });
    ctx.fillStyle = "#9A968B";
    ctx.font = "10px ui-monospace, monospace";
    ctx.fillText("셀 = 해당 향조(0.2 이상) · 노트의 분자 수 (최대 " + maxC + ")", padL, H - 2);
  }

  function bindMatrix() {
    var canvas = byId("mol-matrix");
    if (!canvas) return;
    canvas.addEventListener("click", function (ev) {
      var rect = canvas.getBoundingClientRect();
      var px = ev.clientX - rect.left, py = ev.clientY - rect.top;
      var hit = matrixHit.filter(function (h) {
        return px >= h.x && px <= h.x + h.w && py >= h.y && py <= h.y + h.h;
      })[0];
      if (!hit || !hit.ids.length) return;
      state.mol.cell = (state.mol.cell === hit.key) ? null : hit.key;
      if (state.mol.cell) {
        state.mol.family = hit.fam;
        state.mol.selected = hit.ids[0];
        renderMoleculeDetail();
        renderLegend();
      }
      drawMap(); drawMatrix();
    });
  }

  function renderLegend() {
    var host = byId("mol-legend");
    host.innerHTML = FAMILIES.map(function (f) {
      return '<button type="button" class="legend-item' + (state.mol.family === f.id ? " is-on" : "") +
        '" data-fam="' + esc(f.id) + '"><i class="sq" style="background:' + FAM_COLOR[f.id] + '"></i>' +
        esc(f.label) + "</button>";
    }).join("") + '<span class="legend-item" style="cursor:default">원 크기 = 분자량</span>';
    $$("#mol-legend [data-fam]").forEach(function (b) {
      b.addEventListener("click", function () {
        var f = b.getAttribute("data-fam");
        state.mol.family = (state.mol.family === f) ? null : f;
        renderLegend(); drawMap();
      });
    });
  }

  function drawMoleculeViews() { drawMap(); drawMatrix(); }


  /* ============================================================ BALANCE (v0.3) */
  // Mirrors olfactra_core.studio.balance_diagnosis: note bands against heuristic
  // working ranges, and ceiling fixes that are *recomputed* before they are shown.
  function balanceTargets(exposure) {
    var t = (D.gcms && D.gcms.note_targets) || {};
    return t[exposure] || t.skin || { top: [15, 35], middle: [30, 50], base: [20, 40] };
  }

  function refitShares(f, changes) {
    var items = f.rows.map(function (r) {
      return { id: r.m.id, share: (changes && changes[r.m.id] != null) ? changes[r.m.id] : r.share };
    });
    return buildFormula(f.pt.id, f.vol, f.load, items);
  }

  function maxShareFor(f, id, targetRatio) {
    var row = null;
    f.rows.forEach(function (r) { if (r.m.id === id) row = r; });
    if (!row) return 0;
    function ratioAt(share) {
      var probe = refitShares(f, (function () { var o = {}; o[id] = share; return o; })());
      if (!probe) return 0;
      var hit = null;
      probe.rows.forEach(function (r) { if (r.m.id === id) hit = r; });
      return hit ? hit.ratio : 0;
    }
    if (row.ratio <= targetRatio) return rounded(row.share);
    var lo = 0, hi = row.share;
    if (ratioAt(0) > targetRatio) return 0;
    for (var i = 0; i < 30; i++) {
      var mid = (lo + hi) / 2;
      if (ratioAt(mid) <= targetRatio) lo = mid; else hi = mid;
    }
    var share = Math.round(lo * 10) / 10;
    while (share > 0 && ratioAt(share) > targetRatio) share = Math.round((share - 0.1) * 10) / 10;
    return Math.max(0, share);
  }

  function maxLoadFor(f) {
    function worst(load) {
      var probe = buildFormula(f.pt.id, f.vol, load, f.rows.map(function (r) { return { id: r.m.id, share: r.share }; }));
      if (!probe) return 1e9;
      return probe.rows.reduce(function (m, r) { return Math.max(m, r.ratio); }, 0);
    }
    if (worst(0.5) > 1) return 0.5;
    if (worst(60) <= 1) return 60;
    var lo = 0.5, hi = 60;
    for (var i = 0; i < 30; i++) {
      var mid = (lo + hi) / 2;
      if (worst(mid) <= 1) lo = mid; else hi = mid;
    }
    return Math.round(lo * 10) / 10;
  }

  function balanceDiagnosis(f) {
    var targets = balanceTargets(f.pt.exposure);
    var share = {
      top: (f.balance.top || 0) * 100,
      middle: (f.balance.middle || 0) * 100,
      base: (f.balance.base || 0) * 100
    };
    var flags = [];
    NOTES.forEach(function (n) {
      var lo = targets[n.id][0], hi = targets[n.id][1], v = share[n.id];
      if (v > hi + 0.5) flags.push({ code: n.id + "_heavy", note: n.id, excess: v - hi,
        detail: T(n.label + " 노트가 " + fmt(v, 1) + "%로 작업 범위 " + fmt(lo) + "–" + fmt(hi) + "%를 넘습니다.", NOTE_EN[n.id] + " note is " + fmt(v, 1) + "%, above the working band " + fmt(lo) + "–" + fmt(hi) + "%.") });
      else if (v < lo - 0.5) flags.push({ code: n.id + "_thin", note: n.id, excess: lo - v,
        detail: T(n.label + " 노트가 " + fmt(v, 1) + "%로 작업 범위 " + fmt(lo) + "–" + fmt(hi) + "%에 못 미칩니다.", NOTE_EN[n.id] + " note is " + fmt(v, 1) + "%, below the working band " + fmt(lo) + "–" + fmt(hi) + "%.") });
    });
    var minMaterials = (D.gcms && D.gcms.min_materials) || 3;
    if (f.rows.length < minMaterials) {
      flags.push({ code: "few_materials", detail: T("원료가 " + f.rows.length + "종입니다 — 노트 피라미드를 읽으려면 최소 " + minMaterials + "종이 필요합니다.", "Only " + f.rows.length + " material(s) — a note pyramid needs at least " + minMaterials + " materials to read.") });
    }
    var biggest = null;
    f.rows.forEach(function (r) { if (!biggest || r.share > biggest.share) biggest = r; });
    var singleWarn = (D.gcms && D.gcms.single_material_share_warn) || 50;
    if (biggest && biggest.share >= singleWarn) {
      flags.push({ code: "single_material", detail: T(biggest.m.name_ko + " 한 종이 농축액의 " + fmt(biggest.share, 1) + "%를 차지합니다.", molName(biggest.m) + " alone takes " + fmt(biggest.share, 1) + "% of the concentrate.") });
    }

    var tight = [], caps = {}, deficit = 0;
    f.rows.slice().sort(function (a, b) { return b.ratio - a.ratio; }).forEach(function (r) {
      if (r.status === "ok") return;
      var cap = maxShareFor(f, r.m.id, r.status === "over" ? 1.0 : 0.6);
      caps[r.m.id] = cap;
      deficit += Math.max(0, r.share - cap);
      tight.push({ id: r.m.id, name: molName(r.m), status: r.status, cap: cap, share: r.share,
        reduction: rounded(r.share - cap), ratio: r.ratio });
    });
    var pool = f.rows.filter(function (r) { return caps[r.m.id] == null; });
    var verified = f;
    if (tight.length) {
      var changes = {};
      f.rows.forEach(function (r) { if (caps[r.m.id] != null) changes[r.m.id] = caps[r.m.id]; });
      if (deficit > 0 && pool.length) {
        var poolTotal = pool.reduce(function (s, r) { return s + r.share; }, 0);
        pool.forEach(function (r) { changes[r.m.id] = r.share + deficit * r.share / poolTotal; });
      }
      verified = refitShares(f, changes) || f;
    }

    var worstRatio = f.rows.reduce(function (m, r) { return Math.max(m, r.ratio); }, 0);
    var headroom = rounded(Math.max(0, 1 - worstRatio) * 1000) / 10;
    var loadCeiling = maxLoadFor(f);
    var suggestions = [];
    var over = tight.filter(function (t) { return t.status === "over"; });
    var caution = tight.filter(function (t) { return t.status === "caution" && t.reduction >= 0.1; });
    if (over.length) {
      var parts = over.map(function (t) { return t.name + " " + fmt(t.share, 1) + "%→" + fmt(t.cap, 1) + "%"; }).join(", ");
      suggestions.push(T("상한 초과 원료를 줄이세요 — " + parts + ". " +
        (pool.length
          ? "줄인 몫을 상한 안에 있는 원료에 나눠 재계산하면 판정은 '" + statusKo(verified.status) + "'입니다."
          : "다만 상한에 걸린 원료가 조성의 전부라 비중만 바꿔서는 해결되지 않습니다 — 상한이 높은 원료를 더하거나 부향률을 낮추세요."),
        "Reduce the materials over their ceiling — " + parts + ". " +
        (pool.length
          ? "Recomputing after sharing the removed amount among materials inside their ceiling gives the verdict '" + statusKo(verified.status) + "'."
          : "Every material is at its ceiling, so re-weighting alone cannot fix it — add a higher-ceiling material or lower the load.")));
      suggestions.push(T("조성을 그대로 두려면 부향률을 " + fmt(loadCeiling) + "% 이하로 낮춰야 상한 안에 들어옵니다.",
        "To keep this composition unchanged, lower the load to " + fmt(loadCeiling) + "% or less."));
    }
    if (caution.length && !over.length) {
      suggestions.push(T("상한의 60%를 넘는 원료가 있습니다 — " +
        caution.map(function (t) { return t.name + " " + fmt(t.share, 1) + "%→" + fmt(t.cap, 1) + "%"; }).join(", ") +
        "로 낮추면 감작 여유가 생깁니다 (현재 판정은 '" + statusKo(f.status) + "').",
        "Some materials exceed 60% of their ceiling — lowering " + caution.map(function (t) { return t.name + " " + fmt(t.share, 1) + "%→" + fmt(t.cap, 1) + "%"; }).join(", ") + " leaves sensitisation room (verdict now: '" + statusKo(f.status) + "')."));
    }
    if (!tight.length && headroom >= 40) {
      suggestions.push(T("상한 여유가 " + fmt(headroom, 1) + "% 남아 있습니다 — 이 조성은 부향률 " + fmt(loadCeiling) +
        "%까지 상한 안에 들어옵니다(권장 범위 " + fmt(f.pt.load_min) + "–" + fmt(f.pt.load_max) + "%는 별도로 지키세요).",
        fmt(headroom, 1) + "% of ceiling headroom remains — this composition stays inside every ceiling up to a load of " + fmt(loadCeiling) + "% (keep the recommended range " + fmt(f.pt.load_min) + "–" + fmt(f.pt.load_max) + "% separately)."));
    }
    flags.forEach(function (fl) {
      if (/_heavy$/.test(fl.code)) {
        var note = fl.note;
        var donor = null;
        f.rows.forEach(function (r) { if (r.m.note === note && r.status === "ok" && (!donor || r.share > donor.share)) donor = r; });
        var text = fl.detail + T(" " + fmt(fl.excess, 1) + "%p만큼 다른 노트로 옮기는 것을 검토하세요", " Consider moving " + fmt(fl.excess, 1) + " pp to another note");
        if (donor) {
          var move = rounded(Math.min(fl.excess, donor.share * 0.6));
          text += T(" (예: " + donor.m.name_ko + " " + fmt(donor.share, 1) + "%에서 " + fmt(move, 1) + "%p 감소 → " +
            fmt(Math.max(0, donor.share - move), 1) + "%)",
            " (e.g. " + donor.m.name + " " + fmt(donor.share, 1) + "% → " + fmt(Math.max(0, donor.share - move), 1) + "%, −" + fmt(move, 1) + " pp)");
        }
        suggestions.push(text + T(" — 작업 범위 상단은 " + fmt(targets[note][1]) + "%입니다.", " — the top of the working band is " + fmt(targets[note][1]) + "%."));
      } else if (/_thin$/.test(fl.code)) {
        var lo = targets[fl.note][0];
        var donor2 = null;
        f.rows.forEach(function (r) { if (r.m.note !== fl.note && r.status === "ok" && (!donor2 || r.share > donor2.share)) donor2 = r; });
        var text2 = fl.detail + T(" " + fmt(fl.excess, 1) + "%p 늘리는 것을 검토하세요", " Consider raising it by " + fmt(fl.excess, 1) + " pp");
        if (donor2) {
          var move2 = rounded(Math.min(fl.excess, donor2.share * 0.6));
          text2 += T(" (예: " + donor2.m.name_ko + "에서 " + fmt(move2, 1) + "%p 감소 → 해당 노트로 이동)",
            " (e.g. take " + fmt(move2, 1) + " pp from " + donor2.m.name + ")");
        }
        suggestions.push(text2 + T(" — 작업 범위 하단은 " + fmt(lo) + "%입니다.", " — the bottom of the working band is " + fmt(lo) + "%."));
      } else if (fl.code === "few_materials") {
        suggestions.push(fl.detail + T(" 원료를 더하면 향조·노트를 나눠 설계할 수 있습니다.", " Adding materials lets you design separate odour families and notes."));
      } else if (fl.code === "single_material") {
        suggestions.push(fl.detail + T(" 한 원료가 절반을 넘으면 다른 노트가 눌립니다.", " When one material passes half the blend, other notes are crowded out."));
      }
    });
    if (!flags.length && !tight.length) suggestions.unshift(T("노트 균형과 안전 상한이 모두 작업 범위 안에 있습니다.", "Note balance and safety ceilings are both inside their working ranges."));

    return {
      note_share_pct: { top: rounded(share.top), middle: rounded(share.middle), base: rounded(share.base) },
      targets: targets, flags: flags, tight: tight, headroom: headroom,
      load_ceiling: loadCeiling, verified_status: verified.status, suggestions: suggestions,
      boundary: T("노트 작업 범위와 보완 제안은 공개 조향 관행을 요약한 휴리스틱입니다. 제안값은 같은 계량 모델로 " +
        "재계산해 상한 이내임을 확인한 값이지만, 향의 좋음·지속시간·안전성 평가를 보장하지 않습니다.",
        "The note bands and suggestions are a heuristic summary of public perfumery practice. Suggested values were recomputed with the same dilution model and confirmed inside the ceiling, but they do not guarantee how pleasant, long-lasting or safe the blend is.")
    };
  }

  /* ========================================================= SCENARIOS (v0.4) */
  // Mirrors olfactra_core.studio.evaluate_scenarios: one concentrate, three
  // exposure routes, the same formulation arithmetic and the same safety gate.
  function scenarioBandLabels(diag) {
    return diag.flags.filter(function (fl) { return /_(heavy|thin)$/.test(fl.code); })
      .map(function (fl) {
        var label = fl.note ? noteLabel(fl.note) : "";
        return label + (/_heavy$/.test(fl.code) ? T(" 편중", " heavy") : T(" 부족", " thin"));
      });
  }

  function evaluateScenarios(items) {
    var rows = [];
    (D.scenarios || []).forEach(function (s) {
      var f = buildFormula(s.product_type, s.volume_ml, s.load_pct, items);
      if (!f) return;
      var d = balanceDiagnosis(f);
      var worst = f.rows.reduce(function (m, r) { return Math.max(m, r.ratio); }, 0);
      rows.push({
        id: s.id, label_ko: s.label_ko, label_en: s.label_en, purpose_ko: s.purpose_ko,
        ifra_category: s.ifra_category, product_type: s.product_type,
        product_type_name_ko: s.product_type_name_ko, exposure: s.exposure, cap_scale: s.cap_scale,
        volume_ml: s.volume_ml, load_pct: s.load_pct,
        finished_load_pct_ww: Math.round(f.finishedLoad * 1000) / 1000,
        status: f.status, status_ko: statusKo(f.status),
        max_cap_ratio: Math.round(worst * 1000) / 1000,
        headroom_pct: Math.round(Math.max(0, 1 - worst) * 1000) / 10,
        max_load_pct: d.load_ceiling,
        recommended_load_pct: s.recommended_load_pct,
        within_recommended_load: (s.load_pct >= s.recommended_load_pct.min && s.load_pct <= s.recommended_load_pct.max),
        recommended_range_safe: d.load_ceiling >= s.recommended_load_pct.max,
        allergens: f.allergens.slice(), warnings: f.warnings.length,
        note_share_pct: d.note_share_pct, balance_flags: d.flags.map(function (fl) { return fl.code; }),
        outside_bands: scenarioBandLabels(d),
        tight_materials: d.tight.map(function (t) { return t.name; }),
        headroom_limited_by: (function () {
          var top = null;
          f.rows.forEach(function (r) { if (!top || r.ratio > top.ratio) top = r; });
          return top ? top.m.name_ko : null;
        })()
      });
    });
    if (!rows.length) return null;
    var byLoad = rows.slice().sort(function (a, b) { return a.max_load_pct - b.max_load_pct; });
    var binding = byLoad[0], loosest = byLoad[byLoad.length - 1];
    var roomiest = rows.slice().sort(function (a, b) { return b.headroom_pct - a.headroom_pct; })[0];
    var statusLine = rows.map(function (r) { return T(r.label_ko, r.label_en) + " " + statusKo(r.status); }).join(" · ");
    var bindingLabel = T(binding.label_ko, binding.label_en);
    var loosestLabel = T(loosest.label_ko, loosest.label_en);
    return {
      materials: state.studio.items.length,
      scenarios: rows,
      summary: {
        binding_scenario: binding.id, binding_scenario_ko: binding.label_ko,
        binding_scenario_en: binding.label_en,
        lowest_max_load_pct: binding.max_load_pct,
        loosest_scenario: loosest.id, loosest_scenario_ko: loosest.label_ko,
        loosest_scenario_en: loosest.label_en,
        highest_max_load_pct: loosest.max_load_pct,
        roomiest_at_default: roomiest.id, roomiest_at_default_ko: roomiest.label_ko,
        highest_headroom_pct: roomiest.headroom_pct,
        worst_status: rows.some(function (r) { return r.status === "over"; }) ? "over"
          : (rows.some(function (r) { return r.status === "caution"; }) ? "caution" : "ok"),
        status_line_ko: statusLine,
        summary_ko: "같은 조성으로 상한을 지키며 넣을 수 있는 부향률은 " + binding.label_ko +
          "에서 가장 낮고 (" + fmt(binding.max_load_pct, 1) + "%), " + loosest.label_ko +
          "에서 가장 높습니다(" + fmt(loosest.max_load_pct, 1) + "%). 기본 조건 판정: " + statusLine + ".",
        summary_en: "The lowest load that stays inside every ceiling for this composition is on " + bindingLabel +
          " (" + fmt(binding.max_load_pct, 1) + "%); the highest is on " + loosestLabel +
          " (" + fmt(loosest.max_load_pct, 1) + "%). Default verdicts: " + statusLine + "."
      },
      boundary_ko: D.scenario_boundary || ""
    };
  }

  function renderScenarios(f) {
    var host = byId("studio-scenarios");
    if (!host) return;
    if (!f) { host.innerHTML = ""; return; }
    var res = evaluateScenarios(state.studio.items);
    state.studio.scenario = res;
    if (!res) { host.innerHTML = ""; return; }
    var rows = res.scenarios.map(function (s) {
      var outside = s.outside_bands.length ? esc(s.outside_bands.join(", ")) : '<span style="color:var(--muted)">—</span>';
      var ptName = (PRODUCT[s.product_type] && prodName(PRODUCT[s.product_type])) || s.product_type_name_ko;
      return "<tr class=\"scenario-row " + s.status + "\">" +
        "<td><b>" + esc(T(s.label_ko, s.label_en)) + "</b><br><span class=\"mono\" style=\"color:var(--muted)\">" + esc(T(s.ifra_category, IFRA_EN[s.ifra_category] || s.ifra_category)) + "</span></td>" +
        '<td>' + esc(ptName) + "</td>" +
        '<td class="num">' + fmt(s.load_pct) + "%</td>" +
        '<td><span class="status-pill ' + s.status + '">' + esc(statusKo(s.status)) + "</span></td>" +
        '<td class="num">' + fmt(s.headroom_pct, 1) + "%</td>" +
        '<td class="num"><b>' + fmt(s.max_load_pct, 1) + "%</b>" +
          (s.recommended_range_safe ? "" : '<br><span class="mono" style="color:var(--warn)">' + T("권장 상한 초과", "above recommended") + '</span>') + "</td>" +
        "<td>" + outside + "</td></tr>";
    }).join("");
    host.innerHTML = '<h4>' + T("다중 노선 일괄 비교", "Three-route comparison") + ' <span class="tag-heuristic">' + T("휴리스틱", "Heuristic") + '</span></h4>' +
      '<div class="table-wrap"><table class="data-table scenario-table"><thead><tr>' +
      '<th>' + T("노선", "Route") + '</th><th>' + T("제형", "Product") + '</th><th class="num">' + T("부향률", "Load") + '</th><th>' + T("판정", "Verdict") + '</th>' +
      '<th class="num">' + T("상한 여유", "Headroom") + '</th><th class="num">' + T("최대 부향률", "Max load") + '</th><th>' + T("노트 범위 밖", "Outside bands") + '</th>' +
      "</tr></thead><tbody>" + rows + "</tbody></table></div>" +
      '<p class="balance-meta">' + esc(T(res.summary.summary_ko, res.summary.summary_en)) + "</p>" +
      '<p class="tiny-note">' + esc(boundaryText("scenario", res.boundary_ko)) + "</p>";
  }

  /* ============================================== SWEEP & SENSITIVITY (v0.6) */
  // Mirrors olfactra_core.sensitivity: the same buildFormula arithmetic as STUDIO
  // and the three-route comparison, swept over a load grid and perturbed one
  // material at a time.  Everything here is the heuristic working gate, not IFRA.
  var SWEEP_LOADS = [0.5, 1, 2, 3, 5, 8, 10, 12, 15, 20, 25, 30, 35, 40];
  var SWEEP_MAX_LOAD = 40;
  var SWEEP_MIN_LOAD = 0.01;
  var SWEEP_COLORS = { skin_leave_on: "#B4532A", ambient_diffuser: "#2F6F73", forest_card: "#6E8B57" };
  var SWEEP_BOUNDARY_KO = "부향률 스윕과 임계 부향률은 STUDIO·다중 노선 평가와 같은 계량 모델(휴리스틱 안전 게이트와 제품 권장 부향률)을 부향률 격자에서 다시 계산한 값입니다. 판정 전환은 모델 판정의 전환이며 IFRA 인증·규제 판단·화장품 안전성 평가가 아닙니다. 40% 안에서 전환이 없으면 없는 것으로 보고합니다.";
  var SWEEP_BOUNDARY_EN = "The load sweep and its transition loads recompute the same dilution model used by STUDIO and the three-route comparison (a heuristic safety gate plus each product's recommended load) over a load grid. A verdict flip is a flip of that model, not an IFRA certificate, a regulatory judgement or a cosmetics safety assessment. A transition that does not occur up to 40% is reported as absent.";
  var SENS_BOUNDARY_KO = "원료 민감도는 조성에서 원료 한 종을 ±delta %p만큼 움직여 정규화한 뒤 같은 계량 모델로 다시 계산한 산술 차이입니다. 상한·작업 범위는 휴리스틱이고 평균 MW·LogP·TPSA는 구조 계산 유도 물성이며 평균 휘발성은 노트·분자량 기반 휴리스틱 지수입니다. 향의 좋음·지속시간·안전성을 보장하지 않으며 IFRA 인증·규제 판단·안전성 평가를 대체하지 않습니다.";
  var SENS_BOUNDARY_EN = "Material sensitivity moves one material by ±delta pp of the concentrate, re-normalises the accord and recomputes the same dilution model; it is an arithmetic difference. Ceilings and working bands are heuristics, mean MW / LogP / TPSA are derived descriptors, and mean volatility is a note- and MW-based heuristic index. It does not guarantee how pleasant, long-lasting or safe the blend is and does not replace an IFRA certificate, regulatory judgement or cosmetics safety assessment.";
  var SCENARIO_ALIASES = { skin_edp: "skin_leave_on", skin: "skin_leave_on", skin_leave_on: "skin_leave_on", edp: "skin_leave_on",
    ambient: "ambient_diffuser", ambient_diffuser: "ambient_diffuser", diffuser: "ambient_diffuser", reed_diffuser: "ambient_diffuser",
    forest: "forest_card", forest_card: "forest_card", scent_card: "forest_card", card: "forest_card" };
  var CARRIER_EN = { "다이프로필렌글리콜(DPG)": "Dipropylene glycol (DPG)", "아이소프로필 미리스테이트(IPM)": "Isopropyl myristate (IPM)", "에탄올 95%": "Ethanol 95%", "정제수": "Purified water", "호호바 오일": "Jojoba oil", "분획 코코넛 오일": "Fractionated coconut oil", "비즈왁스": "Beeswax" };
  var CARRIER_ROLE_EN = { "점도·발향 조절": "Viscosity · diffusion control", "피부·표면 안전성이 높은 캐리어": "Mild carrier with good skin/surface safety", "초기 발향": "Top-note lift", "용해·건조": "Solubilise · quick dry", "자극 완화": "Soften irritation", "용해": "Solubilise", "섬유 잔류 최소화": "Minimise residue on fabric", "용해·발향": "Solubilise · diffuse", "안정성 높은 액체 왁스": "Stable liquid wax", "가벼운 발림성": "Light skin feel", "연화·피부 친화": "Softening · skin-friendly", "형태 유지": "Structure", "희석·신속 건조": "Dilute · rapid dry" };
  var IFRA_EN = { "IFRA Cat.4 (fine fragrance, leave-on)": "IFRA Cat.4 (fine fragrance, leave-on)", "IFRA Cat.10A (air care, 비에어로졸)": "IFRA Cat.10A (air care, non-aerosol)", "평가용 시향지 — IFRA 제품 범주 밖": "Evaluation scent card — outside IFRA product categories" };
  var SWEEP_STATE = { sweep: null, material: null, svg: "" };

  function roundTo(v, d) { var m = Math.pow(10, d); return Math.round(v * m) / m; }
  function scenarioDef(id) {
    var list = D.scenarios || [];
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  }
  function resolveScenario(name) {
    var key = String(name == null ? "skin_edp" : name).trim().toLowerCase();
    var sid = SCENARIO_ALIASES[key];
    if (!sid) throw new Error("unknown scenario: " + name);
    return scenarioDef(sid);
  }

  function sweepTransition(items, s, targets) {
    function hit(load) {
      var f = buildFormula(s.product_type, s.volume_ml, load, items);
      return !!f && targets.indexOf(f.status) >= 0;
    }
    if (!hit(SWEEP_MAX_LOAD)) return null;
    if (hit(SWEEP_MIN_LOAD)) return SWEEP_MIN_LOAD;
    var a = SWEEP_MIN_LOAD, b = SWEEP_MAX_LOAD;
    for (var i = 0; i < 48; i++) {
      var mid = (a + b) / 2;
      if (hit(mid)) b = mid; else a = mid;
    }
    return b;
  }

  function sweepTransitionPoints(items, s) {
    var nonOk = sweepTransition(items, s, ["caution", "over"]);
    var over = sweepTransition(items, s, ["over"]);
    var okToCaution = null;
    if (nonOk != null && !(over != null && nonOk >= over - 1e-6)) okToCaution = Math.round(nonOk * 100) / 100;
    return { ok_to_caution: okToCaution, caution_to_over: over == null ? null : Math.round(over * 100) / 100 };
  }

  function loadSweep(items, loads) {
    var grid = (loads && loads.length ? loads.map(Number) : SWEEP_LOADS.slice())
      .filter(function (x) { return x > 0; })
      .filter(function (v, i, a) { return a.indexOf(v) === i; })
      .sort(function (a, b) { return a - b; });
    var rows = (D.scenarios || []).map(function (s) {
      var points = grid.map(function (load) {
        var f = buildFormula(s.product_type, s.volume_ml, load, items);
        if (!f) return null;
        var worst = null;
        f.rows.forEach(function (r) { if (!worst || r.ratio > worst.ratio) worst = r; });
        var ratio = worst ? worst.ratio : 0;
        return {
          load_pct: load, finished_load_pct_ww: roundTo(f.finishedLoad, 3),
          status: f.status, status_ko: statusKo(f.status),
          max_cap_ratio: roundTo(ratio, 3), headroom_pct: roundTo(Math.max(0, 1 - ratio) * 100, 1),
          bottleneck_material: worst ? molName(worst.m) : null,
          bottleneck_molecule: worst ? worst.m.id : null,
          within_recommended_load: load >= s.recommended_load_pct.min && load <= s.recommended_load_pct.max
        };
      }).filter(Boolean);
      var probe = buildFormula(s.product_type, s.volume_ml, s.load_pct, items);
      var worstD = null;
      if (probe) probe.rows.forEach(function (r) { if (!worstD || r.ratio > worstD.ratio) worstD = r; });
      return {
        id: s.id, label_ko: s.label_ko, label_en: s.label_en, ifra_category: s.ifra_category,
        purpose_ko: s.purpose_ko, product_type: s.product_type,
        product_type_name_ko: s.product_type_name_ko, exposure: s.exposure, cap_scale: s.cap_scale,
        volume_ml: s.volume_ml, default_load_pct: s.load_pct,
        recommended_load_pct: s.recommended_load_pct,
        max_load_pct: probe ? maxLoadFor(probe) : null,
        bottleneck_material: worstD ? molName(worstD.m) : null,
        bottleneck_molecule: worstD ? worstD.m.id : null,
        transition_points: sweepTransitionPoints(items, s),
        points: points
      };
    });
    var binding = null;
    rows.forEach(function (r) { if (!binding || r.max_load_pct < binding.max_load_pct) binding = r; });
    function thr(v, en) {
      if (v == null) return en ? "none (no transition up to 40%)" : "없음(40% 안에서 전환 없음)";
      return fmt(v) + "%";
    }
    var summary = {
      binding_scenario: binding ? binding.id : null,
      binding_scenario_ko: binding ? binding.label_ko : null,
      binding_scenario_en: binding ? binding.label_en : null,
      lowest_max_load_pct: binding ? binding.max_load_pct : null,
      summary_ko: "", summary_en: ""
    };
    if (binding) {
      var tp = binding.transition_points;
      summary.summary_ko = "이 조성으로 상한을 지키며 넣을 수 있는 부향률은 " + binding.label_ko +
        "에서 가장 낮고 (" + fmt(binding.max_load_pct) + "%), 격자 0.5–40%에서 판정이 주의로 바뀌는 부향률은 " +
        thr(tp.ok_to_caution, false) + ", 상한 초과로 바뀌는 부향률은 " + thr(tp.caution_to_over, false) +
        "입니다(판정 전환은 원료 상한과 제품 권장 부향률 상한을 함께 따릅니다).";
      summary.summary_en = "The lowest load that keeps this composition inside every ceiling is on " +
        binding.label_en + " (" + fmt(binding.max_load_pct) + "%). Across the 0.5–40% grid the verdict turns to caution at " +
        thr(tp.ok_to_caution, true) + " and to over ceiling at " + thr(tp.caution_to_over, true) +
        " on that route (the verdict follows both the material ceilings and the product's recommended load maximum).";
    }
    return { schema_version: D.meta.schema_version, loads: grid, max_sweep_load_pct: SWEEP_MAX_LOAD,
      thresholds: { caution_ratio: 0.6, over_ratio: 1.0 }, scenarios: rows, summary: summary,
      boundary_ko: SWEEP_BOUNDARY_KO, boundary_en: SWEEP_BOUNDARY_EN };
  }

  function sensMetrics(f) {
    var worst = null;
    f.rows.forEach(function (r) { if (!worst || r.ratio > worst.ratio) worst = r; });
    var ratio = worst ? worst.ratio : 0;
    var wsum = 0, mw = 0, lp = 0, tp = 0, vol = 0;
    f.rows.forEach(function (r) {
      var w = r.neatMass; wsum += w;
      mw += r.m.molecular_weight * w;
      lp += (r.m.logp == null ? 0 : r.m.logp) * w;
      tp += (r.m.tpsa == null ? 0 : r.m.tpsa) * w;
      vol += (r.share / 100) * (r.m.volatility || 0);
    });
    function mean(v) { return wsum ? v / wsum : 0; }
    return {
      status: f.status,
      max_cap_ratio: roundTo(ratio, 3),
      headroom_pct: roundTo(Math.max(0, 1 - ratio) * 100, 1),
      bottleneck_material: worst ? molName(worst.m) : null,
      bottleneck_molecule: worst ? worst.m.id : null,
      note_share_pct: { top: roundTo((f.balance.top || 0) * 100, 2), middle: roundTo((f.balance.middle || 0) * 100, 2), base: roundTo((f.balance.base || 0) * 100, 2) },
      mean_mw: roundTo(mean(mw), 2), mean_logp: roundTo(mean(lp), 2), mean_tpsa: roundTo(mean(tp), 2),
      mean_volatility: roundTo(vol, 4)
    };
  }

  function sensDelta(base, moved) {
    return {
      max_cap_ratio: roundTo(moved.max_cap_ratio - base.max_cap_ratio, 3),
      headroom_pct: roundTo(moved.headroom_pct - base.headroom_pct, 1),
      note_share_pct: { top: roundTo(moved.note_share_pct.top - base.note_share_pct.top, 2),
        middle: roundTo(moved.note_share_pct.middle - base.note_share_pct.middle, 2),
        base: roundTo(moved.note_share_pct.base - base.note_share_pct.base, 2) },
      mean_mw: roundTo(moved.mean_mw - base.mean_mw, 2),
      mean_logp: roundTo(moved.mean_logp - base.mean_logp, 2),
      mean_tpsa: roundTo(moved.mean_tpsa - base.mean_tpsa, 2),
      mean_volatility: roundTo(moved.mean_volatility - base.mean_volatility, 4),
      status: moved.status, status_changed: moved.status !== base.status,
      bottleneck_material: moved.bottleneck_material
    };
  }

  function materialSensitivity(items, scenario, loadPct, deltaPct) {
    var sc = resolveScenario(scenario);
    var load = (loadPct == null) ? sc.load_pct : Number(loadPct);
    var delta = (deltaPct == null) ? 1 : Number(deltaPct);
    var norm = normalisedItems(items).filter(function (it) { return it.share > 0 && MOL[it.id]; });
    var baseF = buildFormula(sc.product_type, sc.volume_ml, load, norm);
    if (!baseF) return null;
    var base = sensMetrics(baseF);
    var rows = [];
    norm.forEach(function (it) {
      var m = MOL[it.id];
      var row = { id: it.id, name_ko: m.name_ko, name: m.name, note: m.note,
        share_pct: roundTo(it.share, 2), plus: null, minus: null };
      [ ["plus", delta], ["minus", -delta] ].forEach(function (pair) {
        var movedShare = it.share + pair[1];
        if (movedShare <= 0) return;
        var acc = norm.map(function (x) { return { id: x.id, share: x.id === it.id ? movedShare : x.share }; });
        var f = buildFormula(sc.product_type, sc.volume_ml, load, acc);
        if (!f) return;
        var met = sensMetrics(f);
        row[pair[0]] = Object.assign({}, met, { delta: sensDelta(base, met) });
      });
      rows.push(row);
    });
    function effect(r) {
      var v = 0;
      ["plus", "minus"].forEach(function (k) { if (r[k]) v = Math.max(v, Math.abs(r[k].delta.max_cap_ratio)); });
      return v;
    }
    rows.sort(function (a, b) {
      var d = effect(b) - effect(a);
      if (Math.abs(d) > 1e-12) return d;
      return a.id < b.id ? -1 : (a.id > b.id ? 1 : 0);
    });
    var driver = rows.length ? rows[0] : null;
    return {
      schema_version: D.meta.schema_version, scenario: sc.id,
      scenario_label_ko: sc.label_ko, scenario_label_en: sc.label_en,
      product_type: sc.product_type, volume_ml: sc.volume_ml, load_pct: load, delta_pct: delta,
      base: base, rows: rows,
      summary: { driver_material: driver ? driver.name_ko : null,
        driver_molecule: driver ? driver.id : null,
        driver_abs_max_cap_ratio_delta: driver ? roundTo(effect(driver), 3) : 0 },
      boundary_ko: SENS_BOUNDARY_KO, boundary_en: SENS_BOUNDARY_EN
    };
  }

  function fmtSigned(v, d) {
    if (v == null || isNaN(v)) return "—";
    return (Number(v) > 0 ? "+" : "") + Number(v).toFixed(d);
  }

  var SWEEP_SHORT = {
    skin_leave_on: { ko: "피부 도포 (EDP)", en: "Skin leave-on (EDP)" },
    ambient_diffuser: { ko: "공간 디퓨징", en: "Ambient diffuser" },
    forest_card: { ko: "산림 시향지", en: "Forest scent card" }
  };

  // self-contained SVG (also the download source): load (%) vs max ceiling usage ratio
  function sweepSvg(res, lang) {
    var en = (lang || state.lang) === "en";
    var W = 760, H = 360, Lx = 58, Rx = 148, Ty = 34, By = 50;
    var pw = W - Lx - Rx, ph = H - Ty - By;
    var maxLoad = res.max_sweep_load_pct || 40;
    var ymax = 1.25;
    res.scenarios.forEach(function (s) { s.points.forEach(function (p) { ymax = Math.max(ymax, p.max_cap_ratio); }); });
    ymax = Math.max(1.25, ymax * 1.08);
    function X(v) { return Lx + (v / maxLoad) * pw; }
    function Y(v) { return Ty + ph - (Math.min(v, ymax) / ymax) * ph; }
    var o = [];
    o.push('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + W + ' ' + H + '" width="' + W + '" height="' + H + '" role="img" aria-label="' + esc(en ? "Load sweep: max ceiling usage by fragrance load on three exposure routes" : "부향률 스윕: 세 노선의 최대 상한 사용률 곡선") + '" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Noto Sans KR,Roboto,sans-serif">');
    o.push('<rect width="' + W + '" height="' + H + '" fill="#ffffff"/>');
    o.push('<text x="' + Lx + '" y="20" font-size="13" font-weight="600" fill="#141413">' + esc(en ? "Load sweep — max ceiling usage on three routes" : "부향률 스윕 — 세 노선의 최대 상한 사용률과 판정 임계선") + '</text>');
    // over-ceiling shading
    o.push('<rect x="' + Lx + '" y="' + Y(ymax).toFixed(1) + '" width="' + pw + '" height="' + (Y(1) - Y(ymax)).toFixed(1) + '" fill="#A33A22" opacity="0.05"/>');
    // y grid
    var yStep = ymax > 2.4 ? 0.5 : 0.2;
    for (var yv = 0; yv <= ymax + 1e-9; yv += yStep) {
      var yy = Y(yv);
      o.push('<line x1="' + Lx + '" y1="' + yy.toFixed(1) + '" x2="' + (Lx + pw) + '" y2="' + yy.toFixed(1) + '" stroke="#E4E1D8" stroke-width="1"/>');
      o.push('<text x="' + (Lx - 6) + '" y="' + (yy + 3.5).toFixed(1) + '" font-size="10" fill="#6B6A64" text-anchor="end">' + yv.toFixed(1) + '</text>');
    }
    // x grid
    [0, 5, 10, 15, 20, 25, 30, 35, 40].forEach(function (xv) {
      if (xv > maxLoad) return;
      var xx = X(xv);
      o.push('<line x1="' + xx.toFixed(1) + '" y1="' + Ty + '" x2="' + xx.toFixed(1) + '" y2="' + (Ty + ph) + '" stroke="#E4E1D8" stroke-width="1"/>');
      o.push('<text x="' + xx.toFixed(1) + '" y="' + (Ty + ph + 15) + '" font-size="10" fill="#6B6A64" text-anchor="middle">' + xv + '</text>');
    });
    // thresholds
    o.push('<line x1="' + Lx + '" y1="' + Y(1).toFixed(1) + '" x2="' + (Lx + pw) + '" y2="' + Y(1).toFixed(1) + '" stroke="#A33A22" stroke-width="1.2"/>');
    o.push('<line x1="' + Lx + '" y1="' + Y(0.6).toFixed(1) + '" x2="' + (Lx + pw) + '" y2="' + Y(0.6).toFixed(1) + '" stroke="#B8860B" stroke-width="1.1" stroke-dasharray="5 4"/>');
    o.push('<text x="' + (Lx + 4) + '" y="' + (Y(1) - 4).toFixed(1) + '" font-size="10" fill="#A33A22">' + esc(en ? "ceiling 100% · over" : "상한 100% · 초과") + '</text>');
    o.push('<text x="' + (Lx + 4) + '" y="' + (Y(0.6) - 4).toFixed(1) + '" font-size="10" fill="#B8860B">' + esc(en ? "caution 60%" : "주의 60%") + '</text>');
    // lines
    var annotated = {};
    res.scenarios.forEach(function (s, idx) {
      var color = SWEEP_COLORS[s.id] || "#555555";
      var pts = s.points.map(function (p) { return X(p.load_pct).toFixed(1) + ',' + Y(p.max_cap_ratio).toFixed(1); }).join(' ');
      o.push('<polyline class="sweep-line" data-scenario="' + esc(s.id) + '" fill="none" stroke="' + color + '" stroke-width="2" points="' + pts + '"/>');
      s.points.forEach(function (p) {
        o.push('<circle cx="' + X(p.load_pct).toFixed(1) + '" cy="' + Y(p.max_cap_ratio).toFixed(1) + '" r="2.4" fill="' + color + '"/>');
      });
      var last = s.points[s.points.length - 1];
      var shortLabel = (SWEEP_SHORT[s.id] || { ko: s.label_ko, en: s.label_en });
      var ly = Ty + 16 + idx * 30;
      o.push('<line x1="' + (Lx + pw + 8) + '" y1="' + (ly - 3) + '" x2="' + (Lx + pw + 20) + '" y2="' + (ly - 3) + '" stroke="' + color + '" stroke-width="2.4"/>');
      o.push('<text x="' + (Lx + pw + 24) + '" y="' + ly + '" font-size="10" fill="#141413">' + esc(en ? shortLabel.en : shortLabel.ko) + '</text>');
      if (last) {
        o.push('<text x="' + (Lx + pw + 24) + '" y="' + (ly + 11) + '" font-size="8.5" fill="#6B6A64" font-family="ui-monospace,monospace">' + esc(fmt(last.max_cap_ratio, 2) + " @ " + fmt(last.load_pct) + "%") + '</text>');
        if (!annotated[s.bottleneck_material]) {
          annotated[s.bottleneck_material] = true;
          o.push('<text x="' + (X(last.load_pct) - 4).toFixed(1) + '" y="' + (Y(last.max_cap_ratio) - 7).toFixed(1) + '" font-size="9.5" fill="' + color + '" text-anchor="end">' + esc((en ? "binding: " : "제약: ") + s.bottleneck_material) + '</text>');
        }
      }
    });
    // axis labels
    o.push('<text x="' + (Lx + pw / 2).toFixed(1) + '" y="' + (H - 12) + '" font-size="10.5" fill="#3C3A35" text-anchor="middle">' + esc(en ? "Fragrance load (% of finished bottle)" : "부향률 (% of finished bottle)") + '</text>');
    o.push('<text x="14" y="' + (Ty + ph / 2).toFixed(1) + '" font-size="10.5" fill="#3C3A35" text-anchor="middle" transform="rotate(-90 14 ' + (Ty + ph / 2).toFixed(1) + ')">' + esc(en ? "Max ceiling usage (ratio)" : "최대 상한 사용률 (ratio)") + '</text>');
    o.push('<text x="' + Lx + '" y="' + (H - 1) + '" font-size="8" fill="#6B6A64">' + esc("OLFACTRA v" + D.meta.version + " · MIT · FEI · HEL Lab  |  " + (en ? "heuristic working gate · not an IFRA certificate" : "휴리스틱 작업 기준 · IFRA 인증 아님")) + '</text>');
    o.push('</svg>');
    return o.join("");
  }

  function renderSweep(f) {
    var chart = byId("sweep-chart");
    var trans = byId("sweep-transitions");
    var sensHost = byId("sensitivity-table");
    var boundary = byId("sweep-boundary");
    if (!f) {
      SWEEP_STATE.sweep = null; SWEEP_STATE.material = null; SWEEP_STATE.svg = "";
      if (chart) chart.innerHTML = "";
      if (trans) trans.innerHTML = "";
      if (sensHost) sensHost.innerHTML = "";
      if (boundary) boundary.textContent = T("원료를 추가하면 부향률 스윕과 민감도가 계산됩니다.", "Add materials to compute the load sweep and sensitivity.");
      return;
    }
    var res = loadSweep(state.studio.items);
    var mat = materialSensitivity(state.studio.items, "skin_edp", 15.0, 1.0);
    SWEEP_STATE.sweep = res; SWEEP_STATE.material = mat;
    SWEEP_STATE.svg = sweepSvg(res, state.lang);
    if (chart) chart.innerHTML = SWEEP_STATE.svg;
    if (!mat) return;
    if (trans) {
      var rows = res.scenarios.map(function (s) {
        var tp = s.transition_points;
        function thr(v) { return v == null ? '<span style="color:var(--muted)">' + T("없음", "none") + '</span>' : fmt(v) + "%"; }
        return '<tr><td><b>' + esc(T(s.label_ko, s.label_en)) + '</b></td>' +
          '<td class="num">' + fmt(s.max_load_pct, 1) + '%</td>' +
          '<td class="num">' + thr(tp.ok_to_caution) + '</td>' +
          '<td class="num">' + thr(tp.caution_to_over) + '</td>' +
          '<td>' + esc(s.bottleneck_material || "—") + '</td></tr>';
      }).join("");
      trans.innerHTML = '<div class="table-wrap"><table class="data-table compact sweep-table"><thead><tr>' +
        '<th>' + T("노선", "Route") + '</th><th class="num">' + T("최대 부향률", "Max load") + '</th>' +
        '<th class="num">' + T("주의 전환 부향률", "→ caution at") + '</th><th class="num">' + T("초과 전환 부향률", "→ over at") + '</th>' +
        '<th>' + T("제약 원료", "Binding material") + '</th></tr></thead><tbody>' + rows + '</tbody></table></div>' +
        '<p class="balance-meta">' + esc(T(res.summary.summary_ko, res.summary.summary_en)) + '</p>';
    }
    if (sensHost) {
      var base = mat.base;
      var head = ' <span class="tag-heuristic">' + T("휴리스틱", "Heuristic") + '</span>';
      var body = mat.rows.map(function (r) {
        var plus = r.plus, minus = r.minus;
        if (!plus) return "";
        var dp = plus.delta, dm = minus ? minus.delta : null;
        var nd = dp.note_share_pct;
        return '<tr><td><b>' + esc(molName(r)) + '</b><br><span class="mono" style="color:var(--muted)">' + esc(isEn() ? r.id : r.name) + '</span></td>' +
          '<td class="num">' + fmt(r.share_pct, 2) + '%</td>' +
          '<td><span class="note-tag" data-note="' + r.note + '">' + esc(noteLabel(r.note)) + '</span></td>' +
          '<td class="num">' + fmtSigned(dp.max_cap_ratio, 3) + ' / ' + fmtSigned(dm ? dm.max_cap_ratio : null, 3) + '</td>' +
          '<td class="num">' + fmtSigned(dp.headroom_pct, 1) + ' / ' + fmtSigned(dm ? dm.headroom_pct : null, 1) + '</td>' +
          '<td class="num">' + fmtSigned(nd.top, 2) + ' / ' + fmtSigned(nd.middle, 2) + ' / ' + fmtSigned(nd.base, 2) + '</td>' +
          '<td class="num">' + fmtSigned(dp.mean_mw, 2) + ' / ' + fmtSigned(dp.mean_logp, 2) + ' / ' + fmtSigned(dp.mean_tpsa, 2) + ' / ' + fmtSigned(dp.mean_volatility, 4) + '</td></tr>';
      }).join("");
      sensHost.innerHTML = '<h4>' + T("원료 민감도 — 원료 1종 ±", "Material sensitivity — one material ±") + fmt(mat.delta_pct) + ' %p' + head + '</h4>' +
        '<p class="balance-meta">' + esc(T("기준: ", "Base: ") + T(mat.scenario_label_ko, mat.scenario_label_en) + T(" · 부향률 ", " · load ") + fmt(mat.load_pct) + '%' +
          T(" · 최대 상한 사용률 ", " · max ceiling usage ") + fmt(base.max_cap_ratio, 3) + T(" · 상한 여유 ", " · headroom ") + fmt(base.headroom_pct, 1) + '%' +
          T(" · 제약 원료 ", " · binding ") + (base.bottleneck_material || "—")) + '</p>' +
        '<div class="table-wrap"><table class="data-table compact sensitivity-table"><thead><tr>' +
        '<th>' + T("원료", "Material") + '</th><th class="num">' + T("비중", "Share") + '</th><th>' + T("노트", "Note") + '</th>' +
        '<th class="num">' + T("Δ상한 사용률 (+/−)", "Δceiling usage (+/−)") + '</th>' +
        '<th class="num">' + T("Δ상한 여유 %p (+/−)", "Δheadroom pp (+/−)") + '</th>' +
        '<th class="num">' + T("Δ탑/미들/베이스 %p (+)", "Δtop/mid/base pp (+)") + '</th>' +
        '<th class="num">' + T("ΔMW / LogP / TPSA / 휘발성 (+)", "ΔMW / LogP / TPSA / volatility (+)") + '</th></tr></thead><tbody>' + body + '</tbody></table></div>' +
        '<p class="balance-meta">' + esc(T("최대 상한 사용률을 가장 크게 바꾸는 원료: ", "Largest driver of ceiling usage: ") + (mat.summary.driver_molecule ? molName(MOL[mat.summary.driver_molecule]) : (mat.summary.driver_material || "—")) + ' (±' + fmt(mat.delta_pct) + T(" %p · |Δ| ", " pp · |Δ| ") + fmt(mat.summary.driver_abs_max_cap_ratio_delta, 3) + ')') + '</p>';
    }
    if (boundary) boundary.textContent = T(res.boundary_ko, res.boundary_en) + " " + T(mat.boundary_ko, mat.boundary_en);
  }

  function downloadSweepSvg() {
    if (!SWEEP_STATE.svg) return;
    download("olfactra_load_sweep.svg", SWEEP_STATE.svg, "image/svg+xml;charset=utf-8");
  }

  function downloadSweepPng() {
    if (!SWEEP_STATE.svg) return;
    var svg = SWEEP_STATE.svg;
    var img = new Image();
    img.onload = function () {
      var scale = 2;
      var canvas = document.createElement("canvas");
      canvas.width = 760 * scale; canvas.height = 360 * scale;
      var ctx = canvas.getContext("2d");
      ctx.fillStyle = "#ffffff"; ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
      canvas.toBlob(function (blob) {
        if (!blob) return;
        var url = URL.createObjectURL(blob);
        var a = document.createElement("a");
        a.href = url; a.download = "olfactra_load_sweep@2x.png";
        document.body.appendChild(a); a.click();
        setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 400);
      }, "image/png");
    };
    img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
  }

  /* -------------------------------------------- presets & accord versions (0.5) */
  var HISTORY_KEY = "olfactra.accordHistory.v1";
  var LEGACY_KEY = "olfactra.accords.v1";
  var BUNDLE_KIND = "olfactra-accord-history";
  var VERSION_BOUNDARY_KO = "버전 비교는 같은 계량 모델로 다시 계산한 두 스냅샷 사이의 산술 차이입니다. " +
    "안전 판정·headroom·최대 부향률은 휴리스틱 안전 게이트에서 나온 값이고, 노트 작업 범위는 휴리스틱이며, " +
    "평균 분자량·LogP·TPSA는 구조에서 계산한 유도 물성입니다. 이력은 변경 기록일 뿐 어느 버전이 더 좋거나 " +
    "안전하다는 증거가 아니며, IFRA 인증·안정성 시험·규제 기록을 대체하지 않습니다.";
  var VERSIONS = { accordId: null, diff: null, message: "" };

  function newAccordId() {
    return "acc-" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 8);
  }

  function matKey(mats) {
    var o = mats || {};
    return Object.keys(o).sort().map(function (k) { return k + ":" + Number(o[k]).toFixed(3); }).join("|");
  }

  function loadHistories() {
    var list = [];
    try {
      var raw = localStorage.getItem(HISTORY_KEY);
      if (raw) {
        var parsed = JSON.parse(raw);
        if (Array.isArray(parsed)) list = parsed;
      } else {
        var legacyRaw = localStorage.getItem(LEGACY_KEY);
        var legacy = legacyRaw ? JSON.parse(legacyRaw) : [];
        if (Array.isArray(legacy) && legacy.length) {
          legacy.forEach(function (a) {
            var created = a.savedAt
              ? (String(a.savedAt).length <= 10 ? a.savedAt + "T00:00:00Z" : String(a.savedAt))
              : new Date().toISOString();
            var snap = computeSnapshot(a.items || [], a.product || "edp", 50, a.load == null ? null : a.load, {
              version: 1, createdAt: created, name: a.name || T("무제", "Untitled"), memo: "", tags: []
            });
            if (!snap) return;
            list.push({ id: newAccordId(), name: a.name || T("무제", "Untitled"), memo: "", tags: [],
                        created_at: created, updated_at: created, versions: [snap] });
          });
          writeHistories(list);
        }
      }
    } catch (e) { list = []; }
    return list.map(normaliseHistory);
  }

  function writeHistories(list) {
    try { localStorage.setItem(HISTORY_KEY, JSON.stringify(list)); } catch (e) { /* private mode */ }
  }

  function normaliseHistory(h) {
    if (!h) return h;
    if (!h.id) h.id = newAccordId();
    if (!Array.isArray(h.versions)) h.versions = [];
    if (!Array.isArray(h.tags)) h.tags = [];
    h.versions.forEach(function (v, i) { v.version = i + 1; });
    return h;
  }

  function findHistory(list, id) {
    var hit = null;
    (list || []).forEach(function (h) { if (h.id === id) hit = h; });
    return hit;
  }

  function findHistoryByName(list, name) {
    var key = String(name || "").trim().toLowerCase();
    var hit = null;
    (list || []).forEach(function (h) { if (String(h.name || "").trim().toLowerCase() === key) hit = h; });
    return hit;
  }

  // mirrors olfactra_core.versions.make_snapshot: the same buildFormula /
  // balanceDiagnosis / evaluateScenarios / propProfile calls STUDIO already shows.
  function computeSnapshot(items, product, volume, load, meta) {
    var clean = (items || []).filter(function (it) { return MOL[it.id] && Number(it.share) > 0; })
      .map(function (it) { return { id: it.id, share: Number(it.share) }; });
    var f = buildFormula(product || "edp", Number(volume) || 50, load, clean);
    if (!f) return null;
    var p = propProfile(f);
    var d = balanceDiagnosis(f);
    var scen = evaluateScenarios(clean);
    var mats = {};
    normalisedItems(clean).forEach(function (it) { mats[it.id] = Math.round(it.share * 10000) / 10000; });
    return {
      version: meta.version, created_at: meta.createdAt, name: meta.name || "", memo: meta.memo || "",
      tags: (meta.tags || []).slice(),
      product_type: f.pt.id, product_type_ko: f.pt.name_ko,
      volume_ml: Math.round(f.vol * 1000) / 1000,
      load_pct: Math.round(f.load * 1000) / 1000,
      materials: mats,
      status: f.status,
      headroom_pct: d.headroom,
      max_cap_ratio: p.max_cap_ratio,
      max_load_pct: d.load_ceiling,
      note_share_pct: { top: d.note_share_pct.top, middle: d.note_share_pct.middle, base: d.note_share_pct.base },
      properties: (function () {
        // same precision as olfactra_core.compare.property_profile (2 decimals)
        var wsum = 0, mw = 0, logp = 0, tpsa = 0, solid = 0;
        f.rows.forEach(function (r) {
          var w = r.neatMass;
          wsum += w; mw += r.m.molecular_weight * w;
          logp += (r.m.logp == null ? 0 : r.m.logp) * w;
          tpsa += (r.m.tpsa == null ? 0 : r.m.tpsa) * w;
          if (r.m.state !== "liquid") solid += r.share;
        });
        function r2(v) { return wsum ? Math.round(v / wsum * 100) / 100 : 0; }
        return { mean_mw: r2(mw), mean_logp: r2(logp), mean_tpsa: r2(tpsa),
                 solid_share_pct: Math.round(solid * 100) / 100 };
      })(),
      scenarios: (scen ? scen.scenarios : []).map(function (s) {
        return { id: s.id, label_ko: s.label_ko, label_en: s.label_en, product_type: s.product_type,
                 load_pct: s.load_pct, status: s.status, headroom_pct: s.headroom_pct,
                 max_cap_ratio: s.max_cap_ratio, max_load_pct: s.max_load_pct };
      })
    };
  }

  function summarizeDiff(d, lang) {
    var lines = [];
    var s = d.safety;
    var en = lang === "en";
    function stw(x) { return en ? (STATUS_EN[x] || x) : statusKo(x); }
    if (s.status_before !== s.status_after) {
      lines.push(en ? ("Safety verdict changed from " + stw(s.status_before) + " to " + stw(s.status_after) + ".")
                    : ("안전 판정 변화: " + stw(s.status_before) + " → " + stw(s.status_after) + "."));
    }
    if (Math.abs(s.headroom_delta_pp) >= 1.0) {
      lines.push(en
        ? ("Ceiling headroom " + fmt(s.headroom_pct_before, 1) + "% → " + fmt(s.headroom_pct_after, 1) +
           "% (" + (s.headroom_delta_pp > 0 ? "+" : "") + fmt(s.headroom_delta_pp, 1) + " pp), " +
           (s.headroom_delta_pp > 0 ? "wider." : "tighter."))
        : ("상한 여유(headroom)가 " + fmt(s.headroom_pct_before, 1) + "% → " + fmt(s.headroom_pct_after, 1) +
           "% (" + (s.headroom_delta_pp > 0 ? "+" : "") + fmt(s.headroom_delta_pp, 1) + "%p)로 " +
           (s.headroom_delta_pp > 0 ? "넓어졌습니다." : "좁아졌습니다.")));
    }
    if (Math.abs(d.max_load_pct.delta) >= 1.0) {
      lines.push(en
        ? ("Max load for this composition " + fmt(d.max_load_pct.before, 1) + "% → " + fmt(d.max_load_pct.after, 1) +
           "% (" + (d.max_load_pct.delta > 0 ? "+" : "") + fmt(d.max_load_pct.delta, 1) + " pp).")
        : ("이 조성의 최대 부향률이 " + fmt(d.max_load_pct.before, 1) + "% → " + fmt(d.max_load_pct.after, 1) +
           "% (" + (d.max_load_pct.delta > 0 ? "+" : "") + fmt(d.max_load_pct.delta, 1) + "%p)."));
    }
    var changed = d.materials.changes.filter(function (c) { return c.change === "changed"; });
    if (changed.length) {
      var top = changed.slice(0, 4).map(function (c) {
        return T(c.name_ko, c.name) + " " + (c.delta > 0 ? "+" : "") + fmt(c.delta, 1) + (en ? " pp" : "%p");
      }).join(", ");
      lines.push(en ? ("Largest material share changes: " + top + ".") : ("원료 비중 변화가 큰 항목: " + top + "."));
    }
    if (d.materials.added.length) {
      lines.push(en ? ("Added: " + d.materials.added.map(function (m) { return MOL[m] ? MOL[m].name : m; }).join(", ") + ".")
                    : ("새로 들어간 원료: " + d.materials.added.map(function (m) { return MOL[m] ? MOL[m].name_ko : m; }).join(", ") + "."));
    }
    if (d.materials.removed.length) {
      lines.push(en ? ("Removed: " + d.materials.removed.map(function (m) { return MOL[m] ? MOL[m].name : m; }).join(", ") + ".")
                    : ("빠진 원료: " + d.materials.removed.map(function (m) { return MOL[m] ? MOL[m].name_ko : m; }).join(", ") + "."));
    }
    var big = ["top", "middle", "base"].sort(function (a, b) {
      return Math.abs(d.notes.delta_pp[b]) - Math.abs(d.notes.delta_pp[a]);
    })[0];
    if (Math.abs(d.notes.delta_pp[big]) >= 1.0) {
      lines.push(en
        ? (NOTE_EN[big] + " note " + (d.notes.delta_pp[big] > 0 ? "+" : "") + fmt(d.notes.delta_pp[big], 1) +
           " pp (" + fmt(d.notes.before[big], 0) + "% → " + fmt(d.notes.after[big], 0) + "%).")
        : (NOTE_LABEL[big] + " 노트가 " + (d.notes.delta_pp[big] > 0 ? "+" : "") + fmt(d.notes.delta_pp[big], 1) +
           "%p (" + fmt(d.notes.before[big], 0) + "% → " + fmt(d.notes.after[big], 0) + "%)."));
    }
    if (!lines.length) {
      lines.push(en ? "The two versions are effectively identical in composition, headroom and note structure."
                    : "두 버전의 조성·안전 여유·노트 구조가 사실상 같습니다.");
    }
    return lines;
  }

  // mirrors olfactra_core.versions.diff_snapshots (after − before)
  function diffSnapshots(before, after) {
    before = before || {}; after = after || {};
    var mb = {}, ma = {}, changes = [], added = [], removed = [];
    Object.keys(before.materials || {}).forEach(function (k) { mb[k] = Number(before.materials[k]); });
    Object.keys(after.materials || {}).forEach(function (k) { ma[k] = Number(after.materials[k]); });
    var ids = Object.keys(mb).concat(Object.keys(ma)).filter(function (v, i, a) { return a.indexOf(v) === i; }).sort();
    ids.forEach(function (mid) {
      var b = mb[mid] || 0, a = ma[mid] || 0;
      var delta = Math.round((a - b) * 100) / 100;
      var kind = (mid in mb) ? ((mid in ma) ? (Math.abs(delta) < 0.005 ? "same" : "changed") : "removed") : "added";
      if (kind === "same") return;
      if (kind === "added") added.push(mid);
      if (kind === "removed") removed.push(mid);
      var m = MOL[mid] || { name: mid, name_ko: mid, note: "" };
      changes.push({ id: mid, change: kind, before: Math.round(b * 100) / 100, after: Math.round(a * 100) / 100,
                     delta: delta, name: m.name, name_ko: m.name_ko, note: m.note });
    });
    changes.sort(function (x, y) { return (Math.abs(y.delta) - Math.abs(x.delta)) || x.id.localeCompare(y.id); });
    var shareL1 = Math.round(changes.reduce(function (s, c) { return s + Math.abs(c.delta); }, 0) * 100) / 100;
    var maxAbs = changes.reduce(function (m, c) { return Math.max(m, Math.abs(c.delta)); }, 0);

    var nb = before.note_share_pct || {}, na = after.note_share_pct || {};
    var noteDelta = { top: 0, middle: 0, base: 0 };
    ["top", "middle", "base"].forEach(function (k) {
      noteDelta[k] = Math.round(((na[k] || 0) - (nb[k] || 0)) * 100) / 100;
    });
    var pb = before.properties || {}, pa = after.properties || {};
    var propDiff = {};
    ["mean_mw", "mean_logp", "mean_tpsa", "solid_share_pct"].forEach(function (k) {
      var b = Number(pb[k] || 0), a = Number(pa[k] || 0);
      propDiff[k] = { before: Math.round(b * 100) / 100, after: Math.round(a * 100) / 100,
                      delta: Math.round((a - b) * 100) / 100 };
    });
    var sb = {}, sa = {};
    (before.scenarios || []).forEach(function (s) { sb[s.id] = s; });
    (after.scenarios || []).forEach(function (s) { sa[s.id] = s; });
    var order = (after.scenarios || before.scenarios || []).map(function (s) { return s.id; });
    var scen = order.map(function (sid) {
      var b = sb[sid] || {}, a = sa[sid] || {};
      var hb = Number(b.headroom_pct || 0), ha = Number(a.headroom_pct || 0);
      var lb = Number(b.max_load_pct || 0), la = Number(a.max_load_pct || 0);
      return { id: sid, label_ko: a.label_ko || b.label_ko || sid, label_en: a.label_en || b.label_en || sid,
               status_before: b.status || null, status_after: a.status || null,
               headroom_pct_before: hb, headroom_pct_after: ha,
               headroom_delta_pp: Math.round((ha - hb) * 10) / 10,
               max_load_pct_before: lb, max_load_pct_after: la,
               max_load_delta: Math.round((la - lb) * 10) / 10 };
    });
    var headB = Number(before.headroom_pct || 0), headA = Number(after.headroom_pct || 0);
    var loadB = Number(before.max_load_pct || 0), loadA = Number(after.max_load_pct || 0);
    var ratioB = Number(before.max_cap_ratio || 0), ratioA = Number(after.max_cap_ratio || 0);
    var changed = changes.length > 0 || before.status !== after.status ||
      ["top", "middle", "base"].some(function (k) { return Math.abs(noteDelta[k]) >= 0.05; }) ||
      Math.abs(headA - headB) >= 0.05 || Math.abs(loadA - loadB) >= 0.05;
    var diff = {
      schema_version: D.meta.schema_version,
      labels: { a: "v" + (before.version == null ? "?" : before.version), b: "v" + (after.version == null ? "?" : after.version) },
      changed: changed,
      materials: { changes: changes, added: added, removed: removed,
                   share_l1_pct: shareL1, max_abs_delta_pct: Math.round(maxAbs * 100) / 100 },
      notes: {
        before: { top: Math.round(Number(nb.top || 0) * 100) / 100, middle: Math.round(Number(nb.middle || 0) * 100) / 100,
                  base: Math.round(Number(nb.base || 0) * 100) / 100 },
        after: { top: Math.round(Number(na.top || 0) * 100) / 100, middle: Math.round(Number(na.middle || 0) * 100) / 100,
                 base: Math.round(Number(na.base || 0) * 100) / 100 },
        delta_pp: noteDelta
      },
      safety: { status_before: before.status || null, status_after: after.status || null,
                headroom_pct_before: Math.round(headB * 10) / 10, headroom_pct_after: Math.round(headA * 10) / 10,
                headroom_delta_pp: Math.round((headA - headB) * 10) / 10,
                max_cap_ratio_before: Math.round(ratioB * 1000) / 1000, max_cap_ratio_after: Math.round(ratioA * 1000) / 1000,
                max_cap_ratio_delta: Math.round((ratioA - ratioB) * 1000) / 1000 },
      max_load_pct: { before: Math.round(loadB * 10) / 10, after: Math.round(loadA * 10) / 10,
                      delta: Math.round((loadA - loadB) * 10) / 10 },
      properties: propDiff,
      scenarios: scen
    };
    diff.summary_ko = summarizeDiff(diff, "ko");
    diff.summary_en = summarizeDiff(diff, "en");
    return diff;
  }

  function renderPresets() {
    var host = byId("studio-presets");
    if (!host) return;
    var presets = D.accord_presets || [];
    host.innerHTML = presets.map(function (p) {
      return '<button type="button" class="btn ghost small preset-btn" data-preset="' + esc(p.id) + '" ' +
        'title="' + esc(T(p.description_ko, p.name_en)) + '">' + esc(T(p.name_ko, p.name_en)) +
        (p.status_at_hint ? ' <span class="preset-status ' + p.status_at_hint + '">' + statusKo(p.status_at_hint) + "</span>" : "") +
        "</button>";
    }).join("");
    $$("#studio-presets [data-preset]").forEach(function (btn) {
      btn.addEventListener("click", function () { loadPreset(btn.getAttribute("data-preset")); });
    });
  }

  function loadPreset(id) {
    var preset = null;
    (D.accord_presets || []).forEach(function (p) { if (p.id === id) preset = p; });
    if (!preset) return;
    state.studio.items = Object.keys(preset.materials).map(function (mid) {
      return { id: mid, share: preset.materials[mid] };
    });
    state.studio.product = preset.product_hint;
    state.studio.load = preset.load_pct;
    state.studio.source = T(preset.name_ko, preset.name_en);
    byId("studio-product").value = state.studio.product;
    renderStudio();
    saveStudio();
  }

  function renderSavedAccords() {
    var sel = byId("studio-saved");
    if (!sel) return;
    var list = loadHistories();
    sel.innerHTML = '<option value="">' + T("저장한 아코드…", "Saved accords…") + "</option>" + list.map(function (h) {
      var cur = h.versions[h.versions.length - 1];
      var pt = cur && PRODUCT[cur.product_type] ? PRODUCT[cur.product_type] : null;
      return '<option value="' + esc(h.id) + '">' + esc(h.name) + " · v" + h.versions.length +
        (pt ? " · " + esc(prodName(pt)) : "") + "</option>";
    }).join("");
  }

  function parseTags(text) {
    return String(text || "").split(/[,，]/).map(function (t) { return t.trim(); })
      .filter(function (t, i, a) { return t && a.indexOf(t) === i; }).slice(0, 8);
  }

  function saveNamedAccord() {
    var input = byId("studio-accord-name");
    if (!input) return null;
    var name = String(input.value || "").trim();
    if (!name) { if (input.focus) input.focus(); return null; }
    if (!state.studio.items.length) return null;
    var memoEl = byId("studio-accord-memo");
    var tagsEl = byId("studio-accord-tags");
    var memo = memoEl ? String(memoEl.value || "").trim().slice(0, 120) : "";
    var tagsRaw = tagsEl ? String(tagsEl.value || "").trim() : "";
    var tags = tagsRaw ? parseTags(tagsRaw) : null;
    var list = loadHistories();
    var hist = findHistoryByName(list, name);
    var now = new Date().toISOString();
    var versionNo = hist ? hist.versions.length + 1 : 1;
    var snap = computeSnapshot(state.studio.items, state.studio.product, state.studio.volume,
                               state.studio.load, { version: versionNo, createdAt: now, name: name,
                                                    memo: memo, tags: tags || (hist ? hist.tags : []) });
    if (!snap) return null;
    if (!hist) {
      hist = { id: newAccordId(), name: name, memo: memo, tags: tags || [],
               created_at: now, updated_at: now, versions: [snap] };
      list.unshift(hist);
    } else {
      hist.versions.push(snap);
      hist.updated_at = now;
      if (memo) hist.memo = memo;
      if (tags) hist.tags = tags;
    }
    writeHistories(list.slice(0, 40));
    input.value = "";
    if (memoEl) memoEl.value = "";
    if (tagsEl) tagsEl.value = "";
    state.studio.source = name;
    VERSIONS.accordId = hist.id;
    VERSIONS.diff = versionNo >= 2 ? { accordId: hist.id, version: versionNo } : null;
    VERSIONS.message = T("'" + name + "' v" + versionNo + "을(를) 저장했습니다.", "Saved '" + name + "' v" + versionNo + ".");
    renderStudioItems();
    renderSavedAccords();
    renderVersions();
    return snap;
  }

  function applySnapshotToStudio(snap) {
    if (!snap) return;
    state.studio.items = Object.keys(snap.materials || {}).filter(function (id) { return MOL[id]; })
      .map(function (id) { return { id: id, share: Number(snap.materials[id]) }; });
    state.studio.product = PRODUCT[snap.product_type] ? snap.product_type : state.studio.product;
    state.studio.volume = Number(snap.volume_ml) || state.studio.volume;
    state.studio.load = snap.load_pct == null ? null : Number(snap.load_pct);
    state.studio.source = snap.name || state.studio.source;
    byId("studio-product").value = state.studio.product;
    renderStudio();
    saveStudio();
  }

  function restoreVersion(accordId, version) {
    var hist = findHistory(loadHistories(), accordId);
    if (!hist || !hist.versions[version - 1]) return null;
    var snap = hist.versions[version - 1];
    applySnapshotToStudio(snap);
    return snap;
  }

  function loadNamedAccord() {
    var sel = byId("studio-saved");
    if (!sel || !sel.value) return;
    var hist = findHistory(loadHistories(), sel.value);
    if (!hist || !hist.versions.length) return;
    applySnapshotToStudio(hist.versions[hist.versions.length - 1]);
    VERSIONS.accordId = hist.id;
    VERSIONS.diff = null;
    renderVersions();
  }

  function deleteNamedAccord() {
    var sel = byId("studio-saved");
    if (!sel || !sel.value) return;
    var list = loadHistories();
    var hist = findHistory(list, sel.value);
    if (!hist) return;
    if (typeof window.confirm === "function" &&
        !window.confirm(T("'" + hist.name + "' 아코드와 모든 버전을 삭제할까요?", "Delete '" + hist.name + "' and all its versions?"))) return;
    list = list.filter(function (x) { return x.id !== hist.id; });
    writeHistories(list);
    if (VERSIONS.accordId === hist.id) { VERSIONS.accordId = null; VERSIONS.diff = null; }
    renderSavedAccords();
    renderVersions();
  }

  function fmtStamp(iso) {
    if (!iso) return "—";
    return String(iso).replace("T", " ").slice(0, 16);
  }

  function deltaClass(v) { return v > 0 ? "vd-delta-pos" : (v < 0 ? "vd-delta-neg" : ""); }
  function signed(v, digits, unit) {
    var n = Number(v) || 0;
    return (n > 0 ? "+" : "") + fmt(n, digits == null ? 1 : digits) + (unit || "");
  }

  function renderVersionDiff(hist) {
    var host = byId("version-diff");
    if (!host) return;
    if (!VERSIONS.diff || VERSIONS.diff.accordId !== hist.id) { host.innerHTML = ""; return; }
    var va = VERSIONS.diff.version, vb = va - 1;
    if (va < 2 || va > hist.versions.length) {
      host.innerHTML = '<p class="vd-empty">' + T("v2부터 이전 버전과 비교할 수 있습니다.", "Compare with the previous version from v2 onward.") + "</p>";
      return;
    }
    var before = hist.versions[vb - 1], after = hist.versions[va - 1];
    var d = diffSnapshots(before, after);
    var lines = isEn() ? d.summary_en : d.summary_ko;

    var matRows = d.materials.changes.slice(0, 10).map(function (c) {
      var kind = c.change === "added" ? T("추가", "added") : (c.change === "removed" ? T("삭제", "removed") : "");
      return "<tr><td>" + esc(T(c.name_ko, c.name)) + (kind ? ' <span class="v-tag">' + esc(kind) + "</span>" : "") +
        '</td><td class="num">' + fmt(c.before, 1) + " → " + fmt(c.after, 1) +
        '</td><td class="num ' + deltaClass(c.delta) + '">' + signed(c.delta, 1, "%p") + "</td></tr>";
    }).join("") || '<tr><td colspan="3" class="vd-empty">' + T("원료 비중 변화 없음", "No material share change") + "</td></tr>";
    if (d.materials.changes.length > 10) {
      matRows += '<tr><td colspan="3" class="vd-empty">' + T("그 외 " + (d.materials.changes.length - 10) + "종 (요약 목록 참조)", "+ " + (d.materials.changes.length - 10) + " more material(s) — see the summary list") + "</td></tr>";
    }

    var noteRows = ["top", "middle", "base"].map(function (k) {
      return "<tr><td>" + esc(noteLabel(k)) + '</td><td class="num">' + fmt(d.notes.before[k], 1) + " → " +
        fmt(d.notes.after[k], 1) + '</td><td class="num ' + deltaClass(d.notes.delta_pp[k]) + '">' +
        signed(d.notes.delta_pp[k], 1, "%p") + "</td></tr>";
    }).join("");

    var scenRows = d.scenarios.map(function (s) {
      return "<tr><td>" + esc(T(s.label_ko, s.label_en)) + '</td><td class="num">' +
        esc(isEn() ? (STATUS_SHORT_EN[s.status_before] || s.status_before)
                    : (s.status_before === "ok" ? "적합" : (s.status_before === "caution" ? "주의" : "초과"))) + " → " +
        esc(isEn() ? (STATUS_SHORT_EN[s.status_after] || s.status_after)
                    : (s.status_after === "ok" ? "적합" : (s.status_after === "caution" ? "주의" : "초과"))) +
        '</td><td class="num">' + fmt(s.headroom_pct_before, 1) + " → " + fmt(s.headroom_pct_after, 1) +
        ' <span class="' + deltaClass(s.headroom_delta_pp) + '">(' + signed(s.headroom_delta_pp, 1) + ")</span></td>" +
        '<td class="num">' + fmt(s.max_load_pct_before, 1) + " → " + fmt(s.max_load_pct_after, 1) +
        ' <span class="' + deltaClass(s.max_load_delta) + '">(' + signed(s.max_load_delta, 1) + ")</span></td></tr>";
    }).join("");

    var propRows = [
      ["mean_mw", T("평균 분자량", "Mean MW"), "g/mol"],
      ["mean_logp", T("평균 LogP", "Mean LogP"), ""],
      ["mean_tpsa", T("평균 TPSA", "Mean TPSA"), "Å²"]
    ].map(function (x) {
      var pr = d.properties[x[0]];
      return "<tr><td>" + esc(x[1]) + '</td><td class="num">' + fmt(pr.before, 2) + " → " + fmt(pr.after, 2) +
        '</td><td class="num ' + deltaClass(pr.delta) + '">' + signed(pr.delta, 2, x[2] ? " " + x[2] : "") + "</td></tr>";
    }).join("");

    host.innerHTML =
      "<h4>" + T("버전 비교", "Version diff") + " · v" + esc(vb) + " → v" + esc(va) + "</h4>" +
      '<div class="vd-grid">' +
        '<div class="vd-box"><h5>' + T("원료 비중 Δ (%p)", "Material share Δ (pp)") + '</h5><table>' +
          '<tr><td colspan="3" class="vd-empty">' + T("전체 변동 ", "Total variation ") + fmt(d.materials.share_l1_pct, 1) + "%p</td></tr>" + matRows + "</table></div>" +
        '<div class="vd-box"><h5>' + T("노트 피라미드 Δ", "Note pyramid Δ") + '</h5><table>' + noteRows + "</table></div>" +
        '<div class="vd-box wide"><h5>' + T("3노선 안전 여유 Δ (headroom · 최대 부향률)", "Three-route safety Δ (headroom · max load)") + '</h5><table>' + scenRows + "</table></div>" +
        '<div class="vd-box"><h5>' + T("물성 Δ (질량 가중 평균)", "Property Δ (mass-weighted)") + '</h5><table>' + propRows + "</table></div>" +
      "</div>" +
      '<ul class="vd-list">' + lines.map(function (l) { return "<li>" + esc(l) + "</li>"; }).join("") + "</ul>";
  }

  function renderVersions() {
    var sel = byId("version-accord");
    var listHost = byId("version-list");
    var diffHost = byId("version-diff");
    var bnd = byId("version-boundary");
    if (!sel || !listHost) return;
    if (bnd) bnd.textContent = T(VERSION_BOUNDARY_KO, BOUNDARY_EN.version);
    var list = loadHistories();
    if (!list.length) {
      sel.innerHTML = "";
      listHost.innerHTML = '<div class="version-empty">' +
        T("저장한 아코드가 없습니다 — 왼쪽에서 이름을 붙여 저장하면 v1이 만들어지고, 같은 이름으로 다시 저장하면 v2가 쌓입니다.",
          "No saved accords yet — save a blend with a name on the left to create v1; saving the same name again adds v2.") + "</div>";
      if (diffHost) diffHost.innerHTML = "";
      return;
    }
    if (!VERSIONS.accordId || !findHistory(list, VERSIONS.accordId)) VERSIONS.accordId = list[0].id;
    var hist = findHistory(list, VERSIONS.accordId);
    sel.innerHTML = list.map(function (h) {
      return '<option value="' + esc(h.id) + '"' + (h.id === hist.id ? " selected" : "") + ">" + esc(h.name) +
        " · v" + h.versions.length + "</option>";
    }).join("");

    var rows = hist.versions.slice().reverse().map(function (v) {
      var pt = PRODUCT[v.product_type];
      var isCurrent = v.version === hist.versions.length;
      var tags = (hist.tags || []).length
        ? '<span class="v-tags">' + hist.tags.map(function (t) { return '<span class="v-tag">' + esc(t) + "</span>"; }).join("") + "</span>"
        : "";
      return '<div class="version-row' + (isCurrent ? " is-current" : "") + '" data-version-row="' + v.version + '">' +
        '<div><span class="v-badge">v' + esc(v.version) + "</span></div>" +
        '<div class="v-meta"><b>' + esc(v.memo || hist.memo || hist.name) + "</b>" + tags +
          "<br>" + esc(fmtStamp(v.created_at)) + " · " + esc(pt ? prodName(pt) : v.product_type) + " " + fmt(v.volume_ml) +
          " mL · " + T("부향률 ", "load ") + fmt(v.load_pct) + "% · " + T("원료 " + Object.keys(v.materials || {}).length + "종", Object.keys(v.materials || {}).length + " materials") + "</div>" +
        '<div class="v-meta"><span class="status-pill ' + esc(v.status) + '">' + esc(statusKo(v.status)) + "</span><br>" +
          T("상한 여유 ", "headroom ") + "<b>" + fmt(v.headroom_pct, 1) + "%</b> · " + T("최대 부향률 ", "max load ") +
          "<b>" + fmt(v.max_load_pct, 1) + "%</b></div>" +
        '<div class="v-meta">' + T("노트 ", "notes ") + esc(fmt(v.note_share_pct.top, 0)) + "/" + esc(fmt(v.note_share_pct.middle, 0)) + "/" +
          esc(fmt(v.note_share_pct.base, 0)) + "%<br>" + T("평균 MW ", "mean MW ") + fmt(v.properties.mean_mw, 1) + " · LogP " +
          fmt(v.properties.mean_logp, 2) + " · TPSA " + fmt(v.properties.mean_tpsa, 1) + "</div>" +
        '<div class="v-actions">' +
          (v.version > 1 ? '<button type="button" class="btn ghost small" data-v-action="compare" data-v="' + v.version + '">' + T("이전과 비교", "Compare") + "</button>" : "") +
          '<button type="button" class="btn small" data-v-action="restore" data-v="' + v.version + '">' + T("복원", "Restore") + "</button>" +
          '<button type="button" class="btn ghost small" data-v-action="duplicate" data-v="' + v.version + '">' + T("복제", "Duplicate") + "</button>" +
          '<button type="button" class="btn ghost small" data-v-action="delete" data-v="' + v.version + '">' + T("삭제", "Delete") + "</button>" +
        "</div></div>";
    }).join("");
    listHost.innerHTML = rows + (VERSIONS.message ? '<p class="version-msg">' + esc(VERSIONS.message) + "</p>" : "");
    $$("#version-list [data-v-action]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        onVersionAction(btn.getAttribute("data-v-action"), Number(btn.getAttribute("data-v")), hist.id);
      });
    });
    renderVersionDiff(hist);
  }

  function onVersionAction(action, version, accordId) {
    var list = loadHistories();
    var hist = findHistory(list, accordId || VERSIONS.accordId);
    if (!hist) return;
    VERSIONS.message = "";
    if (action === "compare") {
      VERSIONS.diff = { accordId: hist.id, version: version };
      renderVersions();
      return;
    }
    if (action === "restore") {
      restoreVersion(hist.id, version);
      VERSIONS.accordId = hist.id;
      VERSIONS.diff = version > 1 ? { accordId: hist.id, version: version } : null;
      renderSavedAccords();
      renderVersions();
      var card = byId("studio-versions-card");
      if (card && card.scrollIntoView) card.scrollIntoView({ behavior: "smooth", block: "start" });
      return;
    }
    if (action === "duplicate") {
      var src = hist.versions[version - 1];
      if (!src) return;
      var baseName = hist.name + T(" (복사본)", " (copy)");
      var copyName = baseName, k = 2;
      while (findHistoryByName(list, copyName)) { copyName = baseName + " " + k; k++; }
      var now = new Date().toISOString();
      var dupSnap = JSON.parse(JSON.stringify(src));
      dupSnap.name = copyName; dupSnap.version = 1; dupSnap.created_at = now;
      var dup = { id: newAccordId(), name: copyName, memo: hist.memo, tags: (hist.tags || []).slice(),
                  created_at: now, updated_at: now, versions: [dupSnap] };
      list.unshift(dup);
      writeHistories(list.slice(0, 40));
      VERSIONS.accordId = dup.id;
      VERSIONS.diff = null;
      VERSIONS.message = T("'" + copyName + "' 아코드를 v" + version + "에서 복제했습니다.", "Duplicated '" + hist.name + "' v" + version + " as '" + copyName + "'.");
      renderSavedAccords();
      renderVersions();
      return;
    }
    if (action === "delete") {
      if (hist.versions.length === 1) {
        if (typeof window.confirm === "function" &&
            !window.confirm(T("마지막 버전을 삭제하면 아코드 전체가 지워집니다. 계속할까요?", "Deleting the last version removes the accord. Continue?"))) return;
        list = list.filter(function (x) { return x.id !== hist.id; });
        VERSIONS.accordId = list.length ? list[0].id : null;
        VERSIONS.diff = null;
      } else {
        if (typeof window.confirm === "function" &&
            !window.confirm(T("v" + version + "을(를) 삭제할까요? 뒤 번호는 다시 매깁니다.", "Delete v" + version + "? Later versions will be renumbered."))) return;
        hist.versions.splice(version - 1, 1);
        hist.versions.forEach(function (s2, i) { s2.version = i + 1; });
        hist.updated_at = hist.versions[hist.versions.length - 1].created_at;
        if (VERSIONS.diff && VERSIONS.diff.accordId === hist.id && VERSIONS.diff.version >= version) VERSIONS.diff = null;
      }
      writeHistories(list);
      renderSavedAccords();
      renderVersions();
      return;
    }
  }

  function exportHistoryBundle() {
    var list = loadHistories();
    var bundle = { kind: BUNDLE_KIND, schema_version: D.meta.schema_version, app_version: D.meta.version,
                   exported_at: new Date().toISOString(), accords: list };
    download("olfactra-accord-history-" + new Date().toISOString().slice(0, 10) + ".json",
      JSON.stringify(bundle, null, 2), "application/json");
    return bundle;
  }

  function importHistoryBundle(data) {
    if (!data || (data.kind && data.kind !== BUNDLE_KIND) || !Array.isArray(data.accords)) {
      throw new Error(T("아코드 번들 형식이 아닙니다.", "Not an OLFACTRA accord-history bundle."));
    }
    var list = loadHistories();
    var accordsAdded = 0, versionsAdded = 0;
    data.accords.forEach(function (inc) {
      if (!inc || !Array.isArray(inc.versions)) return;
      var target = findHistoryByName(list, inc.name);
      if (!target) {
        var h = JSON.parse(JSON.stringify(inc));
        if (!h.id || findHistory(list, h.id)) h.id = newAccordId();
        if (!Array.isArray(h.tags)) h.tags = [];
        h.versions.forEach(function (v, i) { v.version = i + 1; });
        list.push(normaliseHistory(h));
        accordsAdded++;
      } else {
        var seen = {};
        target.versions.forEach(function (v) { seen[String(v.created_at) + "|" + matKey(v.materials)] = true; });
        inc.versions.forEach(function (v) {
          var key = String(v.created_at) + "|" + matKey(v.materials);
          if (seen[key]) return;
          var cp = JSON.parse(JSON.stringify(v));
          target.versions.push(cp);
          target.versions[target.versions.length - 1].version = target.versions.length;
          seen[key] = true;
          versionsAdded++;
        });
        if (!target.memo && inc.memo) target.memo = inc.memo;
        if ((!target.tags || !target.tags.length) && inc.tags && inc.tags.length) target.tags = inc.tags;
      }
    });
    writeHistories(list.slice(0, 40));
    VERSIONS.message = T("아코드 " + accordsAdded + "개 · 버전 " + versionsAdded + "개를 불러왔습니다.",
                         "Imported " + accordsAdded + " accord(s) and " + versionsAdded + " version(s).");
    renderSavedAccords();
    renderVersions();
    return { accords: accordsAdded, versions: versionsAdded };
  }

  function savedAccords() {
    // backwards-compatible view of the latest version of each history
    return loadHistories().map(function (h) {
      var cur = h.versions[h.versions.length - 1] || {};
      return { name: h.name, items: Object.keys(cur.materials || {}).map(function (id) {
        return { id: id, share: cur.materials[id] };
      }), product: cur.product_type, load: cur.load_pct, savedAt: String(cur.created_at || "").slice(0, 10) };
    });
  }

  function renderBalance(f) {
    var host = byId("studio-balance-report");
    if (!host) return;
    if (!f) { host.innerHTML = ""; return; }
    var d = balanceDiagnosis(f);
    var bands = NOTES.map(function (n) {
      var v = d.note_share_pct[n.id], lo = d.targets[n.id][0], hi = d.targets[n.id][1];
      var state = (v > hi + 0.5) ? T("과다", "high") : (v < lo - 0.5 ? T("부족", "low") : T("범위 안", "in range"));
      var cls = (v > hi + 0.5) ? "over" : (v < lo - 0.5 ? "caution" : "ok");
      return '<div class="note-row">' +
        '<span class="note-name">' + esc(noteLabel(n.id)) + "</span>" +
        '<span class="note-track" title="' + T("작업 범위 ", "working band ") + fmt(lo) + "–" + fmt(hi) + '%">' +
        '<span class="note-band" style="left:' + fmt(lo, 1) + '%;width:' + fmt(hi - lo, 1) + '%"></span>' +
        '<span class="note-dot ' + cls + '" style="left:' + Math.max(0, Math.min(100, v)) + '%"></span></span>' +
        '<span class="note-val">' + fmt(v, 1) + '% <em>' + state + "</em></span></div>";
    }).join("");
    host.innerHTML = "<h4>" + T("노트 균형 진단", "Note balance diagnosis") + ' <span class="tag-heuristic">' + T("휴리스틱", "Heuristic") + '</span></h4>' +
      '<div class="note-bars">' + bands + "</div>" +
      '<p class="balance-meta">' + T("이 조성으로 상한을 지키는 최대 부향률 ", "Largest load keeping this composition inside every ceiling ") + "<b>" + fmt(d.load_ceiling) + "%</b> · " +
      T("상한 여유 ", "ceiling headroom ") + "<b>" + fmt(d.headroom, 1) + "%</b>" +
      (d.verified_status !== f.status ? T(" · 제안 반영 시 판정 ", " · verdict after suggestions ") + "<b>" + statusKo(d.verified_status) + "</b>" : "") + "</p>" +
      "<ul>" + d.suggestions.map(function (t) { return "<li>" + esc(t) + "</li>"; }).join("") + "</ul>" +
      '<p class="tiny-note">' + esc(d.boundary) + "</p>";
  }

  /* ============================================================== GCMS (v0.3) */
  var G = D.gcms || null;

  function normKey(text) {
    var s = String(text == null ? "" : text).trim().toLowerCase();
    s = s.replace(/（/g, "(").replace(/）/g, ")").replace(/［/g, "[").replace(/］/g, "]");
    s = s.replace(/[\[\]()]/g, " ");
    s = s.replace(/\s+/g, " ").trim();
    return s.replace(/\s*%\s*$/, "").trim();
  }

  function normName(text) {
    var s = String(text == null ? "" : text).trim().toLowerCase();
    s = s.replace(/α/g, " alpha ").replace(/β/g, " beta ").replace(/γ/g, " gamma ")
         .replace(/δ/g, " delta ").replace(/ε/g, " epsilon ").replace(/ω/g, " omega ");
    s = s.replace(/[–—−]/g, "-").replace(/’/g, "'");
    var stereo = /^(?:\(\s*(?:\d+)?[rs]\s*\)|\(?[+\-±]\)?|dl|d|l|rac)-\s*/i;
    for (var i = 0; i < 3; i++) {
      var next = s.replace(stereo, "");
      if (next === s) break;
      s = next;
    }
    s = s.replace(/[^0-9a-z가-힣]+/g, " ");
    return s.replace(/\s+/g, " ").trim();
  }

  function gcmsNumber(text) {
    if (text == null) return null;
    var s = String(text).replace(/\u00a0/g, " ").replace(/%/g, "").replace(/\s/g, "");
    var m = s.match(/[-+]?\d+(?:[.,]\d+)?/);
    if (!m) return null;
    var raw = m[0];
    if (raw.indexOf(",") >= 0 && raw.indexOf(".") < 0) {
      var parts = raw.split(",");
      raw = parts[1].length <= 3 ? parts[0] + "." + parts[1] : raw.replace(/,/g, "");
    }
    var v = parseFloat(raw);
    return isNaN(v) ? null : v;
  }

  function gcmsDetectDelimiter(header) {
    var counts = { ",": 0, ";": 0, "\t": 0 };
    Object.keys(counts).forEach(function (k) {
      counts[k] = header.split(k).length - 1;
    });
    var best = ",";
    Object.keys(counts).forEach(function (k) { if (counts[k] > counts[best]) best = k; });
    if (counts[best]) return best;
    return /\s{2,}/.test(header) ? "multi" : ",";
  }

  function gcmsSplitRow(line, delim) {
    if (delim === "multi") {
      return line.trim().split(/\s{2,}/).map(function (x) { return x.trim(); });
    }
    var out = [], cur = "", inQ = false;
    for (var i = 0; i < line.length; i++) {
      var ch = line.charAt(i);
      if (inQ) {
        if (ch === '"') {
          if (line.charAt(i + 1) === '"') { cur += '"'; i++; } else { inQ = false; }
        } else { cur += ch; }
      } else if (ch === '"') { inQ = true; }
      else if (ch === delim) { out.push(cur); cur = ""; }
      else { cur += ch; }
    }
    out.push(cur);
    return out.map(function (x) { return x.trim(); });
  }

  function gcmsHeaderMap(cells) {
    var map = {}, aliases = (G && G.aliases) || {};
    cells.forEach(function (cell, i) {
      var field = aliases[normKey(cell)];
      if (!field) return;
      for (var k in map) { if (map[k] === field) return; }
      map[i] = field;
    });
    return map;
  }

  function gcmsIndexes(map) {
    var out = { name: null, area: null, conc: null, cas: null, cid: null, rt: null,
                ri: null, riDb5: null, riWax: null };
    Object.keys(map).forEach(function (i) {
      var f = map[i];
      if (f === "name") out.name = Number(i);
      else if (f === "area_pct") out.area = Number(i);
      else if (f === "concentration_pct") out.conc = Number(i);
      else if (f === "cas") out.cas = Number(i);
      else if (f === "cid") out.cid = Number(i);
      else if (f === "rt_min") out.rt = Number(i);
      else if (f === "ri") out.ri = Number(i);
      else if (f === "ri_db5") out.riDb5 = Number(i);
      else if (f === "ri_wax") out.riWax = Number(i);
    });
    return out;
  }

  /* ------------------------------------------------ retention index (v0.4) */
  // Mirrors olfactra_core.retention: literature averages from Babushok,
  // Linstrom & Zenkevich 2011 (NIST), Δ thresholds and the ±30 candidate window.
  var RI = D.retention || null;
  var RI_STATUS_KO = (RI && RI.status_labels) ||
    { verified: "일치", caution: "주의", mismatch: "불일치", no_ref: "문헌값 없음" };
  var RI_THR = (RI && RI.thresholds) ||
    { verified_max: 20, caution_max: 50, candidate_window: 30 };

  function riColumn() { return state.gcms.column === "wax" ? "wax" : "db5"; }

  function riRef(id, column) {
    var e = RI && RI.entries ? RI.entries[id] : null;
    if (!e) return null;
    var v = e[column === "wax" ? "wax" : "db5"];
    return (v == null) ? null : v;
  }

  function riColumnLabel(column) {
    var list = (RI && RI.columns) || [];
    for (var i = 0; i < list.length; i++) if (list[i].id === column) return list[i].label_ko;
    return column;
  }

  function riVerify(id, value, column) {
    var col = column === "wax" ? "wax" : "db5";
    var ref = riRef(id, col);
    var out = { column: col, column_label_ko: riColumnLabel(col), input_ri: value, ref_ri: ref,
                ri_delta: null, ri_status: "no_ref", ri_status_ko: RI_STATUS_KO.no_ref,
                ri_status_en: RI_STATUS_EN.no_ref };
    if (value == null) return out;
    if (ref == null) return out;
    var d = Math.round((value - ref) * 10) / 10;
    var st = Math.abs(d) <= RI_THR.verified_max ? "verified"
      : (Math.abs(d) <= RI_THR.caution_max ? "caution" : "mismatch");
    out.ri_delta = d;
    out.ri_status = st;
    out.ri_status_ko = RI_STATUS_KO[st];
    out.ri_status_en = RI_STATUS_EN[st];
    var e = RI.entries[id];
    if (e && e.note_ko) out.ref_note_ko = e.note_ko;
    return out;
  }

  function riCandidates(value, column, limit) {
    var col = column === "wax" ? "wax" : "db5";
    if (value == null || !RI || !RI.entries) return [];
    var win = RI_THR.candidate_window || 30;
    var out = [];
    Object.keys(RI.entries).forEach(function (id) {
      var ref = riRef(id, col);
      if (ref == null) return;
      var d = Math.round((value - ref) * 10) / 10;
      if (Math.abs(d) > win) return;
      var m = MOL[id];
      if (!m) return;
      out.push({ id: id, name: m.name, name_ko: m.name_ko, ref_ri: ref, ri_delta: d,
                 distance: Math.abs(d), column: col });
    });
    out.sort(function (a, b) { return (a.distance - b.distance) || a.name.localeCompare(b.name); });
    return out.slice(0, limit || 3);
  }

  function riBadge(check) {
    if (!check || check.input_ri == null) return "—";
    var cls = "ri-pill " + check.ri_status;
    var delta = (check.ri_delta == null) ? "" : "Δ" + (check.ri_delta > 0 ? "+" : "") + Number(check.ri_delta).toFixed(1);
    return '<span class="' + cls + '" title="' + esc(check.column_label_ko || "") + '">' +
      esc(T(check.ri_status_ko, check.ri_status_en || RI_STATUS_EN[check.ri_status] || check.ri_status_ko)) + (delta ? " " + esc(delta) : "") + "</span>";
  }

  function gcmsParse(text, column) {
    var riDefault = column === "wax" ? "wax" : "db5";
    var lines = String(text || "").replace(/^\ufeff/, "").split(/\r?\n/);
    var metadata = [], notes = [], headerIdx = -1, delim = ",", cells = [], map = null;
    for (var i = 0; i < lines.length; i++) {
      var s = lines[i].trim();
      if (!s) continue;
      if (s.charAt(0) === "#") { metadata.push(s.replace(/^#+/, "").trim()); continue; }
      var d = gcmsDetectDelimiter(s);
      var row = gcmsSplitRow(s, d);
      var m = gcmsHeaderMap(row);
      var idx = gcmsIndexes(m);
      if (idx.name != null && (idx.area != null || idx.conc != null)) {
        headerIdx = i; delim = d; cells = row; map = idx;
        break;
      }
      if (row.length > 1) notes.push((i + 1) + "행은 머리글로 읽지 않았습니다: " + row.slice(0, 4).join(" | "));
    }
    if (headerIdx < 0) throw new Error("성분명 열과 조성(%) 열을 찾지 못했습니다. 첫 줄에 name/compound(또는 성분명)와 area_pct/percent(또는 함량 %) 열이 있어야 합니다.");
    var valueIdx = map.area != null ? map.area : map.conc;
    var basis = map.area != null ? "area_pct" : "concentration_pct";
    var components = [];
    for (var j = headerIdx + 1; j < lines.length; j++) {
      var line = lines[j];
      if (!line || !line.trim() || line.trim().charAt(0) === "#") continue;
      var row2 = gcmsSplitRow(line, delim);
      if (row2.length <= map.name) { notes.push((j + 1) + "행: 열 수가 부족해 건너뛰었습니다."); continue; }
      var name = row2[map.name].trim();
      if (!name) continue;
      var norm = normName(name);
      if (["total", "total ion", "sum", "합계", "총계", "합"].indexOf(norm) >= 0) {
        notes.push((j + 1) + "행 합계 표기는 성분으로 세지 않았습니다: " + name);
        continue;
      }
      var value = gcmsNumber(row2[valueIdx]);
      if (value == null) { notes.push((j + 1) + "행 '" + name + "': 조성 값을 읽지 못해 제외했습니다."); continue; }
      if (value <= 0) { notes.push((j + 1) + "행 '" + name + "': 조성 " + value + "%는 0 이하라 제외했습니다."); continue; }
      components.push({
        name: name, raw_name: name, value: value, basis: basis,
        cas: (map.cas != null && row2[map.cas]) ? row2[map.cas].trim() : null,
        cid: (map.cid != null && row2[map.cid]) ? (function () {
          var v = gcmsNumber(row2[map.cid]); return (v != null && v === Math.floor(v)) ? v : null;
        })() : null,
        rt: (map.rt != null) ? gcmsNumber(row2[map.rt]) : null,
        ri: (function () {
          var idx = [map.riDb5, map.riWax, map.ri];
          for (var k = 0; k < idx.length; k++) {
            if (idx[k] == null) continue;
            var v = gcmsNumber(row2[idx[k]]);
            if (v != null && v > 0) return v;
          }
          return null;
        })(),
        ri_col: (function () {
          // only an explicit RI_DB5 / RI_WAX header pins the column; a bare RI column
          // follows the column selector, so switching it re-reads the same numbers
          if (map.riDb5 != null && gcmsNumber(row2[map.riDb5]) > 0) return "db5";
          if (map.riWax != null && gcmsNumber(row2[map.riWax]) > 0) return "wax";
          return null;
        })(),
        row: j + 1
      });
    }
    if (!components.length) throw new Error("성분 행을 하나도 읽지 못했습니다 (성분명·조성 값을 확인하세요).");
    var total = components.reduce(function (sum, c) { return sum + c.value; }, 0);
    if (Math.abs(total - 100) > 2) {
      notes.push("입력 조성 합계가 " + fmt(total, 2) + "%입니다 — 재구성에서는 매칭된 성분끼리 100%로 다시 정규화합니다.");
    }
    return { components: components, basis: basis, metadata: metadata, notes: notes,
             columns: cells.join(" | "), total: total, riColumn: riDefault };
  }

  function gcmsMatch(c, column) {
    var res;
    if (c.cid != null && G && G.cid_index[String(c.cid)]) {
      res = { id: G.cid_index[String(c.cid)], method: "cid", methodLabel: "CID 일치", identity: "measured" };
    } else {
      var casKey = c.cas ? c.cas.replace(/[^0-9]/g, "") : "";
      if (casKey.length >= 5 && G && G.cas_index[casKey]) {
        res = { id: G.cas_index[casKey], method: "cas", methodLabel: "CAS 일치", identity: "measured" };
      } else {
        var hit = G && G.name_index[normName(c.name)];
        if (hit) {
          res = { id: hit.id, method: hit.method, methodLabel: hit.method === "synonym" ? "동의어 일치" : "이름 일치",
                  identity: "derived", note_ko: hit.note_ko || "" };
        } else {
          var reason = "라이브러리에 없는 성분";
          if (c.cid != null) reason += " (CID " + c.cid + "도 없음)";
          if (c.cas) reason += " (CAS " + c.cas + "도 없음)";
          res = { id: null, method: "none", methodLabel: "미매칭", reason: reason };
        }
      }
    }
    var col = c.ri_col || column || riColumn();
    if (c.ri != null) {
      if (res.id) res.ri_check = riVerify(res.id, c.ri, col);
      else res.ri_candidates = riCandidates(c.ri, col);
    }
    return res;
  }

  function gcmsAnalyze(matches, dataset, product, volume, loadPct, column) {
    var col = column === "wax" ? "wax" : (dataset && dataset.riColumn) || "db5";
    var totalValue = dataset.components.reduce(function (s, c) { return s + c.value; }, 0) || 1;
    var matched = matches.filter(function (m) { return m.id; });
    var matchedValue = matched.reduce(function (s, m) { return s + m.component.value; }, 0);
    var byMethod = {};
    matched.forEach(function (m) { byMethod[m.method] = (byMethod[m.method] || 0) + 1; });
    var shares = {};
    matched.forEach(function (m) { shares[m.id] = (shares[m.id] || 0) + m.component.value; });
    var sum = Object.keys(shares).reduce(function (s, k) { return s + shares[k]; }, 0) || 1;
    var normalised = {};
    Object.keys(shares).forEach(function (k) { normalised[k] = Math.round(shares[k] / sum * 1000000) / 10000; });

    var coverage = {
      total: matches.length,
      matched: matched.length,
      unmatched: matches.length - matched.length,
      countPct: matches.length ? Math.round(1000 * matched.length / matches.length) / 10 : 0,
      inputTotal: Math.round(totalValue * 1000) / 1000,
      matchedArea: Math.round(1000 * matchedValue / totalValue) / 10,
      unmatchedArea: Math.round(1000 * (totalValue - matchedValue) / totalValue) / 10,
      measured: matched.filter(function (m) { return m.identity === "measured"; }).length,
      derived: matched.filter(function (m) { return m.identity === "derived"; }).length,
      byMethod: byMethod
    };

    var riChecks = matches.filter(function (m) { return m.ri_check; }).map(function (m) { return m.ri_check; });
    var candPeaks = matches.filter(function (m) { return !m.id && m.ri_candidates && m.ri_candidates.length; });
    var riCounts = { verified: 0, caution: 0, mismatch: 0, no_ref: 0 };
    riChecks.forEach(function (c) { if (riCounts[c.ri_status] != null) riCounts[c.ri_status] += 1; });
    var withRi = dataset.components.filter(function (c) { return c.ri != null; }).length;
    coverage.withRi = withRi;
    coverage.riVerified = riCounts.verified;
    coverage.riCaution = riCounts.caution;
    coverage.riMismatch = riCounts.mismatch;
    coverage.riNoRef = riCounts.no_ref;
    coverage.riCandidatePeaks = candPeaks.length;
    var riSummary = {
      column: col, column_label_ko: riColumnLabel(col),
      source: (RI && RI.source) || "", doi: (RI && RI.doi) || "",
      components_with_ri: withRi, checked: riChecks.length, counts: riCounts,
      candidate_peaks: candPeaks.length,
      candidates_offered: candPeaks.reduce(function (s, m) { return s + m.ri_candidates.length; }, 0),
      window: RI_THR.candidate_window,
      thresholds: { verified_max: RI_THR.verified_max, caution_max: RI_THR.caution_max },
      boundary_ko: (RI && RI.boundary_ko) || ""
    };

    var items = Object.keys(normalised).map(function (id) { return { id: id, share: normalised[id] }; });
    var f = items.length ? buildFormula(product, volume, loadPct, items) : null;
    var composition = { materials: items.length, families: [], notes: {}, volatility: 0, profile: null, prior: null };
    if (f) {
      var index = {}, indexTotal = 0;
      FAMILIES.forEach(function (fam) { index[fam.id] = 0; });
      var noteShare = { top: 0, middle: 0, base: 0 }, vol = 0;
      items.forEach(function (it) {
        var m = MOL[it.id]; if (!m) return;
        var frac = normalised[it.id] / 100;
        FAMILIES.forEach(function (fam) { index[fam.id] += frac * (m.families[fam.id] || 0); });
        noteShare[m.note] += frac;
        vol += frac * (m.volatility || 0);
      });
      FAMILIES.forEach(function (fam) { indexTotal += index[fam.id]; });
      composition.families = FAMILIES.map(function (fam) {
        return { id: fam.id, label: fam.label, index: index[fam.id],
                 relative: indexTotal ? Math.round(index[fam.id] / indexTotal * 1000) / 10 : 0 };
      }).sort(function (a, b) { return b.index - a.index; });
      composition.notes = {
        top: Math.round(noteShare.top * 1000) / 10,
        middle: Math.round(noteShare.middle * 1000) / 10,
        base: Math.round(noteShare.base * 1000) / 10
      };
      composition.volatility = Math.round(vol * 1000) / 1000;
      composition.profile = propProfile(f);
      composition.prior = hedonicPrior(items.map(function (i) { return { id: i.id, share: normalised[i.id] }; })
        .reduce(function (o, x) { o[x.id] = x.share; return o; }, {}));
    }
    var warnings = [];
    if (dataset.basis === "area_pct") {
      warnings.push("면적%는 검출기 응답 기준입니다 — response factor를 적용하지 않으면 질량 조성과 다를 수 있고, 같은 시료라도 컬럼·검출기 조건에 따라 값이 달라집니다.");
    }
    if (!matched.length) {
      warnings.push("라이브러리와 일치하는 성분이 없습니다 — 조성 재구성과 안전 게이트는 계산하지 않았습니다.");
    } else if (coverage.matchedArea < ((G && G.partial_coverage_pct) || 50)) {
      warnings.push("매칭 면적이 " + fmt(coverage.matchedArea, 1) + "%로 50% 미만입니다 — 재구성된 향조·노트는 시료의 일부만 반영합니다.");
    }
    if (Math.abs(totalValue - 100) > 2) warnings.push("입력 조성 합계가 " + fmt(totalValue, 2) + "%입니다(100%가 아님).");
    if (f) warnings = warnings.concat(f.warnings);

    return {
      dataset: dataset, matches: matches, coverage: coverage, shares: normalised,
      formula: f, composition: composition, warnings: warnings, riSummary: riSummary,
      diagnosis: f ? balanceDiagnosis(f) : null,
      product: product, volume: volume, load: f ? f.load : (loadPct == null ? PRODUCT[product].load_default : loadPct)
    };
  }

  function gcmsRun() {
    var ta = byId("gcms-text");
    var text = ta ? ta.value : "";
    if (!text.trim()) {
      gcmsError("조성표가 비어 있습니다 — 데모를 불러오거나 CSV를 붙여넣으세요.");
      return;
    }
    var dataset;
    try {
      dataset = gcmsParse(text, state.gcms.column);
    } catch (e) {
      gcmsError(e.message || String(e));
      return;
    }
    var product = state.gcms.product;
    var matches = dataset.components.map(function (c) { return { component: c, match: gcmsMatch(c, state.gcms.column) }; })
      .map(function (x) { var o = x.match; o.component = x.component; return o; });
    applyGcmsResult(gcmsAnalyze(matches, dataset, product, state.gcms.volume, state.gcms.load,
      state.gcms.column));
  }

  function applyGcmsResult(res) {
    state.gcms.result = res;
    var ds = res.dataset;
    var label = "";
    ds.metadata.forEach(function (m) { if (/^dataset\s*:/i.test(m) && !label) label = m.split(":").slice(1).join(":").trim(); });
    state.gcms.label = label || "붙여넣은 조성표";
    gcmsRender();
  }

  function gcmsError(msg) {
    var summary = byId("gcms-summary");
    if (summary) summary.innerHTML = '<div class="gcms-error">' + esc(msg) + "</div>";
    state.gcms.result = null;
    var tbody = $("#gcms-table tbody");
    if (tbody) tbody.innerHTML = '<tr><td colspan="7" class="placeholder">조성표를 읽지 못했습니다.</td></tr>';
  }

  function gcmsRender() {
    var res = state.gcms.result;
    var summary = byId("gcms-summary");
    var tbody = $("#gcms-table tbody");
    var unmatched = byId("gcms-unmatched");
    var famHost = byId("gcms-families");
    var noteHost = byId("gcms-notes");
    var safety = byId("gcms-safety");
    var riHost = byId("gcms-ri");
    if (!summary) return;
    if (!res) {
      summary.innerHTML = "";
      if (tbody) tbody.innerHTML = '<tr><td colspan="7" class="placeholder">' + T("조성표를 불러오고 분석하기를 누르면 표시됩니다.", "Load a composition table and press Analyze to see the matches.") + '</td></tr>';
      if (unmatched) unmatched.innerHTML = "";
      if (famHost) famHost.innerHTML = "";
      if (noteHost) noteHost.innerHTML = "";
      if (riHost) riHost.innerHTML = "";
      if (safety) { safety.className = "safety"; safety.innerHTML = ""; }
      return;
    }
    var cov = res.coverage;
    var riS = res.riSummary || null;
    var statRows = [
      [T("성분", "Components"), fmt(cov.total), T("개", "")],
      [T("매칭", "Matched"), fmt(cov.matched), T("개 · ", " · ") + fmt(cov.countPct, 1) + "%"],
      [T("매칭 면적", "Matched area"), fmt(cov.matchedArea, 1), "%"],
      [T("미매칭", "Unmatched"), fmt(cov.unmatched), T("개", "")],
      [T("재구성 원료", "Rebuilt materials"), fmt(res.composition.materials), T("종", "")],
      [T("판정", "Verdict"), res.formula ? statusKo(res.formula.status) : "—", ""]
    ];
    if (riS && riS.checked) {
      statRows.splice(5, 0, [T("RI 일치", "RI verified"), fmt(riS.counts.verified) + "/" + fmt(riS.checked), T("종", "")]);
    }
    summary.innerHTML = statRows.map(function (row) {
      return '<div class="stat"><div class="k">' + esc(row[0]) + '</div><div class="v">' + esc(row[1]) +
        (row[2] ? '<span class="u">' + esc(row[2]) + "</span>" : "") + "</div></div>";
    }).join("") +
      '<p class="hint mono">' + esc(res.dataset.basis === "area_pct" ? T("기준: 피크 면적 % (검출기 응답)", "Basis: peak area % (detector response)") : T("기준: 농도 %", "Basis: concentration %")) +
      T(" · 입력 합계 ", " · input total ") + fmt(res.dataset.total, 2) + "% · " + esc(state.gcms.label || "") + "</p>";

    if (tbody) {
      tbody.innerHTML = res.matches.map(function (m) {
        var c = m.component;
        var mol = m.id ? MOL[m.id] : null;
        var riCell = "—";
        if (m.ri_check) {
          riCell = fmt(m.ri_check.input_ri, 0) + " / " + (m.ri_check.ref_ri == null ? "—" : fmt(m.ri_check.ref_ri, 0));
        } else if (c.ri != null) {
          riCell = fmt(c.ri, 0) + " / —";
        }
        var riCellHtml = riCell;
        if (m.ri_check) riCellHtml += "<br>" + riBadge(m.ri_check);
        else if (c.ri != null && !m.id && m.ri_candidates && m.ri_candidates.length) riCellHtml += '<br><span class="ri-pill candidate">' + T("후보 ", "candidate ") + m.ri_candidates.length + "</span>";
        else if (c.ri != null && !m.id) riCellHtml += '<br><span class="ri-pill no_ref">' + T("후보 없음", "no candidate") + '</span>';
        else if (c.ri != null) riCellHtml += '<br><span class="ri-pill no_ref">' + T("문헌값 없음", "no reference") + '</span>';
        return "<tr><td><b>" + esc(c.name) + "</b>" + (c.rt != null ? '<br><span class="mono" style="color:var(--muted)">RT ' + fmt(c.rt, 2) + "</span>" : "") + "</td>" +
          "<td>" + esc(c.cas || "—") + '</td><td class="num">' + fmt(c.value, 2) + "</td>" +
          '<td class="ri-cell">' + riCellHtml + "</td>" +
          "<td>" + (mol ? "<b>" + esc(molName(mol)) + "</b><br><span class=\"mono\" style=\"color:var(--muted)\">" + esc(isEn() ? mol.name_ko : mol.name) + "</span>" : "—") + "</td>" +
          "<td>" + (m.id ? '<span class="method-pill">' + esc(T(m.methodLabel, ({cid: "CID match", cas: "CAS match", name: "Name match", synonym: "Synonym match"}[m.method] || m.methodLabel))) + "</span>" +
            ' <span class="tag-evidence">' + (m.identity === "measured" ? T("측정 동정", "measured ID") : T("유도 동정", "derived ID")) + "</span>"
            : '<span class="method-pill none">' + T("미매칭", "Unmatched") + '</span>') + "</td>" +
          "<td>" + (mol ? esc(noteLabel(mol.note)) : "—") + "</td></tr>";
      }).join("");
    }

    if (unmatched) {
      var um = res.matches.filter(function (m) { return !m.id; });
      unmatched.innerHTML = um.length
        ? "<h4>" + T("미매칭 성분 (계산에서 제외)", "Unmatched components (excluded from calculation)") + "</h4><ul class=\"unmatched-list\">" + um.map(function (m) {
            var cands = (m.ri_candidates || []).map(function (c) {
              return esc(T(c.name_ko, c.name)) + " " + fmt(c.ref_ri, 0) + " (Δ" + (c.ri_delta > 0 ? "+" : "") + Number(c.ri_delta).toFixed(1) + ")";
            });
            return "<li><b>" + esc(m.component.name) + "</b> · " + fmt(m.component.value, 2) + "% — " + esc(T(m.reason || "", m.id ? "" : "Not in the library")) +
              (cands.length ? '<div class="ri-cand"><span class="ri-pill candidate">' + T("RI 후보", "RI candidates") + '</span> ' + cands.join(" · ") + "</div>" : "") + "</li>";
          }).join("") + "</ul><p class=\"tiny-note\">" + T("라이브러리에 없는 피크는 비슷한 분자로 대체하지 않고 그대로 남깁니다. RI 후보는 확인해 볼 분자일 뿐, 동정이 아닙니다.", "Peaks that are not in the library stay unmatched rather than being swapped for a look-alike. RI candidates are molecules to check — they are not identifications.") + "</p>"
        : '<p class="tiny-note">' + T("모든 성분이 라이브러리와 일치했습니다.", "Every component matched the library.") + '</p>';
    }

    if (riHost) {
      if (!riS || !riS.components_with_ri) {
        riHost.innerHTML = "";
      } else if (!riS.checked) {
        riHost.innerHTML = '<h4>' + T("RI 교차 검증", "RI cross-check") + '</h4><p class="tiny-note">' + T("RI 값은 있지만 매칭된 성분이 없어 판정하지 않았습니다.", "RI values are present, but no component matched, so nothing was judged.") + '</p>';
      } else {
        var c0 = riS.counts;
        riHost.innerHTML = '<h4>' + T("RI 교차 검증", "RI cross-check") + ' <span class="tag-evidence">' + T("유도", "derived") + '</span></h4>' +
          '<p class="ri-meta"><b>' + esc(T(riS.column_label_ko, riS.column === "wax" ? "DB-Wax (polar, polyethylene glycol)" : "DB-5 / HP-5 (non-polar, 5% phenyl methyl silicone)")) + '</b> · ' + T("문헌 평균값 ", "literature average ") +
          '±' + fmt(riS.thresholds.verified_max, 0) + T(' 일치 / ±', ' verified / ±') + fmt(riS.thresholds.caution_max, 0) +
          T(' 주의 / 그 외 불일치 — 확인 ', ' caution / otherwise mismatch — checked ') + fmt(riS.checked) + T('종', ' compound(s)') + '</p>' +
          '<div class="ri-counts">' +
          [[T("일치", "Verified"), c0.verified, 'verified'], [T("주의", "Caution"), c0.caution, 'caution'],
           [T("불일치", "Mismatch"), c0.mismatch, 'mismatch'], [T("문헌값 없음", "No reference"), c0.no_ref, 'no_ref']].map(function (x) {
            return '<div class="ri-count ' + x[2] + '"><span class="k">' + esc(x[0]) + '</span><span class="v">' +
              fmt(x[1]) + T('종', '') + '</span></div>';
          }).join("") + "</div>" +
          (riS.candidate_peaks ? '<p class="ri-meta">' + (isEn()
            ? "Unidentified peaks given candidates within ±" + fmt(riS.window, 0) + ": <b>" + fmt(riS.candidate_peaks) +
              " peak(s)</b> (" + fmt(riS.candidates_offered) + " candidates offered, none auto-adopted)</p>"
            : "RI ±" + fmt(riS.window, 0) + " 이내 후보를 제시한 미동정 피크: <b>" + fmt(riS.candidate_peaks) +
              "종</b> (후보 " + fmt(riS.candidates_offered) + "개, 자동 채택 없음)</p>") : "") +
          '<p class="tiny-note">' + esc(T(riS.boundary_ko, "A retention index is not an identification: RI shifts with column, film thickness, temperature programme, carrier gas and flow, and literature values scatter by about ±10–30. Matching is supporting evidence only and is never used to replace a library match.")) + '</p>' +
          '<p class="tiny-note mono">' + esc(riS.source || "") + (riS.doi ? " · doi:" + esc(riS.doi) : "") + "</p>";
      }
    }

    if (famHost) {
      famHost.innerHTML = res.formula ? "<h4>" + T("향조 벡터 (휴리스틱 가중합)", "Odour-family vector (heuristic weighted sum)") + "</h4>" + res.composition.families.slice(0, 8).map(function (f) {
        return '<div class="fam-row"><span class="fam-name">' + esc(T(f.label, FAM_EN[f.id] || f.label)) + "</span>" +
          '<span class="fam-track"><span class="fam-fill" style="width:' + Math.min(100, f.relative) + '%;background:' + (FAM_COLOR[f.id] || "#8B6F3E") + '"></span></span>' +
          '<span class="fam-val">' + fmt(f.relative, 1) + "%</span></div>";
      }).join("") : "";
    }

    if (noteHost) {
      noteHost.innerHTML = res.formula
        ? "<h4>" + T("노트 분포 · 평균 휘발성 ", "Note distribution · mean volatility ") + fmt(res.composition.volatility, 3) + "</h4>" +
          NOTES.map(function (n) {
            var v = res.composition.notes[n.id] || 0;
            return '<div class="fam-row"><span class="fam-name">' + esc(noteLabel(n.id)) + "</span>" +
              '<span class="fam-track"><span class="fam-fill" style="width:' + Math.min(100, v) + '%;background:var(--ink)"></span></span>' +
              '<span class="fam-val">' + fmt(v, 1) + "%</span></div>";
          }).join("")
        : "";
    }

    if (safety) {
      if (!res.formula) {
        safety.className = "safety";
        safety.innerHTML = "<h4>" + T("안전 게이트", "Safety gate") + "</h4><ul>" + res.warnings.map(function (w) { return "<li>" + esc(w) + "</li>"; }).join("") + "</ul>";
      } else {
        var f = res.formula, d = res.diagnosis;
        safety.className = "safety" + (f.status === "ok" ? " clean" : "");
        safety.innerHTML = "<h4>" + T("안전 판정 · ", "Safety verdict · ") + statusKo(f.status) + " <span class=\"tag-heuristic\">" + T("휴리스틱", "Heuristic") + "</span></h4>" +
          '<p style="margin-bottom:8px">' + esc(prodName(f.pt)) + " " + fmt(f.vol) + " mL · " + T("부향률 ", "load ") + fmt(f.load) +
          T("% (완성품 ", "% (finished ") + fmt(f.finishedLoad, 2) + T("% w/w) · 최대 상한 사용률 ", "% w/w) · max ceiling used ") + fmt(d.tight.length ? Math.max.apply(null, d.tight.map(function (t) { return t.ratio; })) * 100 : (1 - d.headroom / 100) * 100, 0) +
          T("% · 여유 ", "% · headroom ") + fmt(d.headroom, 1) + "%</p>" +
          (f.allergens.length ? '<p style="margin-bottom:8px">' + T("라벨 표시 대상 알레르겐: ", "Declarable allergens: ") + "<b>" + esc(f.allergens.join(", ")) + "</b></p>" : "") +
          "<ul>" + res.warnings.map(function (w) { return "<li>" + esc(w) + "</li>"; }).join("") +
          d.suggestions.map(function (s) { return '<li class="suggestion">→ ' + esc(s) + "</li>"; }).join("") + "</ul>";
      }
    }
  }

  function gcmsToStudio() {
    var res = state.gcms.result;
    if (!res || !res.formula) {
      gcmsError("매칭된 성분이 없어 STUDIO로 보낼 배합이 없습니다.");
      return;
    }
    state.studio.product = res.formula.pt.id;
    state.studio.volume = res.formula.vol;
    state.studio.load = res.formula.load;
    state.studio.items = Object.keys(res.shares).map(function (id) {
      return { id: id, share: Math.round(res.shares[id] * 10) / 10 };
    });
    state.studio.source = "GC-MS: " + (state.gcms.label || "조성표");
    renderStudio();
    saveStudio();
    setTab("studio");
  }

  function gcmsMarkdown() {
    var res = state.gcms.result;
    if (!res) return;
    var ds = res.dataset, cov = res.coverage, f = res.formula, d = res.diagnosis;
    var out = [];
    out.push("# OLFACTRA GC-MS 조성 분석 — " + (state.gcms.label || "시료"), "");
    out.push("- 버전: **OLFACTRA " + D.meta.version + "** · JSON schema `" + D.meta.schema_version + "` · MIT License");
    out.push("- 조성 기준: **" + (ds.basis === "area_pct" ? "피크 면적 % (검출기 응답 기준)" : "농도 %") + "** · 성분 " + cov.total + "종 · 입력 합계 " + fmt(ds.total, 2) + "%");
    out.push("- STUDIO 판정 기준: " + (f ? f.pt.name_ko + " " + fmt(f.vol) + " mL · 부향률 " + fmt(f.load) + "%" : "—"), "");
    out.push("> 이 보고서는 입력 조성표를 공개 분자 라이브러리와 매칭해 **후보 조성**을 재구성한 것입니다. 혼합물의 냄새를 예측하지 않으며, 관능평가·GC-MS 재분석·안전성 평가를 대체하지 않습니다.", "");
    if (ds.metadata.length) {
      out.push("### 입력 메모", "");
      ds.metadata.forEach(function (m) { out.push("- " + m); });
      out.push("");
    }
    out.push("## 1. 매칭 커버리지", "", "| 항목 | 값 |", "| --- | ---: |",
      "| 성분 수 | " + cov.total + " |",
      "| 매칭 성분 | " + cov.matched + " (" + fmt(cov.countPct, 1) + "%) |",
      "| 미매칭 성분 | " + cov.unmatched + " |",
      "| 매칭 면적 | " + fmt(cov.matchedArea, 1) + "% |",
      "| 미매칭 면적 | " + fmt(cov.unmatchedArea, 1) + "% |",
      "| 동정 근거 | CID/CAS(측정) " + cov.measured + " · 이름(유도) " + cov.derived + " |", "");
    out.push("## 2. 성분별 매칭", "", "| # | 성분 | CAS | 면적/농도 % | RI (입력/문헌) | RI 검증 | 매칭 분자 | 방법 | 노트 |", "| ---: | --- | --- | ---: | --- | --- | --- | --- | --- |");
    res.matches.forEach(function (m, i) {
      var mol = m.id ? MOL[m.id] : null;
      var riText = "—", riStat = "—";
      if (m.ri_check) {
        riText = fmt(m.ri_check.input_ri, 1) + " / " + (m.ri_check.ref_ri == null ? "—" : fmt(m.ri_check.ref_ri, 1));
        riStat = m.ri_check.ri_status_ko + (m.ri_check.ri_delta == null ? "" : " (Δ" + (m.ri_check.ri_delta > 0 ? "+" : "") + Number(m.ri_check.ri_delta).toFixed(1) + ")");
      } else if (m.component.ri != null) {
        riText = fmt(m.component.ri, 1) + " / —";
      }
      out.push("| " + (i + 1) + " | " + m.component.name + " | " + (m.component.cas || "—") + " | " +
        fmt(m.component.value, 2) + " | " + riText + " | " + riStat + " | " +
        (mol ? mol.name_ko + " (" + mol.name + ")" : "—") + " | " +
        m.methodLabel + " | " + (mol ? NOTE_LABEL[mol.note] : "—") + " |");
    });
    out.push("");
    if (res.riSummary && res.riSummary.checked) {
      var rs = res.riSummary, rc = rs.counts;
      out.push("### RI 교차 검증", "",
        "컬럼: **" + rs.column_label_ko + "** · 문헌: " + rs.source + " (DOI " + rs.doi + ")", "",
        "| RI 판정 | 성분 수 |", "| --- | ---: |",
        "| 일치 (±" + fmt(rs.thresholds.verified_max, 0) + ") | " + rc.verified + " |",
        "| 주의 (±" + fmt(rs.thresholds.caution_max, 0) + ") | " + rc.caution + " |",
        "| 불일치 | " + rc.mismatch + " |",
        "| 문헌값 없음 | " + rc.no_ref + " |", "",
        "> **RI 경계** — " + rs.boundary_ko, "");
    }
    var um = res.matches.filter(function (m) { return !m.id; });
    if (um.length) {
      out.push("### 미매칭 성분 (계산에서 제외)", "", "| 성분 | CAS | 면적/농도 % | RI 후보 (참고용) | 사유 |", "| --- | --- | ---: | --- | --- |");
      um.forEach(function (m) {
        var cands = (m.ri_candidates || []).map(function (c) {
          return c.name_ko + " " + fmt(c.ref_ri, 1) + " (Δ" + (c.ri_delta > 0 ? "+" : "") + Number(c.ri_delta).toFixed(1) + ")";
        }).join(", ") || "—";
        out.push("| " + m.component.name + " | " + (m.component.cas || "—") + " | " + fmt(m.component.value, 2) + " | " + cands + " | " + (m.reason || "") + " |");
      });
      out.push("");
    }
    out.push("## 3. 조성 재구성", "");
    if (f) {
      out.push("기준: 매칭된 성분의 면적%를 100%로 재정규화 · 원료 " + res.composition.materials + "종", "",
        "### 향조 벡터 (휴리스틱 가중합)", "", "| 향조 | 지수 | 상대 비중 % |", "| --- | ---: | ---: |");
      res.composition.families.slice(0, 8).forEach(function (x) {
        out.push("| " + x.label + " | " + fmt(x.index, 3) + " | " + fmt(x.relative, 1) + " |");
      });
      out.push("", "### 노트 분포 · 휘발성", "", "| 노트 | 비중 % |", "| --- | ---: |");
      NOTES.forEach(function (n) { out.push("| " + n.label + " | " + fmt(res.composition.notes[n.id], 1) + " |"); });
      out.push("", "평균 휘발성 지수 " + fmt(res.composition.volatility, 3) + " (1 = 가장 빠름, 휴리스틱)");
      var p = res.composition.profile;
      out.push("", "### 물성 (질량 가중 평균)", "", "| 지표 | 값 | 근거 등급 |", "| --- | ---: | --- |",
        "| 평균 분자량 (g/mol) | " + fmt(p.mean_mw, 2) + " | 측정(PubChem) |",
        "| 평균 계산 LogP | " + fmt(p.mean_logp, 2) + " | 유도(Crippen) |",
        "| 평균 TPSA (Å²) | " + fmt(p.mean_tpsa, 2) + " | 유도(Ertl) |", "");
      if (res.composition.prior) {
        out.push("쾌적도 사전(prior): " + fmt(res.composition.prior.value, 3) + " — 단품 평정 가중 평균 " +
          fmt(res.composition.prior.mean, 1) + ", 커버리지 " + fmt(res.composition.prior.coverage * 100, 0) + "%. 혼합 효과를 모형화하지 않습니다.", "");
      }
    } else {
      out.push("매칭된 성분이 없어 재구성을 계산하지 않았습니다.", "");
    }
    out.push("## 4. STUDIO 안전 게이트", "");
    if (f) {
      out.push("- 판정: **" + statusKo(f.status) + "** · 여유 " + fmt(d.headroom, 1) + "% · 이 조성의 최대 부향률 " + fmt(d.load_ceiling) + "%",
        "- 표시 대상 알레르겐: " + (f.allergens.join(", ") || "없음"), "",
        "| 원료 | 비중 % | 완성품 % w/w | 적용 상한 % | 판정 |", "| --- | ---: | ---: | ---: | --- |");
      f.rows.forEach(function (r) {
        out.push("| " + r.m.name_ko + " | " + fmt(r.share, 1) + " | " + fmt(r.finished, 4) + " | " + fmt(r.cap) + " | " + statusKo(r.status) + " |");
      });
      out.push("");
      if (res.warnings.length) {
        out.push("### 주의 사항", "");
        res.warnings.forEach(function (w) { out.push("- " + w); });
        out.push("");
      }
      out.push("### 노트 균형 진단 · 보완 제안", "");
      d.suggestions.forEach(function (s) { out.push("- " + s); });
      out.push("");
    } else {
      out.push("매칭된 성분이 없어 안전 게이트를 계산하지 않았습니다.", "");
    }
    out.push("## 5. 방법론·출처·경계", "",
      provTableMarkdown(["gcms_area_pct", "gcms_match_coverage", "gcms_ri_verification",
        "gcms_ri_candidates", "composition_reconstruction", "note_balance_diagnosis",
        "dilution_arithmetic", "safety_gate", "odour_family_vector", "volatility_index",
        "logp_crippen", "tpsa_ertl"]), "");
    if (G && G.boundary) out.push("> **GC-MS 경계** — " + G.boundary, "");
    if (G && G.composition_boundary) out.push("> **재구성 경계** — " + G.composition_boundary, "");
    if (res.riSummary && res.riSummary.boundary_ko) out.push("> **RI 경계** — " + res.riSummary.boundary_ko, "");
    if (boundary("safety")) out.push("> **안전 경계** — " + boundary("safety"), "");
    out.push("### 참고문헌", "", provRefsMarkdown(), "");
    out.push("## 6. 재현", "", "```bash", "python -m olfactra_core gcms composition.csv --product " +
      (f ? f.pt.id : state.gcms.product) + " --volume " + fmt(state.gcms.volume) +
      " --load " + fmt(f ? f.load : state.gcms.load) + " --out report.md", "```", "", "---", "",
      "경상국립대학교 환경산림과학부 산림환경자원학과 **FEI · HEL 인간환경연구실** · " +
      "`Copyright (c) 2026 FEI · HEL Lab, Gyeongsang National University` · MIT License");
    download("olfactra-gcms-" + (state.gcms.label || "analysis").replace(/[^\w가-힣.-]+/g, "_").slice(0, 40) + ".md",
      out.join("\n") + "\n", "text/markdown;charset=utf-8");
  }

  function gcmsJson() {
    var res = state.gcms.result;
    if (!res) return;
    var f = res.formula;
    var bundle = {
      schema_version: D.meta.schema_version,
      meta: {
        project: "OLFACTRA", kind: "gcms_analysis", version: D.meta.version, schema_version: D.meta.schema_version,
        license: "MIT", copyright: D.meta.copyright, generated: new Date().toISOString().slice(0, 10),
        science_boundary: D.meta.science_boundary, safety_boundary: D.meta.safety_boundary
      },
      dataset: {
        label: state.gcms.label || "", source: "", basis: res.dataset.basis,
        total_components: res.coverage.total, total_value: Math.round(res.dataset.total * 1000) / 1000,
        metadata: res.dataset.metadata, notes: res.dataset.notes
      },
      coverage: {
        components_total: res.coverage.total, components_matched: res.coverage.matched,
        components_unmatched: res.coverage.unmatched, matched_pct_count: res.coverage.countPct,
        input_total_pct: res.coverage.inputTotal, matched_area_pct: res.coverage.matchedArea,
        unmatched_area_pct: res.coverage.unmatchedArea, by_method: res.coverage.byMethod,
        by_identity: { measured: res.coverage.measured, derived: res.coverage.derived }
      },
      components: res.matches.map(function (m) {
        var mol = m.id ? MOL[m.id] : null;
        return {
          raw_name: m.component.name, name: m.component.name, cas: m.component.cas,
          cid: m.component.cid, value_pct: m.component.value, rt_min: m.component.rt, row: m.component.row,
          match: mol ? { id: mol.id, name: mol.name, name_ko: mol.name_ko, note: mol.note,
                         method: m.method, identity: m.identity, note_ko: m.note_ko || "" }
                     : { id: null, method: "none", reason_ko: m.reason }
        };
      }),
      unmatched: res.matches.filter(function (m) { return !m.id; }).map(function (m) {
        return { raw_name: m.component.name, value_pct: m.component.value, cas: m.component.cas,
                 match: { id: null, method: "none", reason_ko: m.reason } };
      }),
      composition: {
        basis: "matched_area_renormalised",
        materials: res.composition.materials,
        molecule_shares_pct: res.shares,
        families: res.composition.families,
        note_share_pct: res.composition.notes,
        mean_volatility: res.composition.volatility,
        property_profile: res.composition.profile,
        pleasantness_prior: res.composition.prior
      },
      safety: {
        product_type: f ? { id: f.pt.id, name_ko: f.pt.name_ko, exposure: f.pt.exposure, cap_scale: f.pt.cap_scale } : null,
        volume_ml: state.gcms.volume,
        load_pct: f ? f.load : state.gcms.load,
        formula: f ? {
          product_type: f.pt.id, product_type_ko: f.pt.name_ko, volume_ml: f.vol, load_pct: f.load,
          total_mass_g: Number(fmt(f.total, 3)), fragrance_mass_g: Number(fmt(f.fragMass, 3)),
          finished_load_pct_ww: Number(fmt(f.finishedLoad, 3)), status: f.status,
          materials: materialDicts(f), allergens: f.allergens, warnings: f.warnings
        } : null,
        diagnosis: res.diagnosis ? {
          note_share_pct: res.diagnosis.note_share_pct, targets_pct: res.diagnosis.targets,
          headroom_pct: res.diagnosis.headroom, load_ceiling_pct: res.diagnosis.load_ceiling,
          suggestions: res.diagnosis.suggestions, flags: res.diagnosis.flags,
          tight_materials: res.diagnosis.tight
        } : null
      },
      warnings: res.warnings
    };
    if (D.provenance) bundle.methodology = D.provenance;
    download("olfactra-gcms-" + (state.gcms.label || "analysis").replace(/[^\w가-힣.-]+/g, "_").slice(0, 40) + ".json",
      JSON.stringify(bundle, null, 2), "application/json");
  }

  function renderGcmsControls() {
    var demoSel = byId("gcms-demo");
    if (demoSel) {
      var examples = (G && G.examples) || [];
      demoSel.innerHTML = examples.map(function (e) {
        return '<option value="' + esc(e.id) + '">' + esc(e.label || e.id) + " · " + e.components + "성분 (" + esc(e.format) + ")</option>";
      }).join("");
      if (examples.length) state.gcms.demo = examples[0].id;
    }
    var prodSel = byId("gcms-product");
    if (prodSel) {
      prodSel.innerHTML = D.products.map(function (p) {
        return '<option value="' + esc(p.id) + '">' + esc(isEn() ? p.name_en : p.name_ko) + "</option>";
      }).join("");
      prodSel.value = state.gcms.product;
    }
    var loadEl = byId("gcms-load");
    if (loadEl) {
      loadEl.value = state.gcms.load == null ? PRODUCT[state.gcms.product].load_default : state.gcms.load;
      byId("gcms-load-out").textContent = fmt(loadEl.value);
    }
    var colSel = byId("gcms-column");
    if (colSel) colSel.value = state.gcms.column;
    var volEl = byId("gcms-volume");
    if (volEl) {
      volEl.value = state.gcms.volume;
      byId("gcms-volume-out").textContent = fmt(state.gcms.volume);
    }
  }

  function loadDemoProfile(id) {
    var examples = (G && G.examples) || [];
    var hit = null;
    examples.forEach(function (e) { if (e.id === id) hit = e; });
    if (!hit) return;
    var ta = byId("gcms-text");
    if (ta) ta.value = hit.text;
    state.gcms.label = hit.label;
    gcmsRun();
  }

  /* ================================================================== init */
  function init() {
    try { if (localStorage.getItem(LANG_KEY) === "en") state.lang = "en"; } catch (e) { /* private mode */ }
    applyStaticLanguage();
    $$(".lang-opt").forEach(function (b) {
      b.addEventListener("click", function () { setLang(b.getAttribute("data-lang")); });
    });
    $$("[data-version]").forEach(function (el) { el.textContent = D.meta.version; });
    $$("[data-count]").forEach(function (el) {
      var k = el.getAttribute("data-count");
      if (k === "molecules") el.textContent = D.meta.stats.molecules.molecules;
      if (k === "atlas") el.textContent = D.meta.stats.atlas.entries;
      if (k === "indicators") el.textContent = (D.provenance && D.provenance.indicators) ? D.provenance.indicators.length : 0;
    });

    if (!restoreStudio()) {
      var first = ACCORD["forest-breath"] || D.accords[0];
      state.studio.items = accordItems(first).map(function (it) { return { id: it.id, share: it.share }; });
      state.studio.product = first.product_hint;
      state.studio.source = first.name_ko;
    }

    $$(".nav-btn").forEach(function (b) {
      b.addEventListener("click", function () { setTab(b.getAttribute("data-tab")); });
    });
    on(byId("id-run"), "click", function () {
      renderIdResults();
      var el = byId("id-results");
      if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
    });
    on(byId("id-reset"), "click", function () {
      state.id = { mood: null, season: null, space: null, style: null };
      renderIdControls(); renderIdResults();
    });

    renderStudioProducts();
    on(byId("studio-product"), "change", function (e) {
      state.studio.product = e.target.value;
      state.studio.load = null;
      renderStudio(); saveStudio();
    });
    on(byId("studio-volume"), "input", function (e) {
      state.studio.volume = Number(e.target.value);
      byId("studio-volume-out").textContent = fmt(state.studio.volume);
      renderStudioResults(); saveStudio();
    });
    on(byId("studio-load"), "input", function (e) {
      state.studio.load = Number(e.target.value);
      byId("studio-load-out").textContent = fmt(state.studio.load);
      var pt = PRODUCT[state.studio.product];
      var sum = state.studio.items.reduce(function (s, it) { return s + Number(it.share); }, 0);
      byId("studio-load-note").textContent = "권장 " + fmt(pt.load_min) + "–" + fmt(pt.load_max) + "% · 배합 합계 " + fmt(sum) + "%";
      renderStudioResults(); saveStudio();
    });
    on(byId("studio-add"), "click", function () {
      var sel = byId("studio-add-select");
      if (!sel.value) return;
      state.studio.items.push({ id: sel.value, share: 10 });
      state.studio.source = state.studio.source ? state.studio.source + " (편집)" : "직접 배합";
      renderStudioItems(); renderStudioAddOptions(); renderStudioResults(); saveStudio();
    });
    on(byId("studio-balance"), "click", function () {
      var sum = state.studio.items.reduce(function (s, it) { return s + Number(it.share); }, 0);
      if (!sum) return;
      state.studio.items = state.studio.items.map(function (it) {
        return { id: it.id, share: Math.round(it.share / sum * 1000) / 10 };
      });
      renderStudioItems(); renderStudioResults(); saveStudio();
    });
    on(byId("studio-clear"), "click", function () {
      state.studio.items = []; state.studio.source = "";
      renderStudioItems(); renderStudioAddOptions(); renderStudioResults(); saveStudio();
    });
    on(byId("studio-md"), "click", function () {
      var f = formulate(); if (!f) return;
      download("olfactra-report-" + f.pt.id + "-" + fmt(f.vol) + "ml.md", studioMarkdown(f), "text/markdown;charset=utf-8");
    });
    on(byId("compare-md"), "click", function () { downloadCompare("md"); });
    on(byId("compare-json"), "click", function () { downloadCompare("json"); });
    on(byId("studio-csv"), "click", function () {
      var f = formulate(); if (!f) return;
      download("olfactra-recipe-" + f.pt.id + "-" + fmt(f.vol) + "ml.csv", studioCsv(f), "text/csv;charset=utf-8");
    });
    on(byId("studio-json"), "click", function () {
      var f = formulate(); if (!f) return;
      download("olfactra-recipe-" + f.pt.id + "-" + fmt(f.vol) + "ml.json", studioJson(f), "application/json");
    });
    on(byId("studio-copy"), "click", function () {
      var f = formulate(); if (f) copyRecipe(f);
    });
    on(byId("sweep-svg-dl"), "click", downloadSweepSvg);
    on(byId("sweep-png-dl"), "click", downloadSweepPng);

    renderGcmsControls();
    on(byId("gcms-column"), "change", function (e) {
      state.gcms.column = e.target.value === "wax" ? "wax" : "db5";
      if (state.gcms.result) gcmsRun();
    });
    on(byId("gcms-demo"), "change", function (e) { state.gcms.demo = e.target.value; });
    on(byId("gcms-load-demo"), "click", function () {
      var first = (G && G.examples && G.examples[0]) ? G.examples[0].id : null;
      loadDemoProfile(state.gcms.demo || first);
    });
    on(byId("gcms-clear"), "click", function () {
      var ta = byId("gcms-text"); if (ta) ta.value = "";
      var fi = byId("gcms-file"); if (fi) fi.value = "";
      state.gcms.result = null; state.gcms.label = "";
      var summary = byId("gcms-summary"); if (summary) summary.innerHTML = "";
      gcmsRender();
    });
    on(byId("gcms-file"), "change", function (e) {
      var file = e.target.files && e.target.files[0];
      if (!file) return;
      var reader = new FileReader();
      reader.onload = function () {
        var ta = byId("gcms-text");
        if (ta) ta.value = String(reader.result || "");
        state.gcms.label = file.name.replace(/\.[^.]+$/, "");
        gcmsRun();
      };
      reader.readAsText(file, "utf-8");
    });
    on(byId("gcms-product"), "change", function (e) {
      state.gcms.product = e.target.value;
      state.gcms.load = null;
      var pt = PRODUCT[state.gcms.product];
      var loadEl = byId("gcms-load");
      if (loadEl) { loadEl.value = pt.load_default; byId("gcms-load-out").textContent = fmt(pt.load_default); }
      if (state.gcms.result) gcmsRun();
    });
    on(byId("gcms-load"), "input", function (e) {
      state.gcms.load = Number(e.target.value);
      byId("gcms-load-out").textContent = fmt(state.gcms.load);
      if (state.gcms.result) gcmsRun();
    });
    on(byId("gcms-volume"), "input", function (e) {
      state.gcms.volume = Number(e.target.value);
      byId("gcms-volume-out").textContent = fmt(state.gcms.volume);
      if (state.gcms.result) gcmsRun();
    });
    on(byId("gcms-run"), "click", function () {
      gcmsRun();
      var el = byId("gcms-summary");
      if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
    });
    on(byId("gcms-to-studio"), "click", gcmsToStudio);
    on(byId("gcms-md"), "click", gcmsMarkdown);
    on(byId("gcms-json"), "click", gcmsJson);

    on(byId("atlas-search"), "input", function (e) {
      state.atlas.q = e.target.value;
      renderAtlasGrid(); renderAtlasTimeline();
    });

    renderCompareControls();
    renderPresets();
    renderSavedAccords();
    renderVersions();
    on(byId("studio-save-accord"), "click", saveNamedAccord);
    on(byId("studio-load-accord"), "click", loadNamedAccord);
    on(byId("studio-delete-accord"), "click", deleteNamedAccord);
    on(byId("studio-accord-name"), "keydown", function (e) {
      if (e.key === "Enter") { e.preventDefault(); saveNamedAccord(); }
    });
    on(byId("version-accord"), "change", function (e) {
      VERSIONS.accordId = e.target.value || null;
      VERSIONS.diff = null;
      VERSIONS.message = "";
      renderVersions();
    });
    on(byId("studio-history-export"), "click", exportHistoryBundle);
    on(byId("studio-history-import-btn"), "click", function () {
      var fi = byId("studio-history-import");
      if (fi) fi.click();
    });
    on(byId("studio-history-import"), "change", function (e) {
      var file = e.target.files && e.target.files[0];
      if (!file) return;
      var reader = new FileReader();
      reader.onload = function () {
        try {
          importHistoryBundle(JSON.parse(String(reader.result || "")));
        } catch (err) {
          VERSIONS.message = T("불러오지 못했습니다: ", "Import failed: ") + String(err && err.message ? err.message : err);
          renderVersions();
        }
      };
      reader.readAsText(file, "utf-8");
      e.target.value = "";
    });
    renderIdControls();
    renderIdResults();
    renderStudio();
    gcmsRender();
    renderMethod();
    renderAtlasCats();
    renderAtlasGrid();
    renderAtlasTimeline();
    renderLegend();
    renderMoleculeDetail();
    bindMap();
    bindMatrix();

    if (window.OLFACTRA3D) {
      window.OLFACTRA3D.init();
      window.OLFACTRA3D.select(state.mol.selected);
      window.OLFACTRA3D.onSelect(function (mid) {
        state.mol.selected = mid;
        state.mol.cell = null;
        renderMoleculeDetail();
        drawMoleculeViews();
      });
    }

    var hash = (location.hash || "").replace("#", "");
    setTab(["id", "studio", "gcms", "atlas", "molecule", "method"].indexOf(hash) >= 0 ? hash : "id", false);

    var resizeTimer = null;
    window.addEventListener("resize", function () {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(drawMoleculeViews, 140);
    });
  }

  // small public surface for the headless smoke test (tests/web_smoke.py) and for
  // anyone scripting the workbench from the console; the page itself never needs it
  window.OLFACTRA = {
    version: (D.meta && D.meta.version) || "",
    schemaVersion: (D.meta && D.meta.schema_version) || "",
    state: state,
    gcmsParse: gcmsParse,
    gcmsMatch: gcmsMatch,
    gcmsAnalyze: gcmsAnalyze,
    gcmsRun: gcmsRun,
    gcmsRender: gcmsRender,
    gcmsToStudio: gcmsToStudio,
    gcmsJson: gcmsJson,
    gcmsMarkdown: gcmsMarkdown,
    loadDemoProfile: loadDemoProfile,
    balanceDiagnosis: balanceDiagnosis,
    buildFormula: buildFormula,
    propProfile: propProfile,
    renderBalance: renderBalance,
    evaluateScenarios: evaluateScenarios,
    renderScenarios: renderScenarios,
    riVerify: riVerify,
    riCandidates: riCandidates,
    loadPreset: loadPreset,
    savedAccords: savedAccords,
    // v0.5.0 — accord versions & language
    loadHistories: loadHistories,
    writeHistories: writeHistories,
    computeSnapshot: computeSnapshot,
    diffSnapshots: diffSnapshots,
    saveNamedAccord: saveNamedAccord,
    renderVersions: renderVersions,
    restoreVersion: restoreVersion,
    onVersionAction: onVersionAction,
    exportHistoryBundle: exportHistoryBundle,
    importHistoryBundle: importHistoryBundle,
    // v0.6.0 — load sweep & material sensitivity
    loadSweep: loadSweep,
    materialSensitivity: materialSensitivity,
    sweepSvg: sweepSvg,
    renderSweep: renderSweep,
    downloadSweepSvg: downloadSweepSvg,
    studioJson: studioJson,
    studioMarkdown: studioMarkdown,
    formulate: formulate,
    setLang: setLang,
    applyStaticLanguage: applyStaticLanguage
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
