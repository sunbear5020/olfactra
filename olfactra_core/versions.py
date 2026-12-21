"""OLFACTRA VERSIONS — accord snapshots, revision history and version diffs (0.5.0).

Why this module exists
----------------------
A blend is worked on, not typed once.  The perfumer changes one material, moves
three points from top to base, drops the load from 20 % to 15 % and asks the
obvious question: *what did that actually change?*  This module keeps each
formulation state as a **snapshot** and compares two snapshots with the same
arithmetic the STUDIO workbench already shows — nothing here is a second model.

What a snapshot holds
---------------------
``make_snapshot(accord, product_type, volume_ml, load_pct, …)`` normalises the
accord and runs the ordinary :func:`olfactra_core.studio.formulate`,
:func:`olfactra_core.studio.balance_diagnosis`,
:func:`olfactra_core.studio.evaluate_scenarios` and
:func:`olfactra_core.compare.property_profile` calls, then stores the inputs and
the resulting headline numbers:

* the material shares (% of concentrate), product type, volume, load,
* safety gate verdict, headroom (% of ceiling still free) and max cap ratio,
* the largest load that keeps the composition inside every ceiling,
* the note pyramid (top / middle / base) in % of concentrate,
* mass-weighted mean MW, calculated LogP, TPSA and the solid share,
* the three exposure scenarios (skin leave-on · ambient diffuser · 1 % scent
  card): verdict, headroom and max load for each route.

``diff_snapshots(before, after)`` returns the difference between two snapshots:
material share Δ (added / removed / changed), note pyramid Δ in %p, headroom Δ,
max cap ratio Δ, max load Δ, property Δ and per-scenario headroom / max load Δ.
``summary_ko`` / ``summary_en`` turn the largest differences into plain lines for
reports and the web diff card.

``AccordHistory`` groups snapshots of one accord (``v1, v2, …``) and supports
adding a version, restoring a snapshot's inputs to the blender, duplicating a
version as a new accord, deleting (and renumbering) versions, and exporting /
importing a JSON bundle (``bundle_export`` / ``bundle_import``).

Boundaries kept here
--------------------
* A version diff is **arithmetic between two user snapshots**.  It inherits the
  boundary of every indicator it shows: the safety gate is a conservative working
  ceiling (not IFRA, not a regulatory opinion, not a CPSR), the note bands are a
  heuristic, and MW / LogP / TPSA are derived descriptors — they say nothing
  about how the blend actually smells.
* A version history is a **record of changes**, not evidence that a later version
  is better, safer or more stable.  It is not a GMP batch record, a stability
  log or a regulated cosmetic product information file.
* Snapshots store numbers computed from the accord at the time of saving; they
  are not re-measured, and nothing here is measured in this lab.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping, Sequence

from . import __version__, molecule as mol_lib, studio
from .compare import property_profile

SCHEMA_VERSION = "0.5.0"
BUNDLE_KIND = "olfactra-accord-history"

#: Headline fields of a snapshot that a diff compares.  Kept in one place so the
#: Python diff and the browser diff card (web/app.js) cannot drift silently.
PROPERTY_KEYS: tuple[str, ...] = ("mean_mw", "mean_logp", "mean_tpsa", "solid_share_pct")
NOTE_KEYS: tuple[str, ...] = ("top", "middle", "base")

BOUNDARY_KO = (
    "버전 비교는 같은 계량 모델로 다시 계산한 두 스냅샷 사이의 산술 차이입니다. "
    "안전 판정·headroom·최대 부향률은 휴리스틱 안전 게이트에서 나온 값이고, 노트 작업 범위는 휴리스틱이며, "
    "평균 분자량·LogP·TPSA는 구조에서 계산한 유도 물성입니다. 이력은 변경 기록일 뿐 "
    "어느 버전이 더 좋거나 안전하다는 증거가 아니며, IFRA 인증·안정성 시험·규제 기록을 대체하지 않습니다."
)

BOUNDARY_EN = (
    "A version diff is arithmetic between two snapshots recomputed with the same "
    "dilution model. The safety verdict, headroom and max load come from a heuristic "
    "working ceiling, the note bands are a heuristic, and mean MW / LogP / TPSA are "
    "derived descriptors. A history is a record of changes, not evidence that a later "
    "version is better or safer, and it is not an IFRA certificate, stability log or "
    "regulatory record."
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _normalise_shares(accord: Mapping[str, float]) -> dict[str, float]:
    cleaned = {str(k): float(v) for k, v in accord.items() if float(v) > 0}
    if not cleaned:
        raise ValueError("accord must contain at least one material with a positive share")
    total = sum(cleaned.values())
    return {k: round(v / total * 100.0, 4) for k, v in cleaned.items()}


def make_snapshot(
    accord: Mapping[str, float],
    product_type: str = "edp",
    volume_ml: float = 50.0,
    load_pct: float | None = None,
    *,
    name: str = "",
    memo: str = "",
    tags: Sequence[str] = (),
    version: int = 1,
    created_at: str | None = None,
) -> dict[str, Any]:
    """Compute one accord snapshot with the ordinary STUDIO arithmetic.

    The returned dict is plain JSON-serialisable data: the inputs needed to
    restore the blend plus the headline numbers a diff compares.
    """
    shares = _normalise_shares(accord)
    formula = studio.formulate(product_type, volume_ml, load_pct, shares)
    diagnosis = studio.balance_diagnosis(formula)
    profile = property_profile(formula)
    scenarios = studio.evaluate_scenarios(shares)
    clean_tags = [str(t).strip() for t in tags if str(t).strip()]
    return {
        "version": int(version),
        "created_at": created_at or _now_iso(),
        "name": str(name),
        "memo": str(memo),
        "tags": clean_tags,
        "product_type": formula.product_type.id,
        "product_type_ko": formula.product_type.name_ko,
        "volume_ml": round(float(volume_ml), 3),
        "load_pct": round(float(formula.load_pct), 3),
        "materials": shares,
        "status": formula.status,
        "headroom_pct": diagnosis["headroom_pct"],
        "max_cap_ratio": diagnosis["max_cap_ratio"],
        "max_load_pct": diagnosis["load_ceiling_pct"],
        "note_share_pct": {k: diagnosis["note_share_pct"][k] for k in NOTE_KEYS},
        "properties": {
            "mean_mw": profile["mean_mw"],
            "mean_logp": profile["mean_logp"],
            "mean_tpsa": profile["mean_tpsa"],
            "solid_share_pct": profile["solid_share_pct"],
        },
        "scenarios": [
            {
                "id": s["id"],
                "label_ko": s["label_ko"],
                "label_en": s["label_en"],
                "product_type": s["product_type"],
                "load_pct": s["load_pct"],
                "status": s["status"],
                "headroom_pct": s["headroom_pct"],
                "max_cap_ratio": s["max_cap_ratio"],
                "max_load_pct": s["max_load_pct"],
            }
            for s in scenarios["scenarios"]
        ],
    }


def _material_name(molecule_id: str) -> dict[str, str]:
    try:
        m = mol_lib.get(molecule_id)
    except KeyError:
        return {"name": molecule_id, "name_ko": molecule_id, "note": ""}
    return {"name": m.name, "name_ko": m.name_ko, "note": m.note}


def diff_snapshots(before: Mapping[str, Any], after: Mapping[str, Any]) -> dict[str, Any]:
    """Arithmetic difference between two snapshots (after − before).

    Material shares that did not change are left out of ``changes``; added and
    removed materials are listed with a zero on the missing side.  The three
    exposure scenarios are compared on headroom (Δ %p), max load (Δ %) and
    verdict.
    """
    mb = {k: float(v) for k, v in (before.get("materials") or {}).items()}
    ma = {k: float(v) for k, v in (after.get("materials") or {}).items()}
    changes: list[dict[str, Any]] = []
    added: list[str] = []
    removed: list[str] = []
    for mid in sorted(set(mb) | set(ma)):
        b, a = mb.get(mid, 0.0), ma.get(mid, 0.0)
        delta = round(a - b, 2)
        if mid not in mb:
            kind = "added"
            added.append(mid)
        elif mid not in ma:
            kind = "removed"
            removed.append(mid)
        elif abs(delta) < 0.005:
            continue
        else:
            kind = "changed"
        changes.append({
            "id": mid,
            "change": kind,
            "before": round(b, 2),
            "after": round(a, 2),
            "delta": delta,
            **_material_name(mid),
        })
    changes.sort(key=lambda c: (-abs(c["delta"]), c["id"]))
    share_l1 = round(sum(abs(c["delta"]) for c in changes), 2)
    max_abs = max((abs(c["delta"]) for c in changes), default=0.0)

    nb = before.get("note_share_pct") or {}
    na = after.get("note_share_pct") or {}
    note_delta = {k: round(float(na.get(k, 0.0)) - float(nb.get(k, 0.0)), 2) for k in NOTE_KEYS}

    pb = before.get("properties") or {}
    pa = after.get("properties") or {}
    prop_diff = {}
    for k in PROPERTY_KEYS:
        b, a = float(pb.get(k, 0.0)), float(pa.get(k, 0.0))
        prop_diff[k] = {"before": round(b, 2), "after": round(a, 2),
                        "delta": round(a - b, 2 if k != "mean_logp" else 2)}

    sb = {s["id"]: s for s in (before.get("scenarios") or [])}
    sa = {s["id"]: s for s in (after.get("scenarios") or [])}
    scen_rows: list[dict[str, Any]] = []
    for sid in [s["id"] for s in (after.get("scenarios") or before.get("scenarios") or [])]:
        b, a = sb.get(sid, {}), sa.get(sid, {})
        hb, ha = float(b.get("headroom_pct", 0.0)), float(a.get("headroom_pct", 0.0))
        lb, la = float(b.get("max_load_pct", 0.0)), float(a.get("max_load_pct", 0.0))
        scen_rows.append({
            "id": sid,
            "label_ko": a.get("label_ko") or b.get("label_ko") or sid,
            "label_en": a.get("label_en") or b.get("label_en") or sid,
            "status_before": b.get("status"),
            "status_after": a.get("status"),
            "headroom_pct_before": hb,
            "headroom_pct_after": ha,
            "headroom_delta_pp": round(ha - hb, 1),
            "max_load_pct_before": lb,
            "max_load_pct_after": la,
            "max_load_delta": round(la - lb, 1),
        })

    head_before = float(before.get("headroom_pct", 0.0))
    head_after = float(after.get("headroom_pct", 0.0))
    load_before = float(before.get("max_load_pct", 0.0))
    load_after = float(after.get("max_load_pct", 0.0))
    risk_before = float(before.get("max_cap_ratio", 0.0))
    risk_after = float(after.get("max_cap_ratio", 0.0))

    changed = bool(changes) or before.get("status") != after.get("status") or bool(
        any(abs(v) >= 0.05 for v in note_delta.values())
    ) or abs(head_after - head_before) >= 0.05 or abs(load_after - load_before) >= 0.05

    diff: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "labels": {"a": f"v{before.get('version', '?')}", "b": f"v{after.get('version', '?')}"},
        "changed": changed,
        "materials": {
            "changes": changes,
            "added": added,
            "removed": removed,
            "share_l1_pct": share_l1,
            "max_abs_delta_pct": round(max_abs, 2),
        },
        "notes": {
            "before": {k: round(float(nb.get(k, 0.0)), 2) for k in NOTE_KEYS},
            "after": {k: round(float(na.get(k, 0.0)), 2) for k in NOTE_KEYS},
            "delta_pp": note_delta,
        },
        "safety": {
            "status_before": before.get("status"),
            "status_after": after.get("status"),
            "headroom_pct_before": round(head_before, 1),
            "headroom_pct_after": round(head_after, 1),
            "headroom_delta_pp": round(head_after - head_before, 1),
            "max_cap_ratio_before": round(risk_before, 3),
            "max_cap_ratio_after": round(risk_after, 3),
            "max_cap_ratio_delta": round(risk_after - risk_before, 3),
        },
        "max_load_pct": {
            "before": round(load_before, 1),
            "after": round(load_after, 1),
            "delta": round(load_after - load_before, 1),
        },
        "properties": prop_diff,
        "scenarios": scen_rows,
        "boundary_ko": BOUNDARY_KO,
        "boundary_en": BOUNDARY_EN,
    }
    diff["summary_ko"] = _summary(diff, lang="ko")
    diff["summary_en"] = _summary(diff, lang="en")
    return diff


def _status_word(status: str | None, lang: str) -> str:
    if lang == "en":
        return {"ok": "OK", "caution": "caution", "over": "over ceiling"}.get(status or "", str(status))
    return studio.status_ko(status or "")


def _summary(diff: Mapping[str, Any], lang: str = "ko") -> list[str]:
    """Plain-language lines for the largest differences between two snapshots."""
    lines: list[str] = []
    changed = diff["materials"]["changes"]
    s = diff["safety"]
    if lang == "ko":
        if s["status_before"] != s["status_after"]:
            lines.append(
                f"안전 판정이 {_status_word(s['status_before'], 'ko')} → "
                f"{_status_word(s['status_after'], 'ko')}로 바뀌었습니다."
            )
        if abs(s["headroom_delta_pp"]) >= 1.0:
            direction = "넓어졌습니다" if s["headroom_delta_pp"] > 0 else "좁아졌습니다"
            lines.append(
                f"상한 여유(headroom)가 {s['headroom_pct_before']:.1f}% → "
                f"{s['headroom_pct_after']:.1f}% ({s['headroom_delta_pp']:+.1f}%p)로 {direction}."
            )
        if abs(diff["max_load_pct"]["delta"]) >= 1.0:
            lines.append(
                f"이 조성의 최대 부향률이 {diff['max_load_pct']['before']:.1f}% → "
                f"{diff['max_load_pct']['after']:.1f}% ({diff['max_load_pct']['delta']:+.1f}%p)."
            )
        if changed:
            top = ", ".join(
                f"{c['name_ko']} {c['delta']:+.1f}%p"
                for c in changed[:4]
                if c["change"] == "changed"
            )
            if top:
                lines.append(f"원료 비중 변화가 큰 항목: {top}.")
            if diff["materials"]["added"]:
                names = ", ".join(_material_name(m)["name_ko"] for m in diff["materials"]["added"])
                lines.append(f"새로 들어간 원료: {names}.")
            if diff["materials"]["removed"]:
                names = ", ".join(_material_name(m)["name_ko"] for m in diff["materials"]["removed"])
                lines.append(f"빠진 원료: {names}.")
        big_note = max(NOTE_KEYS, key=lambda k: abs(diff["notes"]["delta_pp"][k]))
        if abs(diff["notes"]["delta_pp"][big_note]) >= 1.0:
            lines.append(
                f"{mol_lib.NOTE_LABELS_KO[big_note]} 노트가 "
                f"{diff['notes']['delta_pp'][big_note]:+.1f}%p "
                f"({diff['notes']['before'][big_note]:.0f}% → {diff['notes']['after'][big_note]:.0f}%)."
            )
        if not lines:
            lines.append("두 버전의 조성·안전 여유·노트 구조가 사실상 같습니다.")
    else:
        if s["status_before"] != s["status_after"]:
            lines.append(
                f"Safety verdict changed from {_status_word(s['status_before'], 'en')} to "
                f"{_status_word(s['status_after'], 'en')}."
            )
        if abs(s["headroom_delta_pp"]) >= 1.0:
            direction = "wider" if s["headroom_delta_pp"] > 0 else "tighter"
            lines.append(
                f"Ceiling headroom {s['headroom_pct_before']:.1f}% → "
                f"{s['headroom_pct_after']:.1f}% ({s['headroom_delta_pp']:+.1f} pp), {direction}."
            )
        if abs(diff["max_load_pct"]["delta"]) >= 1.0:
            lines.append(
                f"Max load for this composition {diff['max_load_pct']['before']:.1f}% → "
                f"{diff['max_load_pct']['after']:.1f}% ({diff['max_load_pct']['delta']:+.1f} pp)."
            )
        if changed:
            top = ", ".join(
                f"{c['name']} {c['delta']:+.1f} pp" for c in changed[:4] if c["change"] == "changed"
            )
            if top:
                lines.append(f"Largest material share changes: {top}.")
            if diff["materials"]["added"]:
                lines.append("Added: " + ", ".join(_material_name(m)["name"] for m in diff["materials"]["added"]) + ".")
            if diff["materials"]["removed"]:
                lines.append("Removed: " + ", ".join(_material_name(m)["name"] for m in diff["materials"]["removed"]) + ".")
        big_note = max(NOTE_KEYS, key=lambda k: abs(diff["notes"]["delta_pp"][k]))
        if abs(diff["notes"]["delta_pp"][big_note]) >= 1.0:
            label = {"top": "Top", "middle": "Middle", "base": "Base"}[big_note]
            lines.append(
                f"{label} note {diff['notes']['delta_pp'][big_note]:+.1f} pp "
                f"({diff['notes']['before'][big_note]:.0f}% → {diff['notes']['after'][big_note]:.0f}%)."
            )
        if not lines:
            lines.append("The two versions are effectively identical in composition, headroom and note structure.")
    return lines


# --------------------------------------------------------------------- history
@dataclass
class AccordHistory:
    """Ordered snapshots of one named accord (``v1, v2, …``)."""

    accord_id: str
    name: str
    memo: str = ""
    tags: list[str] = field(default_factory=list)
    created_at: str = ""
    updated_at: str = ""
    versions: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        now = _now_iso()
        self.created_at = self.created_at or now
        self.updated_at = self.updated_at or self.created_at
        self.tags = [str(t).strip() for t in self.tags if str(t).strip()]
        self.versions = sorted(self.versions, key=lambda v: int(v.get("version", 0)))
        self._renumber()

    # -- helpers ---------------------------------------------------------
    def _renumber(self) -> None:
        for i, snap in enumerate(self.versions, start=1):
            snap["version"] = i

    @property
    def current(self) -> dict[str, Any] | None:
        return self.versions[-1] if self.versions else None

    def version(self, version: int) -> dict[str, Any]:
        for snap in self.versions:
            if int(snap.get("version", 0)) == int(version):
                return snap
        raise KeyError(f"version {version!r} not found in accord {self.name!r}")

    def has_version(self, version: int) -> bool:
        return any(int(v.get("version", 0)) == int(version) for v in self.versions)

    # -- mutations -------------------------------------------------------
    def add_version(
        self,
        accord: Mapping[str, float],
        product_type: str | None = None,
        volume_ml: float | None = None,
        load_pct: float | None = None,
        *,
        memo: str = "",
        tags: Sequence[str] | None = None,
        created_at: str | None = None,
    ) -> dict[str, Any]:
        """Append a snapshot as the next version and return it."""
        prev = self.current
        pt = product_type or (prev["product_type"] if prev else "edp")
        vol = float(volume_ml if volume_ml is not None else (prev["volume_ml"] if prev else 50.0))
        snap = make_snapshot(
            accord, pt, vol, load_pct,
            name=self.name, memo=memo, tags=list(tags) if tags is not None else self.tags,
            version=len(self.versions) + 1, created_at=created_at,
        )
        if memo:
            self.memo = memo
        if tags is not None:
            self.tags = [str(t).strip() for t in tags if str(t).strip()]
        self.versions.append(snap)
        self.updated_at = snap["created_at"]
        return snap

    def restore(self, version: int) -> dict[str, Any]:
        """Inputs of one snapshot, shaped to load straight back into STUDIO."""
        snap = self.version(version)
        return {
            "name": self.name,
            "version": snap["version"],
            "product_type": snap["product_type"],
            "volume_ml": snap["volume_ml"],
            "load_pct": snap["load_pct"],
            "materials": dict(snap["materials"]),
            "memo": snap.get("memo", ""),
            "tags": list(self.tags),
        }

    def duplicate_version(self, version: int, new_name: str | None = None,
                          new_id: str | None = None) -> "AccordHistory":
        """A new accord whose v1 is a copy of ``version``."""
        snap = copy.deepcopy(self.version(version))
        name = (new_name or f"{self.name} (복사본)").strip()
        snap["name"] = name
        snap["version"] = 1
        snap["memo"] = snap.get("memo", "")
        now = _now_iso()
        return AccordHistory(
            accord_id=new_id or f"{self.accord_id}-copy-{len(self.versions)}",
            name=name, memo=self.memo, tags=list(self.tags),
            created_at=now, updated_at=now, versions=[snap],
        )

    def delete_version(self, version: int) -> bool:
        """Remove one version and renumber the rest (v1..vN)."""
        before = len(self.versions)
        self.versions = [v for v in self.versions if int(v.get("version", 0)) != int(version)]
        self._renumber()
        return len(self.versions) != before

    def diff(self, version_a: int, version_b: int | None = None) -> dict[str, Any]:
        """Diff ``version_a`` against the previous version (or ``version_b``)."""
        if version_b is None:
            version_b = int(version_a) - 1
        return diff_snapshots(self.version(version_b), self.version(version_a))

    # -- serialisation ---------------------------------------------------
    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.accord_id,
            "name": self.name,
            "memo": self.memo,
            "tags": list(self.tags),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "versions": [copy.deepcopy(v) for v in self.versions],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "AccordHistory":
        versions = []
        for i, raw in enumerate(data.get("versions") or [], start=1):
            snap = copy.deepcopy(dict(raw))
            snap["version"] = int(snap.get("version", i))
            versions.append(snap)
        return cls(
            accord_id=str(data.get("id") or f"acc-{data.get('name', 'accord')}"),
            name=str(data.get("name") or "unnamed"),
            memo=str(data.get("memo") or ""),
            tags=list(data.get("tags") or []),
            created_at=str(data.get("created_at") or ""),
            updated_at=str(data.get("updated_at") or ""),
            versions=versions,
        )


def new_history(name: str, accord_id: str | None = None, memo: str = "",
                tags: Sequence[str] = ()) -> AccordHistory:
    """An empty AccordHistory ready for :meth:`AccordHistory.add_version`."""
    now = _now_iso()
    return AccordHistory(
        accord_id=accord_id or f"acc-{now}-{abs(hash(name)) % 10000:04d}",
        name=name, memo=memo, tags=list(tags), created_at=now, updated_at=now,
    )


def find_history(histories: Iterable[AccordHistory], name: str) -> AccordHistory | None:
    for h in histories:
        if h.name.strip().lower() == name.strip().lower():
            return h
    return None


def bundle_export(histories: Sequence[AccordHistory], *, exported_at: str | None = None) -> dict[str, Any]:
    """A JSON-serialisable bundle of every accord history."""
    return {
        "kind": BUNDLE_KIND,
        "schema_version": SCHEMA_VERSION,
        "app_version": __version__,
        "exported_at": exported_at or _now_iso(),
        "accords": [h.as_dict() for h in histories],
    }


def bundle_import(data: Mapping[str, Any],
                  existing: Sequence[AccordHistory] | None = None) -> list[AccordHistory]:
    """Merge a bundle into existing histories (same name → versions appended).

    Versions whose ``created_at`` and material shares already exist in the target
    are skipped so importing the same bundle twice does not duplicate history.
    """
    result = [AccordHistory.from_dict(h.as_dict()) for h in (existing or [])]
    if data.get("kind") not in (None, BUNDLE_KIND):
        raise ValueError(f"not an OLFACTRA accord-history bundle: kind={data.get('kind')!r}")
    accords = data.get("accords")
    if not isinstance(accords, list):
        raise ValueError("bundle has no 'accords' list")
    for raw in accords:
        incoming = AccordHistory.from_dict(raw)
        target = find_history(result, incoming.name)
        if target is None:
            # avoid an id collision with an unrelated accord
            ids = {h.accord_id for h in result}
            if incoming.accord_id in ids:
                incoming.accord_id = f"{incoming.accord_id}-{len(result) + 1}"
            result.append(incoming)
            continue
        seen = {
            (v.get("created_at"), tuple(sorted((v.get("materials") or {}).items())))
            for v in target.versions
        }
        for snap in incoming.versions:
            key = (snap.get("created_at"), tuple(sorted((snap.get("materials") or {}).items())))
            if key in seen:
                continue
            target.versions.append(copy.deepcopy(snap))
            seen.add(key)
        target._renumber()
        if not target.memo and incoming.memo:
            target.memo = incoming.memo
        if not target.tags and incoming.tags:
            target.tags = list(incoming.tags)
        target.updated_at = target.current["created_at"] if target.current else target.updated_at
    return result
