"""OLFACTRA FIGURES — publication-ready figures for the load sweep and GC-MS work (0.6.0).

Figures are an **optional** extra (``pip install 'olfactra[figures]'`` — matplotlib).
Without matplotlib the core engine keeps working and :func:`export_figures`
raises :class:`FigureBackendError` with an install hint; :func:`figure_backend_available`
reports the state without raising.

Three figures are produced from the ordinary engine outputs:

``load_sweep``
    Fragrance load (%) against the largest ceiling-usage ratio on the three
    exposure routes (skin leave-on · ambient diffuser · forest scent card), with
    the caution (0.6) and over-ceiling (1.0) threshold lines and the binding
    material annotated at the top load.
``note_pyramid``
    Top / Middle / Base share of the current concentrate as bars, with the
    heuristic working band of each note drawn behind the bar.
``gcms_profile``
    Matched vs unmatched peak area % of a GC-MS composition table, plus the
    retention-index deviation Δ of every matched peak as a secondary chart.

Output is deterministic for a given input: SVG keeps text as text
(``svg.fonttype=none``), SVG ids are salted (``svg.hashsalt='olfactra'``) and the
PDF/SVG timestamps and creator fields are dropped, so the same input writes the
same bytes.  Korean labels use the first Hangul-capable font installed
(:func:`available_korean_font`), falling back to DejaVu Sans.

Every figure footer says the same thing as the rest of OLFACTRA: the ceilings,
verdict thresholds, note bands and volatility index are **heuristic working
aids** — not IFRA certificates, not a regulatory opinion, not a CPSR.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

from . import __version__, molecule as mol_lib, studio

FIGURE_FORMATS: tuple[str, ...] = ("svg", "png", "pdf")
SUPPORTED_LANGS: tuple[str, ...] = ("ko", "en")
SUPPORTED_FIGURES: tuple[str, ...] = ("load_sweep", "note_pyramid", "gcms_profile")
DEFAULT_DPI = 300

_FIGURE_DPI_SCREEN = 100.0

#: Route colours shared by the sweep figure.
ROUTE_COLORS: dict[str, str] = {
    "skin_leave_on": "#B4532A",
    "ambient_diffuser": "#2F6F73",
    "forest_card": "#6E8B57",
}
NOTE_COLORS: dict[str, str] = {"top": "#C9A227", "middle": "#C4707F", "base": "#7A6248"}
INK = "#26251f"
MUTED = "#6b6a66"
CAUTION_LINE = "#B8860B"
OVER_LINE = "#A33A2A"


class FigureBackendError(RuntimeError):
    """Raised when matplotlib (the optional ``figures`` extra) is not installed."""


def figure_backend_available() -> bool:
    """True when matplotlib can be imported."""
    try:  # pragma: no cover - depends on the environment
        import matplotlib  # noqa: F401

        return True
    except Exception:  # pragma: no cover - depends on the environment
        return False


def _plt():
    try:
        import matplotlib

        matplotlib.use("Agg", force=False)
        from matplotlib import pyplot as plt
    except Exception as exc:  # pragma: no cover - depends on the environment
        raise FigureBackendError(
            "그림 내보내기에는 matplotlib이 필요합니다: pip install 'olfactra[figures]' "
            "(figure export needs matplotlib: pip install 'olfactra[figures]')"
        ) from exc
    return plt


KOREAN_FONT_CANDIDATES: tuple[str, ...] = (
    "Noto Sans CJK KR",
    "Malgun Gothic",
    "Apple SD Gothic Neo",
    "AppleGothic",
    "NanumGothic",
    "Source Han Sans KR",
    "UnDotum",
    "Gulim",
)


def available_korean_font() -> str | None:
    """First installed Hangul-capable font name, or ``None``."""
    try:
        from matplotlib import font_manager

        installed = {font.name for font in font_manager.fontManager.ttflist}
    except Exception:  # pragma: no cover - matplotlib missing
        return None
    for name in KOREAN_FONT_CANDIDATES:
        if name in installed:
            return name
    return None


def _norm_lang(lang: str | None) -> str:
    value = (lang or "ko").strip().lower()
    if value not in SUPPORTED_LANGS:
        raise ValueError(f"unsupported plot language: {lang!r} (use ko or en)")
    return value


def _L(lang: str, ko: str, en: str) -> str:
    return en if lang == "en" else ko


def _style(plt) -> None:
    korean = available_korean_font()
    sans = ([korean] if korean else []) + ["DejaVu Sans", "Arial", "Helvetica"]
    plt.rcParams.update(
        {
            "figure.dpi": _FIGURE_DPI_SCREEN,
            "savefig.dpi": DEFAULT_DPI,
            "savefig.bbox": "tight",
            "font.family": "sans-serif",
            "font.sans-serif": sans,
            "font.size": 8,
            "axes.titlesize": 9.5,
            "axes.labelsize": 8,
            "axes.linewidth": 0.6,
            "axes.edgecolor": "#3d3b36",
            "axes.labelcolor": INK,
            "xtick.color": "#3d3b36",
            "ytick.color": "#3d3b36",
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "legend.fontsize": 7,
            "legend.frameon": False,
            "svg.fonttype": "none",   # keep text as text for journals
            "svg.hashsalt": "olfactra",  # stable ids: the same input gives the same bytes
        }
    )


@dataclass
class FigureArtifact:
    """One rendered figure (SVG · PNG · PDF bytes) and the paths it was written to."""

    name: str
    caption: str
    svg: bytes = b""
    png: bytes = b""
    pdf: bytes = b""
    meta: dict[str, Any] = field(default_factory=dict)
    paths: dict[str, Path] = field(default_factory=dict)

    @property
    def stem(self) -> str:
        return f"olfactra_{self.name}"

    def write(self, directory: str | Path, *, formats: Sequence[str] = FIGURE_FORMATS) -> dict[str, Path]:
        target = Path(directory)
        target.mkdir(parents=True, exist_ok=True)
        for fmt in formats:
            fmt = str(fmt).lower().lstrip(".")
            if fmt not in FIGURE_FORMATS:
                raise ValueError(f"unsupported figure format: {fmt!r} (use svg, png or pdf)")
            payload = getattr(self, fmt)
            if not payload:
                continue
            path = target / f"{self.stem}.{fmt}"
            path.write_bytes(payload)
            self.paths[fmt] = path
        return self.paths

    def to_manifest(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "caption": self.caption,
            "files": {fmt: str(path) for fmt, path in self.paths.items()},
            "bytes": {"svg": len(self.svg), "png": len(self.png), "pdf": len(self.pdf)},
            **self.meta,
        }


def _render(plt, fig, *, name: str, caption: str, dpi: int, meta: Mapping[str, Any], lang: str) -> FigureArtifact:
    import io

    svg_buf = io.BytesIO()
    fig.savefig(svg_buf, format="svg", metadata={"Date": None, "Creator": None})
    png_buf = io.BytesIO()
    fig.savefig(png_buf, format="png", dpi=int(dpi), facecolor="white")
    pdf_buf = io.BytesIO()
    fig.savefig(pdf_buf, format="pdf", metadata={"CreationDate": None, "Creator": None})
    plt.close(fig)
    return FigureArtifact(
        name=name,
        caption=caption,
        svg=svg_buf.getvalue(),
        png=png_buf.getvalue(),
        pdf=pdf_buf.getvalue(),
        meta={"dpi": int(dpi), "lang": lang, **meta},
    )


def _footer(fig, *, lang: str, right: str = "") -> None:
    text = (
        f"OLFACTRA v{__version__} · MIT · FEI · HEL Lab, Gyeongsang National University  |  "
        + _L(lang, "휴리스틱 작업 기준 · IFRA 인증 아님", "heuristic working aid · not an IFRA certificate")
    )
    if right:
        text = f"{text}  |  {right}"
    fig.text(0.005, -0.005, text, ha="left", va="bottom", fontsize=5.6, color=MUTED)


# --------------------------------------------------------------------------- figures
def load_sweep_figure(
    sweep: Mapping[str, Any],
    *,
    lang: str = "ko",
    dpi: int = DEFAULT_DPI,
) -> FigureArtifact:
    """Fragrance load vs the largest ceiling-usage ratio on the three routes."""
    plt = _plt()
    _style(plt)
    lang = _norm_lang(lang)
    rows = list(sweep.get("scenarios") or [])
    if not rows:
        raise ValueError("load sweep has no scenarios to plot")

    fig, ax = plt.subplots(figsize=(7.4, 4.3))
    ymax = 1.0
    annotated: set[str] = set()
    for s in rows:
        pts = s.get("points") or []
        if not pts:
            continue
        x = [p["load_pct"] for p in pts]
        y = [p["max_cap_ratio"] for p in pts]
        ymax = max(ymax, max(y))
        color = ROUTE_COLORS.get(s["id"], "#555555")
        label = _L(lang, s["label_ko"], s["label_en"])
        ax.plot(x, y, color=color, linewidth=1.5, marker="o", markersize=2.8, label=label)
        bottleneck = s.get("bottleneck_material")
        if bottleneck:
            key = bottleneck
            if key not in annotated:
                annotated.add(key)
                ax.annotate(
                    _L(lang, f"제약 원료: {bottleneck}", f"binding: {bottleneck}"),
                    xy=(x[-1], y[-1]), xytext=(0, 6), textcoords="offset points",
                    ha="right", va="bottom", fontsize=6.4, color=color,
                )
                ax.scatter([x[-1]], [y[-1]], s=14, color=color, zorder=3)

    top = max(1.25, ymax * 1.08)
    ax.axhspan(1.0, top, color=OVER_LINE, alpha=0.05, zorder=0)
    ax.axhline(1.0, color=OVER_LINE, linewidth=1.0, linestyle="-", zorder=1)
    ax.axhline(0.6, color=CAUTION_LINE, linewidth=0.9, linestyle="--", zorder=1)
    ax.text(0.01, 1.0, _L(lang, "상한 100% · 초과", "ceiling 100% · over"), transform=ax.get_yaxis_transform(),
            va="bottom", ha="left", fontsize=6.5, color=OVER_LINE, zorder=4)
    ax.text(0.01, 0.6, _L(lang, "주의 60%", "caution 60%"), transform=ax.get_yaxis_transform(),
            va="bottom", ha="left", fontsize=6.5, color=CAUTION_LINE, zorder=4)

    ax.set_ylim(0.0, top)
    ax.set_xlim(0.0, max(float(sweep.get("max_sweep_load_pct") or 40.0),
                         max(p["load_pct"] for s in rows for p in s.get("points") or [{"load_pct": 1}])))
    ax.set_xlabel(_L(lang, "부향률 (% of finished bottle)", "Fragrance load (% of finished bottle)"))
    ax.set_ylabel(_L(lang, "최대 상한 사용률 (완성품 % w/w ÷ 상한)", "Max ceiling usage (finished % w/w ÷ ceiling)"))
    ax.set_title(_L(lang, "부향률 스윕 — 세 노선의 최대 상한 사용률과 판정 임계선",
                    "Load sweep — max ceiling usage on three routes with verdict thresholds"))
    ax.grid(True, color="#d9d7cf", linewidth=0.4, alpha=0.7)
    ax.legend(loc="upper left", fontsize=6.8)
    _footer(fig, lang=lang, right=_L(lang, "점 = 0.5–40% 부향률 격자 · 제약 원료는 최대 부향률 지점에서 주석",
                                     "points = 0.5–40% load grid · binding material annotated at the top load"))
    caption = _L(
        lang,
        "부향률 스윕: 같은 조성을 0.5–40% 부향률 격자에서 세 노선(피부 도포 EDP · 공간 디퓨징 · 산림 시향지)으로 "
        "계산한 최대 상한 사용률 곡선. 점선 0.6은 주의, 실선 1.0은 상한 초과 임계값이다(휴리스틱).",
        "Load sweep: the largest ceiling-usage ratio of one composition across a 0.5–40% load grid on the "
        "three routes (skin leave-on EDP · ambient diffuser · forest scent card). Dashed 0.6 = caution, solid "
        "1.0 = over ceiling (heuristic working gate).",
    )
    return _render(plt, fig, name="load_sweep", caption=caption, dpi=dpi, lang=lang,
                   meta={"scenarios": [s["id"] for s in rows], "loads": len(sweep.get("loads") or [])})


def note_pyramid_figure(
    formula: studio.Formula,
    *,
    lang: str = "ko",
    dpi: int = DEFAULT_DPI,
) -> FigureArtifact:
    """Top / Middle / Base share of the concentrate with the heuristic working band."""
    plt = _plt()
    _style(plt)
    lang = _norm_lang(lang)
    notes = list(mol_lib.NOTES)
    shares = [formula.note_balance.get(n, 0.0) * 100.0 for n in notes]
    targets = studio.NOTE_TARGETS.get(formula.product_type.exposure, studio.NOTE_TARGETS["skin"])

    fig, ax = plt.subplots(figsize=(5.6, 3.9))
    from matplotlib.patches import Rectangle

    for i, note in enumerate(notes):
        lo, hi = targets[note]
        color = NOTE_COLORS.get(note, "#888888")
        ax.add_patch(Rectangle((i - 0.34, lo), 0.68, hi - lo, facecolor=color, alpha=0.13,
                               edgecolor=color, linewidth=0.9, linestyle="--", zorder=1))
        ax.bar(i, shares[i], width=0.44, color=color, alpha=0.92, zorder=2)
        ax.text(i, shares[i] + max(2.0, max(shares) * 0.03), f"{shares[i]:.1f}%",
                ha="center", va="bottom", fontsize=7.4, color=INK)
        ax.text(i + 0.38, (lo + hi) / 2.0, _L(lang, f"작업 범위 {lo:g}–{hi:g}%", f"band {lo:g}–{hi:g}%"),
                ha="left", va="center", fontsize=6.2, color=color, clip_on=False)

    ax.set_xticks(range(len(notes)))
    ax.set_xticklabels([_L(lang, mol_lib.NOTE_LABELS_KO[n], n.capitalize()) for n in notes])
    ax.set_ylim(0.0, max(60.0, max(shares) * 1.25))
    ax.set_ylabel(_L(lang, "농축액 대비 비중 (%)", "Share of concentrate (%)"))
    ax.set_title(_L(
        lang,
        f"노트 피라미드 — {formula.product_type.name_ko} {formula.load_pct:g}% (작업 범위 밴드 겹침)",
        f"Note pyramid — {formula.product_type.name_en} {formula.load_pct:g}% (working-band overlay)",
    ))
    ax.grid(True, axis="y", color="#d9d7cf", linewidth=0.4, alpha=0.7)
    ax.set_xlim(-0.5, len(notes) - 0.25)
    _footer(fig, lang=lang, right=_L(lang, "밴드 = 공개 조향 관행 요약(휴리스틱)",
                                     "bands = summary of public perfumery practice (heuristic)"))
    caption = _L(
        lang,
        f"노트 피라미드: {formula.product_type.name_ko} {formula.load_pct:g}% 배합의 탑·미들·베이스 비중(막대)과 "
        "휴리스틱 작업 범위(점선 밴드). 범위를 벗어나도 의도적으로 균형 잡힌 배합일 수 있다.",
        f"Note pyramid: Top / Middle / Base shares of the {formula.product_type.name_en} blend at "
        f"{formula.load_pct:g}% load (bars) with the heuristic working band of each note (dashed). A blend "
        "outside the band can still be intentionally balanced.",
    )
    return _render(plt, fig, name="note_pyramid", caption=caption, dpi=dpi, lang=lang,
                   meta={"product_type": formula.product_type.id, "load_pct": formula.load_pct,
                         "shares": {n: round(v, 2) for n, v in zip(notes, shares)}})


def gcms_profile_figure(
    analysis: Any,
    *,
    lang: str = "ko",
    dpi: int = DEFAULT_DPI,
) -> FigureArtifact:
    """Matched / unmatched peak area % and the RI deviation Δ of matched peaks."""
    plt = _plt()
    _style(plt)
    lang = _norm_lang(lang)
    cov = analysis.coverage
    matched_area = float(cov.get("matched_area_pct") or 0.0)
    unmatched_area = float(cov.get("unmatched_area_pct") or 0.0)

    checks = []
    for m in analysis.matches:
        chk = m.ri_check
        if chk and chk.get("ri_delta") is not None:
            mol = mol_lib.get(m.molecule_id)
            checks.append((_L(lang, mol.name_ko, mol.name), float(chk["ri_delta"]), chk.get("ri_status", ""),
                           float(m.component.value_pct)))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.6, 3.8), gridspec_kw={"width_ratios": [1.0, 1.55]})

    ax1.bar([0, 1], [matched_area, unmatched_area], width=0.55,
            color=["#4F7A4A", "#B9B5AA"], zorder=2)
    for i, value in enumerate((matched_area, unmatched_area)):
        ax1.text(i, value + 1.5, f"{value:.1f}%", ha="center", va="bottom", fontsize=7.4, color=INK)
    ax1.set_xticks([0, 1])
    ax1.set_xticklabels([
        _L(lang, f"매칭\n{cov['components_matched']}/{cov['components_total']}종",
           f"matched\n{cov['components_matched']}/{cov['components_total']}"),
        _L(lang, f"미매칭\n{cov['components_unmatched']}종", f"unmatched\n{cov['components_unmatched']}"),
    ])
    ax1.set_ylim(0, 112)
    ax1.set_ylabel(_L(lang, "피크 면적 (%)", "Peak area (%)"))
    ax1.set_title(_L(lang, "매칭 · 미매칭 면적", "Matched · unmatched area"))
    ax1.grid(True, axis="y", color="#d9d7cf", linewidth=0.4, alpha=0.7)

    if checks:
        checks.sort(key=lambda c: c[1])
        ys = list(range(len(checks)))
        palette = {"verified": "#4F7A4A", "caution": CAUTION_LINE, "mismatch": OVER_LINE}
        ax2.barh(ys, [c[1] for c in checks], height=0.62, zorder=2,
                 color=[palette.get(c[2], "#8C8A82") for c in checks])
        ax2.set_yticks(ys)
        ax2.set_yticklabels([c[0] for c in checks], fontsize=6.4)
        ax2.axvline(0.0, color="#3d3b36", linewidth=0.6)
        for bound, style in ((20.0, "--"), (50.0, ":")):
            ax2.axvline(bound, color=CAUTION_LINE, linewidth=0.7, linestyle=style)
            ax2.axvline(-bound, color=CAUTION_LINE, linewidth=0.7, linestyle=style)
        ax2.set_xlabel(_L(lang, "RI 편차 Δ = 입력 − 문헌 (컬럼 상 기준)", "RI deviation Δ = input − literature (by column class)"))
        ax2.set_title(_L(lang, "머무름 지수(RI) 편차", "Retention-index (RI) deviation"))
        ax2.grid(True, axis="x", color="#d9d7cf", linewidth=0.4, alpha=0.7)
        lim = max(60.0, max(abs(c[1]) for c in checks) * 1.15)
        ax2.set_xlim(-lim, lim)
    else:
        ax2.text(0.5, 0.5, _L(lang, "RI 입력이 없어 편차를 그리지 않았습니다", "No RI input — no deviation to plot"),
                 ha="center", va="center", fontsize=8, color=MUTED, transform=ax2.transAxes)
        ax2.set_axis_off()

    fig.suptitle(_L(lang, "GC-MS 조성 프로파일 — 커버리지와 RI 교차 검증",
                    "GC-MS composition profile — coverage and RI cross-check"), fontsize=9.5, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    _footer(fig, lang=lang, right=_L(lang, "점선 ±20 · ±50 RI 단위(일치·주의 경계)",
                                     "dotted ±20 · ±50 RI units (verified · caution bounds)"))
    caption = _L(
        lang,
        "GC-MS 프로파일: 매칭·미매칭 피크 면적%와 매칭된 피크의 RI 편차 Δ(입력 − 문헌 평균, 컬럼 상 기준). "
        "면적%는 검출기 응답 기준이고 RI 일치는 동정의 보조 근거일 뿐이다.",
        "GC-MS profile: matched vs unmatched peak area % and the RI deviation Δ (input − literature average, "
        "by column class) of matched peaks. Area % is detector-response based and an RI match only supports "
        "an identification.",
    )
    return _render(plt, fig, name="gcms_profile", caption=caption, dpi=dpi, lang=lang,
                   meta={"matched_area_pct": matched_area, "unmatched_area_pct": unmatched_area,
                         "ri_checked": len(checks), "components": cov.get("components_total")})


def _sweep_from_formula(formula: studio.Formula) -> dict[str, Any]:
    from . import sensitivity

    return sensitivity.load_sweep({r.id: r.share_pct for r in formula.rows})


def export_figures(
    directory: str | Path,
    *,
    formula: studio.Formula | None = None,
    sweep: Mapping[str, Any] | None = None,
    analysis: Any = None,
    formats: Sequence[str] = FIGURE_FORMATS,
    dpi: int = DEFAULT_DPI,
    lang: str = "ko",
    names: Sequence[str] | None = None,
    strict: bool = False,
) -> list[FigureArtifact]:
    """Render the requested figures and write them to ``directory``.

    ``load_sweep`` needs a sweep (or a formula to sweep), ``note_pyramid`` a
    :class:`olfactra_core.studio.Formula` and ``gcms_profile`` a
    :class:`olfactra_core.gcms.GcmsAnalysis`.  A figure whose input is missing is
    skipped unless ``strict`` is set.  Without matplotlib the first needed figure
    raises :class:`FigureBackendError`.
    """
    lang = _norm_lang(lang)
    fmt_list = tuple(str(f).lower().lstrip(".") for f in formats)
    for fmt in fmt_list:
        if fmt not in FIGURE_FORMATS:
            raise ValueError(f"unsupported figure format: {fmt!r} (use svg, png or pdf)")
    if names is None:
        names = SUPPORTED_FIGURES
    builders: dict[str, Any] = {}
    if sweep is not None or formula is not None:
        the_sweep = sweep if sweep is not None else _sweep_from_formula(formula)  # type: ignore[arg-type]
        builders["load_sweep"] = lambda: load_sweep_figure(the_sweep, lang=lang, dpi=dpi)
    if formula is not None:
        builders["note_pyramid"] = lambda: note_pyramid_figure(formula, lang=lang, dpi=dpi)
    if analysis is not None:
        builders["gcms_profile"] = lambda: gcms_profile_figure(analysis, lang=lang, dpi=dpi)

    artifacts: list[FigureArtifact] = []
    for name in names:
        if name not in SUPPORTED_FIGURES:
            raise ValueError(f"unknown figure: {name!r} (choose from {SUPPORTED_FIGURES})")
        builder = builders.get(name)
        if builder is None:
            if strict:
                raise ValueError(f"figure {name!r} needs input that was not provided")
            continue
        artifact = builder()
        artifact.write(directory, formats=fmt_list)
        artifacts.append(artifact)
    return artifacts
