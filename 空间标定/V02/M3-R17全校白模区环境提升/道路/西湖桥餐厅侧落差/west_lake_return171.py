"""Reversible south-bank repair for the linked West Lake stage."""

import json
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = Path(__file__).resolve().parent
PLAN = HERE / "西湖桥南岸收口.json"
OWNER = "R171/609/WESTLAKE/SOUTH-RETURN"
TITLE = "R171 · 西湖桥南岸与609岸脚收口"
MATERIAL = "R171 · 园西湖南口灰石和湿脚"
ORIGIN = Vector((-458.2,-403.1,12.25))
LAND = "E-02 N-02 · 接地与绿地"
SHOULDER = "R171/609/WESTLAKE/FRONTAGE-WATER/CONTINUOUS-SHOULDER"
WATER = "R171/609/WESTLAKE/FRONTAGE-WATER"
TAG = "r171_west_lake_return"
ANCHOR_TOL = .0015


def _plan():
    return json.loads(PLAN.read_text(encoding="utf-8"))


def _id(obj):
    return obj.get("component_id") or obj.get("feature_id") or obj.name


def _sources(scene):
    expected={LAND: {LAND,"CAMPUS/TERRAIN/-2/-2/0"}, SHOULDER: {SHOULDER}, WATER: {WATER}}
    found={}
    for obj in scene.objects:
        if obj.type!="MESH":
            continue
        identity={_id(obj),obj.name}
        for name,options in expected.items():
            if options.intersection(identity):
                if name in found and found[name]!=obj:
                    raise ValueError(f"西湖桥南岸来源有重名实体 {name}")
                found[name]=obj
    return found


def _support(scene, plan):
    sources=_sources(scene)
    missing=list(plan["anchors"].keys()-sources.keys())
    checks={}
    if missing:
        return {"passed":False,"missing":sorted(missing),"controls":checks}
    for name,anchors in plan["anchors"].items():
        obj=sources[name]
        tree=KDTree(len(obj.data.vertices))
        for v in obj.data.vertices:
            tree.insert(obj.matrix_world @ v.co,v.index)
        tree.balance()
        distances=[tree.find(Vector(p))[2] for p in anchors]
        checks[name]={"count":len(anchors),"max_m":round(max(distances),7),"linked":obj.library is not None}
    shoulder=sources[SHOULDER]
    inverse=shoulder.matrix_world.inverted()
    residual=[]
    for p in plan["facing"]["signed_contact"]:
        target=Vector(p)
        ok,surface,_,_=shoulder.closest_point_on_mesh(inverse@target,distance=.012)
        residual.append((shoulder.matrix_world@surface-target).length if ok else 1.)
    checks["wet_stone_contacts"]={"count":len(residual),"max_m":round(max(residual),7)}
    water=sources[WATER]
    water_levels=[(water.matrix_world@v.co).z for v in water.data.vertices]
    water_error=max(abs(z-plan["water_z"]) for z in water_levels)
    checks["water_z"]={"expected_m":plan["water_z"],"vertex_count":len(water_levels),
                       "range_m":[round(min(water_levels),6),round(max(water_levels),6)],"max_m":round(water_error,7)}
    maxima=[x["max_m"] for x in checks.values() if "max_m" in x]
    return {"passed":max(maxima)<=ANCHOR_TOL,"missing":[],"controls":checks}


def _input(links, socket, source):
    if isinstance(source,bpy.types.NodeSocket):
        links.new(source,socket)
    else:
        socket.default_value=source


def _node(nodes, kind, label, xy):
    item=nodes.new(kind)
    item.label=label
    item.location=xy
    return item


def _math(nodes, links, operation, a, b, label, xy):
    item=_node(nodes,"ShaderNodeMath",label,xy)
    item.operation=operation
    _input(links,item.inputs[0],a)
    _input(links,item.inputs[1],b)
    return item.outputs[0]


def _mix(nodes, links, fac, a, b, label, xy, mode="MIX"):
    item=_node(nodes,"ShaderNodeMixRGB",label,xy)
    item.blend_type=mode
    for sock,value in zip(item.inputs,(fac,a,b),strict=True):
        _input(links,sock,value)
    return item.outputs[0]


