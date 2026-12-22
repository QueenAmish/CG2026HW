"""Reversible near-view refinement of the already approved 348 west photo variant."""

from collections import Counter
import json
from math import cos, pi, sin
from pathlib import Path
import sys

sys.dont_write_bytecode=True
import bmesh
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from probe348near import (CODE,GROUP,LAMP,SOFFIT,PRIOR,PREFIX,UP,U,V,by_id,coords,local,optical_blocks,visible_hit,xyz)
sys.path.insert(0,str(PRIOR))
import west_photo348 as old

MARK="r171_348_west_near"
NEW_GROUP="R17.1 348 · 西门近看收口"
NEW_ID="R171/000291/WESTNEAR/"
FRONT_PANEL_U=.978
RAIL_BOTTOM=21.517
PANEL_TOP=21.431
PANEL_SKIN=.012
RELIEF_Z=21.290
OPTICAL=(0,50,100,150)
DISPLAY_SIZES=(.820,.066,.044)
NOTICE=(1.057,1.411,25.7638,18.338,18.888)
PALETTE={
    "red_edge":("995e50",.67,.096,.10),
    "red_rail":("965e4b",.57,.073,.035),
    "old_plinth":("8f5c4b",.66,.083,.08),
    "pale_panel":("c4bb9d",.67,.078,.022),
    "pale_relief":("c5bca0",.63,.070,.012),
    "frame_black":("242824",.37,.060,0.),
    "frame_joint":("262625",.72,.044,0.),
}


def geom():
    return ([],[],[])


def finish(key,source):
    name=f"348 西门近看 · {key} · {source.name.rsplit(' ',1)[-1]}"
    if bpy.data.materials.get(name):
        return bpy.data.materials[name]
    material=source.copy()
    material.name=name
    material[MARK]=key
    # Keep the prior role tags so the earlier variant remains reviewable.
    color,rough,variation,weather=PALETTE[key]
    rgba=old.previous.shader17.srgba(color)
    finish_node=material.node_tree.nodes.get("R17 Surface Finish") if material.node_tree else None
    if finish_node:
        finish_node.inputs["Color Target"].default_value=rgba
        finish_node.inputs["Color Variation"].default_value=variation
        finish_node.inputs["Material Roughness"].default_value=rough
        finish_node.inputs["Moisture"].default_value=weather
        finish_node.inputs["Moisture Ceiling Z"].default_value=21.28 if key=="red_edge" else 21.62
        if key=="red_edge":
            finish_node.inputs["Texture Stretch"].default_value=(.9,1.,.57)
    shader=old.previous.shader17.surface_node(material)
    if not finish_node and shader:
        shader.inputs["Base Color"].default_value=rgba
    if key=="frame_black" and shader:
        shader.inputs["Metallic"].default_value=.42
    material.diffuse_color=rgba
    return material


def simple(name,color,rough,metal=0.):
    if bpy.data.materials.get(name):
        return bpy.data.materials[name]
    material=bpy.data.materials.new(name)
    material[MARK]="service_detail"
    material.use_nodes=True
    material.diffuse_color=(*color,1.)
    bsdf=material.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value=material.diffuse_color
    bsdf.inputs["Roughness"].default_value=rough
    bsdf.inputs["Metallic"].default_value=metal
    return material


def mesh_data(title,assembly,mats):
    vertices,faces,labels=assembly
    mesh=bpy.data.meshes.new(title)
    mesh.from_pydata(vertices,[],faces)
    for mat in mats:
        mesh.materials.append(mat)
    if len(faces)!=len(labels):
        raise ValueError("Each new polygon needs a finish")
    for p,slot in zip(mesh.polygons,labels,strict=True):
        p.material_index=slot
    mesh.update()
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def box(assembly,bounds,slot):
    u,v,z,a,b,c=bounds
    p=[(u,v),(a,v),(a,b),(u,b)]
    old.add_prism(assembly,p,(z,c),2,slot)


def tube(assembly,u0,u1,v,z,radius,slot,segments=18):
    p=[(v+radius*cos(2*pi*j/segments),z+radius*sin(2*pi*j/segments)) for j in range(segments)]
    old.add_prism(assembly,p,(u0,u1),0,slot)


