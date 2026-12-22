"""Metre-scale turf PBR, capillary-gravity ripples and the daylight environment."""
import math
import numpy as np
import bpy

from site152 import ASSETS, DATA, EXTENT, SOURCE

PALETTE="R13 · 草叶与草底共用的色场"


def create(tree,kind,label=""):
    node=tree.nodes.new(kind)
    if label: node.label=label
    return node


def assign(tree,socket,value):
    if isinstance(value,bpy.types.NodeSocket):
        tree.links.new(value,socket)
    else:
        socket.default_value=value


def mathnode(tree,op,a,b=None,c=None):
    node=create(tree,"ShaderNodeMath")
    node.operation=op
    for socket,value in zip(node.inputs,(a,b,c)):
        if value is not None: assign(tree,socket,value)
    return node.outputs[0]


def vector(tree,op,a,b=None):
    node=create(tree,"ShaderNodeVectorMath")
    node.operation=op
    assign(tree,node.inputs[0],a)
    if b is not None:
        assign(tree,node.inputs["Scale"] if op=="SCALE" else node.inputs[1],b)
    return node.outputs["Value" if op in ("DOT_PRODUCT","DISTANCE","LENGTH") else "Vector"]


def mix(tree,fac,a,b,mode="MIX"):
    m=create(tree,"ShaderNodeMixRGB")
    m.blend_type=mode
    for i,v in enumerate((fac,a,b)):
        assign(tree,m.inputs[i],v)
    return m.outputs["Color"]


def noise(tree,p,scale,detail=3):
    n=create(tree,"ShaderNodeTexNoise")
    assign(tree,n.inputs["Vector"],p)
    n.inputs["Scale"].default_value=scale
    n.inputs["Detail"].default_value=detail
    n.inputs["Roughness"].default_value=.64
    return n.outputs["Fac"]


def img(tree,path,p,space="sRGB"):
    image=bpy.data.images.load(str(path),check_existing=True)
    image.colorspace_settings.name=space
    if not image.packed_file: image.pack()
    node=create(tree,"ShaderNodeTexImage",path.stem)
    node.image=image
    assign(tree,node.inputs["Vector"],p)
    return node


def bsdf(tree,color,rough,normal=None):
    node=create(tree,"ShaderNodeBsdfPrincipled")
    for name,value in (("Base Color",color),("Roughness",rough),("Normal",normal)):
        if value is not None: assign(tree,node.inputs[name],value)
    node.inputs["Specular IOR Level"].default_value=.29
    return node


def detail_stone(label,low,high,grit):
    mat=bpy.data.materials.new("R15.2 · "+label)
    mat.diffuse_color=(*low,1)
    mat.use_nodes=True
    tree=mat.node_tree
    tree.nodes.clear()
    geo=create(tree,"ShaderNodeNewGeometry")
    q=geo.outputs["Position"]
    granules=noise(tree,q,36 if grit else 63,3)
    local=noise(tree,q,2.6,3)
    color=mix(tree,mathnode(tree,"MULTIPLY_ADD",local,.48,.25),mix(tree,granules,(*low,1),(*high,1)),(*low,1))
    bump=create(tree,"ShaderNodeBump")
    assign(tree,bump.inputs["Height"],granules)
    bump.inputs["Distance"].default_value=.0042
    bump.inputs["Strength"].default_value=.29
    shader=bsdf(tree,color,.72 if grit else .56,bump.outputs[0])
    out=create(tree,"ShaderNodeOutputMaterial")
    tree.links.new(shader.outputs[0],out.inputs["Surface"])
    return mat


