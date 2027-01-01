"""OLFACTRA SENSITIVITY — load sweep and one-material sensitivity (0.6.0).

Why this module exists
----------------------
A blend is judged at one fragrance load (``20 %`` on skin, ``1 %`` on a scent
card), but the question a perfumer actually asks is *how far can this
composition be pushed before a ceiling breaks?*  This module answers it with
the **same dilution arithmetic** the STUDIO workbench already shows — nothing
here is a second model.

Two views
---------
``load_sweep(composition, scenarios=None, loads=None)``
    Runs the three exposure routes of :func:`olfactra_core.studio.evaluate_scenarios`
    (skin leave-on EDP Cat.4 · ambient diffusing Cat.10A · forest scent card) over
    a grid of fragrance loads (default 0.5 … 40 %).  For every point it reports
    ``status``, ``max_cap_ratio``, ``headroom_pct`` and the ``bottleneck_material``
    (the material with the largest finished product share / ceiling ratio).  For
    each route ``transition_points`` gives the load where the verdict flips
    ``ok → caution`` and ``caution → over`` by bisection on the ordinary
    :func:`olfactra_core.studio.formulate` verdict; a transition that does not
    happen inside the swept range (≤ 40 %) is reported as ``None``, never
    guessed.

``material_sensitivity(composition, scenario="skin_edp", load_pct=15.0, delta_pct=1.0)``
    Moves one material at a time by ``±delta_pct`` percentage points of the
    concentrate, re-normalises the accord and recomputes the same numbers:
    ``max_cap_ratio``, ``headroom_pct``, the Top / Middle / Base note shares,
    the mass-weighted mean MW · LogP · TPSA and the share-weighted mean
    volatility index.  Each row carries the deltas (moved − base) for both
    directions, so a reader can see which material drives the ceiling.

Boundaries kept here
--------------------
* The ceilings, verdict thresholds (60 % caution · 100 % over), note working
  bands and the volatility index are **heuristic working aids**, not IFRA
  certificates, not a regulatory opinion and not a cosmetics safety assessment
  (CPSR).  MW / LogP / TPSA are derived descriptors computed from structure.
* A sweep or a one-material perturbation is an arithmetic re-computation of the
  same model.  It does not say the blend smells better, lasts longer or is safe
  at any load — sensory evaluation, stability testing and GC-MS validation stay
  outside this tool.
* The verdict can flip to ``over`` because the load passes the product's
  *recommended* upper load (``load_max``) even when no material reaches its
  ceiling; the transition points report that honestly because it is the
  verdict of the same gate used everywhere else.
"""
from __future__ import annotations

from typing import Any, Mapping, Sequence

from . import __version__, compare, molecule as mol_lib, studio

SCHEMA_VERSION = "0.6.0"

#: Fragrance-load grid (% of finished bottle) swept when none is given.
DEFAULT_LOADS: tuple[float, ...] = (
    0.5, 1.0, 2.0, 3.0, 5.0, 8.0, 10.0, 12.0, 15.0, 20.0, 25.0, 30.0, 35.0, 40.0,
)
#: Upper bound of the automatic transition search.  A flip that has not happened
#: by this load is reported as ``None``.
MAX_SWEEP_LOAD = 40.0
MIN_SWEEP_LOAD = 0.01

#: Verdict thresholds of the safety gate (ratio of finished % w/w to ceiling).
CAUTION_RATIO = 0.6
OVER_RATIO = 1.0

#: Friendly names for the three studio routes (``material_sensitivity`` accepts
#: both the scenario ids and these short aliases).
SCENARIO_ALIASES: dict[str, str] = {
    "skin_edp": "skin_leave_on",
    "skin": "skin_leave_on",
    "skin_leave_on": "skin_leave_on",
    "edp": "skin_leave_on",
    "ambient": "ambient_diffuser",
    "ambient_diffuser": "ambient_diffuser",
    "diffuser": "ambient_diffuser",
    "reed_diffuser": "ambient_diffuser",
    "forest": "forest_card",
    "forest_card": "forest_card",
    "scent_card": "forest_card",
    "card": "forest_card",
}