def emit(group,part,detail,assembly,mats,role):
    cid=NEW_ID+detail
    obj=bpy.data.objects.new(cid,mesh_data(cid,assembly,mats))
    group.objects.link(obj)
    obj["component_id"]=cid
    obj["part_id"]=part["part_id"]
    obj["entity_id"]=part["entity_id"]
    obj["geometry_revision"]=str(part["geometry_revision"])+"-WEST-NEAR"
    obj["evidence_state"]="photo_estimated"
    obj["size_state"]="inferred"
    obj["role"]=role
    obj[MARK]=True
    return obj


def window_and_age(index):
    counts=Counter()
    for key,obj in index.items():
        if key==PREFIX+"fascia":
            rules={"fascia-rose":"red_edge"}
        elif key.startswith((PREFIX+"rail/",PREFIX+"post/")):
            rules={"red-rail":"red_rail"}
        elif key.startswith("L3_west_low_310_311_312_front_") and key.endswith("_sliding_frames"):
            rules={"window-dark-frame":"frame_black","ridge-frame-joint":"frame_joint"}
        else:
            continue
        for i,slot in enumerate(obj.material_slots):
            mat=slot.material
            candidate=rules.get(mat.get(old.KEY)) if mat else None
            if candidate:
                counts[candidate]+=sum(poly.material_index==i for poly in obj.data.polygons)
                yield obj,i,candidate


def panel_width(j):
    near,far=old.BALCONY_V
    module=(far-near)/old.N
    a=near+j*module
    return a+.069,a+module-.069


def panel_data(title,j,palette):
    a,b=panel_width(j)
    # Single section through the real sill and panel. No extra overlapping cap under the open slit.
    section=((.948,21.088),(1.119,21.088),(1.119,21.148),(1.106,21.160),(1.106,21.421),
             (1.094,PANEL_TOP),(.990,PANEL_TOP),(FRONT_PANEL_U,21.420),(FRONT_PANEL_U,21.171),
             (.953,21.157),(.948,21.146))
    piece=geom()
    old.add_prism(piece,section,(a,b),1,0)
    for i in range(len(section)):
        z=(section[i][1]+section[(i+1)%len(section)][1])/2.
        if z<21.159:
            piece[2][i+2]=1
    return mesh_data(title,piece,palette)


def ribbon(center,width):
    profile=((-0.50,.036),(-.39,.038),(-.25,.017),(-.10,-.011),(.035,-.026),(.17,-.014),(.30,.012),
             (.42,.044),(.50,.073),(.47,.062),(.37,.048),(.235,.037),(.11,.021),(-.015,.013),(-.15,.020),(-.29,.027),(-.42,.034))
    result=[]
    for i in range(len(profile)):
        shape=[profile[(i+j)%len(profile)] for j in (-1,0,1,2)]
        for step in (.0,.25,.5,.75):
            point=[]
            for a,b,c,d in zip(*shape,strict=True):
                t=step
                point.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
            result.append((center+point[0]*width,RELIEF_Z+point[1]*.74))
    return result


def ornament_data(title,j,mat):
    a,b=panel_width(j)
    c=(a+b)/2.
    pattern=ribbon(c,(b-a)*.52)
    points=[];faces=[];labels=[]
    for u,scale in ((.984,1.),(.975,1.),(FRONT_PANEL_U-PANEL_SKIN,.933)):
        points.extend(xyz(u,c+(v-c)*scale,RELIEF_Z+(z-RELIEF_Z)*scale) for v,z in pattern)
    n=len(pattern)
    for k in range(2):
        start=k*n
        for i in range(n):
            end=(i+1)%n
            faces.append((start+i,start+end,start+n+end,start+n+i))
            labels.append(0)
    faces.extend((tuple(reversed(range(n))),tuple(range(2*n,3*n))));labels.extend((0,0))
    return mesh_data(title,(points,faces,labels),[mat])


def rail_data(title,j,mat):
    v0,v1=old.BALCONY_V
    w=(v1-v0)/old.N
    a=v0+j*w+.063
    return mesh_data(title,old.mesh_box((.948,a,RAIL_BOTTOM,1.127,a+w-.126,21.605),0,.006),[mat])


