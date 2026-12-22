"""Finish only the pinned, approved R15 campus road surfaces."""

from collections import Counter
from hashlib import blake2s, sha256
import json
from pathlib import Path
import sys

import bpy
import numpy as np


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from read_r15 import digest, key, take, triangles, visible, xyz
from road_r15 import review_final as review_road


REVISION="R15-CAMPUS-ROAD-PBR-01"
WHITE_SHA="d75929bfe4b23f08052e479577cf8ef71bcd051f76f5996d3bbf49c23fa0cef8"
BASELINE=HERE/"校园道路材质已验白模基线.json"
LIBRARY=HERE.parent/"材质贴图"
LICENSE=LIBRARY/"扫描资源署名及指纹.json"
GROUND="R15/ROAD/NATIVE-GROUND"
TURN="R15/ROAD/NORTH-LAKE-TURN-JOIN"
GATE="R15/ROAD/GATE-TONGUE-STONES"
PAVING=tuple(f"R15/ROAD/R09-PAVING/{n:02d}" for n in range(1,5))
OWNED=(GROUND,TURN,GATE,*PAVING)
TONE="r15_stone_unit_tone"
UV="R15_沥青米制"
SEAM_X=369.54
ASPHALT_ORIGIN=np.array([SEAM_X,516.416],dtype=float)
ASPHALT_SIZE_M=2.10
OLD_TONE="r12_road_block_tone"


SPECS={
    1:("园北路 · 细粒沥青","R12 · 沥青 · 细粒密配",None),
    2:("逸仙路 · 花岗岩承托","R12 · 广场板面 · 浅灰细花岗岩",("#969489","#ABA79C","#BBB8AA")),
    3:("北湖通行 · 浅石承托","R12 · 广场板面 · 浅灰细花岗岩",("#9C9A8E","#ACA99C","#BDBBAE")),
    4:("逸仙路 · 浅灰花岗岩板","R12 · 广场板面 · 浅灰细花岗岩",("#9E9B90","#B3B0A5","#C7C4B6")),
    5:("北门步行 · 浅暖灰花岗岩板","R12 · 院前方板 · 暖灰花岗岩",("#A8A69A","#B7B5A7","#C7C3B6")),
    6:("北门齐平边石 · 凿面花岗岩","R12 · 路缘 · 浅灰凿面石",("#9C9D95","#B1B0A4","#C2C1B6")),
}


def face(mesh,name,default=0):
    attr=mesh.attributes.get(name)
    if attr is not None and attr.domain=="FACE":
        return take(attr.data,"value",len(mesh.polygons),np.int32)
    return np.full(len(mesh.polygons),default,dtype=np.int32)


def subjects(scene):
    acquired={}
    for o in scene.objects:
        cid=key(o)
        if cid in OWNED:
            if cid in acquired or not visible(o):
                raise ValueError(f"R15 校园道路稳定 ID 重复或不可见 {cid}")
            acquired[cid]=o
    if set(acquired)!=set(OWNED):
        raise ValueError(f"缺少已验 R15 校园道路构件 {set(OWNED)-set(acquired)}")
    return acquired


def world_mesh_hash(obj):
    f,_=triangles(obj)
    h=sha256(xyz(obj).astype("<f4").tobytes())
    h.update(f.astype("<i4").tobytes())
    return h.hexdigest()


def protected_face_hash(obj):
    h=sha256()
    m=obj.data
    h.update(take(m.loops,"vertex_index",len(m.loops),np.int32).tobytes())
    h.update(take(m.polygons,"loop_total",len(m.polygons),np.int32).tobytes())
    for a in ("source_surface_code","r15_road_zone","r15_r09_parent_face","r15_crossfall_adjusted","r15_paver_unit","r15_flush_edge"):
        if a in m.attributes:
            h.update(a.encode())
            h.update(face(m,a).astype("<i4").tobytes())
    return h.hexdigest()


def roles(o):
    m=o.data
    cid=key(o)
    if cid==GROUND:
        z=face(m,"r15_road_zone")
        code=face(m,"source_surface_code")
        if set(np.unique(z))!={0,101,102,103}:
            raise ValueError("原施工面分区 0/101/102/103 校验失败。")
        out=np.zeros(len(z),np.int32)
        out[z==101]=1
        out[(z==102)|((z==103)&(code==123))]=2
        out[(z==103)&(code!=123)]=3
        return out
    if cid==GATE:
        return np.where(face(m,"r15_flush_edge")>0,6,5).astype(np.int32)
    if cid==TURN:
        return np.full(len(m.polygons),2,dtype=np.int32)
    return np.full(len(m.polygons),4,dtype=np.int32)


