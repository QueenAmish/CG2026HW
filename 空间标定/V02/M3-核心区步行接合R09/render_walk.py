"""Render repeatable entrance and route views from the active saved scene collections."""

import argparse
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "共用")]
from blender_campus_environment import read, sha, write
from 准备基线 import BASE, SOURCE_NAME
import render_axis
from render_m31 import Views


BLEND = "中山大学南校园_全校园环境R09.blend"


class WalkViews(Views):
    def scope(self, domain, trees, east_trees, all_terrain=False, volumes=False, camera_name=None):
        selected = super().scope(domain,trees,east_trees,all_terrain,volumes,camera_name)
        if camera_name:
            if self.shot["show_interior"]:
                with bpy.data.libraries.load(str(ROOT / BLEND),link=False) as (src, dst):
                    dst.collections = ["已加载室内"]
                self.scene.collection.children.link(dst.collections[0])
            self.scene.frame_set(self.shot["frame"])
        return selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("edition", choices=("R08", "R09"))
    parser.add_argument("--only", nargs="*")
    parser.add_argument("--walk", action="store_true")
    parser.add_argument("--main", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    scene = BASE / SOURCE_NAME if args.edition == "R08" else ROOT / BLEND
    render_axis.BLEND = render_axis.common.BLEND = scene.name
    viewer = WalkViews(ROOT, scene, read(ROOT / f"{args.edition}场景装配索引.json"))
    if args.main:
        if args.edition != "R09":
            raise ValueError("场景导览机位属于 R09")
        schedule = read(ROOT / "主线机位.json")
        for shot in schedule["shots"]:
            name = "R09主线_" + shot["id"]
            viewer.shot = shot
            viewer.image(name,schedule["camera"],(1080,675),shot["bounds"],True,False,False)
            viewer.rendered[name]["frame"] = shot["frame"]
            viewer.rendered[name]["eye_xyz"] = list(viewer.scene.camera.matrix_world.translation)
        write(viewer.vision / "R09主线预览.json",{"blend_sha256":sha(scene),"images":viewer.rendered})
        return
    shots = read(ROOT / ("路线机位.json" if args.walk else "机位.json"))
    for shot in shots:
        if not args.only or shot["id"] in args.only:
            viewer.image(f"{args.edition}_{shot['id']}", shot["camera"], shot["size"], shot["bounds"],
                         shot.get("trees", False), shot.get("east_trees", False), False)
    filename = f"{args.edition}{'路线' if args.walk else '对照'}预览.json"
    write(viewer.vision / filename, {"blend_sha256": sha(scene), "images": viewer.rendered})


if __name__ == "__main__":
    main()
