"""Camera-distance LOD using the original closed grass blades and packed straight-line meshes."""
import bpy
import numpy as np

MODE = "植被 · 草坪品质"
VIEW_RANGE = "植被 · 视口细草半径（米）"
DEFAULT_PERSPECTIVE_METRES = 1.0
BASE_DISTANCES = (20.0, 55.0)
DETAIL_IDS = ("原叶", "中距", "远距")


def point_attribute(mesh, name, kind, channel, width=1):
    count = len(mesh.vertices)
    arr = np.empty(count * width, kind)
    mesh.attributes[name].data.foreach_get(channel, arr)
    return arr.reshape(count,width) if width != 1 else arr


def from_source(proto, number, rate, stations, widen, level):
    """Retain the cut tip, base, colour and placement of independent blades."""
    src=proto.data
    count=int(src["blades"])
    xyz=np.empty(3*len(src.vertices),np.float32)
    src.vertices.foreach_get("co",xyz)
    xyz=xyz.reshape(count,4,3,3)
    values=point_attribute(src,"blade_colour",np.float32,"value").reshape(count,4,3)
    # The old sequence distributes individual roots through each patch. The small edge patches
    # are built in blocks of five leaves per cell, so sample all cells in these replacements.
    if "cell_bits" in proto:
        chosen=np.arange(1,count,5) if level == 2 else np.nonzero(np.isin(np.arange(count)%5,[1,3]))[0]
    else:
        size=max(1,min(count,round(count*rate)))
        jump=count/size
        chosen=np.minimum(count-1,np.floor((np.arange(size)+.382)*jump).astype(np.int32))
    sampled=xyz[chosen][:,stations].copy()
    midline=sampled[:,:,:2].mean(axis=2,keepdims=True)
    sampled[...,:2]=midline[...,:2]+(sampled[...,:2]-midline[...,:2])*widen
    # A small spread in the low-res leaves smooths projected density without moving the roots.
    nr=len(stations)
    stride=nr*3
    ends=[]
    for i in range(nr-1):
        for j in range(3):
            k=(j+1)%3
            ends.append((i*3+j,i*3+k,(i+1)*3+k,(i+1)*3+j))
    caps=[(2,1,0),(stride-3,stride-2,stride-1)]
    faces=[]
    for i in range(len(chosen)):
        base=i*stride
        faces.extend(tuple(k+base for k in f) for f in ends+caps)
    shape=bpy.data.meshes.new(f"{proto.name} · {DETAIL_IDS[level]}")
    shape.from_pydata(sampled.reshape(-1,3).tolist(),[],faces)
    for material in src.materials:
        shape.materials.append(material)
    slots=np.empty(len(src.polygons),np.int32)
    src.polygons.foreach_get("material_index",slots)
    old_faces_per_blade=11 if src.get("r14_cut_grass_by_hardscape") else 9
    shape.polygons.foreach_set("material_index",np.repeat(slots[old_faces_per_blade*chosen],len(ends)+2))
    colour=shape.attributes.new("blade_colour","FLOAT","POINT")
    colour.data.foreach_set("value",np.ascontiguousarray(values[chosen][:,stations]).ravel())
    shape.update()
    if shape.validate(verbose=False):
        raise ValueError(f"An LOD prototype needed validation repairs: {shape.name}")
    ob=bpy.data.objects.new(shape.name,shape)
    ob["variant_number"]=number
    shape["blades"]=len(chosen)
    shape["r14_detail"]=level
    shape["source_blades"]=count
    return ob


def add_node(tree, kind, label, loc):
    item=tree.nodes.new(kind)
    item.label=label
    item.location=loc
    return item


def math_socket(tree, operation, first, second, name, loc):
    n=add_node(tree,"ShaderNodeMath",name,loc)
    n.operation=operation
    for value,inp in zip((first,second),n.inputs,strict=False):
        if isinstance(value,(int,float)):
            inp.default_value=value
        else:
            tree.links.new(value,inp)
    return n.outputs[0]


def boolean_socket(tree, operation, sockets, name, loc):
    n=add_node(tree,"FunctionNodeBooleanMath",name,loc)
    n.operation=operation
    for value,inp in zip(sockets,n.inputs,strict=False):
        tree.links.new(value,inp)
    return n.outputs[0]