def srgb(color):
    values=[int(color[i:i+2],16)/255. for i in (1,3,5)]
    return (*[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in values],1.)


def principled(m):
    return next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED")


def reference_nodes():
    for _,donor,_ in SPECS.values():
        source=bpy.data.materials.get(donor)
        if source is None or source.node_tree is None:
            raise ValueError(f"缺少已验 R12 米制参考节点 {donor}")
        shader=principled(source)
        if not all(shader.inputs[k].is_linked for k in ("Base Color","Roughness","Normal")):
            raise ValueError(f"参考材质缺基色、粗糙度或法线连接 {donor}")


def scan_set():
    rows=json.loads(LICENSE.read_text(encoding="utf-8"))
    qualified={a["role"]:a for a in rows if a["asset"]=="asphalt_01"}
    if set(qualified)!={"diff","rough","nor_gl"}:
        raise ValueError("共用沥青扫描缺 CC0 三主通道。")
    data={}
    for role,row in qualified.items():
        source=LIBRARY/row["file"]
        if row["license"]!="CC0" or digest(source)!=row["sha256"]:
            raise ValueError(f"共用沥青扫描指纹或许可不符 {source.name}")
        image=bpy.data.images.load(str(source),check_existing=True)
        color="sRGB" if role=="diff" else "Non-Color"
        if image.colorspace_settings.name!=color:
            if image.users:
                raise ValueError(f"同一资源已被按不同色彩空间使用 {source.name}")
            image.colorspace_settings.name=color
        if not image.packed_file:
            image.pack()
        if sha256(image.packed_file.data).hexdigest()!=row["sha256"]:
            raise ValueError(f"扫描打包指纹不同 {source.name}")
        data[role]=(image,{**row,"image":image.name,"colorspace":color})
    return data


def stone_channels(item,role,palette):
    tree=item.node_tree
    ramps=next(n.color_ramp for n in tree.nodes if n.type=="VALTORGB")
    for element,color in zip(ramps.elements,palette,strict=True):
        element.color=srgb(color)
    item.diffuse_color=srgb(palette[1])
    attr=next(n for n in tree.nodes if n.type=="ATTRIBUTE" and n.attribute_name==OLD_TONE)
    if role in {4,5,6}:
        attr.attribute_name=TONE
        attr.label="由保存的 R15 单元 ID 稳定产生"
        return
    socket=next(link.to_socket for link in tree.links if link.from_node==attr)
    tree.nodes.remove(attr)
    socket.default_value=.47


def named_node(tree,id_,label,xy):
    n=tree.nodes.new(id_)
    n.name=label
    n.label=label
    n.location=xy
    return n


def multiply(tree,parent,weight,xy,label):
    n=named_node(tree,"ShaderNodeMath",label,xy)
    n.operation="MULTIPLY"
    n.inputs[1].default_value=weight
    tree.links.new(parent,n.inputs[0])
    return n.outputs[0]


def texture_mix(tree,shader,channel,scan,alpha,weight,position):
    src=shader.inputs[channel]
    previous=src.links[0]
    control=named_node(tree,"ShaderNodeMixRGB",f"{channel} · R12 到实扫",position)
    control.blend_type="MIX"
    tree.links.new(multiply(tree,alpha,weight,(position[0]-210,position[1]+100),channel+" 扫描比重"),control.inputs[0])
    old=previous.from_socket
    tree.links.remove(previous)
    tree.links.new(old,control.inputs[1])
    tree.links.new(scan,control.inputs[2])
    tree.links.new(control.outputs["Color"],src)


