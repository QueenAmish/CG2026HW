"""Apply meter-scaled scanned PBR and public-space finishes after white-model approval."""

from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from project_r15 import CITY, ROOT, digest, read


ASSETS=ROOT/"材质贴图"
UV="R15 市政局部面米制"
PREFIX="R15/CITY/"


def texture_data():
    scan=read(ASSETS/"扫描资源署名及指纹.json")
    entries={}
    for row in scan:
        f=ASSETS/row["file"]
        assert digest(f)==row["sha256"] and row["license"]=="CC0"
        entries[row["asset"],row["role"]]=f
    return entries


def surface(key,color,rough):
    mat=bpy.data.materials.new("R15 PBR · "+key)
    mat.use_nodes=True
    mat.diffuse_color=(*color,1.)
    mat.roughness=rough
    tree=mat.node_tree
    bs=next(n for n in tree.nodes if n.type=="BSDF_PRINCIPLED")
    bs.location=(405,80)
    bs.inputs["Base Color"].default_value=mat.diffuse_color
    bs.inputs["Roughness"].default_value=rough
    end=next(n for n in tree.nodes if n.type=="OUTPUT_MATERIAL")
    end.location=(715,80)
    return mat,tree,bs,end


def add(tree,kind,name,x,y):
    node=tree.nodes.new(kind)
    node.label=name
    node.location=x,y
    return node


def metric_mapping(tree,scale):
    uv=add(tree,"ShaderNodeUVMap","铺面法线与纹理共用米制投影",-1050,410)
    uv.uv_map=UV
    c=add(tree,"ShaderNodeVectorMath","把米制坐标映射到扫描宽度",-826,410)
    c.operation="SCALE"
    c.inputs["Scale"].default_value=1./scale
    tree.links.new(uv.outputs[0],c.inputs[0])
    return c.outputs[0]


def fbm(tree,socket,scale,d,position):
    n=add(tree,"ShaderNodeTexNoise","区内自然变化",*position)
    if socket is not None:
        tree.links.new(socket,n.inputs["Vector"])
    n.inputs["Scale"].default_value=scale
    n.inputs["Detail"].default_value=d
    n.inputs["Roughness"].default_value=.59
    return n.outputs["Fac"]


def mix(tree,a,b,t,label,position):
    n=add(tree,"ShaderNodeMixRGB",label,*position)
    n.inputs[0].default_value=t
    for value,socket in ((a,n.inputs[1]),(b,n.inputs[2])):
        if isinstance(value,tuple):
            socket.default_value=value
        else:
            tree.links.new(value,socket)
    return n.outputs[0]


