"""Use the same native terrain and signed volume kernels as the reviewed prototypes."""

import sys
from pathlib import Path

V02 = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(V02 / "M2-B3-B1"), str(V02 / "M2-B3-B1.2")]
from terrain_surface import HeightField, mesh_on_ground
from terrain_contact import positive_integrals, xy_area_batch
