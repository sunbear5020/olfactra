"""OLFACTRA GCMS — read a GC-MS composition table and rebuild it as a blend.

What this module does
---------------------
1. **Parse** a chromatogram composition table (CSV / TSV / pasted text / JSON):
   a component name is required, CAS number, PubChem CID, retention time and
   ester/area % are optional.  Area % (or concentration %) is the weight the
   composition carries; without such a column nothing can be reconstructed, so
   the parser says so instead of guessing.
2. **Match** every component to the public OLFACTRA molecule library by PubChem
   CID first, then CAS number, then name (with a documented synonym table).
   Coverage is reported two ways — share of components and share of the
   chromatogram area — and every unmatched peak is listed with its area, never
   silently dropped and never filled in with a look-alike molecule.
3. **Reconstruct** the blend: the matched shares are renormalised and used as a
   weighted sum over the library's heuristic odour-family vectors, the note
   pyramid (top/middle/base) and the volatility index, plus measured
   single-molecule pleasantness where Pyrfume has it (shown with its coverage).
4. **Gate** the result through :mod:`olfactra_core.studio`: the reconstructed
   composition is placed in a chosen product type at a chosen load, and each
   material is judged against its working ceiling.  ``to_studio_formula()``
   returns that STUDIO formula directly so the workbench and the CLI can carry
   the GC-MS result into the blender in one step.
5. **(0.4.0) Cross-check retention indices.**  When the table carries an RI
   column (``RI``, ``RI_DB5``, ``RI_WAX``, ``Kovats``, ``LRI``), every matched
   component is compared with the public literature value on the chosen column
   class (:mod:`olfactra_core.retention`) and gets ``ri_delta`` / ``ri_status``.
   A peak that stays **unmatched** but has an RI gets up to three neighbour
   *candidates* (±30 RI units) — shown as candidates, never substituted.

Honesty rules kept here
-----------------------
* **RI agreement is support, not identity.**  A matching retention index is one
  more piece of evidence, not proof: the same molecule can shift by tens of
  units with column and programme, and isomers can coincide on one column.  A
  peak whose RI is far off keeps its library match **and** the mismatch label
  (or, if unmatched, its candidates) — the reader decides.
* **Area % is not mass %.**  A GC-MS area % is a detector-response share unless
  response factors are applied; it is a *measured* instrument output, but it is
  not a gravimetric composition.  Every report says this next to the numbers.
* **Matched-area coverage is stated, not hidden.**  A reconstruction of 61 % of
  the chromatogram is a partial blend, and the thresholds in the output say so.
* **Unmatched is a result.**  A peak that the library does not hold stays in the
  table as unmatched, with its area and the reason (no CID / no CAS / no name in
  library).  It is not mapped to the nearest similar terpene.
* **The reconstruction is a candidate composition**, not a reconstruction of how
  the oil smells: mixtures are not the sum of their parts (masking, synergy,
  adaptation), and the odour-family weights are a curated heuristic.
"""
from __future__ import annotations

import csv
import io
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from . import __version__, compare, molecule as mol_lib, provenance, pyrfume, retention, studio

#: recognised header names per field, compared after :func:`_norm_key`
COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "name": (
        "name", "compound", "compound name", "compound_name", "component", "analyte",
        "substance", "chemical", "성분", "성분명", "물질", "물질명", "이름", "화합물",
    ),
    "cas": ("cas", "cas no", "cas_no", "cas number", "casnumber", "cas #", "cas번호", "cas 등록번호"),
    "cid": ("cid", "pubchem", "pubchem cid", "pubchem_cid", "pubchem id", "pubchem번호"),
    "area_pct": (
        "area", "area pct", "area_pct", "area percent", "area %", "area%", "peak area",
        "relative area", "면적", "면적%", "면적비", "피크면적",
    ),
    "concentration_pct": (
        "concentration", "concentration pct", "concentration_pct", "concentration %",
        "conc", "conc pct", "conc_pct", "percent", "pct", "relative pct", "relative_pct",
        "content", "composition", "조성", "조성비", "함량", "농도", "비율", "%",
    ),
    "rt_min": (
        "rt", "rt min", "rt_min", "retention time", "retention_time", "retention time min",
        "r.t.", "r.t", "머무름시간", "체류시간",
    ),
    "ri": (
        "ri", "ri kovats", "ri (kovats)", "retention index", "retention_index", "ri index",
        "kovats", "kovats index", "kovats ri", "ki", "lri", "머무름지수", "머무름 지수",
        "리텐션인덱스", "리텐션 인덱스", "보유지수", "유지지수",
    ),
    "ri_db5": (
        "ri db5", "ri_db5", "ri db 5", "ri db-5", "ri_db-5", "db5 ri", "db-5 ri", "db 5 ri",
        "ri hp5", "ri_hp5", "ri hp-5", "ri hp 5", "hp5 ri", "ri se54", "ri dims5p",
        "kovats db5", "lri db5", "lri_db5", "ri 비극성", "비극성 ri",
    ),
    "ri_wax": (
        "ri wax", "ri_wax", "ri dbwax", "ri db wax", "ri db-wax", "ri_db-wax", "db-wax ri",
        "dbwax ri", "wax ri", "ri peg", "ri_peg", "peg ri", "ri innowax", "ri carbowax",
        "kovats wax", "lri wax", "lri_wax", "ri 극성", "극성 ri",
    ),
}

#: fields that carry a retention index and the column class each one means
RI_FIELDS: dict[str, str] = {"ri_db5": "db5", "ri_wax": "wax"}