def wet_stone(material):
    tree=material.node_tree
    surface=next(n for n in tree.nodes if n.type=="BSDF_PRINCIPLED")
    p=create(tree,"ShaderNodeNewGeometry").outputs["Position"]
    axes=create(tree,"ShaderNodeSeparateXYZ");tree.links.new(p,axes.inputs[0])
    # A narrow capillary stain rises unevenly above the display pool level.
    from site152 import DISPLAY_Z
    trace=mathnode(tree,"MULTIPLY_ADD",noise(tree,p,3.0,2.6),.064,DISPLAY_Z+.053)
    h=mathnode(tree,"SUBTRACT",trace,axes.outputs[2])
    damp=mathnode(tree,"MINIMUM",1.,mathnode(tree,"MAXIMUM",0.,mathnode(tree,"MULTIPLY_ADD",h,18.,.52)))
    base=surface.inputs["Base Color"].links[0].from_socket
    changed=mix(tree,damp,base,vector(tree,"MULTIPLY",base,(.49,.58,.44)))
    tree.links.new(changed,surface.inputs["Base Color"])
    tree.links.new(mathnode(tree,"MULTIPLY_ADD",damp,-.25,.63),surface.inputs["Roughness"])
    material["display_wet_line"]="water level plus 5–12 cm with small, spatially coherent variation"
    return material


def phase_driver(node,scene):
    f=node.outputs[0].driver_add("default_value").driver
    v=f.variables.new()
    v.name="stage"
    v.targets[0].id_type="SCENE";v.targets[0].id=scene
    v.targets[0].data_path='["照明 · 00 时段"]'
    f.expression="1.0 if stage < 0.5 else 0.0"


def daylight(scene):
    # Use the HDRI as sky, reflection and sky fill, with its solar peak limited
    # because the scene already has a separately calibrated directional sun.
    scene.world=scene.world.copy()
    tree=scene.world.node_tree
    out=next(n for n in tree.nodes if n.type=="OUTPUT_WORLD" and n.is_active_output)
    original=out.inputs["Surface"].links[0].from_socket
    path=ASSETS/"partly_cloudy_4k.hdr"
    image=bpy.data.images.load(str(path),check_existing=True)
    image.pack()
    env=create(tree,"ShaderNodeTexEnvironment","CC0 午间积云天空及倒影")
    env.image=image
    uv=create(tree,"ShaderNodeTexCoord")
    rot=create(tree,"ShaderNodeVectorRotate")
    rot.rotation_type="Z_AXIS"
    # Keep the blue and cumulus portion across the NNE view; no location image is projected.
    rot.inputs["Angle"].default_value=math.radians(112.)
    assign(tree,rot.inputs["Vector"],uv.outputs["Generated"])
    tree.links.new(rot.outputs[0],env.inputs["Vector"])
    clipped=vector(tree,"MINIMUM",env.outputs["Color"],(7.,7.,7.))
    zenith=create(tree,"ShaderNodeSeparateXYZ")
    tree.links.new(uv.outputs["Generated"],zenith.inputs[0])
    altitude=mathnode(tree,"ABSOLUTE",zenith.outputs[2])
    haze=mathnode(tree,"MAXIMUM",0.,mathnode(tree,"MULTIPLY_ADD",altitude,-2.12,1.))
    # Broad, bright low-elevation sky is shared by incident, reflected and camera rays.
    radiance=vector(tree,"SCALE",clipped,mathnode(tree,"MULTIPLY_ADD",haze,1.45,1.))
    daylight_node=create(tree,"ShaderNodeBackground","日间天空与水面共用环境")
    assign(tree,daylight_node.inputs["Color"],radiance)
    daylight_node.inputs["Strength"].default_value=1.92
    stage=create(tree,"ShaderNodeValue","沿用昼夜开关")
    phase_driver(stage,scene)
    pick=create(tree,"ShaderNodeMixShader")
    assign(tree,pick.inputs[0],stage.outputs[0])
    assign(tree,pick.inputs[1],original)
    assign(tree,pick.inputs[2],daylight_node.outputs[0])
    tree.links.new(pick.outputs[0],out.inputs["Surface"])
    scene.world["r152_sky_source"]="Poly Haven Kloofendal 48d Partly Cloudy Pure Sky / CC0"
    sun=next(o for o in scene.objects if o.type=="LIGHT" and o.data.type=="SUN" and not o.hide_render)
    sun.data=sun.data.copy()
    if sun.data.animation_data:
        fc=next((c for c in sun.data.animation_data.drivers if c.data_path=="energy"),None)
        if fc:
            var=fc.driver.variables.new();var.name="r152day";var.targets[0].id_type="SCENE";var.targets[0].id=scene
            var.targets[0].data_path='["照明 · 00 时段"]'
            fc.driver.expression="("+fc.driver.expression+") * (1.55 if r152day < 0.5 else 1.0)"
    else:
        sun.data.energy*=1.55
    scene.frame_set(scene.frame_current)


