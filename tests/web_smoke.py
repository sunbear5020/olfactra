"""Headless functional check of web/app.js (QuickJS + a tiny DOM stub).

Runs the real workbench script against the generated `data.js`, then exercises the
GC-MS tab and the note-balance diagnosis and compares the numbers with the Python
engine. This is a test harness, not part of the site.

    python tests/web_smoke.py
"""

from __future__ import annotations

import json
import pathlib
import sys

try:
    import quickjs
except ImportError:  # pragma: no cover - the environment without QuickJS
    print("quickjs not installed — skipping the web smoke test")
    raise SystemExit(0)

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

from olfactra_core import gcms, studio  # noqa: E402

DATA_JS = (ROOT / "web" / "data.js").read_text(encoding="utf-8")
APP_JS = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
HINOKI = (ROOT / "examples" / "gcms_hinoki.csv").read_text(encoding="utf-8")
LAVENDER = (ROOT / "examples" / "gcms_lavender.csv").read_text(encoding="utf-8")
WAX = (ROOT / "examples" / "gcms_lavender_wax.csv").read_text(encoding="utf-8")
#: a table with a *bare* RI column — its numbers follow the column selector
BARE_RI = "Compound,CAS,RI,Area %\nLinalool,78-70-6,1099,60\nCedrol,77-53-2,1600,40\n"
#: one row with an explicit DB-5 header, to check that the header pins the column
HINOKI_HEAD_ONE = "Compound,CAS,RI (DB-5),Area %\nalpha-Pinene,80-56-8,936,100\n"
ODD = "Compound;CAS;Area (%)\n\"1,8-Cineole\";470-82-6;12,5\nalpha-Pinene;80-56-8;50.5\nElemol;639-99-6;37\n"

DOM_STUB = r"""
class FakeCtx {
  setTransform() {} clearRect() {} beginPath() {} moveTo() {} lineTo() {}
  stroke() {} fill() {} arc() {} fillRect() {} fillText() {} setLineDash() {}
  measureText() { return { width: 10 }; } save() {} restore() {} translate() {}
  rotate() {} scale() {} closePath() {} quadraticCurveTo() {} bezierCurveTo() {}
  createLinearGradient() { return { addColorStop() {} }; }
}
class FakeEl {
  constructor(id) {
    this.id = id; this.innerHTML = ''; this.textContent = ''; this.className = '';
    this.disabled = false; this.value = ''; this.files = null; this.dataset = {};
    this.classList = { add() {}, remove() {}, toggle() {}, contains() { return false; } };
    this.children = []; this.style = {}; this.hidden = false; this.checked = false;
    this.clientWidth = 640; this.clientHeight = 240; this.width = 640; this.height = 240;
    this.scrollTop = 0; this.scrollHeight = 0;
  }
  addEventListener() {}  removeEventListener() {}  querySelector() { return new FakeEl('child'); }
  querySelectorAll() { return []; }  appendChild() {}  removeChild() {}  remove() {}
  click() {}  getContext() { return new FakeCtx(); }  focus() {}  setAttribute() {}
  getAttribute() { return null; }  insertAdjacentHTML() {}  scrollIntoView() {}
  getBoundingClientRect() { return { left: 0, top: 0, width: 640, height: 240 }; }
}
const ELEMENTS = {};
globalThis.document = {
  readyState: 'complete',
  getElementById(id) { if (!ELEMENTS[id]) ELEMENTS[id] = new FakeEl(id); return ELEMENTS[id]; },
  querySelector(sel) { return ELEMENTS['__' + sel] || (ELEMENTS['__' + sel] = new FakeEl(sel)); },
  querySelectorAll() { return []; },
  createElement() { return new FakeEl('created'); },
  addEventListener() {},
  body: new FakeEl('body'),
  documentElement: new FakeEl('html'),
};
globalThis.window = globalThis;
globalThis.devicePixelRatio = 1;
globalThis.console = { log() {}, warn() {}, error() {} };
globalThis.addEventListener = function () {};
globalThis.scrollTo = function () {};
globalThis.open = function () {};
globalThis.URL = { createObjectURL() { return 'blob:x'; }, revokeObjectURL() {} };
globalThis.Blob = function (parts, options) { this.parts = parts; this.options = options; };
const __STORE = {};
globalThis.__resetStorage = function () { Object.keys(__STORE).forEach(function (k) { delete __STORE[k]; }); };
globalThis.localStorage = {
  getItem(k) { return Object.prototype.hasOwnProperty.call(__STORE, k) ? __STORE[k] : null; },
  setItem(k, v) { __STORE[k] = String(v); }, removeItem(k) { delete __STORE[k]; }
};
globalThis.location = { hash: '', href: 'https://example.test/' };
globalThis.history = { replaceState() {} };
globalThis.requestAnimationFrame = function (fn) { try { fn(); } catch (e) {} return 1; };
globalThis.setTimeout = function () { return 1; };
globalThis.clearTimeout = function () {};
globalThis.FileReader = function () { this.readAsText = function () {}; };
"""

