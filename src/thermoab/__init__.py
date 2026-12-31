"""ThermoAb: First-principles biophysical + gated-AI antibody developability engine."""

from .numbering import ChainRegions, infer_light_isotype, segment_vh, segment_vl
from .physics_seq import isoelectric_point, net_charge, score_antibody_seq

__version__ = "0.2.0"

__all__ = [
    "__version__",
    "ChainRegions",
    "infer_light_isotype",
    "segment_vh",
    "segment_vl",
    "net_charge",
    "isoelectric_point",
    "score_antibody_seq",
    "score_antibody_3d",
]


def score_antibody_3d(pdb_path):
    """Lazily import NumPy/SciPy 3D structural scorer so 1D physics stays zero-dependency."""
    from .physics_3d import score_antibody_3d as _score_3d

    return _score_3d(pdb_path)
