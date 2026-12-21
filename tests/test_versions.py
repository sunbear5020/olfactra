"""Accord snapshots, version history and version diffs (v0.5.0)."""
from __future__ import annotations

import json

import pytest

from olfactra_core import compare, studio, versions

ACCORD_V1 = {"alpha-pinene": 30, "limonene": 20, "linalool": 30, "cedrol": 20}
ACCORD_V2 = {"alpha-pinene": 20, "limonene": 10, "linalool": 35, "cedrol": 25, "borneol": 10}


def test_snapshot_carries_inputs_and_headline_numbers():
    snap = versions.make_snapshot(ACCORD_V1, "edp", 50, 20, name="숲 테스트",
                                  memo="첫 시도", tags=["편백", "test"], version=1)
    assert snap["version"] == 1
    assert snap["name"] == "숲 테스트" and snap["memo"] == "첫 시도"
    assert snap["tags"] == ["편백", "test"]
    assert snap["product_type"] == "edp"
    assert snap["volume_ml"] == 50.0 and snap["load_pct"] == 20.0
    assert sum(snap["materials"].values()) == pytest.approx(100.0, abs=1e-3)

    formula = studio.formulate("edp", 50, 20, ACCORD_V1)
    diag = studio.balance_diagnosis(formula)
    prof = compare.property_profile(formula)
    scen = studio.evaluate_scenarios(versions._normalise_shares(ACCORD_V1))
    assert snap["status"] == formula.status
    assert snap["headroom_pct"] == diag["headroom_pct"]
    assert snap["max_cap_ratio"] == diag["max_cap_ratio"]
    assert snap["max_load_pct"] == diag["load_ceiling_pct"]
    assert snap["note_share_pct"] == {k: diag["note_share_pct"][k] for k in ("top", "middle", "base")}
    assert snap["properties"]["mean_mw"] == prof["mean_mw"]
    assert snap["properties"]["mean_logp"] == prof["mean_logp"]
    assert snap["properties"]["mean_tpsa"] == prof["mean_tpsa"]
    assert [s["id"] for s in snap["scenarios"]] == ["skin_leave_on", "ambient_diffuser", "forest_card"]
    for s, expected in zip(snap["scenarios"], scen["scenarios"]):
        assert s["status"] == expected["status"]
        assert s["headroom_pct"] == expected["headroom_pct"]
        assert s["max_load_pct"] == expected["max_load_pct"]
    json.dumps(snap)  # plain JSON data


def test_snapshot_rejects_empty_accord():
    with pytest.raises(ValueError):
        versions.make_snapshot({}, "edp", 50, 20)


def test_history_adds_versions_sequentially():
    hist = versions.new_history("편백 시향", accord_id="acc-test", memo="초안", tags=["편백"])
    s1 = hist.add_version(ACCORD_V1, "edp", 50, 20, memo="v1", tags=["편백", "초안"])
    s2 = hist.add_version(ACCORD_V2, "edp", 50, 20, memo="borneol 추가")
    assert s1["version"] == 1 and s2["version"] == 2
    assert len(hist.versions) == 2
    assert hist.current["version"] == 2
    assert hist.tags == ["편백", "초안"]     # tags kept when the second save gives none
    assert hist.memo == "borneol 추가"
    assert hist.created_at and hist.updated_at
    assert hist.updated_at >= hist.created_at


def test_diff_reports_material_note_safety_load_property_and_scenario_deltas():
    a = versions.make_snapshot(ACCORD_V1, "edp", 50, 20, version=1)
    b = versions.make_snapshot(ACCORD_V2, "edp", 50, 20, version=2)
    d = versions.diff_snapshots(a, b)
    assert d["schema_version"] == "0.5.0"
    assert d["labels"] == {"a": "v1", "b": "v2"}
    assert d["changed"] is True

    changes = {c["id"]: c for c in d["materials"]["changes"]}
    assert changes["limonene"]["delta"] == pytest.approx(-10.0)
    assert changes["alpha-pinene"]["delta"] == pytest.approx(-10.0)
    assert changes["linalool"]["delta"] == pytest.approx(5.0)
    assert changes["borneol"]["change"] == "added"
    assert d["materials"]["added"] == ["borneol"]
    assert d["materials"]["removed"] == []
    assert d["materials"]["share_l1_pct"] == pytest.approx(
        sum(abs(c["delta"]) for c in d["materials"]["changes"]), abs=0.02)

    for note in ("top", "middle", "base"):
        assert d["notes"]["delta_pp"][note] == pytest.approx(
            b["note_share_pct"][note] - a["note_share_pct"][note], abs=0.02)

    assert d["safety"]["headroom_delta_pp"] == pytest.approx(
        b["headroom_pct"] - a["headroom_pct"], abs=0.05)
    assert d["safety"]["status_before"] == a["status"]
    assert d["safety"]["status_after"] == b["status"]
    assert d["max_load_pct"]["delta"] == pytest.approx(b["max_load_pct"] - a["max_load_pct"], abs=0.05)
    for key in ("mean_mw", "mean_logp", "mean_tpsa", "solid_share_pct"):
        assert d["properties"][key]["before"] == pytest.approx(a["properties"][key], abs=0.02)
        assert d["properties"][key]["after"] == pytest.approx(b["properties"][key], abs=0.02)
        assert d["properties"][key]["delta"] == pytest.approx(
            b["properties"][key] - a["properties"][key], abs=0.05)

    assert [s["id"] for s in d["scenarios"]] == ["skin_leave_on", "ambient_diffuser", "forest_card"]
    for row, sb, sa in zip(d["scenarios"], a["scenarios"], b["scenarios"]):
        assert row["headroom_pct_before"] == sb["headroom_pct"]
        assert row["headroom_pct_after"] == sa["headroom_pct"]
        assert row["headroom_delta_pp"] == pytest.approx(sa["headroom_pct"] - sb["headroom_pct"], abs=0.1)
        assert row["max_load_delta"] == pytest.approx(sa["max_load_pct"] - sb["max_load_pct"], abs=0.1)
        assert row["status_after"] == sa["status"]
    assert d["summary_ko"] and d["summary_en"]
    assert "안전" in d["boundary_ko"] and "IFRA" in d["boundary_ko"]
    assert "IFRA" in d["boundary_en"]