def _norm_key(text: str) -> str:
    """Normalise a header cell: lower case, single spaces, strip units/brackets."""
    s = str(text or "").strip().lower()
    s = s.replace("（", "(").replace("）", ")").replace("［", "[").replace("］", "]")
    s = re.sub(r"[\[\]()]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    # a trailing unit marker is not part of the name: "함량 (%)" → "함량"
    return re.sub(r"\s*%\s*$", "", s).strip()


#: header text → canonical field, built once
_ALIAS_LOOKUP: dict[str, str] = {}
for _field, _names in COLUMN_ALIASES.items():
    for _name in _names:
        _ALIAS_LOOKUP[_norm_key(_name)] = _field


# --------------------------------------------------------------------- synonyms
#: Public/trivial GC-MS names mapped to a library id.
#:
#: Only names that denote the *same* compound are listed.  Isomer families whose
#: members differ in the library (α- vs β-pinene, geranial vs neral, α- vs
#: β-ionone) are **not** collapsed: a bare "pinene" or "ionone" stays unmatched
#: so the reader is not handed a compound the sample may not contain.  The two
#: documented exceptions carry ``isomer_note`` and are reported as such:
#: citral is by definition the geranial + neral mixture, and "caryophyllene"
#: in essential-oil chromatograms means β-caryophyllene.
SYNONYMS: dict[str, tuple[str, str]] = {
    # key: (molecule id, note shown in the report)
    "pinene alpha": ("alpha-pinene", ""),
    "alpha pinene": ("alpha-pinene", ""),
    "a pinene": ("alpha-pinene", ""),
    "2 pinene": ("alpha-pinene", ""),
    "pinene beta": ("beta-pinene", ""),
    "beta pinene": ("beta-pinene", ""),
    "b pinene": ("beta-pinene", ""),
    "nopinene": ("beta-pinene", ""),
    "limonene": ("limonene", ""),
    "d limonene": ("limonene", "거울상 이름(d-)은 조성에서 같은 분자로 셉니다"),
    "l limonene": ("limonene", "거울상 이름(l-)은 조성에서 같은 분자로 셉니다"),
    "dipentene": ("limonene", ""),
    "myrcene": ("myrcene", ""),
    "beta myrcene": ("myrcene", ""),
    "7 methyl 3 methylene 1 6 octadiene": ("myrcene", ""),
    "terpinene alpha": ("alpha-terpinene", ""),
    "alpha terpinene": ("alpha-terpinene", ""),
    "terpinene gamma": ("gamma-terpinene", ""),
    "gamma terpinene": ("gamma-terpinene", ""),
    "g terpinene": ("gamma-terpinene", ""),
    "camphene": ("camphene", ""),
    "dl camphene": ("camphene", "거울상·라세미 이름(dl-)은 같은 분자로 셉니다"),
    "3 carene": ("3-carene", ""),
    "delta 3 carene": ("3-carene", "문헌의 3-carene은 δ-3-카렌(CAS 13466-78-9)입니다"),
    "terpinolene": ("terpinolene", ""),
    "alpha thujene": ("alpha-thujene", ""),
    "a thujene": ("alpha-thujene", ""),
    "thujene": ("alpha-thujene", "정유 크로마토그램의 thujene은 α-투젠으로 봅니다"),
    "borneol": ("borneol", ""),
    "dl borneol": ("borneol", "거울상·라세미 이름(dl-)은 같은 분자로 셉니다"),
    "endo borneol": ("borneol", ""),
    "l borneol": ("borneol", ""),
    "alpha cadinol": ("alpha-cadinol", ""),
    "a cadinol": ("alpha-cadinol", ""),
    "alpha muurolol": ("alpha-muurolol", ""),
    "a muurolol": ("alpha-muurolol", ""),
    "alpha phellandrene": ("alpha-phellandrene", ""),
    "a phellandrene": ("alpha-phellandrene", ""),
    "beta phellandrene": ("beta-phellandrene", ""),
    "b phellandrene": ("beta-phellandrene", ""),
    "sabinene": ("sabinene", ""),
    "linalool": ("linalool", ""),
    "linalol": ("linalool", ""),
    "beta linalool": ("linalool", ""),
    "3 7 dimethyl 1 6 octadien 3 ol": ("linalool", ""),
    "linalyl acetate": ("linalyl acetate", ""),
    "3 7 dimethyl 1 6 octadien 3 yl acetate": ("linalyl acetate", ""),
    "geraniol": ("geraniol", ""),
    "beta geraniol": ("geraniol", ""),
    "citronellol": ("citronellol", ""),
    "beta citronellol": ("citronellol", ""),
    "dl citronellol": ("citronellol", ""),
    "citral": ("citral", ""),
    "geranial": ("citral", "citral은 geranial+neral의 혼합 명칭입니다"),
    "neral": ("citral", "citral은 geranial+neral의 혼합 명칭입니다"),
    "citral a": ("citral", "citral은 geranial+neral의 혼합 명칭입니다"),
    "citral b": ("citral", "citral은 geranial+neral의 혼합 명칭입니다"),
    "terpineol alpha": ("alpha-terpineol", ""),
    "alpha terpineol": ("alpha-terpineol", ""),
    "terpinen 4 ol": ("terpinen-4-ol", ""),
    "4 terpineol": ("terpinen-4-ol", ""),
    "terpinen 4 ol 4 terpineol": ("terpinen-4-ol", ""),
    "cineole": ("eucalyptol", "1,8-시네올의 통칭"),
    "1 8 cineole": ("eucalyptol", ""),
    "1,8 cineole": ("eucalyptol", ""),
    "eucalyptol": ("eucalyptol", ""),
    "cajeputol": ("eucalyptol", ""),
    "camphor": ("camphor", ""),
    "dl camphor": ("camphor", ""),
    "fenchone": ("fenchone", ""),
    "d fenchone": ("fenchone", ""),
    "bornyl acetate": ("bornyl acetate", ""),
    "l bornyl acetate": ("bornyl acetate", ""),
    "endo bornyl acetate": ("bornyl acetate", ""),
    "caryophyllene": ("beta-caryophyllene", "정유 크로마토그램의 caryophyllene은 β-카리오필렌으로 봅니다"),
    "beta caryophyllene": ("beta-caryophyllene", ""),
    "b caryophyllene": ("beta-caryophyllene", ""),
    "trans caryophyllene": ("beta-caryophyllene", ""),
    "humulene": ("alpha-humulene", ""),
    "alpha humulene": ("alpha-humulene", ""),
    "santalol": ("alpha-santalol", ""),
    "alpha santalol": ("alpha-santalol", ""),
    "patchoulol": ("patchoulol", ""),
    "patchouli alcohol": ("patchoulol", ""),
    "cedrol": ("cedrol", ""),
    "cedarwood alcohol": ("cedrol", ""),
    "cedrene": ("alpha-cedrene", "정유 크로마토그램의 cedrene은 α-세드렌으로 봅니다"),
    "alpha cedrene": ("alpha-cedrene", ""),
    "copaene": ("alpha-copaene", ""),
    "alpha copaene": ("alpha-copaene", ""),
    "germacrene d": ("germacrene-d", ""),
    "germacrene-d": ("germacrene-d", ""),
    "cadinene": ("delta-cadinene", "정유 크로마토그램의 cadinene은 δ-카디넨으로 봅니다"),
    "delta cadinene": ("delta-cadinene", ""),
    "bisabolol": ("alpha-bisabolol", ""),
    "alpha bisabolol": ("alpha-bisabolol", ""),
    "muscone": ("muscone", ""),
    "benzyl acetate": ("benzyl acetate", ""),
    "phenylethyl alcohol": ("phenylethyl alcohol", ""),
    "phenethyl alcohol": ("phenylethyl alcohol", ""),
    "2 phenylethanol": ("phenylethyl alcohol", ""),
    "2 phenylethyl alcohol": ("phenylethyl alcohol", ""),
    "benzeneethanol": ("phenylethyl alcohol", ""),
    "cis jasmone": ("cis-jasmone", ""),
    "beta ionone": ("beta-ionone", ""),
    "methyl anthranilate": ("methyl anthranilate", ""),
    "methyl 2 aminobenzoate": ("methyl anthranilate", ""),
    "vanillin": ("vanillin", ""),
    "4 hydroxy 3 methoxybenzaldehyde": ("vanillin", ""),
    "coumarin": ("coumarin", ""),
    "1 2 benzopyrone": ("coumarin", ""),
    "eugenol": ("eugenol", ""),
    "4 allyl 2 methoxyphenol": ("eugenol", ""),
    "cinnamaldehyde": ("cinnamaldehyde", ""),
    "trans cinnamaldehyde": ("cinnamaldehyde", ""),
    "3 phenyl 2 propenal": ("cinnamaldehyde", ""),
    "benzyl benzoate": ("benzyl benzoate", ""),
    "guaiacol": ("guaiacol", ""),
    "2 methoxyphenol": ("guaiacol", ""),
    "o methoxyphenol": ("guaiacol", ""),
    "gamma decalactone": ("gamma-decalactone", ""),
    "cis 3 hexen 1 ol": ("cis-3-hexen-1-ol", ""),
    "cis 3 hexenol": ("cis-3-hexen-1-ol", ""),
    "z 3 hexen 1 ol": ("cis-3-hexen-1-ol", ""),
    "leaf alcohol": ("cis-3-hexen-1-ol", ""),
    "hinokitiol": ("hinokitiol", ""),
    "beta thujaplicin": ("hinokitiol", ""),
    "4 isopropyltropolone": ("hinokitiol", ""),
    "methyl salicylate": ("methyl salicylate", ""),
    "2 hydroxybenzoic acid methyl ester": ("methyl salicylate", ""),
}

#: stereo/racemic prefixes that do not change which library molecule it is
_STEREO_PREFIX = re.compile(r"^(?:\(\s*(?:\d+)?[rs]\s*\)|\(?[+\-±]\)?|dl|d|l|rac)-\s*", re.IGNORECASE)

_GREEK = {"α": "alpha", "β": "beta", "γ": "gamma", "δ": "delta", "ε": "epsilon", "ω": "omega"}


def normalize_name(text: str) -> str:
    """Lower-case, expand Greek letters, drop punctuation and stereo prefixes.

    Kept deliberately simple: the result must either equal a library name/id, a
    Korean name or a key of :data:`SYNONYMS`.  Anything else stays unmatched.
    """
    s = str(text or "").strip().lower()
    for greek, word in _GREEK.items():
        s = s.replace(greek, f" {word} ")
    s = s.replace("–", "-").replace("—", "-").replace("−", "-").replace("’", "'")
    for _ in range(3):  # "(1R)-(+)-α-pinene" carries two prefixes
        s, n = _STEREO_PREFIX.subn("", s, count=1)
        if not n:
            break
    s = re.sub(r"[^0-9a-z가-힣]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


@dataclass(frozen=True)
class Component:
    raw_name: str
    name: str
    value_pct: float
    cas: str | None = None
    cid: int | None = None
    rt_min: float | None = None
    row: int = 0
    ri: float | None = None
    ri_column: str | None = None     # db5 | wax — the column class the RI belongs to

    def as_dict(self) -> dict[str, Any]:
        return {
            "raw_name": self.raw_name, "name": self.name, "cas": self.cas,
            "cid": self.cid, "value_pct": round(self.value_pct, 4),
            "rt_min": self.rt_min, "ri": self.ri, "ri_column": self.ri_column,
            "row": self.row,
        }


@dataclass
class GcmsDataset:
    """One parsed composition table."""

    components: list[Component]
    basis: str                       # area_pct | concentration_pct | none
    label: str = ""
    source: str = ""
    metadata: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    columns: dict[str, str] = field(default_factory=dict)
    ri_column: str = "db5"        # column class a bare RI column is read against

    @property
    def total_value(self) -> float:
        return sum(c.value_pct for c in self.components)

    @property
    def basis_label_ko(self) -> str:
        return {
            "area_pct": "피크 면적 % (검출기 응답 기준)",
            "concentration_pct": "농도 %",
        }.get(self.basis, "—")

    def as_dict(self) -> dict[str, Any]:
        return {
            "label": self.label, "source": self.source, "basis": self.basis,
            "basis_label_ko": self.basis_label_ko,
            "total_components": len(self.components),
            "total_value": round(self.total_value, 3),
            "metadata": list(self.metadata), "notes": list(self.notes),
            "columns": dict(self.columns),
            "ri_column": self.ri_column,
            "ri_column_label_ko": retention.COLUMN_LABELS_KO.get(self.ri_column, self.ri_column),
            "components_with_ri": sum(1 for c in self.components if c.ri is not None),
            "components": [c.as_dict() for c in self.components],
        }


# ------------------------------------------------------------------- parsing
_NUMBER = re.compile(r"[-+]?\d+(?:[.,]\d+)?")


def _to_float(text: Any) -> float | None:
    if text is None:
        return None
    s = str(text).strip().replace("\u00a0", " ")
    if not s:
        return None
    s = s.replace("%", "").replace(" ", "")
    m = _NUMBER.search(s)
    if not m:
        return None
    raw = m.group(0)
    # 12,3 (decimal comma) vs 1,234 (thousands) — only the first is plausible here
    if "," in raw and "." not in raw:
        head, _, tail = raw.partition(",")
        raw = f"{head}.{tail}" if len(tail) <= 3 else raw.replace(",", "")
    try:
        return float(raw)
    except ValueError:  # pragma: no cover - regex guarantees a number
        return None


def _to_int(text: Any) -> int | None:
    v = _to_float(text)
    return int(v) if v is not None and float(v).is_integer() else None


def _detect_delimiter(header: str) -> str:
    counts = {",": header.count(","), ";": header.count(";"), "\t": header.count("\t")}
    best = max(counts, key=lambda k: counts[k])
    if counts[best]:
        return best
    if re.search(r"\s{2,}", header):
        return "multi-space"
    return ","


def _split_row(line: str, delimiter: str) -> list[str]:
    if delimiter == "multi-space":
        return [p for p in re.split(r"\s{2,}", line.strip()) if p != ""]
    return next(csv.reader([line], delimiter=delimiter))


def _header_map(cells: Sequence[str]) -> dict[int, str]:
    out: dict[int, str] = {}
    for i, cell in enumerate(cells):
        key = _norm_key(cell)
        field_name = _ALIAS_LOOKUP.get(key)
        if field_name and field_name not in out.values():
            out[i] = field_name
    return out


def _metadata_value(metadata: Sequence[str], key: str) -> str:
    for line in metadata:
        if ":" in line:
            k, v = line.split(":", 1)
            if k.strip().lower() == key:
                return v.strip()
    return ""


def parse_table(text: str, *, label: str = "", source: str = "",
                column: str = "db5") -> GcmsDataset:
    """Parse a CSV / TSV / pasted GC-MS composition table.

    Handles a preamble of ``#`` comment lines (instrument methods, a dataset
    title), blank lines, ``%`` signs, decimal commas and rows whose name is
    ``total``/``합계``.  Raises :class:`ValueError` when no component-name column
    or no percentage column exists, because a composition without a weight is not
    a composition.

    ``column`` names the stationary phase a bare ``RI``/``Kovats``/``LRI`` column
    was measured on (``"db5"`` or ``"wax"``); a table that carries ``RI_DB5`` or
    ``RI_WAX`` overrides it per row.
    """
    ri_column_default = retention.normalise_column(column)
    raw = str(text or "").replace("\ufeff", "")
    lines = raw.splitlines()
    metadata: list[str] = []
    notes: list[str] = []
    header_index = -1
    delimiter = ","
    header_cells: list[str] = []
    colmap: dict[int, str] = {}

    for i, line in enumerate(lines):
        s = line.strip()
        if not s:
            continue
        if s.startswith("#"):
            metadata.append(s.lstrip("#").strip())
            continue
        delim = _detect_delimiter(s)
        cells = _split_row(s, delim)
        mapping = _header_map(cells)
        if "name" in mapping.values() and (
            "area_pct" in mapping.values() or "concentration_pct" in mapping.values()
        ):
            header_index, delimiter, header_cells, colmap = i, delim, cells, mapping
            break
        if len(cells) > 1:
            notes.append(f"{i + 1}행은 머리글로 읽지 않았습니다: {' | '.join(cells[:6])}")

    if header_index < 0:
        raise ValueError(
            "성분명 열과 조성(%) 열을 찾지 못했습니다. 첫 줄에 name/compound(또는 성분명)와 "
            "area_pct/percent(또는 함량 %) 열이 있어야 합니다."
        )

    name_idx = next(i for i, f in colmap.items() if f == "name")
    area_idx = next((i for i, f in colmap.items() if f == "area_pct"), None)
    conc_idx = next((i for i, f in colmap.items() if f == "concentration_pct"), None)
    cas_idx = next((i for i, f in colmap.items() if f == "cas"), None)
    cid_idx = next((i for i, f in colmap.items() if f == "cid"), None)
    rt_idx = next((i for i, f in colmap.items() if f == "rt_min"), None)
    ri_idx = next((i for i, f in colmap.items() if f == "ri"), None)
    ri_db5_idx = next((i for i, f in colmap.items() if f == "ri_db5"), None)
    ri_wax_idx = next((i for i, f in colmap.items() if f == "ri_wax"), None)
    value_idx = area_idx if area_idx is not None else conc_idx
    basis = "area_pct" if area_idx is not None else "concentration_pct"
    if area_idx is not None and conc_idx is not None:
        notes.append("면적(%)과 농도(%) 열이 모두 있어 면적(%)을 조성 기준으로 사용했습니다.")

    components: list[Component] = []
    for i in range(header_index + 1, len(lines)):
        s = lines[i].strip()
        if not s or s.startswith("#"):
            continue
        cells = _split_row(lines[i], delimiter)
        if len(cells) <= name_idx:
            notes.append(f"{i + 1}행: 열 수가 부족해 건너뛰었습니다.")
            continue
        name = cells[name_idx].strip()
        if not name:
            continue
        if normalize_name(name) in ("total", "total ion", "sum", "합계", "총계", "합"):
            notes.append(f"{i + 1}행 합계 표기는 성분으로 세지 않았습니다: {name} = {cells[value_idx] if len(cells) > value_idx else ''}")
            continue
        value = _to_float(cells[value_idx]) if len(cells) > value_idx else None
        if value is None:
            notes.append(f"{i + 1}행 '{name}': 조성 값을 읽지 못해 제외했습니다.")
            continue
        if value <= 0:
            notes.append(f"{i + 1}행 '{name}': 조성 {value:g}%는 0 이하라 제외했습니다.")
            continue
        ri_value: float | None = None
        ri_col: str | None = None
        for field_name, idx in (("ri_db5", ri_db5_idx), ("ri_wax", ri_wax_idx), ("ri", ri_idx)):
            if idx is None or len(cells) <= idx:
                continue
            candidate = _to_float(cells[idx])
            if candidate is not None and candidate > 0:
                ri_value = candidate
                ri_col = RI_FIELDS.get(field_name) or ri_column_default
                break
        components.append(Component(
            raw_name=name,
            name=re.sub(r"\s+", " ", name).strip(),
            value_pct=value,
            cas=cells[cas_idx].strip() if cas_idx is not None and len(cells) > cas_idx and cells[cas_idx].strip() else None,
            cid=_to_int(cells[cid_idx]) if cid_idx is not None and len(cells) > cid_idx else None,
            rt_min=_to_float(cells[rt_idx]) if rt_idx is not None and len(cells) > rt_idx else None,
            row=i + 1,
            ri=ri_value,
            ri_column=ri_col,
        ))

    if not components:
        raise ValueError("성분 행을 하나도 읽지 못했습니다 (성분명·조성 값을 확인하세요).")

    label = label or _metadata_value(metadata, "dataset")

    total = sum(c.value_pct for c in components)
    if abs(total - 100.0) > 2.0:
        notes.append(
            f"입력 조성 합계가 {total:.2f}%입니다 — 재구성에서는 매칭된 성분끼리 100%로 다시 정규화합니다."
        )
    return GcmsDataset(
        components=components,
        basis=basis,
        label=label,
        source=source,
        metadata=metadata,
        notes=notes,
        columns={v: header_cells[k].strip() for k, v in colmap.items()},
        ri_column=ri_column_default,
    )


def parse_json(payload: str | bytes | Mapping | Sequence, *, label: str = "",
               source: str = "", column: str = "db5") -> GcmsDataset:
    """Parse the JSON shape of a composition: a list of rows or a name→% map."""
    ri_column_default = retention.normalise_column(column)
    data = json.loads(payload) if isinstance(payload, (str, bytes)) else payload
    meta: list[str] = []
    if isinstance(data, Mapping):
        if "components" in data:
            label = label or str(data.get("label") or data.get("dataset") or "")
            for key in ("note", "notes", "description", "method"):
                if data.get(key):
                    meta.append(f"{key}: {data[key]}")
            rows = data["components"]
        else:
            rows = [{"name": k, "area_pct": v} for k, v in data.items()]
    elif isinstance(data, Sequence):
        rows = list(data)
    else:
        raise ValueError("JSON은 성분 목록이거나 {'components': [...]} 형태여야 합니다.")

    components: list[Component] = []
    notes: list[str] = []
    basis = "none"
    for i, row in enumerate(rows, start=1):
        if not isinstance(row, Mapping):
            notes.append(f"{i}번째 항목이 객체가 아니어서 제외했습니다.")
            continue
        norm = {_norm_key(k): v for k, v in row.items()}
        name = None
        for key in COLUMN_ALIASES["name"]:
            if norm.get(_norm_key(key)) not in (None, ""):
                name = str(norm[_norm_key(key)]).strip()
                break
        if not name:
            notes.append(f"{i}번째 항목에 성분명이 없어 제외했습니다.")
            continue
        value = None
        for field_name in ("area_pct", "concentration_pct"):
            for key in COLUMN_ALIASES[field_name]:
                v = _to_float(norm.get(_norm_key(key)))
                if v is not None:
                    value = v
                    if basis == "none":
                        basis = field_name
                    break
            if value is not None:
                break
        if value is None or value <= 0:
            notes.append(f"'{name}': 조성 값을 읽지 못해 제외했습니다.")
            continue
        cas = None
        for key in COLUMN_ALIASES["cas"]:
            v = norm.get(_norm_key(key))
            if v:
                cas = str(v).strip()
                break
        cid = None
        for key in COLUMN_ALIASES["cid"]:
            cid = _to_int(norm.get(_norm_key(key)))
            if cid is not None:
                break
        rt = None
        for key in COLUMN_ALIASES["rt_min"]:
            rt = _to_float(norm.get(_norm_key(key)))
            if rt is not None:
                break
        ri = None
        ri_col = None
        for field_name in ("ri_db5", "ri_wax", "ri"):
            for key in COLUMN_ALIASES[field_name]:
                v = _to_float(norm.get(_norm_key(key)))
                if v is not None and v > 0:
                    ri = v
                    ri_col = RI_FIELDS.get(field_name) or ri_column_default
                    break
            if ri is not None:
                break
        components.append(Component(raw_name=name, name=name, value_pct=value, cas=cas, cid=cid,
                                    rt_min=rt, row=i, ri=ri, ri_column=ri_col))
    if not components:
        raise ValueError("JSON에서 성분을 하나도 읽지 못했습니다.")
    return GcmsDataset(components=components, basis=basis, label=label, source=source,
                       metadata=meta, notes=notes, ri_column=ri_column_default)


def load(path: str | Path, *, label: str = "", column: str = "db5") -> GcmsDataset:
    """Read a composition file (.json parsed as JSON, anything else as a table)."""
    p = Path(path)
    text = p.read_text(encoding="utf-8-sig")
    if p.suffix.lower() == ".json":
        ds = parse_json(text, label=label, source=str(p), column=column)
    else:
        ds = parse_table(text, label=label, source=str(p), column=column)
    ds.label = ds.label or p.stem
    return ds


# ------------------------------------------------------------------- matching
def _cas_key(cas: str | None) -> str | None:
    if not cas:
        return None
    digits = re.sub(r"[^0-9]", "", cas)
    if len(digits) < 5:
        return None
    return digits


_CAS_INDEX: dict[str, str] = {}
_CID_INDEX: dict[int, str] = {}
_NAME_INDEX: dict[str, str] = {}


def _build_indexes() -> None:
    if _CAS_INDEX:
        return
    for m in mol_lib.MOLECULES:
        key = _cas_key(m.cas)
        if key:
            _CAS_INDEX.setdefault(key, m.id)
        if m.pubchem_cid:
            _CID_INDEX.setdefault(int(m.pubchem_cid), m.id)
        for alias in (m.id, m.name, m.name_ko):
            _NAME_INDEX.setdefault(normalize_name(alias), m.id)
    for key, (mid, _note) in SYNONYMS.items():
        _NAME_INDEX.setdefault(normalize_name(key), mid)


@dataclass
class ComponentMatch:
    component: Component
    molecule_id: str | None = None
    method: str = "none"          # cid | cas | name | synonym | none
    identity: str | None = None   # measured (CID/CAS) | derived (name)
    note_ko: str = ""
    reason_ko: str = ""
    ri_check: dict[str, Any] | None = None
    ri_candidates: list[dict[str, Any]] = field(default_factory=list)

    @property
    def matched(self) -> bool:
        return self.molecule_id is not None

    def as_dict(self) -> dict[str, Any]:
        base = self.component.as_dict()
        if self.matched:
            m = mol_lib.get(self.molecule_id)
            base["match"] = {
                "id": m.id, "name": m.name, "name_ko": m.name_ko, "note": m.note,
                "method": self.method,
                "method_label_ko": _METHOD_LABEL_KO.get(self.method, self.method),
                "identity": self.identity,
                "note_ko": self.note_ko,
            }
        else:
            base["match"] = {"id": None, "method": "none", "reason_ko": self.reason_ko}
        if self.ri_check:
            base["ri_check"] = dict(self.ri_check)
        if self.ri_candidates:
            base["ri_candidates"] = [dict(c) for c in self.ri_candidates]
        return base


_METHOD_LABEL_KO = {
    "cid": "CID 일치",
    "cas": "CAS 일치",
    "name": "이름 일치",
    "synonym": "동의어 일치",
    "none": "미매칭",
}


def match_component(component: Component, column: str | None = None) -> ComponentMatch:
    """Match one peak to the library: CID → CAS → name/synonym, in that order.

    A retention index, when present, is checked against the literature value of
    the matched molecule (``ri_check``) or used to propose neighbour candidates
    for an unmatched peak (``ri_candidates``).  Neither changes the match.
    """
    _build_indexes()
    col = retention.normalise_column(column or component.ri_column or "db5")
    match = _match_identity(component)
    if component.ri is not None:
        if match.matched:
            match.ri_check = retention.verify(match.molecule_id, component.ri, col)
        else:
            match.ri_candidates = retention.candidates(component.ri, col)
    return match


def _match_identity(component: Component) -> ComponentMatch:
    """CID → CAS → name lookup, without the RI cross-check."""
    if component.cid is not None:
        mid = _CID_INDEX.get(int(component.cid))
        if mid:
            return ComponentMatch(component, mid, "cid", "measured")
    if component.cas:
        mid = _CAS_INDEX.get(_cas_key(component.cas) or "")
        if mid:
            return ComponentMatch(component, mid, "cas", "measured")
    key = normalize_name(component.name)
    mid = _NAME_INDEX.get(key)
    if mid:
        note = ""
        for syn_key, (syn_mid, syn_note) in SYNONYMS.items():
            if syn_mid == mid and normalize_name(syn_key) == key and syn_note:
                note = syn_note
                break
        method = "synonym" if key not in {normalize_name(mol_lib.get(mid).id),
                                          normalize_name(mol_lib.get(mid).name),
                                          normalize_name(mol_lib.get(mid).name_ko)} else "name"
        return ComponentMatch(component, mid, method, "derived", note)
    if key in {normalize_name(m.id) for m in mol_lib.MOLECULES}:
        return ComponentMatch(component, _NAME_INDEX[key], "name", "derived")
    reason = "라이브러리에 없는 성분"
    if component.cid is not None:
        reason += f" (CID {component.cid}도 라이브러리에 없음)"
    if component.cas:
        reason += f" (CAS {component.cas}도 라이브러리에 없음)"
    return ComponentMatch(component, None, "none", None, reason_ko=reason)


def match_all(components: Iterable[Component], column: str | None = None) -> list[ComponentMatch]:
    return [match_component(c, column) for c in components]


def matching_index() -> dict[str, Any]:
    """The exact indexes :func:`match_component` uses, exported for other surfaces.

    ``tools/build_web_data.py`` ships this to the browser workbench so the static
    page matches a pasted table with the same names, CAS numbers and CIDs as the
    Python engine instead of keeping a second, drifting copy of the synonym table.
    """
    _build_indexes()
    name_index: dict[str, dict[str, str]] = {}
    for key, mid in _NAME_INDEX.items():
        own = {normalize_name(mol_lib.get(mid).id), normalize_name(mol_lib.get(mid).name),
               normalize_name(mol_lib.get(mid).name_ko)}
        note = ""
        for syn_key, (syn_mid, syn_note) in SYNONYMS.items():
            if syn_mid == mid and normalize_name(syn_key) == key and syn_note:
                note = syn_note
                break
        name_index[key] = {"id": mid, "method": "name" if key in own else "synonym", "note_ko": note}
    return {
        "aliases": {k: v for k, v in _ALIAS_LOOKUP.items() if k},
        "name": name_index,
        "cas": dict(_CAS_INDEX),
        "cid": {str(k): v for k, v in _CID_INDEX.items()},
    }


# -------------------------------------------------------------------- analysis
@dataclass
class GcmsAnalysis:
    """A parsed composition, its library match and the rebuilt blend."""

    dataset: GcmsDataset
    matches: list[ComponentMatch]
    product_type: studio.ProductType
    volume_ml: float
    load_pct: float
    shares: dict[str, float]                     # matched, renormalised to 100
    formula: studio.Formula | None
    coverage: dict[str, Any]
    composition: dict[str, Any]
    diagnosis: dict[str, Any]
    warnings: list[str] = field(default_factory=list)
    ri_summary: dict[str, Any] = field(default_factory=dict)

    # -- derived views ----------------------------------------------------
    def to_studio_formula(self, product_type: str | None = None,
                          volume_ml: float | None = None,
                          load_pct: float | None = None) -> studio.Formula:
        """Rebuild the matched composition as a STUDIO formula."""
        if not self.shares:
            raise ValueError("매칭된 성분이 없어 STUDIO 배합으로 바꿀 수 없습니다.")
        return studio.formulate(
            product_type or self.product_type.id,
            volume_ml if volume_ml is not None else self.volume_ml,
            load_pct if load_pct is not None else self.load_pct,
            self.shares,
        )

    def to_studio_accord(self) -> dict[str, float]:
        """``{molecule_id: share %}`` for the STUDIO blender."""
        return dict(self.shares)

    def unmatched(self) -> list[ComponentMatch]:
        return [m for m in self.matches if not m.matched]

    def ri_checks(self) -> list[dict[str, Any]]:
        """Every RI verdict of this analysis (matched peaks only)."""
        return [m.ri_check for m in self.matches if m.ri_check]

    def ri_candidates(self) -> list[ComponentMatch]:
        """Unmatched peaks that carry RI candidates."""
        return [m for m in self.matches if not m.matched and m.ri_candidates]

    def markdown(self, title: str | None = None) -> str:
        return _markdown(self, title=title)

    def as_dict(self, include_methodology: bool = True) -> dict[str, Any]:
        bundle: dict[str, Any] = {
            "schema_version": SCHEMA_VERSION,
            "meta": {
                "project": "OLFACTRA", "kind": "gcms_analysis",
                "version": __version__, "schema_version": SCHEMA_VERSION, "license": "MIT",
                "copyright": "Copyright (c) 2026 FEI · HEL Lab, Gyeongsang National University",
                "science_boundary": (
                    "매칭된 조성으로 향조 벡터를 가중합한 후보 조성입니다. 혼합물의 냄새를 예측하지 "
                    "않으며, 관능평가·GC-MS 재분석·안전성 평가를 대체하지 않습니다."
                ),
                "safety_boundary": provenance.BOUNDARIES["safety"],
            },
            "dataset": self.dataset.as_dict(),
            "coverage": self.coverage,
            "ri_summary": self.ri_summary,
            "components": [m.as_dict() for m in self.matches],
            "unmatched": [m.as_dict() for m in self.unmatched()],
            "composition": self.composition,
            "safety": {
                "product_type": {
                    "id": self.product_type.id, "name_ko": self.product_type.name_ko,
                    "exposure": self.product_type.exposure, "cap_scale": self.product_type.cap_scale,
                },
                "volume_ml": self.volume_ml,
                "load_pct": self.load_pct,
                "formula": self.formula.as_dict() if self.formula else None,
                "diagnosis": self.diagnosis,
            },
            "warnings": self.warnings,
            "boundaries": {**provenance.BOUNDARIES, "gcms": BOUNDARIES["gcms"],
                           "composition": BOUNDARIES["composition"], "ri": BOUNDARIES["ri"]},
        }
        if include_methodology:
            bundle["methodology"] = provenance.as_dict()
        return bundle

    def to_json(self, indent: int = 2, include_methodology: bool = True) -> str:
        return json.dumps(self.as_dict(include_methodology=include_methodology),
                          ensure_ascii=False, indent=indent)


#: document shape of the GC-MS bundle
SCHEMA_VERSION = "0.5.0"

#: minimum matched-area share before the reconstruction is called "partial"
PARTIAL_COVERAGE_PCT = 50.0

BOUNDARIES: dict[str, str] = {
    "gcms": (
        "GC-MS 조성표의 피크 면적%는 검출기 응답 기준의 상대값으로, response factor를 적용하지 "
        "않으면 질량 조성과 다릅니다. 이 도구는 입력을 그대로 받아 매칭·재구성하며, 원자료의 "
        "정확성을 보증하지 않습니다."
    ),
    "composition": (
        "재구성된 향조·노트 분포는 매칭된 성분의 휴리스틱 향조 가중치를 조성비로 가중합한 값입니다. "
        "냄새 강도나 완성된 혼합물의 향을 예측하지 않으며, 매칭되지 않은 피크는 계산에서 빠져 있어 "
        "커버리지가 낮을수록 대표성이 떨어집니다."
    ),
    "ri": retention.BOUNDARY_KO,
}


def analyze(
    data: GcmsDataset | str | Path | Mapping | Sequence,
    *,
    product_type: str = "edp",
    volume_ml: float = 50.0,
    load_pct: float | None = None,
    label: str = "",
    source: str = "",
    column: str = "db5",
) -> GcmsAnalysis:
    """Parse + match + reconstruct + safety-gate one composition.

    ``data`` is a :class:`GcmsDataset`, a file path, a table string or already
    parsed JSON.  A string is treated as a path when it exists on disk, otherwise
    as table text.  ``column`` selects the stationary phase (``"db5"`` or
    ``"wax"``) that a bare RI column belongs to.
    """
    col = retention.normalise_column(column)
    if isinstance(data, GcmsDataset):
        dataset = data
        if not dataset.ri_column:
            dataset.ri_column = col
    elif isinstance(data, (Mapping, list, tuple)):
        dataset = parse_json(data, label=label, source=source, column=col)
    else:
        text = str(data)
        p = Path(text)
        if "\n" not in text and p.exists():
            dataset = load(p, label=label, column=col)
        elif text.lstrip().startswith(("{", "[")):
            dataset = parse_json(text, label=label, source=source, column=col)
        else:
            dataset = parse_table(text, label=label, source=source, column=col)
    if label:
        dataset.label = label

    pt = studio.get_product_type(product_type)
    matches = match_all(dataset.components, col)
    matched = [m for m in matches if m.matched]

    total_value = dataset.total_value or 1.0
    matched_value = sum(m.component.value_pct for m in matched)
    by_method: dict[str, int] = {}
    for m in matched:
        by_method[m.method] = by_method.get(m.method, 0) + 1
    coverage = {
        "components_total": len(matches),
        "components_matched": len(matched),
        "components_unmatched": len(matches) - len(matched),
        "matched_pct_count": round(100.0 * len(matched) / len(matches), 1) if matches else 0.0,
        "input_total_pct": round(total_value, 3),
        "matched_area_pct": round(100.0 * matched_value / total_value, 1),
        "unmatched_area_pct": round(100.0 * (total_value - matched_value) / total_value, 1),
        "by_method": by_method,
        "by_identity": {
            "measured": sum(1 for m in matched if m.identity == "measured"),
            "derived": sum(1 for m in matched if m.identity == "derived"),
        },
    }

    shares: dict[str, float] = {}
    for m in matched:
        if not m.molecule_id:  # pragma: no cover - matched implies an id
            continue
        shares[m.molecule_id] = shares.get(m.molecule_id, 0.0) + m.component.value_pct

    ri_checks = [m.ri_check for m in matches if m.ri_check]
    candidate_peaks = [m for m in matches if not m.matched and m.ri_candidates]
    ri_counts = retention.status_summary(ri_checks)
    coverage.update({
        "components_with_ri": sum(1 for c in dataset.components if c.ri is not None),
        "ri_verified": ri_counts["verified"],
        "ri_caution": ri_counts["caution"],
        "ri_mismatch": ri_counts["mismatch"],
        "ri_no_ref": ri_counts["no_ref"],
        "ri_candidate_peaks": len(candidate_peaks),
    })
    ri_summary: dict[str, Any] = {
        "column": col,
        "column_label_ko": retention.COLUMN_LABELS_KO[col],
        "source": retention.SOURCE_LABEL,
        "doi": retention.SOURCE_DOI,
        "components_with_ri": coverage["components_with_ri"],
        "checked": len(ri_checks),
        "counts": ri_counts,
        "candidate_peaks": len(candidate_peaks),
        "candidates_offered": sum(len(m.ri_candidates) for m in candidate_peaks),
        "window": retention.RI_CANDIDATE_WINDOW,
        "thresholds": {"verified_max": retention.RI_VERIFIED_MAX,
                       "caution_max": retention.RI_CAUTION_MAX},
        "boundary_ko": retention.BOUNDARY_KO,
    }

    if shares:
        s = sum(shares.values())
        shares = {k: round(v / s * 100.0, 4) for k, v in shares.items()}

    composition: dict[str, Any] = {
        "basis": "matched_area_renormalised",
        "basis_ko": "매칭된 성분의 면적%를 100%로 재정규화한 조성",
        "materials": len(shares),
        "molecule_shares_pct": {k: round(v, 2) for k, v in shares.items()},
        "families": [],
        "note_share_pct": {},
        "mean_volatility": 0.0,
        "property_profile": {},
        "pleasantness_prior": None,
    }
    formula: studio.Formula | None = None
    diagnosis: dict[str, Any] = {}
    warnings: list[str] = []

    if shares:
        formula = studio.formulate(pt.id, volume_ml, load_pct, shares)
        frac = {k: v / 100.0 for k, v in shares.items()}
        index = {f: 0.0 for f in mol_lib.FAMILIES}
        for mid, share in frac.items():
            m = mol_lib.get(mid)
            for f in mol_lib.FAMILIES:
                index[f] += share * float(m.families.get(f, 0.0))
        index_total = sum(index.values()) or 1.0
        composition["families"] = [
            {
                "id": f, "label": mol_lib.FAMILY_LABELS_KO[f],
                "index": round(index[f], 3),
                "relative_pct": round(index[f] / index_total * 100.0, 1),
            }
            for f in sorted(mol_lib.FAMILIES, key=lambda f: index[f], reverse=True)
        ]
        note_share = {n: 0.0 for n in mol_lib.NOTES}
        volatility = 0.0
        for mid, share in frac.items():
            m = mol_lib.get(mid)
            note_share[m.note] += share
            volatility += share * m.volatility
        composition["note_share_pct"] = {n: round(v * 100.0, 1) for n, v in note_share.items()}
        composition["mean_volatility"] = round(volatility, 3)
        composition["property_profile"] = compare.property_profile(formula)
        composition["pleasantness_prior"] = pyrfume.prior(shares)
        diagnosis = studio.balance_diagnosis(formula)
        warnings.extend(formula.warnings)

    if not matched:
        warnings.append(
            "라이브러리와 일치하는 성분이 없습니다 — 매칭 규칙(CID·CAS·이름)에 없는 피크만 있습니다. "
            "조성 재구성과 안전 게이트는 계산하지 않았습니다."
        )
    elif coverage["matched_area_pct"] < PARTIAL_COVERAGE_PCT:
        warnings.append(
            f"매칭 면적이 {coverage['matched_area_pct']:.1f}%로 {PARTIAL_COVERAGE_PCT:g}% 미만입니다 — "
            "재구성된 향조·노트는 시료의 일부만 반영합니다. 미매칭 성분 목록을 보고 판단하세요."
        )
    if dataset.basis == "area_pct":
        warnings.insert(0, (
            "면적%는 검출기 응답 기준입니다 — response factor를 적용하지 않으면 질량 조성과 다를 수 있고, "
            "같은 시료라도 컬럼·검출기 조건에 따라 값이 달라집니다."
        ))
    if ri_checks:
        if ri_counts["mismatch"]:
            names = ", ".join(
                mol_lib.get(m.molecule_id).name_ko for m in matches
                if m.ri_check and m.ri_check["ri_status"] == "mismatch"
            )
            warnings.append(
                f"RI가 문헌값과 50 넘게 어긋난 성분이 {ri_counts['mismatch']}종 있습니다 ({names}) — "
                "동정을 그대로 두되 표준품 동시주입이나 다른 컬럼으로 확인하세요."
            )
        if ri_counts["no_ref"]:
            warnings.append(
                f"RI가 입력됐지만 기준표에 문헌값이 없는 성분이 {ri_counts['no_ref']}종 있습니다 — "
                "판정하지 않고 '문헌값 없음'으로 남겼습니다."
            )
    if candidate_peaks:
        warnings.append(
            f"미매칭 피크 {len(candidate_peaks)}종에 RI 근접 후보를 참고용으로 표시했습니다 — "
            "후보는 동정이 아니며, 피크는 미매칭 상태 그대로 계산에서 빠져 있습니다."
        )
    if abs(dataset.total_value - 100.0) > 2.0:
        warnings.append(f"입력 조성 합계가 {dataset.total_value:.2f}%입니다(100%가 아님).")

    return GcmsAnalysis(
        dataset=dataset, matches=matches, product_type=pt, volume_ml=float(volume_ml),
        load_pct=formula.load_pct if formula else float(load_pct if load_pct is not None else pt.load_default),
        shares=shares, formula=formula, coverage=coverage, composition=composition,
        diagnosis=diagnosis, warnings=warnings, ri_summary=ri_summary,
    )


# -------------------------------------------------------------------- markdown
def _cell(value: Any) -> str:
    return str(value).replace("|", "\\|")


def _markdown(a: GcmsAnalysis, title: str | None = None) -> str:
    ds = a.dataset
    heading = title or f"OLFACTRA GC-MS 조성 분석 — {ds.label or '시료'}"
    out: list[str] = [
        f"# {heading}",
        "",
        f"- 버전: **OLFACTRA {__version__}** · JSON schema `{SCHEMA_VERSION}` · MIT License",
        f"- 입력: {ds.label or '—'} (`{ds.source or '붙여넣기'}`) · 조성 기준: **{ds.basis_label_ko}**",
        f"- 성분 {len(ds.components)}종 · 입력 합계 {ds.total_value:.2f}%",
        f"- STUDIO 판정 기준: {a.product_type.name_ko} {a.volume_ml:g} mL · 부향률 {a.load_pct:g}%",
        (f"- RI 교차 검증: {a.ri_summary.get('column_label_ko', '—')} 기준 "
         f"{a.ri_summary.get('checked', 0)}종 확인" if a.ri_summary.get("checked") else
         "- RI 교차 검증: 입력에 RI 열이 없어 수행하지 않음"),
        "",
        "> 이 보고서는 입력 조성표를 공개 분자 라이브러리와 매칭해 **후보 조성**을 재구성한 것입니다. "
        "혼합물의 냄새를 예측하지 않으며, 관능평가·GC-MS 재분석·안전성 평가를 대체하지 않습니다.",
        "",
    ]
    if ds.metadata:
        out += ["### 입력 메모", ""] + [f"- {m}" for m in ds.metadata] + [""]

    out += [
        "## 1. 매칭 커버리지",
        "",
        "| 항목 | 값 |",
        "| --- | ---: |",
        f"| 성분 수 | {a.coverage['components_total']} |",
        f"| 매칭 성분 | {a.coverage['components_matched']} ({a.coverage['matched_pct_count']:.1f}%) |",
        f"| 미매칭 성분 | {a.coverage['components_unmatched']} |",
        f"| 매칭 면적 | {a.coverage['matched_area_pct']:.1f}% |",
        f"| 미매칭 면적 | {a.coverage['unmatched_area_pct']:.1f}% |",
        f"| 동정 근거 | CID/CAS(측정) {a.coverage['by_identity']['measured']} · 이름(유도) {a.coverage['by_identity']['derived']} |",
        "",
    ]

    out += [
        "## 2. 성분별 매칭",
        "",
        "| # | 성분 | CAS | 면적/농도 % | RI (입력 / 문헌) | RI 검증 | 매칭 분자 | 방법 | 노트 |",
        "| ---: | --- | --- | ---: | --- | --- | --- | --- | --- |",
    ]
    for i, m in enumerate(a.matches, start=1):
        check = m.ri_check or {}
        if check.get("input_ri") is not None:
            ref = check.get("ref_ri")
            ri_text = f"{check['input_ri']:g} / {ref:g}" if ref is not None else f"{check['input_ri']:g} / —"
            ri_status = check.get("ri_status_ko", "—")
            if check.get("ri_delta") is not None:
                ri_status += f" (Δ{check['ri_delta']:+g})"
        else:
            ri_text, ri_status = "—", "—"
        if m.matched:
            mol = mol_lib.get(m.molecule_id)
            out.append(
                f"| {i} | {_cell(m.component.name)} | {m.component.cas or '—'} | "
                f"{m.component.value_pct:.2f} | {ri_text} | {ri_status} | "
                f"{_cell(mol.name_ko)} ({_cell(mol.name)}) | "
                f"{_METHOD_LABEL_KO[m.method]} | {mol_lib.NOTE_LABELS_KO[mol.note]} |"
            )
        else:
            out.append(
                f"| {i} | {_cell(m.component.name)} | {m.component.cas or '—'} | "
                f"{m.component.value_pct:.2f} | {ri_text} | {ri_status} | — | 미매칭 | — |"
            )
    out.append("")

    if a.ri_summary.get("checked"):
        rs = a.ri_summary
        counts = rs["counts"]
        out += [
            "### RI 교차 검증",
            "",
            f"컬럼: **{rs['column_label_ko']}** · 문헌: {rs['source']} (DOI {rs['doi']}) · "
            f"판정 기준 ±{rs['thresholds']['verified_max']:g} 일치 / ±{rs['thresholds']['caution_max']:g} 주의 / 그 외 불일치",
            "",
            "| RI 판정 | 성분 수 |",
            "| --- | ---: |",
            f"| 일치 (±{rs['thresholds']['verified_max']:g}) | {counts['verified']} |",
            f"| 주의 (±{rs['thresholds']['caution_max']:g}) | {counts['caution']} |",
            f"| 불일치 | {counts['mismatch']} |",
            f"| 문헌값 없음 | {counts['no_ref']} |",
            "",
            "| 성분 | 입력 RI | 문헌 RI | Δ | 판정 |",
            "| --- | ---: | ---: | ---: | --- |",
        ]
        for m in a.matches:
            check = m.ri_check
            if not check or check.get("input_ri") is None:
                continue
            mol = mol_lib.get(m.molecule_id)
            ref = check.get("ref_ri")
            delta = check.get("ri_delta")
            out.append(
                f"| {_cell(mol.name_ko)} ({_cell(m.component.name)}) | {check['input_ri']:g} | "
                f"{ref:g} | {('%+g' % delta) if delta is not None else '—'} | {check['ri_status_ko']} |"
                if ref is not None else
                f"| {_cell(mol.name_ko)} ({_cell(m.component.name)}) | {check['input_ri']:g} | — | — | 문헌값 없음 |"
            )
        out += ["", f"> **RI 경계** — {retention.BOUNDARY_KO}", ""]

    if a.unmatched():
        out += [
            "### 미매칭 성분 (계산에서 제외)",
            "",
            "| 성분 | CAS | CID | 면적/농도 % | RI 후보 (참고용) | 사유 |",
            "| --- | --- | ---: | ---: | --- | --- |",
        ]
        for m in a.unmatched():
            cands = ", ".join(
                f"{c['name_ko']} {c['ref_ri']:g} (Δ{c['ri_delta']:+.1f})" for c in m.ri_candidates
            ) or "—"
            out.append(
                f"| {_cell(m.component.name)} | {m.component.cas or '—'} | {m.component.cid or '—'} | "
                f"{m.component.value_pct:.2f} | {_cell(cands)} | {_cell(m.reason_ko)} |"
            )
        out.append("")
        if a.ri_candidates():
            out += [
                "> RI 근접 후보는 미매칭 피크를 동정하는 대신 **확인해 볼 분자**를 RI 차이 순으로 "
                "제시한 것입니다. 후보는 자동 채택되지 않고, 피크는 미매칭 상태로 계산에서 빠져 있습니다.",
                "",
            ]

    comp = a.composition
    out += ["## 3. 조성 재구성", ""]
    if not a.shares:
        out += ["매칭된 성분이 없어 재구성을 계산하지 않았습니다.", ""]
    else:
        out += [
            f"기준: {comp['basis_ko']} · 원료 {comp['materials']}종",
            "",
            "### 향조 벡터 (휴리스틱 가중합)",
            "",
            "| 향조 | 지수 (0–1 이상 누적 가능) | 상대 비중 % |",
            "| --- | ---: | ---: |",
        ]
        for f in comp["families"][:8]:
            out.append(f"| {f['label']} | {f['index']:.3f} | {f['relative_pct']:.1f} |")
        out += [
            "",
            "### 노트 분포 · 휘발성",
            "",
            "| 노트 | 비중 % |",
            "| --- | ---: |",
        ]
        for note in mol_lib.NOTES:
            out.append(f"| {mol_lib.NOTE_LABELS_KO[note]} | {comp['note_share_pct'].get(note, 0):.1f} |")
        out.append(f"\n평균 휘발성 지수 {comp['mean_volatility']:.3f} (1 = 가장 빠름, 휴리스틱)")
        prof = comp["property_profile"]
        out += [
            "",
            "### 물성 (질량 가중 평균)",
            "",
            "| 지표 | 값 | 근거 등급 |",
            "| --- | ---: | --- |",
            f"| 평균 분자량 (g/mol) | {prof['mean_mw']:.2f} | 측정(PubChem) |",
            f"| 평균 계산 LogP | {prof['mean_logp']:.2f} | 유도(Crippen) |",
            f"| 평균 TPSA (Å²) | {prof['mean_tpsa']:.2f} | 유도(Ertl) |",
            "",
        ]
        prior = comp.get("pleasantness_prior")
        if prior:
            out += [
                f"쾌적도 사전(prior): {prior['value']:.3f} — 측정된 구성 분자의 가중 평균 "
                f"{prior['mean']:.1f}(0–100), 커버리지 {prior['coverage'] * 100:.0f}%. "
                "단품 평정의 가중 평균이며 혼합 효과를 모형화하지 않습니다.",
                "",
            ]
        else:
            out += ["쾌적도 사전: 계산하지 않음 (측정 쾌적도가 있는 구성 분자가 부족).", ""]

    out += ["## 4. STUDIO 안전 게이트", ""]
    if a.formula:
        f = a.formula
        status_ko = studio.status_ko(f.status)
        out += [
            f"- 판정: **{status_ko}** · 최대 상한 사용률 {a.diagnosis.get('max_cap_ratio', 0) * 100:.0f}% · "
            f"여유분 {a.diagnosis.get('headroom_pct', 0):.1f}%",
            f"- 이 조성으로 상한을 지키는 최대 부향률: {a.diagnosis.get('load_ceiling_pct', 0):g}% "
            f"(권장 {a.product_type.load_min:g}–{a.product_type.load_max:g}%)",
            f"- 표시 대상 알레르겐(EU 0.001% 이상): {', '.join(f.allergens) or '없음'}",
            "",
            "| 원료 | 비중 % | 완성품 % w/w | 적용 상한 % | 판정 |",
            "| --- | ---: | ---: | ---: | --- |",
        ]
        for r in f.rows:
            out.append(
                f"| {_cell(r.name_ko)} | {r.share_pct:.1f} | {r.finished_pct_ww:.4f} | "
                f"{r.cap_pct:g} | {studio.status_ko(r.status)} |"
            )
        out.append("")
        if a.warnings:
            out += ["### 주의 사항", ""] + [f"- {w}" for w in a.warnings] + [""]
        if a.diagnosis.get("suggestions"):
            out += ["### 노트 균형 진단 · 보완 제안", ""] + [f"- {s}" for s in a.diagnosis["suggestions"]] + [""]
    else:
        out += ["매칭된 성분이 없어 안전 게이트를 계산하지 않았습니다.", ""]

    used = ["gcms_area_pct", "gcms_match_coverage", "gcms_ri_verification",
            "gcms_ri_candidates", "composition_reconstruction",
            "note_balance_diagnosis", "dilution_arithmetic", "safety_gate",
            "odour_family_vector", "volatility_index", "logp_crippen", "tpsa_ertl"]
    out += [
        "## 5. 방법론·출처·경계",
        "",
        "근거 등급: **측정** = 공개 데이터셋·기기 출력의 실측값, **유도·계산** = 공개 입력에서 "
        "정해진 방법으로 계산한 값, **휴리스틱** = 측정 대상이 없는 규칙 기반 지표.",
        "",
        provenance.markdown_table(used),
        "",
        f"> **GC-MS 경계** — {BOUNDARIES['gcms']}",
        "",
        f"> **재구성 경계** — {BOUNDARIES['composition']}",
        "",
        f"> **RI 경계** — {BOUNDARIES['ri']}",
        "",
        f"> **안전 경계** — {provenance.BOUNDARIES['safety']}",
        "",
        "### 참고문헌",
        "",
        provenance.markdown_references(),
        "",
        "## 6. 재현",
        "",
        "```bash",
        f"python -m olfactra_core gcms {ds.source or 'composition.csv'} "
        f"--product {a.product_type.id} --volume {a.volume_ml:g} --load {a.load_pct:g} --out report.md",
        "```",
        "",
        "---",
        "",
        "경상국립대학교 환경산림과학부 산림환경자원학과 **FEI · HEL 인간환경연구실** · "
        "`Copyright (c) 2026 FEI · HEL Lab, Gyeongsang National University` · MIT License",
    ]
    return "\n".join(out).rstrip() + "\n"


# --------------------------------------------------------------------- examples
EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "examples"


def examples() -> list[dict[str, Any]]:
    """Bundled demo compositions (illustrative, not measured in this lab)."""
    out: list[dict[str, Any]] = []
    used: set[str] = set()
    for path in sorted(EXAMPLES_DIR.glob("gcms_*")):
        if path.suffix.lower() not in (".csv", ".tsv", ".txt", ".json"):
            continue
        base = path.stem.replace("gcms_", "")
        entry_id = base if base not in used else f"{base}-{path.suffix.lstrip('.').lower()}"
        used.add(entry_id)
        entry = {"id": entry_id, "file": path.name, "path": str(path),
                 "format": path.suffix.lstrip(".").lower()}
        try:
            ds = load(path)
        except Exception as exc:  # pragma: no cover - a broken example should be visible
            entry["error"] = str(exc)
        else:
            entry.update({
                "label": ds.label,
                "components": len(ds.components),
                "basis": ds.basis,
                "text": path.read_text(encoding="utf-8-sig"),
            })
        out.append(entry)
    return out