def asphalt_channels(mat,scans):
    tree=mat.node_tree
    shader=principled(mat)
    uv=named_node(tree,"ShaderNodeUVMap","CC0实扫 · 每幅2.10 m",(-1460,-630))
    uv.uv_map=UV
    node_maps={}
    for k,y in (("diff",-410),("rough",-780),("nor_gl",-1145)):
        n=named_node(tree,"ShaderNodeTexImage","共享沥青扫描 "+k,(-1200,y))
        n.image=scans[k][0]
        n.interpolation="Linear"
        n.extension="REPEAT"
        tree.links.new(uv.outputs["UV"],n.inputs["Vector"])
        node_maps[k]=n
    position=next(n for n in tree.nodes if n.type=="NEW_GEOMETRY")
    split=named_node(tree,"ShaderNodeSeparateXYZ","V01东向坐标",(-1480,-170))
    tree.links.new(position.outputs["Position"],split.inputs[0])
    fade=named_node(tree,"ShaderNodeMapRange","从原R14裁缝向西渐入实扫",(-1040,-260))
    fade.interpolation_type="SMOOTHSTEP"
    fade.clamp=True
    tree.links.new(split.outputs["X"],fade.inputs["Value"])
    for name,value in (("From Min",SEAM_X-2.4),("From Max",SEAM_X),("To Min",1.),("To Max",0.)):
        fade.inputs[name].default_value=value
    alpha=fade.outputs["Result"]
    texture_mix(tree,shader,"Base Color",node_maps["diff"].outputs["Color"],alpha,.32,(160,345))
    texture_mix(tree,shader,"Roughness",node_maps["rough"].outputs["Color"],alpha,.33,(145,43))
    normal=named_node(tree,"ShaderNodeNormalMap","共享实扫法线 · GL",(-830,-910))
    normal.space="TANGENT"
    normal.uv_map=UV
    tree.links.new(multiply(tree,alpha,.32,(-925,-710),"实扫法线比重"),normal.inputs["Strength"])
    tree.links.new(node_maps["nor_gl"].outputs["Color"],normal.inputs["Color"])
    first=next(n for n in tree.nodes if n.type=="BUMP" and not n.inputs["Normal"].is_linked)
    tree.links.new(normal.outputs["Normal"],first.inputs["Normal"])


def materials():
    result={}
    references={}
    scans=scan_set()
    for role,(name,donor,palette) in SPECS.items():
        style="R15 校园 · "+name
        if bpy.data.materials.get(style):
            raise ValueError(f"道路材质实例名称已存在 {style}")
        mat=bpy.data.materials[donor].copy()
        mat.name=style
        mat["r15_campus_role"]=role
        mat["r15_material_revision"]=REVISION
        mat["r15_template_material"]=donor
        if role==1:
            asphalt_channels(mat,scans)
            mat["r15_scan_repeat_m"]=ASPHALT_SIZE_M
        else:
            stone_channels(mat,role,palette)
        result[role]=mat
        references[str(role)]={"role":name,"material":mat.name,"template":donor,
                               "world_micrograin_scales_m":list(mat.get("pbr_scale_m",[]))}
    return result,references,[r for i,r in scans.values()]


def set_uv(data,obj,assignment):
    if data.uv_layers.get(UV):
        raise ValueError("校园道路实扫米制 UV 已存在。")
    loop=take(data.loops,"vertex_index",len(data.loops),np.int32)
    counts=take(data.polygons,"loop_total",len(data.polygons),np.int32)
    chosen=np.repeat(assignment==1,counts)
    mapped=np.zeros((len(loop),2),np.float32)
    mapped[chosen]=(xyz(obj)[loop[chosen],:2]-ASPHALT_ORIGIN)/ASPHALT_SIZE_M
    layer=data.uv_layers.new(name=UV,do_init=False)
    layer.uv.foreach_set("vector",np.ascontiguousarray(mapped.ravel()))


def inject_tone(data,cid):
    unit=face(data,"r15_paver_unit")
    seen=np.unique(unit)
    if not len(seen) or np.any(unit<=0):
        raise ValueError(f"保存的实体铺石单元属性失效 {cid}")
    val=np.zeros(int(seen.max())+1,dtype=np.float32)
    for idx in seen:
        h=blake2s(f"{cid}|{int(idx)}".encode("utf-8"),digest_size=4).digest()
        val[idx]=.35+int.from_bytes(h,"little")/(2.**32-1)*.30
    layer=data.attributes.new(TONE,"FLOAT","FACE")
    layer.data.foreach_set("value",np.ascontiguousarray(val[unit]))


def prepare_obj(o,materials):
    m=o.data
    original=take(m.polygons,"material_index",len(m.polygons),np.int32)
    indices=original.copy()
    assignment=roles(o)
    new=m.copy()
    slots=[]
    for mode in sorted(set(assignment)-{0}):
        slot=len(new.materials)
        new.materials.append(materials[int(mode)])
        indices[assignment==mode]=slot
        slots.append({"role":int(mode),"faces":int((assignment==mode).sum()),"slot":slot,"material":materials[int(mode)].name})
    new.polygons.foreach_set("material_index",np.ascontiguousarray(indices))
    cid=key(o)
    if cid==GROUND:
        set_uv(new,o,assignment)
    if cid in {*PAVING,GATE}:
        inject_tone(new,cid)
    new.update()
    preserved=[]
    for i,s in enumerate(o.material_slots):
        if np.any((assignment==0)&(original==i)):
            preserved.append({"slot":i,"material":s.material.name if s.material else None})
    return new,{"roles":slots,"unowned_faces":int((assignment==0).sum()),"unowned_material_slots":preserved}


