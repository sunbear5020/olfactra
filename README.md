# OLFACTRA

**The Intelligence of Scent** · *From a molecule to a memory of a place.*
**ID** (recommendation) · **STUDIO** (formulation) · **GCMS** (measured composition) ·
**COMPARE** (properties) · **ATLAS** (history) · **MOLECULE** (chemistry) · **METHOD** (provenance)

Clean-room, public-data, **MIT-licensed** fragrance intelligence by
**FEI · HEL Lab, Gyeongsang National University**.

- Web workbench (browser only, no install): <https://sunbear5020.github.io/olfactra/>
- Workbench source in this repository: [`web/`](web/) — the same files the live site serves
- Python engine: this repository (`deploy/olfactra/`)
- Version: **0.6.0 (OLFACTRA Core)** · JSON schema `0.6.0` · 53 molecules · 22 atlas entries ·
  15 accords · 9 product types · 26 documented indicators · GC-MS composition reader with a
  literature retention-index cross-check · multi-scenario (skin · ambient · scent card) evaluation ·
  accord version history & version diffs · fragrance-load sweep & one-material sensitivity ·
  publication figures (matplotlib extra) · KR/EN workbench

> **What OLFACTRA does and does not do.** It proposes *candidate* accords and
> formulas from public molecule and odour data, and it checks a formula against
> conservative working ceilings. It does **not** predict how a blend will smell,
> and it does not replace sensory evaluation, GC-MS analysis or a cosmetics
> safety assessment. Every number it prints is an argument to be tested, not a
> verdict — which is why every release labels each one **measured**, **derived** or
> **heuristic** and shows its formula, source and limit in the METHOD tab, the
> Markdown/Excel reports and `/api/provenance`. From 0.3.0 the same rule applies to
> a chromatogram: a GC-MS table is read as a *measured* instrument output, the
> library match is *derived*, and what is unmatched stays unmatched. From 0.4.0 a
> retention index is checked against a published NIST compilation and, when it is
> far off, the match is labelled — but never silently replaced — while an
> unidentified peak gets candidate molecules to check, not a new identity.

---

## 한국어

### 무엇인가

OLFACTRA(올팩트라)는 **향을 '데이터'로 다루는 연구·창작 도구**입니다.
공개된 분자·식물·역사 자료를 바탕으로 (1) 기분·계절·공간·스타일에 맞는 향
프로필을 제안하고, (2) 디퓨저·룸스프레이·오 드 퍼퓸의 배합비를 계산하며,
(3) 고대부터 이어진 향의 기원을 기록하고, (4) 향 분자의 구조와 향조를
탐색합니다.

AI가 향을 완벽히 예측하는 것이 아니라, **공개 분자·향조 데이터로 후보 조합을
제안하고 실제 조향·GC-MS 실험 검증을 돕는** 위치에 있습니다.

### 4대 모듈