def test_diff_identical_snapshots_is_quiet():
    a = versions.make_snapshot(ACCORD_V1, "edp", 50, 20, version=1)
    d = versions.diff_snapshots(a, a)
    assert d["changed"] is False
    assert d["materials"]["changes"] == []
    assert d["notes"]["delta_pp"] == {"top": 0.0, "middle": 0.0, "base": 0.0}
    assert d["safety"]["headroom_delta_pp"] == 0.0
    assert "사실상 같습니다" in d["summary_ko"][0]
    assert "effectively identical" in d["summary_en"][0]


def test_diff_flags_removed_material():
    a = versions.make_snapshot(ACCORD_V1, "edp", 50, 20, version=1)
    b = versions.make_snapshot({"linalool": 60, "cedrol": 40}, "edp", 50, 20, version=2)
    d = versions.diff_snapshots(a, b)
    assert set(d["materials"]["removed"]) == {"alpha-pinene", "limonene"}
    assert d["materials"]["added"] == []


def test_history_diff_uses_previous_version_by_default():
    hist = versions.new_history("테스트", accord_id="acc-diff")
    hist.add_version(ACCORD_V1, "edp", 50, 20)
    hist.add_version(ACCORD_V2, "edp", 50, 20)
    d_prev = hist.diff(2)
    d_explicit = hist.diff(2, 1)
    assert d_prev["labels"] == {"a": "v1", "b": "v2"}
    assert d_prev["materials"]["changes"] == d_explicit["materials"]["changes"]
    with pytest.raises(KeyError):
        hist.diff(1)


def test_restore_duplicate_and_delete_version():
    hist = versions.new_history("편백 시향", accord_id="acc-x")
    hist.add_version(ACCORD_V1, "edp", 50, 20, memo="v1")
    hist.add_version(ACCORD_V2, "reed_diffuser", 100, 15, memo="v2")
    restored = hist.restore(1)
    assert restored["product_type"] == "edp" and restored["volume_ml"] == 50.0
    assert restored["load_pct"] == 20.0
    assert restored["materials"] == pytest.approx(ACCORD_V1)
    assert restored["version"] == 1

    dup = hist.duplicate_version(2, new_name="편백 시향 복사본")
    assert dup.name == "편백 시향 복사본"
    assert len(dup.versions) == 1 and dup.versions[0]["version"] == 1
    assert dup.versions[0]["materials"] == pytest.approx(hist.version(2)["materials"])
    assert dup.accord_id != hist.accord_id

    assert hist.delete_version(1) is True
    assert len(hist.versions) == 1
    assert hist.versions[0]["version"] == 1          # renumbered after deletion
    assert hist.version(1)["product_type"] == "reed_diffuser"
    assert hist.delete_version(99) is False


def test_bundle_export_and_import_roundtrip_is_idempotent():
    h1 = versions.new_history("편백 시향", accord_id="acc-1", memo="메모", tags=["편백"])
    h1.add_version(ACCORD_V1, "edp", 50, 20)
    h1.add_version(ACCORD_V2, "edp", 50, 20, memo="v2")
    h2 = versions.new_history("라벤더", accord_id="acc-2")
    h2.add_version({"linalool": 40, "linalyl acetate": 30, "limonene": 30}, "reed_diffuser", 100, 20)

    bundle = versions.bundle_export([h1, h2])
    assert bundle["kind"] == "olfactra-accord-history"
    assert bundle["schema_version"] == "0.5.0"
    assert bundle["app_version"] == "0.5.0"
    json.dumps(bundle, ensure_ascii=False)

    restored = versions.bundle_import(bundle)
    assert [h.name for h in restored] == ["편백 시향", "라벤더"]
    assert len(restored[0].versions) == 2
    assert restored[0].versions[1]["memo"] == "v2"

    # importing the same bundle again changes nothing
    again = versions.bundle_import(bundle, restored)
    assert len(again) == 2 and [len(h.versions) for h in again] == [2, 1]

    # merging a newer bundle into existing history appends only the new version
    h1.add_version({"linalool": 50, "cedrol": 50}, "edp", 50, 20, memo="v3")
    merged = versions.bundle_import(versions.bundle_export([h1]), again)
    assert len(merged) == 2
    assert len(merged[0].versions) == 3
    assert merged[0].versions[2]["memo"] == "v3"


def test_bundle_import_rejects_foreign_payload():
    with pytest.raises(ValueError):
        versions.bundle_import({"kind": "something-else", "accords": []})
    with pytest.raises(ValueError):
        versions.bundle_import({"kind": "olfactra-accord-history", "accords": "nope"})


def test_history_dict_roundtrip():
    hist = versions.new_history("왕복", accord_id="acc-rt")
    hist.add_version(ACCORD_V1, "edp", 50, 20, memo="m")
    data = json.loads(json.dumps(hist.as_dict(), ensure_ascii=False))
    back = versions.AccordHistory.from_dict(data)
    assert back.accord_id == hist.accord_id and back.name == "왕복"
    assert back.versions == hist.versions
