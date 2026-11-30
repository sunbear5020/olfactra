# OLFACTRA

**The Intelligence of Scent** · *From a molecule to a memory of a place.*
**ID** (recommendation) · **STUDIO** (formulation) · **GCMS** (measured composition) ·
**COMPARE** (properties) · **ATLAS** (history) · **MOLECULE** (chemistry) · **METHOD** (provenance)

Clean-room, public-data, **MIT-licensed** fragrance intelligence by
**FEI · HEL Lab, Gyeongsang National University**.

- Web workbench (browser only, no install): <https://sunbear5020.github.io/olfactra/>
- Workbench source in this repository: [`web/`](web/) — the same files the live site serves
- Python engine: this repository (`deploy/olfactra/`)
- Version: **0.3.0 (OLFACTRA Core)** · JSON schema `0.3.0` · 43 molecules · 22 atlas entries ·
  15 accords · 8 product types · 19 documented indicators · GC-MS composition reader

> **What OLFACTRA does and does not do.** It proposes *candidate* accords and
> formulas from public molecule and odour data, and it checks a formula against
> conservative working ceilings. It does **not** predict how a blend will smell,
> and it does not replace sensory evaluation, GC-MS analysis or a cosmetics
> safety assessment. Every number it prints is an argument to be tested, not a
> verdict — which is why every release labels each one **measured**, **derived** or
> **heuristic** and shows its formula, source and limit in the METHOD tab, the
> Markdown/Excel reports and `/api/provenance`. From 0.3.0 the same rule applies to
> a chromatogram: a GC-MS table is read as a *measured* instrument output, the
> library match is *derived*, and what is unmatched stays unmatched.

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
| **OLFACTRA MOLECULE** | 43개 공개 향료 분자의 구조(SMILES)·분자량·작용기·향조 벡터, 유사도·조화 점수, **RDKit 3D 좌표와 후각 수용체 결합 모형** | `olfactra_core/molecule.py`, `structure3d.py`, `docking.py` |
| **OLFACTRA COMPARE** | 두 배합(또는 프리셋 A·B)의 노트 피라미드, 물성 분포(평균 분자량·LogP·TPSA), 안전 한도 여유분(headroom) 비교 | `olfactra_core/compare.py` |
| **OLFACTRA GCMS** | GC-MS/CSV·JSON 조성표를 분자 라이브러리에 매칭(CID→CAS→이름)해 커버리지·미매칭 성분을 보고하고, 매칭 조성으로 향조·노트·휘발성을 재구성한 뒤 STUDIO 안전 게이트를 돌립니다. `to_studio_formula()`로 배합기로 바로 전달 | `olfactra_core/gcms.py`, `examples/gcms_*.csv` |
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
python -m olfactra_core --version                     # olfactra 0.3.0

# v0.3.0 — GC-MS 조성 분석 · 노트 균형 진단
python -m olfactra_core gcms examples/gcms_hinoki.csv --product reed_diffuser --volume 100 --load 20
python -m olfactra_core gcms --demo lavender --md --out lavender-report.md
python -m olfactra_core gcms examples/gcms_lavender.csv --json --out lavender.json
python -m olfactra_core gcms examples/gcms_hinoki.csv --studio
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
- **v0.3.0 워크벤치**: **GCMS** 탭이 추가됐습니다 — 내장 예시(편백·라벤더) 불러오기,
  CSV/TSV 붙여넣기 또는 파일 업로드, JSON 입력, 매칭 커버리지·미매칭 성분·재구성 향조·안전 게이트
  표시, **"STUDIO로 배합 보내기"** 원클릭 연동. STUDIO에는 **노트 균형 진단** 카드(탑/미들/베이스
  작업 범위·보완 제안·이 조성의 최대 부향률)가 붙었고, JSON은 `schema_version: "0.3.0"`입니다.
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
- **매칭**: CID → CAS → 이름(공개 동의어 표) 순. **매칭 성분 수와 매칭 면적%를 함께** 보고하고,
  라이브러리에 없는 피크는 사유와 면적을 붙여 **미매칭으로 남깁니다** — 비슷한 분자로 바꿔 넣지 않습니다.
- **재구성**: 매칭 조성을 100%로 재정규화해 향조 벡터(휴리스틱) 가중합, 노트 분포, 평균 휘발성,
  질량 가중 물성(분자량·LogP·TPSA), 측정 쾌적도 커버리지를 계산합니다.
- **안전 게이트**: 재구성 조성을 원하는 제형·부향률로 STUDIO에 넣어 원료별 w/w와 상한 판정,
  노트 균형·상한 여유 기반 보완 제안을 냅니다. `to_studio_formula()`가 그 배합을 그대로 돌려줍니다.
- **하지 않는 일**: 면적%를 질량%로 보정하지 않고(response factor 없음), 혼합물의 냄새를 예측하지
  않으며, 관능평가·재분석·안전성 평가를 대체하지 않습니다. 매칭 면적이 낮으면 재구성도 부분적입니다.
- **예시 파일**: `examples/gcms_hinoki.csv`, `examples/gcms_lavender.csv`, `examples/gcms_lavender.json`
  — 형식 재현용 **예시 조성**이며 특정 시료의 실측값이 아닙니다(파일 머리글에 명시).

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
  RDKit으로 분자식·분자량을 교차 검증했습니다(43개 전부 일치).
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
3. **Core 0.3 (지금)** — **GC-MS 조성 분석**(CSV/TSV/JSON 파싱, CID→CAS→이름 매칭 커버리지,
   미매칭 성분 보고, 향조·노트·휘발성 재구성, STUDIO 안전 게이트 연동, `to_studio_formula()`),
   **노트 균형 진단·보완 제안**(작업 범위 대비 편중, headroom 기반 재계산 검증, 이 조성의 최대 부향률),
   지표 19종·JSON schema 0.3.0·Excel `Balance` 시트, 워크벤치 v0.3(GCMS 탭, STUDIO로 배합 보내기).
4. **0.4 (다음)** — 아코드 저장/버전 관리, 다국어(EN·JP) UI, 실험 설계 모듈(희석 계열·패널 척도),
   GC-MS retention index 기반 동정 보조.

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
odour profiles, and (5) reads a GC-MS composition table, matches it to the
molecule library and rebuilds the measured blend inside the same safety gate.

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
| POST | `/api/gcms?fmt=json\|md` | GC-MS table (`csv` or `components`) → coverage, reconstruction, safety gate |
| GET | `/api/gcms/examples` | bundled demo compositions (illustrative, not measured here) |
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