def road_summary(report):
    routes=report["walk_and_motor_route_profiles"]
    payload=[]
    for r in routes:
        payload.extend([[a["saved_xyz_m"],a["visible_top_z_m"],a["source_surface_code"],a["r15_road_zone"]] for a in r["probes"]])
    raw=json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8")
    return {"routes":[{"name":r["name"],"hard_hits":r["support_foot_probes"],
                       "minimum_ground_z_m":min(a["saved_xyz_m"][2] for a in r["probes"]),
                       "maximum_ground_z_m":max(a["saved_xyz_m"][2] for a in r["probes"])} for r in routes],
            "freeze_station_and_height_sha256":sha256(raw).hexdigest(),
            "all_closed_units":sum(q["closed_units"] for q in report["retained_R09_and_gate_physical_paving"])}


def apply(scene):
    """Bind R15-private PBR graphs after the accepted white model has been assembled."""
    if scene.get("r15_road_finish_revision")==REVISION:
        return json.loads(scene["r15_road_finish_receipt"])
    if scene.get("r15_road_revision")!="R15-CAMPUS-ROAD-WHITE-02":
        raise ValueError("需要已通过的 R15 校园道路白模。")
    manifest=json.loads(BASELINE.read_text(encoding="utf-8"))
    if manifest["candidate_input_sha256"]!=WHITE_SHA:
        raise ValueError("R15 道路材质准备基线不同于已验白模。")
    baseline={r["component_id"]:r for r in manifest["route_components"]}
    group=subjects(scene)
    geometry={}
    for cid,o in group.items():
        stamp=world_mesh_hash(o)
        if stamp!=baseline[cid]["world_mesh_sha256"]:
            raise ValueError(f"R15 道路白模的位置或拓扑发生变化 {cid}")
        geometry[cid]={"world_mesh_sha256":stamp,"frozen_face_attributes_sha256":protected_face_hash(o)}
    prior=road_summary(review_road(scene))
    reference_nodes()
    owned,refs,scans=materials()
    staged=[]
    for cid,o in group.items():
        mesh,assignment=prepare_obj(o,owned)
        staged.append((o,mesh))
        geometry[cid].update(assignment)
    out={"revision":REVISION,"white_source_sha256":WHITE_SHA,"geometry_and_assignments":geometry,
         "accepted_white_road_controls":prior,"pbr_materials":refs,"shared_cc0_maps":scans,
         "asphalt_world_uv_m_per_repeat":ASPHALT_SIZE_M,"asphalt_R14_seam_fade_m":2.4,
         "asphalt_anchor_xy_m":ASPHALT_ORIGIN.tolist()}
    receipt=json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    for obj,data in staged:
        obj.data=data
    scene["r15_road_finish_revision"]=REVISION
    scene["r15_road_finish_receipt"]=receipt
    bpy.context.view_layer.update()
    return out