def _material():
    existing=next((mat for mat in bpy.data.materials if mat.get(TAG)==OWNER),None)
    if existing is not None:
        return existing
    mat=bpy.data.materials.new(MATERIAL)
    mat[TAG]=OWNER
    mat.diffuse_color=(.167,.150,.122,1.)
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    links=mat.node_tree.links
    bsdf=nodes.get("Principled BSDF")
    bsdf.location=(650,140)
    nodes.get("Material Output").location=(915,140)
    geo=_node(nodes,"ShaderNodeNewGeometry","世界坐标与统一水面",(-1110,240))
    pos=geo.outputs["Position"]
    xyz=_node(nodes,"ShaderNodeSeparateXYZ","湖面标高",(-890,-180))
    links.new(pos,xyz.inputs[0])
    z=xyz.outputs["Z"]
    tangent=_node(nodes,"ShaderNodeVectorMath","沿两段旧石口的方向",(-880,395))
    tangent.operation="DOT_PRODUCT"
    tangent.inputs[1].default_value=(.939,.343,0.)
    links.new(pos,tangent.inputs[0])
    flat=_node(nodes,"ShaderNodeCombineXYZ","石面采用米制",(-670,395))
    links.new(tangent.outputs["Value"],flat.inputs["X"])
    links.new(z,flat.inputs["Y"])
    grain=_node(nodes,"ShaderNodeTexNoise","不平直的窄灰缝",(-880,177))
    grain.inputs["Scale"].default_value=10.3
    grain.inputs["Detail"].default_value=2.
    links.new(pos,grain.inputs["Vector"])
    shift=_node(nodes,"ShaderNodeVectorMath","不规则石棱偏移",(-675,140))
    shift.operation="SCALE"
    shift.inputs["Scale"].default_value=.043
    links.new(grain.outputs["Color"],shift.inputs[0])
    coord=_node(nodes,"ShaderNodeVectorMath","随石口方向铺设",(-475,395))
    coord.operation="ADD"
    links.new(flat.outputs[0],coord.inputs[0])
    links.new(shift.outputs[0],coord.inputs[1])
    course=_node(nodes,"ShaderNodeTexBrick","灰石分缝与错缝尺寸为显示推定",(-260,385))
    course.offset=.43
    course.squash=1.19
    course.squash_frequency=3
    links.new(coord.outputs[0],course.inputs["Vector"])
    for name,value in {"Scale":1.,"Mortar Size":.0024,"Mortar Smooth":.0025,"Bias":-.13,
                       "Brick Width":.247,"Row Height":.136,"Color1":(.154,.140,.117,1),
                       "Color2":(.202,.177,.145,1),"Mortar":(.141,.127,.104,1)}.items():
        course.inputs[name].default_value=value
    damp=_node(nodes,"ShaderNodeMapRange","Z11.780 上方近水带",(-460,-211))
    damp.interpolation_type="SMOOTHSTEP"
    damp.clamp=True
    links.new(z,damp.inputs["Value"])
    for name,value in {"From Min":11.80,"From Max":12.29,"To Min":.87,"To Max":0.}.items():
        damp.inputs[name].default_value=value
    blend=_node(nodes,"ShaderNodeAttribute","向原岸石退淡",(-446,29))
    blend.attribute_name="岸石向原面退淡"
    intensity=_math(nodes,links,"MULTIPLY",blend.outputs["Fac"],damp.outputs["Result"],"局部湿色",(-235,-160))
    variation=_mix(nodes,links,blend.outputs["Fac"],(.191,.171,.126,1),course.outputs["Color"],"邻岸中灰",(-35,365))
    color=_mix(nodes,links,intensity,variation,(.47,.53,.51,1),"水线暗色",(185,365),"MULTIPLY")
    aggregate=_node(nodes,"ShaderNodeTexNoise","原岸可见的碎石颗粒尺度",(-250,-700))
    aggregate.inputs["Scale"].default_value=28.5
    aggregate.inputs["Detail"].default_value=2.8
    aggregate.inputs["Roughness"].default_value=.68
    links.new(pos,aggregate.inputs["Vector"])
    stone_tones=_node(nodes,"ShaderNodeMapRange","同一石块上的深浅颗粒",(-30,-660))
    links.new(aggregate.outputs["Fac"],stone_tones.inputs["Value"])
    for name,value in {"From Min":.22,"From Max":.78,"To Min":.70,"To Max":1.23}.items():
        stone_tones.inputs[name].default_value=value
    weathered=_mix(nodes,links,1.,color,stone_tones.outputs["Result"],"碎颗粒反照率",(420,370),"MULTIPLY")
    links.new(weathered,bsdf.inputs["Base Color"])
    rough=_math(nodes,links,"MULTIPLY",intensity,.14,"湿脚稍亮",(-25,-131))
    rough=_math(nodes,links,"SUBTRACT",.62,rough,"干石粗糙度 0.62",(170,-134))
    links.new(rough,bsdf.inputs["Roughness"])
    micro=_node(nodes,"ShaderNodeTexNoise","石粒微凹凸",(-236,-375))
    micro.inputs["Scale"].default_value=89.
    micro.inputs["Detail"].default_value=2.
    links.new(pos,micro.inputs["Vector"])
    chips=_node(nodes,"ShaderNodeBump","石面粒径起伏",(170,-635))
    chips.inputs["Distance"].default_value=.0032
    chips.inputs["Strength"].default_value=.52
    links.new(aggregate.outputs["Fac"],chips.inputs["Height"])
    sand=_node(nodes,"ShaderNodeBump","偏小石粒",(260,-405))
    sand.inputs["Distance"].default_value=.0019
    sand.inputs["Strength"].default_value=.28
    links.new(micro.outputs["Fac"],sand.inputs["Height"])
    links.new(chips.outputs[0],sand.inputs["Normal"])
    joints=_node(nodes,"ShaderNodeBump","灰缝低于石面",(420,-146))
    joints.invert=True
    joints.inputs["Distance"].default_value=.0018
    power=_math(nodes,links,"MULTIPLY",blend.outputs["Fac"],.37,"接边渐退",(170,31))
    links.new(power,joints.inputs["Strength"])
    links.new(sand.outputs[0],joints.inputs["Normal"])
    links.new(course.outputs["Fac"],joints.inputs["Height"])
    links.new(joints.outputs[0],bsdf.inputs["Normal"])
    return mat


