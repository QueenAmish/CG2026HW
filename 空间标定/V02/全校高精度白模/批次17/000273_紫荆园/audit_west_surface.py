"""Saved-model check for the west bay glazing, planar overlaps, and porch supports."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from zijing_geometry import local, world
from audit_zijing import triangle_soup


def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def triangle_overlap(first,second):
    polygon=list(first)
    target=list(second)
    if cross(*target)<0:
        target.reverse()
    for ka,kb in zip(target,target[1:]+target[:1]):
        if not polygon:
            return 0.0
        clipped=[]
        for a,b in zip(polygon,polygon[1:]+polygon[:1]):
            s,t=cross(ka,kb,a),cross(ka,kb,b)
            aa,bb=s>=-1.e-10,t>=-1.e-10
            if aa:
                clipped.append(a)
            if aa!=bb and abs(s-t)>1.e-12:
                w=s/(s-t)
                clipped.append(((1-w)*a[0]+w*b[0],(1-w)*a[1]+w*b[1]))
        polygon=clipped
    if len(polygon)<3:
        return 0.0
    return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(polygon,polygon[1:]+polygon[:1])))*.5


def collect(ob,dep,levels):
    obj=ob.evaluated_get(dep)
    mesh=obj.to_mesh()
    try:
        mesh.calc_loop_triangles()
        mat=obj.matrix_world
        points=[local(mat@v.co) for v in mesh.vertices]
        for f in mesh.loop_triangles:
            q=[points[i] for i in f.vertices]
            for axis in (0,1):
                p=[v[axis] for v in q]
                if max(p)-min(p)>.00003:
                    continue
                mean=sum(p)/3
                if axis==0 and mean> -1.53 or axis==1 and not 8.00<mean<8.33:
                    continue
                plane=round(mean,4)
                other=1-axis
                triangle=[(v[other],v[2]) for v in q]
                area=cross(*triangle)/2
                if abs(area)<.00000001:
                    continue
                bounds=tuple(min(x[i] for x in triangle) for i in range(2))+tuple(max(x[i] for x in triangle) for i in range(2))
                levels[(axis,plane,area>0)].append((ob["component_id"],triangle,bounds))
    finally:
        obj.to_mesh_clear()


def overlap_check(obs):
    planes=defaultdict(list)
    deps=bpy.context.evaluated_depsgraph_get()
    for ob in obs:
        collect(ob,deps,planes)
    overlaps=defaultdict(float)
    for (axis,plane,_),faces in planes.items():
        for i,(id_a,a,bx) in enumerate(faces):
            for id_b,b,by in faces[i+1:]:
                if id_a==id_b or bx[2]<=by[0] or by[2]<=bx[0] or bx[3]<=by[1] or by[3]<=bx[1]:
                    continue
                overlap=triangle_overlap(a,b)
                if overlap>.0000008:
                    overlaps[(axis,plane,*sorted((id_a,id_b)))]+=overlap
    return [dict(axis=("U","V")[a],plane_m=p,first=k,second=l,overlap_m2=round(v,7))
            for (a,p,k,l),v in sorted(overlaps.items())],sum(len(x) for x in planes.values())


def step_support(index):
    deps=bpy.context.evaluated_depsgraph_get()
    surface=triangle_soup([index["site-v01-adjustment"]],deps)
    step_solids=triangle_soup([ob for key,ob in index.items() if key.startswith("west-hotel-porch-block-")],deps)
    probes=[]
    for x in (-2.28,-1.93,-1.48):
        for y in (-.70,1.62,6.52,11.71):
            top=Vector(world((x,y,17.44)))
            bottom=Vector(world((x,y,13.50)))
            grade=surface.ray_cast(top,Vector((0,0,-1)),5)[0]
            base=step_solids.ray_cast(bottom,Vector((0,0,1)),5)[0]
            surface_top=step_solids.ray_cast(top,Vector((0,0,-1)),5)[0]
            contact=grade is not None and base is not None and surface_top is not None
            gap=None if not contact else max(0,base.z-grade.z)
            probes.append({"u_m":x,"v_m":y,"base_to_ground_gap_m":gap,"footing_contact":contact and gap<.006})
    return probes


def main():
    blob=ROOT/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(blob),load_ui=False)
    bpy.context.view_layer.update()
    obs=[ob for ob in bpy.data.collections["Campus_Model"].all_objects if ob and ob.type=="MESH"]
    index={o["component_id"]:o for o in obs}
    selected=[o for key,o in index.items() if "-W-projecting-room" in key]
    records,count=overlap_check(selected)
    steps=step_support(index)
    answer={
        "file_sha256":hashlib.sha256(blob.read_bytes()).hexdigest(),
        "examined_projecting_room_meshes":len(selected),
        "analyzed_outward_vertical_triangles":count,
        "positive_area_same_facing_plane_pairs":records,
        "base_of_west_steps_direct_probes":steps,
    }
    output=ROOT/"check_west_surface_R02.json"
    output.write_text(json.dumps(answer,indent=2)+"\n","utf8")
    print("West projecting-room planar pairs =",len(records),"Step probes =",sum(r["footing_contact"] for r in steps),"/",len(steps))
    for row in records[:28]: print(row)


if __name__=="__main__":
    main()
