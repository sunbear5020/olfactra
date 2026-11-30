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
  const out = { version: O.version, schema: O.schemaVersion, hasGcms: !!(window.OLFACTRA_DATA.gcms) };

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
  };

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
    status: lavRes.formula.status, topNote: lavRes.composition.notes.top };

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
    balance: document.getElementById('studio-balance-report').innerHTML.length };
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
    result = json.loads(ctx.eval(CHECK))

    pages = {
        "hinoki": gcms.analyze(ROOT / "examples/gcms_hinoki.csv", product_type="reed_diffuser",
                               volume_ml=100, load_pct=20),
        "lavender": gcms.analyze(ROOT / "examples/gcms_lavender.csv", product_type="edp",
                                 volume_ml=50, load_pct=20),
    }
    py_balance = studio.balance_diagnosis(
        studio.formulate("edp", 50, 20, {"eugenol": 30, "linalool": 40, "cedrol": 30}))

    failures: list[str] = []

    def check(label: str, condition: bool, detail: str = "") -> None:
        if not condition:
            failures.append(f"{label}{(': ' + detail) if detail else ''}")

    check("version 0.3.0", result["version"] == "0.3.0" and result["schema"] == "0.3.0",
          f"{result['version']}/{result['schema']}")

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