BOUNDARY_SWEEP_KO = (
    "부향률 스윕과 임계 부향률은 STUDIO·다중 노선 평가와 같은 계량 모델(휴리스틱 안전 게이트와 "
    "제품 권장 부향률)을 부향률 격자에서 다시 계산한 값입니다. 판정 전환은 모델 판정의 전환이며 "
    "IFRA 인증·규제 판단·화장품 안전성 평가가 아닙니다. 40% 안에서 전환이 없으면 없는 것으로 보고합니다."
)
BOUNDARY_SWEEP_EN = (
    "The load sweep and its transition loads recompute the same dilution model used by STUDIO and the "
    "three-route comparison (a heuristic safety gate plus each product's recommended load) over a load "
    "grid. A verdict flip is a flip of that model, not an IFRA certificate, a regulatory judgement or a "
    "cosmetics safety assessment. A transition that does not occur up to 40% is reported as absent."
)

BOUNDARY_SENS_KO = (
    "원료 민감도는 조성에서 원료 한 종을 ±delta %p만큼 움직여 정규화한 뒤 같은 계량 모델로 다시 "
    "계산한 산술 차이입니다. 상한·작업 범위는 휴리스틱이고 평균 MW·LogP·TPSA는 구조 계산 유도 물성이며 "
    "평균 휘발성은 노트·분자량 기반 휴리스틱 지수입니다. 향의 좋음·지속시간·안전성을 보장하지 않으며 "
    "IFRA 인증·규제 판단·안전성 평가를 대체하지 않습니다."
)
BOUNDARY_SENS_EN = (
    "Material sensitivity moves one material by ±delta pp of the concentrate, re-normalises the accord and "
    "recomputes the same dilution model; it is an arithmetic difference. Ceilings and working bands are "
    "heuristics, mean MW / LogP / TPSA are derived descriptors, and mean volatility is a note- and MW-based "
    "heuristic index. It does not guarantee how pleasant, long-lasting or safe the blend is and does not "
    "replace an IFRA certificate, regulatory judgement or cosmetics safety assessment."
)


def resolve_scenario(scenario: str | None) -> dict[str, Any]:
    """Resolve a scenario id or friendly alias to one of the three studio routes."""
    key = str(scenario if scenario is not None else "skin_edp").strip().lower()
    sid = SCENARIO_ALIASES.get(key)
    if sid is None:
        raise KeyError(
            f"unknown scenario {scenario!r}; choose from {sorted(SCENARIO_ALIASES)}"
        )
    return studio.get_scenario(sid)


def _shares(composition: Mapping[str, float]) -> dict[str, float]:
    if not composition:
        raise ValueError("조성이 비어 있습니다 — 원료 비중을 하나 이상 넣으세요.")
    return studio._normalise(composition)


def _worst_row(formula: studio.Formula):
    worst = None
    for row in formula.rows:
        if worst is None or row.cap_ratio > worst.cap_ratio:
            worst = row
    return worst


def _point(shares: Mapping[str, float], scenario: Mapping[str, Any], load: float) -> dict[str, Any]:
    formula = studio.formulate(scenario["product_type"], scenario["volume_ml"], load, shares)
    worst = _worst_row(formula)
    ratio = worst.cap_ratio if worst else 0.0
    rec = scenario["recommended_load_pct"]
    return {
        "load_pct": float(load),
        "finished_load_pct_ww": round(formula.finished_load_pct_ww, 3),
        "status": formula.status,
        "status_ko": studio.status_ko(formula.status),
        "max_cap_ratio": round(ratio, 3),
        "headroom_pct": round(max(0.0, 1.0 - ratio) * 100.0, 1),
        "bottleneck_material": worst.name_ko if worst else None,
        "bottleneck_molecule": worst.id if worst else None,
        "within_recommended_load": bool(rec["min"] <= load <= rec["max"]),
    }


