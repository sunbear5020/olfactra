import json

import pytest

from olfactra_core import exporter, studio


def test_csv_contains_recipe_and_metadata(sample_formula):
    text = exporter.formula_to_csv(sample_formula)
    header = text.splitlines()[0]
    for column in ("material_ko", "share_of_concentrate_pct", "finished_pct_ww", "cap_pct"):
        assert column in header
    assert "리날룰" in text
    assert "# license" in text
    assert "# volume_ml" in text


def test_json_roundtrip(sample_formula):
    data = json.loads(exporter.formula_to_json(sample_formula))
    assert data["formula"]["product_type"] == "edp"
    assert len(data["materials"]) == len(sample_formula.rows)
    assert data["meta"]["license"] == "MIT"
    assert "science_boundary" in data["meta"]


def test_xlsx_has_multiple_sheets(sample_formula, tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    path = exporter.formula_to_xlsx(sample_formula, tmp_path / "recipe.xlsx")
    assert path.exists() and path.stat().st_size > 3000
    wb = openpyxl.load_workbook(path)
    assert {"Formula", "Carrier", "Safety", "NotePyr", "Provenance"} <= set(wb.sheetnames)
    ws = wb["Formula"]
    assert ws.max_row == len(sample_formula.rows) + 1


@pytest.mark.parametrize("suffix", [".csv", ".json", ".xlsx"])
def test_write_recipe_dispatch(sample_formula, tmp_path, suffix):
    path = exporter.write_recipe(sample_formula, tmp_path / f"out{suffix}")
    assert path.exists()
    assert path.stat().st_size > 100


def test_write_recipe_rejects_unknown_suffix(sample_formula, tmp_path):
    with pytest.raises(ValueError):
        exporter.write_recipe(sample_formula, tmp_path / "out.pdf")


def test_library_tables():
    mols = exporter.molecule_table_csv()
    assert mols.count("\n") > 40
    assert "limonene" in mols
    entries = exporter.atlas_table_csv()
    assert "frankincense" in entries
    assert "유향" in entries


# ------------------------------------------------------------------ v0.2.0 reports
def test_json_bundle_declares_its_schema(sample_formula):
    data = json.loads(exporter.formula_to_json(sample_formula))
    assert data["schema_version"] == exporter.SCHEMA_VERSION == "0.6.0"
    assert data["meta"]["schema_version"] == "0.6.0"
    assert data["meta"]["version"] == "0.6.0"
    # the methodology travels with the numbers
    methodology = data["methodology"]
    assert methodology["schema_version"] == "0.6.0"
    assert len(methodology["indicators"]) >= 12
    assert {k["id"] for k in methodology["kinds"]} == {"measured", "derived", "heuristic"}


def test_json_can_omit_the_methodology_for_size(sample_formula):
    lean = json.loads(exporter.formula_to_json(sample_formula, include_methodology=False))
    assert "methodology" not in lean
    assert lean["schema_version"] == "0.6.0"
    assert lean["formula"]["product_type"] == "edp"


def test_xlsx_has_a_methodology_sheet(sample_formula, tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    path = exporter.formula_to_xlsx(sample_formula, tmp_path / "recipe.xlsx")
    wb = openpyxl.load_workbook(path)
    assert "Methodology" in wb.sheetnames
    ws = wb["Methodology"]
    header = [c.value for c in ws[1]]
    assert header[:4] == ["indicator", "label_ko", "evidence", "unit"]
    assert ws.max_row >= 12
    kinds = {ws.cell(row=i, column=3).value for i in range(2, ws.max_row + 1)}
    assert kinds == {"측정", "유도·계산", "휴리스틱"}


def test_markdown_report_has_every_section(sample_formula):
    text = exporter.formula_to_markdown(sample_formula)
    for heading in ("# OLFACTRA 배합 보고서", "## 1. 계량표", "## 2. 노트 피라미드",
                    "## 3. 물성 프로파일", "## 4. 안전 판정", "## 6. 부향률 스윕 · 원료 민감도",
                    "## 7. 방법론·출처·경계", "## 8. 재현"):
        assert heading in text, heading
    assert "리날룰" in text
    assert "schema `0.6.0`" in text
    assert "python -m olfactra_core formulate" in text
    assert "FEI · HEL" in text
    # the property profile is present and labelled as derived
    assert "평균 계산 LogP" in text and "유도(Crippen)" in text
    assert "평균 TPSA" in text and "유도(Ertl)" in text


def test_markdown_report_shows_warnings_when_over(sample_formula):
    from olfactra_core import studio

    over = studio.formulate("edp", 50, 25, {"limonene": 100})
    text = exporter.formula_to_markdown(over)
    assert "상한 초과" in text
    assert "### 주의 사항" in text


def test_write_recipe_dispatches_markdown(sample_formula, tmp_path):
    path = exporter.write_recipe(sample_formula, tmp_path / "report.md")
    assert path.exists()
    text = path.read_text(encoding="utf-8")
    assert text.startswith("# OLFACTRA 배합 보고서")
    assert "| No | 원료 |" in text


def test_export_markdown_accepts_a_custom_title(sample_formula, tmp_path):
    path = exporter.export_markdown(sample_formula, tmp_path / "lab.md", title="실험 3 — 숲 배합")
    assert path.read_text(encoding="utf-8").splitlines()[0] == "# 실험 3 — 숲 배합"


# ---------------------------------------------------------------- v0.3.0 additions
def test_json_bundle_carries_the_balance_diagnosis(sample_formula):
    data = json.loads(exporter.formula_to_json(sample_formula))
    diag = data["balance_diagnosis"]
    assert set(diag["note_share_pct"]) == {"top", "middle", "base"}
    assert diag["suggestions"]
    assert diag["load_ceiling_pct"] > 0


def test_xlsx_has_balance_sheets(sample_formula, tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    path = exporter.formula_to_xlsx(sample_formula, tmp_path / "recipe.xlsx")
    wb = openpyxl.load_workbook(path)
    assert {"Balance", "BalanceNotes"} <= set(wb.sheetnames)
    header = [c.value for c in wb["Balance"][1]]
    assert header[:4] == ["note", "share_pct", "target_min_pct", "target_max_pct"]


def test_markdown_report_includes_balance_section(sample_formula):
    text = exporter.formula_to_markdown(sample_formula)
    assert "### 노트 균형 진단 · 보완 제안" in text
    assert "최대 부향률" in text


def test_gcms_exports_roundtrip(tmp_path, sample_formula):
    from olfactra_core import gcms

    analysis = gcms.analyze("Compound,Area %\nLinalool,60\nCedrol,40\n", load_pct=20)
    data = json.loads(exporter.gcms_to_json(analysis))
    assert data["schema_version"] == exporter.SCHEMA_VERSION
    md = exporter.gcms_report_markdown(analysis)
    assert md.startswith("# OLFACTRA GC-MS 조성 분석")
    for suffix in (".json", ".md", ".xlsx"):
        path = exporter.write_gcms(analysis, tmp_path / f"gcms{suffix}")
        assert path.exists() and path.stat().st_size > 500
    with pytest.raises(ValueError):
        exporter.write_gcms(analysis, tmp_path / "gcms.pdf")


# ------------------------------------------------------- v0.4.0 scenarios / RI
def test_formula_bundle_carries_the_scenario_comparison(sample_formula):
    from olfactra_core import studio
    data = json.loads(exporter.formula_to_json(sample_formula, include_methodology=False))
    scen = data["scenarios"]
    assert [s["id"] for s in scen["scenarios"]] == ["skin_leave_on", "ambient_diffuser", "forest_card"]
    for row in scen["scenarios"]:
        assert row["status"] in ("ok", "caution", "over")
        assert row["max_load_pct"] > 0
    assert scen["summary"]["binding_scenario"] in {s["id"] for s in scen["scenarios"]}
    # the arithmetic must be the studio's, not a second model
    direct = studio.evaluate_scenarios({r.id: r.share_pct for r in sample_formula.rows})
    assert [s["max_load_pct"] for s in scen["scenarios"]] == [s["max_load_pct"] for s in direct["scenarios"]]


def test_markdown_report_has_a_scenario_section(sample_formula):
    text = exporter.formula_to_markdown(sample_formula)
    assert "## 5. 다중 노선 비교" in text
    assert "IFRA Cat.4" in text and "IFRA Cat.10A" in text
    assert "시향지" in text
    assert "노선 비교 경계" in text


def test_xlsx_has_a_scenarios_sheet(sample_formula, tmp_path):
    import openpyxl
    path = exporter.formula_to_xlsx(sample_formula, tmp_path / "recipe.xlsx")
    wb = openpyxl.load_workbook(path)
    assert "Scenarios" in wb.sheetnames
    ws = wb["Scenarios"]
    header = [c.value for c in ws[1]]
    for column in ("scenario", "ifra_category", "status", "headroom_pct", "max_load_pct"):
        assert column in header
    assert ws.max_row >= 4


def test_gcms_xlsx_has_ri_sheets(tmp_path):
    import openpyxl
    from olfactra_core import gcms
    analysis = gcms.analyze(
        "Compound,CAS,RI (DB-5),Area %\nLinalool,78-70-6,1099,60\nCedrol,77-53-2,1600,20\nElemol,639-99-6,1549,20\n",
        load_pct=20,
    )
    path = exporter.gcms_to_xlsx(analysis, tmp_path / "gcms.xlsx")
    wb = openpyxl.load_workbook(path)
    for sheet in ("RICheck", "RICandidates", "Matches", "Methodology", "Provenance"):
        assert sheet in wb.sheetnames
    ws = wb["RICheck"]
    header = [c.value for c in ws[1]]
    assert {"ri_input", "ri_literature", "ri_delta", "status"} <= set(header)
    rows = list(ws.iter_rows(min_row=2, values_only=True))
    assert {r[0] for r in rows} >= {"Linalool", "Cedrol"}
    assert any(r[0] == "Elemol" for r in wb["RICandidates"].iter_rows(min_row=2, values_only=True))


def test_gcms_xlsx_without_ri_keeps_the_sheet(tmp_path):
    import openpyxl
    from olfactra_core import gcms
    analysis = gcms.analyze("Compound,Area %\nLinalool,100\n")
    path = exporter.gcms_to_xlsx(analysis, tmp_path / "gcms.xlsx")
    wb = openpyxl.load_workbook(path)
    assert wb["RICheck"].max_row == 2
    assert wb["RICandidates"].max_row == 2


def test_json_schema_is_0_4_0_everywhere():
    from olfactra_core import compare, gcms, provenance
    assert exporter.SCHEMA_VERSION == "0.6.0"
    assert gcms.SCHEMA_VERSION == "0.6.0"
    assert provenance.as_dict()["schema_version"] == "0.6.0"
    a = __import__("olfactra_core").studio.formulate("edp", 50, 20, {"linalool": 60, "cedrol": 40})
    b = __import__("olfactra_core").studio.formulate("edt", 50, 10, {"limonene": 60, "cedrol": 40})
    assert compare.compare_formulas(a, b).as_dict()["schema_version"] == "0.6.0"


# ---------------------------------------------------------------- v0.6.0 sensitivity
def test_formula_bundle_carries_the_sensitivity_block(sample_formula):
    from olfactra_core import sensitivity
    data = json.loads(exporter.formula_to_json(sample_formula, include_methodology=False))
    sens = data["sensitivity"]
    assert set(sens) == {"load_sweep", "material"}
    accord = {r.id: r.share_pct for r in sample_formula.rows}
    direct = sensitivity.load_sweep(accord)
    assert [s["id"] for s in sens["load_sweep"]["scenarios"]] == [
        "skin_leave_on", "ambient_diffuser", "forest_card"]
    assert sens["load_sweep"]["loads"] == direct["loads"]
    assert [s["transition_points"] for s in sens["load_sweep"]["scenarios"]] == [
        s["transition_points"] for s in direct["scenarios"]]
    mat = sens["material"]
    assert mat["scenario"] == "skin_leave_on" and mat["load_pct"] == 15.0 and mat["delta_pct"] == 1.0
    assert len(mat["rows"]) == len(accord)
    assert {r["id"] for r in mat["rows"]} == set(accord)
    for row in mat["rows"]:
        assert "max_cap_ratio" in row["plus"]["delta"] and "mean_volatility" in row["plus"]["delta"]
        assert set(row["plus"]["delta"]["note_share_pct"]) == {"top", "middle", "base"}
    # boundary text travels with the numbers
    assert "IFRA" in sens["load_sweep"]["boundary_ko"]
    assert "IFRA" in sens["material"]["boundary_en"]


def test_markdown_report_has_a_sensitivity_section(sample_formula):
    text = exporter.formula_to_markdown(sample_formula)
    assert "## 6. 부향률 스윕 · 원료 민감도 (휴리스틱)" in text
    assert "### 6.1 부향률 스윕" in text and "### 6.2 원료 민감도" in text
    assert "주의 전환 부향률" in text and "초과 전환 부향률" in text
    assert "Δ상한 사용률" in text and "Δ상한 여유" in text
    assert "부향률 스윕 경계" in text and "원료 민감도 경계" in text
    assert "| 0.5 |" in text and "| 40 |" in text
    # method section was renumbered after the new section
    assert text.index("## 6.") < text.index("## 7. 방법론·출처·경계") < text.index("## 8. 재현")


def test_xlsx_has_load_sweep_and_sensitivity_sheets(sample_formula, tmp_path):
    import openpyxl
    path = exporter.formula_to_xlsx(sample_formula, tmp_path / "recipe.xlsx")
    wb = openpyxl.load_workbook(path)
    assert "LoadSweep" in wb.sheetnames and "Sensitivity" in wb.sheetnames
    ws = wb["LoadSweep"]
    header = [c.value for c in ws[1]]
    for column in ("scenario_id", "load_pct", "status", "max_cap_ratio", "headroom_pct",
                   "bottleneck_material", "ok_to_caution_load_pct", "caution_to_over_load_pct"):
        assert column in header
    rows = list(ws.iter_rows(min_row=2, values_only=True))
    assert len(rows) == 3 * 14
    scenarios = {r[header.index("scenario_id")] for r in rows}
    assert scenarios == {"skin_leave_on", "ambient_diffuser", "forest_card"}
    # every cell is a flat scalar (no list/dict that openpyxl would choke on)
    for row in rows:
        assert all(not isinstance(v, (list, dict)) for v in row)

    ws2 = wb["Sensitivity"]
    header2 = [c.value for c in ws2[1]]
    for column in ("scope", "material", "share_pct", "delta_max_cap_ratio", "delta_headroom_pct",
                   "delta_note_top_pp", "delta_mean_mw", "delta_mean_logp", "delta_mean_tpsa",
                   "delta_mean_volatility"):
        assert column in header2
    rows2 = list(ws2.iter_rows(min_row=2, values_only=True))
    scopes = [r[header2.index("scope")] for r in rows2]
    assert scopes.count("base") == 1 and scopes.count("plus") == len(sample_formula.rows)
    assert scopes.count("minus") == len(sample_formula.rows)
    for row in rows2:
        assert all(not isinstance(v, (list, dict)) for v in row)
