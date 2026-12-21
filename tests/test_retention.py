"""Retention-index reference table and cross-check (v0.4.0).

The tests pin the published values the table carries, the four-way verdict, the
column mapping and the candidate window — including the cases where the honest
answer is "no literature value".
"""
import pytest

from olfactra_core import molecule as mol_lib, retention

#: values transcribed from Babushok, Linstrom & Zenkevich 2011 (Table 1)
KNOWN_DB5 = {
    "alpha-pinene": 936.1,
    "limonene": 1029.5,
    "linalool": 1099.0,
    "eucalyptol": 1031.8,
    "beta-caryophyllene": 1420.1,
    "cedrol": 1600.1,
    None: None,
}


def test_every_library_molecule_has_an_entry_and_missing_values_stay_none():
    ids = {m.id for m in mol_lib.MOLECULES}
    assert set(retention.RETENTION_INDEX) == ids
    cov = retention.coverage()
    assert cov["molecules"] == len(mol_lib.MOLECULES)
    assert cov["with_db5"] == 47
    assert cov["with_wax"] == 46
    # these six are deliberately not filled in from neighbours or guesses
    assert set(cov["without_reference"]) == {
        "alpha-santalol", "citral", "coumarin", "hinokitiol", "methyl anthranilate", "muscone",
    }
    assert retention.value("citral", "db5") is None


def test_published_values_are_pinned():
    for mid, value in KNOWN_DB5.items():
        if mid is None:
            continue
        assert retention.value(mid, "db5") == pytest.approx(value, abs=1e-6)
    assert retention.value("linalool", "wax") == pytest.approx(1543.3)
    assert retention.value("patchoulol", "wax") is None  # the source prints "-"
    assert retention.value("bornyl acetate", "db5") == pytest.approx(1283.5)


def test_v050_expansion_values_are_pinned_to_table_1():
    """New 0.5.0 constituents carry their own Babushok et al. (2011) Table 1 rows."""
    expected = {
        "camphene": (950.3, 1068.5),
        "3-carene": (1011.3, 1146.8),
        "terpinolene": (1086.9, 1282.4),
        "gamma-terpinene": (1059.7, 1245.0),
        "alpha-thujene": (927.8, 1026.6),
        "borneol": (1166.2, 1699.6),
        "alpha-cadinol": (1651.9, 2227.3),
        "alpha-muurolol": (1642.9, 2183.1),
        "alpha-phellandrene": (1004.1, 1167.7),
        "beta-phellandrene": (1030.0, 1209.3),
    }
    for mid, (db5, wax) in expected.items():
        entry = retention.reference(mid)
        assert entry is not None, mid
        assert entry.db5 == pytest.approx(db5), mid
        assert entry.wax == pytest.approx(wax), mid
        assert entry.as_dict()["doi"] == "10.1063/1.3653552"
    # the six molecules without a literature row are still honest no_ref values
    assert set(retention.coverage()["without_reference"]) == {
        "alpha-santalol", "citral", "coumarin", "hinokitiol", "methyl anthranilate", "muscone",
    }


def test_values_sit_in_a_plausible_index_range():
    for entry in retention.RETENTION_INDEX.values():
        for column in ("db5", "wax"):
            value = entry.value(column)
            if value is None:
                continue
            assert 400 <= value <= 3000, (entry.molecule_id, column, value)
        if entry.db5 is not None and entry.wax is not None:
            # a polar (PEG) column always retains these compounds at least as long
            assert entry.wax > entry.db5


@pytest.mark.parametrize("column,expected", [
    ("db5", "db5"), ("DB-5", "db5"), ("HP-5", "db5"), ("SE-54", "db5"), ("비극성", "db5"),
    ("wax", "wax"), ("DB-WAX", "wax"), ("PEG", "wax"), ("InnoWax", "wax"), ("극성", "wax"),
])
def test_column_aliases(column, expected):
    assert retention.normalise_column(column) == expected


