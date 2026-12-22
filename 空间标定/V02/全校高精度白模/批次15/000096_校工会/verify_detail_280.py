"""Measure visible inserted brackets and arched wall openings from the saved Blender mesh."""
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def read_mesh(obj):
    return BVHTree.FromPolygons([obj.matrix_world@v.co for v in obj.data.vertices],
                                [tuple(p.vertices) for p in obj.data.polygons])


def main():
    folder,out=map(Path,sys.argv[sys.argv.index("--")+1:])
    p=folder/"model.blend"
    model=json.loads((folder/"model.json").read_text("utf8"))
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    objects={o.get("component_id"):o for o in bpy.data.collections["Campus_Model"].all_objects}
    L,W=model["local_size_m"]
    o,u,v=(model["model_transform"][k] for k in ("translation","u","v"))
    first,second=[l["floor_z_m"] for l in model["levels"]]
    step=second-first
    north=Vector((-v[0],-v[1],0))
    def world(x,y,z):
        return Vector((o[0]+x*u[0]+y*v[0],o[1]+x*u[1]+y*v[1],z))
    bracket_id="N-upper-eaves-straight-stepped-inserted-brackets"
    bracket=read_mesh(objects[bracket_id])
    span=L-.30
    s=.15+span*(3.5)/math.ceil(span/.78)
    top=first+2*step-.149
    depths=[]
    for i in range(4):
        r=world(L-s,W+2,top-.16*(i+1)+.065)
        h=bracket.ray_cast(r,north,2.2)[0]
        assert h is not None,i
        d=(h-world(L-s,W,h.z)).dot(-north)
        depths.append(d)
    assert max(abs(d-e) for d,e in zip(depths,(.98*.99,.98*.77,.98*.55,.98*.34)))<.005,depths
    wall_id="L2-N-masonry-wall"
    wall=read_mesh(objects[wall_id])
    center=(1-.340)*L
    below=world(center,W+.90,second+2.49)
    above=world(center,W+.90,second+2.65)
    assert wall.ray_cast(below,north,1.24)[0] is None
    assert wall.ray_cast(above,north,1.24)[0] is not None
    site=read_mesh(objects["historic-north-entry-stairs-and-stone-landing"])
    for n in (1,2):
        col=objects[f"north-porch-square-pier-{n}"]
        vertices=[col.matrix_world@a.co for a in col.data.vertices]
        base=min(q.z for q in vertices)
        lowest=[q for q in vertices if abs(q.z-base)<.0001]
        for q in lowest:
            hit=site.ray_cast(q+Vector((0,0,.06)),Vector((0,0,-1)),.11)[0]
            assert hit is not None and abs(float(hit.z)-base)<.005, n
    with p.open("rb") as stream:
        sha=hashlib.file_digest(stream,"sha256").hexdigest()
    data={"passed":True,"saved_model_sha256":sha,"four_observed_projection_depths_m":depths,
          "inserted_bracket_component":bracket_id,"arched_opening_component":wall_id,
          "arched_spring_rays_above_below_verified":2,
          "both_column_bases_rest_on_landing":True,
          "measures":"Saved mesh dimensions of interpretive model"}
    out.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps(data))


if __name__=="__main__":
    main()

