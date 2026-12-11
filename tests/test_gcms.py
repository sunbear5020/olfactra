"""GC-MS composition reader (v0.3.0): parsing, matching, reconstruction, gate."""
import json
from pathlib import Path

import pytest

from olfactra_core import gcms, molecule as mol_lib, studio

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"

SIMPLE_CSV = """Compound,CAS,PubChem CID,Area %
Linalool,78-70-6,6549,40.0
Limonene,138-86-3,22311,20.0
Cedrol,77-53-2,65575,30.0
Elemol,639-99-6,,10.0
"""


# ------------------------------------------------------------------ parsing
def test_parse_plain_csv_with_metadata_and_total():
    ds = gcms.parse_table(SIMPLE_CSV)
    assert ds.basis == "area_pct"
    assert [c.name for c in ds.components] == ["Linalool", "Limonene", "Cedrol", "Elemol"]
    assert ds.total_value == pytest.approx(100.0)
    assert ds.columns["name"] == "Compound"
    assert ds.components[0].cas == "78-70-6"
    assert ds.components[0].cid == 6549


def test_parse_headers_preamble_delimiters_and_quotes():
    text = (
        "# dataset: 편백 예시\n"
        "# units: area %\n"
        "\n"
        "Compound;CAS;Area (%)\n"
        '"1,8-Cineole";470-82-6;12,5\n'
        "alpha-Pinene;80-56-8;50.5\n"
        "Total;;63\n"
    )
    ds = gcms.parse_table(text)
    assert ds.metadata[0].startswith("dataset:")
    assert [c.name for c in ds.components] == ["1,8-Cineole", "alpha-Pinene"]
    # decimal comma and a quoted name that contains a comma
    assert ds.components[0].value_pct == pytest.approx(12.5)
    assert ds.components[0].cid is None
    assert any("합계" in n for n in ds.notes)


def test_parse_tab_separated_with_retention_time():
    text = "Name\tRT (min)\tArea %\nLinalool\t12.4\t70\nGeraniol\t18.2\t30\n"
    ds = gcms.parse_table(text)
    assert ds.components[0].rt_min == pytest.approx(12.4)
    assert ds.total_value == pytest.approx(100.0)


def test_parse_korean_headers():
    text = "성분명,CAS,함량(%)\n리날룰,78-70-6,60\n제라니올,106-24-1,40\n"
    ds = gcms.parse_table(text)
    assert ds.basis == "concentration_pct"
    assert len(ds.components) == 2


def test_parse_requires_a_percentage_column():
    with pytest.raises(ValueError):
        gcms.parse_table("Compound,CAS\nLinalool,78-70-6\n")


def test_parse_skips_unreadable_rows_and_reports_them():
    text = "Compound,Area %\nLinalool,40\nMystery,\nLimonene,60\n"
    ds = gcms.parse_table(text)
    assert [c.name for c in ds.components] == ["Linalool", "Limonene"]
    assert any("Mystery" in n for n in ds.notes)


def test_parse_json_list_and_mapping():
    rows = [{"name": "Linalool", "area_pct": 60}, {"name": "Cedrol", "cas": "77-53-2", "area_pct": 40}]
    ds = gcms.parse_json(rows)
    assert [c.name for c in ds.components] == ["Linalool", "Cedrol"]
    mapped = gcms.parse_json({"Linalool": 55, "Limonene": 45})
    assert len(mapped.components) == 2
    assert mapped.total_value == pytest.approx(100.0)


def test_load_example_files():
    for name in ("gcms_hinoki.csv", "gcms_lavender.csv", "gcms_lavender.json"):
        ds = gcms.load(EXAMPLES / name)
        assert len(ds.components) >= 10
        assert 95.0 <= ds.total_value <= 101.0


# ------------------------------------------------------------------ matching
def test_match_by_cid_cas_name_and_synonym():
    by_cid = gcms.match_component(gcms.Component("whatever", "whatever", 10.0, cid=6549))
    assert by_cid.molecule_id == "linalool" and by_cid.method == "cid"
    assert by_cid.identity == "measured"
    by_cas = gcms.match_component(gcms.Component("Linalool", "Linalool", 10.0, cas="78-70-6"))
    assert by_cas.molecule_id == "linalool" and by_cas.method == "cas"
    by_name = gcms.match_component(gcms.Component("Cedrol", "Cedrol", 10.0))
    assert by_name.molecule_id == "cedrol" and by_name.identity == "derived"
    by_syn = gcms.match_component(gcms.Component("1,8-Cineole", "1,8-Cineole", 10.0))
    assert by_syn.molecule_id == "eucalyptol"
    korean = gcms.match_component(gcms.Component("리날룰", "리날룰", 10.0))
    assert korean.molecule_id == "linalool"


