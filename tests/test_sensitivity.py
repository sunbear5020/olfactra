"""Fragrance-load sweep and one-material sensitivity (v0.6.0)."""
from __future__ import annotations

import pytest

from olfactra_core import sensitivity, studio


ACCORD = {
    "alpha-pinene": 30.0, "beta-pinene": 8.0, "sabinene": 6.0, "limonene": 8.0,
    "eucalyptol": 8.0, "bornyl acetate": 10.0, "camphor": 2.0, "alpha-terpineol": 6.0,
    "beta-caryophyllene": 6.0, "cedrol": 10.0, "alpha-cedrene": 4.0, "hinokitiol": 2.0,
}
MILD = {"linalool": 40.0, "cedrol": 60.0}


# ------------------------------------------------------------------ load sweep
def test_sweep_has_three_routes_and_the_default_load_grid():
    res = sensitivity.load_sweep(ACCORD)
    assert res["schema_version"] == "0.6.0"
    assert [s["id"] for s in res["scenarios"]] == [
        "skin_leave_on", "ambient_diffuser", "forest_card"]
    assert res["loads"] == list(sensitivity.DEFAULT_LOADS)
    assert res["loads"][0] == 0.5 and res["loads"][-1] == 40.0
    for s in res["scenarios"]:
        assert len(s["points"]) == len(res["loads"])
        for p in s["points"]:
            assert p["status"] in {"ok", "caution", "over"}
            assert p["max_cap_ratio"] >= 0
            assert 0.0 <= p["headroom_pct"] <= 100.0
            assert p["bottleneck_material"]
            assert p["bottleneck_molecule"]
            assert isinstance(p["within_recommended_load"], bool)


def test_sweep_uses_the_same_arithmetic_as_the_three_route_evaluation():
    res = sensitivity.load_sweep(ACCORD)
    direct = studio.evaluate_scenarios(ACCORD)
    for s, d in zip(res["scenarios"], direct["scenarios"]):
        # the scenario's own default load is one of the swept points
        point = next(p for p in s["points"] if p["load_pct"] == s["default_load_pct"])
        assert point["status"] == d["status"]
        assert point["max_cap_ratio"] == d["max_cap_ratio"]
        assert point["headroom_pct"] == d["headroom_pct"]
        assert s["max_load_pct"] == d["max_load_pct"]
        assert s["bottleneck_material"] == d["headroom_limited_by"]
        assert point["bottleneck_material"] == d["headroom_limited_by"]


def test_sweep_ratio_grows_with_load_and_bottleneck_is_the_argmax():
    res = sensitivity.load_sweep(ACCORD)
    for s in res["scenarios"]:
        ratios = [p["max_cap_ratio"] for p in s["points"]]
        assert ratios == sorted(ratios)
        for p in s["points"]:
            f = studio.formulate(s["product_type"], s["volume_ml"], p["load_pct"], ACCORD)
            worst = max(f.rows, key=lambda r: r.cap_ratio)
            assert p["bottleneck_molecule"] == worst.id
            assert p["max_cap_ratio"] == pytest.approx(round(worst.cap_ratio, 3))


def test_transition_points_match_the_formulate_verdict_around_the_threshold():
    res = sensitivity.load_sweep(ACCORD)
    for s in res["scenarios"]:
        tp = s["transition_points"]
        assert set(tp) == {"ok_to_caution", "caution_to_over"}

        def status(load):
            return studio.formulate(s["product_type"], s["volume_ml"], load, ACCORD).status

        if tp["caution_to_over"] is not None:
            t = tp["caution_to_over"]
            assert status(max(0.01, t - 0.05)) != "over"
            assert status(t + 0.05) == "over"
        if tp["ok_to_caution"] is not None:
            t = tp["ok_to_caution"]
            assert status(max(0.01, t - 0.05)) == "ok"
            assert status(t + 0.02) in {"caution", "over"}
        # a route that never gives a caution verdict must report None
        if tp["ok_to_caution"] is None and tp["caution_to_over"] is not None:
            assert status(tp["caution_to_over"] + 0.01) == "over"
            assert status(max(0.01, tp["caution_to_over"] - 0.05)) == "ok"


def test_transition_is_none_when_the_verdict_never_takes_that_state_by_40_percent():
    # cedrol/linalool stay far below their ceilings on the ambient route: the verdict
    # goes ok → over directly at the recommended load ceiling (25 %) and never passes
    # through 'caution', so ok_to_caution is honestly None.
    res = sensitivity.load_sweep(MILD)
    ambient = next(s for s in res["scenarios"] if s["id"] == "ambient_diffuser")
    assert ambient["transition_points"]["ok_to_caution"] is None
    assert ambient["transition_points"]["caution_to_over"] == 25.0
    assert all(p["status"] != "caution" for p in ambient["points"])
    assert all(p["max_cap_ratio"] < 1.0 for p in ambient["points"])
    assert "없음" in res["summary"]["summary_ko"]
    assert "no transition" in res["summary"]["summary_en"]


def test_sweep_accepts_custom_loads_and_scenario_subset():
    res = sensitivity.load_sweep(ACCORD, scenarios=["skin_edp"], loads=[5, 15, 25])
    assert [s["id"] for s in res["scenarios"]] == ["skin_leave_on"]
    assert res["loads"] == [5.0, 15.0, 25.0]
    assert [p["load_pct"] for p in res["scenarios"][0]["points"]] == [5.0, 15.0, 25.0]
    res2 = sensitivity.load_sweep(ACCORD, scenarios="forest")
    assert [s["id"] for s in res2["scenarios"]] == ["forest_card"]