def scanned(entries,name,asset,scale,color,rough,normal_strength,tint_range=(.87,1.06),scan_fraction=.93):
    mat,tree,bs,_=surface(name,color,rough)
    drive=metric_mapping(tree,scale)
    macro=add(tree,"ShaderNodeNewGeometry","连续世界位置",-1060,-440)
    field=fbm(tree,macro.outputs["Position"],.21,2.4,(-830,-445))
    lighting=add(tree,"ShaderNodeMapRange","区域自然色差",-610,-510)
    lighting.inputs["To Min"].default_value=tint_range[0]
    lighting.inputs["To Max"].default_value=tint_range[1]
    tree.links.new(field,lighting.inputs["Value"])
    taps={}
    for i,k in enumerate(("diff","rough","nor_gl")):
        p=entries[asset,k]
        n=add(tree,"ShaderNodeTexImage",asset+" · "+k,-597,430-225*i)
        n.image=bpy.data.images.load(str(p),check_existing=True)
        n.image.colorspace_settings.name="sRGB" if k=="diff" else "Non-Color"
        n.image.pack()
        n.extension="REPEAT"
        n.interpolation="Linear"
        tree.links.new(drive,n.inputs["Vector"])
        taps[k]=n.outputs["Color"]
    rgb=add(tree,"ShaderNodeMixRGB","保留实扫颗粒和整体色调",-308,383)
    rgb.blend_type="MULTIPLY"
    rgb.inputs[0].default_value=1.
    tree.links.new(taps["diff"],rgb.inputs[1])
    tree.links.new(lighting.outputs["Result"],rgb.inputs[2])
    tint=add(tree,"ShaderNodeMixRGB","按场地材质基色调校",-92,365)
    tint.blend_type="MULTIPLY"
    tint.inputs[0].default_value=.32
    tint.inputs[2].default_value=(*color,1.)
    tree.links.new(rgb.outputs["Color"],tint.inputs[1])
    controlled=mix(tree,(*color,1.),tint.outputs["Color"],scan_fraction,"匹配本地底色，保留扫描细纹",(127,359))
    tree.links.new(controlled,bs.inputs["Base Color"])
    remap=add(tree,"ShaderNodeMapRange","保留粗糙变化、避免大面过亮",-240,90)
    remap.inputs["To Min"].default_value=max(.18,rough-.20)
    remap.inputs["To Max"].default_value=min(.98,rough+.10)
    tree.links.new(taps["rough"],remap.inputs["Value"])
    tree.links.new(remap.outputs[0],bs.inputs["Roughness"])
    normal=add(tree,"ShaderNodeNormalMap","OpenGL 切线法线",-242,-161)
    normal.uv_map=UV
    normal.space="TANGENT"
    normal.inputs["Strength"].default_value=normal_strength
    tree.links.new(taps["nor_gl"],normal.inputs["Color"])
    tree.links.new(normal.outputs["Normal"],bs.inputs["Normal"])
    mat["scan_source"]="https://polyhaven.com/a/"+asset
    mat["width_m"]=scale
    return mat


def particulate(key,seed,c0,c1,scale,rough,distance,metal=0.):
    mat,tree,bs,_=surface(key,c0,rough)
    geom=add(tree,"ShaderNodeNewGeometry","世界米制控制",-880,215)
    coarse=fbm(tree,geom.outputs["Position"],scale,3.0,(-653,267))
    color=mix(tree,(*c0,1.),(*c1,1.),.5,"低频和表面颜色",(-395,280))
    tree.links.new(coarse,color.node.inputs[0])
    tree.links.new(color,bs.inputs["Base Color"])
    fine=fbm(tree,geom.outputs["Position"],125.*seed,2.0,(-647,-29))
    bump=add(tree,"ShaderNodeBump","近距微表面",-299,-115)
    bump.inputs["Strength"].default_value=.35
    bump.inputs["Distance"].default_value=distance
    tree.links.new(fine,bump.inputs["Height"])
    tree.links.new(bump.outputs[0],bs.inputs["Normal"])
    bs.inputs["Metallic"].default_value=metal
    return mat


def water(name,depth_tone,open_river):
    mat,tree,bs,_=surface(name,depth_tone,.17 if open_river else .08)
    bs.inputs["IOR"].default_value=1.333
    bs.inputs["Transmission Weight"].default_value=.48 if open_river else .76
    bs.inputs["Specular IOR Level"].default_value=.5
    loc=add(tree,"ShaderNodeNewGeometry","固定岸脚，动态波面法线",-970,255)
    waves=[]
    for index,(axis,scale,phase) in enumerate((("X",1.53,.71),("Y",2.90,-.46))):
        wave=add(tree,"ShaderNodeTexWave","弱行波 "+axis,-675,330-235*index)
        wave.wave_type="BANDS"
        wave.bands_direction=axis
        wave.inputs["Scale"].default_value=scale
        wave.inputs["Distortion"].default_value=6.3 if open_river else 4.1
        wave.inputs["Detail"].default_value=3.6
        driver=wave.inputs["Phase Offset"].driver_add("default_value").driver
        driver.expression=f"frame * {phase/24.:.8f}"
        tree.links.new(loc.outputs["Position"],wave.inputs["Vector"])
        waves.append(wave.outputs["Fac"])
    combined=mix(tree,waves[0],waves[1],.40,"交叉风纹",(-295,220))
    bump=add(tree,"ShaderNodeBump","表面细浪",-32,220)
    bump.inputs["Strength"].default_value=.43
    bump.inputs["Distance"].default_value=.023 if open_river else .010
    tree.links.new(combined,bump.inputs["Height"])
    tree.links.new(bump.outputs[0],bs.inputs["Normal"])
    mat["water_state"]="display water level and procedural normal variation"
    return mat


