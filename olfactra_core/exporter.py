"""OLFACTRA exporters — recipe output as CSV, JSON, Excel or Markdown.

Excel output is the one researchers actually send around, so it is written as a
small workbook with separate sheets: the formula itself, the safety check, the
note pyramid, a provenance sheet that states the licence and the limits of what
the numbers mean, a ``Methodology`` sheet that carries the indicator registry
from :mod:`olfactra_core.provenance`, (0.3.0) a ``Balance`` sheet with the
note-balance diagnosis and its recomputed suggestions, and (0.4.0) a
``Scenarios`` sheet that compares the same concentrate on skin leave-on, ambient
diffusing and a 1 % scent card.

JSON output is a versioned bundle: ``schema_version`` names the document shape
(currently ``"0.6.0"``) so a downstream script can tell which layout it is
reading, and the methodology travels with the numbers instead of being left in a
PDF nobody opens.

The Markdown report (``formula_to_markdown`` / ``export_markdown``) is the
human-readable counterpart: the weighing table, the safety verdict, the note
balance diagnosis, the property profile, the multi-scenario comparison and the
provenance appendix in one file that renders on GitHub, in Notion or in a lab
notebook.

The GC-MS side (``gcms_to_dict`` / ``gcms_to_json`` / ``gcms_report_markdown`` /
``gcms_to_xlsx`` / ``write_gcms``) carries an
:class:`olfactra_core.gcms.GcmsAnalysis` into the same versioned bundle and
Markdown shape — plus a ``RICheck`` sheet with ``ri_delta`` / ``ri_status`` per
matched peak and a ``RICandidates`` sheet for the peaks that stayed unidentified
— so a chromatogram table and a hand-built formula arrive in the lab notebook
looking the same.
"""
from __future__ import annotations

import csv
import io
import json
from datetime import date
from pathlib import Path
from typing import Iterable, Mapping

from . import __version__, atlas as atlas_lib, molecule as mol_lib, provenance, sensitivity, studio

#: document shape of the JSON bundle — bumped whenever a key changes meaning
SCHEMA_VERSION = "0.6.0"

RECIPE_COLUMNS = (
    "no", "material", "material_ko", "cas", "formula", "note", "share_of_concentrate_pct",
    "volume_ml", "mass_g", "finished_pct_ww", "cap_pct", "cap_ratio", "status",
    "allergen_label", "state",
)

PROVENANCE = {
    "project": "OLFACTRA",
    "schema_version": SCHEMA_VERSION,
    "version": __version__,
    "license": "MIT",
    "copyright": "Copyright (c) 2026 FEI · HEL Lab, Gyeongsang National University",
    "generated": date.today().isoformat(),
    "science_boundary": (
        "OLFACTRA proposes candidate formulas from public molecule and odour data. "
        "It does not predict how a blend will smell, and it does not replace GC-MS "
        "analysis, sensory evaluation, or a cosmetics safety assessment."
    ),
    "safety_boundary": (
        "Working ceilings are conservative internal limits assembled from public "
        "cosmetic/fragrance guidance. They are not IFRA certificates and not a "
        "regulatory opinion. Verify before any sale or distribution."
    ),
}


def _accord_of(formula: studio.Formula) -> dict[str, float]:
    """``{molecule_id: share_pct}`` of a formula (the shape the engine takes back)."""
    return {row.id: row.share_pct for row in formula.rows}


def recipe_rows(formula: studio.Formula) -> list[dict]:
    rows = []
    for i, row in enumerate(formula.rows, start=1):
        m = mol_lib.get(row.id)
        rows.append({
            "no": i,
            "material": row.name,
            "material_ko": row.name_ko,
            "cas": m.cas or "",
            "formula": m.formula,
            "note": mol_lib.NOTE_LABELS_KO[row.note],
            "share_of_concentrate_pct": round(row.share_pct, 2),
            "volume_ml": round(row.volume_ml, 3),
            "mass_g": round(row.mass_g, 3),
            "finished_pct_ww": round(row.finished_pct_ww, 4),
            "cap_pct": row.cap_pct,
            "cap_ratio": round(row.cap_ratio, 3),
            "status": row.status,
            "allergen_label": "Y" if row.allergen else "",
            "state": m.state,
        })
    return rows