def _transition(
    shares: Mapping[str, float],
    scenario: Mapping[str, Any],
    targets: set[str],
    lo: float = MIN_SWEEP_LOAD,
    hi: float = MAX_SWEEP_LOAD,
) -> float | None:
    """Smaller load inside (lo, hi] whose ordinary ``formulate`` verdict is in targets."""

    def hit(load: float) -> bool:
        return studio.formulate(scenario["product_type"], scenario["volume_ml"], load, shares).status in targets

    if not hit(hi):
        return None
    if hit(lo):
        return lo
    a, b = lo, hi
    for _ in range(48):
        mid = (a + b) / 2.0
        if hit(mid):
            b = mid
        else:
            a = mid
    return b


def _transition_points(
    shares: Mapping[str, float], scenario: Mapping[str, Any]
) -> dict[str, float | None]:
    """Loads where the ordinary verdict first leaves ``ok`` and first turns ``over``.

    ``ok_to_caution`` is reported only when the route actually passes through a
    ``caution`` verdict; a route that flips straight from ``ok`` to ``over`` (for
    example because the load passes the product's recommended maximum) reports
    ``ok_to_caution: None`` and the flip load in ``caution_to_over``.
    """
    first_non_ok = _transition(shares, scenario, {"caution", "over"})
    first_over = _transition(shares, scenario, {"over"})
    ok_to_caution: float | None
    if first_non_ok is None:
        ok_to_caution = None
    elif first_over is not None and first_non_ok >= first_over - 1e-6:
        ok_to_caution = None
    else:
        ok_to_caution = round(first_non_ok, 2)
    return {
        "ok_to_caution": ok_to_caution,
        "caution_to_over": round(first_over, 2) if first_over is not None else None,
    }


