"""Independently verify actual seat surfaces, the portal opening, and distinct roof levels."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def main(folder):
    file=folder/"model.blend"
    model=json.loads((folder/"model.json").read_text(encoding="utf8"))
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    objs={o.get("component_id"):o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"}
    frame=model["model_transform"]
    axis_x,axis_y=Vector((*frame["u"],0)), Vector((*frame["v"],0))
    offset=Vector((*frame["translation"],0))
    def world(p):
        a,c,z=p
        return offset+a*axis_x+c*axis_y+Vector((0,0,z))
    def surface(keys):
        vertices,polys=[],[]
        for key in keys:
            obj=objs[key]
            n=len(vertices)
            vertices.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
            polys.extend(tuple(n+j for j in p.vertices) for p in obj.data.polygons)
        return BVHTree.FromPolygons(vertices,polys)
    def down(tree,x,y,z,maximum=.35):
        val,_,_,_=tree.ray_cast(world((x,y,z)),Vector((0,0,-1)),maximum)
        return val.z if val else None

    documented={
       "103":("103-hall-seating-tables-and-multimedia",0,[(7.865+s*(.894+k*.78),2.86+j*1.13) for j in range(9) for s in (-1,1) for k in range(5)]),
       "801":("801-all-240-supported-folding-seats",7,[(33.18+i*1.25,9.11+s*(1.019+j*.601)) for i in range(12) for s in (-1,1) for j in range(10)])
    }
    estate=surface(k for k,o in objs.items() if o.get("role")=="floor")
    checks={}
    for id,(key,idx,locations) in documented.items():
        z=model["levels"][idx]["floor_z_m"]
        q=surface((key,))
        feet=[]
        for x,y in locations:
            height=down(q,x,y,z+.625)
            assert height is not None and abs(height-z-.503)<.009,(id,x,y,height,z)
            floor=down(estate,x,y,z+.071)
            assert floor is not None and abs(floor-z)<.014
            feet.append(abs(floor-z))
        checks[id]={"actual_seat_surfaces":len(locations),"floor_support_max_m":max(feet)}
    data=surface(("roof-flat-L-plan-deck","two-roof-cores-and-louvres"))
    roof={k:down(data,x,y,59,22) for k,(x,y) in {"southwest_high_core":(18.15,2.2),
                "east_wing_flat":(55.16,-10.3),"west_flat":(9.14,10.33),"north_access":(35.22,17.52)}.items()}
    assert all(x is not None for x in roof.values())
    assert roof["southwest_high_core"]-roof["east_wing_flat"]>2
    assert roof["north_access"]-roof["west_flat"]>1
    assert down(data,28.0,-10.,59,30) is None

    # Read the actual wide door throat without counting decorative framing as an opening.
    target=surface(("south-main-L1-perforated-thick-wall","south-main-L1-window","portal-stone-piers-and-lintel"))
    void=[]
    for x in (35.7,36.69,37.55):
        for h in (.64,1.48,2.35):
            hit=target.ray_cast(world((x,-2.85,model["levels"][0]["floor_z_m"]+h)),axis_y,4.05)[0]
            assert hit is None,(x,h)
            void.append((x,h))
    with file.open("rb") as stream:
        sha=hashlib.file_digest(stream,"sha256").hexdigest()
    result={"passed":True,"part_id":model["part_id"],"model_sha256":sha,"seats":checks,
            "main_opening_clear_rays":len(void),"roof_selected_display_z_m":roof,
            "scope":"保存三维网格与设计尺度回读，空间标高属显示方案"}
    (folder/"锡昌堂专题保存版核验.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps(result,ensure_ascii=False))


if __name__=="__main__":
    main(Path(sys.argv[sys.argv.index("--")+1]))
