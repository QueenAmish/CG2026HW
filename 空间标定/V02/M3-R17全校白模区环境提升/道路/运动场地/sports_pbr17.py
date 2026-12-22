"""Local V01 sports ground finish and wear on editable meshes."""

import json
import bpy
from sports_common import HERE, read


MAP_INFO=HERE/"运动场地表图例.json"
GROUND="R17 运动场 · 按实地分区及磨损"
DETAILS={
    "chalk":((219,217,202),.71,0,.085),
    "court_chalk":((225,222,206),.61,0,.066),
    "coated_steel":((69,85,74),.49,.19,.078),
    "fixture_metal":((103,110,104),.44,.76,.071),
    "board_face":((210,210,198),.50,0,.032),
    "board_edge":((73,77,69),.62,.12,.046),
    "rim":((169,66,42),.43,.28,.060),
    "net":((102,106,94),.88,0,.032),
    "net_tape":((216,213,194),.73,0,.028),
    "bearing_concrete":((126,118,101),.86,0,.17),
}


def linear(x):
    c=x/255
    return c/12.92 if c<.04045 else ((c+.055)/1.055)**2.4


def rgb(color):
    return (*[linear(v) for v in color],1)


def add(tree,kind,label,x,y):
    n=tree.nodes.new(kind)
    n.label=label
    n.location=(x,y)
    return n


def image_node(tree,coord,name,color_space,x,y):
    n=add(tree,"ShaderNodeTexImage",name,x,y)
    image=bpy.data.images.load(str(HERE/name),check_existing=True)
    image.colorspace_settings.name=color_space
    image.pack()
    n.image=image
    n.interpolation="Linear"
    n.extension="EXTEND"
    tree.links.new(coord,n.inputs["Vector"])
    return n.outputs["Color"]


def noise(tree,coords,scale,detail,label,x,y):
    n=add(tree,"ShaderNodeTexNoise",label,x,y)
    n.noise_dimensions="3D"
    n.inputs["Scale"].default_value=scale
    n.inputs["Detail"].default_value=detail
    n.inputs["Roughness"].default_value=.63
    tree.links.new(coords,n.inputs["Vector"])
    return n.outputs["Fac"]


def math(tree,kind,a,b,label,x,y,c=None):
    n=add(tree,"ShaderNodeMath",label,x,y)
    n.operation=kind
    for i,s in enumerate((a,b,c)):
        if s is None:
            continue
        if isinstance(s,(int,float)):
            n.inputs[i].default_value=s
        else:
            tree.links.new(s,n.inputs[i])
    return n.outputs[0]


def map_range(tree,value,low,high,label,x,y):
    n=add(tree,"ShaderNodeMapRange",label,x,y)
    n.inputs["To Min"].default_value=low
    n.inputs["To Max"].default_value=high
    tree.links.new(value,n.inputs["Value"])
    return n.outputs["Result"]


def material(name):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    tree=m.node_tree
    shader=tree.nodes.get("Principled BSDF")
    shader.location=(750,100)
    tree.nodes.get("Material Output").location=(1060,100)
    return m,tree,shader


def bump(tree,value,strength,distance,shader,x,y):
    n=add(tree,"ShaderNodeBump","实尺度浅浮雕，显示网格原高程",x,y)
    n.inputs["Strength"].default_value=strength
    n.inputs["Distance"].default_value=distance
    tree.links.new(value,n.inputs["Height"])
    tree.links.new(n.outputs["Normal"],shader.inputs["Normal"])