def test_greek_and_stereo_names_normalise():
    assert gcms.normalize_name("α-Pinene") == gcms.normalize_name("alpha-Pinene")
    assert gcms.normalize_name("(R)-(+)-Limonene") == "limonene"
    assert gcms.match_component(gcms.Component("β-Pinene", "β-Pinene", 5.0)).molecule_id == "beta-pinene"


def test_ambiguous_isomers_stay_unmatched():
    for name in ("Pinene", "Ionone", "Terpineol", "gamma-Terpinene", "Elemol"):
        m = gcms.match_component(gcms.Component(name, name, 5.0))
        assert m.molecule_id is None, name
        assert m.reason_ko


def test_documented_isomer_synonyms_carry_a_note():
    m = gcms.match_component(gcms.Component("Geranial", "Geranial", 5.0))
    assert m.molecule_id == "citral" and m.note_ko


def test_no_silent_substitution_for_unknown_cid():
    m = gcms.match_component(gcms.Component("Linalool", "Linalool", 5.0, cid=999999))
    # the name still matches, but the report shows the name-based method
    assert m.molecule_id == "linalool"
    assert m.method in ("name", "synonym")


# ------------------------------------------------------------------ analysis
@pytest.fixture(scope="module")
def hinoki():
    return gcms.analyze(EXAMPLES / "gcms_hinoki.csv", product_type="reed_diffuser",
                        volume_ml=100, load_pct=20)


def test_coverage_reports_counts_and_area(hinoki):
    cov = hinoki.coverage
    assert cov["components_total"] == 19
    assert cov["components_matched"] == 15
    assert cov["components_unmatched"] == 4
    assert cov["matched_area_pct"] == pytest.approx(89.8, abs=0.2)
    assert cov["matched_pct_count"] == pytest.approx(78.9, abs=0.2)
    assert cov["matched_area_pct"] + cov["unmatched_area_pct"] == pytest.approx(100.0, abs=0.2)


def test_unmatched_peaks_keep_their_area_and_reason(hinoki):
    names = {m.component.name for m in hinoki.unmatched()}
    assert {"Elemol", "alpha-Cadinol", "gamma-Terpinene", "alpha-Muurolol"} == names
    assert all(m.component.value_pct > 0 and m.reason_ko for m in hinoki.unmatched())


def test_shares_renormalise_over_matched_only(hinoki):
    assert sum(hinoki.shares.values()) == pytest.approx(100.0, abs=1e-6)
    assert "elemol" not in hinoki.shares
    matched_values = sum(m.component.value_pct for m in hinoki.matches if m.matched)
    alpha = hinoki.shares["alpha-pinene"]
    assert alpha == pytest.approx(36.0 / matched_values * 100, abs=1e-3)


def test_composition_reconstruction_shapes(hinoki):
    comp = hinoki.composition
    assert comp["materials"] == 15
    assert len(comp["families"]) == len(mol_lib.FAMILIES)
    # relative shares sum to 100
    assert sum(f["relative_pct"] for f in comp["families"]) == pytest.approx(100.0, abs=0.2)
    assert comp["families"][0]["id"] == "woody"  # hinoki is woody/resinous
    assert comp["note_share_pct"]["top"] > comp["note_share_pct"]["base"]
    assert sum(comp["note_share_pct"].values()) == pytest.approx(100.0, abs=0.2)
    assert 0.0 < comp["mean_volatility"] <= 1.0
    assert comp["property_profile"]["mean_mw"] > 100


def test_safety_gate_uses_studio(hinoki):
    assert hinoki.formula is not None
    assert hinoki.formula.product_type.id == "reed_diffuser"
    assert hinoki.formula.load_pct == 20
    assert hinoki.formula.status in ("ok", "caution", "over")
    assert hinoki.diagnosis["load_ceiling_pct"] > 0
    assert hinoki.diagnosis["suggestions"]


def test_to_studio_formula_and_accord(hinoki):
    f = hinoki.to_studio_formula(product_type="edp", volume_ml=50, load_pct=15)
    assert isinstance(f, studio.Formula)
    assert f.product_type.id == "edp" and f.volume_ml == 50 and f.load_pct == 15
    assert {r.id for r in f.rows} == set(hinoki.shares)
    assert hinoki.to_studio_accord() == hinoki.shares


def test_over_ceiling_composition_is_flagged():
    text = "Compound,Area %\nEugenol,20\nLimonene,80\n"
    analysis = gcms.analyze(text, product_type="edp", volume_ml=50, load_pct=20)
    assert analysis.formula.status == "over"
    assert any("유제놀" in w for w in analysis.warnings)
    assert analysis.diagnosis["tight_materials"]


