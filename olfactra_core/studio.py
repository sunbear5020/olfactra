"""OLFACTRA STUDIO — DIY dilution calculator with a safety gate.

What it computes
----------------
Given a product type, a total volume and a fragrance load, STUDIO splits the
bottle into a fragrance concentrate and a carrier base, converts every material
share into grams and millilitres using the material's own density, and compares
the resulting concentration in the *finished product* with a conservative
working ceiling.

Two things are easy to get wrong in DIY perfumery, so they are explicit here:

1. **% of what.**  A "20 % load" means 20 % of the finished bottle is fragrance
   concentrate — not that each material is 20 % of everything. Each material's
   finished-product share is ``load × share/100``.
2. **w/w vs v/v.**  Volumes are what you measure; safety limits are mass-based.
   STUDIO reports both and judges against the mass-based (w/w) figure.

The ceilings are internal, conservative working limits for hobby and research
blending, gathered from public cosmetic/fragrance guidance. They are not IFRA
certificates, not a regulatory opinion, and not a substitute for a real safety
assessment before selling or distributing anything.

Exposure route matters
----------------------
Skin sensitisation and irritation limits are written for products that stay on
skin. A reed diffuser is not rubbed into skin, so the binding limit there is
indoor air concentration rather than dermal dose; STUDIO therefore judges ambient
formats against the same ceiling multiplied by an explicit ``cap_scale``
(× 6 diffuser, × 3 room spray, × 1.5 linen mist) and shows both the base and the
effective ceiling in the output. Ventilation, children and pet warnings are
never relaxed by that factor.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

from . import molecule as mol_lib

#: Fragrance allergens that carry a labelling duty in the EU when they exceed
#: 0.001 % in leave-on and 0.01 % in rinse-off products (public Annex III list).
EU_DECLARABLE_ALLERGENS: tuple[str, ...] = (
    "limonene", "linalool", "citral", "geraniol", "citronellol", "eugenol", "coumarin",
)

#: Materials that need extra care around children, pets or airways.
CHILD_PET_FLAGS: dict[str, str] = {
    "eucalyptol": "1,8-시네올 — 영유아·고양이에게 위험",
    "camphor": "캠퍼 — 영유아 경련 위험 보고, 반려동물 주의",
    "fenchone": "캠퍼 계열 케톤 — 영유아 공간 주의",
    "eugenol": "유제놀 — 고양이 간 대사 취약, 점막 자극",
    "methyl salicylate": "메틸 살리실레이트 — 섭취 시 독성, 어린이 손이 닿지 않게",
    "cinnamaldehyde": "신남알데하이드 — 강한 감작 물질",
    "hinokitiol": "히노키티올 — 상용 향료 아님, 연구·미량",
}


@dataclass(frozen=True)
class Carrier:
    name: str
    ratio: float          # share of the carrier (base) phase
    density_g_ml: float
    role: str = ""


@dataclass(frozen=True)
class ProductType:
    id: str
    name_ko: str
    name_en: str
    load_default: float
    load_min: float
    load_max: float
    carriers: tuple[Carrier, ...]
    description: str
    cautions: tuple[str, ...] = ()
    exposure: str = "skin"      # skin | surface
    cap_scale: float = 1.0      # relaxed ceiling factor for non-skin exposure routes

    def as_dict(self) -> dict:
        return {
            "id": self.id,
            "name_ko": self.name_ko,
            "name_en": self.name_en,
            "load_default": self.load_default,
            "load_min": self.load_min,
            "load_max": self.load_max,
            "carriers": [
                {"name": c.name, "ratio": c.ratio, "density_g_ml": c.density_g_ml, "role": c.role}
                for c in self.carriers
            ],
            "description": self.description,
            "cautions": list(self.cautions),
            "exposure": self.exposure,
            "cap_scale": self.cap_scale,
        }


PRODUCT_TYPES: dict[str, ProductType] = {
    "reed_diffuser": ProductType(
        id="reed_diffuser",
        name_ko="리드 디퓨저",
        name_en="Reed diffuser",
        load_default=20.0, load_min=15.0, load_max=25.0,
        carriers=(
            Carrier("다이프로필렌글리콜(DPG)", 0.55, 1.022, "점도·발향 조절"),
            Carrier("아이소프로필 미리스테이트(IPM)", 0.25, 0.853, "피부·표면 안전성이 높은 캐리어"),
            Carrier("에탄올 95%", 0.20, 0.805, "초기 발향"),
        ),
        description="막대에 향을 태워 공간으로 퍼뜨리는 무전원 확산 방식.",
        cautions=("가연성 액체 — 화기·직사광선 금지", "나무·가구 표면에 닿으면 얼룩이 남을 수 있음"),
        exposure="surface", cap_scale=6.0,
    ),
    "room_spray": ProductType(
        id="room_spray",
        name_ko="룸 스프레이",
        name_en="Room spray",
        load_default=5.0, load_min=3.0, load_max=8.0,
        carriers=(
            Carrier("에탄올 95%", 0.75, 0.805, "용해·건조"),
            Carrier("정제수", 0.25, 0.998, "자극 완화"),
        ),
        description="에탄올 기반 분무 — 순간 발향이 좋고 잔향은 짧다.",
        cautions=("에탄올 인화성 — 흡연·화기 근처 사용 금지", "물 비율이 높으면 테르펜이 뿌옇게 분리될 수 있음"),
        exposure="surface", cap_scale=3.0,
    ),
    "linen_mist": ProductType(
        id="linen_mist",
        name_ko="린넨·필로우 미스트",
        name_en="Linen & pillow mist",
        load_default=2.0, load_min=1.0, load_max=4.0,
        carriers=(
            Carrier("에탄올 95%", 0.45, 0.805, "용해"),
            Carrier("정제수", 0.55, 0.998, "섬유 잔류 최소화"),
        ),
        description="섬유에 뿌리는 저농도 미스트. 오일 프리로 설계한다.",
        cautions=("오일을 넣으면 얼룩·산패 위험 — 캐리어 오일 금지", "민감성 피부는 베개에 직접 분사하지 않기"),
        exposure="surface", cap_scale=1.5,
    ),
    "eau_de_cologne": ProductType(
        id="eau_de_cologne",
        name_ko="오 드 코롱",
        name_en="Eau de cologne",
        load_default=5.0, load_min=3.0, load_max=8.0,
        carriers=(
            Carrier("에탄올 95%", 0.80, 0.805, "용해·발향"),
            Carrier("정제수", 0.20, 0.998, "자극 완화"),
        ),
        description="가볍게 뿌리는 저농도 향수. 2~3시간 잔향.",
    ),
    "edt": ProductType(
        id="edt",
        name_ko="오 드 뚜왈렛 (EDT)",
        name_en="Eau de toilette",
        load_default=10.0, load_min=8.0, load_max=15.0,
        carriers=(
            Carrier("에탄올 95%", 0.85, 0.805, "용해"),
            Carrier("정제수", 0.15, 0.998, "자극 완화"),
        ),
        description="일상용 향수. 4~6시간 잔향.",
    ),
    "edp": ProductType(
        id="edp",
        name_ko="오 드 퍼퓸 (EDP)",
        name_en="Eau de parfum",
        load_default=20.0, load_min=15.0, load_max=25.0,
        carriers=(
            Carrier("에탄올 95%", 0.80, 0.805, "용해"),
            Carrier("정제수", 0.20, 0.998, "자극 완화"),
        ),
        description="농도 높은 향수. 6~8시간 잔향, 원료 안전 상한 관리가 중요.",
        cautions=("고농도 — 팔 안쪽 패치 테스트 24시간 권장",),
    ),
    "body_oil": ProductType(
        id="body_oil",
        name_ko="바디 오일 퍼퓸",
        name_en="Perfume body oil",
        load_default=2.0, load_min=1.0, load_max=3.0,
        carriers=(
            Carrier("호호바 오일", 0.70, 0.865, "안정성 높은 액체 왁스"),
            Carrier("분획 코코넛 오일", 0.30, 0.930, "가벼운 발림성"),
        ),
        description="오일 베이스에 향을 녹인 밀착형 향. 잔향이 길다.",
        cautions=("오일 산패 — 어두운 곳·6개월 내 사용", "직물 얼룩 주의"),
    ),
    "solid_perfume": ProductType(
        id="solid_perfume",
        name_ko="고체 향 (솔리드 퍼퓸)",
        name_en="Solid perfume",
        load_default=25.0, load_min=20.0, load_max=30.0,
        carriers=(
            Carrier("호호바 오일", 0.60, 0.865, "연화·피부 친화"),
            Carrier("비즈왁스", 0.40, 0.960, "형태 유지"),
        ),
        description="왁스에 향을 담아 손끝으로 바르는 형태. 휴대가 쉽다.",
        cautions=("왁스 녹이는 과정의 화상 주의", "고체 원료는 미리 분쇄·용해"),
    ),
    "scent_card": ProductType(
        id="scent_card",
        name_ko="시향지·시향 키트",
        name_en="Scent card & test kit",
        load_default=1.0, load_min=0.5, load_max=2.0,
        carriers=(
            Carrier("에탄올 95%", 0.90, 0.805, "희석·신속 건조"),
            Carrier("정제수", 0.10, 0.998, "자극 완화"),
        ),
        description="산림 피톤치드·정유를 1% 수준으로 희석해 시향지에 적셔 향을 평가하는 용도. 제품이 아닌 평가 도구.",
        cautions=(
            "시향지에 적신 액체를 피부에 묻히지 마세요",
            "밀폐 용기·직사광선 금지, 한 번 적신 시향지는 재사용하지 않기",
            "향을 오래 맡지 말고 짧게 끊어 맡기(후각 피로)",
        ),
        exposure="surface", cap_scale=1.0,
    ),
}

REQUIRED_RATIO_TOLERANCE = 0.5   # %p


def _josa_eun(word: str) -> str:
    """'은/는' by the final consonant of the last syllable (Korean particle)."""
    w = str(word).strip()
    if not w:
        return "는"
    code = ord(w[-1])
    if not 0xAC00 <= code <= 0xD7A3:
        return "는"
    return "은" if (code - 0xAC00) % 28 else "는"

#: Working top/middle/base bands for a *balanced* blend, as % of the concentrate.
#: These are perfumery working ranges assembled from public blending practice, not
#: measurements: a chypre, a soliflore or a diffuser refill can be balanced and
#: still sit outside them.  They exist to make an imbalance visible and to give the
#: headroom advice a direction, and every value derived from them is ``heuristic``.
NOTE_TARGETS: dict[str, dict[str, tuple[float, float]]] = {
    "skin": {"top": (15.0, 35.0), "middle": (30.0, 50.0), "base": (20.0, 40.0)},
    "surface": {"top": (10.0, 30.0), "middle": (25.0, 45.0), "base": (30.0, 55.0)},
}

#: A single material taking this much of the concentrate is worth flagging.
SINGLE_MATERIAL_SHARE_WARN = 50.0
#: Below this many materials a note pyramid cannot be read as a pyramid.
MIN_MATERIALS = 3


@dataclass
class MaterialRow:
    id: str
    name_ko: str
    name: str
    note: str
    share_pct: float            # share of the concentrate
    volume_ml: float            # neat material volume in the bottle
    mass_g: float               # neat material mass in the bottle
    finished_pct_ww: float      # mass % of the finished product
    cap_pct: float              # effective working ceiling for this exposure route
    cap_ratio: float            # finished_pct_ww / cap_pct
    status: str                 # ok | caution | over
    is_solid: bool
    allergen: bool
    cap_base_pct: float = 0.0   # ceiling before the exposure-route factor

    def as_dict(self) -> dict:
        return {
            "id": self.id, "name_ko": self.name_ko, "name": self.name,
            "note": self.note, "share_pct": round(self.share_pct, 2),
            "volume_ml": round(self.volume_ml, 3), "mass_g": round(self.mass_g, 3),
            "finished_pct_ww": round(self.finished_pct_ww, 4),
            "cap_pct": round(self.cap_pct, 3), "cap_base_pct": self.cap_base_pct,
            "cap_ratio": round(self.cap_ratio, 3),
            "status": self.status, "is_solid": self.is_solid, "allergen": self.allergen,
        }


@dataclass
class Formula:
    product_type: ProductType
    volume_ml: float
    load_pct: float
    rows: list[MaterialRow]
    carrier_rows: list[dict]
    total_mass_g: float
    fragrance_mass_g: float
    fragrance_volume_ml: float
    finished_load_pct_ww: float
    status: str                       # ok | caution | over
    warnings: list[str] = field(default_factory=list)
    allergens: list[str] = field(default_factory=list)
    note_balance: dict[str, float] = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {
            "product_type": self.product_type.as_dict(),
            "volume_ml": self.volume_ml,
            "load_pct": self.load_pct,
            "rows": [r.as_dict() for r in self.rows],
            "carrier_rows": self.carrier_rows,
            "total_mass_g": round(self.total_mass_g, 3),
            "fragrance_mass_g": round(self.fragrance_mass_g, 3),
            "fragrance_volume_ml": round(self.fragrance_volume_ml, 3),
            "finished_load_pct_ww": round(self.finished_load_pct_ww, 3),
            "status": self.status,
            "warnings": self.warnings,
            "allergens": self.allergens,
            "note_balance": {k: round(v, 3) for k, v in self.note_balance.items()},
        }


def product_types() -> list[ProductType]:
    return list(PRODUCT_TYPES.values())


def get_product_type(product_type: str) -> ProductType:
    key = (product_type or "").strip().lower()
    if key in PRODUCT_TYPES:
        return PRODUCT_TYPES[key]
    for pt in PRODUCT_TYPES.values():
        if key in (pt.name_ko.lower(), pt.name_en.lower()):
            return pt
    raise KeyError(f"unknown product type: {product_type!r}")


def _normalise(accord: Mapping[str, float]) -> dict[str, float]:
    cleaned = {k: float(v) for k, v in accord.items() if float(v) > 0}
    if not cleaned:
        raise ValueError("accord must contain at least one material with a positive share")
    total = sum(cleaned.values())
    return {k: v / total * 100.0 for k, v in cleaned.items()}


def formulate(
    product_type: str,
    volume_ml: float,
    load_pct: float | None = None,
    accord: Mapping[str, float] | None = None,
) -> Formula:
    """Build a formula with per-material grams, millilitres and a safety verdict."""
    pt = get_product_type(product_type)
    if volume_ml <= 0:
        raise ValueError("volume_ml must be positive")
    load = pt.load_default if load_pct is None else float(load_pct)
    if load <= 0:
        raise ValueError("load_pct must be positive")
    if accord is None:
        raise ValueError("accord is required ({molecule_id: share_pct})")

    shares = _normalise(accord)
    warnings: list[str] = []

    frag_volume = volume_ml * load / 100.0
    base_volume = volume_ml - frag_volume

    rows: list[MaterialRow] = []
    frag_mass = 0.0
    for mid, share in shares.items():
        m = mol_lib.get(mid)
        neat_vol = frag_volume * share / 100.0
        neat_mass = neat_vol * m.density_or()
        frag_mass += neat_mass
        rows.append(MaterialRow(
            id=m.id, name_ko=m.name_ko, name=m.name, note=m.note,
            share_pct=share, volume_ml=neat_vol, mass_g=neat_mass,
            finished_pct_ww=0.0, cap_pct=m.working_cap_pct * pt.cap_scale, cap_ratio=0.0,
            cap_base_pct=m.working_cap_pct,
            status="ok", is_solid=m.is_solid, allergen=m.id in EU_DECLARABLE_ALLERGENS,
        ))

    carrier_rows = []
    base_mass = 0.0
    for carrier in pt.carriers:
        vol = base_volume * carrier.ratio
        mass = vol * carrier.density_g_ml
        base_mass += mass
        carrier_rows.append({
            "name": carrier.name, "role": carrier.role,
            "ratio_pct": round(carrier.ratio * 100, 2),
            "volume_ml": round(vol, 3), "mass_g": round(mass, 3),
            "density_g_ml": carrier.density_g_ml,
        })

    total_mass = frag_mass + base_mass
    finished_load = frag_mass / total_mass * 100.0 if total_mass else 0.0

    worst = 0.0
    allergens: list[str] = []
    for row in rows:
        row.finished_pct_ww = row.mass_g / total_mass * 100.0 if total_mass else 0.0
        row.cap_ratio = row.finished_pct_ww / row.cap_pct if row.cap_pct else 0.0
        if row.cap_ratio > 1.0:
            row.status = "over"
        elif row.cap_ratio >= 0.6:
            row.status = "caution"
        worst = max(worst, row.cap_ratio)
        if row.allergen and row.finished_pct_ww >= 0.001:
            allergens.append(row.name_ko)

    note_balance = {n: 0.0 for n in mol_lib.NOTES}
    for row in rows:
        note_balance[row.note] += row.share_pct / 100.0

    # ---- safety gate -------------------------------------------------
    if load > pt.load_max:
        warnings.append(
            f"부향률 {load:g}%가 {pt.name_ko} 권장 상한({pt.load_max:g}%)을 넘습니다 — "
            "향이 뭉개지고 피부·호흡기 자극 위험이 커집니다."
        )
    if load < pt.load_min:
        warnings.append(f"부향률 {load:g}%는 {pt.name_ko} 권장 하한({pt.load_min:g}%)보다 낮습니다 — 잔향이 거의 없습니다.")

    if pt.cap_scale != 1.0:
        warnings.append(
            f"노출 경로 보정: {pt.name_ko}{_josa_eun(pt.name_ko)} 피부 도포 제품이 아니라 "
            f"공간 확산·분무 제형이므로 상한을 ×{pt.cap_scale:g}로 완화해 판정했습니다 "
            "(피부 기준 상한 × 노출 경로 계수). 환기·영유아·반려동물 주의는 완화되지 않습니다."
        )

    over = [r for r in rows if r.status == "over"]
    for row in over:
        warnings.append(
            f"{row.name_ko}: 완성품 {row.finished_pct_ww:.3f}% (적용 상한 {row.cap_pct:g}% = "
            f"피부 기준 {row.cap_base_pct:g}% × {pt.cap_scale:g}) — "
            f"{row.cap_ratio:.1f}배 초과. 배합비를 줄이거나 부향률을 낮추세요."
        )
    caution = [r for r in rows if r.status == "caution"]
    for row in caution:
        warnings.append(
            f"{row.name_ko}: 완성품 {row.finished_pct_ww:.3f}% — 적용 상한의 {row.cap_ratio * 100:.0f}%. "
            f"({mol_lib.get(row.id).cap_basis})"
        )

    pet_flags = [CHILD_PET_FLAGS[r.id] for r in rows if r.id in CHILD_PET_FLAGS]
    if pet_flags:
        warnings.append("영유아·반려동물 주의 성분: " + "; ".join(pet_flags))

    alcohol_ratio = sum(c.ratio for c in pt.carriers if "에탄올" in c.name)
    if alcohol_ratio > 0.3:
        warnings.append("에탄올 비율이 높습니다 — 인화성 액체이므로 화기·정전기·직사광선을 피하세요.")

    water_ratio = sum(c.ratio for c in pt.carriers if "수" in c.name)
    if water_ratio >= 0.5 and load >= 3:
        warnings.append("물 비율이 높습니다 — 테르펜이 뿌옇게 분리될 수 있어 사용 전 흔들어 쓰는 제형으로 설계하세요.")

    solids = [r for r in rows if r.is_solid]
    if solids:
        warnings.append(
            "고체 원료(" + ", ".join(r.name_ko for r in solids) + ")는 부피 대신 무게로 달아 "
            "에탄올이나 오일에 먼저 녹인 뒤 섞으세요. 시간이 지나면 결정이 석출될 수 있습니다."
        )

    if finished_load > load * 1.02:
        warnings.append(
            "캐리어 밀도가 낮아 향의 질량 비율(w/w)이 부피 기준(w/v)보다 높습니다 — "
            "수치를 라벨에 적을 때는 w/w를 쓰세요."
        )

    warnings.extend(pt.cautions)

    status = "over" if (over or load > pt.load_max) else ("caution" if caution else "ok")

    return Formula(
        product_type=pt,
        volume_ml=float(volume_ml),
        load_pct=load,
        rows=sorted(rows, key=lambda r: (mol_lib.NOTES.index(r.note), -r.share_pct)),
        carrier_rows=carrier_rows,
        total_mass_g=total_mass,
        fragrance_mass_g=frag_mass,
        fragrance_volume_ml=frag_volume,
        finished_load_pct_ww=finished_load,
        status=status,
        warnings=warnings,
        allergens=sorted(set(allergens)),
        note_balance=note_balance,
    )


def safety_sweep(molecule_id: str, product_type: str, volume_ml: float = 50.0) -> dict:
    """How much of one material is still inside its ceiling, at a given load."""
    pt = get_product_type(product_type)
    m = mol_lib.get(molecule_id)
    # mass fraction of the concentrate in the bottle at the default load, mass basis
    probe = propose_max_share(molecule_id, product_type)
    return {
        "molecule": m.id,
        "product_type": pt.id,
        "cap_pct": m.working_cap_pct,
        "max_safe_share_pct_of_concentrate": probe,
        "load_pct": pt.load_default,
        "basis": m.cap_basis,
    }


def propose_max_share(molecule_id: str, product_type: str, load_pct: float | None = None) -> float:
    """Largest share of the concentrate (%) that keeps a material under its ceiling."""
    pt = get_product_type(product_type)
    m = mol_lib.get(molecule_id)
    load = pt.load_default if load_pct is None else load_pct
    # finished % ≈ load * share * (fragrance density / bottle density); use 1.0 as first order
    share = m.working_cap_pct * pt.cap_scale / load * 100.0
    return round(min(100.0, max(0.0, share)), 2)


def _accord_of(formula: Formula) -> dict[str, float]:
    return {row.id: row.share_pct for row in formula.rows}


def refit(formula: Formula, changes: Mapping[str, float]) -> Formula:
    """Re-formulate the same bottle with some material shares replaced.

    Used by :func:`balance_diagnosis` so a suggested reduction is not just claimed
    but recomputed with the same arithmetic the report shows.
    """
    accord = _accord_of(formula)
    accord.update({k: float(v) for k, v in changes.items()})
    return formulate(formula.product_type.id, formula.volume_ml, formula.load_pct, accord)


def max_load_for_composition(formula: Formula, upper: float = 60.0) -> float:
    """Largest load (%) that keeps this exact composition inside every ceiling.

    Numeric bisection over :func:`formulate`, so the value is the same arithmetic
    the STUDIO table uses.  It ignores the product's *recommended* load range,
    which is reported separately by the caller.
    """
    def worst(load: float) -> float:
        probe = formulate(formula.product_type.id, formula.volume_ml, load, _accord_of(formula))
        return max((r.cap_ratio for r in probe.rows), default=0.0)

    if worst(0.5) > 1.0:
        return 0.5
    lo, hi = 0.5, upper
    if worst(hi) <= 1.0:
        return upper
    for _ in range(40):
        mid = (lo + hi) / 2
        if worst(mid) <= 1.0:
            lo = mid
        else:
            hi = mid
    return round(lo, 1)


def max_share_for_material(formula: Formula, molecule_id: str,
                           target_ratio: float = 1.0) -> float:
    """Largest share (%) of this concentrate that keeps one material at/below a cap ratio.

    ``target_ratio`` defaults to 1.0 (the ceiling itself); pass 0.6 to ask how much
    of a material fits inside the *caution-free* part of the range.
    """
    row = next((r for r in formula.rows if r.id == molecule_id), None)
    if row is None:
        raise KeyError(f"{molecule_id!r} is not part of this formula")
    if row.cap_ratio <= target_ratio:
        return round(row.share_pct, 1)

    def ratio_at(share: float) -> float:
        try:
            probe = refit(formula, {molecule_id: share})
        except ValueError:   # every share became zero — nothing left to be over
            return 0.0
        r = next((r for r in probe.rows if r.id == molecule_id), None)
        return r.cap_ratio if r else 0.0

    lo, hi = 0.0, row.share_pct
    if ratio_at(lo) > target_ratio:  # cannot happen with the gates as written, but stay honest
        return 0.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if ratio_at(mid) <= target_ratio:
            lo = mid
        else:
            hi = mid
    # rounding to 0.1 can push the value back over the target — settle downward
    share = round(lo, 1)
    while share > 0 and ratio_at(share) > target_ratio:
        share = round(share - 0.1, 1)
    return max(0.0, share)


def balance_diagnosis(formula: Formula) -> dict:
    """Note-pyramid bias and headroom-based corrections for one formula.

    Returns flags (which note band is off and in which direction), the materials
    that sit over or near their ceiling together with the largest share each can
    still carry, the largest load this composition tolerates, and concrete
    suggestions that have been **recomputed** with :func:`refit` before they are
    stated.  All of it is heuristic working advice, not a safety assessment.
    """
    pt = formula.product_type
    targets = NOTE_TARGETS.get(pt.exposure, NOTE_TARGETS["skin"])
    shares = {note: formula.note_balance.get(note, 0.0) * 100.0 for note in mol_lib.NOTES}
    flags: list[dict] = []
    for note in mol_lib.NOTES:
        lo, hi = targets[note]
        value = shares[note]
        if value > hi + 0.5:
            flags.append({
                "code": f"{note}_heavy",
                "note": note,
                "label_ko": f"{mol_lib.NOTE_LABELS_KO[note]} 노트 편중",
                "detail_ko": (
                    f"{mol_lib.NOTE_LABELS_KO[note]} 노트가 {value:.1f}%로 작업 범위 "
                    f"{lo:g}–{hi:g}%를 넘습니다."
                ),
                "excess_pp": round(value - hi, 1),
            })
        elif value < lo - 0.5:
            flags.append({
                "code": f"{note}_thin",
                "note": note,
                "label_ko": f"{mol_lib.NOTE_LABELS_KO[note]} 노트 부족",
                "detail_ko": (
                    f"{mol_lib.NOTE_LABELS_KO[note]} 노트가 {value:.1f}%로 작업 범위 "
                    f"{lo:g}–{hi:g}%에 못 미칩니다."
                ),
                "excess_pp": round(lo - value, 1),
            })
    if len(formula.rows) < MIN_MATERIALS:
        flags.append({
            "code": "few_materials",
            "note": None,
            "label_ko": "원료 수 부족",
            "detail_ko": f"원료가 {len(formula.rows)}종입니다 — 노트 피라미드를 읽으려면 최소 {MIN_MATERIALS}종이 필요합니다.",
            "excess_pp": 0.0,
        })
    biggest = max(formula.rows, key=lambda r: r.share_pct) if formula.rows else None
    if biggest and biggest.share_pct >= SINGLE_MATERIAL_SHARE_WARN:
        flags.append({
            "code": "single_material",
            "note": biggest.note,
            "label_ko": "단일 원료 비중 과다",
            "detail_ko": f"{biggest.name_ko} 한 종이 농축액의 {biggest.share_pct:.1f}%를 차지합니다.",
            "excess_pp": 0.0,
        })

    tight: list[dict] = []
    caps: dict[str, float] = {}
    for row in sorted(formula.rows, key=lambda r: -r.cap_ratio):
        if row.status == "ok":
            continue
        target_ratio = 1.0 if row.status == "over" else 0.6
        cap_share = max_share_for_material(formula, row.id, target_ratio=target_ratio)
        caps[row.id] = cap_share
        tight.append({
            "id": row.id,
            "name_ko": row.name_ko,
            "status": row.status,
            "finished_pct_ww": round(row.finished_pct_ww, 4),
            "cap_pct": round(row.cap_pct, 3),
            "cap_ratio": round(row.cap_ratio, 3),
            "share_pct": round(row.share_pct, 2),
            "max_share_pct": cap_share,
            "reduction_pp": round(row.share_pct - cap_share, 1),
        })
    # a reduction only helps if the removed share goes somewhere: hand it to the
    # materials that are inside their ceiling, in proportion to their current share
    accord = _accord_of(formula)
    deficit = 0.0
    for mid, cap_share in caps.items():
        deficit += max(0.0, accord[mid] - cap_share)
        accord[mid] = cap_share
    pool = [mid for mid in accord if mid not in caps and accord[mid] > 0]
    if deficit > 0 and pool:
        pool_total = sum(accord[mid] for mid in pool)
        for mid in pool:
            accord[mid] += deficit * accord[mid] / pool_total
    verified = formula
    if tight:
        try:
            verified = formulate(formula.product_type.id, formula.volume_ml, formula.load_pct, accord)
        except ValueError:   # all shares reduced to zero; the ceiling advice is the load ceiling
            verified = formula
    worst_ratio = max((r.cap_ratio for r in formula.rows), default=0.0)
    headroom = round(max(0.0, 1.0 - worst_ratio) * 100.0, 1)
    load_ceiling = max_load_for_composition(formula)

    suggestions: list[str] = []
    over = [t for t in tight if t["status"] == "over"]
    caution = [t for t in tight if t["status"] == "caution"]
    if over:
        parts = ", ".join(f"{t['name_ko']} {t['share_pct']:.1f}%→{t['max_share_pct']:.1f}%" for t in over)
        tail = (
            f"줄인 몫을 상한 안에 있는 원료에 나눠 재계산하면 판정은 '{status_ko(verified.status)}'입니다."
            if pool else
            "다만 상한에 걸린 원료가 조성의 전부라 비중만 바꿔서는 해결되지 않습니다 — "
            "상한이 높은 원료를 더하거나 부향률을 낮추세요."
        )
        suggestions.append(f"상한 초과 원료를 줄이세요 — {parts}. {tail}")
        suggestions.append(
            f"조성을 그대로 두려면 부향률을 {load_ceiling:g}% 이하로 낮춰야 상한 안에 들어옵니다."
        )
    movable = [t for t in caution if t["reduction_pp"] >= 0.1]
    if movable and not over:
        parts = ", ".join(f"{t['name_ko']} {t['share_pct']:.1f}%→{t['max_share_pct']:.1f}%" for t in movable)
        suggestions.append(
            f"상한의 60%를 넘는 원료가 있습니다 — {parts}로 낮추면 감작 여유가 생깁니다 "
            f"(현재 판정은 '{status_ko(formula.status)}')."
        )
    if not tight and headroom >= 40.0:
        suggestions.append(
            f"상한 여유가 {headroom:.1f}% 남아 있습니다 — 이 조성은 부향률 {load_ceiling:g}%까지 "
            f"상한 안에 들어옵니다(권장 범위 {pt.load_min:g}–{pt.load_max:g}%는 별도로 지키세요)."
        )

    for flag in flags:
        if flag["code"].endswith("_heavy"):
            note = flag["note"]
            _, hi = targets[note]
            candidates = [r for r in formula.rows if r.note == note and r.status == "ok"]
            donor = max(candidates, key=lambda r: r.share_pct) if candidates else None
            text = f"{flag['detail_ko']} {flag['excess_pp']:g}%p만큼 다른 노트로 옮기는 것을 검토하세요"
            if donor:
                move = round(min(flag["excess_pp"], donor.share_pct * 0.6), 1)
                text += (f" (예: {donor.name_ko} {donor.share_pct:.1f}%에서 {move:g}%p 감소 → "
                         f"{max(0.0, donor.share_pct - move):.1f}%)")
            suggestions.append(text + f" — 작업 범위 상단은 {hi:g}%입니다.")
        elif flag["code"].endswith("_thin"):
            note = flag["note"]
            lo, _ = targets[note]
            pool = [r for r in formula.rows if r.status == "ok" and r.note != note]
            pool.sort(key=lambda r: r.share_pct, reverse=True)
            text = f"{flag['detail_ko']} {flag['excess_pp']:g}%p 늘리는 것을 검토하세요"
            if pool:
                donor = pool[0]
                move = round(min(flag["excess_pp"], donor.share_pct * 0.6), 1)
                text += f" (예: {donor.name_ko}에서 {move:g}%p 감소 → 해당 노트로 이동)"
            suggestions.append(text + f" — 작업 범위 하단은 {lo:g}%입니다.")
        elif flag["code"] == "few_materials":
            suggestions.append(flag["detail_ko"] + " 원료를 더하면 향조·노트를 나눠 설계할 수 있습니다.")
        elif flag["code"] == "single_material":
            suggestions.append(flag["detail_ko"] + " 한 원료가 절반을 넘으면 다른 노트가 눌립니다.")

    if not flags and not tight:
        suggestions.insert(0, "노트 균형과 안전 상한이 모두 작업 범위 안에 있습니다.")

    return {
        "note_share_pct": {n: round(v, 2) for n, v in shares.items()},
        "targets_pct": {n: {"min": targets[n][0], "max": targets[n][1]} for n in mol_lib.NOTES},
        "target_basis": "휴리스틱 — 공개 조향 관행을 요약한 작업 범위",
        "flags": flags,
        "tight_materials": tight,
        "max_cap_ratio": round(worst_ratio, 3),
        "headroom_pct": headroom,
        "load_ceiling_pct": load_ceiling,
        "recommended_load_pct": {"min": pt.load_min, "max": pt.load_max},
        "verified_status_after_suggestions": verified.status,
        "suggestions": suggestions,
        "boundary_ko": (
            "노트 작업 범위와 보완 제안은 공개 조향 관행을 요약한 휴리스틱입니다. "
            "제안값은 같은 계량 모델로 재계산해 상한 이내임을 확인한 값이지만, "
            "향의 좋음·지속시간·안전성 평가를 보장하지 않습니다."
        ),
    }


def status_ko(status: str) -> str:
    """Korean label for a verdict (ok / caution / over)."""
    return {"ok": "적합", "caution": "주의", "over": "상한 초과"}.get(status, status)


_status_ko = status_ko   # kept for callers written before 0.3.0


def dilution_table(product_type: str, volume_ml: float = 50.0,
                   loads: tuple[float, ...] = (5, 10, 15, 20, 25, 30)) -> list[dict]:
    pt = get_product_type(product_type)
    out = []
    for load in loads:
        out.append({
            "load_pct": load,
            "fragrance_ml": round(volume_ml * load / 100, 2),
            "base_ml": round(volume_ml * (1 - load / 100), 2),
            "within_range": pt.load_min <= load <= pt.load_max,
        })
    return out


# ---------------------------------------------------------------- scenarios (0.4)
#: The same concentrate judged on three exposure routes.  A blend that is fine on
#: a scent card at 1 % is not automatically fine at 20 % on skin, and a diffuser
#: is judged against the room-air route rather than a dermal dose — the point of
#: the comparison is to make that difference visible in one table.
SCENARIOS: tuple[dict, ...] = (
    {
        "id": "skin_leave_on",
        "label_ko": "피부 도포 (리브온)",
        "label_en": "Skin leave-on",
        "product_type": "edp",
        "ifra_category": "IFRA Cat.4 (fine fragrance, leave-on)",
        "volume_ml": 50.0,
        "load_pct": 20.0,
        "purpose_ko": "피부에 남는 향수로 쓸 때의 감작·자극 상한을 봅니다.",
    },
    {
        "id": "ambient_diffuser",
        "label_ko": "공간 디퓨징",
        "label_en": "Ambient diffuser",
        "product_type": "reed_diffuser",
        "ifra_category": "IFRA Cat.10A (air care, 비에어로졸)",
        "volume_ml": 100.0,
        "load_pct": 20.0,
        "purpose_ko": "리드 디퓨저·룸 스프레이처럼 공기로 퍼뜨릴 때 상한을 완화해 봅니다.",
    },
    {
        "id": "forest_card",
        "label_ko": "산림 피톤치드 시향",
        "label_en": "Forest phytoncide scent card",
        "product_type": "scent_card",
        "ifra_category": "평가용 시향지 — IFRA 제품 범주 밖",
        "volume_ml": 10.0,
        "load_pct": 1.0,
        "purpose_ko": "1% 시향지·시향 키트로 숲 향을 평가할 때의 가장 보수적인 조건입니다.",
    },
)


def scenarios() -> list[dict]:
    """The scenario definitions with their product type resolved."""
    out: list[dict] = []
    for s in SCENARIOS:
        pt = PRODUCT_TYPES[s["product_type"]]
        out.append({
            **s,
            "product_type_name_ko": pt.name_ko,
            "exposure": pt.exposure,
            "cap_scale": pt.cap_scale,
            "recommended_load_pct": {"min": pt.load_min, "max": pt.load_max},
        })
    return out


def get_scenario(scenario_id: str) -> dict:
    for s in scenarios():
        if s["id"] == scenario_id:
            return s
    raise KeyError(f"unknown scenario {scenario_id!r}; choose from {[s['id'] for s in SCENARIOS]}")


SCENARIO_BOUNDARY_KO = (
    "세 시나리오는 같은 조성을 노출 경로만 바꿔 같은 계량 모델로 계산한 것입니다. "
    "판정·상한·최대 부향률은 모두 휴리스틱 안전 게이트와 노트 작업 범위에서 나온 값이며, "
    "IFRA 인증·규제 판단·화장품 안전성 평가가 아닙니다. 시향지(1%)에서 적합한 조성이 "
    "피부 도포(20%)에서도 적합하다는 것을 뜻하지 않습니다."
)


def evaluate_scenarios(
    composition: Mapping[str, float],
    load_pct_map: Mapping[str, float] | None = None,
    volume_ml_map: Mapping[str, float] | None = None,
) -> dict:
    """Judge one composition on skin leave-on, ambient diffusing and a 1% scent card.

    Returns the safety verdict (``status``, ``headroom_pct``, ``max_cap_ratio``), the
    note-balance diagnosis flags and the largest load that keeps every material
    inside its ceiling (``max_load_pct``) for each scenario, plus a short summary of
    which route is the binding one.  Same arithmetic as :func:`formulate` and
    :func:`balance_diagnosis`; no second model.
    """
    if not composition:
        raise ValueError("조성이 비어 있습니다 — 원료 비중을 하나 이상 넣으세요.")
    shares = _normalise(composition)
    load_map = {str(k): float(v) for k, v in (load_pct_map or {}).items()}
    volume_map = {str(k): float(v) for k, v in (volume_ml_map or {}).items()}

    rows: list[dict] = []
    for s in scenarios():
        volume = volume_map.get(s["id"], s["volume_ml"])
        load = load_map.get(s["id"], s["load_pct"])
        formula = formulate(s["product_type"], volume, load, shares)
        diag = balance_diagnosis(formula)
        flags = diag["flags"]
        outside = [f["label_ko"] for f in flags
                   if f["code"].endswith(("_heavy", "_thin"))]
        rows.append({
            "id": s["id"],
            "label_ko": s["label_ko"],
            "label_en": s["label_en"],
            "purpose_ko": s["purpose_ko"],
            "ifra_category": s["ifra_category"],
            "product_type": s["product_type"],
            "product_type_name_ko": s["product_type_name_ko"],
            "exposure": s["exposure"],
            "cap_scale": s["cap_scale"],
            "volume_ml": round(volume, 3),
            "load_pct": round(load, 3),
            "finished_load_pct_ww": round(formula.finished_load_pct_ww, 3),
            "status": formula.status,
            "status_ko": status_ko(formula.status),
            "max_cap_ratio": diag["max_cap_ratio"],
            "headroom_pct": diag["headroom_pct"],
            "max_load_pct": diag["load_ceiling_pct"],
            "recommended_load_pct": {"min": s["recommended_load_pct"]["min"],
                                     "max": s["recommended_load_pct"]["max"]},
            "within_recommended_load": (
                s["recommended_load_pct"]["min"] <= load <= s["recommended_load_pct"]["max"]
            ),
            "recommended_range_safe": diag["load_ceiling_pct"] >= s["recommended_load_pct"]["max"],
            "allergens": list(formula.allergens),
            "warnings": len(formula.warnings),
            "note_share_pct": diag["note_share_pct"],
            "balance_flags": [f["code"] for f in flags],
            "outside_bands": outside,
            "tight_materials": [t["name_ko"] for t in diag["tight_materials"]],
            "headroom_limited_by": (
                max(formula.rows, key=lambda r: r.cap_ratio).name_ko if formula.rows else None
            ),
        })

    def _rank(key: str) -> dict:
        return min(rows, key=lambda r: r[key])

    binding = _rank("max_load_pct")
    loosest = max(rows, key=lambda r: r["max_load_pct"])
    roomiest = max(rows, key=lambda r: r["headroom_pct"])
    status_line = " · ".join(f"{r['label_ko']} {r['status_ko']}" for r in rows)
    summary = {
        "binding_scenario": binding["id"],
        "binding_scenario_ko": binding["label_ko"],
        "lowest_max_load_pct": binding["max_load_pct"],
        "loosest_scenario": loosest["id"],
        "loosest_scenario_ko": loosest["label_ko"],
        "highest_max_load_pct": loosest["max_load_pct"],
        "roomiest_at_default": roomiest["id"],
        "roomiest_at_default_ko": roomiest["label_ko"],
        "highest_headroom_pct": roomiest["headroom_pct"],
        "worst_status": ("over" if any(r["status"] == "over" for r in rows)
                         else "caution" if any(r["status"] == "caution" for r in rows)
                         else "ok"),
        "status_counts": {k: sum(1 for r in rows if r["status"] == k)
                          for k in ("ok", "caution", "over")},
        "status_line_ko": status_line,
        "summary_ko": (
            f"같은 조성으로 상한을 지키며 넣을 수 있는 부향률은 {binding['label_ko']}에서 가장 낮고 "
            f"({binding['max_load_pct']:g}%), {loosest['label_ko']}에서 가장 높습니다"
            f"({loosest['max_load_pct']:g}%). 기본 조건 판정: {status_line}."
        ),
    }
    return {
        "materials": len(shares),
        "scenarios": rows,
        "summary": summary,
        "note_share_pct": rows[0]["note_share_pct"] if rows else {},
        "boundary_ko": SCENARIO_BOUNDARY_KO,
    }


# ------------------------------------------------------------- accord presets (0.4)
#: Three representative natural accords for the STUDIO preset buttons.  Shares are
#: working starting points assembled from the library (not commercial formulas),
#: and every one of them still goes through the same safety gate and note-balance
#: diagnosis as a hand-built blend.
ACCORD_PRESETS: tuple[dict, ...] = (
    {
        "id": "preset-hinoki-phytoncide",
        "name_ko": "편백 피톤치드",
        "name_en": "Hinoki phytoncide",
        "description_ko": "편백·삼나무 계열의 숲 향 — 시트러스 탑과 우디·캠퍼 베이스.",
        "product_hint": "edp",
        "load_pct": 15.0,
        "materials": {
            "alpha-pinene": 30.0, "beta-pinene": 8.0, "sabinene": 6.0, "limonene": 8.0,
            "eucalyptol": 8.0, "bornyl acetate": 10.0, "camphor": 2.0,
            "alpha-terpineol": 6.0, "beta-caryophyllene": 6.0, "cedrol": 10.0,
            "alpha-cedrene": 4.0, "hinokitiol": 2.0,
        },
    },
    {
        "id": "preset-lavender-relax",
        "name_ko": "라벤더 릴랙스",
        "name_en": "Lavender relax",
        "description_ko": "라벤더 꽃의 플로럴–허브 균형. 리날룰·리날릴 아세테이트 중심.",
        "product_hint": "reed_diffuser",
        "load_pct": 20.0,
        "materials": {
            "linalool": 34.0, "linalyl acetate": 26.0, "terpinen-4-ol": 8.0,
            "alpha-terpineol": 6.0, "geraniol": 7.0, "citronellol": 5.0,
            "camphor": 2.0, "limonene": 5.0, "beta-caryophyllene": 7.0,
        },
    },
    {
        "id": "preset-citrus-herb",
        "name_ko": "시트러스 허브",
        "name_en": "Citrus herb",
        "description_ko": "리모넨·리날룰 중심의 밝은 시트러스에 그린 허브와 약간의 꽃 향.",
        "product_hint": "edt",
        "load_pct": 10.0,
        "materials": {
            "limonene": 26.0, "myrcene": 8.0, "alpha-pinene": 6.0, "linalool": 20.0,
            "linalyl acetate": 10.0, "geraniol": 8.0, "citronellol": 6.0,
            "cis-3-hexen-1-ol": 4.0, "beta-caryophyllene": 7.0, "coumarin": 4.0,
            "eugenol": 1.0,
        },
    },
)


def accord_presets() -> list[dict]:
    """Preset accords with their normalised shares and a quick safety label."""
    out: list[dict] = []
    for p in ACCORD_PRESETS:
        shares = _normalise(p["materials"])
        try:
            probe = formulate(p["product_hint"], 50.0, p.get("load_pct"), shares)
        except (KeyError, ValueError):  # pragma: no cover - presets are fixed data
            status = "unknown"
        else:
            status = probe.status
        out.append({
            **{k: v for k, v in p.items() if k != "materials"},
            "materials": {k: round(v, 2) for k, v in shares.items()},
            "status_at_hint": status,
        })
    return out