def ground_material():
    existing=bpy.data.materials.get(GROUND)
    if existing is not None:
        return existing
    atlas=read(MAP_INFO)
    p,q,r,s=atlas["extent_xy"]
    w,h=r-p,s-q
    m,tree,shader=material(GROUND)
    m.diffuse_color=rgb((116,108,88))
    m["r17_sport_srs"]="V01 metre scale, world X/Y"
    m["r17_sport_source_slot"]="全校 · 运动场"
    m["r17_sport_atlas_extent_xy"]=atlas["extent_xy"]
    m["r17_sport_map_signatures"]=json.dumps(atlas["rasters"],ensure_ascii=False)
    world=add(tree,"ShaderNodeNewGeometry","V01 世界坐标，沿用接合地表", -1150,170).outputs["Position"]
    scale=add(tree,"ShaderNodeVectorMath","物理范围转换至图幅", -950,235)
    scale.operation="MULTIPLY"
    scale.inputs[1].default_value=(1/w,1/h,0)
    tree.links.new(world,scale.inputs[0])
    shift=add(tree,"ShaderNodeVectorMath","地表图幅坐标下界", -770,240)
    shift.operation="ADD"
    shift.inputs[1].default_value=(-p/w,-q/h,0)
    tree.links.new(scale.outputs["Vector"],shift.inputs[0])
    col=image_node(tree,shift.outputs["Vector"],"运动场地表颜色.png","sRGB",-555,465)
    data=image_node(tree,shift.outputs["Vector"],"运动场地表粗糙与磨损.png","Non-Color",-555,100)
    sep=add(tree,"ShaderNodeSeparateColor","场地粗糙／骨料／使用磨耗",-300,95)
    tree.links.new(data,sep.inputs["Color"])
    aggregate=noise(tree,world,214,2.3,"5 mm 橡胶、石英颗粒、草叶",-970,-200)
    pores=noise(tree,world,705,2.0,"1.4 mm 球场表面磨纹和浅孔",-970,-475)
    aggregate_level=math(tree,"MULTIPLY",aggregate,sep.outputs["Green"],"类型相关颗粒高度",0,-220)
    pores_level=math(tree,"MULTIPLY",pores,.24,"细孔低矮",0,-390)
    total=math(tree,"ADD",aggregate_level,pores_level,"合计近景颗粒",210,-220)
    bump(tree,total,.21,.004,shader,420,-180)
    rough_detail=map_range(tree,pores,-.04,.02,"微尺度粗糙度变化",20,-20)
    rough=math(tree,"ADD",sep.outputs["Red"],rough_detail,"保留真实底材粗糙范围",385,15)
    tree.links.new(rough,shader.inputs["Roughness"])
    tint=map_range(tree,aggregate,.72,1.12,"微观粉化与自然颗粒色",10,295)
    mix=add(tree,"ShaderNodeMixRGB","色区叠加温和老化",410,350)
    mix.blend_type="MULTIPLY"
    tree.links.new(sep.outputs["Blue"],mix.inputs[0])
    tree.links.new(col,mix.inputs[1])
    tree.links.new(tint,mix.inputs[2])
    tree.links.new(mix.outputs["Color"],shader.inputs["Base Color"])
    shader.inputs["IOR"].default_value=1.47
    shader.inputs["Specular IOR Level"].default_value=.24
    return m


def detail_material(finish):
    name="R17 运动场 PBR · "+finish
    existing=bpy.data.materials.get(name)
    if existing:
        return existing
    color,roughness,metal,weather=DETAILS[finish]
    m,tree,shader=material(name)
    m.diffuse_color=rgb(color)
    m["r17_surface_finish"]=finish
    shader.inputs["Roughness"].default_value=roughness
    shader.inputs["Metallic"].default_value=metal
    shader.inputs["Specular IOR Level"].default_value=.31
    world=add(tree,"ShaderNodeNewGeometry","按世界米采样器材材质",-750,0).outputs["Position"]
    dust=noise(tree,world,32 if "chalk" in finish else 16,2.6,"粉尘与长期风化",-510,160)
    grain=noise(tree,world,310,2.0,"表层细纹",-510,-155)
    tint=add(tree,"ShaderNodeValToRGB","斑驳按材料低对比",100,180)
    ramp=tint.color_ramp
    ramp.elements[0].position=.20
    ramp.elements[1].position=.80
    ramp.elements[0].color=rgb(tuple(max(0,int(x*(1-weather))) for x in color))
    ramp.elements[1].color=rgb(tuple(min(255,int(x*(1+weather*.19))) for x in color))
    tree.links.new(dust,tint.inputs["Fac"])
    tree.links.new(tint.outputs["Color"],shader.inputs["Base Color"])
    if finish in {"chalk","court_chalk"}:
        bump(tree,grain,.19,.003,shader,325,-100)
    elif finish not in {"net","net_tape"}:
        bump(tree,grain,.14,.0024,shader,325,-100)
    return m