def camera_lamp_positions(scene,index):
    actual=optical_blocks(index[LAMP])
    stations=((2.5244,12.9002,"原位置推定"),(2.5244,16.6513,"原位置推定"),
              (4.5400,19.3290,"已辨灯迹按既有底板反投影，轴位估读"),(4.1150,24.8940,"已辨灯迹按既有底板反投影，轴位估读"))
    plan=[]
    for existing,(u,v,evidence) in zip(actual,stations,strict=True):
        bearings=[visible_hit(scene,xyz(u+du,v+dv,20.54),UP,skip=(LAMP,),distance=.57)
                  for du,dv in ((0.,0.),(-.38,-.021),(-.38,.021),(.38,-.021),(.38,.021))]
        if any(not b or b["id"] not in (SOFFIT,"L3_west_portico_bearing_slab") or b["normal"][2]>-.95 for b in bearings):
            raise ValueError(f"No saved soffit for {existing['source_face']} at local UV {(u,v)}")
        z=bearings[0]["point"][2]
        if any(abs(p["point"][2]-z)>.006 for p in bearings):
            raise ValueError("The linear fixture crosses a step under the saved slab")
        plan.append({"source_face":existing["source_face"],"old_local_face":existing["local_face"],"old_bounds":existing["bounds"],
                     "new_uv":[u,v],"new_support_z":z,"support":bearings,"evidence":evidence})
    return plan


def optics_snapshot(obj):
    transform=obj.matrix_world
    normal=transform.inverted_safe().to_3x3().transposed()
    return {str(i):{"native_face":i,"vertices_world_m":[coords(transform @ obj.data.vertices[k].co) for k in obj.data.polygons[i].vertices],
                    "center_world_m":coords(transform @ obj.data.polygons[i].center),
                    "normal_world":coords((normal @ obj.data.polygons[i].normal).normalized())} for i in OPTICAL}


def new_lamp_data(obj,plan):
    mesh=obj.data.copy()
    mesh.name="348 西门近看 · 原四灯窄壳及保持面序"
    shell=simple("348 西门近看 · 灯壳深铅灰",(.16,.155,.139),.53,.43)
    lens=simple("348 西门近看 · 窄灯反光底面",(.49,.48,.44),.44,.10)
    mesh.materials.append(shell)
    mesh.materials.append(lens)
    transform=obj.matrix_world
    inverse=transform.inverted_safe()
    for j,item in enumerate(plan):
        u,v=item["new_uv"]
        z=item["new_support_z"]
        a,b=item["old_bounds"]
        center=item["old_local_face"]
        for i in range(64*j,64*(j+1)):
            p=local(transform @ mesh.vertices[i].co)
            x=u+(p.x-center[0])*.820/(b[0]-a[0])
            y=v+(p.y-center[1])*.066/(b[1]-a[1])
            height=z-.044+.046*(p.z-a[2])/(b[2]-a[2])
            mesh.vertices[i].co=inverse @ xyz(x,y,height)
        for p in mesh.polygons[j*50:j*50+50]:
            p.material_index=len(mesh.materials)-(1 if p.index==item["source_face"] else 2)
    mesh.update()
    return mesh


def mounts(group,reference,plan):
    holder=simple("348 西门近看 · 贴板件与灯口",(.18,.171,.148),.51,.34)
    tube_mat=simple("348 西门近看 · 乳白玻管",(.52,.51,.46),.39,.05)
    for j,item in enumerate(plan,1):
        u,v=item["new_uv"]
        z=item["new_support_z"]
        piece=geom()
        for end in (-1.,1.):
            t=u+end*.319
            box(piece,(t-.031,v-.031,z-.022,t+.031,v+.031,z+.006),0)
            tube(piece,t-.020,t+.020,v,z-.051,.015,0)
        tube(piece,u-.311,u+.311,v,z-.051,.0116,1)
        obj=emit(group,reference,f"tube/{j:02d}",piece,[holder,tube_mat],"portico_linear_tube")
        obj["paired_source_face"]=item["source_face"]
        obj["supports"]=item["support"][0]["id"]


