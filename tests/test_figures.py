"""Optional publication figures (v0.6.0) — matplotlib extra."""
from __future__ import annotations

import sys

import pytest

from olfactra_core import figures, gcms, sensitivity, studio

ACCORD = {"alpha-pinene": 30.0, "limonene": 20.0, "linalool": 30.0, "cedrol": 20.0}


@pytest.fixture(scope="module")
def formula():
    return studio.formulate("edp", 50.0, 15.0, ACCORD)


@pytest.fixture(scope="module")
def sweep():
    return sensitivity.load_sweep(ACCORD)


@pytest.fixture(scope="module")
def analysis():
    return gcms.analyze("examples/gcms_hinoki.csv", product_type="reed_diffuser",
                        volume_ml=100, load_pct=20)


def test_figure_backend_missing_raises_a_guided_error(monkeypatch):
    monkeypatch.setitem(sys.modules, "matplotlib", None)
    assert figures.figure_backend_available() is False
    with pytest.raises(figures.FigureBackendError) as exc:
        figures._plt()
    assert "figures" in str(exc.value) and "matplotlib" in str(exc.value)


def test_export_without_matplotlib_raises_but_core_still_works(monkeypatch, tmp_path, formula):
    monkeypatch.setattr(figures, "_plt", lambda: (_ for _ in ()).throw(
        figures.FigureBackendError("no matplotlib")))
    with pytest.raises(figures.FigureBackendError):
        figures.export_figures(tmp_path, formula=formula)
    # core analysis never needs the backend
    assert studio.formulate("edp", 50, 15, ACCORD).status in {"ok", "caution", "over"}


def test_export_three_figures_in_three_formats(tmp_path, formula, sweep, analysis):
    pytest.importorskip("matplotlib")
    arts = figures.export_figures(tmp_path, formula=formula, sweep=sweep, analysis=analysis,
                                  lang="ko", dpi=120)
    assert [a.name for a in arts] == ["load_sweep", "note_pyramid", "gcms_profile"]
    for art in arts:
        assert set(art.paths) == {"svg", "png", "pdf"}
        assert art.svg.startswith(b"<") and b"<svg" in art.svg[:400]
        assert art.png.startswith(b"\x89PNG\r\n\x1a\n")
        assert art.pdf.startswith(b"%PDF")
        for path in art.paths.values():
            assert path.exists() and path.stat().st_size > 1000
        # deterministic metadata: no timestamps or creator strings in the PDF
        assert b"CreationDate" not in art.pdf and b"Creator" not in art.pdf
        assert art.meta["dpi"] == 120 and art.meta["lang"] == "ko"
        assert art.caption


def test_figures_are_byte_reproducible(tmp_path, formula, sweep, analysis):
    pytest.importorskip("matplotlib")
    a = tmp_path / "a"
    b = tmp_path / "b"
    first = figures.export_figures(a, formula=formula, sweep=sweep, analysis=analysis, dpi=110)
    second = figures.export_figures(b, formula=formula, sweep=sweep, analysis=analysis, dpi=110)
    for x, y in zip(first, second):
        assert x.svg == y.svg
        assert x.pdf == y.pdf
        assert x.png == y.png
    # svg keeps text as text (journal requirement) with salted ids
    assert b'id="' in first[0].svg


def test_language_and_formats_are_respected(tmp_path, formula, sweep, analysis):
    pytest.importorskip("matplotlib")
    ko = figures.export_figures(tmp_path / "ko", formula=formula, sweep=sweep, analysis=analysis,
                                formats=["svg"], lang="ko")
    en = figures.export_figures(tmp_path / "en", formula=formula, sweep=sweep, analysis=analysis,
                                formats=["svg"], lang="en")
    assert all(set(a.paths) == {"svg"} for a in ko + en)
    assert "휴리스틱" in ko[0].caption
    assert "heuristic" in en[0].caption
    assert en[0].svg != ko[0].svg
    with pytest.raises(ValueError):
        figures.export_figures(tmp_path, formula=formula, lang="jp")
    with pytest.raises(ValueError):
        figures.export_figures(tmp_path, formula=formula, formats=["gif"])
    with pytest.raises(ValueError):
        figures.export_figures(tmp_path, formula=formula, names=["unknown"])


def test_missing_inputs_are_skipped_unless_strict(tmp_path, formula):
    pytest.importorskip("matplotlib")
    arts = figures.export_figures(tmp_path, formula=formula, formats=["svg"], dpi=100)
    assert [a.name for a in arts] == ["load_sweep", "note_pyramid"]
    assert not (tmp_path / "olfactra_gcms_profile.svg").exists()
    with pytest.raises(ValueError):
        figures.export_figures(tmp_path, formula=formula, formats=["svg"], names=["gcms_profile"], strict=True)


def test_gcms_profile_without_ri_still_renders(tmp_path):
    pytest.importorskip("matplotlib")
    analysis = gcms.analyze("Compound,Area %\nLinalool,100\n")
    arts = figures.export_figures(tmp_path, analysis=analysis, names=["gcms_profile"], formats=["svg"])
    assert len(arts) == 1 and arts[0].meta["ri_checked"] == 0
    assert arts[0].meta["matched_area_pct"] == 100.0


def test_artifact_manifest_lists_paths(tmp_path, formula):
    pytest.importorskip("matplotlib")
    art = figures.note_pyramid_figure(formula, dpi=100)
    art.write(tmp_path, formats=["svg", "pdf"])
    manifest = art.to_manifest()
    assert manifest["name"] == "note_pyramid"
    assert set(manifest["files"]) == {"svg", "pdf"}
    assert "png" not in manifest["files"]
    assert manifest["bytes"]["svg"] == len(art.svg) and manifest["bytes"]["svg"] > 0
    assert manifest["shares"]["top"] + manifest["shares"]["middle"] + manifest["shares"]["base"] == pytest.approx(100.0, abs=0.05)
