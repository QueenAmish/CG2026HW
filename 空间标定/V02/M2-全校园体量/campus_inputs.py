"""Read the locked registrations, botanical references and original map features."""

import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
V02 = HERE.parent
PROJECT = V02.parents[1]
sys.path[:0] = [str(V02 / "M2-B3-B1"), str(V02 / "M2-B3-B1.2")]
from prepare_prototype import (DEM, load_project, local_xy, protected_inputs, read_json, source_vectors, to_utm)
from terrain_surface import HeightField, mesh_on_ground, parts, projected_mesh_area, triangles_by_native_grid
from terrain_contact import positive_integrals, xy_area_batch
from geometry_mesh import build_mesh

HEIGHT_PLAN = V02 / "M2-B2" / "results" / "display_preview.json"
DECISION = V02 / "样板区选区决策.json"
BLENDER = Path("C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
PILOT_WALK = V02 / "M2-B3-B1.3" / "挖填平衡与环境试验.json"


def digest(path):
    with Path(path).open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def save_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def input_lock():
    paths = (DECISION, PILOT_WALK, HERE / "体量参数.json", HERE / "开放植被来源.json",
             V02 / "M2-B3-A" / "数据来源.json", V02 / "M2-B3-B1" / "terrain_surface.py",
             V02 / "M2-B3-B1" / "prepare_prototype.py", V02 / "M2-B3-B1" / "blender_prototype.py",
             V02 / "M2-B3-B1.2" / "terrain_contact.py", V02 / "M2-B1" / "registry.py",
             V02 / "M2-B1" / "inputs.lock.json", V02 / "M2-B2" / "registry_input.py")
    return protected_inputs() | {p.relative_to(PROJECT).as_posix(): digest(p) for p in paths}
