"""Independent checks of 705-only geometry in the saved Blender file."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import math
import sys

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from geometry113 import LEVELS, TYP, xyz, uv, EAST, NORTH, CROWN, ROOF, north_line
from diagnose113 import tree


def require(test, message):
    if not test:
        raise ValueError(message)


def pt(u,v,z):
    return Vector(xyz(u,v,z))


def local(q):
    return [round(t,5) for t in (*uv(q.x,q.y),q.z)]


def independently_read():
    blend=ROOT/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False)
    c=bpy.data.collections.get("Campus_Model")
    spec=json.loads((ROOT/"model.json").read_text(encoding="utf-8"))
    by={o["component_id"]:o for o in c.all_objects if o.type=="MESH"}
    direction_n=Vector((*NORTH,0.))
    direction_s=-direction_n
    direction_down=Vector((0.,0.,-1.))
    result={"verified_saved_file_sha256":hashlib.sha256(blend.read_bytes()).hexdigest()}
    profiles={}
    for obj in by.values():
        if obj.get("feature"):
            profiles.setdefault(obj["feature"],[]).append(obj)
    require(len(profiles["primary_slab"])==22,"B2/B1/19 storeys and roof plate must exist")
    require(len(profiles["south_grid"])==15,"White brise-soleil grid storeys are incomplete")
    require(len(profiles["north_window_piers"])==16,"North wing independent piers across L04–L19")
    require(len(profiles["east_garden_deck"])==4,"East side garden decks at L07/L10/L13/L16")
    require(len(profiles["south_upper_deck"])==2,"Two distinct south terrace elevations")
    result["secured_component_counts"]={k:len(v) for k,v in profiles.items()}

    require(len(profiles["northern_ceiling_fitout"])==3,"16F north documented baffles and light panels")
    require(len(profiles["showroom_ceiling_lights"])==3,"Current public display ceiling installations")
    window=by["L16-N-SASHES"]
    rail_vertices=0
    for vertex in window.data.vertices:
        u,v=uv(vertex.co.x,vertex.co.y)
        if 1.<u<36. and .32<north_line(u,"L16")-v<.43:
            rail_vertices+=1
    require(rail_vertices>=80,rail_vertices)
    result["six_documented_interior_ceiling_systems_and_north_rail"]={"rail_geometry_behind_sash_vertices":rail_vertices}


    # Window mesh shall be physically recessed behind the exposed pier, with unobstructed air in front.
    z=LEVELS["L13"]+1.88
    frames=[v for k,v in by.items() if k.startswith("L13-S-")]
    south_bvh,south_ids=tree(frames)
    pitch=(68.75-13.7)/12
    recesses=[]
    for bay in range(12):
        x=13.7+pitch*(bay+.39)
        a=pt(x,-.72,z)
        q,_,face,d=south_bvh.ray_cast(a,direction_n,3.0)
        require(q is not None and "GLAZING" in south_ids[face] and d>1.78,(bay,south_ids[face],d))
        recesses.append(round(local(q)[1],4))
        if bay:
            p=pt(13.7+pitch*bay,-.72,z)
            snap,_,j,span=south_bvh.ray_cast(p,direction_n,3.0)
            require(snap is not None and "GRID" in south_ids[j] and span<.76,(bay,span))
    result["south_back_of_12_open_bays_v_m"]=recesses

    # A separate BVH over each level avoids treating the next terrace as the test surface.
    gardens={}
    for lev in ("L07","L10","L13","L16"):
        items=[v for k,v in by.items() if k in {f"{lev}-STRUCTURAL-SLAB",f"{lev}-E-GARDEN-DECK"}]
        bvh,names=tree(items)
        z=LEVELS[lev]
        p,_,j,d=bvh.ray_cast(pt(71.28,7.72,z+.44),direction_down,1.18)
        require(p is not None and names[j].endswith("GARDEN-DECK") and abs(p.z-(z-.28))<.006,(lev,p,j))
        gardens[lev]=local(p)
    for lev in ("L08","L11","L14","L17"):
        bvh,_=tree([by[f"{lev}-STRUCTURAL-SLAB"]])
        ray=bvh.ray_cast(pt(71.29,7.71,LEVELS[lev]+.31),direction_down,.74)[0]
        require(ray is None,f"{lev} court infill closes the open stacked east void.")
    result["east_decks_and_unfilled_levels"]={"decks":gardens,"open_plans":["L08","L11","L14","L17"]}

    upper=tree([by["L17-S-HIGH-GLASS"],by["L17-S-HIGH-RETURNS"],by["L17-STRUCTURAL-SLAB"],
                by["L17-S-CANTILEVER-DECK"],by["L16-S-TERRACE-PAVERS"]])
    bvh,names=upper
    p,_,j,d=bvh.ray_cast(pt(49.85,-.55,LEVELS["L17"]+1.25),direction_n,5.10)
    require(p is not None and "HIGH-GLASS" in names[j] and local(p)[1]>3.70,(p,j))
    p17,_,j,d=bvh.ray_cast(pt(60.52,1.54,LEVELS["L17"]+.20),direction_down,.42)
    require(p17 is not None and names[j].endswith("CANTILEVER-DECK"),(p17,j))
    p16,_,j,d=bvh.ray_cast(pt(49.11,2.29,LEVELS["L16"]+.20),direction_down,.42)
    require(p16 is not None and names[j].endswith("TERRACE-PAVERS"),(p16,j))
    result["south_upper_cutback_and_cantilever"]={"inner_sash":local(p),"L17_deck":local(p17),"L16_deck":local(p16)}

    roof=tree([o for o in by.values() if o.get("level_id")=="RF" and
               (o.get("feature","").startswith("roof_") or o.get("feature")=="primary_slab")])
    rtree,rnames=roof
    sky={}
    for name,u,v,expected in [("sealed_west",4.92,11.82,CROWN),("open_main_bay",10.61,6.05,ROOF),
                               ("sealed_east",74.81,7.61,CROWN)]:
        r,_,j,d=rtree.ray_cast(pt(u,v,94.),direction_down,19.)
        require(r is not None and abs(r.z-expected)<.007,(u,v,r,rnames[j]))
        sky[name]={"position_uvz":local(r),"mesh":rnames[j]}
    result["crown_sky_rays"]=sky

    stair_groups=Counter(row["direction"] for row in spec["special_readback"]["stairs"])
    require(stair_groups=={"E":21,"W":21,"P":1},stair_groups)
    for row in spec["special_readback"]["stairs"]:
        require(row["riser_m"]<=.176 and row["tread_m"]>=.251,(row["component"],row["tread_m"]))
        require(row["component"] in by,row)
    require(len(profiles["patent_stair_wall"])==2,"Patent display must be on both levels")
    result["saved_stair_connections"]=dict(stair_groups)
    result["patent_frames_two_levels"]={key:len(by[key].data.polygons) for key in
      ("L01-PATENT-FIXTURES","L02-PATENT-FIXTURES")}

    contact_objects=[o for o in by.values() if o.get("walk_role") in {"support","both"}]
    bvh,ids=tree(contact_objects)
    measured={}
    for row in spec["site_contacts"]:
        p=Vector(row["xyz"])
        q,_,j,d=bvh.ray_cast(p+Vector((0.,0.,.08)),direction_down,.27)
        require(q is not None and abs(q.z-p.z)<.03,(row["id"],q))
        measured[row["id"]]={"actual_xyz_m":[round(v,6) for v in q],"support_object":ids[j],"delta_m":round(abs(q.z-p.z),7)}
    result["measured_wall_and_entry_support"]=measured
    result["room_fitouts"]=sum(len(room["fixture_ids"]) for room in spec["rooms"])
    result["engineering_check_passed"]=True
    inp=ROOT/"专项保存版回读.json"
    inp.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("705 independent geometry checks passed",len(by),len(measured),flush=True)


if __name__=="__main__":
    independently_read()
