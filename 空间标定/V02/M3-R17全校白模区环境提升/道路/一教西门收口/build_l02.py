"""Produce the confirmed local 348 stair profile, exterior apron kit, and signatures."""

import json
from pathlib import Path
from random import Random
import sys

import bmesh
import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from l02_data import APRON, ASSET, AS_IS, FINAL, GROUP, HERE, IDENTITY, RESULT, V02, read,sha,write
import l02_finish as finish

AUTHORING=V02/"全校高精度白模/批次13重制/000291_第一教学楼/model.blend"
EDITABLE=HERE/"000291西阶收短可编辑派生.blend"


def sample(apron,u,t):
    station=np.asarray(apron["join"])
    outer_s=float(np.interp(u,station[:,0],station[:,1]))
    edge_z=float(np.interp(u,station[:,0],station[:,2]))
    return (apron["toe"]+(outer_s-apron["toe"])*t,u,
            apron["toe_grade_z"]+(edge_z-apron["toe_grade_z"])*t)


def shade(group_name,shade_index):
    name=f"R17.1 一教新平坪 · {group_name} {shade_index+1}"
    m=bpy.data.materials.new(name)
    factor=(.93,.97,1.015,1.05)[shade_index%4]
    base=(.305,.285,.25) if group_name=="铺砂床" else (.433,.404,.361)
    color=tuple(c*factor for c in base)
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    t=m.node_tree
    b=t.nodes.get("Principled BSDF")
    b.location=(520,100)
    b.inputs["Roughness"].default_value=.77 if group_name=="接续石铺" else .87
    b.inputs["Specular IOR Level"].default_value=.27
    coordinate=t.nodes.new("ShaderNodeNewGeometry")
    coordinate.label="与原西门石材同世界米制"
    coordinate.location=(-770,180)
    noise=t.nodes.new("ShaderNodeTexNoise")
    noise.location=(-510,140)
    noise.label="石英和风化细粒"
    noise.inputs["Scale"].default_value=235
    noise.inputs["Detail"].default_value=2.4
    t.links.new(coordinate.outputs["Position"],noise.inputs["Vector"])
    natural=t.nodes.new("ShaderNodeValToRGB")
    natural.location=(-140,200)
    palette=natural.color_ramp
    palette.elements[0].position=.12
    palette.elements[1].position=.87
    palette.elements[0].color=(*(x*.87 for x in color),1.)
    palette.elements[1].color=(*(x*1.07 for x in color),1.)
    t.links.new(noise.outputs["Fac"],natural.inputs["Fac"])
    t.links.new(natural.outputs["Color"],b.inputs["Base Color"])
    perturb=t.nodes.new("ShaderNodeBump")
    perturb.location=(210,-80)
    perturb.inputs["Distance"].default_value=.0016
    perturb.inputs["Strength"].default_value=.18
    t.links.new(noise.outputs["Fac"],perturb.inputs["Height"])
    t.links.new(perturb.outputs["Normal"],b.inputs["Normal"])
    return m


def local_object(group,detail,vertices,faces,slots,grades):
    identity=IDENTITY+"/"+detail
    base=finish.from_suz(-1.5,0,17.1)
    xyz=[finish.from_suz(*p)-base for p in vertices]
    data=bpy.data.meshes.new(identity)
    data.from_pydata(xyz,[],faces)
    data.update()
    for m in grades:
        data.materials.append(m)
    data.polygons.foreach_set("material_index",slots)
    bm=bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    n=sum(not e.is_manifold for e in bm.edges)
    if n:
        raise ValueError([identity,"外侧承托实体边不闭合",n])
    bm.to_mesh(data)
    bm.free()
    obj=bpy.data.objects.new(identity,data)
    obj.location=base
    obj["component_id"]=identity
    obj["r171_l02_roads"]=1
    obj["source_components"]='["CAMPUS/R06/ENTRY/000291", "west_gate_stone_risers_and_bearing_landing"]'
    group.objects.link(obj)
    return obj


