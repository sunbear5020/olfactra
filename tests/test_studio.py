import pytest

from olfactra_core import studio


def test_product_catalogue_is_complete():
    ids = {p.id for p in studio.product_types()}
    assert {"reed_diffuser", "room_spray", "linen_mist", "eau_de_cologne", "edt", "edp",
            "body_oil", "solid_perfume", "scent_card"} == ids
    for p in studio.product_types():
        assert 0 < p.load_min <= p.load_default <= p.load_max <= 100
        assert abs(sum(c.ratio for c in p.carriers) - 1.0) < 1e-9
        assert p.exposure in ("skin", "surface")


def test_volume_and_mass_conservation(sample_formula):
    f = sample_formula
    frag_ml = sum(r.volume_ml for r in f.rows)
    base_ml = sum(c["volume_ml"] for c in f.carrier_rows)
    assert frag_ml == pytest.approx(f.volume_ml * f.load_pct / 100, rel=1e-6)
    assert frag_ml + base_ml == pytest.approx(f.volume_ml, rel=1e-6)
    masses = sum(r.mass_g for r in f.rows) + sum(c["mass_g"] for c in f.carrier_rows)
    assert masses == pytest.approx(f.total_mass_g, rel=1e-6)
    assert f.fragrance_mass_g == pytest.approx(sum(r.mass_g for r in f.rows), rel=1e-9)


def test_shares_are_normalised():
    f = studio.formulate("edp", 100, 20, {"linalool": 2, "geraniol": 1, "cedrol": 1})
    shares = {r.id: r.share_pct for r in f.rows}
    assert shares["linalool"] == pytest.approx(50.0, rel=1e-3)
    assert shares["geraniol"] == pytest.approx(25.0, rel=1e-3)


def test_finished_percentage_matches_definition(sample_formula):
    f = sample_formula
    assert f.finished_load_pct_ww > 0
    for r in f.rows:
        assert r.finished_pct_ww == pytest.approx(r.mass_g / f.total_mass_g * 100, rel=1e-9)
        assert r.cap_ratio == pytest.approx(r.finished_pct_ww / r.cap_pct, rel=1e-9)


def test_restricted_material_over_ceiling_is_flagged():
    # eugenol ceiling is 1 % of a leave-on product; 100 % share at 20 % load is far above it
    f = studio.formulate("edp", 50, 20, {"eugenol": 100})
    assert f.status == "over"
    assert f.rows[0].status == "over"
    assert any("유제놀" in w for w in f.warnings)


def test_trace_amount_is_within_ceiling():
    f = studio.formulate("edp", 50, 20, {"linalool": 98, "eugenol": 2})
    eugenol = next(r for r in f.rows if r.id == "eugenol")
    assert eugenol.status in ("ok", "caution")
    assert f.status != "over"


def test_ambient_formats_relax_dermal_ceiling_but_keep_notes():
    diffuser = studio.formulate("reed_diffuser", 100, 20, {"eugenol": 8, "limonene": 92})
    edp = studio.formulate("edp", 100, 20, {"eugenol": 8, "limonene": 92})
    d_eug = next(r for r in diffuser.rows if r.id == "eugenol")
    e_eug = next(r for r in edp.rows if r.id == "eugenol")
    assert d_eug.cap_pct == pytest.approx(e_eug.cap_pct * 6.0)
    assert any("노출 경로 보정" in w for w in diffuser.warnings)
    assert any("고양이" in w or "반려동물" in w for w in diffuser.warnings)


def test_load_above_product_maximum_warns():
    f = studio.formulate("linen_mist", 100, 12, {"linalool": 100})
    assert f.status == "over"
    assert any("권장 상한" in w for w in f.warnings)


def test_default_load_is_used_when_omitted():
    f = studio.formulate("room_spray", 100, None, {"limonene": 100})
    assert f.load_pct == studio.get_product_type("room_spray").load_default


def test_solid_material_warning_and_weights():
    f = studio.formulate("edp", 100, 20, {"vanillin": 50, "linalool": 50})
    vanillin = next(r for r in f.rows if r.id == "vanillin")
    assert vanillin.is_solid
    assert any("고체 원료" in w for w in f.warnings)


def test_allergen_list_is_reported():
    f = studio.formulate("edp", 100, 20, {"limonene": 50, "linalool": 50})
    assert "리모넨" in f.allergens and "리날룰" in f.allergens