def water_material():
    m=bpy.data.materials.new("R15.2 · 北湖淡水与浅绿透射")
    m.use_nodes=True
    m.diffuse_color=(.061,.144,.093,1)
    tree=m.node_tree
    tree.nodes.clear()
    geom=create(tree,"ShaderNodeNewGeometry")
    p=geom.outputs["Position"]
    t=create(tree,"ShaderNodeValue","风浪演进时间（秒）")
    t.outputs[0].driver_add("default_value").driver.expression="frame/24.0"
    gust=noise(tree,p,.17,2)
    gustp=noise(tree,p,.48,2.4)
    total=None
    rng=np.random.default_rng(51271)
    # Random-phase narrow wind lobes and crosswind capillaries. Metre-scale height functions.
    for i,(length,amplitude) in enumerate([(1.18,.00155),(.77,.00112),(.48,.00128),(.335,.00107),
              (.253,.00093),(.194,.00077),(.158,.00051),(.121,.00045),(.095,.00034),
              (.074,.00027),(.058,.00020),(.047,.00017),(.037,.00011),(.029,.000075)]):
        angle=rng.uniform(-1.23,1.40)+(1.8 if i%3==1 else .2)
        k=math.tau/length
        projected=vector(tree,"DOT_PRODUCT",p,(k*math.cos(angle),k*math.sin(angle),0.))
        freq=math.sqrt((9.80665*k+7.28e-5*k**3)*math.tanh(k*1.42))
        advance=mathnode(tree,"MULTIPLY_ADD",t.outputs[0],-freq,float(rng.uniform(0,math.tau)))
        phase=mathnode(tree,"ADD",projected,mathnode(tree,"MULTIPLY_ADD",gustp,1.8+i*.085,advance))
        wave=mathnode(tree,"MULTIPLY",mathnode(tree,"SINE",phase),amplitude)
        total=wave if total is None else mathnode(tree,"ADD",total,wave)
    relief=mathnode(tree,"MULTIPLY",total,mathnode(tree,"MULTIPLY_ADD",gust,.98,.43))
    bump=create(tree,"ShaderNodeBump","短风波与毛细波的表面斜率")
    bump.inputs["Distance"].default_value=1.
    bump.inputs["Strength"].default_value=.42
    assign(tree,bump.inputs["Height"],relief)
    shader=bsdf(tree,(.91,.97,.90,1),mathnode(tree,"MULTIPLY_ADD",gust,.031,.021),bump.outputs["Normal"])
    shader.inputs["IOR"].default_value=1.333
    shader.inputs["Transmission Weight"].default_value=.99
    shader.inputs["Specular IOR Level"].default_value=.50
    material_output=create(tree,"ShaderNodeOutputMaterial")
    tree.links.new(shader.outputs[0],material_output.inputs["Surface"])
    medium=create(tree,"ShaderNodeVolumeCoefficients","淡水吸收与散射系数（每米，显示估计）")
    for key,coefficients in (("Absorption Coefficients",(.1824,.1088,.192)),
                             ("Scatter Coefficients",(.05145,.06825,.04095))):
        socket=medium.inputs[key]
        socket.default_value=(*coefficients,1.) if len(socket.default_value)==4 else coefficients
    medium.inputs["Anisotropy"].default_value=.15
    tree.links.new(medium.outputs[0],material_output.inputs["Volume"])
    m["water_model"]="finite-depth capillary-gravity dispersion / 14 directions and phases"
    return m


