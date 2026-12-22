"""World-scale surface finishes for the shared ground and water volume."""
import math
import bpy
import numpy as np
from scene_io import DATA, read


def rgb(code):
    def convert(value):
        f = int(value,16)/255.
        return f/12.92 if f<=.04045 else ((f+.055)/1.055)**2.4
    return tuple(convert(code[i:i+2]) for i in (0,2,4))+(1.,)


def connect(tree, input_, value):
    if isinstance(value,bpy.types.NodeSocket):
        tree.links.new(value,input_)
    else:
        input_.default_value = value


def node(tree, name, label, location):
    item = tree.nodes.new(name)
    item.location = location
    item.label = label
    return item


def pbr(name, color, roughness):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.diffuse_color = rgb(color)
    material.roughness = roughness
    tree = material.node_tree
    shader = tree.nodes.get("Principled BSDF")
    shader.location = (330,140)
    shader.inputs["Base Color"].default_value = rgb(color)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Specular IOR Level"].default_value = .36
    tree.nodes.get("Material Output").location = (680,140)
    return material,tree,shader


def texture(tree, coordinate, kind, label, location):
    path = DATA / "表面数据" / kind
    image = bpy.data.images.get(kind)
    if image is None:
        image = bpy.data.images.load(str(path),check_existing=True)
        image.colorspace_settings.name = "Non-Color"
        image.pack()
        image.filepath_raw = "//场地/表面数据/"+kind
    item = node(tree,"ShaderNodeTexImage",label,location)
    item.image = image
    item.extension = "REPEAT"
    connect(tree,item.inputs["Vector"],coordinate)
    return item.outputs["Color"]


def flecks(tree, coordinate, scale, detail, location):
    noise = node(tree,"ShaderNodeTexNoise","现场尺度变化",location)
    connect(tree,noise.inputs["Vector"],coordinate)
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    noise.inputs["Roughness"].default_value = .61
    return noise.outputs["Fac"]


def blend(tree,factor,a,b,location,mode="MIX"):
    mix = node(tree,"ShaderNodeMixRGB","综合色差",location)
    mix.blend_type=mode
    for slot,val in enumerate((factor,a,b)):
        connect(tree,mix.inputs[slot],val)
    return mix.outputs[0]


FINISHES = {
    "meadow":("湖畔草坡","earth","334625","88A349",.62),
    "shade":("林下落叶土","earth","35431D","819C44",.8),
    "bank":("润湿石土","aggregate","3F4533","746B47",.73),
    "apron":("善思堂阶前浅石","plaza","948B78","C9C0A8",.83),
    "paving":("松涛园广场大板","plaza","88898A","BAB7AA",.72),
    "walk":("园路小料石","path","847765","C1AA86",.84),
    "washed":("岸边水洗石","aggregate","88755F","B6A587",.7),
    "lane":("回转道灰石","slate","666964","9A9C90",.86),
    "joint":("深色石缝","gneiss","464642","777572",.67),
    "granite":("松园路花岗岩","gneiss","827F73","B5AD96",.71),
    "lightstone":("浅色花岗岩","gneiss","969085","C4B8A1",.67),
    "silt":("松园湖底泥","earth","3B482A","778449",.85),
}


def site_material(key):
    name, kind, dark, bright, strength=FINISHES[key]
    title="松园 · "+name
    if title in bpy.data.materials:
        return bpy.data.materials[title]
    params=read(DATA/"法线与粗糙度参数.json")[kind]
    material,tree,bsdf=pbr(title,dark,params["roughness"])
    material["metric_repeat_m"]=params["tile_m"]
    material["status"]="inferred_surface"
    coordinate = node(tree,"ShaderNodeUVMap","场地坐标 · 米",(-1420,30))
    coordinate.uv_map = "R10 场地米制"
    uv = coordinate.outputs[0]
    scale = node(tree,"ShaderNodeVectorMath","实尺重复",(-1200,-280))
    scale.operation="SCALE"
    connect(tree,scale.inputs[0],uv)
    scale.inputs["Scale"].default_value=1/params["tile_m"]
    normal_texture=texture(tree,scale.outputs[0],kind+"_normal.png","切线空间法线 · 非颜色",(-720,-485))
    roughness=texture(tree,scale.outputs[0],kind+"_rough.png","线性粗糙度",(-720,-165))
    normal=node(tree,"ShaderNodeNormalMap","微表面",(-140,-430))
    normal.uv_map=coordinate.uv_map
    normal.inputs["Strength"].default_value=strength
    connect(tree,normal.inputs["Color"],normal_texture)
    broad=flecks(tree,uv,.4 if kind=="earth" else 1.9,4,(-1110,610))
    grain=flecks(tree,uv,107 if kind=="earth" else 238,2.6,(-1110,315))
    weight=blend(tree,.37,broad,grain,(-830,570))
    tones=node(tree,"ShaderNodeValToRGB","不均匀漫反射",(-570,595))
    tones.color_ramp.elements[0].position=.28
    tones.color_ramp.elements[0].color=rgb(dark)
    tones.color_ramp.elements[1].position=.73
    tones.color_ramp.elements[1].color=rgb(bright)
    connect(tree,tones.inputs["Fac"],weight)
    color=tones.outputs["Color"]
    if params["spacing_m"]:
        w,h=params["spacing_m"]
        brick=node(tree,"ShaderNodeTexBrick","错缝与逐板色差",(-820,195))
        for param,value in {"Scale":1.,"Mortar Size":.0035,"Mortar Smooth":.0022,
                            "Brick Width":w,"Row Height":h,"Bias":.03}.items():
            brick.inputs[param].default_value=value
        connect(tree,brick.inputs["Vector"],uv)
        brick.inputs["Color1"].default_value=(.67,.65,.62,1.)
        brick.inputs["Color2"].default_value=(1.,1.,1.,1.)
        brick.inputs["Mortar"].default_value=(.18,.16,.14,1.)
        color=blend(tree,.84,color,brick.outputs["Color"],(-135,360),"MULTIPLY")
    connect(tree,bsdf.inputs["Base Color"],color)
    connect(tree,bsdf.inputs["Roughness"],roughness)
    connect(tree,bsdf.inputs["Normal"],normal.outputs[0])
    return material