| 모듈 | 하는 일 | 코드 |
| --- | --- | --- |
| **OLFACTRA ID** | 기분·계절·공간·스타일 → 탑/미들/베이스 아코드 추천, 근거와 안전 경고 함께 | `olfactra_core/recommender.py` |
| **OLFACTRA STUDIO** | 제품 유형·총 용량·부향률 → 원료별 g/mL, 완성품 농도, 안전 상한 판정, 레시피 CSV/JSON/Excel | `olfactra_core/studio.py` |
| **OLFACTRA ATLAS** | 유향·몰약·삼나무·소나무 피톤치드·편백·유자 등 22개 항목의 기원·문헌·분자·주의사항 | `olfactra_core/atlas.py` |
| **OLFACTRA MOLECULE** | 53개 공개 향료 분자의 구조(SMILES)·분자량·작용기·향조 벡터, 유사도·조화 점수, **RDKit 3D 좌표와 후각 수용체 결합 모형** | `olfactra_core/molecule.py`, `structure3d.py`, `docking.py` |
| **OLFACTRA COMPARE** | 두 배합(또는 프리셋 A·B)의 노트 피라미드, 물성 분포(평균 분자량·LogP·TPSA), 안전 한도 여유분(headroom) 비교 | `olfactra_core/compare.py` |
| **OLFACTRA VERSIONS** | (0.5.0) 아코드 스냅샷·버전 이력(v1, v2, …), 원료 비중 Δ·노트 피라미드 Δ·안전 headroom Δ·최대 부향률 Δ·물성 Δ 비교(diff), 복원·복제·삭제, JSON 번들 내보내기·불러오기 | `olfactra_core/versions.py` |
| **OLFACTRA SENSITIVITY** | (0.6.0) **부향률 스윕**: 같은 조성을 0.5–40% 부향률 격자에서 세 노선으로 다시 계산해 판정·최대 상한 사용률·상한 여유·제약 원료를 산출하고 `ok → caution → over` 전환 임계 부향률을 이분법으로 탐색(40% 안에 없으면 `None`). **원료 민감도**: 원료 1종을 ±δ %p 섭동 후 정규화해 최대 상한 사용률·여유·노트 비중·평균 MW/LogP/TPSA·평균 휘발성 변화량 계산 | `olfactra_core/sensitivity.py` |
| **OLFACTRA FIGURES** | (0.6.0) 출판용 그림 ― `load_sweep`(3노선 최대 상한 사용률 곡선·임계선·제약 원료 주석), `note_pyramid`(노트 비중 + 휴리스틱 작업 범위 밴드), `gcms_profile`(매칭/미매칭 면적% + RI 편차 Δ)을 SVG·PNG(300–600 dpi)·PDF·ko/en으로. matplotlib 선택 의존성 | `olfactra_core/figures.py` |
| **OLFACTRA GCMS** | GC-MS/CSV·JSON 조성표를 분자 라이브러리에 매칭(CID→CAS→이름)해 커버리지·미매칭 성분을 보고하고, (0.4.0) **RI 교차 검증**과 미동정 피크 **RI 후보**를 붙인 뒤, 매칭 조성으로 향조·노트·휘발성을 재구성하고 STUDIO 안전 게이트를 돌립니다. `to_studio_formula()`로 배합기로 바로 전달 | `olfactra_core/gcms.py`, `retention.py`, `examples/gcms_*.csv` |
| **OLFACTRA RI** | 53개 라이브러리 분자의 **문헌 머무름 지수**(DB-5/HP-5·DB-Wax, Babushok·Linstrom·Zenkevich 2011 NIST) 기준표와 `verified/caution/mismatch/no_ref` 판정·±30 후보 탐색 | `olfactra_core/retention.py` |
| **OLFACTRA METHOD** | 지표별 수식·근거·참고문헌·경계를 **측정/유도/휴리스틱**으로 구조화한 레지스트리 — 보고서·API·웹 패널이 같은 내용을 씀 | `olfactra_core/provenance.py` |
| **PYRFUME 연동** | Keller 2016 · Dravnieks 1985 · Mainland 2015 공개 후각 데이터를 PubChem CID로 매칭해 추천·분자 상세의 근거로 표시 | `olfactra_core/pyrfume.py`, `datasets/pyrfume_olfactra.json` |
| **유도 물성** | 공개 SMILES에서 계산한 LogP(Crippen)·TPSA(Ertl)와 H-bond/회전 결합 수 — 실측이 아닌 **유도** 값으로 표시 | `olfactra_core/descriptors.py`, `datasets/descriptors_rdkit.json` |

### 설치와 실행