def foundation(group,apron):
    s=[]
    for u,*_ in apron["join"]:
        start,_,start_z=sample(apron,u,0.)
        edge,_,edge_z=sample(apron,u,1.)
        # A thin backed mortar return takes the existing old stone joints across the toe.
        s.extend([(start,u,start_z-.013),(edge,u,edge_z-.013),(.146,u,edge_z-.014),
                  (.146,u,apron["bottom_z"]),(start,u,apron["bottom_z"])])
    ring=5
    faces=[tuple(range(ring))]
    for i in range(len(apron["join"])-1):
        a=i*ring
        for j in range(ring):
            k=(j+1)%ring
            faces.append((a+j,a+ring+j,a+ring+k,a+k))
    n=len(s)
    faces.append(tuple(reversed(range(n-ring,n))))
    return local_object(group,"APRON-BEARING",s,faces,[0]*len(faces),[shade("铺砂床",0)])


def stone(group,apron):
    rng=Random(348290)
    vertices=[];faces=[];slots=[]
    lo,hi=apron["u_bounds"]
    for k in range(5):
        a,b=k*.2+.0011,(k+1)*.2-.0011
        stagger=.323 if k%2 else 0
        for start in np.arange(lo-stagger,hi,.646):
            u0=max(lo,start+.0022)
            u1=min(hi,start+.646-.0025)
            if u1-u0<.05:
                continue
            radius=.0034
            local=[(u0+radius,a),(u1-radius,a),(u1,a+.0014),(u1,b-.0014),
                   (u1-radius,b),(u0+radius,b),(u0,b-.0014),(u0,a+.0014)]
            top=[sample(apron,u,t) for u,t in local]
            lower=[(s,u,z-.033) for s,u,z in top]
            offset=len(vertices)
            vertices.extend(top+lower)
            f=[tuple(offset+i for i in range(8)),tuple(offset+i for i in range(15,7,-1))]
            for i in range(8):
                j=(i+1)%8
                f.append((offset+i,offset+8+i,offset+8+j,offset+j))
            faces.extend(f)
            slots.extend([rng.choice((0,1,1,2,2,3))]*len(f))
    return local_object(group,"APRON-PAVING",vertices,faces,slots,[shade("接续石铺",i) for i in range(4)])


def open_scene(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    return bpy.context.scene


def save(path):
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)


def build():
    scene=open_scene(AUTHORING)
    editable=finish.apply_building(scene)
    save(EDITABLE)
    edited=finish.review_building(open_scene(EDITABLE))
    edited["sha256"]=sha(EDITABLE)
    if not edited["passed"]:
        raise ValueError("分件版一教复验失败")
    write(HERE/"一教西阶合批前回读.json",edited)
    scene=open_scene(AS_IS)
    finish.apply_building(scene)
    group=bpy.data.collections.new(GROUP)
    group[finish.FLAG]=1
    scene.collection.children.link(group)
    apron=read(APRON)
    foundation(group,apron)
    stone(group,apron)
    bpy.data.libraries.write(str(ASSET),{group},fake_user=True,compress=True)
    finish.rollback_site(scene)
    appended=finish.apply_site(scene)
    repeat=finish.apply_site(scene)
    if not appended["applied"] or repeat["applied"]:
        raise ValueError("新平坪重复调用验收失败")
    save(FINAL)
    verification=finish.review_site(open_scene(FINAL))
    verification.update({"sha256":sha(FINAL),"kit_sha256":sha(ASSET),"editable_trial":editable,
                         "appended":appended,"repeat":repeat})
    write(RESULT,verification)
    print("L02_APRON_REOPEN",verification["passed"],verification["empty_support_locations"],
          verification["apron_local_max_step_m"],verification["kit_sha256"],flush=True)
    if not verification["passed"]:
        raise ValueError("一教外侧新平坪与旧铺装接缝仍待解决")


if __name__=="__main__":
    build()
