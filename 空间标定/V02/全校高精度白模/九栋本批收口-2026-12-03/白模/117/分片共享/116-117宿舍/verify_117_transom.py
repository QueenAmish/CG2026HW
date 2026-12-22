
"""Reopen 117 and independently count the pane meshes, frame joints, and clear passage."""

from hashlib import file_digest, sha256
import json
from pathlib import Path
import struct
import sys

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from verify_saved import tree,world_points
from yard_layout import YardPlan


def open_objects(folder):
    bpy.ops.wm.open_mainfile(filepath=str(folder/"model.blend"),load_ui=False)
    bpy.context.view_layer.update()
    return {obj["component_id"]:obj for obj in bpy.data.collections["Campus_Model"].all_objects}


def hash_mesh(obj):
    state=sha256()
    for v in world_points(obj):
        state.update(struct.pack("<3f",*v))
    for face in obj.data.polygons:
        points=list(face.vertices)
        state.update(struct.pack(f"<{len(points)+1}I",len(points),*points))
    return state.hexdigest()


def component_bounds(obj,frame):
    sons=[[] for _ in obj.data.vertices]
    for edge in obj.data.edges:
        a,b=edge.vertices
        sons[a].append(b)
        sons[b].append(a)
    centers=world_points(obj)
    seen=set()
    boxes=[]
    for i in range(len(sons)):
        if i in seen:
            continue
        todo=[i]
        group=[]
        while todo:
            x=todo.pop()
            if x in seen:
                continue
            seen.add(x)
            p=centers[x]
            group.append((*frame.uv(p.x,p.y),p.z))
            todo.extend(sons[x])
        box=list(zip(*group))
        boxes.append([min(row) for row in box]+[max(row) for row in box])
    return boxes


def compare_pair(a,b):
    return [min(a[i+3],b[i+3])-max(a[i],b[i]) for i in range(3)]


def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def audit(root,old):
    model=json.loads((root/"model.json").read_text("utf-8"))
    source=json.loads((root/"campus_input.json").read_text("utf-8"))
    spec=model["north_entry_transom"]
    l,r,z,upper=spec["nominal_door_aperture_local_x_and_world_z_m"]
    y=spec["local_facade_v_m"]
    transom=upper-.38
    frame=YardPlan(source["frozen_plan"])

    prior=open_objects(old)
    before={k:hash_mesh(obj) for k,obj in prior.items()}
    objects=open_objects(root)
    assert before.keys()==objects.keys()
    differences=sorted(k for k,obj in objects.items() if hash_mesh(obj)!=before[k])
    permitted=sorted((spec["frames_component_id"],spec["pane_component_id"]))
    assert differences==permitted,differences
    door=objects[spec["frames_component_id"]]
    glass=objects[spec["pane_component_id"]]
    opaque=tree([door])
    glazing=tree([glass])

    def across(bvh,u,h):
        start=Vector(frame.xyz((u,y+.14,h)))
        end=Vector(frame.xyz((u,y-.38,h)))
        diff=end-start
        return bvh.ray_cast(start,diff.normalized(),diff.length)[0]

    def within(box):
        return l-.006<=box[0]<box[3]<=r+.006 and box[2]>=transom+.012
    pane_islands=sorted(rounds for rounds in component_bounds(glass,frame)
                        if within(rounds) and upper-.050<rounds[5]<upper-.041)
    assert len(pane_islands)==4,pane_islands
    bars=component_bounds(door,frame)
    struts=sorted(row for row in bars if within(row) and row[3]-row[0]<.050
                  and transom+.011<row[2]<transom+.021 and upper-.045<row[5]<upper-.032)
    assert len(struts)==3,struts
    sill=next(a for a in bars if a[3]-a[0]>r-l-.13
              and abs(a[2]-transom+.022)<.005 and abs(a[5]-transom-.022)<.005)
    head=next(a for a in bars if a[3]-a[0]>r-l-.13 and abs(a[5]-upper)<.003
              and abs(a[2]-upper+.048)<.006)
    joints=[]
    for rect in struts:
        up,down=compare_pair(rect,head),compare_pair(rect,sill)
        assert min(up)>0 and min(down)>0,(rect,head,sill)
        joints.append({"meeting_head_joint_z_overlap_m":up[2],"meeting_sill_joint_z_overlap_m":down[2]})
    for i,rect in enumerate(pane_islands):
        u=(rect[0]+rect[3])/2
        for h in (transom+.055,transom+.162,upper-.070):
            assert across(glazing,u,h) is not None and across(opaque,u,h) is None,(rect,h)
        for j in (i-1,i):
            if 0<=j<len(struts):
                meeting=compare_pair(rect,struts[j])
                assert min(meeting)>0,(rect,struts[j],meeting)
    samples=0
    for t in range(251):
        u=l+.062+(r-l-.124)*t/250
        for h in (transom+.04,transom+.149,upper-.065):
            assert across(glazing,u,h) is not None or across(opaque,u,h) is not None,(u,h)
            samples+=1

    walking=tree([door,glass,objects["D117-L1-court-wall"]])
    access=[]
    u=(l+r)/2
    for du in (-.42,0.,.42):
        for h in (.07,.68,1.48,2.025):
            assert across(walking,u+du,z+h) is None,(du,h)
            access.append([du,h])
    b=json.loads((root/'design.json').read_text('utf-8'))
    source_b=json.loads((old/'design.json').read_text('utf-8'))
    assert b.pop('entry_detail_base_revision')==source_b['revision']
    b['revision']=source_b['revision']
    assert b==source_b
    frozen={}
    for name in ("campus_input.json","terrain_input.json.gz","site_display.json.gz"):
        m=digest(root/name)
        assert m==digest(old/name),name
        frozen[name]=m
    result={
        "passed":True,"candidate_blend_sha256":digest(root/"model.blend"),
        "prior_furnished_candidate_sha256":digest(old/"model.blend"),"modified_geometry_objects":differences,
        "inherited_geometry_count":len(objects)-len(differences),"frozen_inputs":frozen,
        "separate_top_pane_meshes":len(pane_islands),"internal_mullions":len(struts),
        "pane_clear_surface_spans_m":[r[3]-r[0] for r in pane_islands],
        "glass_thickness_m":[r[4]-r[1] for r in pane_islands],
        "framing_joints":joints,
        "ray_count_transom_section":samples,"passage_ray_offsets_relative_to_door_floor_m":access,
    }
    (root/"117北门亮窗与通行专项回读.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n","utf-8")
    print("Four panes, three posts and open walking envelope verified.")


if __name__=="__main__":
    audit(*[Path(s).resolve() for s in sys.argv[sys.argv.index("--")+1:]])