def formula_to_dict(formula: studio.Formula, include_methodology: bool = True) -> dict:
    bundle = {
        "schema_version": SCHEMA_VERSION,
        "meta": PROVENANCE,
        "formula": {
            "product_type": formula.product_type.id,
            "product_type_ko": formula.product_type.name_ko,
            "volume_ml": formula.volume_ml,
            "load_pct": formula.load_pct,
            "total_mass_g": round(formula.total_mass_g, 3),
            "fragrance_mass_g": round(formula.fragrance_mass_g, 3),
            "fragrance_volume_ml": round(formula.fragrance_volume_ml, 3),
            "finished_load_pct_ww": round(formula.finished_load_pct_ww, 3),
            "status": formula.status,
        },
        "materials": [r.as_dict() for r in formula.rows],
        "carriers": formula.carrier_rows,
        "note_balance": {k: round(v, 3) for k, v in formula.note_balance.items()},
        "allergens": formula.allergens,
        "warnings": formula.warnings,
        "balance_diagnosis": studio.balance_diagnosis(formula),
        "scenarios": studio.evaluate_scenarios(_accord_of(formula)),
        "sensitivity": {
            "load_sweep": sensitivity.load_sweep(_accord_of(formula)),
            "material": sensitivity.material_sensitivity(_accord_of(formula)),
        },
    }
    if include_methodology:
        bundle["methodology"] = provenance.as_dict()
    return bundle


def formula_to_json(formula: studio.Formula, indent: int = 2,
                    include_methodology: bool = True) -> str:
    return json.dumps(
        formula_to_dict(formula, include_methodology=include_methodology),
        ensure_ascii=False, indent=indent,
    )


def formula_to_csv(formula: studio.Formula) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(RECIPE_COLUMNS), lineterminator="\n")
    writer.writeheader()
    for row in recipe_rows(formula):
        writer.writerow(row)
    buf.write("\n")
    meta = csv.writer(buf, lineterminator="\n")
    meta.writerow(["# product_type", formula.product_type.name_ko, formula.product_type.id])
    meta.writerow(["# volume_ml", formula.volume_ml])
    meta.writerow(["# load_pct", formula.load_pct])
    meta.writerow(["# finished_load_pct_ww", round(formula.finished_load_pct_ww, 3)])
    meta.writerow(["# total_mass_g", round(formula.total_mass_g, 3)])
    meta.writerow(["# status", formula.status])
    meta.writerow(["# license", PROVENANCE["license"], PROVENANCE["copyright"]])
    meta.writerow(["# warning", " ".join(formula.warnings)])
    return buf.getvalue()