def test_sweep_reports_boundaries_honestly():
    res = sensitivity.load_sweep(ACCORD)
    assert "IFRA" in res["boundary_ko"] and "휴리스틱" in res["boundary_ko"]
    assert "IFRA" in res["boundary_en"] and "heuristic" in res["boundary_en"]
    assert res["summary"]["binding_scenario"] in {s["id"] for s in res["scenarios"]}


def test_sweep_rejects_empty_or_bad_input():
    with pytest.raises(ValueError):
        sensitivity.load_sweep({})
    with pytest.raises(ValueError):
        sensitivity.load_sweep(ACCORD, loads=[0, -1])
    with pytest.raises(KeyError):
        sensitivity.load_sweep(ACCORD, scenarios=["nope"])


# ------------------------------------------------------- material sensitivity
def test_material_sensitivity_rows_and_directions():
    res = sensitivity.material_sensitivity(ACCORD)
    assert res["schema_version"] == "0.6.0"
    assert res["scenario"] == "skin_leave_on"
    assert res["load_pct"] == 15.0 and res["delta_pct"] == 1.0
    assert len(res["rows"]) == len(ACCORD)
    base = res["base"]
    assert base["status"] in {"ok", "caution", "over"}
    assert set(base["note_share_pct"]) == {"top", "middle", "base"}
    for key in ("max_cap_ratio", "headroom_pct", "mean_mw", "mean_logp", "mean_tpsa",
                "mean_volatility", "bottleneck_material"):
        assert key in base
    for row in res["rows"]:
        assert row["share_pct"] > 0
        assert row["plus"] is not None
        for scope in ("plus", "minus"):
            moved = row[scope]
            if moved is None:
                continue
            d = moved["delta"]
            assert moved["max_cap_ratio"] == pytest.approx(base["max_cap_ratio"] + d["max_cap_ratio"], abs=0.0015)
            assert moved["headroom_pct"] == pytest.approx(base["headroom_pct"] + d["headroom_pct"], abs=0.11)
            for note in ("top", "middle", "base"):
                assert moved["note_share_pct"][note] == pytest.approx(
                    base["note_share_pct"][note] + d["note_share_pct"][note], abs=0.011)
            assert moved["mean_mw"] == pytest.approx(base["mean_mw"] + d["mean_mw"], abs=0.011)
            assert moved["mean_volatility"] == pytest.approx(
                base["mean_volatility"] + d["mean_volatility"], abs=0.00011)


def test_material_sensitivity_matches_a_direct_recomputation():
    res = sensitivity.material_sensitivity(ACCORD)
    row = next(r for r in res["rows"] if r["id"] == "hinokitiol")
    moved = dict(ACCORD)
    moved["hinokitiol"] += 1.0
    f = studio.formulate("edp", 50.0, 15.0, moved)
    worst = max(f.rows, key=lambda r: r.cap_ratio)
    assert row["plus"]["max_cap_ratio"] == pytest.approx(round(worst.cap_ratio, 3), abs=1e-3)
    assert row["plus"]["delta"]["max_cap_ratio"] == pytest.approx(
        round(worst.cap_ratio, 3) - res["base"]["max_cap_ratio"], abs=0.0015)
    # the largest driver of this accord is the trace-level ceiling material
    assert res["rows"][0]["id"] == "hinokitiol"
    assert res["summary"]["driver_molecule"] == "hinokitiol"


def test_material_sensitivity_minus_is_none_when_share_is_smaller_than_delta():
    res = sensitivity.material_sensitivity({"linalool": 99.5, "limonene": 0.5}, delta_pct=1.0)
    lim = next(r for r in res["rows"] if r["id"] == "limonene")
    assert lim["minus"] is None
    lin = next(r for r in res["rows"] if r["id"] == "linalool")
    assert lin["plus"] is not None and lin["minus"] is not None


def test_material_sensitivity_accepts_scenario_aliases_and_parameters():
    for alias, sid in (("skin_edp", "skin_leave_on"), ("ambient", "ambient_diffuser"),
                       ("forest", "forest_card"), ("scent_card", "forest_card")):
        res = sensitivity.material_sensitivity(MILD, scenario=alias, load_pct=5.0, delta_pct=2.0)
        assert res["scenario"] == sid
        assert res["load_pct"] == 5.0 and res["delta_pct"] == 2.0
        assert res["product_type"] == studio.get_scenario(sid)["product_type"]
    with pytest.raises(KeyError):
        sensitivity.material_sensitivity(MILD, scenario="space")
    with pytest.raises(ValueError):
        sensitivity.material_sensitivity(MILD, delta_pct=0)
    with pytest.raises(ValueError):
        sensitivity.material_sensitivity(MILD, load_pct=0)
    with pytest.raises(ValueError):
        sensitivity.material_sensitivity({})


def test_material_sensitivity_boundary_texts_and_delta_moves_notes():
    res = sensitivity.material_sensitivity(ACCORD)
    assert "휴리스틱" in res["boundary_ko"] and "IFRA" in res["boundary_ko"]
    assert "heuristic" in res["boundary_en"] and "IFRA" in res["boundary_en"]
    # moving a top-note material by 1 pp moves that note's share and not the base
    row = next(r for r in res["rows"] if r["id"] == "alpha-pinene")
    assert row["note"] == "top"
    assert row["plus"]["delta"]["note_share_pct"]["top"] > 0
    assert row["minus"]["delta"]["note_share_pct"]["top"] < 0