```bash
cd deploy/olfactra
python -m venv .venv && source .venv/bin/activate     # 선택
pip install -r requirements.txt

python -m olfactra_core recommend --mood sleep --space bedroom --style floral
python -m olfactra_core formulate --product edp --volume 50 --load 20 \
    --accord "linalool=40,geraniol=25,phenylethyl alcohol=25,cedrol=10" --out recipe.xlsx
python -m olfactra_core molecule --similar linalool --top 5
python -m olfactra_core atlas --category forest
python -m olfactra_core demo --out olfactra-demo      # 예시 레시피 3종 × 3포맷

# v0.2.0 — 보고서·비교·출처
python -m olfactra_core formulate --product edp --volume 50 --load 20 \
    --accord "linalool=40,geraniol=25,phenylethyl alcohol=25,cedrol=10" --out report.md
python -m olfactra_core compare --a forest-breath --b frankincense-rite --volume-a 100 --volume-b 100
python -m olfactra_core compare --a "linalool=60,cedrol=40" --b "limonene=70,cedrol=30" \
    --product-a edp --product-b reed_diffuser --out compare.md
python -m olfactra_core provenance --kind heuristic
python -m olfactra_core --version                     # olfactra 0.6.0

# v0.3.0 — GC-MS 조성 분석 · 노트 균형 진단
python -m olfactra_core gcms examples/gcms_hinoki.csv --product reed_diffuser --volume 100 --load 20
python -m olfactra_core gcms --demo lavender --md --out lavender-report.md
python -m olfactra_core gcms examples/gcms_lavender.csv --json --out lavender.json
python -m olfactra_core gcms examples/gcms_hinoki.csv --studio

# v0.4.0 — RI 교차 검증 · 다중 노선 일괄 평가
python -m olfactra_core gcms examples/gcms_hinoki.csv --product reed_diffuser --load 20   # RI 검증 포함
python -m olfactra_core gcms examples/gcms_lavender_wax.csv --column wax --md
python -m olfactra_core gcms examples/gcms_hinoki.csv --out hinoki.xlsx                   # RICheck·RICandidates 시트
python -m olfactra_core scenarios --accord "alpha-pinene=30,eucalyptol=8,bornyl acetate=10,cedrol=10,linalool=18,limonene=8,coumarin=4,geraniol=6,beta-caryophyllene=6"
python -m olfactra_core scenarios --mood calm --space study --json --out scenarios.json

# v0.6.0 — 부향률 스윕 · 원료 민감도 · 출판용 그림(matplotlib 선택 의존성)
python -m olfactra_core sensitivity --accord "alpha-pinene=30,limonene=20,linalool=30,cedrol=20"
python -m olfactra_core sensitivity --accord "alpha-pinene=30,limonene=20,linalool=30,cedrol=20" --scenario skin_edp --load 15 --delta 1 --json
python -m olfactra_core formulate --product edp --volume 50 --load 15 --accord "alpha-pinene=30,limonene=20,linalool=30,cedrol=20" \
    --plots-dir deliverables/olfactra-v0.6-figures --plot-format svg,png,pdf --plot-lang ko --plot-dpi 300
python -m olfactra_core gcms --demo hinoki --product reed_diffuser --volume 100 --load 20 --plots-dir figures --plot-lang en
```

로컬 API(FastAPI):

```bash
uvicorn api.server:app --reload --port 8010
curl 'http://127.0.0.1:8010/api/recommend?mood=calm&space=study&style=green'
curl -X POST 'http://127.0.0.1:8010/api/formulate' -H 'Content-Type: application/json' \
  -d '{"product_type":"edp","volume_ml":50,"load_pct":20,"accord":{"linalool":60,"cedrol":40}}'
```

테스트:

```bash
python -m pytest -q        # pytest 전체 통과, ~10초 (오프라인 전용, 네트워크 불필요)
```

### 웹 워크벤치 (이 저장소의 `web/`)

- **라이브**: <https://sunbear5020.github.io/olfactra/>
- **이 저장소 안의 원본**: `web/index.html` · `web/styles.css` · `web/app.js` · `web/mol3d.js` · `web/data.js`
  (라이브 사이트와 같은 파일입니다. `data.js`는 `tools/build_web_data.py`로 엔진 라이브러리에서
  다시 만들 수 있습니다. 3D 좌표와 도킹 포즈도 이때 RDKit으로 계산되어 함께 들어갑니다.)