def formula_to_xlsx(formula: studio.Formula, path: str | Path) -> Path:
    """Write a multi-sheet workbook. Requires pandas + openpyxl."""
    import pandas as pd

    diag = studio.balance_diagnosis(formula)
    scenarios = studio.evaluate_scenarios(_accord_of(formula))
    sweep = sensitivity.load_sweep(_accord_of(formula))
    sens = sensitivity.material_sensitivity(_accord_of(formula))
    sweep_rows: list[dict] = []
    for s in sweep["scenarios"]:
        tp = s["transition_points"]
        for p in s["points"]:
            sweep_rows.append({
                "scenario_id": s["id"], "scenario": s["label_ko"],
                "product_type": s["product_type_name_ko"], "load_pct": p["load_pct"],
                "finished_load_pct_ww": p["finished_load_pct_ww"], "status": p["status"],
                "max_cap_ratio": p["max_cap_ratio"], "headroom_pct": p["headroom_pct"],
                "bottleneck_material": p["bottleneck_material"],
                "within_recommended_load": p["within_recommended_load"],
                "ok_to_caution_load_pct": tp["ok_to_caution"],
                "caution_to_over_load_pct": tp["caution_to_over"],
                "max_load_pct": s["max_load_pct"],
            })
    sens_rows: list[dict] = [{
        "scope": "base", "material": "(base)", "material_ko": "(기준)", "note": "",
        "share_pct": None, "status": sens["base"]["status"],
        "max_cap_ratio": sens["base"]["max_cap_ratio"], "delta_max_cap_ratio": None,
        "headroom_pct": sens["base"]["headroom_pct"], "delta_headroom_pct": None,
        "note_top_pct": sens["base"]["note_share_pct"]["top"],
        "note_middle_pct": sens["base"]["note_share_pct"]["middle"],
        "note_base_pct": sens["base"]["note_share_pct"]["base"],
        "delta_note_top_pp": None, "delta_note_middle_pp": None, "delta_note_base_pp": None,
        "mean_mw": sens["base"]["mean_mw"], "delta_mean_mw": None,
        "mean_logp": sens["base"]["mean_logp"], "delta_mean_logp": None,
        "mean_tpsa": sens["base"]["mean_tpsa"], "delta_mean_tpsa": None,
        "mean_volatility": sens["base"]["mean_volatility"], "delta_mean_volatility": None,
        "bottleneck_material": sens["base"]["bottleneck_material"],
    }]
    for row in sens["rows"]:
        for scope in ("plus", "minus"):
            moved = row.get(scope)
            if not moved:
                continue
            d = moved["delta"]
            sens_rows.append({
                "scope": scope, "material": row["name"], "material_ko": row["name_ko"],
                "note": row["note"], "share_pct": row["share_pct"], "status": moved["status"],
                "max_cap_ratio": moved["max_cap_ratio"], "delta_max_cap_ratio": d["max_cap_ratio"],
                "headroom_pct": moved["headroom_pct"], "delta_headroom_pct": d["headroom_pct"],
                "note_top_pct": moved["note_share_pct"]["top"],
                "note_middle_pct": moved["note_share_pct"]["middle"],
                "note_base_pct": moved["note_share_pct"]["base"],
                "delta_note_top_pp": d["note_share_pct"]["top"],
                "delta_note_middle_pp": d["note_share_pct"]["middle"],
                "delta_note_base_pp": d["note_share_pct"]["base"],
                "mean_mw": moved["mean_mw"], "delta_mean_mw": d["mean_mw"],
                "mean_logp": moved["mean_logp"], "delta_mean_logp": d["mean_logp"],
                "mean_tpsa": moved["mean_tpsa"], "delta_mean_tpsa": d["mean_tpsa"],
                "mean_volatility": moved["mean_volatility"], "delta_mean_volatility": d["mean_volatility"],
                "bottleneck_material": moved["bottleneck_material"],
            })
    sheets: dict[str, "pd.DataFrame"] = {
        "Formula": pd.DataFrame(recipe_rows(formula)),
        "Carrier": pd.DataFrame(formula.carrier_rows),
        "Safety": pd.DataFrame([
            {
                "material_ko": r.name_ko,
                "finished_pct_ww": round(r.finished_pct_ww, 4),
                "cap_pct": r.cap_pct,
                "cap_ratio": round(r.cap_ratio, 3),
                "status": r.status,
                "basis": mol_lib.get(r.id).cap_basis,
            }
            for r in formula.rows
        ]),
        "NotePyr": pd.DataFrame([
            {"note": mol_lib.NOTE_LABELS_KO[n], "share": round(v, 3)}
            for n, v in formula.note_balance.items()
        ]),
        "Balance": pd.DataFrame([
            {
                "note": mol_lib.NOTE_LABELS_KO[n],
                "share_pct": diag["note_share_pct"][n],
                "target_min_pct": diag["targets_pct"][n]["min"],
                "target_max_pct": diag["targets_pct"][n]["max"],
                "status": (
                    "over" if diag["note_share_pct"][n] > diag["targets_pct"][n]["max"] + 0.5
                    else "under" if diag["note_share_pct"][n] < diag["targets_pct"][n]["min"] - 0.5
                    else "in_range"
                ),
            }
            for n in mol_lib.NOTES
        ]),
        "BalanceNotes": pd.DataFrame([
            {"kind": "suggestion", "item": i + 1, "text": text}
            for i, text in enumerate(diag["suggestions"])
        ] + [
            {"kind": "tight", "item": t["name_ko"],
             "text": f"share {t['share_pct']:g}% -> max {t['max_share_pct']:g}% "
                     f"(cap_ratio {t['cap_ratio']:g}, {t['status']})"}
            for t in diag["tight_materials"]
        ] + [
            {"kind": "flag", "item": f["code"], "text": f["detail_ko"]}
            for f in diag["flags"]
        ]),
        "Scenarios": pd.DataFrame([
            {
                "scenario": s["label_ko"],
                "scenario_id": s["id"],
                "ifra_category": s["ifra_category"],
                "product_type": s["product_type_name_ko"],
                "volume_ml": s["volume_ml"],
                "load_pct": s["load_pct"],
                "finished_load_pct_ww": s["finished_load_pct_ww"],
                "status": s["status"],
                "max_cap_ratio": s["max_cap_ratio"],
                "headroom_pct": s["headroom_pct"],
                "max_load_pct": s["max_load_pct"],
                "recommended_load_pct": f"{s['recommended_load_pct']['min']:g}–{s['recommended_load_pct']['max']:g}",
                "outside_note_bands": " | ".join(s["outside_bands"]),
                "tight_materials": " | ".join(s["tight_materials"]),
                "allergens": " | ".join(s["allergens"]),
            }
            for s in scenarios["scenarios"]
        ] + [
            {"scenario": "요약", "scenario_id": "summary", "ifra_category": "",
             "product_type": "", "volume_ml": None, "load_pct": None,
             "finished_load_pct_ww": None, "status": scenarios["summary"]["worst_status"],
             "max_cap_ratio": None, "headroom_pct": None, "max_load_pct": None,
             "recommended_load_pct": "", "outside_note_bands": scenarios["summary"]["summary_ko"],
             "tight_materials": "", "allergens": ""},
        ]),
        "LoadSweep": pd.DataFrame(sweep_rows),
        "Sensitivity": pd.DataFrame(sens_rows),
        "Methodology": pd.DataFrame([
            {
                "indicator": i.id,
                "label_ko": i.label_ko,
                "evidence": provenance.KINDS[i.kind],
                "unit": i.unit,
                "formula": i.formula,
                "boundary": i.boundary_ko,
                "references": " | ".join(r.label for r in i.references),
            }
            for i in provenance.INDICATORS
        ]),
        "Provenance": pd.DataFrame([
            {"key": k, "value": v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}
            for k, v in {
                **PROVENANCE,
                "product_type": formula.product_type.name_ko,
                "volume_ml": formula.volume_ml,
                "load_pct": formula.load_pct,
                "status": formula.status,
                "warnings": " | ".join(formula.warnings),
            }.items()
        ]),
    }
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(out, engine="openpyxl") as xl:
        for name, df in sheets.items():
            df.to_excel(xl, sheet_name=name[:31], index=False)
    return out


