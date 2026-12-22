"""Render the same cameras from the accepted baseline and the independently saved R08."""

import argparse
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "共用")]
from blender_campus_environment import read, sha, write
from blender_m31 import BLEND
import render_axis as prior


class Views(prior.Views):
    def __init__(self, root, source, index):
        self.root = source.parent
        self.cameras = read(root / "全校园机位.json")
        self.index = index["render_spatial_index"]
        self.overrides = index["local_exterior_overrides"]
        self.assets = {}
        for item in read(root / "建筑装配清单.json")["detailed"]:
            part = item["part_id"]
            if part[-6:] in self.overrides:
                continue
            record = read(root / "装配记录" / f"{part[-6:]}.json")
            a, b = record["bounds_xyz"]
            self.assets[part] = (item["asset"], record["exterior"], (a[0], a[1], b[0], b[1]))
        self.rendered = {}
        self.vision = root / "预览"
        self.vision.mkdir(exist_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--edition", choices=("R06", "R08"), default="R08")
    parser.add_argument("--scope", choices=("compare", "overview", "regression", "all"), default="compare")
    parser.add_argument("--source", type=Path)
    parser.add_argument("--only", nargs="*")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    root, version = args.root.resolve(), args.edition
    source = args.source or (Path(read(root / "基线引用.json")["source_scene"]) if version == "R06" else root / BLEND)
    source = source.resolve()
    prior.BLEND = prior.common.BLEND = source.name
    viewer = Views(root, source, read(root / f"{version}场景装配索引.json"))
    if args.scope in {"compare", "all"}:
        for view in read(root / "R08机位.json"):
            if args.only and view["id"] not in args.only:
                continue
            viewer.image(f"{version}_{view['id']}", view["camera"], view["size"], view["bounds"],
                         view["trees"], False, view["flat"])
    if args.scope in {"overview", "all"}:
        viewer.ortho()
        viewer.oblique()
    if args.scope == "regression":
        teaching = read(root / "入口机位.json")[0]
        viewer.image(f"{version}_一教西门", teaching["camera"], (1250, 785), teaching["bounds"], False, False)
        camera = ("伍沾德堂南侧", (107.95, 417.5, 12.46), (115.2, 459.0, 8.8), None, 30.)
        viewer.image(f"{version}_伍沾德堂南侧", camera, (1250, 785), (-28., 318., 286., 600.), False, False)
    write(viewer.vision / f"{version}预览_{args.scope}.json",
          {"blend_sha256": sha(source), "images": viewer.rendered})


if __name__ == "__main__":
    main()
