"""Finish the physically conformed paths and the water garden in world metres."""
import sys
import numpy as np
import bpy
from project_r16 import R15, R152, ROOT, REVIEW, WORK, digest, read, write
from capture_r16 import key
from road_r16 import attr_array
sys.path.insert(0,str(R152))
from materials152 import assign, create
from materials152 import vector,mathnode,mix,noise,bsdf,detail_stone,uv_map

GARDEN=ROOT/"园林"
BOUNDS=(-50.,318.,165.,517.)
GROUND={"R16/SITE/NATIVE","R16/WEST/SHOULDER","R16/FOUNTAIN/APRON","R16/JOIN/EAST-GRADE",
        "site/world_display_surface/site","site-ground","site-locally-graded","site.blended_approaches/terrain"}
SHADERS={
    "brick":((.152,.123,.099),(.301,.243,.196),.78,1.5),
    "granite":((.241,.245,.230),(.392,.389,.363),.68,1.8),
    "stone":((.231,.224,.202),(.369,.356,.329),.71,1.8),
    "edge":((.31,.305,.286),(.442,.425,.383),.76,1.3),
    "service":((.061,.068,.075),(.121,.125,.119),.84,2.0),
    "backing":((.144,.127,.101),(.213,.193,.160),.84,1.6),
    "coping":((.30,.31,.30),(.441,.434,.388),.64,1.15),
    "blue_tile":((.014,.143,.133),(.072,.336,.311),.36,.84),
}


def texture(nt,name,mode,uv):
    filename="asphalt_01" if name=="service" else "concrete_floor_03"
    f=R15/"材质贴图"/(filename+"_"+mode+".jpg")
    im=bpy.data.images.get(f.name)
    if im is None:im=bpy.data.images.load(str(f),check_existing=True)
    if not im.packed_file:im.pack()
    im.colorspace_settings.name="sRGB" if mode=="diff" else "Non-Color"
    n=create(nt,"ShaderNodeTexImage",f.stem);n.image=im
    assign(nt,n.inputs[0],uv)
    return n.outputs["Color"]


def mapped_uv(obj):
    me=obj.data
    uv=me.uv_layers.get("R16_metre") or me.uv_layers.new(name="R16_metre")
    pts=np.empty(3*len(me.vertices),np.float32);me.vertices.foreach_get("co",pts)
    t=np.asarray(obj.matrix_world)
    world=pts.reshape(-1,3)@t[:3,:3].T+t[:3,3]
    indices=np.empty(len(me.loops),np.int32);me.loops.foreach_get("vertex_index",indices)
    # Align the paving grain with the local campus axis. Zero the projection near the site.
    coords=(world[:,:2]-[87.,400.])@np.array([[.98365,.1801],[-.1801,.98365]])
    uv.data.foreach_set("uv",np.ascontiguousarray(coords[indices],dtype=np.float32).ravel())


def paving_material(kind):
    lo,hi,rough,size=SHADERS[kind]
    m=bpy.data.materials.new("R16 · 花岗岩与园路 · "+kind)
    m.diffuse_color=(*hi,1.);m.use_nodes=True
    nt=m.node_tree;nt.nodes.clear()
    position=create(nt,"ShaderNodeNewGeometry").outputs["Position"]
    u=create(nt,"ShaderNodeUVMap");u.uv_map="R16_metre"
    uv=vector(nt,"SCALE",u.outputs[0],1./size)
    col=texture(nt,kind,"diff",uv);fine=texture(nt,kind,"nor_gl",uv);rgh=texture(nt,kind,"rough",uv)
    grain=create(nt,"ShaderNodeRGBToBW");assign(nt,grain.inputs[0],col)
    module=create(nt,"ShaderNodeAttribute");module.attribute_name="r16_layer_tone"
    factor=mathnode(nt,"MULTIPLY_ADD",module.outputs["Fac"],.57,.18)
    tint=mix(nt,factor,(*lo,1.),(*hi,1.))
    coarse=noise(nt,position,.43,3.4)
    streak=mathnode(nt,"MULTIPLY_ADD",grain.outputs[0],.70,.82)
    highlight=mathnode(nt,"MULTIPLY_ADD",coarse,.32,.84)
    base=vector(nt,"SCALE",tint,mathnode(nt,"MULTIPLY",streak,highlight))
    normal=create(nt,"ShaderNodeNormalMap","米制细粒法线");normal.uv_map="R16_metre"
    normal.inputs["Strength"].default_value=.66 if kind=="service" else .37
    nt.links.new(fine,normal.inputs["Color"])
    bump=create(nt,"ShaderNodeBump","浅表结晶和毛面")
    bump.inputs["Distance"].default_value=.0017;bump.inputs["Strength"].default_value=.18
    detail=noise(nt,position,142.,2.4)
    assign(nt,bump.inputs["Height"],detail);nt.links.new(normal.outputs[0],bump.inputs["Normal"])
    surface=bsdf(nt,base,mathnode(nt,"MULTIPLY_ADD",rgh,.27,rough-.16),bump.outputs[0])
    end=create(nt,"ShaderNodeOutputMaterial");nt.links.new(surface.outputs[0],end.inputs[0])
    m["surface_model"]="world metres, packed albedo roughness OpenGL normal and local weather variation"
    m["kind"]=kind
    return m