def habitat_colour():
    name="R15.2 · 草叶草底湿度与斑块"
    old=bpy.data.node_groups.get(name)
    if old: return old
    nt=bpy.data.node_groups.new(name,"ShaderNodeTree")
    nt.interface.new_socket(name="原色",in_out="INPUT",socket_type="NodeSocketColor")
    nt.interface.new_socket(name="局部色",in_out="OUTPUT",socket_type="NodeSocketColor")
    inp=create(nt,"NodeGroupInput");out=create(nt,"NodeGroupOutput")
    p=create(nt,"ShaderNodeNewGeometry").outputs["Position"]
    uv=vector(nt,"MULTIPLY",vector(nt,"SUBTRACT",p,(EXTENT[0],EXTENT[1],0)),
              (1./(EXTENT[2]-EXTENT[0]),1./(EXTENT[3]-EXTENT[1]),0.))
    image=img(nt,DATA/"短草根层与环境分区.png",uv,"Non-Color");image.extension="CLIP"
    zones=create(nt,"ShaderNodeSeparateColor");assign(nt,zones.inputs[0],image.outputs[0])
    patch=noise(nt,p,1.68,3.1)
    weather=mathnode(nt,"ADD",mathnode(nt,"MULTIPLY_ADD",patch,1.58,-.26),
                     mathnode(nt,"MULTIPLY",zones.outputs[1],-.24))
    greens=mix(nt,weather,(1.14,1.05,.77,1.),(.81,1.15,1.05,1.))
    moist=mix(nt,zones.outputs[2],greens,(.87,1.15,.91,1.))
    result=vector(nt,"MULTIPLY",inp.outputs[0],moist)
    nt.links.new(result,out.inputs[0])
    return nt


def grass_leaf_set():
    common=habitat_colour()
    mats=[]
    for name in ("日晒草叶","背阴草叶","陈叶与茎鞘"):
        mat=bpy.data.materials["R13 · "+name].copy()
        mat.name="R15.2 · "+name
        nt=mat.node_tree
        bs=next(n for n in nt.nodes if n.type=="BSDF_PRINCIPLED")
        colour=bs.inputs["Base Color"].links[0].from_socket
        shared=create(nt,"ShaderNodeGroup","草底和叶片使用同一色差");shared.node_tree=common
        nt.links.new(colour,shared.inputs[0]);nt.links.new(shared.outputs[0],bs.inputs["Base Color"])
        trans=next((n for n in nt.nodes if n.type=="BSDF_TRANSLUCENT"),None)
        if trans: nt.links.new(shared.outputs[0],trans.inputs["Color"])
        mats.append(mat)
    return mats


def sunlit_leaf(material,transmit):
    """Preserve the solid visible shape and filter some direct light through thin leaf tissue."""
    if material.get("r152_thin_leaf"):
        return material
    nt=material.node_tree
    output=next(n for n in nt.nodes if n.type=="OUTPUT_MATERIAL" and n.is_active_output)
    saved=output.inputs["Surface"].links[0].from_socket
    shadow=create(nt,"ShaderNodeLightPath").outputs["Is Shadow Ray"]
    transparent=create(nt,"ShaderNodeBsdfTransparent","薄叶透过的绿黄光")
    transparent.inputs["Color"].default_value=(.84,.93,.73,1.)
    pair=create(nt,"ShaderNodeMixShader")
    nt.links.new(mathnode(nt,"MULTIPLY",shadow,transmit),pair.inputs[0])
    nt.links.new(saved,pair.inputs[1]);nt.links.new(transparent.outputs[0],pair.inputs[2])
    nt.links.new(pair.outputs[0],output.inputs["Surface"])
    material["r152_thin_leaf"]=transmit
    return material