def project(obj, degrees=0.):
    mesh=obj.data
    if mesh.uv_layers.get("R10 场地米制"):
        return
    raw=np.empty(3*len(mesh.vertices),dtype=np.float32)
    mesh.vertices.foreach_get("co",raw)
    matrix=np.asarray(obj.matrix_world)
    xyz=raw.reshape(-1,3) @ matrix[:3,:3].T + matrix[:3,3]
    phi=math.radians(degrees)
    c,s=math.cos(phi),math.sin(phi)
    uv=(xyz[:,:2]-[258.,347.])@np.asarray([[c,-s],[s,c]])
    indices=np.empty(len(mesh.loops),dtype=np.int32)
    mesh.loops.foreach_get("vertex_index",indices)
    layer=mesh.uv_layers.new(name="R10 场地米制",do_init=False)
    layer.uv.foreach_set("vector",np.ascontiguousarray(uv[indices].ravel(),dtype=np.float32))
    mesh.update()


def lake_material():
    water,tree,bsdf=pbr("松园 · 湖水折射与悬浮物","456C4A",.052)
    water["ior"]=1.333
    water["origin"]="Lake photograph as colour reference; absorption and scattering inferred"
    bsdf.inputs["Base Color"].default_value=(.85,.975,.89,1.)
    bsdf.inputs["Transmission Weight"].default_value=1.
    bsdf.inputs["IOR"].default_value=1.333
    bsdf.inputs["Specular IOR Level"].default_value=.5
    geo=node(tree,"ShaderNodeNewGeometry","世界米制位置",(-1240,490))
    vec=node(tree,"ShaderNodeVectorMath","微风方向",(-1000,430))
    vec.operation="MULTIPLY"
    vec.inputs[1].default_value=(.38,.92,.5)
    connect(tree,vec.inputs[0],geo.outputs["Position"])
    capillary=node(tree,"ShaderNodeTexNoise","风纹 · 短波",(-730,460))
    capillary.noise_dimensions="4D"
    connect(tree,capillary.inputs["Vector"],vec.outputs[0])
    capillary.inputs["Scale"].default_value=10.4
    capillary.inputs["Detail"].default_value=3.3
    capillary.inputs["Roughness"].default_value=.56
    for i, w in ((1,.6),(49,.92),(97,.6),(145,.28),(193,.6)):
        capillary.inputs["W"].default_value=w
        capillary.inputs["W"].keyframe_insert(data_path="default_value",frame=i)
    normal=node(tree,"ShaderNodeBump","细波法线",(-240,415))
    normal.inputs["Strength"].default_value=.35
    normal.inputs["Distance"].default_value=.00325
    connect(tree,normal.inputs["Height"],capillary.outputs["Fac"])
    connect(tree,bsdf.inputs["Normal"],normal.outputs[0])
    volume=node(tree,"ShaderNodeVolumePrincipled","水中吸收与悬浮物散射",(-110,-400))
    volume.inputs["Absorption Color"].default_value=(.515,.628,.34,1.)
    volume.inputs["Color"].default_value=(.097,.173,.061,1.)
    volume.inputs["Density"].default_value=1.03
    volume.inputs["Anisotropy"].default_value=.15
    if "Density Attribute" in volume.inputs:
        volume.inputs["Density Attribute"].default_value=""
    output=tree.nodes.get("Material Output")
    output.location=(1070,10)
    connect(tree,output.inputs["Volume"],volume.outputs[0])
    path=node(tree,"ShaderNodeLightPath","阴影光线",(60,725))
    tint=node(tree,"ShaderNodeBsdfTransparent","漫射采样透射近似",(340,470))
    tint.inputs[0].default_value=(.78,.9,.68,1.)
    mixed=node(tree,"ShaderNodeMixShader","日光进水的阴影近似",(800,270))
    connect(tree,mixed.inputs[0],path.outputs["Is Shadow Ray"])
    connect(tree,mixed.inputs[1],bsdf.outputs[0])
    connect(tree,mixed.inputs[2],tint.outputs[0])
    connect(tree,output.inputs["Surface"],mixed.outputs[0])
    return water