CHECK = r"""
(() => {
  const O = window.OLFACTRA;
  const out = { version: O.version, schema: O.schemaVersion, hasGcms: !!(window.OLFACTRA_DATA.gcms),
                hasRetention: !!(window.OLFACTRA_DATA.retention) };

  // ---- parse the bundled hinoki demo through the same path the UI uses
  O.loadDemoProfile('hinoki');
  const res = O.state.gcms.result;
  out.hinoki = {
    components: res.coverage.total, matched: res.coverage.matched,
    unmatched: res.coverage.unmatched, matchedArea: res.coverage.matchedArea,
    measured: res.coverage.measured, byMethod: res.coverage.byMethod,
    shares: res.shares, notes: res.composition.notes, volatility: res.composition.volatility,
    families: res.composition.families.slice(0, 3).map(f => [f.id, f.relative]),
    status: res.formula.status, headroom: res.diagnosis.headroom,
    loadCeiling: res.diagnosis.load_ceiling, suggestions: res.diagnosis.suggestions.length,
    warnings: res.warnings.length, unmatchedNames: res.matches.filter(m => !m.id).map(m => m.component.name),
    riCounts: res.riSummary.counts, riChecked: res.riSummary.checked,
    riCandidatePeaks: res.riSummary.candidate_peaks,
    riCandidates: res.matches.filter(m => m.ri_candidates && m.ri_candidates.length)
      .map(m => [m.component.name, m.ri_candidates.map(c => c.id)]),
    riStatus: res.matches.filter(m => m.ri_check).map(m => [m.id, m.ri_check.ri_status, m.ri_check.ri_delta]),
  };

  // ---- a bare RI column follows the selector: same numbers, polar references
  const bare = O.gcmsParse(__BARE_RI__, 'db5');
  const bareDb5 = O.gcmsAnalyze(bare.components.map(c => Object.assign(O.gcmsMatch(c, 'db5'), { component: c })),
    bare, 'edp', 50, 20, 'db5');
  const bareWaxDs = O.gcmsParse(__BARE_RI__, 'wax');
  const bareWax = O.gcmsAnalyze(bareWaxDs.components.map(c => Object.assign(O.gcmsMatch(c, 'wax'), { component: c })),
    bareWaxDs, 'edp', 50, 20, 'wax');
  out.columnSwitch = {
    db5: { column: bareDb5.riSummary.column, counts: bareDb5.riSummary.counts,
           ref: bareDb5.matches[0].ri_check.ref_ri },
    wax: { column: bareWax.riSummary.column, counts: bareWax.riSummary.counts,
           ref: bareWax.matches[0].ri_check.ref_ri }
  };
  // an explicit "RI (DB-5)" header stays pinned even when the selector says wax
  const pinned = O.gcmsParse(__HINOKI_HEAD_ONE__, 'wax');
  out.pinned = { ri_col: pinned.components[0].ri_col };

  // ---- send the reconstructed blend to STUDIO
  O.gcmsToStudio();
  out.toStudio = { tab: O.state.tab, items: O.state.studio.items.length,
    product: O.state.studio.product, load: O.state.studio.load,
    sourceIsGcms: /^GC-MS/.test(O.state.studio.source),
    firstShare: O.state.studio.items[0] && O.state.studio.items[0].share };

  // ---- a semicolon table with a quoted comma name and a decimal comma
  const parsed = O.gcmsParse(__ODD__);
  const matches = parsed.components.map(c => O.gcmsMatch(c));
  out.odd = { basis: parsed.basis, names: parsed.components.map(c => c.name),
    values: parsed.components.map(c => c.value),
    matched: matches.map(m => m.id), methods: matches.map(m => m.method) };

  // ---- lavender via the CSV text (CAS matching, since that example has no CID)
  const lav = O.gcmsParse(__LAVENDER__);
  const lavRes = O.gcmsAnalyze(lav.components.map(c => Object.assign(O.gcmsMatch(c), { component: c })),
    lav, 'edp', 50, 20);
  out.lavender = { matchedArea: lavRes.coverage.matchedArea, byMethod: lavRes.coverage.byMethod,
    status: lavRes.formula.status, topNote: lavRes.composition.notes.top,
    riCounts: lavRes.riSummary.counts };

  // ---- the same lavender table read as a DB-Wax table: RI must now match the polar column
  const waxText = __WAX__;
  const waxDs = O.gcmsParse(waxText, 'wax');
  const waxRes = O.gcmsAnalyze(waxDs.components.map(c => Object.assign(O.gcmsMatch(c, 'wax'), { component: c })),
    waxDs, 'edp', 50, 20, 'wax');
  out.wax = { column: waxRes.riSummary.column, riCounts: waxRes.riSummary.counts,
    first: waxRes.matches.filter(m => m.ri_check).slice(0, 2).map(m => [m.id, m.ri_check.ref_ri, m.ri_check.ri_status]) };

  // ---- scenario comparison for a fixed accord
  const scen = O.evaluateScenarios([
    { id: 'eugenol', share: 2 }, { id: 'linalool', share: 40 },
    { id: 'cedrol', share: 28 }, { id: 'limonene', share: 30 }
  ]);
  out.scenarios = { count: scen.scenarios.length,
    rows: scen.scenarios.map(s => [s.id, s.status, s.max_load_pct, s.headroom_pct, s.outside_bands.length]),
    summary: scen.summary.summary_ko.length > 20,
    binding: scen.summary.binding_scenario };

  // ---- a preset loads into the blender
  O.loadPreset('preset-lavender-relax');
  out.preset = { items: O.state.studio.items.length, product: O.state.studio.product,
    source: O.state.studio.source, load: O.state.studio.load };

  // ---- RI verification thresholds around linalool (literature 1099 on DB-5)
  out.riThresholds = [
    O.riVerify('linalool', 1099, 'db5').ri_status,
    O.riVerify('linalool', 1075, 'db5').ri_status,
    O.riVerify('linalool', 1250, 'db5').ri_status,
    O.riVerify('citral', 1240, 'db5').ri_status,
  ];
  out.riCandidateIds = O.riCandidates(1549, 'db5').map(c => c.id);

  // ---- balance diagnosis on a fixed accord (top-heavy + over-ceiling eugenol)
  const f = O.buildFormula('edp', 50, 20, [
    { id: 'eugenol', share: 30 }, { id: 'linalool', share: 40 }, { id: 'cedrol', share: 30 }
  ]);
  const diag = O.balanceDiagnosis(f);
  out.balance = { note: diag.note_share_pct, flags: diag.flags.map(x => x.code),
    tight: diag.tight.map(t => [t.id, t.share, t.cap, t.status]),
    headroom: diag.headroom, loadCeiling: diag.load_ceiling,
    verified: diag.verified_status, suggestions: diag.suggestions.length };

  // ---- the JSON / Markdown downloads must build without throwing
  let jsonLen = 0, mdLen = 0, mdText = '';
  try {
    const realDownload = window.__dl = [];
    O.gcmsJson();
    jsonLen = 1;
    O.gcmsMarkdown();
    mdLen = 1;
  } catch (e) { out.downloadError = String(e); }
  out.downloads = { json: jsonLen, md: mdLen };

  // ---- the page rendered the GCMS panel content
  out.dom = { summary: document.getElementById('gcms-summary').innerHTML.length,
    table: document.querySelector('#gcms-table tbody').innerHTML.length,
    balance: document.getElementById('studio-balance-report').innerHTML.length,
    scenarios: document.getElementById('studio-scenarios').innerHTML.length,
    ri: document.getElementById('gcms-ri').innerHTML.length };
  // ---- v0.5.0: expanded literature RI table (10 forest constituents)
  out.riExpansion = {
    camphene: O.riVerify('camphene', 950, 'db5').ri_status,
    campheneWax: O.riVerify('camphene', 1069, 'wax').ri_status,
    borneol: O.riVerify('borneol', 1166, 'db5').ri_status,
    terpinolene: O.riVerify('terpinolene', 1087, 'db5').ri_status,
    gammaTerpinene: O.riVerify('gamma-terpinene', 1060, 'db5').ri_status,
    alphaCadinol: O.riVerify('alpha-cadinol', 1652, 'db5').ri_status,
    alphaMuurolol: O.riVerify('alpha-muurolol', 1643, 'db5').ri_status,
    refs: ['camphene', '3-carene', 'terpinolene', 'gamma-terpinene', 'alpha-thujene', 'borneol',
           'alpha-cadinol', 'alpha-muurolol', 'alpha-phellandrene', 'beta-phellandrene'].map(function (id) {
      const e = window.OLFACTRA_DATA.retention.entries[id];
      return [id, e ? e.db5 : null, e ? e.wax : null];
    })
  };
  out.expandedMatches = res.matches.filter(function (m) {
    return ['gamma-terpinene', 'alpha-cadinol', 'alpha-muurolol'].indexOf(m.id) >= 0;
  }).map(function (m) { return [m.id, m.ri_check ? m.ri_check.ri_status : null]; });

  // ---- v0.5.0: accord version history (v1, v2, diff, restore, duplicate, delete, bundle)
  const V1 = [{ id: 'alpha-pinene', share: 30 }, { id: 'limonene', share: 20 },
              { id: 'linalool', share: 30 }, { id: 'cedrol', share: 20 }];
  const V2 = [{ id: 'alpha-pinene', share: 20 }, { id: 'limonene', share: 10 },
              { id: 'linalool', share: 35 }, { id: 'cedrol', share: 25 }, { id: 'borneol', share: 10 }];
  O.state.studio.product = 'edp'; O.state.studio.volume = 50; O.state.studio.load = 20;
  O.state.studio.items = V1.map(x => ({ id: x.id, share: x.share }));
  document.getElementById('studio-accord-name').value = '숲 테스트';
  document.getElementById('studio-accord-memo').value = '초안';
  document.getElementById('studio-accord-tags').value = '편백, 시험';
  const snap1 = O.saveNamedAccord();
  O.state.studio.items = V2.map(x => ({ id: x.id, share: x.share }));
  document.getElementById('studio-accord-name').value = '숲 테스트';
  document.getElementById('studio-accord-memo').value = '보르네올 추가';
  const snap2 = O.saveNamedAccord();
  let hist = O.loadHistories();
  out.versionHistory = {
    accords: hist.length, name: hist[0].name, memo: hist[0].memo, tags: hist[0].tags,
    versions: hist[0].versions.length, v2memo: hist[0].versions[1].memo,
    snap1: { status: snap1.status, headroom: snap1.headroom_pct, maxLoad: snap1.max_load_pct,
             notes: snap1.note_share_pct, props: snap1.properties,
             scenarios: snap1.scenarios.map(s => [s.id, s.status, s.headroom_pct, s.max_load_pct]) },
    snap2: { status: snap2.status, headroom: snap2.headroom_pct, maxLoad: snap2.max_load_pct,
             notes: snap2.note_share_pct, props: snap2.properties,
             scenarios: snap2.scenarios.map(s => [s.id, s.status, s.headroom_pct, s.max_load_pct]) },
    domList: document.getElementById('version-list').innerHTML.length,
    domDiff: document.getElementById('version-diff').innerHTML.length
  };
  const dd = O.diffSnapshots(hist[0].versions[0], hist[0].versions[1]);
  out.versionDiff = {
    labels: dd.labels, changed: dd.changed,
    materials: dd.materials.changes.map(c => [c.id, c.change, c.delta]),
    added: dd.materials.added,
    notesDelta: dd.notes.delta_pp,
    scenarios: dd.scenarios.map(s => [s.id, s.headroom_delta_pp, s.max_load_delta, s.status_after]),
    safety: dd.safety, maxLoadDelta: dd.max_load_pct.delta, props: dd.properties,
    summaryLen: dd.summary_ko.length
  };
  const histId = hist[0].id;
  const restored = O.restoreVersion(histId, 1);
  out.restored = { version: restored.version, items: O.state.studio.items.map(i => [i.id, i.share]),
                   product: O.state.studio.product, load: O.state.studio.load };
  O.onVersionAction('duplicate', 2, histId);
  hist = O.loadHistories();
  out.duplicated = { accords: hist.length, names: hist.map(h => h.name), versions: hist[0].versions.length };
  const dupId = hist[0].id;
  O.onVersionAction('delete', 1, dupId);
  hist = O.loadHistories();
  out.afterDeleteDup = { accords: hist.length };
  O.onVersionAction('delete', 1, histId);
  hist = O.loadHistories();
  out.afterDeleteV1 = { versions: hist[0].versions.length, newV1Status: hist[0].versions[0].status,
                        newV1HasBorneol: !!hist[0].versions[0].materials.borneol };
  const bundle = O.exportHistoryBundle();
  globalThis.__resetStorage();
  const imp1 = O.importHistoryBundle(bundle);
  const imp2 = O.importHistoryBundle(bundle);
  const hAfter = O.loadHistories();
  out.bundle = { kind: bundle.kind, schema: bundle.schema_version, accordsInBundle: bundle.accords.length,
                 imported: imp1, again: imp2, accordsAfter: hAfter.length,
                 versionsAfter: hAfter[0] ? hAfter[0].versions.length : 0 };

  // ---- v0.6.0: load sweep & one-material sensitivity (mirror of olfactra_core.sensitivity)
  O.state.studio.product = 'edp'; O.state.studio.volume = 50; O.state.studio.load = 15;
  O.state.studio.items = [{ id: 'alpha-pinene', share: 30 }, { id: 'limonene', share: 20 },
                          { id: 'linalool', share: 30 }, { id: 'cedrol', share: 20 }];
  const sweep = O.loadSweep(O.state.studio.items);
  const sens = O.materialSensitivity(O.state.studio.items, 'skin_edp', 15.0, 1.0);
  out.sweep = {
    schema: sweep.schema_version, loads: sweep.loads,
    binding: sweep.summary.binding_scenario,
    summaryKo: sweep.summary.summary_ko.length > 30,
    scenarios: sweep.scenarios.map(s => ({
      id: s.id, max_load_pct: s.max_load_pct, tp: s.transition_points,
      bottleneck: s.bottleneck_molecule,
      points: s.points.map(p => [p.load_pct, p.status, p.max_cap_ratio, p.headroom_pct,
        p.bottleneck_molecule, p.within_recommended_load])
    }))
  };
  out.sens = {
    schema: sens.schema_version, scenario: sens.scenario, load_pct: sens.load_pct, delta_pct: sens.delta_pct,
    base: { status: sens.base.status, mcr: sens.base.max_cap_ratio, head: sens.base.headroom_pct,
            notes: sens.base.note_share_pct, mw: sens.base.mean_mw, logp: sens.base.mean_logp,
            tpsa: sens.base.mean_tpsa, vol: sens.base.mean_volatility,
            bottleneck: sens.base.bottleneck_molecule },
    rows: sens.rows.map(r => ({ id: r.id, share: r.share_pct,
      plus: r.plus ? { mcr: r.plus.max_cap_ratio, d: r.plus.delta } : null,
      minus: r.minus ? { mcr: r.minus.max_cap_ratio, d: r.minus.delta } : null })),
    driver: sens.summary.driver_molecule
  };
  // a tiny-share material has no minus direction
  const sensTiny = O.materialSensitivity([{ id: 'linalool', share: 99.5 }, { id: 'limonene', share: 0.5 }], 'skin_edp', 15, 1);
  out.sensTiny = { limoneneMinus: sensTiny.rows.filter(r => r.id === 'limonene')[0].minus };
  O.renderSweep(O.buildFormula('edp', 50, 15, O.state.studio.items));
  out.sweepDom = {
    svgLen: O.sweepSvg(sweep, 'ko').length,
    hasPolyline: O.sweepSvg(sweep, 'ko').indexOf('polyline') > 0,
    hasSvg: O.sweepSvg(sweep, 'ko').indexOf('<svg') === 0,
    chart: document.getElementById('sweep-chart').innerHTML.length,
    transitions: document.getElementById('sweep-transitions').innerHTML.length,
    sensTable: document.getElementById('sensitivity-table').innerHTML.length,
    boundary: document.getElementById('sweep-boundary').textContent.length
  };
  out.methodCount = (document.getElementById('method-list').innerHTML.match(/class="method-item/g) || []).length;
  out.kindCounts = (window.OLFACTRA_DATA.provenance && window.OLFACTRA_DATA.provenance.counts) || {};
  const sj = JSON.parse(O.studioJson(O.formulate()));
  out.studioJson = { schema: sj.schema_version, hasSens: !!(sj.sensitivity && sj.sensitivity.load_sweep && sj.sensitivity.material),
                     sweepScenarios: sj.sensitivity.load_sweep.scenarios.length,
                     sensRows: sj.sensitivity.material.rows.length,
                     mdHasSection: O.studioMarkdown(O.formulate()).indexOf('## 6. 부향률 스윕 · 원료 민감도') > 0 };

  // ---- v0.5.0: KR ↔ EN language toggle
  O.setLang('en');
  out.en = { lang: O.state.lang, htmlLang: document.documentElement.lang,
             summary: document.getElementById('studio-summary').innerHTML.slice(0, 500),
             versions: document.getElementById('version-list').innerHTML.slice(0, 700),
             gcmsSummary: document.getElementById('gcms-summary').innerHTML.slice(0, 500),
             riStatusEn: O.riVerify('linalool', 1099, 'db5').ri_status_en,
             boundary: document.getElementById('version-boundary').textContent.slice(0, 80),
             sweepBoundary: document.getElementById('sweep-boundary').textContent.slice(0, 160),
             sweepTable: document.getElementById('sweep-transitions').innerHTML.slice(0, 400),
             sensHead: document.getElementById('sensitivity-table').innerHTML.slice(0, 300) };
  O.setLang('ko');
  out.ko = { lang: O.state.lang, htmlLang: document.documentElement.lang,
             summary: document.getElementById('studio-summary').innerHTML.slice(0, 300),
             versions: document.getElementById('version-list').innerHTML.includes('복원') };

  return JSON.stringify(out);
})()
"""