def turf_group():
    nt=bpy.data.node_groups.new("R15.2 · 草叶与土层的微表面","ShaderNodeTree")
    nt.interface.new_socket(name="表面",in_out="OUTPUT",socket_type="NodeSocketShader")
    nt.interface.new_socket(name="覆盖",in_out="OUTPUT",socket_type="NodeSocketFloat")
    geo=create(nt,"ShaderNodeNewGeometry")
    p=geo.outputs["Position"]
    map_uv=vector(nt,"MULTIPLY",vector(nt,"SUBTRACT",p,(EXTENT[0],EXTENT[1],0)),
                  (1./(EXTENT[2]-EXTENT[0]),1./(EXTENT[3]-EXTENT[1]),0))
    habitat=img(nt,DATA/"短草根层与环境分区.png",map_uv,"Non-Color")
    habitat.extension="CLIP"
    channels=create(nt,"ShaderNodeSeparateColor")
    nt.links.new(habitat.outputs[0],channels.inputs[0])
    covered,shade,shore=channels.outputs[0],channels.outputs[1],channels.outputs[2]
    coords=create(nt,"ShaderNodeUVMap");coords.uv_map="R152_米制草地"
    uv=coords.outputs[0]
    offset=vector(nt,"ADD",vector(nt,"MULTIPLY",uv,(.78,.78,0)),(.27,.19,0))
    rot=create(nt,"ShaderNodeVectorRotate");rot.rotation_type="Z_AXIS"
    assign(nt,rot.inputs["Vector"],offset);rot.inputs["Angle"].default_value=.887
    variation=noise(nt,p,.71,3.2)
    primary=img(nt,ASSETS/"grass_Color.jpg",uv).outputs[0]
    secondary=img(nt,ASSETS/"grass_Color.jpg",rot.outputs[0]).outputs[0]
    albedo=mix(nt,mathnode(nt,"MULTIPLY_ADD",variation,.7,.13),primary,secondary)
    micro=img(nt,ASSETS/"grass_NormalGL.jpg",uv,"Non-Color")
    normal=create(nt,"ShaderNodeNormalMap","草叶中脊及土缝")
    normal.uv_map="R152_米制草地"
    normal.inputs["Strength"].default_value=.47
    nt.links.new(micro.outputs[0],normal.inputs["Color"])
    rough=img(nt,ASSETS/"grass_Roughness.jpg",uv,"Non-Color").outputs[0]
    field=create(nt,"ShaderNodeGroup","R13 季相与草底控制")
    field.node_tree=bpy.data.node_groups[PALETTE]
    # Scan-independent macro tint multiplied by relative fine-scale albedo luminance.
    gray=create(nt,"ShaderNodeRGBToBW");nt.links.new(albedo,gray.inputs[0])
    grain=mathnode(nt,"MULTIPLY_ADD",gray.outputs[0],6.2,.31)
    hue=mix(nt,shade,field.outputs[2],field.outputs[3])
    turf=vector(nt,"SCALE",hue,grain)
    natural=mix(nt,.27,turf,vector(nt,"SCALE",albedo,1.55))
    variation=create(nt,"ShaderNodeGroup","和实体草叶共用的水分与斑块色差")
    variation.node_tree=habitat_colour()
    assign(nt,variation.inputs[0],natural)
    shader=bsdf(nt,variation.outputs[0],mathnode(nt,"MULTIPLY_ADD",rough,.36,.57),normal.outputs[0])
    shader.inputs["Sheen Weight"].default_value=.065
    end=create(nt,"NodeGroupOutput")
    nt.links.new(shader.outputs[0],end.inputs[0])
    nt.links.new(covered,end.inputs[1])
    return nt


def uv_map(o):
    m=o.data
    uv=m.uv_layers.get("R152_米制草地") or m.uv_layers.new(name="R152_米制草地")
    p=np.zeros(3*len(m.vertices),np.float32);m.vertices.foreach_get("co",p)
    transform=np.asarray(o.matrix_world)
    xy=p.reshape(-1,3)@transform[:2,:3].T+transform[:2,3]
    idx=np.empty(len(m.loops),np.int32);m.loops.foreach_get("vertex_index",idx)
    uv.data.foreach_set("uv",np.ascontiguousarray(xy[idx]/1.4,dtype=np.float32).ravel())


