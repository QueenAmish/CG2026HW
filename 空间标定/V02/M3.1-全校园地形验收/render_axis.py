"""Render the campus and comparison views directly from the R05 saved scene."""

import argparse
from pathlib import Path
import sys

import bpy


ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "共用")]
from blender_axis import BLEND, read, write, sha
from blender_campus_environment import attach, overlap
import render_campus_environment as common


common.BLEND = BLEND


class Views(common.Views):
    def __init__(self, root):
        self.root = root
        self.cameras = read(root / "全校园机位.json")
        saved = read(root / "R05场景装配索引.json")
        self.index = saved["render_spatial_index"]
        self.overrides = saved["local_exterior_overrides"]
        self.assets = {}
        for item in read(root / "建筑装配清单.json")["detailed"]:
            part = item["part_id"]
            if part[-6:] in self.overrides:
                continue
            row = read(root / "装配记录" / (part[-6:] + ".json"))
            a, b = row["bounds_xyz"]
            self.assets[part] = (item["asset"], row["exterior"], (a[0], a[1], b[0], b[1]))
        self.rendered = {}
        self.vision = root / "预览"

    def scope(self, domain, trees, east_trees, all_terrain=False, volumes=False, camera_name=None):
        chosen = super().scope(domain, trees, east_trees, all_terrain, volumes, camera_name)
        nearby = [r for r in self.overrides.values() if not volumes and overlap(r["bounds"], domain)]
        if nearby:
            with bpy.data.libraries.load(str(self.root / BLEND), link=False) as (src, dst):
                dst.collections = [item["name"] for item in nearby]
            group = attach(self.scene.collection, "R05 · 场地接点")
            for collection in dst.collections:
                group.children.link(collection)
                chosen.append(collection.get("part_id"))
        return sorted(chosen)

    def look(self, selected=None):
        for shot in read(self.root / "中轴机位.json")["shots"]:
            if selected and not any(shot["key"].startswith(k) for k in selected):
                continue
            camera = shot["camera"]
            if isinstance(camera, str):
                camera = self.cameras[camera]
            size = (1280, 840) if shot["compare"] else (1500, 960)
            self.image("R05_" + shot["key"], camera, size, shot["bounds"], shot["trees"], False, False, True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--scope", choices=("look", "ortho", "all"), default="all")
    parser.add_argument("--only", nargs="*")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    viewer = Views(args.root.resolve())
    if args.scope in {"ortho", "all"}:
        viewer.ortho()
        viewer.oblique()
    if args.scope in {"look", "all"}:
        viewer.look(args.only)
    write(viewer.vision / f"R05预览_{args.scope}.json", {
        "blend_sha256": sha(viewer.root / BLEND), "images": viewer.rendered,
    })


if __name__ == "__main__":
    main()