def _collection(scene):
    return next((c for c in scene.collection.children if c.get(TAG)==OWNER),None)


def _make(collection, part, mat, role):
    key=part["component_id"]
    mesh=bpy.data.meshes.new(key)
    verts=[Vector(v)-ORIGIN for v in part["vertices"]]
    mesh.from_pydata(verts,[],part["faces"])
    mesh.validate(clean_customdata=False)
    mesh.update()
    mesh.materials.append(mat)
    attribute=mesh.attributes.new("岸石向原面退淡","FLOAT","POINT")
    paint=part.get("blend",[.9]*len(verts))
    attribute.data.foreach_set("value",paint)
    obj=bpy.data.objects.new(key,mesh)
    obj.location=ORIGIN
    collection.objects.link(obj)
    obj[TAG]=OWNER
    obj["component_id"]=key
    obj["geometry_revision"]="r171-wl609-south-return-01"
    obj["environment_role"]=role
    obj["evidence_status"]="photo_estimated finish / signed_world_geometry"
    return obj


def apply(scene):
    """Append only after the signed continuous terrain and the 609 low-water layer are loaded."""
    plan=_plan()
    support=_support(scene,plan)
    if support["missing"]:
        return {"passed":False,"status":"source_not_loaded","support":support}
    if not support["passed"]:
        raise ValueError(f"西湖桥南岸接触或水位控制偏离 {support}")
    if _collection(scene) is not None:
        return {"status":"already_applied",**review(scene)}
    bucket=bpy.data.collections.new(TITLE)
    bucket[TAG]=OWNER
    scene.collection.children.link(bucket)
    try:
        mat=_material()
        _make(bucket,plan,mat,"shore_wall")
        _make(bucket,plan["facing"],mat,"shore_wet")
        _make(bucket,plan["secondary"],mat,"shore_trim")
        bpy.context.view_layer.update()
        result=review(scene)
        if not result["passed"]:
            raise ValueError(f"西湖桥南岸局部几何回读失败 {result}")
        return {"status":"applied",**result}
    except Exception:
        undo(scene)
        raise


