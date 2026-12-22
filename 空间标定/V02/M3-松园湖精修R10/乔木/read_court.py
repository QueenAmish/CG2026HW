"""Recover the existing Shansi Hall court plant beds from the saved R09 meshes."""

import json
from pathlib import Path

import bpy


def main():
    output = Path(__file__).resolve().parent / "court_support.json"
    rows = []
    for obj in bpy.context.scene.objects:
        component = obj.get("component_role", "")
        if "court.planting_bed" not in obj.name and "court.planting_bed" not in component:
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        vertices = [list(obj.matrix_world @ vert.co) for vert in mesh.vertices]
        top_tris = [list(face.vertices) for face in mesh.loop_triangles if face.normal.z > 0.4]
        rows.append({"name": obj.name, "vertices": vertices, "top_triangles": top_tris})
    if len(rows) != 5:
        raise RuntimeError(f"Expected five saved court bed objects, found {len(rows)}")
    output.write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
