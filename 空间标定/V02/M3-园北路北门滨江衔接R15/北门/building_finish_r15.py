"""Appearance-only finishes for 049, 289 and the documented North Gate stonework."""

from collections import Counter
from dataclasses import dataclass
import hashlib
from math import radians

import bpy
import numpy as np


HOTEL="SYSU-SC-DRAFT-PART-000049"
TEACHING="SYSU-SC-DRAFT-PART-000289"
NORTH="SYSU-SC-R15-PART-NORTH-GATE"
ARCH="CAMPUS/R07/NORTH/PAIFANG/"
REVISION="R15-NORTH-BUILDINGS-PBR-01"
SITE_ONLY={HOTEL:{"local-frozen-land-display-contact-and-entry-transition"},TEACHING:{"SITE-graded-surface"}}
PLAZA={"R15/NORTH/PLAZA-BEARING-DECK":"plaza_bed", "R15/NORTH/R07-PAVING-UNITS":"plaza_stone",
       "R15/NORTH/SOUTH-R07-PLANTING-EDGES":"plaza_trim"}


@dataclass(frozen=True)
class Finish:
    family:str
    shade:str
    pale:str
    rough:float
    pitch:tuple=()
    source:str="施工规格推定"


FINISHES={
    "hotel_brick":Finish("brick","934D3D","C17F61",.73,(.225,.058,.0032,"957B6D"),"HG-EAST · HG-NORTH"),
    "hotel_deep_brick":Finish("brick","773B30","A95F48",.76,(.225,.058,.0032,"80635A"),"HG-NORTH · HG-ENTRY"),
    "teach_brick":Finish("brick","9E644F","CB9271",.74,(.198,.059,.0029,"8C786D"),"SSSE-2023 · ZWC-389-COURT"),
    "teach_court_brick":Finish("brick","884D3E","BB7C62",.75,(.198,.059,.0029,"826D65"),"ZWC-389-COURT"),
    "paving":Finish("stone","A39E97","CBC7BF",.72,source="HG-EAST · SSSE-2023"),
    "stone_trim":Finish("stone","B7AEA0","DED7CA",.62,source="HG-ENTRY · SSSE-2023"),
    "hotel_basal_stone":Finish("stone","797269","A9A198",.70,source="HG-ENTRY"),
    "stone_nosing":Finish("stone","514D47","858075",.63,source="HG-ENTRY"),
    "teach_stone_trim":Finish("stone","B9B7AD","D8D5C9",.60,source="SSSE-2023 · ZWC-389-COURT"),
    "teach_plinth":Finish("stone","87796C","A09386",.75,source="SSSE-2023"),
    "building_roof":Finish("stone","666661","96958D",.80,source="HG-ROOF · AERIAL-389-2024"),
    "matrix_mortar":Finish("stone","83786E","A19689",.81),
    "paint_ivory":Finish("paint","B8B2A6","DBD8CE",.69,source="HG-LOBBY · SSSE-2023"),
    "teach_paint":Finish("paint","B7B7B0","DEDDCF",.70,source="SYSU-2023 · SSSE-106-2026"),
    "hotel_wall_stone":Finish("veined","A58D71","DBCAA9",.39,source="HG-LOBBY"),
    "hotel_polished_floor":Finish("polished","A9977F","D6C7AE",.27,(.655,.655,.00165,"AA9B88"),"HG-LOBBY"),
    "hotel_inner_tile":Finish("tile","AEA494","D0C6B7",.60,(.535,.535,.0019,"888079"),"HG-LOBBY · HG-ROOM"),
    "hotel_black_stone":Finish("veined","382E2A","655044",.28,source="HG-LOBBY · HG-ROOM"),
    "teach_indoor_floor":Finish("tile","9A9A91","C8C8BA",.60,(.593,.593,.0023,"AAA799"),"SYSU-2023"),
    "teach_tier":Finish("stone","706A63","92887D",.70,source="SSSE-106-2026 颜色推定"),
    "anodized_bronze":Finish("metal","35302A","625449",.36,source="HG-ENTRY · HG-NORTH"),
    "glazing_frame":Finish("coated","414742","646E67",.37,source="SSSE-2023 · ZWC-389-COURT"),
    "steel":Finish("metal","A6A6A0","D2D4D3",.31,source="SSSE-2023 · HG-ENTRY"),
    "dark_steel":Finish("metal","45494A","707676",.43,source="ZWC-389-COURT"),
    "louvers":Finish("coated","454A4B","717778",.46,source="ZWC-389-COURT"),
    "brass":Finish("metal","977340","C9A568",.28,source="HG-LOBBY"),
    "hotel_clear":Finish("glass","C4D5D6","DEE6E3",.095,source="HG-EAST · HG-NORTH"),
    "teach_clear":Finish("glass","BECDCA","E1EAE3",.115,source="ZWC-389-COURT"),
    "inner_glass":Finish("glass","DBE0DB","F1F4EF",.103,source="HG-LOBBY · SSSE-405-2025"),
    "shower_glass":Finish("glass","D8E2DF","EEF3EF",.14,source="HG-ROOM"),
    "mirror":Finish("metal","C1C3BE","E6E8E2",.045),
    "wood_dark":Finish("wood","4C2E23","85604A",.42,source="HG-LOBBY · HG-ROOM · SSSE-405-2025"),
    "wood_school":Finish("wood","A48260","C8B097",.52,source="SYSU-2023 · SESE-301"),
    "dark_entry_case":Finish("coated","55372E","865C4A",.44,source="SSSE-2023"),
    "school_door":Finish("coated","65736D","8F9790",.55,source="SYSU-2023 推定"),
    "school_seat":Finish("coated","637D75","8D9E94",.60,source="SESE-389-301-EVENT-2024"),
    "neutral_linen":Finish("cloth","D3D0C3","F0EEE6",.87,source="HG-ROOM"),
    "guest_carpet":Finish("carpet","A29A87","C5BEAD",.85,source="HG-ROOM"),
    "lobby_carpet":Finish("carpet","683431","8F4B40",.84,source="HG-LOBBY"),
    "hotel_upholstery":Finish("cloth","716250","A89679",.76,source="HG-ROOM"),
    "hotel_drapery":Finish("cloth","746053","A59277",.82,source="HG-ROOM · HG-FOOD"),
    "teach_chair":Finish("cloth","3E4B4A","647471",.83,source="SSSE-106-2026 颜色推定"),
    "meeting_chair":Finish("cloth","454441","65625F",.77,source="SSSE-405-2025 · SSSE-506-2024"),
    "school_curtain":Finish("cloth","858B83","B4B9B1",.82,source="SSSE-405-2025"),
    "ceramic":Finish("glaze","D4D1C7","F4F1E6",.29,source="HG-ROOM"),
    "screen_off":Finish("screen","1A201F","2D3431",.285),
    "projector_screen":Finish("cloth","CCCCC0","E5E5D8",.82,source="SSSE-405-2025 · SYSU-2023"),
    "writing_board":Finish("coated","3B4C46","5D6D63",.68,source="SYSU-2023"),
    "fixture_opal":Finish("glaze","CAC6B8","F0ECE0",.31),
    "hardware":Finish("coated","4D4B46","77776E",.54),
    "sign_letters":Finish("coated","CDC5B6","E7E1D4",.47,source="HG-ENTRY · HG-NORTH"),
    "arch_stone":Finish("stone","8E8B81","C7C4B9",.73,source="NORTH-FRONT-LOCAL · NORTH-2026-COMMONS"),
    "arch_joint":Finish("stone","746F63","A8A398",.81,source="NORTH-FRONT-LOCAL"),
    "arch_carving":Finish("stone","99958A","CFCBBF",.68,source="NORTH-FRONT-LOCAL"),
    "arch_panel":Finish("stone","A6A195","C9C5B8",.69,source="NORTH-2016-RECUT"),
    "arch_pigment":Finish("coated","752D2B","913C34",.58,source="NORTH-FRONT-LOCAL · 2024 CMS"),
    "arch_rear_recess":Finish("stone","717069","95928A",.76,source="2016 题词确证，校侧凹槽色调推定"),
    "plaza_bed":Finish("stone","A39F95","BDB9AE",.79),
    "plaza_stone":Finish("stone","A8A69A","C7C3B6",.70,source="NORTH-2026-COMMONS · R07 原铺石"),
    "plaza_trim":Finish("stone","918C80","C0BCAD",.74,source="R07 南段场地旧构造"),
}