def merge_matte_layers(tree,old_surface):
    """Compile adjacent opaque matte regions as parameter blends on one BSDF."""
    if old_surface.node.type!="MIX_SHADER":
        return old_surface
    channels=("Base Color","Roughness","Specular IOR Level","Normal")
    normal=create(tree,"ShaderNodeNewGeometry").outputs["Normal"]
    def input_value(socket,key):
        if socket.is_linked:
            return socket.links[0].from_socket
        if key=="Normal":
            return normal
        value=socket.default_value
        return tuple(value) if key=="Base Color" else float(value)
    def visit(wire):
        src=wire.node
        if src.type=="BSDF_PRINCIPLED":
            for key in ("Metallic","Transmission Weight","Coat Weight","Subsurface Weight","Sheen Weight"):
                sock=src.inputs[key]
                if sock.is_linked or sock.default_value>0:
                    return None
            return {key:input_value(src.inputs[key],key) for key in channels}
        if src.type!="MIX_SHADER" or not src.inputs[1].is_linked or not src.inputs[2].is_linked:
            return None
        left=visit(src.inputs[1].links[0].from_socket)
        right=visit(src.inputs[2].links[0].from_socket)
        if left is None or right is None:
            return None
        fac=input_value(src.inputs[0],"Roughness")
        combined={}
        for key in channels:
            if key in ("Roughness","Specular IOR Level"):
                delta=mathnode(tree,"SUBTRACT",right[key],left[key])
                combined[key]=mathnode(tree,"MULTIPLY_ADD",fac,delta,left[key])
            elif key=="Normal":
                node=create(tree,"ShaderNodeMix")
                node.data_type="VECTOR";node.factor_mode="UNIFORM";node.blend_type="MIX"
                sockets=[s for s in node.inputs if s.enabled and s.name in ("Factor","A","B")]
                for socket,value in zip(sockets,(fac,left[key],right[key])):
                    assign(tree,socket,value)
                combined[key]=vector(tree,"NORMALIZE",next(s for s in node.outputs if s.enabled))
            else:
                combined[key]=mix(tree,fac,left[key],right[key])
        return combined
    params=visit(old_surface)
    if params is None: return old_surface
    combined=create(tree,"ShaderNodeBsdfPrincipled","同一不透明表面的参数插值")
    for name,value in params.items(): assign(tree,combined.inputs[name],value)
    return combined.outputs["BSDF"]


def grass_materials(scene):
    group=turf_group()
    target_ids={"R15/CONTEXT/GROUND","R15/ROAD/NATIVE-GROUND","R15/NORTH/R07-PAVING-UNITS",
                "R15/NORTH/PLAZA-BEARING-DECK","SITE-graded-surface","local-frozen-land-display-contact-and-entry-transition",
                "R15/CITY/GROUND/city_ground","R15/CITY/GROUND/registered_context","R15/CITY/GROUND/withheld_planting",
                "R15/CITY/GROUND/edge_paving"}
    replacements={}
    updated=[]
    for o in scene.objects:
        if o.type!="MESH" or o.hide_render or o.get("component_id") not in target_ids:
            continue
        cid=o["component_id"]
        for i,slot in enumerate(o.material_slots):
            original=slot.material
            if not original or not original.name.startswith("R15.1"):
                continue
            if original.name not in replacements:
                dup=original.copy()
                dup.name="R15.2 · "+original.name.removeprefix("R15.1 · ")
                nt=dup.node_tree
                output=next(n for n in nt.nodes if n.type=="OUTPUT_MATERIAL" and n.is_active_output)
                old=output.inputs["Surface"].links[0].from_socket
                if cid in ("local-frozen-land-display-contact-and-entry-transition","R15/NORTH/PLAZA-BEARING-DECK","R15/NORTH/R07-PAVING-UNITS"):
                    old=merge_matte_layers(nt,old)
                plant=create(nt,"ShaderNodeGroup","现场草地范围与开放材质");plant.node_tree=group
                switch=create(nt,"ShaderNodeMixShader")
                nt.links.new(plant.outputs[1],switch.inputs[0])
                nt.links.new(old,switch.inputs[1])
                nt.links.new(plant.outputs[0],switch.inputs[2])
                nt.links.new(switch.outputs[0],output.inputs["Surface"])
                replacements[original.name]=dup
            slot.link="OBJECT";slot.material=replacements[original.name]
            updated.append([cid,i,slot.material.name])
        if any(row[0]==cid for row in updated):
            uv_map(o)
    return updated