def instance_input(tree, collection, label, location):
    col=add_node(tree,"GeometryNodeCollectionInfo",label,location)
    col.inputs["Collection"].default_value=collection
    col.inputs["Separate Children"].default_value=True
    col.inputs["Reset Children"].default_value=True
    return col.outputs[0]


def control_value(tree, scene, property_id, expression, default, title, location):
    node=add_node(tree,"ShaderNodeValue",title,location)
    socket=node.outputs[0]
    socket.default_value=default
    f=socket.driver_add("default_value")
    d=f.driver
    d.type="SCRIPTED"
    v=d.variables.new()
    v.name="value"
    v.type="SINGLE_PROP"
    v.targets[0].id_type="SCENE"
    v.targets[0].id=scene
    v.targets[0].data_path=property_id
    d.expression=expression
    if not d.is_simple_expression:
        raise RuntimeError("Grass detail driver must be native")
    return socket


def adaptive_graph(field, modifier, scene, source, medium, distant):
    group=modifier.node_group
    nodes=group.nodes
    links=group.links
    group.name=f"R14 · {field.name.rsplit(' ',1)[-1]}草层分级"
    output=next(n for n in nodes if n.type=="GROUP_OUTPUT")
    high=next(n for n in nodes if n.type=="INSTANCE_ON_POINTS")
    fine_source=next(n for n in nodes if n.type=="COLLECTION_INFO")
    position=next(n for n in nodes if n.bl_idname=="GeometryNodeInputPosition")
    distance=next(n for n in nodes if n.bl_idname=="ShaderNodeVectorMath" and n.operation=='DISTANCE')
    viewport=next(n for n in nodes if n.bl_idname=="GeometryNodeIsViewport")
    ui=next(socket for socket in group.interface.items_tree if socket.name=="视口微草半径（米）")
    group.interface.remove(ui)
    mode=control_value(group,scene,'["'+MODE+'"]',"value",0.0,"原始全量品质",(-195,1239))
    zoom=control_value(group,scene,"camera.data.lens","min(max(value/36,0.72),2.15)",
                       DEFAULT_PERSPECTIVE_METRES,"活动相机焦距修正",(-510,749))
    radius=control_value(group,scene,'["'+VIEW_RANGE+'"]',"value",44.,"视口半径",(-109,506))
    x0=-760
    noise=add_node(group,"ShaderNodeTexNoise","坡面内自然错开切换距离",(x0,1000))
    noise.inputs["Scale"].default_value=.44
    noise.inputs["Detail"].default_value=1.6
    links.new(position.outputs[0],noise.inputs["Vector"])
    spread=math_socket(group,"MULTIPLY",noise.outputs["Fac"],11.0,"软化距离分界",(x0+230,1000))
    fade=math_socket(group,"SUBTRACT",spread,5.5,"位置扰动，范围约 ±5.5 m",(x0+450,1020))
    metres=distance.outputs["Value"]
    lod_distance=math_socket(group,"ADD",metres,fade,"镜头距离与空间变化",(x0+657,1030))
    threshold_near=math_socket(group,"MULTIPLY",zoom,BASE_DISTANCES[0],"近景全细节",(x0+620,815))
    threshold_mid=math_socket(group,"MULTIPLY",zoom,BASE_DISTANCES[1],"中远景交界",(x0+625,630))
    near=math_socket(group,"LESS_THAN",lod_distance,threshold_near,"近景",(x0+865,945))
    mid=math_socket(group,"LESS_THAN",lod_distance,threshold_mid,"中景以内",(x0+869,680))
    full=math_socket(group,"GREATER_THAN",mode,.5,"精修模式保留原叶",(x0+846,1150))
    fine=boolean_socket(group,"OR",(near,full),"原叶或全量模式",(x0+1099,952))
    not_fine=boolean_socket(group,"NOT",(fine,),"交给简化叶",(x0+1270,946))
    not_mid=boolean_socket(group,"NOT",(mid,),"远景",(x0+1069,610))
    medium_mask=boolean_socket(group,"AND",(mid,not_fine),"专属中景",(x0+1480,798))
    distant_mask=boolean_socket(group,"AND",(not_mid,not_fine),"专属远景",(x0+1470,550))
    in_preview=math_socket(group,"LESS_THAN",metres,radius,"视口范围",(x0+964,440))
    is_render=boolean_socket(group,"NOT",(viewport.outputs[0],),"Cycles 范围不截断",(x0+961,170))
    use=boolean_socket(group,"OR",(is_render,in_preview),"渲染或可视范围",(x0+1130,344))
    original=new_specs(high)
    group_out=add_node(group,"GeometryNodeJoinGeometry","实例保持分级，不展开",(x0+2540,260))
    fine_source.label="实际原叶；近处保持完整"
    high.location=(x0+2270,780)
    for number,(mask,collection) in enumerate(((fine,source),(medium_mask,medium),(distant_mask,distant))):
        render_mask=boolean_socket(group,"AND",(use,mask),"本级最终范围",(x0+1730,831-number*270))
        if number:
            n=add_node(group,"GeometryNodeInstanceOnPoints",DETAIL_IDS[number],(x0+2270,780-number*265))
            n.inputs["Pick Instance"].default_value=True
            for name,value in original.items():
                links.new(value,n.inputs[name])
            inst=instance_input(group,collection,DETAIL_IDS[number],(x0+1902,733-number*261))
            links.new(inst,n.inputs["Instance"])
        else:
            n=high
        links.new(render_mask,n.inputs["Selection"])
        links.new(n.outputs[0],group_out.inputs[0])
    links.new(group_out.outputs[0],output.inputs[0])
    output.location=(x0+2750,280)
    # Remove previous cull masks that were linked only to the old selection input.
    removed=True
    while removed:
        obsolete=[n for n in nodes if n.type not in {"GROUP_OUTPUT","GROUP_INPUT"}
                  and not any(socket.is_linked for socket in n.outputs)]
        for n in obsolete:
            nodes.remove(n)
        removed=bool(obsolete)