def load_sweep(
    composition: Mapping[str, float],
    scenarios: Sequence[str] | str | None = None,
    loads: Sequence[float] | None = None,
) -> dict[str, Any]:
    """Sweep one composition across fragrance loads on the three exposure routes.

    Same arithmetic as :func:`olfactra_core.studio.evaluate_scenarios` and
    :func:`olfactra_core.studio.formulate`.  Returns per-route points
    (``status`` · ``max_cap_ratio`` · ``headroom_pct`` · ``bottleneck_material``),
    the bisection ``transition_points`` (``ok_to_caution`` · ``caution_to_over``,
    ``None`` when the verdict does not flip inside 0.01–40 %) and the largest
    load that keeps the composition inside every ceiling (``max_load_pct``).
    """
    shares = _shares(composition)
    grid = tuple(sorted({float(x) for x in (loads if loads is not None else DEFAULT_LOADS) if float(x) > 0}))
    if not grid:
        raise ValueError("부향률 격자가 비어 있습니다 — 0보다 큰 부향률을 하나 이상 넣으세요.")
    if scenarios is None:
        selected = studio.scenarios()
    else:
        if isinstance(scenarios, str):
            wanted = [resolve_scenario(scenarios)["id"]]
        else:
            wanted = [resolve_scenario(s)["id"] for s in scenarios]
        selected = [s for s in studio.scenarios() if s["id"] in wanted]

    rows: list[dict[str, Any]] = []
    for s in selected:
        points = [_point(shares, s, load) for load in grid]
        probe = studio.formulate(s["product_type"], s["volume_ml"], s["load_pct"], shares)
        worst = _worst_row(probe)
        rows.append({
            "id": s["id"],
            "label_ko": s["label_ko"],
            "label_en": s["label_en"],
            "ifra_category": s["ifra_category"],
            "purpose_ko": s["purpose_ko"],
            "product_type": s["product_type"],
            "product_type_name_ko": s["product_type_name_ko"],
            "exposure": s["exposure"],
            "cap_scale": s["cap_scale"],
            "volume_ml": s["volume_ml"],
            "default_load_pct": s["load_pct"],
            "recommended_load_pct": s["recommended_load_pct"],
            "max_load_pct": studio.max_load_for_composition(probe),
            "bottleneck_material": worst.name_ko if worst else None,
            "bottleneck_molecule": worst.id if worst else None,
            "transition_points": _transition_points(shares, s),
            "points": points,
        })

    binding = min(rows, key=lambda r: r["max_load_pct"]) if rows else None
    summary_ko = ""
    summary_en = ""
    if binding is not None:
        summary_ko = (
            f"이 조성으로 상한을 지키며 넣을 수 있는 부향률은 {binding['label_ko']}에서 가장 낮고 "
            f"({binding['max_load_pct']:g}%), 격자 0.5–40%에서 판정이 주의로 바뀌는 부향률은 "
            f"{_fmt_threshold(binding['transition_points']['ok_to_caution'], 'ko')}, "
            f"상한 초과로 바뀌는 부향률은 {_fmt_threshold(binding['transition_points']['caution_to_over'], 'ko')}입니다"
            "(판정 전환은 원료 상한과 제품 권장 부향률 상한을 함께 따릅니다)."
        )
        summary_en = (
            f"The lowest load that keeps this composition inside every ceiling is on {binding['label_en']} "
            f"({binding['max_load_pct']:g}%). Across the 0.5–40% grid the verdict turns to caution at "
            f"{_fmt_threshold(binding['transition_points']['ok_to_caution'], 'en')} and to over ceiling at "
            f"{_fmt_threshold(binding['transition_points']['caution_to_over'], 'en')} on that route "
            "(the verdict follows both the material ceilings and the product's recommended load maximum)."
        )
    return {
        "schema_version": SCHEMA_VERSION,
        "app_version": __version__,
        "loads": [float(x) for x in grid],
        "max_sweep_load_pct": MAX_SWEEP_LOAD,
        "thresholds": {"caution_ratio": CAUTION_RATIO, "over_ratio": OVER_RATIO},
        "scenarios": rows,
        "summary": {
            "binding_scenario": binding["id"] if binding else None,
            "binding_scenario_ko": binding["label_ko"] if binding else None,
            "binding_scenario_en": binding["label_en"] if binding else None,
            "lowest_max_load_pct": binding["max_load_pct"] if binding else None,
            "summary_ko": summary_ko,
            "summary_en": summary_en,
        },
        "boundary_ko": BOUNDARY_SWEEP_KO,
        "boundary_en": BOUNDARY_SWEEP_EN,
    }


def _fmt_threshold(value: float | None, lang: str) -> str:
    if value is None:
        return "없음(40% 안에서 전환 없음)" if lang == "ko" else "none (no transition up to 40%)"
    return f"{value:g}%"


def _metrics(formula: studio.Formula) -> dict[str, Any]:
    """Headline numbers of one formula — the same quantities STUDIO shows."""
    worst = _worst_row(formula)
    ratio = worst.cap_ratio if worst else 0.0
    profile = compare.property_profile(formula)
    volatility = 0.0
    for row in formula.rows:
        volatility += (row.share_pct / 100.0) * mol_lib.get(row.id).volatility
    return {
        "status": formula.status,
        "max_cap_ratio": round(ratio, 3),
        "headroom_pct": round(max(0.0, 1.0 - ratio) * 100.0, 1),
        "bottleneck_material": worst.name_ko if worst else None,
        "bottleneck_molecule": worst.id if worst else None,
        "note_share_pct": {n: round(formula.note_balance.get(n, 0.0) * 100.0, 2) for n in mol_lib.NOTES},
        "mean_mw": profile["mean_mw"],
        "mean_logp": profile["mean_logp"],
        "mean_tpsa": profile["mean_tpsa"],
        "mean_volatility": round(volatility, 4),
    }


