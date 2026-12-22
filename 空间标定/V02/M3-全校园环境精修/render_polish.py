"""Render saved R04 objects with the actual court and lake override collections."""

import argparse
from pathlib import Path
import sys

import bpy

ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/"共用")]
import render_campus_environment as shared
from blender_polish import BLEND, read, sha, write
from blender_campus_environment import attach, overlap

shared.BLEND=BLEND


class Review(shared.Views):
    def __init__(self,root):
        self.root=root
        self.cameras=read(root/"全校园机位.json")
        contact=read(root/"R04场景装配索引.json")
        self.index=contact["render_spatial_index"]
        self.overrides=contact["local_exterior_overrides"]
        self.assets={}
        for item in read(root/"建筑装配清单.json")["detailed"]:
            part=item["part_id"]
            suffix=part[-6:]
            if suffix in self.overrides:
                continue
            rec=read(root/"装配记录"/f"{suffix}.json")
            a,b=rec["bounds_xyz"]
            self.assets[part]=(item["asset"],rec["exterior"],(a[0],a[1],b[0],b[1]))
        self.rendered={}
        self.vision=root/"预览"
        self.vision.mkdir(exist_ok=True)

    def scope(self,domain,trees,east_trees,all_terrain=False,volumes=False,camera_name=None):
        choices=super().scope(domain,trees,east_trees,all_terrain,volumes,camera_name)
        if not volumes:
            use=[r for r in self.overrides.values() if overlap(r["bounds"],domain)]
            if use:
                with bpy.data.libraries.load(str(self.root/BLEND),link=False) as (src,dst):
                    dst.collections=[item["name"] for item in use]
                group=attach(self.scene.collection,"R04 · 保存版场地接点")
                for collection in dst.collections:
                    group.children.link(collection)
                    choices.append(collection.get("part_id"))
        return sorted(choices)

    def look(self):
        shots=[
            ("01_逸仙路同机位",self.cameras["south"],(-177.,-661.,150.,-273.),False,False),
            ("02_逸仙路林荫",self.cameras["south"],(-177.,-661.,150.,-273.),True,False),
            ("03_园西湖岸线",self.cameras["west"],(-665.,-505.,-337.,-257.),True,False),
            ("04_松园湖同机位",self.cameras["pine"],(136.,263.,496.,476.),True,False),
            ("05_松园湖廊柱接水",("善思堂东岸水际",(302.7,347.0,12.2),(255.7,355.6,12.65),None,39.),
             (148.,262.,425.,435.),False,False),
            ("06_园东湖R03接点",self.cameras["R03 · 从园东路进入"],(442.,-151.,677.,25.),False,False),
        ]
        drain=read(self.root/"精修几何指标.json")["road"]["drains"][2]["position_xyz_m"]
        x,y,z=drain
        shots.append(("07_路缘排水近景",
              ("逸仙路南段路缘工件",(x+.77,y-1.41,z+1.67),(x-.11,y+.19,z+.014),None,41.),
              (-113.,-565.,43.,-426.),False,False))
        for key,camera,window,trees,east in shots:
            self.image(key,camera,(1540,1024),window,trees,east,False,True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root",type=Path,default=ROOT)
    cli.add_argument("--scope",choices=("ortho","look","all"),default="all")
    args=cli.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    viewer=Review(args.root.resolve())
    if args.scope in ("ortho","all"):
        viewer.ortho()
        viewer.oblique()
    if args.scope in ("look","all"):
        viewer.look()
    write(viewer.vision/f"R04预览_{args.scope}.json",
          {"blend_sha256":sha(viewer.root/BLEND),"images":viewer.rendered})