def verify_scene_mats(scene):
    r=json.loads(scene["r15_road_finish_receipt"])
    for cid,o in subjects(scene).items():
        proof=r["geometry_and_assignments"][cid]
        if world_mesh_hash(o)!=proof["world_mesh_sha256"] or protected_face_hash(o)!=proof["frozen_face_attributes_sha256"]:
            raise ValueError(f"保存重开后道路硬面或几何发生漂移 {cid}")
        xs=roles(o)
        idx=take(o.data.polygons,"material_index",len(o.data.polygons),np.int32)
        for role in proof["roles"]:
            slot=role["slot"]
            expected=np.flatnonzero(xs==role["role"])
            if len(expected)!=role["faces"] or not np.all(idx[expected]==slot):
                raise ValueError(f"保存道路角色与物理网格的材质映射不符 {cid}")
            if o.material_slots[slot].material.name!=role["material"]:
                raise ValueError(f"保存道路材质的稳定分配不符 {cid}")
        for i in proof["unowned_material_slots"]:
            if o.material_slots[i["slot"]].material.name!=i["material"]:
                raise ValueError(f"原职责外面层材料变化 {cid}")
        untouched=xs==0
        if cid==GROUND and "r15_soil_slot" in o:
            # The landscape stage owns the visible soft-grade colour. Retain the
            # original campus road mapping and verify the exact transfer footprint.
            from grow_campus_r15 import SOFT
            recoloured=untouched & np.isin(face(o.data,"source_surface_code"),tuple(SOFT))
            slot=int(o["r15_soil_slot"])
            material=o.material_slots[slot].material
            if (material.name!=o["r15_soil_material"] or material.get("r13_palette") is None
                    or int(recoloured.sum())!=o["r15_recoloured_soft_face_count"]
                    or not np.all(idx[recoloured]==slot)):
                raise ValueError("校园软质路肩与草叶的联动色场映射不一致。")
            untouched=untouched & ~recoloured
        if not np.all(np.isin(idx[untouched],[x["slot"] for x in proof["unowned_material_slots"]])):
            raise ValueError(f"R15 原软地面发生改材 {cid}")
        if cid==GROUND:
            data=o.data
            loop=take(data.loops,"vertex_index",len(data.loops),np.int32)
            v=take(data.polygons,"loop_total",len(data.polygons),np.int32)
            motor=np.repeat(xs==1,v)
            measured=take(data.uv_layers[UV].uv,"vector",2*len(data.loops),np.float32).reshape(-1,2)
            designed=(xyz(o)[loop[motor],:2]-ASPHALT_ORIGIN)/ASPHALT_SIZE_M
            if not np.allclose(measured[motor],designed,rtol=0.,atol=.000008) or np.any(measured[~motor]):
                raise ValueError("R15 沥青实扫没有使用已登记的米制 UV。")
        if cid in {*PAVING,GATE}:
            ids=face(o.data,"r15_paver_unit")
            tone=o.data.attributes[TONE]
            values=take(tone.data,"value",len(tone.data),np.float32)
            for unit in np.unique(ids):
                if np.ptp(values[ids==unit])>1.e-7:
                    raise ValueError(f"同一闭合板的矿色在面间漂移 {cid} {unit}")
    return r


def review_final(scene):
    if scene.get("r15_road_finish_revision")!=REVISION:
        raise ValueError("当前保存场景没有 R15 校园道路 PBR 回执。")
    r=verify_scene_mats(scene)
    materials={}
    for spec in r["pbr_materials"].values():
        m=bpy.data.materials.get(spec["material"])
        sh=principled(m)
        channels=[t for t in ("Base Color","Roughness","Normal") if sh.inputs[t].is_linked]
        output=next(n for n in m.node_tree.nodes if n.type=="OUTPUT_MATERIAL")
        if len(channels)!=3 or output.inputs["Displacement"].is_linked:
            raise ValueError(f"R15 道路保存材质三通道或几何锁定失败 {m.name}")
        materials[m.name]=channels
    maps=[]
    for table in r["shared_cc0_maps"]:
        im=bpy.data.images[table["image"]]
        if im.colorspace_settings.name!=table["colorspace"] or not im.packed_file:
            raise ValueError(f"道路实际扫描未在可重开状态打包或色彩空间不同 {im.name}")
        proof=sha256(im.packed_file.data).hexdigest()
        if proof!=table["sha256"]:
            raise ValueError(f"CC0 沥青扫描保存字节不同 {im.name}")
        maps.append(table)
    asphalt=bpy.data.materials[r["pbr_materials"]["1"]["material"]]
    tex=asphalt.node_tree.nodes
    expected={row["image"] for row in maps}
    wired={n.image.name for n in tex if n.type=="TEX_IMAGE" and n.image and n.outputs["Color"].is_linked
           and any(l.from_node.type=="UVMAP" and l.from_node.uv_map==UV for l in n.inputs["Vector"].links)}
    normal=next((n for n in tex if n.type=="NORMAL_MAP" and n.uv_map==UV and n.space=="TANGENT"),None)
    if expected!=wired or normal is None or not normal.outputs["Normal"].is_linked or not normal.inputs["Color"].is_linked:
        raise ValueError("CC0 沥青扫描的米制连线或保存法线链不完整。")
    check=road_summary(review_road(scene))
    if check!=r["accepted_white_road_controls"]:
        raise ValueError("应用道路材质后，原硬地控制点、类别或高程发生变化。")
    return {"revision":REVISION,"geometry_stable_count":len(r["geometry_and_assignments"]),"r15_material_channels":materials,
            "packed_CC0_library_maps":maps,"road_scan_metre_UV_and_tangent_normal_verified":True,
            "native_route_review_unchanged":check}
