"""Reopen 388 and check actual arch voids, ceramic recesses and neighboring meshes."""
import hashlib,json,sys
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
from plan_388 import CENTER,FLOORS,world

def mesh_tree(obj):
    return BVHTree.FromPolygons([obj.matrix_world@v.co for v in obj.data.vertices],
                                 [tuple(p.vertices) for p in obj.data.polygons])

def collect_area(obj,flat):
    obj.data.calc_loop_triangles()
    coords=[tuple(obj.matrix_world@v.co) for v in obj.data.vertices]
    z=max(p[2] for p in coords)
    return [[coords[i] for i in tri.vertices] for tri in obj.data.loop_triangles
            if not flat or all(abs(coords[i][2]-z)<.002 for i in tri.vertices)]


def cast(x,z,obj,n=12.19,limit=.68):
    point=Vector(world(x,n,z))
    d=Vector(world(x,n-1,z))-point
    return obj.ray_cast(point,d.normalized(),limit)[0]


def snapshot(p):
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False)
    out={o.get("component_id"):o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"}
    with p.open("rb") as f:
        fingerprint=hashlib.file_digest(f,"sha256").hexdigest()
    return out,fingerprint

def main(folder,export,neighbors):
    contents,sha=snapshot(folder/"model.blend")
    z=FLOORS[1]
    trees={key:mesh_tree(obj) for key,obj in contents.items() if key.startswith("388-west-") and key.endswith("-wall")}
    records=[]
    for x,key,is_entry in [(1.51,"388-west-return-6",False),(6.21,"388-west-middle",False),(CENTER,"388-west-middle",True),
                           (13.40,"388-west-middle",False),(17.99,"388-west-return-4",False)]:
        # Segment IDs are derived from the local ring. Inspect the nearest matching wall if ends are reversed.
        tests=[(name,tree) for name,tree in trees.items() if key in name or ("return" in key and "return" in name)]
        if not tests:
            raise ValueError(key)
        open_at=z+(1.46 if is_entry else 2.51)
        results=[cast(x,open_at,tree) is None for _,tree in tests]
        records.append({"u_m":x,"role":"doorway" if is_entry else "arch_window","real_void":all(results)})
    for x in (6.21,13.4):
        core=trees["388-west-middle-wall"]
        report={"u_m":x,"role":"ceramic_tableau","recess_open":cast(x,z+3.42,core) is None}
        deco=mesh_tree(contents["388-west-middle-details"])
        report["recess_has_solid_backing"]=cast(x,z+3.42,deco) is not None
        records.append(report)
    output={"model_sha256":sha,"details":records,"own":{"footprint":collect_area(contents["388-floor-1"],True),
                                                        "site":collect_area(contents["388-site"],False)},"neighbors":[]}
    for index,p in enumerate(neighbors,1):
        meshes,hashsum=snapshot(p/"model.blend")
        floors=[ob for ob in meshes.values() if ob.get("role") in {"floor","floor_slab","foundation","base","base_slab"} and
                str(ob.get("model_level","")).upper() in {"L1","L01","1","01"}]
        terrain=[ob for ob in meshes.values() if ob.get("role")=="site"]
        plan=[tr for ob in floors for tr in collect_area(ob,True)]
        site=[tr for ob in terrain for tr in collect_area(ob,False)]
        output["neighbors"].append({"folder":p.name,"sha256":hashsum,"path":str(p),"floor":plan,"site":site})
    export.write_text(json.dumps(output,separators=(",",":")),encoding="utf8")

if __name__=="__main__":
    args=[Path(a).resolve() for a in sys.argv[sys.argv.index("--")+1:]]
    main(args[0],args[1],args[2:])
