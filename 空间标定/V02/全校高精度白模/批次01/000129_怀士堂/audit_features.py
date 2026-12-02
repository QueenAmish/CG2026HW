"""Verify the actual stage screen, seat count, roof openings and footprint in the saved artifact."""

import json
from collections import defaultdict
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model.blend"),load_ui=False)
data=json.loads((ROOT/"model.json").read_text(encoding="utf-8"))
mesh={o.get("component_id"):o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"}
basis=data["design_representation"]["campus_basis_transform"]
origin=Vector((*basis["origin"],0))
axes=(Vector((*basis["x_hat"],0)),Vector((*basis["y_hat"],0)),Vector((0,0,1)))


def local(v):
    return [(v-origin).dot(a) for a in axes]


def world(x,y,z):
    return origin+x*axes[0]+y*axes[1]+z*axes[2]


def points(o,material=None):
    if material is None:
        return [local(o.matrix_world@v.co) for v in o.data.vertices]
    slots={i for i,s in enumerate(o.material_slots) if s.material.name==material}
    return [local(o.matrix_world@o.data.vertices[j].co) for j in
            {j for p in o.data.polygons if p.material_index in slots for j in p.vertices}]


def seat_boundaries(o):
    slots={i for i,s in enumerate(o.material_slots) if s.material.name=="fabric"}
    J=defaultdict(set)
    for f in o.data.polygons:
        if f.material_index not in slots:
            continue
        js=list(f.vertices)
        for a,b in zip(js,js[1:]+js[:1]):
            J[a].add(b)
            J[b].add(a)
    seen=set()
    bounds=[]
    for v in J:
        if v in seen:
            continue
        trace={v}
        stack=[v]
        while stack:
            top=stack.pop()
            for q in J[top]-trace:
                trace.add(q)
                stack.append(q)
        seen.update(trace)
        vv=[local(o.matrix_world@o.data.vertices[k].co) for k in trace]
        mins,maxs=[[f(p[k] for p in vv) for k in range(3)] for f in (min,max)]
        bounds.append((mins,maxs))
    return bounds


def roof_bvh(ids):
    pts,polys=[],[]
    for key in ids:
        o=mesh[key]
        n=len(pts)
        pts.extend(o.matrix_world@v.co for v in o.data.vertices)
        polys.extend([n+i for i in f.vertices] for f in o.data.polygons)
    return BVHTree.FromPolygons(pts,polys)


def validate():
    signal=points(mesh["l1-led-screen"],"screen")
    ranges=[max(p[k] for p in signal)-min(p[k] for p in signal) for k in (0,2)]
    if max(abs(a-b) for a,b in zip(ranges,(6.4,3.3)))>.001:
        raise ValueError(ranges)
    l1=next(level["floor_z_m"] for level in data["levels"] if level["id"]=="L1")
    stools=seat_boundaries(mesh["l1-auditorium-250"])
    count=sum(1 for a,b in stools if a[2]>l1+.53 and b[2]>l1+.86
              and .34<b[0]-a[0]<.44 and b[2]-a[2]>.28)
    if count!=250:
        raise ValueError(f"Blender mesh seat backs found {count}")
    roof=roof_bvh(["roof-hall","roof-hall-south","roof-hall-wall-interface"])
    tests=[]
    for i,(x,y) in enumerate(((.27,-28.1),(-3.72,-27.72),(3.84,-27.72)),1):
        central_open=roof.ray_cast(world(x,y,41),Vector((0,0,-1)),20.)[0] is None
        if not central_open:
            raise ValueError(f"Roof geometry occludes cupola {i}")
        if f"vent-{i}-curb" not in mesh or f"vent-{i}-hat" not in mesh:
            raise ValueError(f"Unconnected cupola model {i}")
        tests.append(dict(cupola=i,centre_open_through_main_roof=True,editable_curb_and_hat_present=True))
    floor=mesh["floor-B1"]
    b1=next(level["floor_z_m"] for level in data["levels"] if level["id"]=="B1")
    floor.data.calc_loop_triangles()
    area=0
    for tri in floor.data.loop_triangles:
        q=[local(floor.matrix_world@floor.data.vertices[i].co) for i in tri.vertices]
        if max(abs(v[2]-b1) for v in q)>.001:
            continue
        a,b,c=q
        area+=abs((b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]))/2
    ref=data["design_representation"]["frozen_plot_area_m2"]
    if abs(area-ref)>.005:
        raise ValueError(f"B1 footprint {area} versus frozen {ref}")
    out=dict(status="passed",part_id=data["part_id"],model_geometry_faces=sum(len(o.data.polygons) for o in mesh.values()),
             screen_mesh_width_height_m=ranges,auditorium_individual_seats=count,connected_upholstery_parts=len(stools),
             actual_saved_b1_footprint_m2=area,r001_frozen_plot_m2=ref,cupola_opening_checks=tests)
    (ROOT/"实体专项检查.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(out,ensure_ascii=False))


if __name__=="__main__":
    validate()
