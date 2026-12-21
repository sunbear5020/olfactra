"""OLFACTRA RETENTION — literature Kováts retention indices for GC-MS checks.

Why this module exists
----------------------
A GC-MS peak list usually carries three kinds of evidence: a mass spectrum, a
retention time, and — when the analyst ran an n-alkane standard — a retention
index (RI).  OLFACTRA already matches names, CAS numbers and PubChem CIDs; this
module adds the third, orthogonal check: does the measured RI sit where the
literature says the matched molecule elutes?

What is inside
--------------
``RETENTION_INDEX``
    one entry per molecule of the public library, holding the **average
    retention index on a 5 % phenyl methyl-silicone column (DB-5 / HP-5 /
    SE-54)** and on a **polyethylene-glycol column (DB-Wax / HP-Innowax /
    CP-Wax 52 CB)**, both taken from a single public compilation so the numbers
    are traceable to one table instead of being assembled from memory.  (0.5.0)
    extends the table to the ten forest / essential-oil constituents added to
    the library — camphene, 3-carene, terpinolene, γ-terpinene, α-thujene,
    borneol, α-cadinol, α-muurolol, α-phellandrene, β-phellandrene — each read
    from its own row of the same Table 1 (no interpolation, no neighbour guess):

        Babushok, Linstrom & Zenkevich (2011), *Retention Indices for Frequently
        Reported Compounds of Plant Essential Oils*, J. Phys. Chem. Ref. Data
        40, 043101 — doi:10.1063/1.3653552 (NIST, public reference data).
        Columns used: RI(DIMS5P) → ``db5``, RI(PEG) → ``wax`` (Table 1).

    Molecules that compilation does not list are left as ``None``.  They are
    **not** filled in from a neighbouring homologue, a guessed vapour pressure or
    a memory of "about 1300": a missing reference is reported as *문헌값 없음*,
    which is the honest answer.

``verify``
    compares an input RI with the reference on the chosen column and returns
    ``ri_delta`` (input − reference) and ``ri_status``:

    * ``verified``  |Δ| ≤ 20  — consistent with the literature value
    * ``caution``   21 ≤ |Δ| ≤ 50 — worth a second look (column, program, isomer)
    * ``mismatch``  |Δ| > 50 — the RI does **not** support this identification
    * ``no_ref``    the library has no literature RI for this molecule/column

``candidates``
    for a peak that could not be identified, proposes the library molecules whose
    reference RI lies within ±30 on the same column (at most 3, nearest first).
    They are **candidates for the analyst to check**, never a substitution: the
    peak stays unmatched in the report.

Boundaries kept here
--------------------
* A retention index is **not** an identification.  RI depends on the column,
  film thickness, temperature programme, carrier gas and flow; published values
  scatter by roughly ±10–30 units (the source's own 90 % ranges span about that
  much), and isomers can share an RI on one column while separating on another.
* DB-Wax is *represented* by the polyethylene-glycol average.  Every PEG column
  (DB-Wax, HP-Innowax, CP-Wax 52 CB, Carbowax 20M) differs a little; the table
  is one column class, not one part number.
* The reference is an average over many published measurements, so a single lab's
  value being 25 units away is common and is reported as *주의*, not as an error
  in the sample.
* Nothing here is measured in this lab, and none of it replaces a mass-spectrum
  library hit, an authentic standard, or a co-injection.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from . import molecule as mol_lib

# --------------------------------------------------------------------------- columns
COLUMN_ORDER: tuple[str, ...] = ("db5", "wax")

COLUMN_LABELS_KO: dict[str, str] = {
    "db5": "DB-5 / HP-5 (비극성, 5% 페닐 메틸실리콘)",
    "wax": "DB-Wax (극성, 폴리에틸렌글리콜)",
}

COLUMN_SHORT_KO: dict[str, str] = {"db5": "DB-5", "wax": "DB-Wax"}

#: accepted spellings for the ``column`` argument (header text is normalised first)
_COLUMN_ALIASES: dict[str, str] = {
    "db5": "db5", "db 5": "db5", "db-5": "db5", "hp5": "db5", "hp 5": "db5", "hp-5": "db5",
    "se54": "db5", "se 54": "db5", "se-54": "db5", "dims5p": "db5", "5p": "db5",
    "nonpolar": "db5", "non polar": "db5", "비극성": "db5", "5% 페닐": "db5",
    "wax": "wax", "dbwax": "wax", "db wax": "wax", "db-wax": "wax", "hp innowax": "wax",
    "innowax": "wax", "peg": "wax", "carbowax": "wax", "polar": "wax", "극성": "wax",
}

# --------------------------------------------------------------------------- source
SOURCE_LABEL = "Babushok, Linstrom & Zenkevich 2011 (NIST), J. Phys. Chem. Ref. Data 40, 043101"
SOURCE_DOI = "10.1063/1.3653552"

SOURCE_DETAIL_KO: dict[str, str] = {
    "db5": "Table 1의 RI(DIMS5P) 평균값 — 5% 페닐 메틸실리콘(DB-5·HP-5·SE-54 계열) 컬럼",
    "wax": "Table 1의 RI(PEG) 평균값 — 폴리에틸렌글리콜(DB-Wax·HP-Innowax·CP-Wax 52 CB 계열) 컬럼",
}

#: status thresholds, in retention-index units
RI_VERIFIED_MAX = 20.0
RI_CAUTION_MAX = 50.0
#: half-width of the candidate search window, in retention-index units
RI_CANDIDATE_WINDOW = 30.0

STATUS_LABELS_KO: dict[str, str] = {
    "verified": "일치",
    "caution": "주의",
    "mismatch": "불일치",
    "no_ref": "문헌값 없음",
}

STATUS_DESCRIPTION_KO: dict[str, str] = {
    "verified": "입력 RI가 문헌 평균값과 ±20 이내로 맞습니다 — 동정을 뒤받침하는 보조 근거입니다.",
    "caution": "입력 RI가 문헌 평균값과 21–50 어긋납니다 — 컬럼·온도 프로그램·이성질체·공용출을 확인하세요.",
    "mismatch": "입력 RI가 문헌 평균값과 50을 넘게 어긋납니다 — 이 RI는 해당 동정을 뒷받침하지 않습니다.",
    "no_ref": "이 분자/컬럼 조합의 문헌 RI가 기준표에 없습니다 — 판정하지 않고 '미확인'으로 남깁니다.",
}


@dataclass(frozen=True)
class RetentionIndex:
    """Literature RI for one molecule on the two column classes."""

    molecule_id: str
    db5: float | None
    wax: float | None
    note_ko: str = ""
    cas_used: str = ""      # CAS the source table lists, when it differs from the library

    def value(self, column: str) -> float | None:
        return getattr(self, normalise_column(column), None)

    def as_dict(self) -> dict[str, Any]:
        m = mol_lib.get(self.molecule_id)
        return {
            "id": self.molecule_id,
            "name": m.name,
            "name_ko": m.name_ko,
            "cas": m.cas,
            "cas_used": self.cas_used or m.cas,
            "db5": self.db5,
            "wax": self.wax,
            "note_ko": self.note_ko,
            "source": SOURCE_LABEL,
            "doi": SOURCE_DOI,
        }


#: Literature averages, transcribed from the source table above.
#: ``None`` means the compilation has no entry for that column — deliberately not
#: estimated.  Values are quoted to the one decimal the source reports.
RETENTION_INDEX: dict[str, RetentionIndex] = {
    "alpha-pinene": RetentionIndex("alpha-pinene", 936.1, 1025.4),
    "beta-pinene": RetentionIndex("beta-pinene", 977.7, 1110.0),
    "limonene": RetentionIndex("limonene", 1029.5, 1198.2),
    "myrcene": RetentionIndex("myrcene", 989.2, 1160.9),
    "alpha-terpinene": RetentionIndex("alpha-terpinene", 1017.1, 1177.8),
    "sabinene": RetentionIndex("sabinene", 973.0, 1122.0),
    "linalool": RetentionIndex("linalool", 1099.0, 1543.3),
    "linalyl acetate": RetentionIndex("linalyl acetate", 1255.2, 1554.0),
    "geraniol": RetentionIndex("geraniol", 1254.9, 1839.3),
    "citronellol": RetentionIndex("citronellol", 1228.1, 1763.9),
    "citral": RetentionIndex(
        "citral", None, None,
        note_ko=("citral은 geranial+neral의 혼합 명칭이라 단일 RI가 없습니다 — "
                 "문헌은 geranial 1270.3 / 1725.0, neral 1242.1 / 1678.5 (DB-5 / DB-Wax)로 따로 보고합니다."),
    ),
    "alpha-terpineol": RetentionIndex("alpha-terpineol", 1189.7, 1694.0),
    "terpinen-4-ol": RetentionIndex("terpinen-4-ol", 1177.1, 1601.2),
    "eucalyptol": RetentionIndex("eucalyptol", 1031.8, 1211.1),
    "camphor": RetentionIndex("camphor", 1143.4, 1515.1),
    "fenchone": RetentionIndex("fenchone", 1087.6, 1399.5),
    "bornyl acetate": RetentionIndex(
        "bornyl acetate", 1283.5, 1579.3,
        note_ko=("문헌값은 endo-보르닐 아세테이트(CAS 76-49-3) 기준입니다 — 거울상체(l-)는 "
                 "아키랄 컬럼에서 같은 RI를 가집니다."),
        cas_used="76-49-3",
    ),
    "beta-caryophyllene": RetentionIndex("beta-caryophyllene", 1420.1, 1598.5),
    "alpha-humulene": RetentionIndex("alpha-humulene", 1453.1, 1666.7),
    "alpha-santalol": RetentionIndex("alpha-santalol", None, None,
                                     note_ko="기준표(2011)에 산탈롤 항목이 없습니다."),
    "patchoulol": RetentionIndex("patchoulol", 1566.8, None,
                                 note_ko="극성 컬럼 값은 기준표에서 '-'로 비어 있습니다."),
    "cedrol": RetentionIndex("cedrol", 1600.1, 2119.6),
    "alpha-cedrene": RetentionIndex("alpha-cedrene", 1412.2, 1582.9),
    "alpha-copaene": RetentionIndex("alpha-copaene", 1376.2, 1491.0, cas_used="3856-25-5"),
    "germacrene-d": RetentionIndex("germacrene-d", 1480.6, 1708.2),
    "delta-cadinene": RetentionIndex("delta-cadinene", 1523.2, 1755.7),
    "alpha-bisabolol": RetentionIndex("alpha-bisabolol", 1682.8, 2213.6),
    "muscone": RetentionIndex("muscone", None, None,
                              note_ko="기준표(2011)에 무스콘 항목이 없습니다."),
    "benzyl acetate": RetentionIndex("benzyl acetate", 1165.6, 1723.1),
    "phenylethyl alcohol": RetentionIndex("phenylethyl alcohol", 1114.9, 1903.7),
    "cis-jasmone": RetentionIndex("cis-jasmone", 1394.6, 1955.2),
    "beta-ionone": RetentionIndex("beta-ionone", 1485.9, 1935.5),
    "methyl anthranilate": RetentionIndex("methyl anthranilate", None, None,
                                          note_ko="기준표(2011)에 메틸 안트라닐레이트 항목이 없습니다."),
    "vanillin": RetentionIndex("vanillin", 1404.7, 2569.5),
    "coumarin": RetentionIndex("coumarin", None, None,
                               note_ko="기준표(2011)에 쿠마린 항목이 없습니다."),
    "eugenol": RetentionIndex("eugenol", 1357.8, 2162.7),
    "cinnamaldehyde": RetentionIndex("cinnamaldehyde", 1271.3, 2033.2,
                                     note_ko="문헌값은 trans-신남알데하이드 기준입니다.",
                                     cas_used="14371-10-9"),
    "benzyl benzoate": RetentionIndex("benzyl benzoate", 1761.3, 2612.7),
    "guaiacol": RetentionIndex("guaiacol", 1092.1, 1859.8),
    "gamma-decalactone": RetentionIndex("gamma-decalactone", 1470.6, 2135.3),
    "cis-3-hexen-1-ol": RetentionIndex("cis-3-hexen-1-ol", 856.6, 1380.2),
    "hinokitiol": RetentionIndex("hinokitiol", None, None,
                                 note_ko="기준표(2011)에 히노키티올 항목이 없습니다."),
    "methyl salicylate": RetentionIndex("methyl salicylate", 1192.9, 1767.8),
    # --- 0.5.0 expansion: forest / essential-oil constituents added to the library.
    # Values are the Table 1 averages of the same source (Babushok, Linstrom &
    # Zenkevich 2011, doi:10.1063/1.3653552): RI(DIMS5P) → db5, RI(PEG) → wax.
    # Nothing here is interpolated — each compound has its own row in that table.
    "camphene": RetentionIndex(
        "camphene", 950.3, 1068.5,
        note_ko="문헌값은 racemic DL-캄펜(CAS 79-92-5) 기준입니다.",
        cas_used="79-92-5",
    ),
    "3-carene": RetentionIndex(
        "3-carene", 1011.3, 1146.8,
        note_ko="문헌 표의 '3-Carene'(δ-3-카렌, CAS 13466-78-9) 기준입니다.",
        cas_used="13466-78-9",
    ),
    "terpinolene": RetentionIndex("terpinolene", 1086.9, 1282.4),
    "gamma-terpinene": RetentionIndex("gamma-terpinene", 1059.7, 1245.0),
    "alpha-thujene": RetentionIndex("alpha-thujene", 927.8, 1026.6),
    "borneol": RetentionIndex(
        "borneol", 1166.2, 1699.6,
        note_ko="문헌값은 endo-보르네올 racemic(CAS 507-70-0) 기준입니다.",
        cas_used="507-70-0",
    ),
    "alpha-cadinol": RetentionIndex("alpha-cadinol", 1651.9, 2227.3),
    "alpha-muurolol": RetentionIndex("alpha-muurolol", 1642.9, 2183.1),
    "alpha-phellandrene": RetentionIndex("alpha-phellandrene", 1004.1, 1167.7),
    "beta-phellandrene": RetentionIndex("beta-phellandrene", 1030.0, 1209.3),
}

BOUNDARY_KO = (
    "머무름 지수(RI)는 컬럼 상(5% 페닐 메틸실리콘·폴리에틸렌글리콜), 필름 두께, 온도 프로그램, "
    "운반 기체와 유속에 따라 달라지며 공개 문헌값 사이에도 ±10~30 정도 흩어집니다. "
    "여기 값은 단일 공개 편집물의 컬럼 계열별 평균값이고, 이 연구실에서 측정한 값이 아닙니다. "
    "RI 일치는 동정을 뒷받침하는 보조 근거일 뿐이며, 질량 스펙트럼 라이브러리 일치·정품 표준품 동시주입·"
    "공용출 확인을 대체하지 않습니다. 기준표에 없는 분자는 '문헌값 없음'으로 남기고 추정하지 않습니다."
)


def normalise_column(column: str | None) -> str:
    """Map a column name ('DB-5', 'HP-5', 'wax', 'PEG'…) to ``db5`` or ``wax``."""
    key = str(column or "").strip().lower().replace("_", " ")
    key = " ".join(key.replace("(", " ").replace(")", " ").split())
    if key in _COLUMN_ALIASES:
        return _COLUMN_ALIASES[key]
    if "wax" in key or "peg" in key or "polar" in key:
        return "wax"
    if "5" in key or "hp" in key or "db" in key:
        return "db5"
    raise KeyError(f"unknown RI column {column!r}; use 'db5' or 'wax'")


def reference(molecule_id: str) -> RetentionIndex | None:
    return RETENTION_INDEX.get(molecule_id)


def value(molecule_id: str, column: str = "db5") -> float | None:
    entry = RETENTION_INDEX.get(molecule_id)
    return entry.value(column) if entry else None


def _status(delta: float | None) -> str:
    if delta is None:
        return "no_ref"
    d = abs(delta)
    if d <= RI_VERIFIED_MAX:
        return "verified"
    if d <= RI_CAUTION_MAX:
        return "caution"
    return "mismatch"


def verify(molecule_id: str, ri_value: float | int | str | None,
           column: str = "db5") -> dict[str, Any]:
    """Compare one measured RI with the literature reference on one column class."""
    col = normalise_column(column)
    entry = RETENTION_INDEX.get(molecule_id)
    ref = entry.value(col) if entry else None
    try:
        given = float(ri_value) if ri_value is not None else None
    except (TypeError, ValueError):  # pragma: no cover - defensive
        given = None
    if given is None:
        return {
            "column": col, "column_label_ko": COLUMN_LABELS_KO[col],
            "input_ri": None, "ref_ri": ref, "ri_delta": None,
            "ri_status": "no_ref", "ri_status_ko": STATUS_LABELS_KO["no_ref"],
            "source": SOURCE_LABEL,
        }
    delta = round(given - ref, 1) if ref is not None else None
    status = _status(delta)
    out: dict[str, Any] = {
        "column": col,
        "column_label_ko": COLUMN_LABELS_KO[col],
        "input_ri": round(given, 1),
        "ref_ri": ref,
        "ri_delta": delta,
        "ri_status": status,
        "ri_status_ko": STATUS_LABELS_KO[status],
        "ri_status_description_ko": STATUS_DESCRIPTION_KO[status],
        "source": SOURCE_LABEL,
        "doi": SOURCE_DOI,
    }
    if entry is not None and entry.note_ko:
        out["ref_note_ko"] = entry.note_ko
    return out


def candidates(ri_value: float | int | str | None, column: str = "db5",
               window: float = RI_CANDIDATE_WINDOW, limit: int = 3) -> list[dict[str, Any]]:
    """Library molecules whose literature RI lies within ±``window`` (nearest first)."""
    col = normalise_column(column)
    try:
        given = float(ri_value) if ri_value is not None else None
    except (TypeError, ValueError):  # pragma: no cover - defensive
        given = None
    if given is None:
        return []
    hits: list[dict[str, Any]] = []
    for mid, entry in RETENTION_INDEX.items():
        ref = entry.value(col)
        if ref is None:
            continue
        delta = round(given - ref, 1)
        if abs(delta) > window:
            continue
        m = mol_lib.get(mid)
        hits.append({
            "id": mid,
            "name": m.name,
            "name_ko": m.name_ko,
            "note": m.note,
            "note_label_ko": mol_lib.NOTE_LABELS_KO[m.note],
            "ref_ri": ref,
            "ri_delta": delta,
            "distance": round(abs(delta), 1),
            "column": col,
            "column_label_ko": COLUMN_LABELS_KO[col],
        })
    hits.sort(key=lambda h: (h["distance"], h["name"]))
    return hits[:max(0, int(limit))]


def table_rows() -> list[dict[str, Any]]:
    """The full reference table, for the METHOD panel and the JSON bundle."""
    return [RETENTION_INDEX[m.id].as_dict() for m in mol_lib.MOLECULES
            if m.id in RETENTION_INDEX]


def coverage() -> dict[str, Any]:
    total = len(mol_lib.MOLECULES)
    with_db5 = sum(1 for m in mol_lib.MOLECULES if value(m.id, "db5") is not None)
    with_wax = sum(1 for m in mol_lib.MOLECULES if value(m.id, "wax") is not None)
    return {
        "molecules": total,
        "with_db5": with_db5,
        "with_wax": with_wax,
        "without_reference": sorted(m.id for m in mol_lib.MOLECULES
                                    if value(m.id, "db5") is None and value(m.id, "wax") is None),
        "source": SOURCE_LABEL,
        "doi": SOURCE_DOI,
    }


def status_summary(checks: list[dict[str, Any]]) -> dict[str, int]:
    """Counts of RI verdicts across a set of verification dicts."""
    out = {"verified": 0, "caution": 0, "mismatch": 0, "no_ref": 0}
    for check in checks:
        status = check.get("ri_status")
        if status in out:
            out[status] += 1
    return out


def as_dict() -> dict[str, Any]:
    return {
        "source": SOURCE_LABEL,
        "doi": SOURCE_DOI,
        "columns": [{"id": c, "label_ko": COLUMN_LABELS_KO[c],
                     "detail_ko": SOURCE_DETAIL_KO[c]} for c in COLUMN_ORDER],
        "thresholds": {"verified_max": RI_VERIFIED_MAX, "caution_max": RI_CAUTION_MAX,
                       "candidate_window": RI_CANDIDATE_WINDOW},
        "status_labels": dict(STATUS_LABELS_KO),
        "boundary_ko": BOUNDARY_KO,
        "coverage": coverage(),
        "entries": table_rows(),
    }
