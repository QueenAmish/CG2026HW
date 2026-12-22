"""Place the existing Songyuan exposed aggregate between Tongzhouxuan's two original curbs."""

from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from song_common import HERE, PBR_LIB, read, sha, write
from songyuan17 import cid, loops, take, tree, world


HOST="CAMPUS/TERRAIN/1/1/0"
PAVERS="R11/PAVING/P03"
DONOR="松园 · 岸边水洗石"
KEY="r17_alumni_approach_washed_stone"
START=np.array((324.95,366.66))
END=np.array((332.88,369.62))
ROUTE=END-START
LENGTH=float(np.linalg.norm(ROUTE))
AXIS=ROUTE/LENGTH
SIDE=np.array((-AXIS[1],AXIS[0]))
RUN=(.36,LENGTH-.36)
HALF_WIDTH=.825
SOFT_EDGE=.012


def value(tree,socket,item):
    if isinstance(item,bpy.types.NodeSocket):
        tree.links.new(item,socket)
    else:
        socket.default_value=item


def math(tree,op,a,b,name):
    node=tree.nodes.new("ShaderNodeMath")
    node.operation=op
    node.label=name
    value(tree,node.inputs[0],a)
    value(tree,node.inputs[1],b)
    return node.outputs[0]


def vector(tree,op,a,b,name):
    node=tree.nodes.new("ShaderNodeVectorMath")
    node.operation=op
    node.label=name
    value(tree,node.inputs[0],a)
    value(tree,node.inputs[1],b)
    return node.outputs["Value" if op=="DOT_PRODUCT" else "Vector"]


def controls(tree,geometry):
    local=vector(tree,"SUBTRACT",geometry.outputs["Position"],(*START,0.),"西入口原 V01 轴线")
    along=vector(tree,"DOT_PRODUCT",local,(*AXIS,0.),"沿引道米制")
    across=vector(tree,"DOT_PRODUCT",local,(*SIDE,0.),"两块齐平边石之间")
    return along,across


def copy_defaults(a,b):
    for source,target in zip(a.inputs,b.inputs,strict=True):
        if not hasattr(source,"default_value") or not hasattr(target,"default_value") or source.is_linked:
            continue
        entry=source.default_value
        target.default_value=entry if isinstance(entry,(str,int,float,bool)) else tuple(entry)