- **v0.6.0 워크벤치**: **STUDIO** 탭에 **부향률 안전 여유 곡선 · 원료 민감도** 카드가 추가됐습니다 — 같은 배합을 부향률 0.5–40% 격자에서 세 노선으로 훑은 **부향률 스윕 곡선**(SVG, 판정 임계선 0.6·1.0과 제약 원료 주석), 노선별 **전환 임계 부향률 표**, 원료 1종 ±1%p **민감도 표**, 그리고 곡선의 **SVG / PNG 2× 내려받기** 버튼. JS 계산은 Python `sensitivity.py`와 같은 계량 모델이며 `tests/web_smoke.py`가 허용오차 내 일치를 검증합니다. JSON 번들에 `sensitivity` 블록(`load_sweep`·`material`), Markdown 보고서에 6장(부향률 스윕·원료 민감도), METHOD 지표 26종(신규 2종은 경계 문구 KR/EN 병기), JSON은 `schema_version: "0.6.0"`입니다. EN 모드의 캐리어명·역할·IFRA 범주가 영문으로 표시됩는다.
- **v0.5.0 워크벤치**: **STUDIO** 탭에 **아코드 버전 히스토리** 카드가 추가됐습니다 — 아코드별 이름·메모·태그·버전(v1, v2, …)·저장 시각을 기록하고, 이전 버전과의 **원료 비중 Δ·노트 피라미드 Δ·3노선 안전 여유 Δ·물성 Δ**를 즉시 비교(diff)하며, 원하는 버전으로 복원·복제·삭제하고 **아코드 번들 JSON**을 내보내고 불러옵니다. 상단에 **KR | EN** 언어 토글(localStorage 유지, 기본 KR)이 붙어 헤더·탭·주요 라벨·버튼·안전 게이트·RI 배지·버전 비교·빈 상태 문구가 두 언어로 전환됩니다. 정유 라이브러리가 43 → **53개 분자**로 확장(camphene·3-carene·terpinolene·γ-terpinene·α-thujene·borneol·α-cadinol·α-muurolol·α-phellandrene·β-phellandrene — 모두 Babushok et al. 2011 Table 1의 문헌 RI 포함)됐고, JSON은 `schema_version: "0.5.0"`입니다.
- **v0.4.0 워크벤치**: **GCMS** 탭에 **컬럼 선택기**(`DB-5 / HP-5 비극성` ↔ `DB-WAX 극성`)가 붙어 입력 RI를
  어느 컬럼 상에서 읽을지 고를 수 있고, 매칭 표에 `RI(입력/문헌)`·`RI 검증` 배지(일치·주의·불일치·문헌값 없음),
  미매칭 피크 목록에 `RI 후보 분자(참고용)`가 표시됩니다. **STUDIO** 탭에는 **다중 노선 일괄 비교 카드**
  (피부 도포·공간 디퓨징·산림 시향 3행)와 **내 아코드 저장/불러오기**(localStorage) + 대표 천연 아코드
  프리셋 3종(편백 피톤치드·라벤더 릴랙스·시트러스 허브)이 추가됐고, JSON은 `schema_version: "0.4.0"`입니다.
- **v0.3.0 워크벤치**: **GCMS** 탭이 추가됐습니다 — 내장 예시(편백·라벤더) 불러오기,
  CSV/TSV 붙여넣기 또는 파일 업로드, JSON 입력, 매칭 커버리지·미매칭 성분·재구성 향조·안전 게이트
  표시, **"STUDIO로 배합 보내기"** 원클릭 연동. STUDIO에는 **노트 균형 진단** 카드(탑/미들/베이스
  작업 범위·보완 제안·이 조성의 최대 부향률)가 붙었습니다.
  0.2.0의 METHOD 탭·배합 비교·Markdown 보고서와 3D 뷰어·Pyrfume 연동은 그대로입니다.
- **MOLECULE 탭의 3D 뷰어**: `mol3d.js` — 외부 라이브러리 없이 Canvas 2D로 그리는 분자
  ball-and-stick과 7-TM 수용체 결합 장면. 드래그 회전·휠 확대·자동 회전·결합 애니메이션을
  지원하고, 수소결합·소수성·π 접촉선과 거리(Å)를 표시합니다. **모식적 모델**이며 실제 결합
  친화도가 아닙니다(NOTICE.md 3-bis 참고).

설치 없이 내 컴퓨터에서 띄우려면:

```bash
cd web
python3 -m http.server 8000
# 브라우저에서 http://localhost:8000 접속
```

이 저장소의 `web/`을 GitHub Pages로 공개하려면 Settings → Pages → Source를
`Deploy from a branch`, 브랜치 `main`, 폴더 `/web`으로 지정하면 됩니다.

