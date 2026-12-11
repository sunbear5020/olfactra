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
globalThis.localStorage = { getItem() { return null; }, setItem() {}, removeItem() {} };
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

    check("version 0.4.0", result["version"] == "0.4.0" and result["schema"] == "0.4.0",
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
