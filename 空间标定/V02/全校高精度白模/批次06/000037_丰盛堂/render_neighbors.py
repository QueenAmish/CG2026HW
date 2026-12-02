"""Render the adjoining 583/586/576 terrain from the independent saved models."""

import sys
from pathlib import Path

import bpy
from mathutils import Matrix

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from build import Scene


def attach_peer(scene, relative):
    path=ROOT.parents[1]/relative/"model.blend"
    with bpy.data.libraries.load(str(path),link=True) as (found,take):
        if "Campus_Model" not in found.collections:
            raise ValueError(f"No usable campus collection in {path}")
        take.collections=["Campus_Model"]
    scene.collection.children.link(take.collections[0])


def main():
    mod=Scene()
    mod.load()
    for point in ("批次05/000011_伍沾德堂","批次01/000010_伍舜德图书馆"):
        attach_peer(mod.scene,point)
    mod.camera_collection=bpy.data.collections["Review cameras"]
    anchor=(29.4,-.2,18.1)
    for name,p,aim,scale,size in [
        ("neighbor_contact", (107.,-98.,76.),anchor,174.,(1850,1170)),
        ("neighbor_contact_plan",(29.4,-.2,137.),anchor,184.,(1680,1530)),
    ]:
        camera=mod.camera(name,p,aim,scale,38.)
        if name.endswith("plan"):
            camera.rotation_euler=Matrix((mod.B,mod.C,mod.Z)).transposed().to_euler()
        mod.scene.camera=camera
        mod.scene.render.resolution_x,mod.scene.render.resolution_y=size
        mod.scene.render.filepath=str(ROOT/"visual"/f"{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    main()