def test_invalid_inputs_raise():
    with pytest.raises(KeyError):
        studio.formulate("shampoo", 50, 10, {"linalool": 100})
    with pytest.raises(ValueError):
        studio.formulate("edp", 0, 10, {"linalool": 100})
    with pytest.raises(ValueError):
        studio.formulate("edp", 50, 0, {"linalool": 100})
    with pytest.raises(ValueError):
        studio.formulate("edp", 50, 10, {})
    with pytest.raises(ValueError):
        studio.formulate("edp", 50, 10, None)


def test_propose_max_share_respects_exposure_route():
    skin = studio.propose_max_share("citral", "edp")
    ambient = studio.propose_max_share("citral", "reed_diffuser")
    assert 0 <= skin <= 100
    assert ambient > skin


def test_dilution_table():
    table = studio.dilution_table("edp", 100)
    assert len(table) == 6
    row = next(r for r in table if r["load_pct"] == 20)
    assert row["fragrance_ml"] == pytest.approx(20)
    assert row["base_ml"] == pytest.approx(80)
    assert row["within_range"] is True


def test_as_dict_is_json_safe(sample_formula):
    import json
    payload = json.dumps(sample_formula.as_dict(), ensure_ascii=False)
    assert "product_type" in payload
    assert sample_formula.as_dict()["rows"][0]["cap_pct"] > 0


# ------------------------------------------------------- v0.3.0 balance diagnosis
def test_balance_diagnosis_reports_note_bands_and_targets():
    from olfactra_core import studio as st
    f = st.formulate("edp", 50, 20, {"limonene": 60, "linalool": 30, "cedrol": 10})
    diag = st.balance_diagnosis(f)
    assert sum(diag["note_share_pct"].values()) == pytest.approx(100.0, abs=0.5)
    assert set(diag["targets_pct"]) == {"top", "middle", "base"}
    codes = {x["code"] for x in diag["flags"]}
    assert "top_heavy" in codes
    assert "single_material" in codes
    assert diag["target_basis"].startswith("휴리스틱")


def test_balance_diagnosis_suggestion_is_recomputed():
    from olfactra_core import studio as st
    f = st.formulate("edp", 50, 20, {"eugenol": 30, "linalool": 40, "cedrol": 30})
    diag = st.balance_diagnosis(f)
    tight = {t["id"]: t for t in diag["tight_materials"]}
    assert tight["eugenol"]["status"] == "over"
    assert tight["eugenol"]["max_share_pct"] < tight["eugenol"]["share_pct"]
    # reducing eugenol and handing the share to the others must clear the ceiling
    assert diag["verified_status_after_suggestions"] in ("ok", "caution")
    assert any("상한 초과" in s for s in diag["suggestions"])


def test_all_materials_at_ceiling_falls_back_to_load_advice():
    from olfactra_core import studio as st
    f = st.formulate("edp", 50, 20, {"eugenol": 15, "limonene": 85})
    diag = st.balance_diagnosis(f)
    assert diag["verified_status_after_suggestions"] == "over"
    assert any("부향률" in s for s in diag["suggestions"])
    assert diag["load_ceiling_pct"] < f.load_pct


def test_max_load_for_composition_is_the_ceiling_boundary():
    from olfactra_core import studio as st
    f = st.formulate("edp", 50, 20, {"limonene": 30, "linalool": 40, "cedrol": 30})
    ceiling = st.max_load_for_composition(f)
    at = st.formulate("edp", 50, ceiling, {"limonene": 30, "linalool": 40, "cedrol": 30})
    above = st.formulate("edp", 50, min(60.0, ceiling + 2.0), {"limonene": 30, "linalool": 40, "cedrol": 30})
    assert max(r.cap_ratio for r in at.rows) <= 1.0 + 1e-6
    if ceiling + 2.0 <= 60.0:
        assert max(r.cap_ratio for r in above.rows) > 1.0


def test_balance_diagnosis_is_json_safe(sample_formula):
    import json
    from olfactra_core import studio as st
    json.dumps(st.balance_diagnosis(sample_formula), ensure_ascii=False)


def test_material_over_in_single_material_mix_reports_zero_share():
    from olfactra_core import studio as st
    f = st.formulate("edp", 50, 20, {"eugenol": 100})
    diag = st.balance_diagnosis(f)
    assert diag["tight_materials"][0]["max_share_pct"] >= 0.0
    assert diag["suggestions"]


# ------------------------------------------------- v0.4.0 scenarios & presets
def test_scent_card_product_type_is_defined():
    from olfactra_core import studio as st
    pt = st.get_product_type("scent_card")
    assert pt.name_ko.startswith("시향지")
    assert pt.load_default == pytest.approx(1.0)
    assert pt.cap_scale == 1.0                 # a scent strip is not relaxed like a diffuser
    assert abs(sum(c.ratio for c in pt.carriers) - 1.0) < 1e-9