def set_tone(obj):
    me=obj.data
    ids=attr_array(me,"r16_panel" if "r16_panel" in me.attributes else "r16_paving_unit")
    layer=me.attributes.get("r16_layer_tone") or me.attributes.new("r16_layer_tone","FLOAT","FACE")
    values=(np.sin((ids.astype(float)+.827)*78.233)*17541.4)%1.
    layer.data.foreach_set("value",np.asarray(values,dtype=np.float32))


def garden_shader():
    # Use the proven R15.2 blade/soil colour inputs. Only the signed lookup field
    # and its independent world bounds are new in R16.
    ng=bpy.data.node_groups["R15.2 · 草叶与土层的微表面"].copy()
    ng.name="R16 · 四栋短草根层"
    field=bpy.data.images.load(str(GARDEN/"短草根层与环境分区.png"),check_existing=False)
    field.name="R16 · 地被分区米制坐标";field.colorspace_settings.name="Non-Color";field.pack()
    def retarget(group):
        for node in list(group.nodes):
            if node.type=="TEX_IMAGE" and node.extension=="CLIP":
                node.image=field
                geo=create(group,"ShaderNodeNewGeometry")
                mapped=vector(group,"SUBTRACT",geo.outputs["Position"],(BOUNDS[0],BOUNDS[1],0.))
                coords=vector(group,"MULTIPLY",mapped,(1/(BOUNDS[2]-BOUNDS[0]),1/(BOUNDS[3]-BOUNDS[1]),0.))
                assign(group,node.inputs["Vector"],coords)
    retarget(ng)
    shared=bpy.data.node_groups["R15.2 · 草叶草底湿度与斑块"].copy();shared.name="R16 · 共用草叶与根层环境"
    retarget(shared)
    for n in ng.nodes:
        if n.type=="GROUP" and n.node_tree.name=="R15.2 · 草叶草底湿度与斑块":n.node_tree=shared
    return ng,shared


def site_material(ng,default):
    m=default.copy()
    m.name="R16 · 草地与石路承托"
    nt=m.node_tree
    terminal=next(n for n in nt.nodes if n.type=="OUTPUT_MATERIAL" and n.is_active_output)
    old=terminal.inputs["Surface"].links[0].from_socket
    grass=create(nt,"ShaderNodeGroup","与近景实体叶片同色域");grass.node_tree=ng
    combined=create(nt,"ShaderNodeMixShader")
    assign(nt,combined.inputs[0],grass.outputs[1]);assign(nt,combined.inputs[1],old);assign(nt,combined.inputs[2],grass.outputs[0])
    nt.links.new(combined.outputs[0],terminal.inputs["Surface"])
    return m


def surface_single(obj,mat):
    if not obj.data.materials:obj.data.materials.append(mat)
    for slot in obj.material_slots:
        slot.link="OBJECT"
        slot.material=mat