def make_notice(scene,group,reference):
    a,b,v,z,h=NOTICE
    board=geom()
    back=simple("348 西门近看 · 公告白纸和面板",(.675,.67,.635),.78)
    blue=simple("348 西门近看 · 公告钴蓝边",(.039,.087,.186),.69)
    ink=simple("348 西门近看 · 远观字行",(.20,.211,.225),.77)
    frame=simple("348 西门近看 · 公告细边",(.45,.458,.445),.48,.21)
    support=[visible_hit(scene,xyz(u,25.70,t),V,distance=.125) for u in (a+.022,b-.022) for t in (z+.024,h-.026)]
    if any(not hit or hit["id"]!=PREFIX+"column-joints/04" or abs(hit["point"][1]-25.7656)>.003 for hit in support):
        raise ValueError(f"Notice does not attach to the actual north visible pale shaft: {support}")
    box(board,(a,v-.006,z,b,v+.003,h),3)
    box(board,(a+.006,v-.008,z+.008,b-.006,v-.005,h-.009),0)
    box(board,(a+.012,v-.009,h-.071,b-.012,v-.007,h-.018),1)
    for j in range(9):
        zz=h-.127-j*.038
        for u,u_end in ((a+.033,a+.126),(a+.175,b-.023-(j%3)*.018)):
            box(board,(u,v-.0094,zz,u_end,v-.0085,zz+.0041),2)
    obj=emit(group,reference,"notice/north-pier",board,[back,blue,ink,frame],"small_notice")
    obj["reading"]= "原照蓝色抬头、白底和正文行。字样未辨，实体以不可释读字行表示。"
    obj["support_world_faces"]=json.dumps(support,ensure_ascii=False)


def selection(scene):
    index=by_id(scene)
    exterior=bpy.data.collections.get(f"Exterior_{CODE}")
    predecessor=exterior.children.get(GROUP) if exterior else None
    if not predecessor or LAMP not in index or SOURCE_REFERENCE not in index:
        raise ValueError("Apply the released west photo variant to local editable 000291 before this near-view increment")
    return exterior,index


SOURCE_REFERENCE=old.previous.COLUMNS


def group_for(scene):
    found=bpy.data.collections.get(f"Exterior_{CODE}")
    return found.children.get(NEW_GROUP) if found else None


def apply(scene,code=CODE):
    if str(code)!=CODE:
        return {"code":str(code),"passed":True,"applicable":False}
    exterior,index=selection(scene)
    if group_for(scene):
        return review(scene,code)
    lights=index[LAMP]
    prep=camera_lamp_positions(scene,index)
    before=optics_snapshot(lights)
    group=bpy.data.collections.new(NEW_GROUP)
    exterior.children.link(group)
    groups={}
    for j in range(old.N):
        panel=index[PREFIX+f"panel/{j:02d}"]
        relief=index[PREFIX+f"relief/{j:02d}"]
        railing=index[PREFIX+f"rail/{j:02d}"]
        pale=finish("pale_panel",panel.material_slots[0].material)
        foot=finish("old_plinth",next(s.material for s in panel.material_slots if s.material.get(old.KEY)=="balcony-sill"))
        repl=((panel,panel_data(panel.name+" · 薄槽净口",j,[pale,foot])),
              (relief,ornament_data(relief.name+" · 低弧",j,finish("pale_relief",relief.material_slots[0].material))),
              (railing,rail_data(railing.name+" · 净口横栏",j,finish("red_rail",railing.material_slots[0].material))))
        for obj,mesh in repl:
            groups[obj.name]=[obj.data.name,obj.data.use_fake_user]
            obj.data.use_fake_user=True
            obj.data=mesh
    groups[lights.name]=[lights.data.name,lights.data.use_fake_user]
    lights.data.use_fake_user=True
    lights.data=new_lamp_data(lights,prep)
    changed=[]
    material_users={}
    for obj,j,tag in window_and_age(index):
        if obj.get("component_id","").startswith(PREFIX+"rail/"):
            continue
        slot=obj.material_slots[j]
        oldmat=slot.material
        pointer=f"prior_material_{len(changed):02d}"
        material_users.setdefault(oldmat.name,oldmat.use_fake_user)
        oldmat.use_fake_user=True
        group[pointer]=oldmat
        changed.append([obj.name,j,slot.link,pointer,oldmat.name])
        slot.link="OBJECT"
        slot.material=finish(tag,oldmat)
    reference=index[SOURCE_REFERENCE]
    mounts(group,reference,prep)
    make_notice(scene,group,reference)
    group["geometry_record"]=json.dumps(groups,ensure_ascii=False)
    group["material_record"]=json.dumps(changed,ensure_ascii=False)
    group["retained_material_users"]=json.dumps(material_users,ensure_ascii=False)
    group["planned_lamp_supports"]=json.dumps(prep,ensure_ascii=False)
    group["original_optical_faces"]=json.dumps(before)
    bpy.context.view_layer.update()
    return review(scene,code)


