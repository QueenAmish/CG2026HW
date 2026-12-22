
"""Reopen the 116 mesh and verify the eave strip, lower return, and supported soffit."""

from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from verify_saved import tree,world_points
from frame116 import Dorm116Plan


def audit(root):
    model=json.loads((root/"model.json").read_text("utf-8"))
    source=json.loads((root/"campus_input.json").read_text("utf-8"))
    frame=Dorm116Plan(source["frozen_plan"])
    blend=root/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False)
    bpy.context.view_layer.update()
    objects={o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects}
    field=model["eave_section_readback"]
    z=field["eave_plane_z_m"]
    eave=model["hip_roof_basis"]["eave_m"]
    length,depth=frame.length,frame.depth
    names={"upper_lip":"D116-eave-nose","lower_edge":"D116-eave-lower-edge",
           "soffit_return":"D116-eave-soffit-plate"}
    rim_geometry={role:tree([objects[idx]]) for role,idx in names.items()}
    shell=tree([objects["D116-hip-shell"]])
    deck=tree([objects["D116-eave-support-and-attic-ceiling"]])
    contacts={}
    for role,idx in names.items():
        mesh=objects[idx].data
        edges=Counter(tuple(sorted((a,b))) for p in mesh.polygons
                     for a,b in zip(p.vertices,tuple(p.vertices[1:])+tuple(p.vertices[:1])))
        assert edges and set(edges.values())=={2},(role,edges)
        observe=rim_geometry[role]
        shell_cross=len(observe.overlap(shell))
        deck_cross=len(observe.overlap(deck))
        assert shell_cross>0 and (role!="soffit_return" or deck_cross>0),(role,shell_cross,deck_cross)
        contacts[role]={"component_id":idx,"closed_manifold_edges":len(edges),
                        "intersections_at_shell_joints":shell_cross,"intersections_at_deck_joints":deck_cross}

    def sample(bvh,a,b):
        pa,pb=[Vector(frame.xyz(v)) for v in (a,b)]
        delta=pb-pa
        return bvh.ray_cast(pa,delta.normalized(),delta.length)[0]

    runs=[]
    sides={
        "east": lambda v,r,h:(length+eave-r,depth*v,z+h),
        "north":lambda v,r,h:(length*v,depth+eave-r,z+h),
        "west":lambda v,r,h:(-eave+r,depth*v,z+h),
        "south":lambda v,r,h:(length*v,-eave+r,z+h),
    }
    for side,convert in sides.items():
        for t in (.2,.5,.8):
            row={"side":side,"relative_position":t}
            outline_point=convert(t,0,0)
            for role,h in (("upper_lip",-.025),("lower_edge",-.14)):
                hit=sample(rim_geometry[role],convert(t,-.086,h),convert(t,.18,h))
                assert hit is not None,(side,role,t)
                u,v=frame.uv(hit.x,hit.y)
                offset={
                    "east":outline_point[0]-u,"west":u-outline_point[0],
                    "north":outline_point[1]-v,"south":v-outline_point[1],
                }[side]
                expect=-.042 if role=="upper_lip" else -.019
                assert abs(offset-expect)<.002,(side,role,t,offset)
                row[role+"_offset_m"]=offset
            soffit=rim_geometry["soffit_return"]
            outside=sample(soffit,convert(t,.085,-.36),convert(t,.085,-.13))
            inside=sample(soffit,convert(t,eave+.017,-.36),convert(t,eave+.017,-.13))
            actual_deck=sample(deck,convert(t,eave+.017,-.37),convert(t,eave+.017,-.075))
            assert outside is not None and inside is not None and actual_deck is not None,(side,t)
            assert abs(outside.z-z+.222)<.004 and abs(inside.z-actual_deck.z)<.020,(side,t,inside,actual_deck)
            row.update(soffit_underside_z_m=outside.z,inner_return_to_deck_bottom_overlap_m=inside.z-actual_deck.z)
            runs.append(row)

    hip=world_points(objects["D116-hip-shell"])
    ridge=max(p.z for p in hip)
    ends=[p for p in hip if abs(p.z-ridge)<.001]
    assert len(ends)==2
    roof_slope_ratio=(ridge-z)/((depth+2*eave)/2)
    with blend.open("rb") as f:
        saved=file_digest(f,"sha256").hexdigest()
    result={"passed":True,"saved_blend_sha256":saved,"hip_ridge_length_m":(ends[0]-ends[1]).length,
            "hip_rise_m":ridge-z,"side_slope_m_per_m":roof_slope_ratio,"eaves":contacts,
            "saved_sections_sampled":runs}
    (root/"檐口收边与承接专项回读.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n","utf-8")
    print(f'{len(runs)} cross sections verified across {len(contacts)} actual components')


if __name__=="__main__":
    audit(Path(sys.argv[sys.argv.index("--")+1]).resolve())

