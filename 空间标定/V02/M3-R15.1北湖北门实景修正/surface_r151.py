"""Build a continuous, material-aware garden surface on the saved R15 triangles."""
import math

import bpy

from project_r151 import ART, EXTENT
from shading_tools_r151 import attach_shared_ground, new, val, vector_scale


def mask_inputs(tree,position):
    x0,y0,x1,y1=EXTENT
    offset=tree.nodes.new("ShaderNodeVectorMath")
    offset.operation="SUBTRACT"
    tree.links.new(position,offset.inputs[0])
    offset.inputs[1].default_value=(x0,y0,0)
    uv=vector_scale(tree,offset.outputs[0],(1/(x1-x0),1/(y1-y0),0))
    image=bpy.data.images.load(str(ART/"场地表面PBR分区.png"),check_existing=True)
    image.colorspace_settings.name="Non-Color"
    image.pack()
    read=tree.nodes.new("ShaderNodeTexImage")
    read.name="R151_GROUND_MASK"
    read.label="V01 米制分区图"
    read.image=image
    read.extension="CLIP"
    read.interpolation="Linear"
    tree.links.new(uv,read.inputs["Vector"])
    split=tree.nodes.new("ShaderNodeSeparateColor")
    tree.links.new(read.outputs["Color"],split.inputs[0])
    return [split.outputs[name] for name in ("Red","Green","Blue")]


def noise(tree,vector,frequency,detail):
    return new(tree,"ShaderNodeTexNoise",{"Vector":vector,"Scale":frequency,
                                         "Detail":detail,"Roughness":.68}).outputs["Fac"]


def mix(tree,weight,left,right,mode="MIX"):
    node=new(tree,"ShaderNodeMixRGB",{0:weight,1:left,2:right})
    node.blend_type=mode
    return node.outputs["Color"]


def bump(tree,height,strength,distance,under=None):
    node=new(tree,"ShaderNodeBump",{"Height":height,"Strength":strength,"Distance":distance})
    if under is not None:
        val(tree,node.inputs["Normal"],under)
    return node.outputs["Normal"]


def opacity_mix(tree,weight,left,right):
    return new(tree,"ShaderNodeMixShader",{0:weight,1:left,2:right}).outputs[0]


def bsdf(tree,colour,roughness,normal):
    return new(tree,"ShaderNodeBsdfPrincipled",
               {"Base Color":colour,"Roughness":roughness,"Normal":normal,
                "Specular IOR Level":.31}).outputs["BSDF"]


def paint_material(label,aligned_tiles,terrain_only=False):
    material=bpy.data.materials.new("R15.1 · "+label)
    material.use_nodes=True
    material.diffuse_color=(.227,.221,.203,1.)
    tree=material.node_tree
    tree.nodes.clear()
    geo=tree.nodes.new("ShaderNodeNewGeometry")
    geo.label="统一米制世界表面"
    position=geo.outputs["Position"]
    lawn,soil,aggregate=mask_inputs(tree,position)
    shared=bpy.data.materials["松园 · 湖畔草坡"].node_tree.nodes["R13_SHARED_SWATCH"].node_tree
    palette=tree.nodes.new("ShaderNodeGroup")
    palette.node_tree=shared
    material["r13_palette"]=shared.name
    fine=noise(tree,position,108.,2.1)
    coarse=noise(tree,position,15.8,2.8)
    weather=noise(tree,position,.84,3.4)
    grain=bump(tree,fine,.31,.0065)
    dark=palette.outputs[3]
    green=palette.outputs[2]
    # Modulate the same seasonal palette as the short blades.
    turf_var=mix(tree,coarse,green,(.81,.85,.71,1.),"MULTIPLY")
    grass=bsdf(tree,turf_var,.93,bump(tree,coarse,.22,.017,grain))
    bed_colour=mix(tree,weather,dark,mix(tree,coarse,(.076,.064,.038,1.),(.118,.104,.068,1.)))
    bed=bsdf(tree,bed_colour,.89,bump(tree,coarse,.39,.028,grain))
    gravel_colour=mix(tree,fine,(.186,.193,.181,1.),(.295,.283,.250,1.))
    gravel_colour=mix(tree,weather,gravel_colour,(.195,.196,.176,1.))
    gravel=bsdf(tree,gravel_colour,.82,bump(tree,coarse,.26,.012,grain))
    stone_colour=mix(tree,coarse,(.251,.253,.235,1.),(.325,.317,.286,1.))
    stone_colour=mix(tree,weather,stone_colour,(.286,.274,.247,1.))
    stone_normal=grain
    if aligned_tiles:
        rotate=new(tree,"ShaderNodeVectorRotate",{"Vector":position,"Axis":(0.,0.,1.),
                                                  "Angle":math.radians(9.3)})
        rotate.rotation_type="AXIS_ANGLE"
        joints=new(tree,"ShaderNodeTexBrick",{"Vector":rotate.outputs[0],
                 "Scale":1.,"Brick Width":.64,"Row Height":.46,"Mortar Size":.0035,
                 "Mortar Smooth":.002,"Color1":stone_colour,"Color2":(.275,.285,.272,1.),
                 "Mortar":(.124,.125,.112,1.)})
        joints.offset=0.
        stone_colour=joints.outputs["Color"]
        stone_normal=bump(tree,joints.outputs["Fac"],.31,.004,grain)
    stone=bsdf(tree,stone_colour,.73,stone_normal)
    hard=opacity_mix(tree,aggregate,stone,gravel)
    surface=opacity_mix(tree,lawn,hard,grass)
    surface=opacity_mix(tree,soil,surface,bed)
    target=tree.nodes.new("ShaderNodeOutputMaterial")
    tree.links.new(surface,target.inputs["Surface"])
    # Mixed ground paints are limited by registered upper-face masks.
    material["r151_basis"]="local EPSG:32649 world XY, same R13 grass colour field"
    if terrain_only:
        material["r151_only_on_soft_support"]=True
    return material


def materials(scene):
    return attach_shared_ground(scene,paint_material)
