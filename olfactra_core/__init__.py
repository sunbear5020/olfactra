"""OLFACTRA — The Intelligence of Scent (Core).

Clean-room, MIT-licensed fragrance intelligence: an atlas of scent history, a
public molecule library, a dilution studio with a safety gate and a note-balance
diagnosis, an interpretable accord recommender, and (0.3.0) a GC-MS composition
reader that rebuilds a measured chromatogram as a blend.

    >>> from olfactra_core import recommender, studio
    >>> top = recommender.recommend(mood="calm", space="study", style="green")[0]
    >>> f = studio.formulate(top.product_hint, 50, 20, top.accord.materials)
    >>> f.status in {"ok", "caution", "over"}
    True
    >>> from olfactra_core import gcms
    >>> gcms.analyze(examples_path).coverage["matched_area_pct"] > 0  # doctest: +SKIP

Science boundary: OLFACTRA proposes candidate combinations from public molecule
and odour data. It does not predict how a blend will smell; it supports, and is
meant to be checked by, real perfumery and GC-MS validation.
"""
from __future__ import annotations

__version__ = "0.3.0"
__license__ = "MIT"
__copyright__ = "Copyright (c) 2026 FEI · HEL Lab, Gyeongsang National University"

from . import (  # noqa: E402
    atlas, compare, descriptors, docking, exporter, gcms, molecule, provenance, pyrfume,
    recommender, structure3d, studio,
)

__all__ = [
    "__version__",
    "atlas",
    "compare",
    "descriptors",
    "provenance",
    "docking",
    "molecule",
    "pyrfume",
    "structure3d",
    "studio",
    "recommender",
    "exporter",
    "gcms",
]