### GC-MS 조성이 하는 일 (그리고 하지 않는 일)

- **입력**: `Compound, CAS, PubChem CID, RT, Area %` 같은 표(또는 JSON)를 그대로 넣습니다.
  열 이름은 `name/compound/성분명`, `area_pct/면적%/함량%`, `cas`, `cid`, `rt` 계열을 인식하고,
  `#` 주석 머리글·쉼표/세미콜론/탭·따옴표로 감싼 `"1,8-Cineole"`·소수점 쉼표를 처리합니다.
  (0.4.0) `RI`·`RI_DB5`·`RI_WAX`·`Kovats`·`LRI` 열을 인식하며, 컬럼 상은 `--column db5|wax`로 고릅니다.
- **RI 교차 검증 (0.4.0)**: 매칭된 성분의 입력 RI를 문헌 평균값(Babushok et al. 2011, NIST —
  DB-5/HP-5 5% 페닐 및 DB-Wax PEG 계열)과 비교해 `ri_delta`와 `ri_status`
  (`verified` ±20 / `caution` ±21–50 / `mismatch` >50 / `no_ref` 문헌값 없음)를 냅니다.
  기준표에 없는 분자는 추정하지 않고 `no_ref`로 남깁니다.
- **미동정 피크 RI 후보 (0.4.0)**: 매칭에 실패한 피크에 RI가 있으면 같은 컬럼에서 ±30 이내의
  라이브러리 분자를 RI 차이 순으로 최대 3개 **후보**로 제시합니다. 후보는 자동 채택되지 않고
  피크는 미매칭 상태로 계산에서 빠집니다.
- **매칭**: CID → CAS → 이름(공개 동의어 표) 순. **매칭 성분 수와 매칭 면적%를 함께** 보고하고,
  라이브러리에 없는 피크는 사유와 면적을 붙여 **미매칭으로 남깁니다** — 비슷한 분자로 바꿔 넣지 않습니다.
- **재구성**: 매칭 조성을 100%로 재정규화해 향조 벡터(휴리스틱) 가중합, 노트 분포, 평균 휘발성,
  질량 가중 물성(분자량·LogP·TPSA), 측정 쾌적도 커버리지를 계산합니다.
- **안전 게이트**: 재구성 조성을 원하는 제형·부향률로 STUDIO에 넣어 원료별 w/w와 상한 판정,
  노트 균형·상한 여유 기반 보완 제안을 냅니다. `to_studio_formula()`가 그 배합을 그대로 돌려줍니다.
- **하지 않는 일**: 면적%를 질량%로 보정하지 않고(response factor 없음), 혼합물의 냄새를 예측하지
  않으며, 관능평가·재분석·안전성 평가를 대체하지 않습니다. 매칭 면적이 낮으면 재구성도 부분적입니다.
- **예시 파일**: `examples/gcms_hinoki.csv`, `examples/gcms_lavender.csv`, `examples/gcms_lavender.json`,
  `examples/gcms_lavender_wax.csv`(극성 컬럼 RI 예시) — 형식 재현용 **예시 조성**이며 특정 시료의
  실측값이 아닙니다(파일 머리글에 RI 열도 예시임을 명시).

### 다중 노선 일괄 평가 (0.4.0)

`studio.evaluate_scenarios(composition)`는 **같은 농축액**을 세 노선에 넣어 같은 계량 모델로 계산합니다.

| 노선 | 제형 | IFRA 참고 | 기본 조건 |
| --- | --- | --- | --- |
| 피부 도포 (리브온) | EDP | Cat.4 (fine fragrance) | 50 mL · 20% |
| 공간 디퓨징 | 리드 디퓨저 | Cat.10A (air care) | 100 mL · 20% |
| 산림 피톤치드 시향 | 시향지·시향 키트 | 평가용(제품 범주 밖) | 10 mL · 1% |

각 노선에 대해 `status`·`headroom_pct`·`max_cap_ratio`, 노트 균형 플래그, **이 조성으로 상한을 지키는
최대 부향률(`max_load_pct`)** 을 돌려주고, 어느 노선이 가장 빡빡한지 요약합니다. 시향지(1%)에서 적합한
조성이 피부 도포(20%)에서도 적합하지는 않습니다 — 그 차이를 드러내는 것이 목적입니다.

