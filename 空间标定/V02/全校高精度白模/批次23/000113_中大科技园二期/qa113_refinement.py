"""Saved-model checks for the west exhibition screen and patent-stair guard revision."""
from array import array
from pathlib import Path
import hashlib
import json
import math
import sys

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from diagnose113 import tree
from envelope113 import TRANSFER_WEST, TRANSFER_EAST, TRANSFER_GLAZED_U
from geometry113 import EAST,NORTH,LEVELS,uv,xyz
from interior113 import STAIRS


CHANGED={
    "L02-PODIUM-WALLS","L02-PODIUM-WINDOWS","L02-PODIUM-FRAMES",
    "L02-PODIUM-RETURN-JAMBS","L02-PODIUM-TRANSFER-LATTICE",
    "SIGN-SOUTH-TRANSFER-SCREEN","L01-PATENT-FIXTURES","L02-PATENT-FIXTURES",
    "L02-PATENT-VOID-GUARD","STAIR-P-L01-L02-HANDRAIL",
}
ADDED={
    "L02-PODIUM-TRANSFER-LATTICE-RIGHT","STAIR-P-L01-L02-GLASS-INFILL","STAIR-P-L01-L02-WALL-RAILS",
}


def require(test, details):
    if not test:
        raise ValueError(details)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def saved_index(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    c=bpy.data.collections["Campus_Model"]
    return {o["component_id"]:o for o in c.all_objects if o.type=="MESH"}


def snapshot(index):
    result={}
    for key,o in index.items():
        mesh=o.data
        h=hashlib.sha256()
        co=array("f",[0.])*(3*len(mesh.vertices))
        mesh.vertices.foreach_get("co",co)
        h.update(co.tobytes())
        verts=array("i",[0])*len(mesh.loops)
        mesh.loops.foreach_get("vertex_index",verts)
        h.update(verts.tobytes())
        totals=array("i",[0])*len(mesh.polygons)
        mesh.polygons.foreach_get("loop_total",totals)
        h.update(totals.tobytes())
        indices=array("i",[0])*len(mesh.polygons)
        mesh.polygons.foreach_get("material_index",indices)
        h.update(indices.tobytes())
        h.update(repr(tuple(m.name for m in mesh.materials)).encode())
        h.update(array("f",(x for row in o.matrix_world for x in row)).tobytes())
        result[key]=h.hexdigest()
    return result


def world(u,v,z):
    return Vector(xyz(u,v,z))


def local(p):
    return [round(x,5) for x in (*uv(p.x,p.y),p.z)]


def screen_rays(by):
    z=LEVELS["L02"]
    ids=["L02-PODIUM-"+suffix for suffix in
         ("WALLS","FRAMES","WINDOWS","RETURN-JAMBS","TRANSFER-LATTICE","TRANSFER-LATTICE-RIGHT")]
    surface,faces=tree([by[i] for i in ids])
    forward=Vector((*NORTH,0))
    def rod(interval,i):
        a,b=interval
        return a+.044+i*(b-a-.088)/math.floor((b-a-.11)/.182)
    probes=(
        ("left_full_height_rod",rod(TRANSFER_WEST,35),z+1.95,"LATTICE",-.033,.005),
        ("middle_white_pier",26.34,z+1.95,"JAMBS",-.21,-.17),
        ("right_recessed_glazing",30.31,z+1.81,"WINDOWS",.773,.820),
        ("right_lower_rod",rod(TRANSFER_EAST,23),z+.39,"LATTICE-RIGHT",-.033,.005),
        ("right_upper_rod",rod(TRANSFER_EAST,23),z+3.49,"LATTICE-RIGHT",-.033,.005),
    )
    checks={}
    for label,u,h,end,l,r in probes:
        hit,_,face,_=surface.ray_cast(world(u,-.50,h),forward,2.3)
        require(hit is not None and faces[face].endswith(end),(label,hit,faces[face] if hit is not None else None))
        q=local(hit)
        require(l<q[1]<r,(label,q))
        checks[label]={"component":faces[face],"point_uvz_m":q}
    checks["right_glazed_opening_clear_width_m"]=round(TRANSFER_GLAZED_U[1]-TRANSFER_GLAZED_U[0],3)
    return checks


def patent_rays(by):
    key="STAIR-P-L01-L02"
    surface,faces=tree([by[key+suffix] for suffix in ("-HANDRAIL","-WALL-RAILS","-GLASS-INFILL")])
    l,r,near,far,_,outer=STAIRS["P"]
    left=(l+r)*.5-.085
    frac=.410
    y=near+(far-near)*frac
    start=LEVELS["L01"]
    mid=.5*(start+LEVELS["L02"])
    z=start+(mid-start)*frac
    checks={}
    for label,dz,expected in [
        ("lower_tube",.402,"HANDRAIL"),("clear_panel",.531,"GLASS-INFILL"),
        ("upper_tube",.753,"HANDRAIL"),("air_gap",.906,None),("top_rail",1.064,"HANDRAIL"),
    ]:
        o=world(left-.44,y,z+dz)
        hit,_,j,_=surface.ray_cast(o,Vector((*EAST,0)),.81)
        require((hit is None and expected is None) or
                (hit is not None and expected is not None and faces[j].endswith(expected)),
                (label,local(hit) if hit is not None else None,faces[j] if hit is not None else None))
        checks[label]={"component":faces[j] if hit is not None else None,"point_at_uvz_m":local(hit if hit is not None else o)}
    hit,_,j,_=surface.ray_cast(world(l+.43,y,z+.957),Vector((-EAST[0],-EAST[1],0)),.48)
    require(hit is not None and faces[j].endswith("WALL-RAILS"),("wall rail",hit))
    checks["outer_wall_rail"]={"component":faces[j],"point_uvz_m":local(hit)}
    checks["guard_steel_face_count"]=len(by[key+"-HANDRAIL"].data.polygons)
    checks["upper_opening_guard_face_count"]=len(by["L02-PATENT-VOID-GUARD"].data.polygons)
    checks["landing_return"]=by[key+"-HANDRAIL"].get("evidence_state")
    return checks


def main():
    oldroot=(Path(sys.argv[sys.argv.index("--")+1]) if "--" in sys.argv and len(sys.argv)>sys.argv.index("--")+1 else
        ROOT/"private"/"before-construct-review")
    oldblend=oldroot/"model.blend"
    baseline=snapshot(saved_index(oldblend)) if oldblend.is_file() else None
    blend=ROOT/"model.blend"
    by=saved_index(blend)
    guide=json.loads((ROOT/"model.json").read_text(encoding="utf-8"))
    record={"passed":True,"current_model_blend_sha256":sha(blend)}
    if baseline is not None:
        now=snapshot(by)
        altered=sorted(key for key in baseline.keys()&now.keys() if baseline[key]!=now[key])
        added=sorted(now.keys()-baseline.keys())
        missing=sorted(baseline.keys()-now.keys())
        require(set(altered).issubset(CHANGED) and set(added)==ADDED and not missing,(altered,added,missing))
        approved=json.loads((oldroot/"model.json").read_text(encoding="utf-8"))
        stable_fields=("entity_id","geometry_revision","part_id","levels","paths","site_contacts","control_points",
                       "display_outline_by_level_world_m")
        require(all(guide[k]==approved[k] for k in stable_fields),"Frozen positions or traversal manifest changed")
        record["scope_comparison"]={"baseline_sha256":sha(oldblend),"changed_existing_components":altered,
                                    "added_components":added,"removed_components":missing,
                                    "all_other_meshes_and_world_matrices_equal":len(baseline)-len(altered),
                                    "preserved_manifest_fields":stable_fields}
    record["shopfront_probes"]=screen_rays(by)
    record["patent_guard_probes"]=patent_rays(by)
    rendered=ROOT/"visual"/"views.json"
    if rendered.is_file():
        outcome=json.loads(rendered.read_text(encoding="utf8"))
        if outcome["model_blend_sha256"]==record["current_model_blend_sha256"] and {"roof","roof_plan"}<=outcome["views"].keys():
            views=outcome["views"]
            plan=views["roof_plan"]
            require(plan["plan_view"] and plan["camera_uvz_m"][:2]==plan["target_uvz_m"][:2],plan)
            require(views["roof"]["plan_view"] is False,views["roof"])
            record["roof_vertical_view"]={"camera_uvz_m":plan["camera_uvz_m"],"target_uvz_m":plan["target_uvz_m"],
                                         "image_sha256":plan["sha256"],"separate_perspective_available":True}
    (ROOT/"局部修订范围回读.json").write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps(record,ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
