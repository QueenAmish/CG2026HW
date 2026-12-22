"""Inspect the saved 280 site mesh against its frozen display terrain excerpt."""
from hashlib import file_digest
import gzip
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def main():
    root,out=map(Path,sys.argv[sys.argv.index("--")+1:])
    with (root/"model.blend").open("rb") as stream:
        model_sha=file_digest(stream,"sha256").hexdigest()
    manifest=json.loads((root/"model.json").read_text(encoding="utf8"))
    with gzip.open(root/"terrain_input.json.gz","rt",encoding="utf8") as stream:
        raw=json.load(stream)
    native=BVHTree.FromPolygons([Vector(v) for v in raw["vertices"]],raw["faces"])
    bpy.ops.wm.open_mainfile(filepath=str(root/"model.blend"),load_ui=False,use_scripts=False)
    objects={o.get("component_id"):o for o in bpy.data.collections["Campus_Model"].all_objects}
    terrain=objects["smooth-edged-replacement-site"]
    display=BVHTree.FromPolygons([terrain.matrix_world@v.co for v in terrain.data.vertices],[list(f.vertices) for f in terrain.data.polygons])
    t=manifest["model_transform"]
    ux,uy=t["u"]
    vx,vy=t["v"]
    tx,ty=t["translation"]
    L,W=manifest["local_size_m"]
    step=.25
    nx=int((L+10)/step)
    ny=int((W+15)/step)
    samples=0
    cut,fill=0.,0.
    lo,hi=0.,0.
    def query(x,y):
        xyz=Vector((tx+x*ux+y*vx,ty+x*uy+y*vy,38.))
        direction=Vector((0,0,-1))
        old=native.ray_cast(xyz,direction,30.)[0]
        new=display.ray_cast(xyz,direction,30.)[0]
        assert old is not None and new is not None,(x,y)
        return old.z,new.z
    for i in range(nx):
        for j in range(ny):
            old,new=query(-5+(i+.5)*step,-5+(j+.5)*step)
            change=new-old
            samples+=1
            cut+=max(0,-change)*step**2
            fill+=max(0,change)*step**2
            hi=max(hi,change)
            lo=min(lo,change)
    sections={}
    for name,direction,station,axis in (
            ("north_entry","y",L/2,range(0,39)),
            ("south_edge","x",-.45,range(0,60)),
            ("west_edge","y",-.40,range(0,38))
    ):
        points=[]
        for i in axis:
            p=i*.4-4.5
            xx,yy=(station,p) if direction=="y" else (p,station)
            o,n=query(xx,yy)
            points.append({"s":p,"reference_z":o,"display_z":n})
        sections[name]=points
    row={"model_sha256":model_sha,"method":"saved triangles and the frozen display terrain excerpt sampled at cell centers",
         "scope":"scene display, not an as-built earthwork measurement","sample_resolution_m":step,"count":samples,
         "approx_cut_m3":cut,"approx_fill_m3":fill,"maximum_display_cut_m":-lo,"maximum_display_fill_m":hi,
         "section_stations":sections}
    out.write_text(json.dumps(row,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps({key:value for key,value in row.items() if key!="section_stations"},ensure_ascii=False))


if __name__=="__main__":
    main()