def write_recipe(formula: studio.Formula, path: str | Path) -> Path:
    """Dispatch on the file suffix: .csv, .json, .xlsx, .md."""
    out = Path(path)
    suffix = out.suffix.lower()
    if suffix == ".json":
        out.write_text(formula_to_json(formula), encoding="utf-8")
    elif suffix == ".csv":
        out.write_text(formula_to_csv(formula), encoding="utf-8-sig")
    elif suffix in (".xlsx", ".xlsm"):
        return formula_to_xlsx(formula, out)
    elif suffix in (".md", ".markdown"):
        export_markdown(formula, out)
    else:
        raise ValueError(
            f"unsupported recipe format {suffix!r}; use .csv, .json, .xlsx or .md"
        )
    return out


def molecule_table_csv() -> str:
    buf = io.StringIO()
    fields = ["id", "name", "name_ko", "cas", "formula", "molecular_weight", "smiles",
              "pubchem_cid", "functional_group", "note", "families", "descriptor_ko",
              "natural_sources", "working_cap_pct", "density_g_ml", "state"]
    writer = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for m in mol_lib.MOLECULES:
        writer.writerow({
            "id": m.id, "name": m.name, "name_ko": m.name_ko, "cas": m.cas or "",
            "formula": m.formula, "molecular_weight": m.molecular_weight,
            "smiles": m.smiles, "pubchem_cid": m.pubchem_cid,
            "functional_group": m.functional_group, "note": m.note,
            "families": json.dumps(dict(m.families), ensure_ascii=False),
            "descriptor_ko": m.descriptor_ko,
            "natural_sources": " / ".join(m.natural_sources),
            "working_cap_pct": m.working_cap_pct, "density_g_ml": m.density_g_ml,
            "state": m.state,
        })
    return buf.getvalue()


def atlas_table_csv() -> str:
    buf = io.StringIO()
    fields = ["id", "name_ko", "name_en", "botanical", "category", "era_label", "year",
              "region", "material_part", "molecules", "use_ko", "caution", "conservation"]
    writer = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for e in atlas_lib.ATLAS:
        writer.writerow({
            "id": e.id, "name_ko": e.name_ko, "name_en": e.name_en,
            "botanical": e.botanical, "category": e.category, "era_label": e.era_label,
            "year": e.year, "region": e.region, "material_part": e.material_part,
            "molecules": " / ".join(e.molecules), "use_ko": e.use_ko,
            "caution": e.caution, "conservation": e.conservation,
        })
    return buf.getvalue()


# --------------------------------------------------------------------------- markdown
def _md_cell(value: object) -> str:
    return str(value).replace("|", "\\|")


