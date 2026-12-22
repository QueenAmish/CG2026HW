"""Render corresponding views from the R06 and R07 saved campus scenes."""

import argparse
from pathlib import Path
import sys


ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/"共用")]
from blender_north import BLEND, read, sha, write
import render_axis as prior


def viewer(scene,index,output):
    prior.BLEND=scene.name
    prior.common.BLEND=scene.name
    views=prior.Views(scene.parent)
    record=read(scene.parent/index)
    views.index=record["render_spatial_index"]
    views.overrides=record["local_exterior_overrides"]
    views.assets={p:r for p,r in views.assets.items() if p[-6:] not in views.overrides}
    views.vision=output
    return views


def orthographic(views):
    for i in range(3):
        for j in range(4):
            w,h=450.,480.
            a,b=-900.+j*w,750.-i*h
            x,y=a+w/2,b-h/2
            name=f"北向分块_{i}_{j}"
            views.image(name,(name,(x,y,545.),(x,y,0.),w),(675,720),(a-12,b-h-12,a+w+12,b+12),
                        True,False,True)
    views.oblique()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--previous",type=Path)
    parser.add_argument("--scope",choices=("look","all","before"),default="all")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    root=args.root.resolve()
    output=root/"预览"
    output.mkdir(exist_ok=True)
    shots=read(root/"北门机位.json")
    if args.scope=="before":
        previous=args.previous.resolve()
        v=viewer(previous,"R06场景装配索引.json",output)
        for item in shots:
            if item["compare"]:
                v.image("R06_"+item["key"],item["camera"],(1460,940),item["bounds"],
                        item["key"].startswith("03"),False,False,True)
        write(output/"R06北门同机位.json",{"blend_sha256":sha(previous),"images":v.rendered})
        return
    scene=root/BLEND
    v=viewer(scene,"R07场景装配索引.json",output)
    if args.scope=="all":
        orthographic(v)
    for item in shots:
        v.image("R07_"+item["key"],item["camera"],(1460,940),item["bounds"],
                item["key"].startswith("03"),False,False,True)
    write(output/f"R07预览_{args.scope}.json",{"blend_sha256":sha(scene),"images":v.rendered})


if __name__=="__main__":
    main()