def face_uv(obj):
    data=obj.data
    arrays=np.empty(3*len(data.vertices),np.float32)
    data.vertices.foreach_get("co",arrays)
    matrix=np.array(obj.matrix_world)
    coords=arrays.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3]
    faces=len(data.polygons)
    num=np.empty(faces,np.int32)
    nor=np.empty(3*faces,np.float32)
    data.polygons.foreach_get("loop_total",num)
    data.polygons.foreach_get("normal",nor)
    axis=np.repeat(abs(nor.reshape(-1,3)@matrix[:3,:3].T).argmax(axis=1),num)
    ids=np.empty(len(data.loops),np.int32)
    data.loops.foreach_get("vertex_index",ids)
    p=coords[ids]
    u=np.where(axis==0,p[:,1]-660.,p[:,0]-180.)
    v=np.where(axis==2,p[:,1]-660.,p[:,2])
    layer=data.uv_layers.get(UV) or data.uv_layers.new(name=UV,do_init=False)
    layer.uv.foreach_set("vector",np.ascontiguousarray(np.c_[u,v],dtype=np.float32).ravel())


def replace_materials(o,mat):
    face_uv(o)
    o.data.materials.clear()
    o.data.materials.append(mat)
    o.data.polygons.foreach_set("material_index",np.zeros(len(o.data.polygons),np.int32))
    o["r15_pbr_state"]="fitted_display_material"


def campus_ground(o,mats):
    face_uv(o)
    keys=("soft","street","concrete","fill","shore")
    for k in keys:
        o.data.materials.append(mats[k])
    c=np.empty(len(o.data.polygons),np.int32)
    o.data.attributes["source_surface_code"].data.foreach_get("value",c)
    slots=np.zeros(len(c),np.int32)
    slots[np.isin(c,[2,9,201])]=1
    slots[np.isin(c,[1,3,5,7,8,14,15,17,47,123,144,151,203,204,213])]=2
    slots[c==9120]=3
    slots[np.isin(c,[129,143])]=4
    o.data.polygons.foreach_set("material_index",slots+len(o.data.materials)-len(keys))


def tunnel_light(scene,mat):
    bs=next(x for x in mat.node_tree.nodes if x.type=="BSDF_PRINCIPLED")
    bs.inputs["Emission Color"].default_value=(1.,.90,.76,1.)
    bs.inputs["Emission Strength"].default_value=2.3
    layout=read(CITY/"市政道路装配.json")
    arr=np.asarray(layout["roof_stations"],float)
    slow=np.asarray(layout["slow_covered_structure"],float)
    collection=bpy.data.collections.new("R15 · 箱涵照明与进入段")
    scene.collection.children.link(collection)
    count=0
    for x in np.arange(arr[4,0],arr[-4,0],5.8):
        y,z=[float(np.interp(x,arr[:,0],arr[:,i])) for i in (1,2)]
        for off in (-5.17,4.95):
            name=f"R15 · 箱涵通行灯 {count+1:02d}"
            light=bpy.data.lights.new(name,"AREA")
            light.shape="RECTANGLE"
            light.size=1.22
            light.size_y=.25
            light.color=(.94,.972,1.)
            watts=76. if x<136. or x>214. else 49.
            light.energy=watts
            d=light.driver_add("energy").driver
            variable=d.variables.new()
            variable.name="period"
            variable.type="SINGLE_PROP"
            variable.targets[0].id_type="SCENE"
            variable.targets[0].id=scene
            variable.targets[0].data_path='["照明 · 00 时段"]'
            d.expression=f"{watts:.2f} * (1 - 0.18 * (period == 2))"
            lamp=bpy.data.objects.new(name,light)
            collection.objects.link(lamp)
            lamp.location=(float(x),y+off,z-.72)
            lamp["component_id"]=PREFIX+f"LIGHT/TUNNEL/{count+1:02d}"
            lamp["evidence_state"]="inferred_lighting"
            count+=1
    for i,x in enumerate(np.arange(slow[0,0]+2.14,slow[-1,0],6.1)):
        y,z=[float(np.interp(x,slow[:,0],slow[:,j])) for j in (1,2)]
        name=f"R15 · 慢行廊道灯 {i+1:02d}"
        light=bpy.data.lights.new(name,"AREA")
        light.shape="RECTANGLE"
        light.size=.77
        light.size_y=.155
        light.color=(.96,.985,1.)
        light.energy=26.
        lamp=bpy.data.objects.new(name,light)
        collection.objects.link(lamp)
        lamp.location=(float(x),y,z+2.89)
        lamp["component_id"]=PREFIX+f"LIGHT/SLOW/{i+1:02d}"
        lamp["evidence_state"]="inferred_lighting"
        count+=1
    return count


