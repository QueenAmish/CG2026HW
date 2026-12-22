"""Independently read the saved 550 wall apertures, center ramp and roof projection."""
import hashlib,json,sys
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from plan_550 import FLOORS, L, W,ENTRY,WEST_DOOR,world
from facade_550 import SOUTH

def index(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    return {o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"}

def tree(ob):
    return BVHTree.FromPolygons([ob.matrix_world@v.co for v in ob.data.vertices],
        [tuple(p.vertices) for p in ob.data.polygons])

def ray(surface,origin,target):
    a=Vector(world(*origin))
    D=Vector(world(*target))-a
    return surface.ray_cast(a,D.normalized(),D.length)[0]

def triangles(o,top=False):
    o.data.calc_loop_triangles()
    w=[tuple(o.matrix_world@x.co) for x in o.data.vertices]
    mark=max(v[2] for v in w)
    return [[w[i] for i in t.vertices] for t in o.data.loop_triangles
            if not top or all(abs(w[i][2]-mark)<.002 for i in t.vertices)]

def main():
    own,neighbor,output=map(Path,sys.argv[sys.argv.index("--")+1:])
    model=own/"model.blend"
    items=index(model)
    z=FLOORS[1]
    openings=[]
    for name,x,y,dx,dy in [("south",ENTRY,0,0,1),("west",0,WEST_DOOR,1,0),("east",L,7.32,-1,0)]:
        wall=tree(items[f"550-{name}-wall-1"])
        for offset in (-.22,0,.22):
            p=(x+dy*offset,y+dx*offset,z+1.602)
            ok=ray(wall,(p[0]-dx*.35,p[1]-dy*.35,p[2]),(p[0]+dx*.55,p[1]+dy*.55,p[2])) is None
            openings.append({"elevation":name,"offset":offset,"clear_wall_aperture":ok})
    wall=tree(items["550-south-wall-2"])
    ceramic=tree(items["550-south-openwork-2"])
    insets=[]
    for x in [SOUTH[0],SOUTH[2],SOUTH[5],SOUTH[9],SOUTH[12]]:
        h=FLOORS[2]+.416
        empty=ray(wall,(x,-.44,h),(x,.23,h)) is None
        seat=ray(ceramic,(x,-.44,h),(x,.31,h)) is not None
        insets.append(dict(station=x,open_wall_recess=empty,recess_insert_and_backing=seat))
    trim=tree(items["550-roof-return-and-underedge"])
    roof=tree(items["550-roof-slab-and-aprons"])
    eaves=[]
    for x,y in [(1,-.55),(14,-.48),(33,-.49),(55,-.53),(8,W+.54),(29,W+.53),(54,W+.48)]:
        hit=ray(roof,(x,y,31.80),(x,y,33.98))
        eaves.append({"u":x,"v":y,"roof_hit":hit is not None})
    supports=tree(items["550-stairs-main"])
    path=[]
    for y in (-1.79,-1.53,-.88,-.42,-.103,.029):
        hit=ray(supports,(ENTRY,y,z+.39),(ENTRY,y,z-1.02))
        path.append({"approach_v":y,"saved_ramp_z":hit.z if hit else None})
    tests=dict(entrance_clear_openings=openings,ceramic_recesses=insets,eaves=eaves,central_approach=path)
    data={"proof":tests,"sha256":hashlib.sha256(model.read_bytes()).hexdigest(),
          "own_floor":triangles(items["550-slab-1"],True),"own_grade":triangles(items["550-grade"])}
    north=index(neighbor/"model.blend")
    data["neighbor_site"]=[t for o in north.values() if o.get("role")=="site" for t in triangles(o)]
    data["neighbor_floor"]=[t for o in north.values() if o.get("role")=="floor" and str(o.get("model_level")) in {"L1","L01","1"} for t in triangles(o,True)]
    data["neighbor_sha256"]=hashlib.sha256((neighbor/"model.blend").read_bytes()).hexdigest()
    output.write_text(json.dumps(data,separators=(",",":")),encoding="utf8")

if __name__=="__main__": main()