def stone_group(original):
    name="R17 同舟轩 · 继承松园湖水洗石"
    found=bpy.data.node_groups.get(name)
    if found is not None:
        return found
    source=original.node_tree
    group=bpy.data.node_groups.new(name,"ShaderNodeTree")
    group.interface.new_socket(name="Surface",in_out="OUTPUT",socket_type="NodeSocketShader")
    result=group.nodes.new("NodeGroupOutput")
    geo=group.nodes.new("ShaderNodeNewGeometry")
    xy=vector(group,"MULTIPLY",geo.outputs["Position"],(1.,1.,0.),"保持 R10 米制 XY 平面投影")
    old_uv=vector(group,"SUBTRACT",xy,(258.,347.,0.),"沿用 R10 水洗石米制投影原点")
    original_nodes={}; inputs={}; outputs={}
    for original_node in source.nodes:
        key=original_node.name
        if original_node.type=="OUTPUT_MATERIAL":
            inputs[key]=(result.inputs["Surface"],)
            continue
        if original_node.type=="UVMAP":
            outputs[key]=(old_uv,)
            continue
        node=group.nodes.new(original_node.bl_idname)
        original_nodes[key]=node
        node.label=original_node.label
        node.location=original_node.location
        for attr in ("operation","noise_dimensions","normalize","blend_type","interpolation","extension","projection","image","offset","offset_frequency","squash","squash_frequency"):
            if hasattr(original_node,attr):
                setattr(node,attr,getattr(original_node,attr))
        if original_node.type=="NORMAL_MAP":
            node.space="WORLD"
        if original_node.type=="VALTORGB":
            node.color_ramp.interpolation=original_node.color_ramp.interpolation
            for i,element in enumerate(original_node.color_ramp.elements):
                item=node.color_ramp.elements[i] if i<2 else node.color_ramp.elements.new(element.position)
                item.position=element.position
                item.color=element.color
        copy_defaults(original_node,node)
        inputs[key]=list(node.inputs)
        outputs[key]=list(node.outputs)
    for link in source.links:
        a,b=link.from_node,link.to_node
        a_index=list(a.outputs).index(link.from_socket)
        b_index=list(b.inputs).index(link.to_socket)
        if a.name in outputs and b.name in inputs and b_index<len(inputs[b.name]):
            group.links.new(outputs[a.name][a_index],inputs[b.name][b_index])
    bsdf=next(node for node in original_nodes.values() if node.type=="BSDF_PRINCIPLED")
    normal=bsdf.inputs["Normal"].links[0].from_socket
    ripple=vector(group,"SUBTRACT",normal,(0.,0.,1.),"旧水洗骨料的法线扰动")
    actual=vector(group,"ADD",geo.outputs["Normal"],ripple,"叠入原承托的真实坡度")
    group.links.new(actual,bsdf.inputs["Normal"])
    _,across=controls(group,geo)
    abs_side=math(group,"ABSOLUTE",across,0.,"步行面两侧")
    center_wear=group.nodes.new("ShaderNodeMapRange")
    center_wear.label="经常踏过的中带轻磨平，侧带保有颗粒"
    center_wear.clamp=True
    center_wear.interpolation_type="SMOOTHSTEP"
    for field,setting in (("Value",abs_side),("From Min",.18),("From Max",.72),("To Min",-.025),("To Max",.015)):
        value(group,center_wear.inputs[field],setting)
    original_rough=bsdf.inputs["Roughness"].links[0].from_socket
    matted=math(group,"ADD",original_rough,center_wear.outputs["Result"],"旧有骨料上的轻度使用带")
    group.links.new(matted,bsdf.inputs["Roughness"])
    group["source_material"]=original.name
    group["wear_evidence_state"]="inferred restrained from same-site adjacent pavement"
    return group


def material_override(original,finishes):
    layer=original.copy()
    layer.name="R17 同舟轩西引道水洗石 · "+original.name
    layer.use_nodes=True
    graph=layer.node_tree
    if not original.use_nodes:
        seed=next(node for node in graph.nodes if node.type=="BSDF_PRINCIPLED")
        seed.inputs["Base Color"].default_value=original.diffuse_color
        seed.inputs["Roughness"].default_value=original.roughness
    out=next(node for node in graph.nodes if node.type=="OUTPUT_MATERIAL" and node.is_active_output)
    connector=out.inputs["Surface"]
    if connector.is_linked:
        base=connector.links[0].from_socket
    else:
        original_shader=graph.nodes.new("ShaderNodeBsdfPrincipled")
        original_shader.inputs["Base Color"].default_value=original.diffuse_color
        original_shader.inputs["Roughness"].default_value=original.roughness
        base=original_shader.outputs[0]
    stone=graph.nodes.new("ShaderNodeGroup")
    stone.node_tree=finishes
    geom=graph.nodes.new("ShaderNodeNewGeometry")
    along,across=controls(graph,geom)
    from_start=math(graph,"SUBTRACT",along,RUN[0],"接 P03 原铺石")
    from_end=math(graph,"SUBTRACT",RUN[1],along,"停于西门踏步前")
    edge=math(graph,"SUBTRACT",HALF_WIDTH,math(graph,"ABSOLUTE",across,0.,"到路中轴"),"接两侧原边石内边")
    depth=math(graph,"MINIMUM",from_start,math(graph,"MINIMUM",from_end,edge,"限定路面和尽端"),"有效进深")
    fade=graph.nodes.new("ShaderNodeMapRange")
    fade.name="R17_ALUMNI_BOUNDARY"
    fade.label="只在原路径内侧 12 mm 收色"
    fade.clamp=True
    fade.inputs["From Max"].default_value=SOFT_EDGE
    value(graph,fade.inputs["Value"],depth)
    mix=graph.nodes.new("ShaderNodeMixShader")
    for sock,item in zip(mix.inputs,(fade.outputs["Result"],base,stone.outputs[0]),strict=True):
        value(graph,sock,item)
    graph.links.new(mix.outputs[0],connector)
    layer[KEY]=True
    layer["source_surface_material"]=original.name
    return layer


