"""Meter-scaled mineral grain, edge fines, and old visual repair materials."""

import bpy
from road_detail171 import PREFIX


# Base colors are linear Blender values near the receiving surfaces.
FINISHES={
    "gray_axis_granite":((.383,.362,.325),.74,.0042,.30,265),
    "warm_lingnan_granite":((.405,.367,.309),.71,.0033,.21,283),
    "grit_granite_edge":((.297,.269,.217),.86,.0045,.34,180),
    "asphalt_shoulder":((.073,.074,.066),.86,.0036,.36,175),
    "bitumen_old_patch":((.061,.062,.057),.79,.0028,.23,190),
    "concrete_foot":((.268,.252,.221),.79,.0027,.28,260),
    "concrete_joint":((.202,.184,.155),.84,.0027,.20,245),
    "drain_cast_iron":((.075,.061,.048),.64,.0020,.38,210),
}
LABELS={
    "gray_axis_granite":"逸仙路接续石板","warm_lingnan_granite":"岭南路荔枝面石板",
    "grit_granite_edge":"石道侧缘磨屑","asphalt_shoulder":"沥青接边与磨耗",
    "bitumen_old_patch":"车道旧补沥青","concrete_foot":"水泥道边口浅补",
    "concrete_joint":"水泥道局部缩缝","drain_cast_iron":"旧排水格栅铸铁"
}


def node(tree,kind,label,x,y):
    node=tree.nodes.new(kind)
    node.label=label
    node.location=(x,y)
    return node


def noise(tree,source,scale,detail,label,y):
    n=node(tree,"ShaderNodeTexNoise",label,-590,y)
    n.inputs["Scale"].default_value=scale
    n.inputs["Detail"].default_value=detail
    n.inputs["Roughness"].default_value=.69
    tree.links.new(source,n.inputs["Vector"])
    return n.outputs["Fac"]


def material(style,variant):
    name=PREFIX+LABELS[style]+f" {variant+1}"
    old=bpy.data.materials.get(name)
    if old:
        return old
    base,rough,depth,contrast,grain=FINISHES[style]
    factor=1+(-.077,-.022,.035,.080)[int(variant)%4]
    color=tuple(c*factor for c in base)
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1.)
    m.use_nodes=True
    m["evidence"]="R17.1 校道实网量测与同址饰面依据"
    m["r171_road_lithology"]=style
    tree=m.node_tree
    shader=tree.nodes.get("Principled BSDF")
    shader.location=(620,160)
    shader.inputs["Specular IOR Level"].default_value=.25
    if style=="drain_cast_iron":
        shader.inputs["Metallic"].default_value=.66
    tree.nodes.get("Material Output").location=(920,160)
    coords=node(tree,"ShaderNodeNewGeometry","世界坐标采样（米）",-810,100).outputs["Position"]
    fine=noise(tree,coords,grain,2.8,"矿物、橡胶碎粒与石英",180)
    broad=noise(tree,coords,1.34,2.15,"低频日晒与局部渗水",-110)
    edge=noise(tree,coords,19.,2.1,"相邻修缮与细小擦痕",-390)
    pigment=node(tree,"ShaderNodeValToRGB","细矿物与修补粒色",-315,255)
    ramp=pigment.color_ramp
    ramp.elements[0].position=.16
    ramp.elements[1].position=.86
    ramp.elements[0].color=(*(max(0,c*(1-contrast*.69)) for c in color),1.)
    ramp.elements[1].color=(*(min(1,c*(1+contrast*.45)) for c in color),1.)
    tree.links.new(fine,pigment.inputs["Fac"])
    shade=node(tree,"ShaderNodeMapRange","边缘湿痕减暗与粉化",-290,-75)
    shade.inputs["To Min"].default_value=.74
    shade.inputs["To Max"].default_value=1.09
    tree.links.new(broad,shade.inputs["Value"])
    mix=node(tree,"ShaderNodeMixRGB","沿世界地面连续的磨耗色",130,240)
    mix.blend_type="MULTIPLY"
    mix.inputs[0].default_value=.65
    tree.links.new(pigment.outputs["Color"],mix.inputs[1])
    tree.links.new(shade.outputs["Result"],mix.inputs[2])
    tree.links.new(mix.outputs["Color"],shader.inputs["Base Color"])
    grazed=node(tree,"ShaderNodeMapRange","磨光位置与未磨位置粗糙不同",140,15)
    grazed.inputs["To Min"].default_value=rough-.14
    grazed.inputs["To Max"].default_value=rough+.09
    tree.links.new(edge,grazed.inputs["Value"])
    tree.links.new(grazed.outputs["Result"],shader.inputs["Roughness"])
    bump=node(tree,"ShaderNodeBump","浅颗粒与石纹，原高程保留",355,-140)
    bump.inputs["Strength"].default_value=.22
    bump.inputs["Distance"].default_value=depth
    tree.links.new(fine,bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"],shader.inputs["Normal"])
    return m