def rgb(value):
    v=[int(value[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in v)+(1.,)


def component(obj):
    return obj.get("component_id",obj.name)


def shader_input(tree,socket,value):
    if isinstance(value,bpy.types.NodeSocket):
        tree.links.new(value,socket)
    else:
        socket.default_value=value


def node(tree,node_type,label,position):
    n=tree.nodes.new(node_type)
    n.label=label
    n.location=position
    return n


def blend_color(tree,mix,dark,pale,label,at):
    n=node(tree,"ShaderNodeMixRGB",label,at)
    for s,v in zip(n.inputs,(mix,dark,pale),strict=True):
        shader_input(tree,s,v)
    return n.outputs[0]


def arithmetic(tree,kind,a,b,label,at):
    n=node(tree,"ShaderNodeMath",label,at)
    n.operation=kind
    shader_input(tree,n.inputs[0],a)
    shader_input(tree,n.inputs[1],b)
    return n.outputs[0]


def combine(tree,a,b,c,label,at):
    n=node(tree,"ShaderNodeCombineXYZ",label,at)
    for s,v in zip(n.inputs,(a,b,c),strict=True):
        shader_input(tree,s,v)
    return n.outputs[0]


def scaled(tree,value,factors,label,at):
    n=node(tree,"ShaderNodeVectorMath",label,at)
    n.operation="MULTIPLY"
    shader_input(tree,n.inputs[0],value)
    n.inputs[1].default_value=factors
    return n.outputs[0]


def metre_map(tree,part,family,geo):
    angle=radians(-9.390 if part==HOTEL else -9.9733 if part==TEACHING else -11.256)
    values=[]
    for j,source in enumerate((geo.outputs["Position"],geo.outputs["Normal"])):
        vector=node(tree,"ShaderNodeVectorRotate","Building axes in metres",(-1430,-140-j*210))
        vector.rotation_type="Z_AXIS"
        vector.inputs["Angle"].default_value=-angle
        shader_input(tree,vector.inputs["Vector"],source)
        axes=node(tree,"ShaderNodeSeparateXYZ","Separate building axes",(-1210,-140-j*210))
        tree.links.new(vector.outputs[0],axes.inputs[0])
        values.append(axes.outputs)
    axis,normal=values
    if family in {"tile","polished","carpet"}:
        return combine(tree,axis[0],axis[1],0.,"Floor plane",(-995,-180))
    normal_u=arithmetic(tree,"ABSOLUTE",normal[0],0.,"Wall facing local east",(-995,-350))
    normal_v=arithmetic(tree,"ABSOLUTE",normal[1],0.,"Wall facing local north",(-995,-530))
    side=arithmetic(tree,"GREATER_THAN",normal_u,normal_v,"Choose the horizontal wall tangent",(-790,-350))
    vdot=arithmetic(tree,"MULTIPLY",side,axis[1],"Local north tangent",(-605,-490))
    inv=arithmetic(tree,"SUBTRACT",1.,side,"Opposite wall tangent",(-790,-540))
    udot=arithmetic(tree,"MULTIPLY",inv,axis[0],"Local east tangent",(-605,-690))
    uv=arithmetic(tree,"ADD",udot,vdot,"Horizontal position in metres",(-425,-490))
    return combine(tree,uv,axis[2],0.,"Face plane in metres",(-230,-490))


def noise(tree,coords,frequency,detail,label,at):
    n=node(tree,"ShaderNodeTexNoise",label,at)
    n.inputs["Scale"].default_value=frequency
    n.inputs["Detail"].default_value=detail
    shader_input(tree,n.inputs["Vector"],coords)
    return n.outputs["Fac"]


def bump(tree,depth,rough,previous,label,at):
    n=node(tree,"ShaderNodeBump",label,at)
    n.inputs["Strength"].default_value=.52
    n.inputs["Distance"].default_value=depth
    shader_input(tree,n.inputs["Height"],rough)
    if previous is not None:
        shader_input(tree,n.inputs["Normal"],previous)
    return n.outputs[0]


def packed_micro_map(kind):
    name="R15 packed surface relief · "+kind
    existing=bpy.data.images.get(name)
    if existing:
        return existing
    n=256
    v=np.fft.fftfreq(n)*n
    u,z=np.meshgrid(v,v)
    radius=np.hypot(u,z)
    rng=np.random.default_rng({"clay":27163,"aggregate":27167,"textile":27181}[kind])
    field=np.fft.fft2(rng.standard_normal((n,n)))
    widths={"clay":(11.,44.,77.),"aggregate":(14.,51.,91.),"textile":(8.,34.,63.)}[kind]
    amplitude=sum(np.exp(-.5*((radius-width)/(width*.45))**2)*weight
                  for width,weight in zip(widths,(.50,1.,.69),strict=True))
    h=np.fft.ifft2(field*amplitude).real
    h=(h-h.mean())/max(1.e-7,h.std())
    if kind=="aggregate":
        h=.72*h+.28*np.maximum(0.,h)**2
    if kind=="textile":
        a=np.arange(n)*2*np.pi/n
        h=.51*h+.64*np.sin(53*a)[None,:]*np.cos(48*a)[:,None]
    h=np.clip(.50+.13*h,0,1).astype(np.float32)
    image=bpy.data.images.new(name,width=n,height=n,alpha=False,float_buffer=False)
    image.colorspace_settings.name="Non-Color"
    pixels=np.ones((n,n,4),np.float32)
    pixels[:,:,:3]=h[:,:,None]
    image.pixels.foreach_set(pixels.ravel())
    image["source"]="deterministic local micro-height field; packed with the material"
    image.pack()
    return image


def relief_map(tree,coords,family):
    kind,metres={"brick":("clay",.31),"stone":("aggregate",.41),"tile":("aggregate",.41),
                 "polished":("aggregate",.42),"veined":("aggregate",.43),
                 "cloth":("textile",.19),"carpet":("textile",.22)}[family]
    vec=scaled(tree,coords,(1/metres,1/metres,1/metres),"Metric texture repeat",(-100,-820))
    tex=node(tree,"ShaderNodeTexImage","Packed "+kind+" relief",(105,-820))
    tex.image=packed_micro_map(kind)
    tex.interpolation="Linear"
    if family in {"stone","veined"}:
        tex.projection="BOX"
        tex.projection_blend=.24
    shader_input(tree,tex.inputs[0],vec)
    return tex.outputs["Color"]


def courses(tree,coords,spec,color,normal):
    span,row,grout,g_color=spec.pitch
    brick=node(tree,"ShaderNodeTexBrick","Real-course pitch and mortar",(105,420))
    brick.offset=.5 if spec.family=="brick" else 0.
    brick.offset_frequency=2
    brick.inputs["Scale"].default_value=1.
    brick.inputs["Brick Width"].default_value=span
    brick.inputs["Row Height"].default_value=row
    brick.inputs["Mortar Size"].default_value=grout
    brick.inputs["Mortar Smooth"].default_value=.22*grout
    brick.inputs["Color1"].default_value=(.79,.79,.79,1.)
    brick.inputs["Color2"].default_value=(1.,1.,1.,1.)
    brick.inputs["Mortar"].default_value=(1.,1.,1.,1.)
    shader_input(tree,brick.inputs["Vector"],coords)
    variation=node(tree,"ShaderNodeMixRGB","Tile and brick batch variation",(295,470))
    variation.blend_type="MULTIPLY"
    variation.inputs[0].default_value=.48 if spec.family=="brick" else .22
    shader_input(tree,variation.inputs[1],color)
    shader_input(tree,variation.inputs[2],brick.outputs["Color"])
    color=blend_color(tree,brick.outputs["Fac"],variation.outputs[0],rgb(g_color),"Joint color",(512,360))
    height=arithmetic(tree,"SUBTRACT",1.,brick.outputs["Fac"],"Recessed mortar",(305,37))
    depth=.0013 if spec.family=="brick" else .00055
    normal=bump(tree,depth,height,normal,"Metric seam normal",(535,-250))
    return color,normal


def make_material(part,key):
    label="049" if part==HOTEL else "389" if part==TEACHING else "北门"
    title=f"R15 建筑饰面 | {label} | {key}"
    found=bpy.data.materials.get(title)
    if found is not None and found.get("r15_finish_revision")==REVISION:
        return found
    spec=FINISHES[key]
    family=spec.family
    mat=bpy.data.materials.new(title)
    mat["r15_finish_key"]=key
    mat["r15_finish_revision"]=REVISION
    mat["r15_finish_part"]=part
    mat["r15_surface_family"]=family
    mat["material_evidence"]=spec.source
    mat.use_nodes=True
    shade,pale=rgb(spec.shade),rgb(spec.pale)
    mat.diffuse_color=tuple(.53*a+.47*b for a,b in zip(shade,pale,strict=True))
    mat.roughness=spec.rough
    tree=mat.node_tree
    shader=tree.nodes.get("Principled BSDF")
    shader.location=(790,165)
    output=tree.nodes.get("Material Output")
    output.location=(1110,170)
    shader.inputs["Base Color"].default_value=mat.diffuse_color
    shader.inputs["Roughness"].default_value=spec.rough
    if family=="glass":
        shader.inputs["Transmission Weight"].default_value=1.
        shader.inputs["IOR"].default_value=1.48
        rays=node(tree,"ShaderNodeLightPath","Thin pane light transmission",(635,-330))
        shadow=node(tree,"ShaderNodeBsdfTransparent","Transmission through thin glazing",(820,-430))
        shadow.inputs[0].default_value=(.958,.975,.967,1.)
        mix=node(tree,"ShaderNodeMixShader","Thin-pane shadow handling",(988,170))
        tree.links.new(rays.outputs["Is Shadow Ray"],mix.inputs[0])
        tree.links.new(shader.outputs[0],mix.inputs[1])
        tree.links.new(shadow.outputs[0],mix.inputs[2])
        tree.links.new(mix.outputs[0],output.inputs[0])
        return mat
    geo=node(tree,"ShaderNodeNewGeometry","World-space surface in metres",(-1620,85))
    world=geo.outputs["Position"]
    surface=metre_map(tree,part,family,geo) if family in {"brick","tile","polished","cloth","carpet","wood"} else world
    coords=surface
    if family=="wood":
        coords=scaled(tree,surface,(1.8,48.,1.),"Timber fiber direction",(-70,-265))
    elif family in {"polished","veined"}:
        coords=scaled(tree,world,(1.08,3.8,38. if family=="veined" else 3.6),"Fine banded stone veins",(-1330,310))
    broad=noise(tree,coords,4.4 if family in {"polished","veined","wood"} else 2.9,3.,"Finish variation",(-960,510))
    fine_frequency=780 if family in {"cloth","carpet"} else 255 if family=="wood" else 230
    fine=noise(tree,coords,fine_frequency,2.,"Micro surface structure",(-535,280))
    shade_factor=arithmetic(tree,"MULTIPLY",broad,.73,"Strong mineral grain stays local",(-350,240))
    tint=arithmetic(tree,"ADD",shade_factor,.16,"Mean surface shade",(-195,240))
    color=blend_color(tree,tint,shade,pale,"Measured appearance range",(15,245))
    if key in {"arch_stone","arch_joint","arch_carving"}:
        h=node(tree,"ShaderNodeSeparateXYZ","Height at the exposed stone foot",(-1420,640))
        tree.links.new(world,h.inputs[0])
        stain=node(tree,"ShaderNodeMapRange","Restrained stone-foot damp staining",(-1145,720))
        tree.links.new(h.outputs["Z"],stain.inputs["Value"])
        stain.inputs["From Min"].default_value=3.43
        stain.inputs["From Max"].default_value=4.34
        stain.inputs["To Min"].default_value=.32
        stain.inputs["To Max"].default_value=0.
        light=arithmetic(tree,"MULTIPLY",stain.outputs[0],broad,"Small stone-foot variation",(-790,735))
        color=blend_color(tree,light,color,rgb("736D60"),"Weathered foot only",(190,249))
    distance={"stone":.00068,"brick":.00056,"polished":.00023,"veined":.00033,"tile":.00032,
              "cloth":.00043,"carpet":.00067,"wood":.00024,"coated":.00011,"paint":.00022,"glaze":.00008,
              "metal":.00010,"screen":.000032}[family]
    profile=relief_map(tree,surface,family) if family in {"stone","brick","polished","veined","tile","cloth","carpet"} else fine
    normal=bump(tree,distance,profile,None,"Micro-height to physical normals",(325,-490))
    if spec.pitch:
        color,normal=courses(tree,surface,spec,color,normal)
    tree.links.new(color,shader.inputs["Base Color"])
    tree.links.new(normal,shader.inputs["Normal"])
    low=spec.rough-(.07 if family in {"stone","brick","tile","wood"} else .025)
    variation=arithmetic(tree,"MULTIPLY",fine,(spec.rough-low)*1.65,"Micro roughness range",(278,30))
    rough=arithmetic(tree,"ADD",variation,low,"Physical surface roughness",(488,21))
    tree.links.new(rough,shader.inputs["Roughness"])
    if family=="metal":
        shader.inputs["Metallic"].default_value=.83
        if key=="mirror":
            shader.inputs["Metallic"].default_value=1.
    if family in {"polished","glaze","veined","wood"}:
        shader.inputs["Coat Weight"].default_value=.085 if family=="wood" else .14
        shader.inputs["Coat Roughness"].default_value=max(.18,spec.rough*.76)
    if family in {"cloth","carpet"}:
        shader.inputs["Sheen Weight"].default_value=.14
    return mat


HOTEL_SLOTS={"site":None,"floor_alt":"paving","walk":"paving","stone":"stone_trim",
             "stone_light":"stone_trim","roof":"building_roof","mortar":"hotel_brick","frame":"anodized_bronze",
             "metal":"steel","glass":"hotel_clear","brick":"hotel_deep_brick","glass_light":"hotel_clear",
             "alt":"hotel_deep_brick","joint":"matrix_mortar","light":"fixture_opal","stone_dark":"stone_nosing",
             "lining":"paint_ivory","floor":"hotel_inner_tile","iron":"dark_steel","panelling":"wood_dark",
             "linen":"neutral_linen","ceramic":"ceramic","glass_mid":"inner_glass","equipment":"hardware",
             "fabric":"hotel_upholstery","fabric_shadow":"hotel_drapery","ivory":"neutral_linen"}
TEACH_SLOTS={"ground":None,"paving":"paving","stone":"teach_stone_trim","steel":"steel","metal":"dark_steel",
             "base":"teach_plinth","lamp":"fixture_opal","court_masonry":"teach_court_brick","roof":"building_roof",
             "plaster":"teach_paint","floor":"teach_indoor_floor","window":"glazing_frame","pane":"teach_clear",
             "interior":"teach_paint","pilaster":"teach_court_brick","text":"sign_letters","door":"school_door",
             "ceramic":"ceramic","desk_surface":"wood_school","board":"writing_board","screen":"screen_off",
             "upholstery":"teach_chair","cloth":"school_curtain"}


def source_slot(mat):
    n=mat.name
    if len(n)>4 and n[-4]=='.' and n[-3:].isdigit():
        n=n[:-4]
    return n.rsplit('/',1)[-1]


def hotel_finish(obj,key):
    cid=component(obj).lower()
    role=obj.get("role","")
    public=cid.startswith("lobby-") or "reception" in cid or "l1-e-program" in cid
    if cid in {"east-entry-hotel-lettering","east-entry-english-identification"}:
        return "sign_letters"
    inside_partition=cid.endswith(("-public-partitions","-rooms-walls-and-bath-enclosures","-north-room-separations"))
    if inside_partition and key in {"mortar","stone_light"}:
        return "paint_ivory" if key=="mortar" else "stone_trim"
    if key=="floor_alt" and public:
        return "hotel_polished_floor"
    if key=="floor" and role=="floor":
        if cid.startswith("l1-"):
            return "hotel_polished_floor"
        level=cid.partition('-')[0].lstrip('l')
        if level.isdigit() and int(level)>=4:
            return "guest_carpet"
    if key=="stone_light" and public:
        return "hotel_wall_stone"
    if key=="stone_dark" and public:
        return "hotel_black_stone"
    if key=="stone" and (role=="foundation" or cid.startswith("entrance-")):
        return "hotel_basal_stone"
    if key=="stone" and public:
        return "hotel_wall_stone"
    if key=="glass_light" and role=="furniture" and not public:
        return "shower_glass"
    if key=="metal" and public:
        return "brass"
    if key=="fabric_shadow" and "reception" in cid:
        return "lobby_carpet"
    return HOTEL_SLOTS.get(key)


def teach_finish(obj,key):
    cid=component(obj).lower()
    role=obj.get("role","")
    meeting=cid.startswith(("l4-405-","l5-506-"))
    if key=="plaster" and ("-envelope-" in cid or cid=="r-parapets"):
        return "teach_brick"
    if key=="metal" and (role=="louver" or "sunhood" in cid):
        return "louvers"
    if key=="pane" and ("cabinet-glazing" in cid or "overdoor" in cid):
        return "inner_glass"
    if "mirror" in cid and "washroom" in cid:
        return "mirror"
    if key=="ceramic" and "electronic-sign" in cid:
        return "screen_off"
    if key=="interior" and "projection" in cid:
        return "projector_screen"
    if key=="floor" and cid.startswith("l1-106-"):
        return "teach_tier"
    if key=="board" and cid.startswith("l1-106-"):
        return "projector_screen"
    if key=="desk_surface" and ("seat-pads" in cid or "seat-backs" in cid):
        return "school_seat" if not meeting else "meeting_chair"
    if meeting and key in {"desk_surface","upholstery"}:
        return "wood_dark" if key=="desk_surface" else "meeting_chair"
    if key=="door" and ("cabinet" in cid or role=="furniture"):
        return "wood_dark" if meeting else "wood_school"
    if key=="door" and ("west-portal" in cid or "main-entry" in cid):
        return "dark_entry_case"
    return TEACH_SLOTS.get(key)


def north_finish(cid,name):
    if cid in PLAZA:
        return PLAZA[cid]
    if cid.endswith("/inscription") or "题字" in name:
        return "arch_panel"
    if "接缝" in name:
        return "arch_joint"
    if "雕饰" in name or "线脚" in name or cid.endswith(("/bud","/brackets")):
        return "arch_carving"
    return "arch_stone"


def eligible(o):
    part=o.get("part_id")
    cid=component(o)
    return o.type in {"MESH","CURVE","FONT"} and (
        (part in SITE_ONLY and cid not in SITE_ONLY[part]) or
        (part==NORTH and (cid.startswith(ARCH) or cid in PLAZA)))


def glyph_bottom(obj):
    """Identify the original milled bottoms without adding a single point."""
    xy=np.asarray((187.9,714.65))
    across=np.asarray((.9808,-.1952)); across/=np.linalg.norm(across)
    normal=np.asarray((-across[1],across[0]))
    sign=1 if "珠江" in component(obj) else -1
    m=obj.data
    coords=np.empty(3*len(m.vertices),np.float32)
    m.vertices.foreach_get("co",coords)
    tr=np.asarray(obj.matrix_world,dtype=np.float64)
    world=coords.reshape(-1,3) @ tr[:3,:3].T +tr[:3,3]
    u=(world[:,:2]-xy)@across
    v=(world[:,:2]-xy)@normal*sign
    depth=v.max()-v
    z=world[:,2]-3.46
    allowed=(.009<depth)&(depth<.020)&(abs(u)<2.723)&(6.59<z)&(z<8.155)
    return np.array([all(allowed[i] for i in p.vertices) for p in m.polygons],dtype=bool)


def binding(slot,mat):
    slot.link="OBJECT"
    slot.material=mat


def apply(scene):
    """Assign the scoped finishes and report newly changed material slots."""
    results={part:{"seen_objects":0,"refinished_slots":0,"kept_existing_r15_slots":0,
                  "unused_original_slots":0,"unmapped_slots":Counter(),"finish_slot_counts":Counter(),"engraving":{}}
             for part in (HOTEL,TEACHING,NORTH)}
    cache={}
    def material(part,key):
        pair=part,key
        if pair not in cache:
            cache[pair]=make_material(part,key)
        return cache[pair]

    bpy.context.view_layer.update()
    for obj in scene.objects:
        if not eligible(obj):
            continue
        part=obj["part_id"]
        cid=component(obj)
        report=results[part]
        report["seen_objects"]+=1
        face_use=Counter(p.material_index for p in obj.data.polygons) if obj.type=="MESH" else None
        for i,slot in enumerate(obj.material_slots):
            old=slot.material
            if face_use is not None and not face_use[i]:
                report["unused_original_slots"]+=1
                continue
            if old and old.get("r15_finish_revision")==REVISION:
                report["kept_existing_r15_slots"]+=1
                continue
            source=source_slot(old) if old else ""
            target=hotel_finish(obj,source) if part==HOTEL else teach_finish(obj,source) if part==TEACHING else north_finish(cid,source)
            if target is None:
                report["unmapped_slots"][source or "(empty)"]+=1
                continue
            binding(slot,material(part,target))
            report["refinished_slots"]+=1
            report["finish_slot_counts"][target]+=1
        if part==NORTH and cid.endswith("/inscription"):
            finish="arch_pigment" if "珠江" in cid else "arch_rear_recess"
            already=next((i for i,s in enumerate(obj.material_slots) if s.material
                          and s.material.get("r15_finish_key")==finish),None)
            mask=glyph_bottom(obj)
            if not bool(mask.any()) or mask.mean()>.65:
                raise RuntimeError(f"Unexpected engraved face coverage on {cid}")
            if already is None:
                if obj.data.users>1 or obj.data.library is not None:
                    obj.data=obj.data.copy()
                already=len(obj.material_slots)
                obj.data.materials.append(material(part,finish))
                binding(obj.material_slots[already],material(part,finish))
                owner=np.empty(len(obj.data.polygons),np.int32)
                obj.data.polygons.foreach_get("material_index",owner)
                owner[mask]=already
                obj.data.polygons.foreach_set("material_index",owner)
                report["refinished_slots"]+=1
                report["finish_slot_counts"][finish]+=1
            report["engraving"][cid]={"glyph_faces":int(mask.sum()),"total_faces":len(mask),"material":finish}
    bpy.context.view_layer.update()
    return {"revision":REVISION,"parts":results}


def mesh_fingerprint(obj):
    ident=hashlib.sha256(np.asarray(obj.matrix_world,np.float64).tobytes())
    if obj.type=="MESH":
        for collection,attribute,count,kind in ((obj.data.vertices,"co",3,np.float32),
                                                  (obj.data.loops,"vertex_index",1,np.int32),
                                                  (obj.data.polygons,"loop_total",1,np.int32)):
            arr=np.empty(count*len(collection),dtype=kind)
            collection.foreach_get(attribute,arr)
            ident.update(arr.tobytes())
    elif obj.type=="FONT":
        ident.update(obj.data.body.encode("utf8"))
    return ident.hexdigest()


def review_final(scene,baseline=None):
    """Read packed textures, exact engraving masks and optionally the archived geometry."""
    objects=[o for o in scene.objects if eligible(o)]
    used={s.material for o in objects for s in o.material_slots if s.material
          and s.material.get("r15_finish_revision")==REVISION}
    used_images={n.image for mat in used for n in mat.node_tree.nodes if n.type=="TEX_IMAGE" and n.image}
    arches={}
    for obj in objects:
        cid=component(obj)
        if cid.startswith(ARCH) and cid.endswith("/inscription"):
            mask=glyph_bottom(obj)
            seen=np.array([bool(obj.material_slots[p.material_index].material.get("r15_finish_key") in
                                {"arch_pigment","arch_rear_recess"}) for p in obj.data.polygons],bool)
            arches[cid]={"groove_polygons":int(mask.sum()),"correct_disjoint_assignment":bool(np.array_equal(mask,seen))}
    representative={}
    points={}
    for key in ("podium-02-opening-wall","lobby-stone-columns-panelled-wall-and-floor-joints",
                "two-open-glass-doors","L6-rooms-walls-and-bath-enclosures","L1-envelope-01-wall","SITE-west-approach-decks",
                "L1-106-writing-panels","L1-102-electronic-sign","L4-405-meeting-projection"):
        row=next((o for o in objects if component(o)==key),None)
        if row is not None:
            count=Counter(p.material_index for p in row.data.polygons)
            slots=Counter()
            for i,slot in enumerate(row.material_slots):
                if slot.material and count[i]:
                    slots[slot.material.get("r15_finish_key",slot.material.name)]+=int(count[i])
            representative[key]=dict(slots)
            v=row.data.vertices
            points[key]=[{"vertex_index":i,"world_xyz_m":tuple(row.matrix_world@v[i].co)}
                         for i in (0,len(v)//2,len(v)-1)]
    changed=[]
    if baseline is not None:
        reread={component(o):mesh_fingerprint(o) for o in objects}
        changed=[key for key,value in baseline.items() if reread.get(key)!=value]
    return {"target_objects":len(objects),"generated_r15_materials":len(used),
            "with_normal_nodes":sum(any(n.type=="BUMP" for n in m.node_tree.nodes) for m in used),
            "packed_images":{i.name:bool(i.packed_file) for i in used_images},"engraving":arches,
            "control_component_faces":representative,"world_geometry_control_points":points,
            "geometry_fingerprint_changes":changed,
            "geometry_compared":baseline is not None}