def _delta(base: Mapping[str, Any], moved: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "max_cap_ratio": round(moved["max_cap_ratio"] - base["max_cap_ratio"], 3),
        "headroom_pct": round(moved["headroom_pct"] - base["headroom_pct"], 1),
        "note_share_pct": {
            n: round(moved["note_share_pct"][n] - base["note_share_pct"][n], 2) for n in mol_lib.NOTES
        },
        "mean_mw": round(moved["mean_mw"] - base["mean_mw"], 2),
        "mean_logp": round(moved["mean_logp"] - base["mean_logp"], 2),
        "mean_tpsa": round(moved["mean_tpsa"] - base["mean_tpsa"], 2),
        "mean_volatility": round(moved["mean_volatility"] - base["mean_volatility"], 4),
        "status": moved["status"],
        "status_changed": moved["status"] != base["status"],
        "bottleneck_material": moved["bottleneck_material"],
    }


def material_sensitivity(
    composition: Mapping[str, float],
    scenario: str = "skin_edp",
    load_pct: float = 15.0,
    delta_pct: float = 1.0,
) -> dict[str, Any]:
    """One-material-at-a-time perturbation of a composition (moved − base).

    Each material is moved by ``+delta_pct`` and ``−delta_pct`` percentage points
    of the concentrate, the accord is re-normalised and the ordinary
    :func:`olfactra_core.studio.formulate` arithmetic is recomputed.  The minus
    direction is ``None`` when the material has no more than ``delta_pct`` to give.
    Rows are ordered by the largest absolute change in ``max_cap_ratio``.
    """
    shares = _shares(composition)
    if delta_pct is None or float(delta_pct) <= 0:
        raise ValueError("delta_pct must be positive")
    delta = float(delta_pct)
    sc = resolve_scenario(scenario)
    load = float(sc["load_pct"] if load_pct is None else load_pct)
    if load <= 0:
        raise ValueError("load_pct must be positive")

    def at(accord: Mapping[str, float]) -> dict[str, Any]:
        formula = studio.formulate(sc["product_type"], sc["volume_ml"], load, accord)
        return _metrics(formula)

    base = at(shares)
    rows: list[dict[str, Any]] = []
    for mid, share in shares.items():
        m = mol_lib.get(mid)
        row: dict[str, Any] = {
            "id": mid,
            "name_ko": m.name_ko,
            "name": m.name,
            "note": m.note,
            "share_pct": round(share, 2),
            "plus": None,
            "minus": None,
        }
        for key, step in (("plus", delta), ("minus", -delta)):
            moved = dict(shares)
            moved[mid] = share + step
            if moved[mid] <= 0:
                continue
            acc = studio._normalise(moved)
            met = at(acc)
            row[key] = {**met, "delta": _delta(base, met)}
        rows.append(row)

    def effect(r: Mapping[str, Any]) -> float:
        vals = [abs(r[k]["delta"]["max_cap_ratio"]) for k in ("plus", "minus") if r[k]]
        return max(vals) if vals else 0.0

    rows.sort(key=lambda r: (-effect(r), r["id"]))
    driver = rows[0] if rows else None
    return {
        "schema_version": SCHEMA_VERSION,
        "app_version": __version__,
        "scenario": sc["id"],
        "scenario_label_ko": sc["label_ko"],
        "scenario_label_en": sc["label_en"],
        "product_type": sc["product_type"],
        "volume_ml": sc["volume_ml"],
        "load_pct": load,
        "delta_pct": delta,
        "base": base,
        "rows": rows,
        "summary": {
            "driver_material": driver["name_ko"] if driver else None,
            "driver_molecule": driver["id"] if driver else None,
            "driver_abs_max_cap_ratio_delta": round(effect(driver), 3) if driver else 0.0,
        },
        "boundary_ko": BOUNDARY_SENS_KO,
        "boundary_en": BOUNDARY_SENS_EN,
    }
