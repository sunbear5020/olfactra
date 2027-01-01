"""OLFACTRA PROVENANCE — every indicator, its formula, its source, its limit.

Why this module exists
----------------------
OLFACTRA prints numbers, and a number without its provenance is a claim.  This
registry states, for each indicator the engine shows, three things:

``kind``
    * ``measured`` — a value published in a dataset or public record (Pyrfume's
      extracts of Keller 2016 / Dravnieks 1985 / Mainland 2015, PubChem records).
    * ``derived`` — computed from public inputs by a stated, reproducible method
      (dilution arithmetic, RDKit conformers, Crippen LogP, Ertl TPSA).
    * ``heuristic`` — a curated or rule-based ranking aid with no measured
      target (odour-family weights, harmony, the safety working ceiling, the
      schematic docking fit).  Treat these as arguments to test, not facts.

``formula``
    the actual arithmetic, in plain text, so anyone can recompute the number.

``references``
    the DOI/URL a reader can check, with what each source contributes.

``boundary``
    what the indicator does **not** mean.  This is the part that keeps the tool
    honest: a heuristic that is labelled a heuristic cannot be mistaken for a
    measurement, and an unmeasured molecule stays marked as unmeasured.

The same registry feeds the Markdown/Excel reports, the ``/api/provenance``
endpoint and the web workbench's *Methodology & Boundaries* panel, so the paper
trail cannot drift between outputs.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable

#: label + colour key used by every renderer for the three evidence classes
KINDS: dict[str, str] = {
    "measured": "측정",
    "derived": "유도·계산",
    "heuristic": "휴리스틱",
}

KIND_ORDER: tuple[str, ...] = ("measured", "derived", "heuristic")

KIND_DESCRIPTION_KO: dict[str, str] = {
    "measured": "공개 데이터셋·공개 레코드에 실린 실측값입니다. 원문(DOI)에서 직접 확인할 수 있습니다.",
    "derived": "공개 입력값에서 정해진 방법으로 계산한 값입니다. 방법과 입력이 함께 적혀 있어 재현할 수 있습니다.",
    "heuristic": "측정 대상이 없는 규칙·경험 기반 지표입니다. 순위를 돕는 근거일 뿐, 측정값이나 예측이 아닙니다.",
}


@dataclass(frozen=True)
class Reference:
    """One checkable source."""

    label: str
    detail: str
    url: str = ""
    doi: str = ""

    @property
    def link(self) -> str:
        if self.doi:
            return f"https://doi.org/{self.doi}"
        return self.url

    def as_dict(self) -> dict[str, str]:
        return {"label": self.label, "detail": self.detail,
                "url": self.url, "doi": self.doi, "link": self.link}

    def as_markdown(self) -> str:
        tail = f" <{self.link}>" if self.link else ""
        return f"**{self.label}** — {self.detail}{tail}"


@dataclass(frozen=True)
class Indicator:
    """One number the engine shows, with its method and its limit."""

    id: str
    label_ko: str
    label_en: str
    kind: str
    unit: str
    formula: str
    inputs: tuple[str, ...]
    basis_ko: str
    boundary_ko: str
    used_in: tuple[str, ...]
    references: tuple[Reference, ...] = field(default_factory=tuple)
    basis_en: str = ""
    boundary_en: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "label_ko": self.label_ko,
            "label_en": self.label_en,
            "kind": self.kind,
            "kind_label": KINDS[self.kind],
            "unit": self.unit,
            "formula": self.formula,
            "inputs": list(self.inputs),
            "basis_ko": self.basis_ko,
            "boundary_ko": self.boundary_ko,
            "basis_en": self.basis_en,
            "boundary_en": self.boundary_en,
            "used_in": list(self.used_in),
            "references": [r.as_dict() for r in self.references],
        }


# --------------------------------------------------------------------------- sources
_PUBCHEM = Reference(
    "PubChem compound records",
    "분자식·분자량·SMILES·CID — 53개 향료 분자의 공개 레코드",
    url="https://pubchem.ncbi.nlm.nih.gov/",
)
_PYRFUME = Reference(
    "Pyrfume Data (MIT)",
    "공개 후각 데이터의 배포본 — 아래 세 데이터셋을 CID로 매칭해 사용",
    url="https://github.com/pyrfume/pyrfume-data",
    doi="10.1038/s41597-024-04051-z",
)
_KELLER = Reference(
    "Keller & Vosshall 2016",
    "480개 분자의 쾌적도·강도·친숙도 평정(0–100)과 20개 의미 기술어",
    doi="10.1186/s12868-016-0287-2",
)
_DRAVNIEKS = Reference(
    "Dravnieks 1985 (ASTM DS61)",
    "물질별 146개 기술어 향 프로파일",
    doi="10.1520/DS61-EB",
)
_MAINLAND = Reference(
    "Mainland et al. 2015",
    "세포 기반 스크린에서 측정된 인간 후각 수용체 반응",
    doi="10.1038/sdata.2015.2",
)
_RDKIT_ETKDG = Reference(
    "Riniker & Landrum 2015",
    "ETKDG 거리기하 3차원 임베딩 방법",
    doi="10.1021/acs.jcim.5b00654",
)
_MMFF = Reference(
    "Halgren 1996",
    "MMFF94/MMFF94s 힘장 — 임베딩된 구조의 에너지 최소화",
    doi="10.1002/(SICI)1096-987X(199604)17:5/6<490::AID-JCC1>3.0.CO;2-P",
)
_CRIPPEN = Reference(
    "Crippen 1988 / Wildman & Crippen 1999",
    "원자 기여도 방식의 계산 LogP",
    doi="10.1021/jm00356a005",
)
_ERTL = Reference(
    "Ertl, Rohde & Selzer 2000",
    "단편 기여도 방식의 위상 극성 표면적(TPSA)",
    doi="10.1021/jm000942e",
)
_BW = Reference(
    "Ballesteros & Weinstein 1995",
    "Class A GPCR 잔기 번호 체계 — 모식 수용체 잔기 표기에 사용",
    doi="10.1016/S0076-6879(95)43024-2",
)
_IFRA = Reference(
    "EU 화장품 규정 부속서 III / 공개 알레르겐 목록",
    "표시 의무 알레르겐 26종과 제품 유형별 표시 기준(0.001% leave-on)",
    url="https://eur-lex.europa.eu/eli/reg/2009/1223/oj",
)
_PUBLIC_GUIDANCE = Reference(
    "공개 조향·화장품 안전 가이드라인",
    "감작·자극 주의 성분에 대한 공개 문헌과 일반 조향 관행 요약",
    url="https://github.com/sunbear5020/olfactra/blob/main/NOTICE.md",
)
_ADAMS = Reference(
    "Adams 2007, Identification of Essential Oil Components by GC/MS (4th ed.)",
    "정유 성분의 GC-MS 동정·머무름 지수·대표 조성 범위를 다루는 공개 참고서",
    url="https://search.worldcat.org/search?q=Identification+of+Essential+Oil+Components+by+Gas+Chromatography",
)
_BABUSHOK = Reference(
    "Babushok, Linstrom & Zenkevich 2011",
    "정유 성분 505종의 컬럼 계열별 평균 머무름 지수와 신뢰구간(NIST 공개 참조 데이터)",
    doi="10.1063/1.3653552",
)
_NIST_RI = Reference(
    "NIST GC Method / Retention Index Database",
    "극성·비극성 컬럼의 머무름 지수와 GC 조건을 모은 공개 데이터베이스",
    url="https://chemdata.nist.gov/mass-spc/ri/",
)


# --------------------------------------------------------------------------- registry
INDICATORS: tuple[Indicator, ...] = (
    Indicator(
        id="pubchem_record",
        label_ko="분자 동정 정보",
        label_en="Molecule identity",
        kind="measured",
        unit="—",
        formula="CID → (분자식, 분자량, SMILES, CAS)",
        inputs=("PubChem CID",),
        basis_ko=(
            "53개 향료 분자의 분자식·분자량·SMILES는 PubChem 공개 레코드에서 가져왔고, "
            "RDKit으로 분자식·정확질량을 다시 계산해 53개 전부 일치를 확인했습니다."
        ),
        boundary_ko=(
            "분자 동정은 '이 물질이 무엇인가'만 말합니다. 상용 원료의 순도·이성질체 조성·"
            "불순물은 포함하지 않으며, 같은 이름의 상업 원료라도 GC-MS 조성은 다를 수 있습니다."
        ),
        used_in=("MOLECULE", "STUDIO", "보고서"),
        references=(_PUBCHEM,),
    ),
    Indicator(
        id="logp_crippen",
        label_ko="계산 LogP (XLogP형)",
        label_en="Calculated LogP",
        kind="derived",
        unit="log10 (옥탄올/물)",
        formula="LogP = Σ(원자 기여도) + 보정항   [Crippen 1988 / Wildman–Crippen 1999]",
        inputs=("공개 SMILES", "RDKit MolLogP"),
        basis_ko=(
            "공개 SMILES의 원자 유형별 소수성 기여도를 합산하는 Crippen 방식을 RDKit으로 "
            "계산했습니다. datasets/descriptors_rdkit.json에 값과 방법, RDKit 버전을 함께 "
            "남겨 누구나 다시 계산할 수 있습니다."
        ),
        boundary_ko=(
            "계산값이며 실측 분배계수가 아닙니다. 이온화·pH·온도 효과가 없고, 이성질체 간 "
            "차이도 거칠게만 반영합니다. 휘발성이나 발향 지속시간의 대리값으로 쓰지 않습니다."
        ),
        used_in=("MOLECULE", "STUDIO", "비교", "보고서"),
        references=(_CRIPPEN, _PUBCHEM),
    ),
    Indicator(
        id="tpsa_ertl",
        label_ko="위상 극성 표면적 (TPSA)",
        label_en="Topological polar surface area",
        kind="derived",
        unit="Å²",
        formula="TPSA = Σ(극성 단편 기여도)   [Ertl, Rohde & Selzer 2000]",
        inputs=("공개 SMILES", "RDKit CalcTPSA"),
        basis_ko=(
            "N·O 계 극성 단편의 표면적 기여도를 합산했습니다. 분자의 극성 크기를 한 숫자로 "
            "비교하기 위한 값이며, 수용체 포켓 적합성과는 별개입니다."
        ),
        boundary_ko=(
            "2차원 단편 기반 추정치로 실제 분자 표면이나 용매화를 계산하지 않습니다. "
            "탄화수소계 테르펜은 0 Å²가 정상이며, '극성이 없다'는 뜻이지 '반응하지 않는다'는 뜻이 아닙니다."
        ),
        used_in=("MOLECULE", "STUDIO", "비교", "보고서"),
        references=(_ERTL, _PUBCHEM),
    ),
    Indicator(
        id="keller_2016",
        label_ko="단품 쾌적도·강도·친숙도",
        label_en="Single-molecule pleasantness / intensity / familiarity",
        kind="measured",
        unit="0–100 평정",
        formula="물질별 평정자 평균 (Keller & Vosshall 2016)",
        inputs=("Keller 2016 원자료", "PubChem CID 매칭"),
        basis_ko=(
            "약 50명 평정자가 480개 분자를 냄새 맡고 매긴 쾌적도·강도·친숙도의 평균입니다. "
            "53개 중 18개 분자에 값이 있습니다."
        ),
        boundary_ko=(
            "단품 측정값입니다. 혼합물의 향은 성분의 합이 아니므로(마스킹·상승·적응) "
            "아코드의 냄새나 쾌적도를 예측하지 않습니다. 값이 없는 분자는 '미측정'으로 표시하며 "
            "추정으로 채우지 않습니다."
        ),
        used_in=("ID", "MOLECULE", "보고서"),
        references=(_KELLER, _PYRFUME),
    ),
    Indicator(
        id="dravnieks_1985",
        label_ko="향 기술어 프로파일",
        label_en="Odour descriptor profile",
        kind="measured",
        unit="기술어별 사용도 %",
        formula="물질별 146개 기술어 사용도 (Dravnieks 1985)",
        inputs=("Dravnieks 1985 원자료", "PubChem CID 매칭"),
        basis_ko=(
            "ASTM DS61 향 프로파일의 기술어 사용도입니다. 분자 상세에서 대표 기술어 5개를 "
            "보여 주며, 53개 중 14개 분자에 값이 있습니다."
        ),
        boundary_ko=(
            "평정 패널의 언어 기반 기술이며, 화학 구조에서 유도한 값이 아닙니다. "
            "번역어는 근사 대응이고, 기술어 순위는 패널 구성에 따라 달라질 수 있습니다."
        ),
        used_in=("ID", "MOLECULE", "보고서"),
        references=(_DRAVNIEKS, _PYRFUME),
    ),
    Indicator(
        id="mainland_2015",
        label_ko="후각 수용체 반응",
        label_en="Human olfactory receptor response",
        kind="measured",
        unit="반응 수용체 / 시험 수용체",
        formula="세포 기반 스크린의 양성 반응 (농도–반응 통과 여부 포함)",
        inputs=("Mainland 2015 원자료", "PubChem CID 매칭"),
        basis_ko=(
            "이 분자가 실제로 활성화한 인간 후각 수용체 목록입니다. 3D 결합 뷰어에서 "
            "'문헌 보고 활성'으로 표시되는 근거입니다. 53개 중 8개 분자에 값이 있습니다."
        ),
        boundary_ko=(
            "시험된 수용체 패널 안에서의 결과이며, 전체 400여 개 수용체를 대표하지 않습니다. "
            "세포주 활성이 사람의 지각 강도나 쾌적도를 뜻하지도 않습니다."
        ),
        used_in=("MOLECULE", "3D 결합", "보고서"),
        references=(_MAINLAND, _PYRFUME),
    ),
    Indicator(
        id="hedonic_prior",
        label_ko="쾌적도 사전(prior)",
        label_en="Hedonic prior",
        kind="derived",
        unit="0–1 (가중 평균 재척도)",
        formula=(
            "coverage = Σ w(측정 분자) / Σ w ;  mean = Σ w·pleasantness / Σ w ;  "
            "prior = clamp((mean − 30) / 60, 0, 1) ;  FIT 가산 = 1.2 × prior"
        ),
        inputs=("Keller 2016 쾌적도", "아코드 비중"),
        basis_ko=(
            "측정된 구성 분자의 쾌적도를 비중으로 가중 평균해 0–1로 재척도하고, "
            "FIT 점수에 1.2점(총점 대비 작은 비중)만 더합니다. 커버리지가 15% 미만이면 "
            "아예 쓰지 않습니다."
        ),
        boundary_ko=(
            "실측값의 단순 가중 평균이며 혼합 효과를 모형화하지 않습니다. 순위를 살짝 "
            "흔드는 용도로만 쓰고, 결과 카드에 근거(측정 분자 수·커버리지·평균)를 항상 함께 표시합니다."
        ),
        used_in=("ID", "보고서"),
        references=(_KELLER, _PYRFUME),
    ),
    Indicator(
        id="odour_family_vector",
        label_ko="향조 벡터",
        label_en="Odour-family vector",
        kind="heuristic",
        unit="0–1 × 13 향조",
        formula="분자별 향조 가중치(0–1) 13차원 벡터; 유사도 = 코사인, 겹침 = Σ min(a_f, b_f)",
        inputs=("공개 향 설명", "정유 조성 문헌", "조향 관행"),
        basis_ko=(
            "공개 향 설명과 정유 조성 문헌을 읽고 13개 향조(시트러스·그린·플로럴…우디·"
            "레진·어시·캠퍼·머스크·스모키·파우더리) 축에 0–1로 정리한 수작업 가중치입니다."
        ),
        boundary_ko=(
            "측정된 향조 강도가 아닙니다. 같은 향조라도 사람이 느끼는 유사성은 다르며, "
            "가중치는 연구실의 서술 기준이므로 다른 문헌의 수치와 직접 비교할 수 없습니다."
        ),
        used_in=("ID", "MOLECULE", "비교", "보고서"),
        references=(_PUBCHEM,),
    ),
    Indicator(
        id="blend_harmony",
        label_ko="조화 지수",
        label_en="Blend harmony",
        kind="heuristic",
        unit="0–1",
        formula=(
            "pair = (0.55·overlap + 0.30·cosine + complement_lift) × note_factor(0/1/2노트: 0.85/1.0/0.75);  "
            "harmony = 평균(pair)"
        ),
        inputs=("향조 벡터", "노트 위치", "보완 쌍 목록"),
        basis_ko=(
            "향조가 겹치는 정도, 향조 벡터의 코사인 유사도, 탑–베이스 거리, 그리고 문헌에서 "
            "흔히 함께 쓰는 보완 쌍(플로럴+우디 등)에 작은 가산을 주어 쌍별 조화를 계산하고 "
            "아코드 전체를 평균합니다."
        ),
        boundary_ko=(
            "혼합의 실제 냄새를 예측하지 않습니다. 향조가 거의 겹치지 않는 조합도 조향가가 "
            "의도적으로 쓰면 좋은 향이 될 수 있고, 반대도 마찬가지입니다. 후보를 고르는 순위 지표입니다."
        ),
        used_in=("ID", "MOLECULE", "STUDIO", "비교", "보고서"),
        references=(_PUBCHEM,),
    ),
    Indicator(
        id="volatility_index",
        label_ko="휘발성 지수",
        label_en="Volatility index",
        kind="heuristic",
        unit="0–1 (1 = 가장 빠름)",
        formula="base(note) × clamp(170 / MW, 0.55, 1.20)   [base: 탑 0.92 · 미들 0.60 · 베이스 0.25]",
        inputs=("노트 분류", "분자량"),
        basis_ko=(
            "노트 분류(탑/미들/베이스)를 기본값으로 두고, 같은 노트 안에서는 분자량이 클수록 "
            "느리게 날아가도록 보정했습니다. 분자 지도의 세로축과 노트 축에 쓰입니다."
        ),
        boundary_ko=(
            "증기압 측정값이 아닙니다. 이 번들에는 공개 증기압 데이터가 없어 증기압·LogP로 "
            "휘발성을 추정하지 않았고, LogP는 별도 유도 지표로만 표시합니다. 실제 발향 속도는 "
            "매트릭스·캐리어·피부에서 크게 달라지므로 이 지수로 지속시간을 약속할 수 없습니다."
        ),
        used_in=("MOLECULE", "보고서"),
        references=(_PUBCHEM,),
    ),
    Indicator(
        id="dilution_arithmetic",
        label_ko="배합 계량·완성품 농도",
        label_en="Dilution arithmetic",
        kind="derived",
        unit="mL · g · % w/w",
        formula=(
            "V_frag = V_total × load/100 ;  m_i = (V_frag × share_i/100) × ρ_i ;  "
            "w/w_i = m_i / (Σm_i + Σm_carrier) × 100"
        ),
        inputs=("부향률", "배합비", "원료 밀도", "캐리어 비율·밀도"),
        basis_ko=(
            "부향률은 완성품 대비 향 농축액의 부피 비율로 정의하고, 각 원료의 g은 그 원료 "
            "자신의 밀도로 계산합니다. 안전 판정은 부피가 아니라 완성품 질량 기준(w/w)입니다."
        ),
        boundary_ko=(
            "이상적 혼합을 가정합니다. 실제로는 온도·수축·에멀션에 따라 부피가 더해지지 "
            "않을 수 있고, 원료 밀도는 공급원에 따라 몇 % 차이가 납니다. 라벨에는 w/w를 쓰세요."
        ),
        used_in=("STUDIO", "비교", "Excel", "보고서"),
        references=(_PUBCHEM,),
    ),
    Indicator(
        id="safety_gate",
        label_ko="안전 상한 게이트",
        label_en="Safety ceiling gate",
        kind="heuristic",
        unit="% w/w",
        formula=(
            "cap_i = working_cap_i × cap_scale(제형) ;  ratio_i = w/w_i / cap_i ;  "
            "ok < 0.6 ≤ caution < 1.0 < over"
        ),
        inputs=("원료별 실무 상한", "노출 경로 계수", "완성품 농도"),
        basis_ko=(
            "원료별 실무 상한은 공개 화장품·조향 가이드라인과 감작·자극 문헌을 요약해 정한 "
            "보수적 내부 기준입니다. 공간 확산 제형(리드 디퓨저 ×6, 룸 스프레이 ×3, 린넨 미스트 "
            "×1.5)은 피부 도포가 아니므로 같은 상한에 명시적 노출 경로 계수를 곱해 판정합니다."
        ),
        boundary_ko=(
            "IFRA 인증도, 규제 판단도, 화장품 안전성 평가(CPSR)의 대체도 아닙니다. "
            "환기·영유아·반려동물 주의는 계수로 완화되지 않으며, 판매·배포 전에는 별도의 "
            "안전성 평가가 필요합니다."
        ),
        used_in=("STUDIO", "비교", "Excel", "보고서"),
        references=(_IFRA, _PUBLIC_GUIDANCE),
    ),
    Indicator(
        id="note_pyramid",
        label_ko="노트 피라미드",
        label_en="Note pyramid",
        kind="heuristic",
        unit="% of concentrate",
        formula="share_note = Σ_{i∈note} share_i / Σ share",
        inputs=("원료별 노트 분류", "배합비"),
        basis_ko=(
            "각 원료를 탑/미들/베이스로 분류하고 배합비를 합산합니다. 분류는 공개 향 설명과 "
            "조향 관행(휘발 속도)에 따른 것으로, 탑=첫인상, 베이스=잔향의 구조를 봅니다."
        ),
        boundary_ko=(
            "노트 경계는 실제로 연속적입니다. 같은 원료도 농도·캐리어에 따라 다른 노트에서 "
            "느껴질 수 있고, 피라미드 비중이 냄새의 순서를 보장하지 않습니다."
        ),
        used_in=("ID", "STUDIO", "비교", "보고서"),
        references=(_PUBLIC_GUIDANCE,),
    ),
    Indicator(
        id="gcms_area_pct",
        label_ko="GC-MS 피크 면적 %",
        label_en="GC-MS peak area %",
        kind="measured",
        unit="% (검출기 응답 기준)",
        formula="area_i = A_i / ΣA × 100   [총이온크로마토그램 피크 면적비]",
        inputs=("사용자 제공 GC-MS 조성표", "면적% 또는 농도% 열"),
        basis_ko=(
            "사용자가 넣은 조성표의 피크 면적%를 그대로 입력값으로 줍니다. 기기·컬럼 조건에서 "
            "측정된 응답 신호의 상대 비율입니다."
        ),
        boundary_ko=(
            "면적%는 질량%나 몰%가 아닙니다. 성분별 response factor를 적용하지 않으면 검출기 감도 "
            "차이가 그대로 남고, 같은 시료라도 컬럼·온도 프로그램·검출기에 따라 값이 달라집니다. "
            "OLFACTRA는 입력값을 보정하지 않으며 입력의 정확성을 보증하지 않습니다."
        ),
        used_in=("GCMS", "보고서"),
        references=(_ADAMS, _PUBCHEM),
    ),
    Indicator(
        id="gcms_match_coverage",
        label_ko="GC-MS 라이브러리 매칭 커버리지",
        label_en="GC-MS library match coverage",
        kind="derived",
        unit="% (성분 수 · 면적)",
        formula="count_cov = N_matched / N_total ;  area_cov = Σarea_matched / Σarea_total",
        inputs=("GC-MS 조성표", "PubChem CID·CAS·이름 동의어 색인"),
        basis_ko=(
            "각 피크를 CID → CAS → 이름(동의어 포함) 순으로 분자 라이브러리에 매칭하고, 매칭된 "
            "성분 수와 면적 비율을 함께 보고합니다. 매칭 방법(CID/CAS=측정 동정, 이름=유도 동정)도 "
            "행별로 표시합니다."
        ),
        boundary_ko=(
            "라이브러리에 없는 성분은 '미매칭'으로 남습니다 — 비슷한 분자로 대체하지 않습니다. "
            "따라서 커버리지는 동정 정확도가 아니라 '이 라이브러리로 설명되는 비율'이며, "
            "낮은 커버리지의 재구성은 시료 일부만 반영합니다."
        ),
        used_in=("GCMS", "보고서"),
        references=(_PUBCHEM, _ADAMS),
    ),
    Indicator(
        id="composition_reconstruction",
        label_ko="조성 기반 향조 재구성",
        label_en="Composition-based odour reconstruction",
        kind="derived",
        unit="향조별 지수 0–1+ · 상대 비중 %",
        formula="index_f = Σ_i (share_i × w_i,f) ;  share_i = area_i / Σarea_matched",
        inputs=("매칭된 조성비", "분자별 향조 가중치", "노트 분류"),
        basis_ko=(
            "매칭된 성분의 조성비를 100%로 재정규화한 뒤, 분자별 향조 가중치(휴리스틱)와 "
            "노트 분류를 조성비로 가중합해 향조 지수·상대 비중·노트 분포·평균 휘발성을 "
            "계산합니다. 측정된 쾌적도가 있는 분자는 커버리지와 함께 가중 평균을 보여 줍니다."
        ),
        boundary_ko=(
            "냄새 강도나 완성 혼합물의 향을 예측하지 않습니다. 조성비가 같아도 냄새 기여는 "
            "성분별 후각 역치·상승·억제 효과에 따라 달라지며, 향조 가중치는 측정값이 아닙니다. "
            "매칭되지 않은 피크는 계산에서 빠져 있습니다."
        ),
        used_in=("GCMS", "보고서"),
        references=(_ADAMS, _KELLER),
    ),
    Indicator(
        id="note_balance_diagnosis",
        label_ko="노트 균형 진단·보완 제안",
        label_en="Note balance diagnosis",
        kind="heuristic",
        unit="% of concentrate · %p 제안",
        formula=(
            "share_note = Σ_{i∈note} share_i ;  flag = share_note ∉ [min, max]_note ;  "
            "headroom = 1 − max(cap_ratio) ;  suggested_share는 같은 계량 모델로 재계산해 확인"
        ),
        inputs=("노트 분포", "제형별 작업 범위", "원료별 상한·headroom"),
        basis_ko=(
            "탑·미들·베이스 비중을 공개 조향 관행을 요약한 작업 범위와 비교해 편중을 표시하고, "
            "상한을 넘거나 근접한 원료는 같은 계량 모델로 줄여 본 뒤(수치 탐색) 상한 이내가 되는 "
            "비중을 제안합니다. 조성 그대로 상한을 지키는 최대 부향률도 함께 계산합니다."
        ),
        boundary_ko=(
            "작업 범위는 휴리스틱이며, 범위를 벗어나도 의도적으로 균형 잡힌 배합일 수 있습니다. "
            "제안값은 상한 이내임을 재계산으로 확인한 값일 뿐 향의 좋음·지속시간·안전성을 "
            "보장하지 않습니다."
        ),
        used_in=("STUDIO", "GCMS", "보고서"),
        references=(_PUBLIC_GUIDANCE, _IFRA),
    ),
    Indicator(
        id="gcms_ri_verification",
        label_ko="GC-MS 머무름 지수(RI) 교차 검증",
        label_en="GC-MS retention-index cross-check",
        kind="derived",
        unit="RI 단위 · Δ",
        formula=(
            "Δ = RI_input − RI_lit(컬럼 상) ;  |Δ| ≤ 20 일치 · 21–50 주의 · > 50 불일치 · 문헌값 없음 → no_ref"
        ),
        inputs=("입력 조성표의 RI·RI_DB5·RI_WAX 열", "컬럼 상(db5|wax)", "문헌 RI 기준표"),
        basis_ko=(
            "입력 표의 RI를 CID·CAS·이름으로 매칭된 분자의 공개 문헌 평균 RI(5% 페닐 메틸실리콘·"
            "폴리에틸렌글리콜 컬럼)와 비교해 차이를 계산합니다. 기준표는 Babushok 등(2011)의 "
            "컬럼 계열별 평균값을 그대로 쓰고, 기준표에 없는 분자는 추정하지 않고 '문헌값 없음'으로 "
            "남깁니다."
        ),
        boundary_ko=(
            "RI 일치는 동정을 뒷받침하는 보조 근거일 뿐입니다. RI는 컬럼·필름 두께·온도 프로그램·"
            "운반 기체에 따라 달라지고 문헌값도 ±10~30 흩어지며, 이성질체는 한 컬럼에서 같은 RI를 "
            "가질 수 있습니다. 불일치가 나도 자동으로 다른 분자로 바꾸지 않습니다."
        ),
        used_in=("GCMS", "보고서", "Excel"),
        references=(_BABUSHOK, _NIST_RI, _ADAMS),
    ),
    Indicator(
        id="gcms_ri_candidates",
        label_ko="GC-MS 미동정 피크 RI 후보",
        label_en="GC-MS RI candidates for unidentified peaks",
        kind="derived",
        unit="분자 후보 (최대 3개)",
        formula=(
            "candidates = { m : |RI_input − RI_lit(m, 컬럼 상)| ≤ 30 }, RI 차이 오름차순, 최대 3개"
        ),
        inputs=("미매칭 피크의 RI", "문헌 RI 기준표", "분자 라이브러리"),
        basis_ko=(
            "매칭에 실패한 피크에 RI가 있으면 같은 컬럼 상에서 RI가 ±30 이내인 라이브러리 분자를 "
            "RI 차이 순으로 최대 3개 제시합니다. 후보는 연구자가 표준품·질량 스펙트럼으로 확인할 "
            "대상 목록입니다."
        ),
        boundary_ko=(
            "후보는 동정이 아니며 자동 채택되지 않습니다 — 피크는 미매칭 상태 그대로 계산에서 빠져 "
            "있습니다. RI만으로는 이성질체·공용출을 구분할 수 없고, 기준표에 없는 분자는 후보에 "
            "오를 수 없습니다."
        ),
        used_in=("GCMS", "보고서"),
        references=(_BABUSHOK,),
    ),
    Indicator(
        id="multi_scenario_evaluation",
        label_ko="다중 노선 일괄 평가",
        label_en="Multi-scenario evaluation",
        kind="heuristic",
        unit="판정 · % w/w · %",
        formula=(
            "시나리오 s마다: formulate(pt_s, V_s, L_s, shares) → status · headroom ; "
            "balance_diagnosis → flags ; max_load_pct = max_load_for_composition()"
        ),
        inputs=("배합 조성", "제형별 노출 경로 계수", "시나리오별 부향률·용량"),
        basis_ko=(
            "같은 조성을 피부 도포(EDP, IFRA Cat.4), 공간 디퓨징(리드 디퓨저, Cat.10A), "
            "산림 피톤치드 시향(1% 시향지) 세 조건에 넣어 같은 계량 모델로 판정·상한 여유·"
            "최대 부향률을 나란히 계산합니다. 계산은 STUDIO와 동일한 함수를 그대로 씁니다."
        ),
        boundary_ko=(
            "판정·상한·최대 부향률은 모두 휴리스틱 안전 게이트와 노트 작업 범위에서 나온 값으로, "
            "IFRA 인증·규제 판단·화장품 안전성 평가가 아닙니다. 기본 부향률은 비교를 위한 작업 "
            "조건이며, 한 노선에서 적합하다고 다른 노선에서도 적합한 것은 아닙니다."
        ),
        used_in=("STUDIO", "API", "보고서", "Excel"),
        references=(_IFRA, _PUBLIC_GUIDANCE),
    ),
    Indicator(
        id="accord_version_history",
        label_ko="아코드 스냅샷·버전 이력",
        label_en="Accord snapshot & version history",
        kind="derived",
        unit="version (v1, v2, …)",
        formula=(
            "snapshot = formulate(accord) → status · headroom · max_load · note_share · properties · scenarios ; "
            "version = 1 + 최대 버전 번호 ; 저장 시각(UTC ISO-8601)과 함께 기록"
        ),
        inputs=("원료 비중", "제형·부피·부향률", "이름·메모·태그"),
        basis_ko=(
            "어코드의 한 시점을 STUDIO와 같은 계량 모델로 계산해 스냅샷으로 저장하고, 한 아코드의 "
            "스냅샷을 v1, v2, … 순번과 저장 시각으로 묶어 버전 이력으로 관리합니다. "
            "스냅샷에는 원료 비중, 노트 피라미드, 안전 판정·headroom·최대 부향률, "
            "평균 MW·LogP·TPSA, 3노선 안전 여유가 들어 있습니다."
        ),
        boundary_ko=(
            "버전 이력은 변경 기록일 뿐 어느 버전이 더 좋거나 안전하다는 증거가 아닙니다. "
            "각 값은 저장 시점에 계산된 스냅샷이며 향의 관능·안정성·규제 검증이 아니고, "
            "브라우저 localStorage 기록은 GMP 배치기록·규제 문서를 대체하지 않습니다."
        ),
        used_in=("STUDIO", "웹", "보고서"),
        references=(_PUBLIC_GUIDANCE, _IFRA),
    ),
    Indicator(
        id="version_diff",
        label_ko="버전 간 차이 비교(diff)",
        label_en="Version-to-version diff",
        kind="derived",
        unit="%p · % · g/mol",
        formula=(
            "Δmaterial_i = share_after − share_before ; Δnote = note_after − note_before ; "
            "Δheadroom = headroom_after − headroom_before ; Δmax_load · Δprops · Δscenarios"
        ),
        inputs=("두 스냅샷(전·후)", "원료 비중", "노트 피라미드", "안전 게이트", "물성", "3노선 판정"),
        basis_ko=(
            "두 버전의 스냅샷에서 원료 비중 Δ(추가·삭제·변경), 노트 피라미드 Δ(%p), "
            "상한 여유(headroom)·최대 상한 사용률·최대 부향률 Δ, 평균 MW·LogP·TPSA Δ, "
            "세 노선(피부·공간·시향)의 안전 여유와 최대 부향률 Δ를 순서대로 계산합니다."
        ),
        boundary_ko=(
            "차이는 같은 모델로 재계산한 두 스냅샷 사이의 산술값입니다. 뒤에 나온 버전이 낫다는 "
            "뜻이 아니며, 원료 비중이 같아도 실제 발향·안정성은 달라질 수 있습니다. "
            "안전 수치는 휴리스틱 작업 상한에서 나옵니다."
        ),
        used_in=("STUDIO", "웹", "보고서"),
        references=(_PUBLIC_GUIDANCE, _IFRA),
    ),
    Indicator(
        id="conformer_3d",
        label_ko="3차원 구조(conformer)",
        label_en="3-D conformer",
        kind="derived",
        unit="Å 좌표",
        formula="SMILES → ETKDGv3 임베딩(random seed 고정) → MMFF94s 에너지 최소화",
        inputs=("공개 SMILES", "RDKit"),
        basis_ko=(
            "공개 SMILES에서 수소를 붙여 ETKDGv3로 3차원 좌표를 만들고 MMFF94s로 최소화했습니다. "
            "결합 길이 0.9–1.75 Å, 중심 정렬, 결정론적 재현을 테스트로 검사합니다."
        ),
        boundary_ko=(
            "가장 낮은 에너지의 conformer 하나이며 앙상블이 아닙니다. 회전 가능한 결합이 많은 "
            "분자는 여러 형태를 오가고, 표시된 구조가 생체 활성 구조라는 보장은 없습니다. "
            "입체화학 제약을 풀어 임베딩한 분자(예: α-copaene)는 화면에 플래그로 표시합니다."
        ),
        used_in=("MOLECULE", "3D 결합"),
        references=(_RDKIT_ETKDG, _MMFF),
    ),
    Indicator(
        id="schematic_docking",
        label_ko="모식적 수용체 결합 fit",
        label_en="Schematic docking fit",
        kind="heuristic",
        unit="0–100 (모식)",
        formula=(
            "fit = 100×(0.62·min(1, raw/(0.52·N_res)) + 0.22·(1−unsat) + 0.16·min(1, 1.15·contacts/N_res)) "
            "− 7·clashes − 0.25·outside ;  raw = 1.15·hbond + 0.55·hydrophobic + 0.75·π"
        ),
        inputs=("conformer 좌표", "모식 7-TM 포켓", "Ballesteros–Weinstein 잔기"),
        basis_ko=(
            "Class A GPCR의 공개된 7회 관통 나선 배열을 이상화한 포켓에 분자를 강체로 넣어 "
            "보고(288 회전 × 7 위치), 잔기와의 수소결합·소수성·π 접촉 수와 거리로 점수를 냅니다. "
            "Mainland 2015에 실측 반응이 있는 조합은 '문헌 보고 활성'으로 따로 표시합니다."
        ),
        boundary_ko=(
            "힘장·용매·엔트로피가 없는 모식 모델이며, 출력값은 Kd·EC50·ΔG가 아닙니다. "
            "잔기는 PDB 원자 좌표가 아니라 번호로 표시한 모식 잔기입니다. 실제 결합 친화도나 "
            "독성 검증을 대체하지 않습니다."
        ),
        used_in=("MOLECULE", "3D 결합"),
        references=(_BW, _MAINLAND),
    ),
    Indicator(
        id="load_sweep_sensitivity",
        label_ko="부향률 스윕 · 판정 전환 임계 부향률",
        label_en="Load sweep · verdict transition loads",
        kind="heuristic",
        unit="% 부향률 · ratio · % 여유",
        formula=(
            "for L in loads(0.5…40%): formulate(pt_s, V_s, L, shares) → status · max_cap_ratio = max_i(w/w_i / cap_i) · "
            "headroom = 1 − max_cap_ratio · argmax_i = bottleneck ; transition = bisection of the verdict "
            "(ok→caution at ratio ≥ 0.6, over at ratio > 1.0 or L > load_max) ; None if not reached by 40%"
        ),
        inputs=("배합 조성", "부향률 격자", "제형별 노출 경로 계수", "원료별 실무 상한", "제품 권장 부향률"),
        basis_ko=(
            "같은 조성을 0.5–40% 부향률 격자(14개)에서 STUDIO·다중 노선 평가와 동일한 계량 모델로 다시 계산해 "
            "세 노선(피부 도포 EDP Cat.4 · 공간 디퓨징 Cat.10A · 산림 시향지)의 판정·최대 상한 사용률·상한 여유·"
            "제약 원료를 산출하고, 판정이 ok → 주의 → 초과로 전환되는 임계 부향률을 이분법으로 찾습니다. "
            "40% 안에서 전환이 없으면 추정하지 않고 None으로 남깁니다."
        ),
        boundary_ko=(
            "판정과 임계 부향률은 휴리스틱 안전 게이트와 제품 권장 부향률에 따른 모델 판정의 전환이며 "
            "IFRA 인증·규제 판단·화장품 안전성 평가가 아닙니다. 부향률이 제품 권장 상한을 넘으면 원료 상한에 "
            "닿지 않아도 초과로 판정되므로, 전환점은 '상한에 닿는 부향률'과 같은 말이 아닙니다."
        ),
        used_in=("STUDIO", "API", "보고서", "Excel", "그림"),
        references=(_IFRA, _PUBLIC_GUIDANCE),
        basis_en=(
            "Recomputes the same dilution model as STUDIO and the three-route comparison over a 0.5–40% load grid "
            "(14 points) for skin leave-on EDP Cat.4, ambient diffuser Cat.10A and the forest scent card: verdict, "
            "max ceiling usage, headroom and binding material. The loads where the verdict turns ok → caution → "
            "over are found by bisection; a transition not reached by 40% is left as None rather than estimated."
        ),
        boundary_en=(
            "Verdicts and transition loads are flips of the heuristic safety gate plus each product's recommended "
            "load, not IFRA certification, a regulatory judgement or a cosmetics safety assessment. A load above "
            "the product's recommended maximum is judged over even if no material reaches its ceiling, so a "
            "transition load is not the same thing as the load at which a material ceiling is reached."
        ),
    ),
    Indicator(
        id="material_sensitivity",
        label_ko="원료 민감도 (±%p 1종 섭동)",
        label_en="One-material sensitivity (±pp perturbation)",
        kind="heuristic",
        unit="Δratio · Δ%p · Δg/mol · ΔÅ²",
        formula=(
            "share_i′ = share_i ± delta_pct → renormalise → formulate(pt, V, load) → Δ(max_cap_ratio, headroom, "
            "note_share top/middle/base, mean MW/LogP/TPSA, mean volatility) = moved − base ; rows ordered by "
            "max |Δ max_cap_ratio|"
        ),
        inputs=("배합 조성", "δ %p(기본 ±1)", "시나리오·부향률", "물성(유도)·휘발성 지수(휴리스틱)"),
        basis_ko=(
            "조성에서 원료 한 종을 +δ %p, −δ %p만큼 움직여 100%로 다시 정규화한 뒤 같은 계량 모델로 다시 "
            "계산합니다. 최대 상한 사용률·상한 여유·탑/미들/베이스 비중·질량 가중 평균 MW·LogP·TPSA·"
            "비중 가중 평균 휘발성의 변화량(이동 후 − 기준)을 원료마다 두 방향으로 보고합니다."
        ),
        boundary_ko=(
            "국소 1종 섭동의 산술 차이이며 인과·관능·안전 판정이 아닙니다. 상한과 노트 작업 범위는 휴리스틱, "
            "평균 MW·LogP·TPSA는 구조 계산 유도 물성, 평균 휘발성은 노트·분자량 기반 휴리스틱 지수입니다. "
            "향의 좋음·지속시간·안전성을 보장하지 않으며 IFRA 인증·규제 판단·안전성 평가를 대체하지 않습니다."
        ),
        used_in=("STUDIO", "API", "보고서", "Excel"),
        references=(_IFRA, _PUBLIC_GUIDANCE, _CRIPPEN, _ERTL),
        basis_en=(
            "Moves one material by +δ pp and −δ pp of the concentrate, re-normalises to 100% and recomputes the "
            "same dilution model. Reports deltas (moved − base) in max ceiling usage, headroom, Top/Middle/Base "
            "shares, mass-weighted mean MW · LogP · TPSA and share-weighted mean volatility for both directions."
        ),
        boundary_en=(
            "An arithmetic difference from a local one-material perturbation, not a causal, sensory or safety "
            "judgement. Ceilings and note bands are heuristics, mean MW / LogP / TPSA are derived descriptors and "
            "mean volatility is a note- and MW-based heuristic index. It does not guarantee how pleasant, "
            "long-lasting or safe the blend is and does not replace IFRA certification, regulatory judgement or a "
            "cosmetics safety assessment."
        ),
    ),
)

_BY_ID: dict[str, Indicator] = {i.id: i for i in INDICATORS}


def indicators() -> tuple[Indicator, ...]:
    return INDICATORS


def get(indicator_id: str) -> Indicator:
    return _BY_ID[indicator_id]


def by_kind(kind: str) -> list[Indicator]:
    if kind not in KINDS:
        raise KeyError(f"unknown evidence kind {kind!r}; choose from {tuple(KINDS)}")
    return [i for i in INDICATORS if i.kind == kind]


def counts() -> dict[str, int]:
    return {k: sum(1 for i in INDICATORS if i.kind == k) for k in KIND_ORDER}


def for_context(context: str) -> list[Indicator]:
    """Indicators that feed a given surface (ID, STUDIO, MOLECULE, 비교, 보고서…)."""
    return [i for i in INDICATORS if context in i.used_in]


def references() -> list[Reference]:
    """Every distinct reference, de-duplicated by DOI/URL."""
    seen: dict[str, Reference] = {}
    for ind in INDICATORS:
        for ref in ind.references:
            seen.setdefault(ref.link or ref.label, ref)
    return list(seen.values())


BOUNDARIES: dict[str, str] = {
    "science": (
        "OLFACTRA는 공개 분자·향조 데이터로 후보 배합을 제안합니다. 완성된 혼합물의 냄새를 "
        "예측하지 않으며, 관능평가·GC-MS 분석·안정성 시험을 대체하지 않습니다."
    ),
    "safety": (
        "실무 상한은 공개 가이드라인을 바탕으로 한 보수적 작업 기준입니다. IFRA 인증도 규제 "
        "판단도 아니며, 판매·배포 전에는 별도의 화장품 안전성 평가가 필요합니다."
    ),
    "model": (
        "휴리스틱 지표(향조 가중치·조화·휘발성·모식 도킹)는 순위를 돕는 근거일 뿐 측정값이 "
        "아닙니다. 측정값이 없는 분자는 추정으로 채우지 않고 '미측정'으로 남깁니다."
    ),
    "clean_room": (
        "모든 입력은 공개 데이터(SMILES·PubChem·Pyrfume·퍼블릭 도메인 문헌)이며, 상용 포뮬러·"
        "캡티브 원료·독점 SDK는 사용하지 않았습니다. MIT 라이선스."
    ),
}


def as_dict() -> dict[str, Any]:
    """Serialisable registry, used by the API, the reports and the web panel."""
    return {
        "schema_version": "0.6.0",
        "kinds": [{"id": k, "label": KINDS[k], "description_ko": KIND_DESCRIPTION_KO[k]}
                  for k in KIND_ORDER],
        "counts": counts(),
        "indicators": [i.as_dict() for i in INDICATORS],
        "references": [r.as_dict() for r in references()],
        "boundaries": dict(BOUNDARIES),
    }


def markdown_table(only: Iterable[str] | None = None) -> str:
    """A Markdown table of the registry — the appendix of every report."""
    chosen = [get(i) for i in only] if only else list(INDICATORS)
    lines = [
        "| 지표 | 근거 등급 | 수식·방법 | 경계 |",
        "| --- | --- | --- | --- |",
    ]
    for ind in chosen:
        formula = ind.formula.replace("|", "\\|")
        boundary = ind.boundary_ko.replace("|", "\\|")
        lines.append(f"| **{ind.label_ko}** ({ind.unit}) | {KINDS[ind.kind]} | {formula} | {boundary} |")
    return "\n".join(lines)


def markdown_references() -> str:
    return "\n".join(f"- {ref.as_markdown()}" for ref in references())
