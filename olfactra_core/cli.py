"""Command line entry point: ``python -m olfactra_core <command>``.

Examples
--------
    python -m olfactra_core atlas --category forest
    python -m olfactra_core molecule limonene
    python -m olfactra_core recommend --mood sleep --space bedroom --style floral
    python -m olfactra_core formulate --product edp --volume 50 --load 20 \
        --accord "linalool=40,geraniol=25,phenylethyl alcohol=25,cedrol=10" --out recipe.xlsx
    python -m olfactra_core formulate --product edp --accord "linalool=60,cedrol=40" --out report.md
    python -m olfactra_core compare --a forest-breath --b frankincense-rite --volume 100
    python -m olfactra_core gcms examples/gcms_hinoki.csv --product reed_diffuser --load 20
    python -m olfactra_core gcms examples/gcms_lavender_wax.csv --column wax --md
    python -m olfactra_core gcms --demo lavender --md --out lavender-report.md
    python -m olfactra_core scenarios --accord "linalool=30,cedrol=20,eugenol=2,limonene=48"
    python -m olfactra_core sensitivity --accord "linalool=30,cedrol=20,eugenol=2,limonene=48"
    python -m olfactra_core formulate --product edp --accord "linalool=40,cedrol=60" --plots-dir figures --plot-lang en
    python -m olfactra_core provenance --kind heuristic
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import (
    __version__, atlas, compare, exporter, figures, gcms, molecule, provenance, recommender, retention,
    sensitivity, studio,
)
from .molecule import NOTE_LABELS_KO


def _parse_accord(text: str) -> dict[str, float]:
    """'linalool=40,geraniol=25' -> {'linalool': 40.0, 'geraniol': 25.0}"""
    accord: dict[str, float] = {}
    for chunk in text.replace(";", ",").split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        if "=" in chunk:
            key, value = chunk.split("=", 1)
        elif ":" in chunk:
            key, value = chunk.split(":", 1)
        else:
            raise SystemExit(f"bad accord entry {chunk!r} (use molecule=percent)")
        accord[molecule.get(key.strip()).id] = float(value)
    if not accord:
        raise SystemExit("accord is empty")
    return accord


def cmd_atlas(args: argparse.Namespace) -> None:
    entries = atlas.search(args.query) if args.query else atlas.all_entries()
    if args.category:
        entries = [e for e in entries if e.category == args.category]
    if args.json:
        print(json.dumps([e.as_dict() for e in entries], ensure_ascii=False, indent=2))
        return
    for e in atlas.timeline():
        if e not in entries:
            continue
        print(f"[{e.category_label}] {e.name_ko} · {e.name_en} — {e.era_label}")
        print(f"    {e.region} · {e.material_part}")
        print(f"    향 분자: {', '.join(molecule.get(m).name_ko for m in e.molecules)}")
        print(f"    {e.use_ko}")
        print()


def cmd_molecule(args: argparse.Namespace) -> None:
    if args.similar:
        target = molecule.get(args.similar)
        for m, score in molecule.similar(target.id, top_k=args.top):
            print(f"{score:0.3f}  {m.name_ko:16s} {m.name:24s} {m.formula:10s} {NOTE_LABELS_KO[m.note]}")
        return
    if args.query:
        hits = molecule.find(args.query)
    else:
        hits = list(molecule.all_molecules())
    if args.json:
        print(json.dumps([m.as_dict() for m in hits], ensure_ascii=False, indent=2))
        return
    for m in hits:
        fams = ", ".join(f"{f}:{w:.2f}" for f, w in m.dominant_families(3))
        print(f"{m.name_ko} ({m.name})")
        print(f"    {m.formula} · MW {m.molecular_weight} · CAS {m.cas} · {m.functional_group}")
        print(f"    {NOTE_LABELS_KO[m.note]} 노트 · {fams}")
        print(f"    {m.descriptor_ko} / {m.descriptor_en}")
        print(f"    대표 원료: {', '.join(m.natural_sources)}")
        print(f"    실무 상한 {m.working_cap_pct:g}% — {m.cap_basis}")
        print()


def cmd_recommend(args: argparse.Namespace) -> None:
    picks = recommender.recommend(
        mood=args.mood, season=args.season, space=args.space, style=args.style, limit=args.limit
    )
    if args.json:
        print(json.dumps([p.as_dict() for p in picks], ensure_ascii=False, indent=2))
        return
    for i, pick in enumerate(picks, start=1):
        a = pick.accord
        print(f"{i}. {a.name_ko} ({a.name_en}) — {pick.score:.0f}점 · 조화 {pick.harmony:.2f}")
        print(f"   {a.tagline}")
        for reason in pick.reasons:
            print(f"   · {reason}")
        print("   배합:")
        for mid, share in a.materials.items():
            m = molecule.get(mid)
            print(f"     {share:5.1f}%  {m.name_ko:16s} [{NOTE_LABELS_KO[m.note]}] {m.descriptor_ko}")
        print(f"   제형 힌트: {studio.get_product_type(pick.product_hint).name_ko}")
        for w in pick.warnings:
            print(f"   ! {w}")
        print()


def _plot_formats(text: str) -> list[str]:
    formats = [f.strip().lower().lstrip(".") for f in str(text or "").split(",") if f.strip()]
    for fmt in formats:
        if fmt not in figures.FIGURE_FORMATS:
            raise SystemExit(
                f"unsupported plot format {fmt!r}; choose from {', '.join(figures.FIGURE_FORMATS)}"
            )
    return formats or list(figures.FIGURE_FORMATS)


def _export_plots(args: argparse.Namespace, *, formula=None, sweep=None, analysis=None) -> None:
    """Write the optional publication figures (matplotlib extra) to ``--plots-dir``."""
    if not getattr(args, "plots_dir", None):
        return
    try:
        artifacts = figures.export_figures(
            args.plots_dir, formula=formula, sweep=sweep, analysis=analysis,
            formats=_plot_formats(getattr(args, "plot_format", "svg,png,pdf")),
            dpi=int(getattr(args, "plot_dpi", figures.DEFAULT_DPI)),
            lang=getattr(args, "plot_lang", "ko"),
        )
    except figures.FigureBackendError as exc:
        raise SystemExit(str(exc)) from exc
    for artifact in artifacts:
        paths = ", ".join(str(p) for p in artifact.paths.values())
        print(f"그림 저장: {artifact.name} — {paths}")


def _add_plot_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--plots-dir", default=None, help="출판용 그림(SVG·PNG·PDF)을 저장할 폴더 (matplotlib 선택 의존성)")
    p.add_argument("--plot-format", default="svg,png,pdf", help="그림 형식 (기본 svg,png,pdf)")
    p.add_argument("--plot-lang", default="ko", choices=list(figures.SUPPORTED_LANGS), help="그림 제목·축·캡션 언어")
    p.add_argument("--plot-dpi", type=int, default=figures.DEFAULT_DPI, help=f"PNG 해상도 (기본 {figures.DEFAULT_DPI})")


def cmd_formulate(args: argparse.Namespace) -> None:
    accord = _parse_accord(args.accord) if args.accord else None
    if accord is None:
        picks = recommender.recommend(
            mood=args.mood, season=args.season, space=args.space, style=args.style, limit=1
        )
        accord = picks[0].accord.materials
        print(f"# 조건에 맞는 아코드 '{picks[0].accord.name_ko}'로 계산합니다")
    formula = studio.formulate(args.product, args.volume, args.load, accord)
    if args.json:
        print(exporter.formula_to_json(formula))
    elif args.md:
        print(exporter.formula_to_markdown(formula), end="")
    else:
        print(f"{formula.product_type.name_ko} {formula.volume_ml:g} mL · 부향률 {formula.load_pct:g}% "
              f"(완성품 {formula.finished_load_pct_ww:.2f}% w/w) · 총 {formula.total_mass_g:.2f} g")
        print(f"{'원료':16s} {'비중':>6s} {'mL':>7s} {'g':>7s} {'완성품%':>9s} {'상한%':>6s}  판정")
        for r in formula.rows:
            print(f"{r.name_ko:16s} {r.share_pct:6.1f} {r.volume_ml:7.3f} {r.mass_g:7.3f} "
                  f"{r.finished_pct_ww:9.3f} {r.cap_pct:6.1f}  {r.status}")
        print("캐리어:")
        for c in formula.carrier_rows:
            print(f"  {c['name']:24s} {c['volume_ml']:7.3f} mL  {c['mass_g']:7.3f} g")
        for w in formula.warnings:
            print(f"! {w}")
        diag = studio.balance_diagnosis(formula)
        print(f"\n노트 균형: 탑 {diag['note_share_pct']['top']:.1f}% · "
              f"미들 {diag['note_share_pct']['middle']:.1f}% · 베이스 {diag['note_share_pct']['base']:.1f}% "
              f"(상한 여유 {diag['headroom_pct']:.1f}%, 이 조성의 최대 부향률 {diag['load_ceiling_pct']:g}%)")
        for text in diag["suggestions"]:
            print(f"→ {text}")
    if args.out:
        path = exporter.write_recipe(formula, args.out)
        print(f"저장: {path}")
    _export_plots(args, formula=formula)


def cmd_demo(args: argparse.Namespace) -> None:
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    picks = recommender.recommend(mood="calm", season="autumn", space="study", style="green", limit=2)
    for i, pick in enumerate(picks, start=1):
        formula = studio.formulate(pick.product_hint, 100, None, pick.accord.materials)
        for suffix in (".csv", ".json", ".xlsx"):
            exporter.write_recipe(formula, outdir / f"olfactra_demo_{i}_{pick.accord.id}{suffix}")
        print(f"{pick.accord.name_ko}: {formula.status} · {len(formula.warnings)} warnings")
    (outdir / "molecules.csv").write_text(exporter.molecule_table_csv(), encoding="utf-8-sig")
    (outdir / "atlas.csv").write_text(exporter.atlas_table_csv(), encoding="utf-8-sig")
    print(f"demo files written to {outdir}")


def cmd_compare(args: argparse.Namespace) -> None:
    from . import recommender

    # a bare accord id keeps the preset's own product hint unless one is given
    formula_a, label_a = compare.resolve_side(
        args.a, args.product_a, args.volume_a, args.load_a, fallback_label="A")
    formula_b, label_b = compare.resolve_side(
        args.b, args.product_b, args.volume_b, args.load_b, fallback_label="B")
    if args.name_a:
        label_a = args.name_a
    if args.name_b:
        label_b = args.name_b
    result = compare.compare_formulas(formula_a, formula_b, label_a=label_a, label_b=label_b)

    if args.json:
        print(json.dumps(result.as_dict(), ensure_ascii=False, indent=2))
    else:
        pa, pb = result.profile("a"), result.profile("b")
        print(f"A: {label_a} — {formula_a.product_type.name_ko} {formula_a.volume_ml:g} mL, "
              f"부향률 {formula_a.load_pct:g}% · 판정 {formula_a.status}")
        print(f"B: {label_b} — {formula_b.product_type.name_ko} {formula_b.volume_ml:g} mL, "
              f"부향률 {formula_b.load_pct:g}% · 판정 {formula_b.status}")
        print()
        print(f"{'지표':24s} {'A':>12s} {'B':>12s}")
        for key, label, digits in (
            ("mean_mw", "평균 분자량", 2),
            ("mean_logp", "평균 LogP", 2),
            ("mean_tpsa", "평균 TPSA", 1),
            ("finished_load_pct_ww", "완성품 부향률 %", 2),
            ("headroom_pct", "상한 여유분 %", 1),
        ):
            print(f"{label:24s} {pa[key]:12.{digits}f} {pb[key]:12.{digits}f}")
        for note in molecule.NOTES:
            print(f"{NOTE_LABELS_KO[note] + ' 노트 %':24s} "
                  f"{pa['note_share_pct'][note]:12.1f} {pb['note_share_pct'][note]:12.1f}")
        print()
        for line in result.summary_ko():
            print(f"· {line}")
    if args.out:
        out = Path(args.out)
        if out.suffix.lower() == ".json":
            out.write_text(json.dumps(result.as_dict(), ensure_ascii=False, indent=2),
                           encoding="utf-8")
        else:
            out.write_text(compare.markdown(result), encoding="utf-8")
        print(f"저장: {out}")


def cmd_gcms(args: argparse.Namespace) -> None:
    if args.demo:
        match = next((e for e in gcms.examples() if e["id"] == args.demo), None)
        if match is None:
            ids = ", ".join(e["id"] for e in gcms.examples())
            raise SystemExit(f"unknown demo {args.demo!r}; choose from {ids}")
        path = match["path"]
    elif args.path:
        path = args.path
    else:
        print("내장 예시:")
        for e in gcms.examples():
            print(f"  {e['id']:10s} {e.get('label', '')} — {e['components']}성분 ({e['file']})")
        print("\n사용: python -m olfactra_core gcms <composition.csv|.json> 또는 --demo <id>")
        return

    analysis = gcms.analyze(path, product_type=args.product, volume_ml=args.volume,
                            load_pct=args.load, label=args.name or "", column=args.column)
    if args.json:
        print(analysis.to_json())
    elif args.md:
        print(analysis.markdown(), end="")
    else:
        cov = analysis.coverage
        print(f"{analysis.dataset.label} — {analysis.dataset.basis_label_ko} · "
              f"성분 {cov['components_total']}종")
        print(f"매칭 {cov['components_matched']}종 ({cov['matched_pct_count']:.1f}%) · "
              f"매칭 면적 {cov['matched_area_pct']:.1f}% · 미매칭 {cov['components_unmatched']}종")
        ri = analysis.ri_summary
        if ri.get("checked"):
            counts = ri["counts"]
            print(f"RI 교차 검증 ({ri['column_label_ko']}): 확인 {ri['checked']}종 — "
                  f"일치 {counts['verified']} · 주의 {counts['caution']} · "
                  f"불일치 {counts['mismatch']} · 문헌값 없음 {counts['no_ref']} · "
                  f"RI 후보 피크 {ri['candidate_peaks']}종")
        elif cov.get("components_with_ri"):
            print("RI 교차 검증: RI 값은 있으나 매칭된 성분이 없어 판정하지 않았습니다.")
        print(f"{'성분':22s} {'%':>7s} {'매칭':18s} {'방법':8s} 노트")
        for m in analysis.matches:
            if m.matched:
                mol = molecule.get(m.molecule_id)
                print(f"{m.component.name[:22]:22s} {m.component.value_pct:7.2f} "
                      f"{mol.name_ko[:18]:18s} {gcms._METHOD_LABEL_KO[m.method]:8s} "
                      f"{NOTE_LABELS_KO[mol.note]}")
            else:
                print(f"{m.component.name[:22]:22s} {m.component.value_pct:7.2f} {'—':18s} {'미매칭':8s} —")
        if analysis.shares:
            comp = analysis.composition
            fams = ", ".join(f"{f['label']} {f['relative_pct']:.0f}%" for f in comp["families"][:5])
            print(f"\n향조 재구성: {fams}")
            print(f"노트 분포: 탑 {comp['note_share_pct']['top']:.1f}% · "
                  f"미들 {comp['note_share_pct']['middle']:.1f}% · 베이스 {comp['note_share_pct']['base']:.1f}% · "
                  f"평균 휘발성 {comp['mean_volatility']:.3f}")
            print(f"STUDIO: {analysis.product_type.name_ko} {analysis.volume_ml:g} mL · "
                  f"부향률 {analysis.load_pct:g}% · 판정 {studio.status_ko(analysis.formula.status)} · "
                  f"여유 {analysis.diagnosis['headroom_pct']:.1f}%")
            for text in analysis.diagnosis["suggestions"]:
                print(f"→ {text}")
        for w in analysis.warnings:
            print(f"! {w}")
        if args.studio and analysis.shares:
            f = analysis.to_studio_formula()
            print(f"\n[STUDIO 배합표] {f.product_type.name_ko} {f.volume_ml:g} mL · "
                  f"부향률 {f.load_pct:g}% (완성품 {f.finished_load_pct_ww:.2f}% w/w)")
            for r in f.rows:
                print(f"  {r.name_ko:20s} {r.share_pct:6.1f}%  {r.mass_g:7.3f} g  "
                      f"완성품 {r.finished_pct_ww:.4f}% ({studio.status_ko(r.status)})")
    if args.out:
        path_out = exporter.write_gcms(analysis, args.out)
        print(f"저장: {path_out}")
    _export_plots(args, formula=analysis.formula if analysis.shares else None, analysis=analysis)


def cmd_sensitivity(args: argparse.Namespace) -> None:
    accord = _parse_accord(args.accord) if args.accord else None
    if accord is None:
        picks = recommender.recommend(
            mood=args.mood, season=args.season, space=args.space, style=args.style, limit=1
        )
        accord = picks[0].accord.materials
        print(f"# 조건에 맞는 아코드 '{picks[0].accord.name_ko}'로 계산합니다")
    loads = [float(x) for x in args.loads.split(",") if x.strip()] if args.loads else None
    sweep = sensitivity.load_sweep(accord, scenarios=args.scenario, loads=loads)
    mat = sensitivity.material_sensitivity(
        accord, scenario=args.scenario or "skin_edp", load_pct=args.load, delta_pct=args.delta,
    )
    payload = {"schema_version": sensitivity.SCHEMA_VERSION, "load_sweep": sweep, "material": mat}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print("부향률 스윕 — 세 노선 (휴리스틱 안전 게이트, IFRA 인증 아님)")
        for s in sweep["scenarios"]:
            tp = s["transition_points"]
            ok_text = f"{tp['ok_to_caution']:g}%" if tp["ok_to_caution"] is not None else "없음"
            over_text = f"{tp['caution_to_over']:g}%" if tp["caution_to_over"] is not None else "없음"
            print(f"\n[{s['label_ko']}] 최대 부향률 {s['max_load_pct']:g}% · 주의 전환 {ok_text} · "
                  f"상한 초과 전환 {over_text} · 제약 원료 {s['bottleneck_material'] or '—'}")
            print(f"  {'부향률':>6s} {'판정':>6s} {'사용률':>8s} {'여유%':>7s}  제약 원료")
            for p in s["points"]:
                print(f"  {p['load_pct']:6g} {p['status_ko']:>6s} {p['max_cap_ratio']:8.3f} "
                      f"{p['headroom_pct']:7.1f}  {p['bottleneck_material'] or '—'}")
        print(f"\n{sweep['summary']['summary_ko']}")
        print(f"! {sweep['boundary_ko']}")
        print(f"\n원료 민감도 — {mat['scenario_label_ko']} {mat['load_pct']:g}% · ±{mat['delta_pct']:g}%p "
              f"(기준 최대 사용률 {mat['base']['max_cap_ratio']:.3f} · 여유 {mat['base']['headroom_pct']:.1f}%)")
        print(f"  {'원료':16s} {'비중%':>6s} {'Δ사용률(+)':>10s} {'Δ여유(+)':>9s} {'Δ탑':>7s} {'Δ미들':>7s} {'Δ베이스':>7s} "
              f"{'ΔMW':>7s} {'ΔLogP':>7s} {'ΔTPSA':>7s} {'Δ휘발':>8s}")
        for row in mat["rows"][:15]:
            plus = row.get("plus")
            if not plus:
                continue
            d = plus["delta"]
            print(f"  {row['name_ko'][:16]:16s} {row['share_pct']:6.1f} {d['max_cap_ratio']:+10.3f} "
                  f"{d['headroom_pct']:+9.1f} {d['note_share_pct']['top']:+7.2f} "
                  f"{d['note_share_pct']['middle']:+7.2f} {d['note_share_pct']['base']:+7.2f} "
                  f"{d['mean_mw']:+7.2f} {d['mean_logp']:+7.2f} {d['mean_tpsa']:+7.2f} "
                  f"{d['mean_volatility']:+8.4f}")
        print(f"! {mat['boundary_ko']}")
    if args.out:
        out = Path(args.out)
        if out.suffix.lower() == ".json":
            out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        elif out.suffix.lower() in (".md", ".markdown"):
            lines = ["# OLFACTRA — 부향률 스윕 · 원료 민감도", "",
                     f"- 스윕 부향률: {', '.join(f'{x:g}' for x in sweep['loads'])} %",
                     "", "## 부향률 스윕", "",
                     "| 노선 | 최대 부향률 % | 주의 전환 % | 초과 전환 % | 제약 원료 |",
                     "| --- | ---: | ---: | ---: | --- |"]
            for s in sweep["scenarios"]:
                tp = s["transition_points"]
                ok_text = f"{tp['ok_to_caution']:g}" if tp["ok_to_caution"] is not None else "—"
                over_text = f"{tp['caution_to_over']:g}" if tp["caution_to_over"] is not None else "—"
                lines.append(f"| {s['label_ko']} | {s['max_load_pct']:g} | {ok_text} | {over_text} | "
                             f"{s['bottleneck_material'] or '—'} |")
            lines += ["", sweep["summary"]["summary_ko"], "", "## 원료 민감도", "",
                      f"기준: {mat['scenario_label_ko']} {mat['load_pct']:g}% · ±{mat['delta_pct']:g}%p", "",
                      "| 원료 | 비중 % | Δ상한 사용률 (+/−) | Δ상한 여유 %p (+/−) |",
                      "| --- | ---: | --- | --- |"]
            for row in mat["rows"]:
                if not row.get("plus"):
                    continue
                dp = row["plus"]["delta"]
                dm = row["minus"]["delta"] if row.get("minus") else None
                minus_text = f"{dm['max_cap_ratio']:+.3f}" if dm else "—"
                minus_head = f"{dm['headroom_pct']:+.1f}" if dm else "—"
                lines.append(f"| {row['name_ko']} ({row['name']}) | {row['share_pct']:g} | "
                             f"{dp['max_cap_ratio']:+.3f} / {minus_text} | "
                             f"{dp['headroom_pct']:+.1f} / {minus_head} |")
            lines += ["", f"> {sweep['boundary_ko']}", "", f"> {mat['boundary_ko']}", ""]
            out.write_text("\n".join(lines), encoding="utf-8")
        else:
            raise SystemExit(f"unsupported sensitivity format {out.suffix!r}; use .json or .md")
        print(f"저장: {out}")
    _export_plots(args, sweep=sweep)


def cmd_scenarios(args: argparse.Namespace) -> None:
    accord = _parse_accord(args.accord) if args.accord else None
    if accord is None:
        picks = recommender.recommend(
            mood=args.mood, season=args.season, space=args.space, style=args.style, limit=1
        )
        accord = picks[0].accord.materials
        print(f"# 조건에 맞는 아코드 '{picks[0].accord.name_ko}'로 계산합니다")
    result = studio.evaluate_scenarios(accord)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"{'노선':22s} {'부향률':>6s} {'판정':>6s} {'여유%':>7s} {'최대부향률':>8s}  노트 범위 밖")
        for s in result["scenarios"]:
            print(f"{s['label_ko']:22s} {s['load_pct']:6.1f} {s['status_ko']:>6s} "
                  f"{s['headroom_pct']:7.1f} {s['max_load_pct']:8.1f}  "
                  f"{', '.join(s['outside_bands']) or '—'}")
        print(f"\n{result['summary']['summary_ko']}")
        print(f"! {result['boundary_ko']}")
    if args.out:
        out = Path(args.out)
        if out.suffix.lower() == ".json":
            out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        elif out.suffix.lower() in (".md", ".markdown"):
            lines = ["# OLFACTRA — 다중 노선 비교", "", result["summary"]["summary_ko"], "",
                     "| 노선 | IFRA 참고 | 제형 | 부향률 % | 판정 | 상한 여유 % | 최대 부향률 % |",
                     "| --- | --- | --- | ---: | --- | ---: | ---: |"]
            for s in result["scenarios"]:
                lines.append(
                    f"| {s['label_ko']} | {s['ifra_category']} | {s['product_type_name_ko']} | "
                    f"{s['load_pct']:g} | {s['status_ko']} | {s['headroom_pct']:.1f} | {s['max_load_pct']:g} |"
                )
            lines += ["", f"> {result['boundary_ko']}", ""]
            out.write_text("\n".join(lines), encoding="utf-8")
        else:
            raise SystemExit(f"unsupported scenarios format {out.suffix!r}; use .json or .md")
        print(f"저장: {out}")


def cmd_provenance(args: argparse.Namespace) -> None:
    items = provenance.by_kind(args.kind) if args.kind else list(provenance.indicators())
    if args.json:
        print(json.dumps([i.as_dict() for i in items], ensure_ascii=False, indent=2))
        return
    for ind in items:
        print(f"[{provenance.KINDS[ind.kind]}] {ind.label_ko} ({ind.unit})")
        print(f"    방법: {ind.formula}")
        print(f"    근거: {ind.basis_ko}")
        print(f"    경계: {ind.boundary_ko}")
        print(f"    참고: {', '.join(r.label for r in ind.references)}")
        print()


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="olfactra", description="OLFACTRA Core — The Intelligence of Scent")
    p.add_argument("--version", action="version", version=f"olfactra {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    a = sub.add_parser("atlas", help="역사·원료 아카이브")
    a.add_argument("query", nargs="?", default=None)
    a.add_argument("--category", default=None, choices=sorted(atlas.CATEGORIES))
    a.add_argument("--json", action="store_true")
    a.set_defaults(func=cmd_atlas)

    m = sub.add_parser("molecule", help="분자 라이브러리")
    m.add_argument("query", nargs="?", default=None)
    m.add_argument("--similar", default=None, help="이 분자와 향조가 비슷한 분자 찾기")
    m.add_argument("--top", type=int, default=5)
    m.add_argument("--json", action="store_true")
    m.set_defaults(func=cmd_molecule)

    r = sub.add_parser("recommend", help="기분·계절·공간·스타일 기반 아코드 추천")
    r.add_argument("--mood", choices=sorted(recommender.MOODS))
    r.add_argument("--season", choices=sorted(recommender.SEASONS))
    r.add_argument("--space", choices=sorted(recommender.SPACES))
    r.add_argument("--style", choices=sorted(recommender.STYLES))
    r.add_argument("--limit", type=int, default=3)
    r.add_argument("--json", action="store_true")
    r.set_defaults(func=cmd_recommend)

    f = sub.add_parser("formulate", help="배합 계산 + 안전 판정")
    f.add_argument("--product", default="edp", help=", ".join(studio.PRODUCT_TYPES))
    f.add_argument("--volume", type=float, default=50.0)
    f.add_argument("--load", type=float, default=None)
    f.add_argument("--accord", default=None, help="'linalool=40,geraniol=30,cedrol=30'")
    f.add_argument("--mood", choices=sorted(recommender.MOODS))
    f.add_argument("--season", choices=sorted(recommender.SEASONS))
    f.add_argument("--space", choices=sorted(recommender.SPACES))
    f.add_argument("--style", choices=sorted(recommender.STYLES))
    f.add_argument("--out", default=None, help="recipe.csv | .json | .xlsx | .md")
    f.add_argument("--json", action="store_true", help="JSON bundle (schema 0.6.0)")
    f.add_argument("--md", action="store_true", help="print the Markdown report")
    _add_plot_args(f)
    f.set_defaults(func=cmd_formulate)

    c = sub.add_parser("compare", help="두 배합 비교 (노트·물성·안전 여유분)")
    c.add_argument("--a", required=True, help="아코드 id 또는 'linalool=40,cedrol=60'")
    c.add_argument("--b", required=True, help="아코드 id 또는 'linalool=40,cedrol=60'")
    c.add_argument("--product-a", default=None)
    c.add_argument("--product-b", default=None)
    c.add_argument("--volume-a", type=float, default=50.0)
    c.add_argument("--volume-b", type=float, default=50.0)
    c.add_argument("--load-a", type=float, default=None)
    c.add_argument("--load-b", type=float, default=None)
    c.add_argument("--name-a", default=None)
    c.add_argument("--name-b", default=None)
    c.add_argument("--json", action="store_true")
    c.add_argument("--out", default=None, help="compare.md | compare.json")
    c.set_defaults(func=cmd_compare)

    g = sub.add_parser("gcms", help="GC-MS 조성 분석 (매칭·재구성·안전 게이트)")
    g.add_argument("path", nargs="?", default=None, help="조성표 .csv/.tsv/.json 경로")
    g.add_argument("--demo", default=None, help="내장 예시 id (hinoki, lavender)")
    g.add_argument("--product", default="edp", help=", ".join(studio.PRODUCT_TYPES))
    g.add_argument("--volume", type=float, default=50.0)
    g.add_argument("--load", type=float, default=None)
    g.add_argument("--name", default=None, help="시료 이름")
    g.add_argument("--json", action="store_true", help="JSON 번들 (schema 0.6.0)")
    g.add_argument("--md", action="store_true", help="Markdown 보고서")
    g.add_argument("--studio", action="store_true", help="매칭 조성을 STUDIO 배합표로 출력")
    g.add_argument("--column", default="db5", choices=sorted(retention.COLUMN_ORDER),
                   help="입력 RI 열의 컬럼 상: db5(비극성) | wax(극성)")
    g.add_argument("--out", default=None, help="report.md | report.json | report.xlsx")
    _add_plot_args(g)
    g.set_defaults(func=cmd_gcms)

    sc = sub.add_parser("scenarios", help="같은 조성을 피부·공간 디퓨징·산림 시향으로 일괄 평가")
    sc.add_argument("--accord", default=None, help="'linalool=40,cedrol=30,limonene=30' (없으면 추천 아코드)")
    sc.add_argument("--mood", choices=sorted(recommender.MOODS))
    sc.add_argument("--season", choices=sorted(recommender.SEASONS))
    sc.add_argument("--space", choices=sorted(recommender.SPACES))
    sc.add_argument("--style", choices=sorted(recommender.STYLES))
    sc.add_argument("--json", action="store_true")
    sc.add_argument("--out", default=None, help="scenarios.json | scenarios.md")
    sc.set_defaults(func=cmd_scenarios)

    sn = sub.add_parser("sensitivity", help="부향률 스윕·판정 전환 임계 부향률·원료 민감도 (±%p)")
    sn.add_argument("--accord", default=None, help="'linalool=40,cedrol=30,limonene=30' (없으면 추천 아코드)")
    sn.add_argument("--mood", choices=sorted(recommender.MOODS))
    sn.add_argument("--season", choices=sorted(recommender.SEASONS))
    sn.add_argument("--space", choices=sorted(recommender.SPACES))
    sn.add_argument("--style", choices=sorted(recommender.STYLES))
    sn.add_argument("--scenario", default=None,
                    help="스윕할 노선 하나 (skin_edp | ambient | forest) — 없으면 세 노선 모두")
    sn.add_argument("--load", type=float, default=15.0, help="원료 민감도 기준 부향률 %% (기본 15)")
    sn.add_argument("--delta", type=float, default=1.0, help="원료 1종 섭동 %%p (기본 1)")
    sn.add_argument("--loads", default=None, help="부향률 격자 (예: 0.5,1,2,5,10,15,20,25,30,40)")
    sn.add_argument("--json", action="store_true")
    sn.add_argument("--out", default=None, help="sensitivity.json | sensitivity.md")
    _add_plot_args(sn)
    sn.set_defaults(func=cmd_sensitivity)

    pv = sub.add_parser("provenance", help="지표 정의·출처·경계 레지스트리")
    pv.add_argument("--kind", default=None, choices=sorted(provenance.KINDS))
    pv.add_argument("--json", action="store_true")
    pv.set_defaults(func=cmd_provenance)

    d = sub.add_parser("demo", help="예시 레시피 파일 생성")
    d.add_argument("--out", default="olfactra-demo")
    d.set_defaults(func=cmd_demo)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