def test_scenario_definitions_cover_three_exposure_routes():
    from olfactra_core import studio as st
    rows = st.scenarios()
    assert [r["id"] for r in rows] == ["skin_leave_on", "ambient_diffuser", "forest_card"]
    assert rows[0]["ifra_category"].startswith("IFRA Cat.4")
    assert rows[1]["ifra_category"].startswith("IFRA Cat.10A")
    assert rows[2]["load_pct"] == pytest.approx(1.0)
    assert rows[2]["product_type"] == "scent_card"
    for r in rows:
        assert 0 < r["load_pct"] <= 100 and r["volume_ml"] > 0
        assert r["recommended_load_pct"]["min"] <= r["recommended_load_pct"]["max"]


def test_evaluate_scenarios_returns_gate_balance_and_ceiling():
    from olfactra_core import studio as st
    accord = {"linalool": 40, "limonene": 30, "cedrol": 25, "eugenol": 2, "camphor": 3}
    result = st.evaluate_scenarios(accord)
    assert result["materials"] == 5
    assert len(result["scenarios"]) == 3
    for row in result["scenarios"]:
        assert row["status"] in ("ok", "caution", "over")
        assert row["status_ko"] in ("적합", "주의", "상한 초과")
        assert 0 <= row["max_cap_ratio"]
        assert 0 <= row["headroom_pct"] <= 100
        assert row["max_load_pct"] > 0
        assert set(row["note_share_pct"]) == {"top", "middle", "base"}
        assert isinstance(row["balance_flags"], list)
        assert isinstance(row["outside_bands"], list)
    summary = result["summary"]
    assert summary["binding_scenario"] in {r["id"] for r in result["scenarios"]}
    assert summary["lowest_max_load_pct"] <= summary["highest_max_load_pct"]
    assert summary["status_line_ko"].count("·") == 2
    assert "휴리스틱" in result["boundary_ko"] or "IFRA" in result["boundary_ko"]


def test_scenario_gate_matches_formulate_and_diagnosis():
    from olfactra_core import studio as st
    accord = {"linalool": 40, "limonene": 30, "cedrol": 25, "eugenol": 2, "camphor": 3}
    result = st.evaluate_scenarios(accord)
    for row in result["scenarios"]:
        f = st.formulate(row["product_type"], row["volume_ml"], row["load_pct"], accord)
        d = st.balance_diagnosis(f)
        assert row["status"] == f.status
        assert row["headroom_pct"] == pytest.approx(d["headroom_pct"])
        assert row["max_load_pct"] == pytest.approx(d["load_ceiling_pct"])
        assert row["max_cap_ratio"] == pytest.approx(d["max_cap_ratio"])


def test_scenario_load_and_volume_overrides():
    from olfactra_core import studio as st
    accord = {"linalool": 50, "cedrol": 50}
    base = st.evaluate_scenarios(accord)
    hot = st.evaluate_scenarios(accord, load_pct_map={"skin_leave_on": 35.0},
                                volume_ml_map={"ambient_diffuser": 200.0})
    skin = next(r for r in hot["scenarios"] if r["id"] == "skin_leave_on")
    amb = next(r for r in hot["scenarios"] if r["id"] == "ambient_diffuser")
    assert skin["load_pct"] == pytest.approx(35.0)
    assert amb["volume_ml"] == pytest.approx(200.0)
    assert skin["max_cap_ratio"] >= next(r for r in base["scenarios"] if r["id"] == "skin_leave_on")["max_cap_ratio"]


def test_scenario_input_errors():
    from olfactra_core import studio as st
    with pytest.raises(ValueError):
        st.evaluate_scenarios({})
    with pytest.raises(ValueError):
        st.evaluate_scenarios({"linalool": 0})
    with pytest.raises(KeyError):
        st.get_scenario("sublimation")


def test_scenario_result_is_json_safe():
    import json
    from olfactra_core import studio as st
    json.dumps(st.evaluate_scenarios({"linalool": 60, "cedrol": 40}), ensure_ascii=False)


def test_accord_presets_are_normalised_and_labelled():
    from olfactra_core import studio as st
    presets = st.accord_presets()
    assert len(presets) == 3
    ids = [p["id"] for p in presets]
    assert ids == ["preset-hinoki-phytoncide", "preset-lavender-relax", "preset-citrus-herb"]
    for p in presets:
        assert sum(p["materials"].values()) == pytest.approx(100.0, abs=1e-6)
        assert p["status_at_hint"] in ("ok", "caution", "over")
        assert st.get_product_type(p["product_hint"])
        for mid in p["materials"]:
            from olfactra_core import molecule
            molecule.get(mid)          # every preset material must exist