STUDIO에는 대표 천연 아코드 프리셋 3종(편백 피톤치드·라벤더 릴랙스·시트러스 허브)이 있고,
워크벤치는 내 아코드를 브라우저 localStorage에 이름을 붙여 저장·불러올 수 있습니다.

### 배합 계산이 하는 일 (그리고 하지 않는 일)

- **부향률의 정의**: "20%"는 완성품의 20%가 향 농축액이라는 뜻입니다. 원료별
  완성품 농도는 `부향률 × 배합비`입니다. 이 둘을 혼동하면 향이 5배 강해집니다.
- **부피와 무게**: 계량은 부피로 하지만 안전 상한은 질량 기준입니다. 따라서
  원료 밀도로 g을 계산하고, 판정은 **완성품 w/w %** 로 합니다.
- **노출 경로**: 피부 도포 제품(EDP·EDT·바디 오일 등)은 피부 감작 상한을
  적용하고, 공간 확산 제품(리드 디퓨저 ×6, 룸 스프레이 ×3, 린넨 미스트 ×1.5)은
  같은 상한에 명시적 계수를 곱해 판정합니다. 계수와 기준값을 결과에 함께
  표시하므로, 언제든 숫자를 따져 물을 수 있습니다.
- **안전 상한의 성격**: 공개 문헌·일반 가이드라인을 바탕으로 한 **보수적 실무
  상한**입니다. IFRA 인증도, 규제 판단도 아니며, 판매·배포 전에는 별도의
  안전성 평가가 필요합니다. 자세한 경계는 `NOTICE.md`.

### 데이터 출처

- 분자의 분자식·분자량·SMILES·PubChem CID는 **PubChem** 공개 레코드에서 가져와
  RDKit으로 분자식·분자량을 교차 검증했습니다(53개 전부 일치).
- 향조 설명·천연 급원은 공개 향료화학·식물 정유 조성 문헌을 요약한 것입니다.
- 역사 항목은 헤로도토스·테오프라스토스·플리니우스·플루타르코스·구약성서 등
  **퍼블릭 도메인 1차 문헌**과 공개 박물관·논문 자료에 근거하며, 전승에 불과한
  내용은 본문에 "전승에 따르면"으로 표시했습니다.
- **상표·독점 포뮬러 일체 미포함.** 어떤 향수 회사의 레시피·캡티브 원료·
  기술자료도 사용하지 않았습니다.

### 배합 비교가 하는 일

`compare_formulas(formula_a, formula_b)`는 두 배합을 **같은 자**로 재서 다음을 나란히 놓습니다.

- **노트 피라미드** — 탑/미들/베이스 비중과 그 차이(%p).
- **물성 프로파일** — 향 농축액의 질량 가중 평균 분자량, 계산 LogP(Crippen), TPSA(Ertl),
  범위(min–max), 고체 원료 비중. LogP·TPSA는 **유도** 값이며 실측도, 휘발성 대리값도 아닙니다.
- **안전 여유분(headroom)** — 가장 빠듯한 원료의 `완성품 % w/w ÷ 적용 상한`과 남은 여유(%),
  초과·주의 원료, 표시 대상 알레르겐.
- **요약 문장** — 판정 차이, 여유분 차이, 노트 이동, 물성 이동, 알레르겐 변화를 사람이 읽는 문장으로.

### 로드맵

1. **Core 0.1** — 분자 라이브러리, 아코드 추천, 배합·안전 게이트, 아틀라스, 정적 웹 워크벤치, 로컬 API.
2. **Core 0.2** — 재현성 출처 레지스트리(측정/유도/휴리스틱), Markdown·JSON(schema 0.2.0)·Excel
   Methodology 보고서, 배합 비교·물성 프로파일, 계산 LogP/TPSA, 워크벤치 v0.2(METHOD 탭),
   도킹 탐색 벡터화(172 포즈 45초 → 2초, 결과 동일).