def _tree(obj):
    coords=[obj.matrix_world@v.co for v in obj.data.vertices]
    faces=[tuple(p.vertices) for p in obj.data.polygons]
    return BVHTree.FromPolygons(coords,faces,all_triangles=True)


def _camera_ray(camera, pixel):
    w,h=camera["resolution"]
    f=camera["actual_property_lens_mm"]*w/36.
    x,y=pixel
    matrix=Matrix(camera["camera_world_matrix"])
    axis=matrix.to_3x3()@Vector(((x+.5-w/2)/f,(h/2-y-.5)/f,-1.))
    return matrix.translation,axis.normalized()


def review(scene):
    """Check source anchors and compare both saved camera projections without opening the rest of campus."""
    plan=_plan()
    support=_support(scene,plan)
    bucket=_collection(scene)
    if bucket is None:
        return {"passed":False,"state":"absent","support":support}
    objects={_id(o):o for o in bucket.objects if o.get(TAG)==OWNER}
    expected={p["component_id"] for p in (plan,plan["facing"],plan["secondary"])}
    if set(objects)!=expected or any(o.hide_render for o in objects.values()):
        return {"passed":False,"state":"incomplete","support":support,"objects":sorted(objects)}
    bpy.context.view_layer.update()
    trees={key:_tree(obj) for key,obj in objects.items()}
    optical={}
    for name,view in plan["views"].items():
        samples={"closed":[],"unchanged":[],"refinished":[],"closed_secondary":[]}
        for kind,controls in (("closed",view["previously_unobstructed"]),("unchanged",view["untouched"]),
                              ("refinished",view["refinished"]),("closed_secondary",view["secondary_unobstructed"])):
            for sample in controls:
                pixel=sample["pixel"]
                eye,axis=_camera_ray(view,pixel)
                hits=[(distance,k,hit) for k,tree in trees.items()
                      for hit,_,_,distance in [tree.ray_cast(eye,axis,92.)] if hit is not None]
                found=min(hits,default=None)
                result={"pixel":pixel,"passed":False}
                if kind=="unchanged":
                    old=Vector(sample["original"]["xyz"])
                    result["passed"]=found is None or found[0]>=(old-eye).length-.002
                elif found is not None:
                    distance,key,hit=found
                    error=(hit-Vector(sample["target_world"])).length
                    target={"closed":plan,"refinished":plan["facing"],"closed_secondary":plan["secondary"]}[kind]
                    correct=target["component_id"]
                    result.update({"hit":key,"world_error_m":round(error,6),"passed":key==correct and error<.006})
                    if kind=="refinished":
                        normal_shift=(hit-Vector(sample["old_world"])).length
                        result["distance_along_view_to_old_m"]=round(normal_shift,6)
                        result["passed"]&=distance<(Vector(sample["old_world"])-eye).length and normal_shift<.16
                samples[kind].append(result)
        optical[name]=samples
    bounds=[[round(f((o.matrix_world@v.co)[i] for o in objects.values() for v in o.data.vertices),6)
             for i in range(3)] for f in (min,max)]
    return {"passed":support["passed"] and all(x["passed"] for v in optical.values() for a in v.values() for x in a),
            "support":support,"optics":optical,"bounds_world_m":bounds,"object_count":len(objects),
            "faces":{key:len(obj.data.polygons) for key,obj in objects.items()},"patch_scope":"linked-stage local add-on"}


def undo(scene):
    """Detach the local group and discard only this module's unused datablocks."""
    bucket=_collection(scene)
    if bucket is None:
        return {"status":"already_absent","removed":[]}
    objects=[o for o in bucket.objects if o.get(TAG)==OWNER]
    removed=[_id(o) for o in objects]
    scene.collection.children.unlink(bucket)
    if bucket.users==0:
        bpy.data.collections.remove(bucket)
        for obj in objects:
            if obj.users==0:
                mesh=obj.data
                bpy.data.objects.remove(obj)
                if mesh.users==0:
                    bpy.data.meshes.remove(mesh)
        for mat in list(bpy.data.materials):
            if mat.get(TAG)==OWNER and mat.users==0:
                bpy.data.materials.remove(mat)
    bpy.context.view_layer.update()
    return {"status":"removed","removed":removed}