def formula_to_markdown(formula: studio.Formula, title: str | None = None) -> str:
    """A full research / formulation report in Markdown.

    Sections: weighing table, note pyramid, safety verdict with headroom, the
    molecular property profile (mass-weighted, derived descriptors), the
    methodology appendix and the licence.  Every figure carries its evidence
    class, so a reader can tell a measurement from a heuristic at a glance.
    """
    from . import compare as compare_lib  # local import: compare imports studio only

    profile = compare_lib.property_profile(formula)
    heading = title or f"OLFACTRA 배합 보고서 — {formula.product_type.name_ko}"
    status_ko = {"ok": "적합", "caution": "주의", "over": "상한 초과"}[formula.status]
    row_ko = {"ok": "적합", "caution": "주의", "over": "초과"}
    lines: list[str] = [
        f"# {heading}",
        "",
        f"- 버전: **OLFACTRA {__version__}** · JSON schema `{SCHEMA_VERSION}` · MIT License",
        f"- 생성일: {date.today().isoformat()}",
        f"- 제형: **{formula.product_type.name_ko}** ({formula.product_type.id}) · "
        f"{formula.volume_ml:g} mL · 부향률 {formula.load_pct:g}% "
        f"(완성품 {formula.finished_load_pct_ww:.2f}% w/w)",
        f"- 총 무게 {formula.total_mass_g:.2f} g (향 농축액 {formula.fragrance_mass_g:.2f} g)",
        f"- 안전 판정: **{status_ko}**",
        "",
        "> 이 보고서는 **후보 배합**을 계산한 것입니다. 완성된 혼합물의 냄새를 예측하지 않으며, "
        "관능평가·GC-MS 분석·안전성 평가를 대체하지 않습니다.",
        "",
        "## 1. 계량표",
        "",
        "| No | 원료 | CAS | 노트 | 비중 (%) | mL | g | 완성품 (% w/w) | 적용 상한 (%) | 판정 |",
        "| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for i, row in enumerate(formula.rows, start=1):
        m = mol_lib.get(row.id)
        lines.append(
            f"| {i} | {_md_cell(row.name_ko)} ({_md_cell(row.name)}) | {m.cas or '—'} | "
            f"{mol_lib.NOTE_LABELS_KO[row.note]} | {row.share_pct:.1f} | {row.volume_ml:.3f} | "
            f"{row.mass_g:.3f} | {row.finished_pct_ww:.4f} | {row.cap_pct:g} | "
            f"{row_ko[row.status]} |"
        )
    lines += [
        "",
        "### 캐리어",
        "",
        "| 캐리어 | 역할 | 비율 (%) | mL | g |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for c in formula.carrier_rows:
        lines.append(
            f"| {_md_cell(c['name'])} | {_md_cell(c.get('role', ''))} | {c['ratio_pct']:.1f} | "
            f"{c['volume_ml']:.3f} | {c['mass_g']:.3f} |"
        )

    lines += ["", "## 2. 노트 피라미드", "", "| 노트 | 비중 (%) |", "| --- | ---: |"]
    for note in mol_lib.NOTES:
        lines.append(f"| {mol_lib.NOTE_LABELS_KO[note]} | {formula.note_balance.get(note, 0) * 100:.1f} |")

    lines += [
        "",
        "## 3. 물성 프로파일 (질량 가중 평균, 유도 지표)",
        "",
        "| 지표 | 값 | 근거 등급 |",
        "| --- | ---: | --- |",
        f"| 원료 수 | {profile['materials']} | — |",
        f"| 평균 분자량 (g/mol) | {profile['mean_mw']:.2f} | 측정(PubChem) |",
        f"| 분자량 범위 (g/mol) | {profile['min_mw']:.2f}–{profile['max_mw']:.2f} | 측정(PubChem) |",
        f"| 평균 계산 LogP | {profile['mean_logp']:.2f} | 유도(Crippen) |",
        f"| LogP 범위 | {profile['min_logp']:.2f}–{profile['max_logp']:.2f} | 유도(Crippen) |",
        f"| 평균 TPSA (Å²) | {profile['mean_tpsa']:.2f} | 유도(Ertl) |",
        f"| 고체 원료 비중 (%) | {profile['solid_share_pct']:.1f} | — |",
        "",
        "LogP와 TPSA는 공개 SMILES에서 계산한 **추정치**이며 실측값이 아닙니다. "
        "휘발성·발향 지속시간의 대리값으로 쓰지 마세요(지표 경계 참고).",
        "",
        "## 4. 안전 판정",
        "",
        f"- 판정: **{status_ko}**",
        f"- 최대 상한 사용률: {profile['max_cap_ratio'] * 100:.0f}% · 남은 여유분 {profile['headroom_pct']:.1f}%",
        f"- 표시 대상 알레르겐(EU 0.001% 이상): {', '.join(formula.allergens) or '없음'}",
        "",
    ]
    if formula.warnings:
        lines += ["### 주의 사항", ""] + [f"- {w}" for w in formula.warnings] + [""]
    else:
        lines += ["주의 사항이 없습니다.", ""]

    diag = studio.balance_diagnosis(formula)
    lines += [
        "### 노트 균형 진단 · 보완 제안 (휴리스틱)",
        "",
        "| 노트 | 비중 % | 작업 범위 % | 상태 |",
        "| --- | ---: | --- | --- |",
    ]
    for note in mol_lib.NOTES:
        share = diag["note_share_pct"][note]
        lo, hi = diag["targets_pct"][note]["min"], diag["targets_pct"][note]["max"]
        state = "범위 안" if lo - 0.5 <= share <= hi + 0.5 else ("과다" if share > hi else "부족")
        lines.append(f"| {mol_lib.NOTE_LABELS_KO[note]} | {share:.1f} | {lo:g}–{hi:g} | {state} |")
    lines += [
        "",
        f"이 조성으로 상한을 지키는 최대 부향률: **{diag['load_ceiling_pct']:g}%** "
        f"(권장 범위 {formula.product_type.load_min:g}–{formula.product_type.load_max:g}%) · "
        f"상한 여유분 {diag['headroom_pct']:.1f}%",
        "",
    ]
    lines += [f"- {text}" for text in diag["suggestions"]] + [""]
    lines += [f"> **균형 진단 경계** — {diag['boundary_ko']}", ""]

    scen = studio.evaluate_scenarios(_accord_of(formula))
    lines += [
        "## 5. 다중 노선 비교 (피부 · 공간 디퓨징 · 산림 시향)",
        "",
        "같은 농축액을 노출 경로가 다른 세 조건에 넣어 같은 계량 모델로 판정한 결과입니다.",
        "",
        "| 노선 | IFRA 참고 | 제형 | 부향률 % | 완성품 % w/w | 판정 | 상한 여유 % | 최대 부향률 % | 노트 범위 밖 |",
        "| --- | --- | --- | ---: | ---: | --- | ---: | ---: | --- |",
    ]
    for s in scen["scenarios"]:
        lines.append(
            f"| {s['label_ko']} | {s['ifra_category']} | {s['product_type_name_ko']} | "
            f"{s['load_pct']:g} | {s['finished_load_pct_ww']:.3f} | {s['status_ko']} | "
            f"{s['headroom_pct']:.1f} | {s['max_load_pct']:g} | "
            f"{', '.join(s['outside_bands']) or '—'} |"
        )
    lines += ["", f"{scen['summary']['summary_ko']}", "",
              f"> **노선 비교 경계** — {scen['boundary_ko']}", ""]

    shares_now = _accord_of(formula)
    sweep = sensitivity.load_sweep(shares_now)
    sens = sensitivity.material_sensitivity(shares_now)

    def _signed(value: float | None, digits: int, unit: str = "") -> str:
        if value is None:
            return "—"
        return f"{value:+.{digits}f}{unit}"

    def _thr(value: float | None) -> str:
        return f"{value:g}" if value is not None else "없음(40%까지 전환 없음)"

    lines += [
        "## 6. 부향률 스윕 · 원료 민감도 (휴리스틱)",
        "",
        "### 6.1 부향률 스윕 — 세 노선 판정·상한 여유",
        "",
        f"같은 농축액을 부향률 {sweep['loads'][0]:g}–{sweep['loads'][-1]:g}% 격자에서 "
        "STUDIO·다중 노선 평가와 같은 계량 모델로 다시 계산한 결과입니다.",
        "",
        "| 노선 | 최대 부향률 % | 주의 전환 부향률 % | 초과 전환 부향률 % | 제약 원료 |",
        "| --- | ---: | ---: | ---: | --- |",
    ]
    for s in sweep["scenarios"]:
        tp = s["transition_points"]
        lines.append(
            f"| {s['label_ko']} | {s['max_load_pct']:g} | {_thr(tp['ok_to_caution'])} | "
            f"{_thr(tp['caution_to_over'])} | {s['bottleneck_material'] or '—'} |"
        )
    lines += [
        "",
        "| 부향률 % | " + " | ".join(s["label_ko"] for s in sweep["scenarios"]) + " |",
        "| ---: | " + " | ".join("---" for _ in sweep["scenarios"]) + " |",
    ]
    for i, load in enumerate(sweep["loads"]):
        cells = []
        for s in sweep["scenarios"]:
            p = s["points"][i]
            cells.append(f"{p['status_ko']} · 사용률 {p['max_cap_ratio']:.2f} · 여유 {p['headroom_pct']:.1f}%")
        lines.append(f"| {load:g} | " + " | ".join(cells) + " |")
    lines += ["", sweep["summary"]["summary_ko"], "",
              f"> **부향률 스윕 경계** — {sweep['boundary_ko']}", ""]

    base = sens["base"]
    lines += [
        "### 6.2 원료 민감도 — 원료 1종 ±" + f"{sens['delta_pct']:g} %p 섭동",
        "",
        f"기준: {sens['scenario_label_ko']} · 부향률 {sens['load_pct']:g}% · 최대 상한 사용률 "
        f"{base['max_cap_ratio']:.3f} · 상한 여유 {base['headroom_pct']:.1f}% · 제약 원료 "
        f"{base['bottleneck_material'] or '—'} · 평균 MW {base['mean_mw']:.2f} · LogP {base['mean_logp']:.2f} · "
        f"TPSA {base['mean_tpsa']:.2f} · 평균 휘발성 {base['mean_volatility']:.4f}",
        "",
        "| 원료 | 비중 % | 노트 | Δ상한 사용률 (+/−) | Δ상한 여유 %p (+/−) | Δ탑/미들/베이스 %p (+) | "
        "ΔMW (+) | ΔLogP (+) | ΔTPSA (+) | Δ휘발성 (+) |",
        "| --- | ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for row in sens["rows"]:
        plus, minus = row.get("plus"), row.get("minus")
        if plus is None:
            continue
        d = plus["delta"]
        dm = minus["delta"] if minus else None
        notes_d = f"{_signed(d['note_share_pct']['top'], 2)} / {_signed(d['note_share_pct']['middle'], 2)} / {_signed(d['note_share_pct']['base'], 2)}"
        ratio_d = f"{_signed(d['max_cap_ratio'], 3)} / {_signed(dm['max_cap_ratio'] if dm else None, 3)}"
        head_d = f"{_signed(d['headroom_pct'], 1)} / {_signed(dm['headroom_pct'] if dm else None, 1)}"
        lines.append(
            f"| {_md_cell(row['name_ko'])} ({_md_cell(row['name'])}) | {row['share_pct']:g} | "
            f"{mol_lib.NOTE_LABELS_KO[row['note']]} | {ratio_d} | {head_d} | {notes_d} | "
            f"{_signed(d['mean_mw'], 2)} | {_signed(d['mean_logp'], 2)} | {_signed(d['mean_tpsa'], 2)} | "
            f"{_signed(d['mean_volatility'], 4)} |"
        )
    driver = sens["summary"]["driver_material"]
    lines += [
        "",
        f"최대 상한 사용률을 가장 크게 바꾸는 원료: **{driver}** "
        f"(±{sens['delta_pct']:g} %p에서 |Δ| {sens['summary']['driver_abs_max_cap_ratio_delta']:.3f}).",
        "",
        f"> **원료 민감도 경계** — {sens['boundary_ko']}",
        "",
    ]

    used = ["pubchem_record", "dilution_arithmetic", "safety_gate", "note_balance_diagnosis",
            "note_pyramid", "logp_crippen", "tpsa_ertl", "odour_family_vector", "blend_harmony",
            "multi_scenario_evaluation", "load_sweep_sensitivity", "material_sensitivity"]
    lines += [
        "## 7. 방법론·출처·경계",
        "",
        "근거 등급: **측정** = 공개 데이터셋·레코드의 실측값, **유도·계산** = 공개 입력에서 "
        "정해진 방법으로 계산한 값, **휴리스틱** = 측정 대상이 없는 규칙 기반 지표.",
        "",
        provenance.markdown_table(used),
        "",
        f"> **과학적 경계** — {provenance.BOUNDARIES['science']}",
        "",
        f"> **안전 경계** — {provenance.BOUNDARIES['safety']}",
        "",
        f"> **모델 경계** — {provenance.BOUNDARIES['model']}",
        "",
        "### 참고문헌",
        "",
        provenance.markdown_references(),
        "",
        "## 8. 재현",
        "",
        "```bash",
        "python -m olfactra_core formulate"
        f" --product {formula.product_type.id} --volume {formula.volume_ml:g}"
        f" --load {formula.load_pct:g}"
        ' --accord "' + ",".join(f"{r.id}={r.share_pct:.2f}" for r in formula.rows) + '"'
        " --out report.md",
        "```",
        "",
        "---",
        "",
        "경상국립대학교 환경산림과학부 산림환경자원학과 **FEI · HEL 인간환경연구실** · "
        "`Copyright (c) 2026 FEI · HEL Lab, Gyeongsang National University` · MIT License",
    ]
    return "\n".join(lines).rstrip() + "\n"


def export_markdown(formula: studio.Formula, path: str | Path,
                    title: str | None = None) -> Path:
    """Write :func:`formula_to_markdown` to a file and return its path."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(formula_to_markdown(formula, title=title), encoding="utf-8")
    return out


# ------------------------------------------------------------------- gcms (v0.3)
def gcms_to_dict(analysis, include_methodology: bool = True) -> dict:
    """Versioned bundle for a GC-MS analysis (same envelope as a recipe bundle)."""
    return analysis.as_dict(include_methodology=include_methodology)


def gcms_to_json(analysis, indent: int = 2, include_methodology: bool = True) -> str:
    return analysis.to_json(indent=indent, include_methodology=include_methodology)


def gcms_report_markdown(analysis, title: str | None = None) -> str:
    """Markdown report: coverage, matches, reconstruction, safety gate, method."""
    return analysis.markdown(title=title)


def write_gcms(analysis, path: str | Path, title: str | None = None) -> Path:
    """Write a GC-MS analysis as .json, .md or .xlsx."""
    out = Path(path)
    suffix = out.suffix.lower()
    out.parent.mkdir(parents=True, exist_ok=True)
    if suffix == ".json":
        out.write_text(gcms_to_json(analysis), encoding="utf-8")
    elif suffix in (".md", ".markdown"):
        out.write_text(gcms_report_markdown(analysis, title=title), encoding="utf-8")
    elif suffix in (".xlsx", ".xlsm"):
        return gcms_to_xlsx(analysis, out)
    else:
        raise ValueError(f"unsupported GC-MS report format {suffix!r}; use .json, .md or .xlsx")
    return out


def gcms_to_xlsx(analysis, path: str | Path) -> Path:
    """Write a GC-MS analysis as a workbook with a dedicated RI cross-check sheet."""
    import pandas as pd

    from . import gcms as gcms_lib  # local import: keeps the module graph flat

    cov = analysis.coverage
    ri = analysis.ri_summary or {}
    ds = analysis.dataset
    sheets: dict[str, "pd.DataFrame"] = {
        "Dataset": pd.DataFrame([
            {"key": k, "value": v} for k, v in {
                "label": ds.label, "source": ds.source, "basis": ds.basis,
                "basis_ko": ds.basis_label_ko, "components": len(ds.components),
                "input_total_pct": round(ds.total_value, 3),
                "ri_column": ri.get("column", ds.ri_column),
                "ri_column_label_ko": ri.get("column_label_ko", ""),
                "metadata": " | ".join(ds.metadata),
                "notes": " | ".join(ds.notes),
            }.items()
        ]),
        "Coverage": pd.DataFrame([
            {"metric": k, "value": v if not isinstance(v, dict) else json.dumps(v, ensure_ascii=False)}
            for k, v in cov.items()
        ]),
        "Matches": pd.DataFrame([
            {
                "no": i,
                "component": m.component.name,
                "cas": m.component.cas or "",
                "cid": m.component.cid or "",
                "value_pct": round(m.component.value_pct, 4),
                "rt_min": m.component.rt_min,
                "ri_input": m.component.ri,
                "ri_column": m.component.ri_column or ds.ri_column,
                "molecule_id": m.molecule_id or "",
                "molecule_ko": mol_lib.get(m.molecule_id).name_ko if m.matched else "",
                "method": m.method,
                "identity": m.identity or "",
                "note": mol_lib.get(m.molecule_id).note if m.matched else "",
                "reason_ko": m.reason_ko,
            }
            for i, m in enumerate(analysis.matches, start=1)
        ]),
        "RICheck": pd.DataFrame([
            {
                "component": m.component.name,
                "molecule_ko": mol_lib.get(m.molecule_id).name_ko,
                "column": check["column"],
                "ri_input": check["input_ri"],
                "ri_literature": check["ref_ri"],
                "ri_delta": check["ri_delta"],
                "status": check["ri_status"],
                "status_ko": check["ri_status_ko"],
                "description_ko": check.get("ri_status_description_ko", ""),
                "source": check["source"],
            }
            for m in analysis.matches if (check := m.ri_check)
        ] or [{"component": "(RI 입력 없음)", "molecule_ko": "", "column": ri.get("column", ""),
              "ri_input": None, "ri_literature": None, "ri_delta": None,
              "status": "no_ref", "status_ko": "—", "description_ko": "", "source": ""}]),
        "RICandidates": pd.DataFrame([
            {
                "peak": m.component.name,
                "peak_value_pct": round(m.component.value_pct, 4),
                "ri_input": m.component.ri,
                "rank": j,
                "candidate_id": c["id"],
                "candidate_ko": c["name_ko"],
                "literature_ri": c["ref_ri"],
                "ri_delta": c["ri_delta"],
            }
            for m in analysis.matches for j, c in enumerate(m.ri_candidates, start=1)
        ] or [{"peak": "(RI 후보 없음)", "peak_value_pct": None, "ri_input": None, "rank": None,
              "candidate_id": "", "candidate_ko": "", "literature_ri": None, "ri_delta": None}]),
        "Reconstruction": pd.DataFrame(analysis.composition.get("families", [])),
        "Safety": pd.DataFrame(
            [r.as_dict() for r in analysis.formula.rows] if analysis.formula else []
        ),
        "Methodology": pd.DataFrame([
            {
                "indicator": i.id, "label_ko": i.label_ko,
                "evidence": provenance.KINDS[i.kind], "unit": i.unit,
                "formula": i.formula, "boundary": i.boundary_ko,
                "references": " | ".join(r.label for r in i.references),
            }
            for i in provenance.INDICATORS
        ]),
        "Provenance": pd.DataFrame([
            {"key": k, "value": v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}
            for k, v in {
                **PROVENANCE,
                "kind": "gcms_analysis",
                "ri_source": ri.get("source", ""),
                "ri_doi": ri.get("doi", ""),
                "ri_boundary": ri.get("boundary_ko", ""),
                "gcms_boundary": gcms_lib.BOUNDARIES["gcms"],
                "warnings": " | ".join(analysis.warnings),
            }.items()
        ]),
    }
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(out, engine="openpyxl") as xl:
        for name, df in sheets.items():
            df.to_excel(xl, sheet_name=name[:31], index=False)
    return out