def partners(scene):
    active={cid(o):o for o in scene.objects if o.type=="MESH" and not o.hide_render and cid(o) in {HOST,PAVERS}}
    if set(active)!={HOST,PAVERS}:
        raise ValueError("请先完成松园湖材质版追加")
    paved=active[PAVERS]
    donor=next((slot.material for slot in paved.material_slots if slot.material and DONOR in slot.material.name),None)
    if donor is None or not donor.use_nodes:
        raise ValueError("同舟轩西引道需要已验 P03 的原水洗石节点")
    return active[HOST],donor


def footprint_points(terrain):
    ray=tree([terrain])
    points=[];covered=Counter()
    stations=np.linspace(RUN[0]+.024,RUN[1]-.024,31)
    for s in stations:
        for offset in (-.69,0.,.69):
            xy=START+AXIS*s+SIDE*offset
            hit=ray.ray_cast((*xy,20.),(0.,0.,-1.),24.)
            if hit[0] is None:
                continue
            poly=terrain.data.polygons[hit[2]]
            covered[poly.material_index]+=1
            points.append([float(xy[0]),float(xy[1]),float(hit[0].z)])
    return points,covered


def stamp(obj):
    return sha256(world(obj).tobytes()+loops(obj.data).tobytes()+take(obj.data.polygons,"material_index",len(obj.data.polygons),"i4").tobytes()).hexdigest()


def apply(scene):
    terrain,donor=partners(scene)
    measured,indices=footprint_points(terrain)
    if len(measured)!=93:
        raise ValueError("同舟轩西引道原支承未在两边石之间连续出现")
    original_geometry=stamp(terrain)
    staged=stone_group(donor)
    triggers=[]
    for index,n in indices.items():
        slot=terrain.material_slots[index]
        original=slot.material
        if original is None:
            raise ValueError("同舟轩西引道的保存网格出现空材质槽")
        if original.get(KEY):
            continue
        if any(mark in original.name for mark in ("沥青","车道","松园湖 ·")):
            raise ValueError(f"西引道控制线撞到邻区地表：{original.name}")
        triggers.append((slot,material_override(original,staged)))
    for slot,mat in triggers:
        slot.link="OBJECT"
        slot.material=mat
    return {"passed":original_geometry==stamp(terrain),"receiver_component_id":cid(terrain),"rebound_slots":len(triggers),
            "same_site_source":donor.name,"center_probe_hits":len(measured),"geometry_sha256":original_geometry,
            "display_area_m2":float((RUN[1]-RUN[0])*2.*HALF_WIDTH)}


def review(scene):
    terrain,_=partners(scene)
    measured,indices=footprint_points(terrain)
    finished=all(terrain.material_slots[i].material.get(KEY) for i in indices)
    return {"passed":finished and len(measured)==93,"stable_component_id":cid(terrain),"surface_probes":len(measured),
            "touched_slot_indices":sorted(indices),"geometry_sha256":stamp(terrain),"uv_names":[uv.name for uv in terrain.data.uv_layers]}


if __name__=="__main__":
    active=bpy.context.scene
    if sys.argv[-1]=="verify":
        result=review(active)
        if not result["passed"]:
            raise ValueError("同舟轩水洗石保存重开验证失败")
        final=HERE/"同舟轩西引道水洗石回读.json"
        write(final,{"assembly":read(HERE/"工作"/"同舟轩水洗石装配.json"),"saved_reopen":result,"original_library_sha256":sha(PBR_LIB)})
        print("Tongzhouxuan surface",result,flush=True)
    else:
        from capture_song import save
        init=apply(active)
        second=apply(active)
        if not init["passed"] or second["rebound_slots"]:
            raise ValueError("同舟轩水洗石绑定未保持原几何或二次调用不稳定")
        write(HERE/"工作"/"同舟轩水洗石装配.json",init)
        save(HERE/"工作"/"同舟轩西入口水洗石试景.blend")