3. **Core 0.3** — GC-MS 조성 분석(CSV/TSV/JSON 파싱, CID→CAS→이름 매칭 커버리지,
   미매칭 성분 보고, 향조·노트·휘발성 재구성, STUDIO 안전 게이트 연동, `to_studio_formula()`),
   노트 균형 진단·보완 제안(작업 범위 대비 편중, headroom 기반 재계산 검증, 이 조성의 최대 부향률),
   지표 19종·JSON schema 0.3.0·Excel `Balance` 시트, 워크벤치 v0.3(GCMS 탭, STUDIO로 배합 보내기).
4. **Core 0.4** — **RI 교차 검증**(문헌 기준표, Δ 판정 4단계, 미동정 피크 ±30 후보), **다중 노선 일괄 평가**
   (피부·공간·시향 1% + 아코드 프리셋 3종 + localStorage 저장), 지표 22종·JSON schema 0.4.0·Excel
   `RICheck`·`RICandidates`·`Scenarios` 시트, 워크벤치 v0.4(컬럼 선택기·RI 배지·다중 노선 카드).
5. **Core 0.5** — 아코드 스냅샷·버전 이력(v1, v2, …)과 버전 diff, KR/EN 워크벤치, 문헌 검증 산림 정유
   성분 10종(53개 분자)과 RI 기준표 확장, 지표 24종·JSON schema 0.5.0.
6. **Core 0.6 (지금)** — **부향률 스윕·판정 전환 임계 부향률**, **원료 민감도(±%p)**, **출판용 그림**
   (`load_sweep`·`note_pyramid`·`gcms_profile`, SVG/PNG/PDF, ko/en, matplotlib 선택 의존성),
   지표 26종 · JSON schema 0.6.0 · Excel `LoadSweep`·`Sensitivity` 시트 · Markdown 6장 ·
   워크벤치 v0.6(부향률 스윕 SVG·민감도 표·SVG/PNG 2× 내려받기, EN 데이터 문구 정리).
7. **0.7 (다음 후보)** — 실험실 실측 GC-MS·RI 값으로 기준표 검증(미확보), 시향 패널 척도·희석 계열 실험 설계,
   아코드 비교·시각화 확장.

### CI (GitHub Actions)

세 파이썬 버전(3.10·3.11·3.12)에서 pytest와 CLI 스모크 테스트를 돌리는 워크플로를
`.github/ci-workflow.yml.template`로 두었습니다. 이 환경의 GitHub 연결 권한이
`.github/workflows/` 경로 쓰기를 허용하지 않아 템플릿으로 보관합니다.
GitHub 웹에서 이 파일을 `.github/workflows/ci.yml`로 옮기면(내용 그대로)
Actions가 다음 푸시부터 자동으로 돕니다. 로컬에서는 `python -m pytest -q`가 같은
검사입니다.

---

## English

### What it is

OLFACTRA treats scent as data. From public chemistry, botany and history it
(1) recommends an accord for a mood/season/room/style, (2) computes a DIY
formula with a safety gate and a note-balance diagnosis, (3) documents the
origins of aromatic materials, (4) lets you explore fragrance molecules and their
odour profiles, (5) reads a GC-MS composition table, matches it to the molecule
library and rebuilds the measured blend inside the same safety gate, and
(6) cross-checks a measured retention index against a published NIST compilation,
(7) judges the same concentrate on skin, ambient and a 1 % scent card, and
(8) sweeps the fragrance load (0.5–40 %) for the transition loads where the
verdict turns caution or over ceiling and perturbs one material at a time to show
which material drives the ceiling. Publication figures (load sweep, note pyramid,
GC-MS coverage + RI deviation) are an optional matplotlib extra.

It is deliberately **not** a scent-prediction oracle. It narrows the search
space from public data and hands the candidate back to a human nose, a GC-MS
run, and a safety assessment.

### Quick start

```bash
pip install -r requirements.txt
python -m olfactra_core recommend --mood focus --space study --style minimal
python -m olfactra_core gcms --demo hinoki --product reed_diffuser --load 20
python -m pytest -q
uvicorn api.server:app --port 8010
```

### Browser workbench (`web/`)

The workbench lives in this repository as well: `web/index.html`, `web/styles.css`,
`web/app.js`, `web/data.js` are what <https://sunbear5020.github.io/olfactra/> serves.
Run it locally:

```bash
cd web
python3 -m http.server 8000        # → http://localhost:8000
```

To publish this copy as well, set Settings → Pages → Source to branch `main`,
folder `/web`.

### API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health` | version, library counts, licence |
| GET | `/api/meta` | dimensions, product types, families, notes, stats |
| GET | `/api/molecules` | list/search (`q`, `note`, `family`) |
| GET | `/api/molecules/{id}` | one molecule + similar + atlas links |
| GET | `/api/molecules/{id}/similar` | odour-profile neighbours |
| GET | `/api/atlas`, `/api/atlas/{id}` | scent history archive |
| GET | `/api/accords` | the curated accord library |
| GET | `/api/recommend` | `mood`, `season`, `space`, `style`, `limit` |
| POST | `/api/formulate` | formula + per-material safety verdict |
| POST | `/api/recipe?fmt=json\|csv\|md` | same formula as a JSON bundle, CSV or Markdown report |
| POST | `/api/compare?fmt=json\|md` | two formulas side by side (notes, properties, headroom) |
| POST | `/api/gcms?fmt=json\|md&column=db5\|wax` | GC-MS table (`csv` or `components`) → coverage, RI check, reconstruction, safety gate |
| GET | `/api/gcms/examples` | bundled demo compositions (illustrative, not measured here) |
| GET | `/api/scenarios` | the three exposure scenarios and the accord presets |
| POST | `/api/scenarios` | one composition judged on skin · ambient · 1 % scent card |
| POST | `/api/versions/snapshot`, `/api/versions/diff` | accord snapshot / version-to-version diff |
| POST | `/api/sensitivity` | load sweep (transition loads) + one-material sensitivity (±δ pp) |
| GET | `/api/ri` | literature retention-index table, columns, thresholds, boundary |
| GET | `/api/provenance` | indicator registry (`kind`, `context` filters) |
| GET | `/api/descriptors` | derived LogP/TPSA/HBD/HBA/rotors and their method |
| GET | `/api/library.csv` | molecules or atlas as CSV |

### Layout

```
olfactra_core/
  molecule.py     # 43 public molecules, odour vectors, similarity, harmony, blend report
  structure3d.py  # RDKit ETKDG/MMFF 3-D conformers, pharmacophore features
  docking.py      # idealised class A 7-TM receptor pockets, schematic rigid-body poses
  pyrfume.py      # bundled Pyrfume extract: Keller 2016 / Dravnieks 1985 / Mainland 2015
  descriptors.py  # calculated LogP / TPSA / H-bond counts, rebuilt from public SMILES
  compare.py      # two formulas side by side: notes, property profile, safety headroom
  provenance.py   # every indicator: formula, source, evidence class, boundary
  datasets/pyrfume_olfactra.json   # the committed, offline-reproducible odour extract
  datasets/descriptors_rdkit.json  # committed descriptor values + method + RDKit version
  atlas.py        # 22 historical/forest entries with sources and cautions
  studio.py       # product types, dilution math, exposure-aware safety gate, balance diagnosis
  gcms.py         # GC-MS table/JSON parser, library matching, composition reconstruction
  retention.py    # literature Kováts RI table (DB-5 · DB-Wax), verification and candidates
  versions.py     # accord snapshots, version history and version diffs
  sensitivity.py  # fragrance-load sweep, verdict transition loads, one-material sensitivity
  figures.py      # optional publication figures (matplotlib extra): SVG · PNG · PDF, ko/en
  recommender.py  # 15 curated accords, interpretable tag scoring
  exporter.py     # CSV / JSON / multi-sheet Excel / Markdown, GC-MS report
  cli.py          # python -m olfactra_core ...
api/server.py     # FastAPI
tests/            # pytest suite
tools/            # build_web_data.py — regenerates the web workbench data (incl. 3-D + poses)
                  # build_pyrfume_bundle.py — re-downloads Pyrfume and rebuilds the dataset extract
```

### Licence

MIT — `Copyright (c) 2026 FEI · HEL Lab, Gyeongsang National University`.
See `LICENSE` and `NOTICE.md` (clean-room statement, scientific and safety
boundaries, citation).