def test_unknown_column_raises():
    with pytest.raises(KeyError):
        retention.normalise_column("OV-1701")


def test_verdict_thresholds_around_linalool():
    assert retention.verify("linalool", 1099)["ri_status"] == "verified"
    assert retention.verify("linalool", 1119)["ri_status"] == "verified"      # +20 exactly
    assert retention.verify("linalool", 1120)["ri_status"] == "caution"       # +21
    assert retention.verify("linalool", 1069)["ri_status"] == "caution"       # -30
    assert retention.verify("linalool", 1149)["ri_status"] == "caution"       # +50
    assert retention.verify("linalool", 1150)["ri_status"] == "mismatch"      # +51
    assert retention.verify("linalool", 600)["ri_status"] == "mismatch"


def test_delta_and_status_payload():
    check = retention.verify("limonene", 1044)
    assert check["ri_delta"] == pytest.approx(14.5)
    assert check["ri_status"] == "verified"
    assert check["column"] == "db5"
    assert "DB-5" in check["column_label_ko"]
    assert check["source"].startswith("Babushok")
    assert check["doi"] == "10.1063/1.3653552"


def test_no_reference_and_missing_input_are_reported_not_guessed():
    for value in (1240, None):
        check = retention.verify("citral", value)
        assert check["ri_status"] == "no_ref"
        assert check["ri_status_ko"] == "문헌값 없음"
        assert check["ref_ri"] is None
        assert check["ri_delta"] is None
    # a molecule that does not exist at all is also no_ref, never an exception
    assert retention.verify("unobtainium", 1200)["ri_status"] == "no_ref"


def test_column_changes_the_verdict():
    # a lavender peak measured on DB-Wax with a DB-5 value looks like a mismatch
    assert retention.verify("linalool", 1543)["ri_status"] == "mismatch"
    assert retention.verify("linalool", 1543, "wax")["ri_status"] == "verified"


def test_candidates_are_nearest_first_and_within_window():
    hits = retention.candidates(1549, "db5")
    assert 1 <= len(hits) <= 3
    assert hits[0]["id"] == "patchoulol"          # 1566.8 → Δ −17.8
    assert [h["distance"] for h in hits] == sorted(h["distance"] for h in hits)
    assert all(abs(h["ri_delta"]) <= retention.RI_CANDIDATE_WINDOW for h in hits)
    # citral has no reference, so it can never be proposed as an RI candidate
    assert all(h["id"] != "citral" for h in retention.candidates(1250))


def test_candidates_respect_column_and_limit():
    db5 = retention.candidates(1543, "db5", limit=10)
    wax = retention.candidates(1543, "wax", limit=10)
    assert [h["id"] for h in db5] != [h["id"] for h in wax]
    assert all(h["column"] == "wax" for h in wax)
    assert len(retention.candidates(1500, "db5", limit=1)) == 1
    assert retention.candidates(None) == []


def test_registry_payload_and_table_rows():
    payload = retention.as_dict()
    assert payload["doi"] == "10.1063/1.3653552"
    assert [c["id"] for c in payload["columns"]] == ["db5", "wax"]
    assert payload["thresholds"]["verified_max"] == 20
    assert payload["thresholds"]["caution_max"] == 50
    assert payload["thresholds"]["candidate_window"] == 30
    assert len(payload["entries"]) == len(mol_lib.MOLECULES)
    row = next(r for r in payload["entries"] if r["id"] == "bornyl acetate")
    assert row["cas_used"] == "76-49-3"          # the CAS the source lists
    assert "거울상" in row["note_ko"]
    assert "RI" in payload["boundary_ko"]


def test_status_summary_counts():
    checks = [
        retention.verify("linalool", 1099),
        retention.verify("linalool", 1130),
        retention.verify("linalool", 1300),
        retention.verify("citral", 1240),
    ]
    assert retention.status_summary(checks) == {
        "verified": 1, "caution": 1, "mismatch": 1, "no_ref": 1,
    }