def test_low_coverage_warns():
    text = "Compound,Area %\nElemol,60\nLimonene,40\n"
    analysis = gcms.analyze(text)
    assert analysis.coverage["matched_area_pct"] == pytest.approx(40.0)
    assert any("매칭 면적" in w for w in analysis.warnings)


def test_no_match_returns_an_empty_composition_with_a_reason():
    text = "Compound,Area %\nElemol,60\nalpha-Cadinol,40\n"
    analysis = gcms.analyze(text)
    assert analysis.shares == {}
    assert analysis.formula is None
    assert any("일치하는 성분이 없습니다" in w for w in analysis.warnings)
    with pytest.raises(ValueError):
        analysis.to_studio_formula()


def test_area_basis_warning_is_always_present(hinoki):
    assert any("면적%" in w for w in hinoki.warnings)


def test_json_bundle_is_versioned_and_complete(hinoki):
    bundle = json.loads(hinoki.to_json())
    assert bundle["schema_version"] == gcms.SCHEMA_VERSION == "0.4.0"
    assert bundle["meta"]["kind"] == "gcms_analysis"
    assert bundle["coverage"]["components_matched"] == 15
    assert len(bundle["components"]) == 19
    assert bundle["unmatched"]
    assert bundle["composition"]["families"]
    assert bundle["safety"]["formula"]["status"] in ("ok", "caution", "over")
    assert "gcms" in bundle["boundaries"]
    assert len(bundle["methodology"]["indicators"]) >= 22


def test_markdown_report_sections(hinoki):
    text = hinoki.markdown()
    for heading in ("## 1. 매칭 커버리지", "## 2. 성분별 매칭", "### 미매칭 성분",
                    "## 3. 조성 재구성", "## 4. STUDIO 안전 게이트", "## 5. 방법론·출처·경계",
                    "## 6. 재현"):
        assert heading in text, heading
    assert "미매칭" in text and "Elemol" in text
    assert "schema `0.4.0`" in text


def test_json_input_matches_the_csv_input():
    a = gcms.analyze(EXAMPLES / "gcms_lavender.csv")
    b = gcms.analyze(EXAMPLES / "gcms_lavender.json")
    assert a.shares == b.shares
    assert a.coverage["matched_area_pct"] == b.coverage["matched_area_pct"]


def test_examples_are_listed_with_text():
    items = gcms.examples()
    ids = {e["id"] for e in items}
    assert {"hinoki", "lavender"} <= ids
    assert all(e.get("text") for e in items)
    assert all("예시" in e.get("label", "") for e in items)


def test_analyze_accepts_components_mapping():
    analysis = gcms.analyze({"components": [{"name": "Linalool", "area_pct": 55},
                                            {"name": "Cedrol", "area_pct": 45}]}, load_pct=20)
    assert analysis.coverage["components_matched"] == 2
    assert analysis.product_type.id == "edp"


# --------------------------------------------------------- v0.4.0 RI cross-check
RI_CSV = """Compound,CAS,RT (min),RI (DB-5),Area %
Linalool,78-70-6,12.4,1102,40.0
Limonene,138-86-3,10.1,1044,20.0
Cedrol,77-53-2,32.0,1603,20.0
Elemol,639-99-6,28.9,1549,10.0
Hinokitiol,499-44-5,32.4,1300,5.0
Coumarin,91-64-5,25.1,1430,5.0
"""

WAX_RI_CSV = """Compound,CAS,RI (DB-Wax),Area %
Linalool,78-70-6,1543,60
Cedrol,77-53-2,2119,40
"""

DUAL_RI_CSV = """Compound,CAS,RI (DB-5),RI (DB-WAX),Area %
Linalool,78-70-6,1099,1543,50
Cedrol,77-53-2,1600,2119,50
"""


def test_ri_column_is_parsed_from_common_headers():
    for header in ("RI (DB-5)", "RI_DB5", "Kovats", "LRI", "RI"):
        text = f"Compound,CAS,{header},Area %\nLinalool,78-70-6,1099,100\n"
        ds = gcms.parse_table(text)
        assert ds.components[0].ri == pytest.approx(1099), header
        assert ds.components[0].ri_column == "db5", header
        assert ds.ri_column == "db5"


def test_ri_wax_header_overrides_the_dataset_column():
    ds = gcms.parse_table(DUAL_RI_CSV)
    assert [c.ri for c in ds.components] == [pytest.approx(1099), pytest.approx(1600)]
    assert {c.ri_column for c in ds.components} == {"db5"}
    ds_wax = gcms.parse_table("Compound,RI (DB-WAX),Area %\nLinalool,1543,100\n")
    assert ds_wax.components[0].ri_column == "wax"