def main() -> int:
    ctx = quickjs.Context()
    ctx.eval(DOM_STUB)
    ctx.eval(DATA_JS)
    ctx.eval(APP_JS)
    ctx.set("__ODD__", ODD)
    ctx.set("__LAVENDER__", LAVENDER)
    ctx.set("__WAX__", WAX)
    ctx.set("__BARE_RI__", BARE_RI)
    ctx.set("__HINOKI_HEAD_ONE__", HINOKI_HEAD_ONE)
    result = json.loads(ctx.eval(CHECK))

    pages = {
        "hinoki": gcms.analyze(ROOT / "examples/gcms_hinoki.csv", product_type="reed_diffuser",
                               volume_ml=100, load_pct=20),
        "lavender": gcms.analyze(ROOT / "examples/gcms_lavender.csv", product_type="edp",
                                 volume_ml=50, load_pct=20),
        "wax": gcms.analyze(ROOT / "examples/gcms_lavender_wax.csv", product_type="edp",
                            volume_ml=50, load_pct=20, column="wax"),
    }
    py_balance = studio.balance_diagnosis(
        studio.formulate("edp", 50, 20, {"eugenol": 30, "linalool": 40, "cedrol": 30}))
    py_scen = studio.evaluate_scenarios(
        {"eugenol": 2, "linalool": 40, "cedrol": 28, "limonene": 30})

    failures: list[str] = []

    def check(label: str, condition: bool, detail: str = "") -> None:
        if not condition:
            failures.append(f"{label}{(': ' + detail) if detail else ''}")

    check("version 0.6.0", result["version"] == "0.6.0" and result["schema"] == "0.6.0",
          f"{result['version']}/{result['schema']}")
    check("retention table shipped", result["hasRetention"] is True)
    cs = result["columnSwitch"]
    check("bare RI on db5 verifies", cs["db5"]["counts"]["verified"] == 2, str(cs["db5"]))
    check("bare RI on wax uses polar refs", cs["wax"]["ref"] == 1543.3, str(cs["wax"]))
    check("bare RI on wax mismatches db5 numbers",
          cs["wax"]["counts"]["mismatch"] == 2 and cs["wax"]["counts"]["verified"] == 0, str(cs["wax"]))
    check("explicit RI (DB-5) header stays pinned", result["pinned"]["ri_col"] == "db5", str(result["pinned"]))

    h = result["hinoki"]
    ph = pages["hinoki"]
    check("gcms demo loaded", h["components"] == 19, str(h["components"]))
    check("matched count", h["matched"] == ph.coverage["components_matched"], str(h["matched"]))
    check("unmatched count", h["unmatched"] == ph.coverage["components_unmatched"], str(h["unmatched"]))
    check("matched area par with python",
          abs(h["matchedArea"] - ph.coverage["matched_area_pct"]) <= 0.15,
          f"{h['matchedArea']} vs {ph.coverage['matched_area_pct']}")
    check("unmatched names", set(h["unmatchedNames"]) == {m.component.name for m in ph.unmatched()},
          str(h["unmatchedNames"]))
    for mid, share in ph.shares.items():
        check(f"share {mid}", abs(h["shares"].get(mid, 0) - share) <= 0.01,
              f"{h['shares'].get(mid)} vs {share}")
    for note, value in ph.composition["note_share_pct"].items():
        check(f"note {note}", abs(h["notes"][note] - value) <= 0.15, f"{h['notes'][note]} vs {value}")
    check("volatility", abs(h["volatility"] - ph.composition["mean_volatility"]) <= 0.002,
          f"{h['volatility']} vs {ph.composition['mean_volatility']}")
    check("family order", h["families"][0][0] == ph.composition["families"][0]["id"], str(h["families"][0]))
    check("status", h["status"] == ph.formula.status, f"{h['status']} vs {ph.formula.status}")
    check("headroom", abs(h["headroom"] - ph.diagnosis["headroom_pct"]) <= 0.2,
          f"{h['headroom']} vs {ph.diagnosis['headroom_pct']}")
    check("load ceiling", abs(h["loadCeiling"] - ph.diagnosis["load_ceiling_pct"]) <= 0.11,
          f"{h['loadCeiling']} vs {ph.diagnosis['load_ceiling_pct']}")
    check("ri counts par with python", h["riCounts"] == ph.ri_summary["counts"],
          f"{h['riCounts']} vs {ph.ri_summary['counts']}")
    check("ri checked count", h["riChecked"] == ph.ri_summary["checked"],
          f"{h['riChecked']} vs {ph.ri_summary['checked']}")
    py_cand = {m.component.name: [c["id"] for c in m.ri_candidates] for m in ph.ri_candidates()}
    check("ri candidate peaks", {k: v for k, v in h["riCandidates"]} == py_cand,
          f"{h['riCandidates']} vs {py_cand}")
    py_status = {m.molecule_id: (m.ri_check["ri_status"], m.ri_check["ri_delta"])
                 for m in ph.matches if m.ri_check}
    check("ri statuses", {x[0]: (x[1], x[2]) for x in h["riStatus"]} == py_status,
          f"{h['riStatus']} vs {py_status}")

    s = result["toStudio"]
    check("to studio switches tab", s["tab"] == "studio")
    check("to studio items", s["items"] == len(ph.shares), str(s["items"]))
    check("to studio product", s["product"] == "reed_diffuser", s["product"])
    check("to studio source", s["sourceIsGcms"] is True)

    odd = result["odd"]
    check("odd basis", odd["basis"] == "area_pct", odd["basis"])
    check("quoted name kept", odd["names"][0] == "1,8-Cineole", str(odd["names"]))
    check("decimal comma", abs(odd["values"][0] - 12.5) < 1e-9, str(odd["values"]))
    check("odd matches", odd["matched"] == ["eucalyptol", "alpha-pinene", None], str(odd["matched"]))
    check("odd methods", odd["methods"][:2] == ["cas", "cas"], str(odd["methods"]))

    lav = result["lavender"]
    pl = pages["lavender"]
    check("lavender area", abs(lav["matchedArea"] - pl.coverage["matched_area_pct"]) <= 0.15,
          f"{lav['matchedArea']} vs {pl.coverage['matched_area_pct']}")
    check("lavender cas matching", lav["byMethod"].get("cas") == pl.coverage["by_method"].get("cas"),
          str(lav["byMethod"]))
    check("lavender status", lav["status"] == pl.formula.status)
    check("lavender ri", lav["riCounts"] == pl.ri_summary["counts"],
          f"{lav['riCounts']} vs {pl.ri_summary['counts']}")

    wax = result["wax"]
    pw = pages["wax"]
    check("wax column", wax["column"] == "wax", wax["column"])
    check("wax ri counts", wax["riCounts"] == pw.ri_summary["counts"],
          f"{wax['riCounts']} vs {pw.ri_summary['counts']}")
    py_wax_first = [(m.molecule_id, m.ri_check["ref_ri"], m.ri_check["ri_status"])
                    for m in pw.matches if m.ri_check][:2]
    check("wax refs", [tuple(x) for x in wax["first"]] == py_wax_first,
          f"{wax['first']} vs {py_wax_first}")

    check("scenario count", result["scenarios"]["count"] == len(py_scen["scenarios"]),
          str(result["scenarios"]["count"]))
    py_rows = {s["id"]: (s["status"], s["max_load_pct"], s["headroom_pct"], len(s["outside_bands"]))
               for s in py_scen["scenarios"]}
    for row in result["scenarios"]["rows"]:
        sid, status, max_load, headroom, outside = row
        check(f"scenario {sid} status", status == py_rows[sid][0], f"{status} vs {py_rows[sid][0]}")
        check(f"scenario {sid} max load", abs(max_load - py_rows[sid][1]) <= 0.11,
              f"{max_load} vs {py_rows[sid][1]}")
        check(f"scenario {sid} headroom", abs(headroom - py_rows[sid][2]) <= 0.2,
              f"{headroom} vs {py_rows[sid][2]}")
        check(f"scenario {sid} outside bands", outside == py_rows[sid][3],
              f"{outside} vs {py_rows[sid][3]}")
    check("scenario summary", result["scenarios"]["summary"] is True)
    check("scenario binding", result["scenarios"]["binding"] == py_scen["summary"]["binding_scenario"],
          result["scenarios"]["binding"])

    preset = result["preset"]
    py_preset = next(p for p in studio.accord_presets() if p["id"] == "preset-lavender-relax")
    check("preset items", preset["items"] == len(py_preset["materials"]), str(preset["items"]))
    check("preset product", preset["product"] == py_preset["product_hint"], preset["product"])
    check("preset load", preset["load"] == py_preset["load_pct"], str(preset["load"]))

    check("ri thresholds", result["riThresholds"] == ["verified", "caution", "mismatch", "no_ref"],
          str(result["riThresholds"]))
    from olfactra_core import retention
    check("ri candidates par with python",
          result["riCandidateIds"] == [c["id"] for c in retention.candidates(1549, "db5")],
          str(result["riCandidateIds"]))

    b = result["balance"]
    check("balance note", abs(b["note"]["top"] - py_balance["note_share_pct"]["top"]) <= 0.2,
          f"{b['note']} vs {py_balance['note_share_pct']}")
    check("balance flags", set(b["flags"]) == {f["code"] for f in py_balance["flags"]},
          f"{b['flags']} vs {[f['code'] for f in py_balance['flags']]}")
    py_tight = {t["id"]: t for t in py_balance["tight_materials"]}
    for row in b["tight"]:
        mid, share, cap, status = row
        check(f"tight {mid} status", mid in py_tight and status == py_tight[mid]["status"], str(row))
        if mid in py_tight:
            check(f"tight {mid} cap", abs(cap - py_tight[mid]["max_share_pct"]) <= 0.11,
                  f"{cap} vs {py_tight[mid]['max_share_pct']}")
    check("balance headroom", abs(b["headroom"] - py_balance["headroom_pct"]) <= 0.2, str(b["headroom"]))
    check("balance load ceiling", abs(b["loadCeiling"] - py_balance["load_ceiling_pct"]) <= 0.11,
          f"{b['loadCeiling']} vs {py_balance['load_ceiling_pct']}")
    check("balance verified", b["verified"] == py_balance["verified_status_after_suggestions"],
          f"{b['verified']} vs {py_balance['verified_status_after_suggestions']}")

    check("no download error", "downloadError" not in result, result.get("downloadError", ""))
    d = result["dom"]
    check("summary rendered", d["summary"] > 50, str(d["summary"]))
    check("table rendered", d["table"] > 200, str(d["table"]))
    check("balance rendered", d["balance"] > 50, str(d["balance"]))
    check("scenarios rendered", d["scenarios"] > 50, str(d["scenarios"]))
    check("ri panel rendered", d["ri"] > 50, str(d["ri"]))

    # ------------------------------------------------ v0.5.0 assertions
    from olfactra_core import versions as versions_mod
    from olfactra_core import molecule as mol_lib

    exp = result["riExpansion"]
    for key in ("camphene", "campheneWax", "borneol", "terpinolene", "gammaTerpinene",
                "alphaCadinol", "alphaMuurolol"):
        check(f"ri expansion {key}", exp[key] == "verified", str(exp[key]))
    expected_refs = {
        "camphene": (950.3, 1068.5), "3-carene": (1011.3, 1146.8), "terpinolene": (1086.9, 1282.4),
        "gamma-terpinene": (1059.7, 1245.0), "alpha-thujene": (927.8, 1026.6), "borneol": (1166.2, 1699.6),
        "alpha-cadinol": (1651.9, 2227.3), "alpha-muurolol": (1642.9, 2183.1),
        "alpha-phellandrene": (1004.1, 1167.7), "beta-phellandrene": (1030.0, 1209.3),
    }
    for row in exp["refs"]:
        check(f"ri ref {row[0]}", (row[1], row[2]) == expected_refs[row[0]], str(row))
    check("expanded constituents matched", result["expandedMatches"] ==
          [["gamma-terpinene", "verified"], ["alpha-cadinol", "verified"], ["alpha-muurolol", "verified"]],
          str(result["expandedMatches"]))
    check("library now 53 molecules", len(mol_lib.MOLECULES) == 53)

    vh = result["versionHistory"]
    check("one accord saved with two versions", vh["accords"] == 1 and vh["versions"] == 2, str(vh["versions"]))
    check("accord keeps memo and tags", vh["memo"] == "보르네올 추가" and vh["tags"] == ["편백", "시험"],
          str((vh["memo"], vh["tags"])))
    check("version list rendered", vh["domList"] > 200, str(vh["domList"]))
    check("version diff card rendered", vh["domDiff"] > 200, str(vh["domDiff"]))

    acc_v1 = {"alpha-pinene": 30, "limonene": 20, "linalool": 30, "cedrol": 20}
    acc_v2 = {"alpha-pinene": 20, "limonene": 10, "linalool": 35, "cedrol": 25, "borneol": 10}
    py_s1 = versions_mod.make_snapshot(acc_v1, "edp", 50, 20, version=1)
    py_s2 = versions_mod.make_snapshot(acc_v2, "edp", 50, 20, version=2)
    for key in ("headroom", "maxLoad"):
        pykey = "headroom_pct" if key == "headroom" else "max_load_pct"
        check(f"snapshot v1 {key}", abs(vh["snap1"][key] - py_s1[pykey]) <= 0.11, f"{vh['snap1'][key]} vs {py_s1[pykey]}")
        check(f"snapshot v2 {key}", abs(vh["snap2"][key] - py_s2[pykey]) <= 0.11, f"{vh['snap2'][key]} vs {py_s2[pykey]}")
    check("snapshot v1 status", vh["snap1"]["status"] == py_s1["status"], vh["snap1"]["status"])
    check("snapshot v2 status", vh["snap2"]["status"] == py_s2["status"], vh["snap2"]["status"])
    for note in ("top", "middle", "base"):
        check(f"snapshot v1 note {note}", abs(vh["snap1"]["notes"][note] - py_s1["note_share_pct"][note]) <= 0.15,
              f"{vh['snap1']['notes'][note]} vs {py_s1['note_share_pct'][note]}")
        check(f"snapshot v2 note {note}", abs(vh["snap2"]["notes"][note] - py_s2["note_share_pct"][note]) <= 0.15,
              f"{vh['snap2']['notes'][note]} vs {py_s2['note_share_pct'][note]}")
    for key in ("mean_mw", "mean_logp", "mean_tpsa"):
        check(f"snapshot v2 {key}", abs(vh["snap2"]["props"][key] - py_s2["properties"][key]) <= 0.02,
              f"{vh['snap2']['props'][key]} vs {py_s2['properties'][key]}")
    for i, srow in enumerate(vh["snap1"]["scenarios"]):
        prow = py_s1["scenarios"][i]
        check(f"snapshot v1 scenario {prow['id']} status", srow[1] == prow["status"], str(srow))
        check(f"snapshot v1 scenario {prow['id']} headroom", abs(srow[2] - prow["headroom_pct"]) <= 0.2, str(srow))
        check(f"snapshot v1 scenario {prow['id']} max load", abs(srow[3] - prow["max_load_pct"]) <= 0.11, str(srow))

    py_d = versions_mod.diff_snapshots(py_s1, py_s2)
    vd = result["versionDiff"]
    check("diff labels", vd["labels"] == {"a": "v1", "b": "v2"}, str(vd["labels"]))
    check("diff changed", vd["changed"] is True)
    mat = {m[0]: (m[1], m[2]) for m in vd["materials"]}
    check("diff material limonene", mat.get("limonene") == ("changed", -10.0), str(mat.get("limonene")))
    check("diff material borneol added", mat.get("borneol") == ("added", 10.0) and vd["added"] == ["borneol"], str(mat.get("borneol")))
    py_mat = {c["id"]: (c["change"], c["delta"]) for c in py_d["materials"]["changes"]}
    check("diff materials par with python", mat == py_mat, f"{mat} vs {py_mat}")
    for note in ("top", "middle", "base"):
        check(f"diff note {note}", abs(vd["notesDelta"][note] - py_d["notes"]["delta_pp"][note]) <= 0.02,
              f"{vd['notesDelta'][note]} vs {py_d['notes']['delta_pp'][note]}")
    check("diff safety headroom delta", abs(vd["safety"]["headroom_delta_pp"] - py_d["safety"]["headroom_delta_pp"]) <= 0.11,
          f"{vd['safety']['headroom_delta_pp']} vs {py_d['safety']['headroom_delta_pp']}")
    check("diff max load delta", abs(vd["maxLoadDelta"] - py_d["max_load_pct"]["delta"]) <= 0.11,
          f"{vd['maxLoadDelta']} vs {py_d['max_load_pct']['delta']}")
    for i, srow in enumerate(vd["scenarios"]):
        prow = py_d["scenarios"][i]
        check(f"diff scenario {prow['id']} headroom delta", abs(srow[1] - prow["headroom_delta_pp"]) <= 0.11,
              f"{srow[1]} vs {prow['headroom_delta_pp']}")
        check(f"diff scenario {prow['id']} max load delta", abs(srow[2] - prow["max_load_delta"]) <= 0.11,
              f"{srow[2]} vs {prow['max_load_delta']}")
        check(f"diff scenario {prow['id']} status", srow[3] == prow["status_after"], str(srow))
    for key in ("mean_mw", "mean_logp", "mean_tpsa"):
        check(f"diff property {key}", abs(vd["props"][key]["delta"] - py_d["properties"][key]["delta"]) <= 0.03,
              f"{vd['props'][key]['delta']} vs {py_d['properties'][key]['delta']}")
    check("diff summary present", vd["summaryLen"] >= 1)

    rs = result["restored"]
    check("restore returns v1 items", rs["version"] == 1 and len(rs["items"]) == 4, str(rs))
    check("restore returns product/load", rs["product"] == "edp" and rs["load"] == 20, str(rs))
    dup = result["duplicated"]
    check("duplicate creates new accord", dup["accords"] == 2 and dup["versions"] == 1 and "복사본" in dup["names"][0],
          str(dup))
    check("delete duplicate accord", result["afterDeleteDup"]["accords"] == 1, str(result["afterDeleteDup"]))
    av = result["afterDeleteV1"]
    check("delete v1 renumbers v2 to v1", av["versions"] == 1 and av["newV1HasBorneol"] is True, str(av))

    bd = result["bundle"]
    check("bundle metadata", bd["kind"] == "olfactra-accord-history" and bd["schema"] == "0.6.0", str(bd))
    check("bundle import restores accord", bd["imported"]["accords"] == 1 and bd["accordsAfter"] == 1 and bd["versionsAfter"] == 1,
          str(bd))
    check("bundle import is idempotent", bd["again"] == {"accords": 0, "versions": 0}, str(bd["again"]))

    en = result["en"]
    check("EN lang set", en["lang"] == "en" and en["htmlLang"] == "en", str(en["lang"]))
    check("EN studio summary", "Total volume" in en["summary"] and "총 용량" not in en["summary"], en["summary"][:120])
    check("EN version actions", ("Restore" in en["versions"] or "Compare" in en["versions"]), en["versions"][:200])
    check("EN gcms summary", "Components" in en["gcmsSummary"], en["gcmsSummary"][:200])
    check("EN RI label", en["riStatusEn"] == "Verified", en["riStatusEn"])
    check("EN version boundary", "version diff is arithmetic" in en["boundary"], en["boundary"])
    ko = result["ko"]
    check("KO restored", ko["lang"] == "ko" and ko["htmlLang"] == "ko" and "총 용량" in ko["summary"], ko["summary"][:120])
    check("KO version actions", ko["versions"] is True)

    html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    check("i18n attributes in html", html.count("data-en=") >= 90 and "data-en-placeholder=" in html and "data-en-aria-label=" in html,
          str(html.count("data-en=")))
    check("language toggle in html", 'class="lang-opt' in html and 'data-lang="en"' in html)
    check("version card in html", 'id="studio-versions-card"' in html and 'id="version-diff"' in html)
    check("asset cache bumped", "app.js?v=25" in html and "styles.css?v=21" in html and "data.js?v=12" in html)

    # ------------------------------------------------ v0.6.0 assertions
    from olfactra_core import sensitivity as sens_mod
    from olfactra_core import provenance as prov_mod

    ACC = {"alpha-pinene": 30, "limonene": 20, "linalool": 30, "cedrol": 20}
    py_sweep = sens_mod.load_sweep(ACC)
    sw = result["sweep"]
    check("sweep schema 0.6.0", sw["schema"] == "0.6.0", sw["schema"])
    check("sweep loads par with python", sw["loads"] == py_sweep["loads"], str(sw["loads"]))
    check("sweep binding par with python", sw["binding"] == py_sweep["summary"]["binding_scenario"],
          f"{sw['binding']} vs {py_sweep['summary']['binding_scenario']}")
    check("sweep summary present", sw["summaryKo"] is True)
    check("sweep scenario count", len(sw["scenarios"]) == 3, str(len(sw["scenarios"])))
    for js_s, py_s in zip(sw["scenarios"], py_sweep["scenarios"]):
        sid = py_s["id"]
        check(f"sweep {sid} id", js_s["id"] == sid, js_s["id"])
        check(f"sweep {sid} max load", abs(js_s["max_load_pct"] - py_s["max_load_pct"]) <= 0.11,
              f"{js_s['max_load_pct']} vs {py_s['max_load_pct']}")
        check(f"sweep {sid} bottleneck", js_s["bottleneck"] == py_s["bottleneck_molecule"],
              f"{js_s['bottleneck']} vs {py_s['bottleneck_molecule']}")
        for key in ("ok_to_caution", "caution_to_over"):
            jv, pv = js_s["tp"][key], py_s["transition_points"][key]
            if pv is None:
                check(f"sweep {sid} {key} none", jv is None, str(jv))
            else:
                check(f"sweep {sid} {key}", jv is not None and abs(jv - pv) <= 0.02,
                      f"{jv} vs {pv}")
        check(f"sweep {sid} point count", len(js_s["points"]) == len(py_s["points"]))
        for jp, pp in zip(js_s["points"], py_s["points"]):
            tag = f"sweep {sid} @{pp['load_pct']:g}%"
            check(f"{tag} status", jp[1] == pp["status"], f"{jp[1]} vs {pp['status']}")
            check(f"{tag} max ratio", abs(jp[2] - pp["max_cap_ratio"]) <= 0.001,
                  f"{jp[2]} vs {pp['max_cap_ratio']}")
            check(f"{tag} headroom", abs(jp[3] - pp["headroom_pct"]) <= 0.11,
                  f"{jp[3]} vs {pp['headroom_pct']}")
            check(f"{tag} bottleneck", jp[4] == pp["bottleneck_molecule"],
                  f"{jp[4]} vs {pp['bottleneck_molecule']}")
            check(f"{tag} within load", jp[5] == pp["within_recommended_load"], str(jp[5]))

    py_sens = sens_mod.material_sensitivity(ACC)
    sn = result["sens"]
    check("sens schema 0.6.0", sn["schema"] == "0.6.0", sn["schema"])
    check("sens scenario alias", sn["scenario"] == py_sens["scenario"] == "skin_leave_on", sn["scenario"])
    check("sens load/delta", sn["load_pct"] == py_sens["load_pct"] and sn["delta_pct"] == py_sens["delta_pct"])
    pb = py_sens["base"]
    jb = sn["base"]
    check("sens base status", jb["status"] == pb["status"], f"{jb['status']} vs {pb['status']}")
    check("sens base max ratio", abs(jb["mcr"] - pb["max_cap_ratio"]) <= 0.001, f"{jb['mcr']} vs {pb['max_cap_ratio']}")
    check("sens base headroom", abs(jb["head"] - pb["headroom_pct"]) <= 0.11, f"{jb['head']} vs {pb['headroom_pct']}")
    for note in ("top", "middle", "base"):
        check(f"sens base note {note}", abs(jb["notes"][note] - pb["note_share_pct"][note]) <= 0.02,
              f"{jb['notes'][note]} vs {pb['note_share_pct'][note]}")
    for key, jkey, tol in (("mean_mw", "mw", 0.02), ("mean_logp", "logp", 0.02),
                           ("mean_tpsa", "tpsa", 0.02), ("mean_volatility", "vol", 0.0002)):
        check(f"sens base {key}", abs(jb[jkey] - pb[key]) <= tol, f"{jb[jkey]} vs {pb[key]}")
    check("sens base bottleneck", jb["bottleneck"] == pb["bottleneck_molecule"])
    check("sens row order", [r["id"] for r in sn["rows"]] == [r["id"] for r in py_sens["rows"]],
          str([r["id"] for r in sn["rows"]]))
    py_rows = {r["id"]: r for r in py_sens["rows"]}
    for row in sn["rows"]:
        py_row = py_rows[row["id"]]
        check(f"sens {row['id']} share", abs(row["share"] - py_row["share_pct"]) <= 0.02,
              f"{row['share']} vs {py_row['share_pct']}")
        for scope in ("plus", "minus"):
            jm, pm = row[scope], py_row[scope]
            if pm is None:
                check(f"sens {row['id']} {scope} none", jm is None, str(jm))
                continue
            if jm is None:
                check(f"sens {row['id']} {scope} present", False, "missing in JS")
                continue
            check(f"sens {row['id']} {scope} max ratio", abs(jm["mcr"] - pm["max_cap_ratio"]) <= 0.001,
                  f"{jm['mcr']} vs {pm['max_cap_ratio']}")
            jd, pd = jm["d"], pm["delta"]
            for key, tol in (("max_cap_ratio", 0.0015), ("headroom_pct", 0.11), ("mean_mw", 0.02),
                             ("mean_logp", 0.02), ("mean_tpsa", 0.02), ("mean_volatility", 0.0002)):
                check(f"sens {row['id']} {scope} d {key}", abs(jd[key] - pd[key]) <= tol,
                      f"{jd[key]} vs {pd[key]}")
            for note in ("top", "middle", "base"):
                check(f"sens {row['id']} {scope} d note {note}",
                      abs(jd["note_share_pct"][note] - pd["note_share_pct"][note]) <= 0.02,
                      f"{jd['note_share_pct'][note]} vs {pd['note_share_pct'][note]}")
            check(f"sens {row['id']} {scope} status", jd["status"] == pd["status"],
                  f"{jd['status']} vs {pd['status']}")
    check("sens driver", sn["driver"] == py_sens["summary"]["driver_molecule"],
          f"{sn['driver']} vs {py_sens['summary']['driver_molecule']}")
    check("sens tiny-share minus is none", result["sensTiny"]["limoneneMinus"] is None)

    sdom = result["sweepDom"]
    check("sweep svg built", sdom["svgLen"] > 2000 and sdom["hasSvg"] and sdom["hasPolyline"], str(sdom["svgLen"]))
    check("sweep chart rendered", sdom["chart"] > 2000, str(sdom["chart"]))
    check("sweep transitions rendered", sdom["transitions"] > 300, str(sdom["transitions"]))
    check("sensitivity table rendered", sdom["sensTable"] > 800, str(sdom["sensTable"]))
    check("sweep boundary rendered", sdom["boundary"] > 50, str(sdom["boundary"]))
    check("method list has 26 indicators", result["methodCount"] == 26, str(result["methodCount"]))
    check("provenance counts par with python", result["kindCounts"] == prov_mod.counts(),
          f"{result['kindCounts']} vs {prov_mod.counts()}")
    sj = result["studioJson"]
    check("studio JSON schema 0.6.0", sj["schema"] == "0.6.0", sj["schema"])
    check("studio JSON sensitivity block", sj["hasSens"] is True and sj["sweepScenarios"] == 3 and sj["sensRows"] == 4, str(sj))
    check("studio Markdown has the sensitivity section", sj["mdHasSection"] is True, str(sj))
    en = result["en"]
    check("EN sweep boundary", "heuristic" in en["sweepBoundary"] and "휴리스틱" not in en["sweepBoundary"],
          en["sweepBoundary"][:80])
    check("EN sweep table", "Route" in en["sweepTable"] and "노선" not in en["sweepTable"], en["sweepTable"][:120])
    check("EN sensitivity head", "Material sensitivity" in en["sensHead"] or "Δceiling usage" in en["sensHead"],
          en["sensHead"][:120])

    print(json.dumps(result, ensure_ascii=False, indent=1)[:4000])
    if failures:
        print("\nFAILURES:")
        for f in failures:
            print("  ✗", f)
        return 1
    print("\n✓ web smoke: all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