def review(scene,code=CODE):
    group=group_for(scene) if str(code)==CODE else None
    if not group:
        return {"code":str(code),"passed":True,"applicable":False}
    _,index=selection(scene)
    errors=[]
    actual=optics_snapshot(index[LAMP])
    original=json.loads(group["original_optical_faces"])
    support=json.loads(group["planned_lamp_supports"])
    for item in support:
        face=str(item["source_face"])
        c=local(Vector(actual[face]["center_world_m"]))
        if abs(c.z-(item["new_support_z"]-.044))>.002 or actual[face]["normal_world"][2]>-.99:
            errors.append({"lamp":face,"actual":coords(c)})
        for du in (-.30,.30):
            u,v=item["new_uv"]
            lens=visible_hit(scene,xyz(u+du,v,item["new_support_z"]-.019),UP,skip=(LAMP,),distance=.05)
            if not lens or lens["id"] not in (SOFFIT,"L3_west_portico_bearing_slab") and not lens["id"].startswith(NEW_ID+"tube/"):
                errors.append({"lamp_supported_joint":face,"reading":lens})
    openings=[]
    for j in range(old.N):
        a,b=panel_width(j)
        v=(a+b)*.5
        z=(RAIL_BOTTOM+PANEL_TOP)*.5
        start=xyz(.905,v,z)
        through=visible_hit(scene,start,U,distance=.28)
        bottom=visible_hit(scene,xyz(1.047,v,z),-UP,distance=.10)
        top=visible_hit(scene,xyz(1.039,v,z),UP,distance=.11)
        if through or not bottom or not top or bottom["id"]!=PREFIX+f"panel/{j:02d}" or top["id"]!=PREFIX+f"rail/{j:02d}":
            errors.append({"opening":j,"depth_hit":through,"bottom":bottom,"rail":top})
        openings.append({"panel":j,"clear_slot_height_m":round((top["point"][2]-bottom["point"][2]),6) if top and bottom else None,
                         "clear_depth_tested_m":.28,"back_hit_in_test_interval":through})
    notes=[o for o in group.objects if o.get("component_id")==NEW_ID+"notice/north-pier"]
    if len(notes)!=1:
        errors.append("one mounted notice is required")
    return {"code":CODE,"applicable":True,"passed":not errors,"errors":errors,"openings":openings,"lamp_supports":support,
            "old_optical_faces":original,"new_optical_faces":actual,"notice_bounds_local_uvz":NOTICE,
            "notice_supports":json.loads(notes[0]["support_world_faces"]) if notes else [],
            "existing_piece_mesh_swaps":len(json.loads(group["geometry_record"])),"retuned_slots":len(json.loads(group["material_record"]))}


def restore(scene,code=CODE):
    group=group_for(scene) if str(code)==CODE else None
    if not group:
        return {"code":str(code),"passed":True}
    for data in json.loads(group["material_record"]):
        name,j,link,pointer,*known=data
        slot=scene.objects[name].material_slots[j]
        original=group.get(pointer)
        if original is None:
            original=bpy.data.materials.get(known[0] if known else pointer)
        if original is None:
            raise ValueError(f"Missing prior material for {name}, slot {j}")
        slot.link=link
        slot.material=original
    for name,(mesh_name,was_fake) in json.loads(group["geometry_record"]).items():
        obj=scene.objects[name]
        data=obj.data
        obj.data=bpy.data.meshes[mesh_name]
        obj.data.use_fake_user=was_fake
        if data.users==0:
            bpy.data.meshes.remove(data)
    for name,value in json.loads(group.get("retained_material_users","{}")).items():
        material=bpy.data.materials.get(name)
        if material is not None:
            material.use_fake_user=value
    for obj in list(group.objects):
        if obj.get(MARK):
            bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.collections.remove(group)
    bpy.context.view_layer.update()
    return {"code":CODE,"passed":True}