def new_specs(original):
    return {name:original.inputs[name].links[0].from_socket for name in ("Points","Instance Index","Rotation","Scale")}


def mesh_triangles(obj):
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)


def apply(scene):
    fields = sorted((ob for ob in scene.objects if ob.get("component_id","").startswith("R13/TURF/")),
                    key=lambda ob:ob["component_id"])
    if len(fields)!=5:
        raise ValueError(f"R13 turf groups missing: {len(fields)}")
    scene[MODE]=0
    scene.id_properties_ui(MODE).update(min=0,max=1,default=0,
        description="0 相机距离分级。1 原始细叶全量。两档使用同一草地底色，父版本完整保留。")
    scene[VIEW_RANGE]=44.
    scene.id_properties_ui(VIEW_RANGE).update(min=0.,max=520.,default=44.,
        description="以当前相机为中心的交互视口半径，不限制 Cycles 正式渲染。")
    rows={}
    for obj in fields:
        mod = obj.modifiers[0]
        base=next(n for n in mod.node_group.nodes if n.type=="COLLECTION_INFO").inputs["Collection"].default_value
        refs=sorted(base.objects,key=lambda o:o["variant_number"])
        for i,p in enumerate(refs):
            if i != p["variant_number"]:
                raise ValueError("Grass variants are not contiguous")
            p.data["r14_detail"]=0
        nested=[]
        for level,rate,stations,widen in ((1,.32,[0,1,3],1.22),(2,.104,[0,3],1.48)):
            collection=bpy.data.collections.new(obj.name+" · "+DETAIL_IDS[level])
            for i,p in enumerate(refs):
                collection.objects.link(from_source(p,i,rate,stations,widen,level))
            nested.append(collection)
        adaptive_graph(obj,mod,scene,base,*nested)
        rows[obj["component_id"]]={
            "variants":len(refs),
            "points":len(obj.data.vertices),
            "prototypes":[[{"triangles":mesh_triangles(p),"blades":int(p.data["blades"])}
                           for p in coll.objects] for coll in (base,*nested)]
        }
    bpy.context.view_layer.update()
    return {"mode":MODE,"saved_value":0,"base_metres":list(BASE_DISTANCES),
            "distance_focus": "active camera with focal length factor",
            "visible_viewport_radius_m":44.,"fields":rows}