def fountain_water(spray):
    m=bpy.data.materials.new("R16 · 超泉"+("喷柱透射" if spray else "静水与细波"))
    m.use_nodes=True;m.diffuse_color=(.24,.48,.45,1)
    nt=m.node_tree;nt.nodes.clear()
    geo=create(nt,"ShaderNodeNewGeometry")
    small=noise(nt,geo.outputs["Position"],24. if spray else 5.8,3.2)
    bump=create(nt,"ShaderNodeBump");bump.inputs["Distance"].default_value=.007 if spray else .004
    bump.inputs["Strength"].default_value=.39 if spray else .27
    assign(nt,bump.inputs["Height"],small)
    base=(.848,.944,.997,1.) if spray else (.353,.713,.657,1.)
    water=bsdf(nt,base,.148 if spray else .074,bump.outputs[0])
    water.inputs["IOR"].default_value=1.333;water.inputs["Transmission Weight"].default_value=.56 if spray else .78
    water.inputs["Specular IOR Level"].default_value=.50
    end=create(nt,"ShaderNodeOutputMaterial");nt.links.new(water.outputs[0],end.inputs[0])
    m["assumption"]="R09 optical display, pool lining and jet operation inferred"
    return m


def metal(name,color,strength=.74):
    m=bpy.data.materials.new("R16 · "+name);m.use_nodes=True;m.diffuse_color=(*color,1.)
    n=m.node_tree.nodes.get("Principled BSDF")
    n.inputs["Base Color"].default_value=m.diffuse_color;n.inputs["Metallic"].default_value=strength
    n.inputs["Roughness"].default_value=.40
    return m


def apply(scene):
    family={k:paving_material(k) for k in SHADERS}
    ng,shared=garden_shader()
    base=site_material(ng,family["backing"])
    pool={"pool_structure":family["blue_tile"],"pool_coping_stone":family["coping"],"pool_lining_tile":family["blue_tile"],
          "fountain_metal":metal("超泉铜合金与暗色喷口",(.228,.191,.092)),
          "fountain_water":fountain_water(False),"fountain_jets":fountain_water(True)}
    changed=[]
    for o in scene.objects:
        if o.type!="MESH":continue
        cid=key(o)
        if cid in GROUND or cid.startswith("R16/BUILDING/000011/ENTRY/"):
            surface_single(o,base);mapped_uv(o);uv_map(o)
        elif cid.startswith("R16/ROAD/PAVING/"):
            mapped_uv(o);set_tone(o)
            for i,slot in enumerate(o.material_slots):
                slot.link="OBJECT";slot.material=family["granite" if i==0 else "edge"]
        elif cid.startswith("R16/ROAD/BED/"):
            surface_single(o,family["backing"]);mapped_uv(o)
        elif cid.startswith("R16/JOIN/011-"):
            surface_single(o,detail_stone("伍沾德堂暗勒脚",(.118,.083,.058),(.192,.133,.097),True))
        elif cid.startswith(("R16/WALK/","R16/JOIN/EAST-")):
            mapped_uv(o);set_tone(o)
            surface_single(o,family[o["role"]])
        elif cid.startswith("R16/FOUNTAIN/"):
            assigned=pool[o["r16_surface_finish"]]
            surface_single(o,assigned)
            if assigned.get("kind"):mapped_uv(o)
        else:continue
        changed.append({"component":cid,"slots":[s.material.name for s in o.material_slots]})
    return {"surfaces":changed,"macro_colour_group":shared.name,"material_classes":list(family)}


def review(scene):
    by={key(o):o for o in scene.objects if o.type=="MESH"}
    test={}
    for k,o in by.items():
        if k.startswith(("R16/WALK/","R16/ROAD/PAVING/","R16/JOIN/EAST-")) and k not in GROUND:
            assert o.data.uv_layers.get("R16_metre") and o.data.attributes.get("r16_layer_tone")
            mat=o.material_slots[0].material
            tex=[n.image for n in mat.node_tree.nodes if n.type=="TEX_IMAGE"]
            shader=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
            assert all(shader.inputs[k].is_linked for k in ("Base Color","Roughness","Normal"))
            assert len(tex)==3 and all(im.packed_file for im in tex)
            test[k]=[im.name for im in tex]
    assert len(test)==10
    for k in GROUND:
        obj=by[k]
        assert obj.material_slots[0].material.name.startswith("R16 · 草地与石路承托")
    return {"passed":True,"road_pbr_channels":test,"upper_surface_classes":len(GROUND)}