def test_bare_ri_column_follows_the_column_argument():
    text = "Compound,RI,Area %\nLinalool,1543,100\n"
    assert gcms.parse_table(text).components[0].ri_column == "db5"
    assert gcms.parse_table(text, column="wax").components[0].ri_column == "wax"
    assert gcms.analyze(text, column="wax").ri_summary["column"] == "wax"


def test_ri_verification_and_coverage_counts():
    analysis = gcms.analyze(RI_CSV, product_type="edp", load_pct=20)
    cov = analysis.coverage
    assert cov["components_with_ri"] == 6
    # linalool +3, limonene +14.5, cedrol +2.9 → verified; hinokitiol/coumarin → no_ref
    assert cov["ri_verified"] == 3
    assert cov["ri_caution"] == 0
    assert cov["ri_mismatch"] == 0
    assert cov["ri_no_ref"] == 2          # hinokitiol and coumarin have no literature RI
    by_id = {m.molecule_id: m.ri_check for m in analysis.matches if m.ri_check}
    assert by_id["linalool"]["ri_delta"] == pytest.approx(3.0)
    assert by_id["limonene"]["ri_status"] == "verified"
    assert analysis.ri_summary["checked"] == 5
    assert analysis.ri_summary["counts"]["verified"] == 3


def test_ri_mismatch_is_labelled_but_the_match_is_kept():
    text = "Compound,CAS,RI (DB-5),Area %\nLinalool,78-70-6,1300,100\n"
    analysis = gcms.analyze(text)
    match = analysis.matches[0]
    assert match.molecule_id == "linalool"          # still the library match
    assert match.ri_check["ri_status"] == "mismatch"
    assert match.ri_check["ri_delta"] == pytest.approx(201.0)
    assert any("50 넘게" in w for w in analysis.warnings)


def test_unmatched_peak_gets_candidates_and_is_not_substituted():
    plain = "Compound,CAS,Area %\nLinalool,78-70-6,60\nElemol,639-99-6,40\n"
    with_ri = "Compound,CAS,RI (DB-5),Area %\nLinalool,78-70-6,1099,60\nElemol,639-99-6,1549,40\n"
    a = gcms.analyze(plain)
    b = gcms.analyze(with_ri)
    assert a.shares == b.shares                       # RI never changes the composition
    assert b.coverage["components_unmatched"] == 1
    elemol = next(m for m in b.matches if not m.matched)
    assert elemol.molecule_id is None
    assert [c["id"] for c in elemol.ri_candidates] == ["patchoulol", "delta-cadinene"]
    assert b.ri_summary["candidate_peaks"] == 1
    assert b.coverage["ri_candidate_peaks"] == 1
    assert any("RI 근접 후보" in w for w in b.warnings)


def test_ri_candidates_only_for_unmatched_peaks():
    text = "Compound,CAS,RI (DB-5),Area %\nLinalool,78-70-6,1160,100\n"  # +61 → mismatch, still matched
    analysis = gcms.analyze(text)
    assert analysis.matches[0].ri_check["ri_status"] == "mismatch"
    assert analysis.matches[0].ri_candidates == []


def test_wax_column_uses_polar_references():
    db5 = gcms.analyze(WAX_RI_CSV)                     # values read as DB-5 → mismatch
    wax = gcms.analyze(WAX_RI_CSV, column="wax")       # values read as DB-Wax → verified
    assert db5.ri_summary["counts"]["mismatch"] == 2
    assert wax.ri_summary["counts"]["verified"] == 2
    assert wax.ri_summary["column_label_ko"].startswith("DB-Wax")


def test_ri_fields_travel_in_the_json_bundle():
    analysis = gcms.analyze(RI_CSV, product_type="edp", load_pct=20)
    bundle = json.loads(analysis.to_json(include_methodology=False))
    assert bundle["schema_version"] == "0.4.0"
    assert bundle["ri_summary"]["column"] == "db5"
    assert bundle["ri_summary"]["counts"]["no_ref"] == 2
    comp = next(c for c in bundle["components"] if c["name"] == "Linalool")
    assert comp["ri"] == pytest.approx(1102.0)
    assert comp["ri_check"]["ri_status"] == "verified"
    elemol = next(c for c in bundle["components"] if c["name"] == "Elemol")
    assert elemol["match"]["id"] is None
    assert elemol["ri_candidates"][0]["id"] == "patchoulol"
    assert "ri" in bundle["boundaries"]


def test_ri_section_in_the_markdown_report():
    text = gcms.analyze(RI_CSV, product_type="edp", load_pct=20).markdown()
    assert "### RI 교차 검증" in text
    assert "Babushok" in text
    assert "RI 후보" in text
    assert "| 성분 | 입력 RI | 문헌 RI | Δ | 판정 |" in text