def apply(scene):
    assets=texture_data()
    mats={
        "street":scanned(assets,"沥青 · 滨江路","asphalt_01",2.1,(.66,.73,.75),.80,.78),
        "promenade":scanned(assets,"沿江慢行 · 细粒铺面","asphalt_01",2.1,(.217,.226,.213),
                            .83,.56,(.94,1.02),.65),
        "concrete":scanned(assets,"水泥铺面 · 慢行与城市步道","concrete_floor_03",2.29,(.85,.81,.71),.78,.72),
        "structure":scanned(assets,"挡墙 · 浅灰混凝土","concrete_wall_003",2.0,(.55,.56,.54),
                            .77,.24,(.94,1.04),.22),
        "roof":scanned(assets,"箱涵顶板 · 素灰混凝土","concrete_wall_003",3.78,(.42,.425,.419),
                       .82,.19,(.96,1.02),.14),
        "shore":scanned(assets,"临水压顶 · 浅灰毛面","concrete_floor_03",1.74,(.72,.74,.69),.72,.61),
        "soft":particulate("季润裸地与草底",1.,(.081,.122,.033),(.24,.235,.118),1.24,.92,.0018),
        "fill":particulate("地下结构土",.7,(.072,.059,.043),(.14,.088,.06),2.4,.95,.002),
        "marking":particulate("标线 · 白色热熔漆",1.7,(.68,.68,.60),(.89,.88,.78),15.,.65,.00028),
        "marking_yellow":particulate("中心线 · 黄色热熔漆",1.9,(.64,.40,.018),(.91,.67,.066),13.,.64,.00027),
        "hardware":particulate("栏杆 · 旧镀锌与深色涂层",1.,(.088,.102,.103),(.18,.211,.231),.85,.51,.00043,.74),
        "lens":surface("封闭配光灯罩",(.83,.86,.82),.33)[0],
        "river":water("珠江 · 微浪与反射",(.085,.153,.118),True),
        "north_lake":water("北湖 · 林下水光",(.024,.096,.052),False)
    }
    updated={}
    for o in tuple(scene.objects):
        if o.type!="MESH":
            continue
        k=o.get("component_id","")
        role=o.get("r15_role","")
        if k.startswith(PREFIX):
            if role=="carriageway":
                role="street"
            if role=="paving":
                role="concrete"
            if k in {PREFIX+"WATER/QUAY/COPING",PREFIX+"FERRY/PONTOON"}:
                role="shore"
            if k==PREFIX+"GROUND/promenade":
                role="promenade"
            if k in {PREFIX+"STRUCT/BOX/ROOF",PREFIX+"FERRY/SHORE-CANOPY"}:
                role="roof"
            mat=mats[role]
            replace_materials(o,mat)
            updated[k]=mat.name
        elif k=="R15/CONTEXT/GROUND":
            campus_ground(o,mats)
            updated[k]="原地表面码对应六类PBR材质"
        elif k=="R15/CONTEXT/NORTH-LAKE":
            replace_materials(o,mats["north_lake"])
            updated[k]=mats["north_lake"].name
    number=tunnel_light(scene,mats["lens"])
    return {"materialized":updated,"scan_maps":len(assets),"covered_road_and_walk_lights":number,
            "display_water_animation":"river and north lake use directional normal waves"}
