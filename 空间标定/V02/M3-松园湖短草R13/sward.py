"""Closed bent individual blades. A patch is an instancing boundary only, with no base faces."""
import bpy
import numpy as np
from math import pi,tau
from pathlib import Path
import sys
from mathutils import Vector
from settings import ROOT,load


def pitch(name,typ):
    leaf=bpy.data.materials.new(name)
    leaf.use_nodes=True
    nt=leaf.node_tree
    links=nt.links.new
    def node(key,title,x,y):
        o=nt.nodes.new(key);o.location=(x,y);o.label=title;return o
    shader=nt.nodes.get('Principled BSDF')
    shader.location=(250,80)
    shader.inputs['Roughness'].default_value=.65
    shader.inputs['Specular IOR Level'].default_value=.21
    shader.inputs['Sheen Weight'].default_value=.055
    colors=[
        [(0.,(.028,.048,.012)),(.235,(.066,.104,.021)),(.59,(.135,.224,.046)),(.86,(.238,.331,.079)),(1.,(.32,.339,.102))],
        [(0.,(.023,.037,.009)),(.235,(.039,.08,.019)),(.59,(.103,.187,.034)),(.86,(.169,.265,.050)),(1.,(.22,.29,.083))],
        [(0.,(.040,.032,.013)),(.235,(.103,.083,.027)),(.59,(.226,.179,.052)),(.86,(.32,.293,.116)),(1.,(.42,.379,.14))]
    ][typ]
    leaf.diffuse_color=(*colors[2][1],1.)
    tint=node("ShaderNodeAttribute","根、中脊与断尖 · 草叶染色",-850,250)
    tint.attribute_name="blade_colour"
    geo=node("ShaderNodeNewGeometry","世界坐标",-1050,-180)
    wind=node("ShaderNodeTexNoise","自然斑块 · 米制",-830,-135)
    wind.inputs["Scale"].default_value=1.27
    wind.inputs["Detail"].default_value=2.73
    wind.inputs["Roughness"].default_value=.65
    links(geo.outputs["Position"],wind.inputs[0])
    ramp=node("ShaderNodeValToRGB","新叶、成熟叶、老叶",-230,230)
    for i,(position,c) in enumerate(colors):
        a=ramp.color_ramp.elements[i] if i<2 else ramp.color_ramp.elements.new(position)
        a.position=position
        lift=1.28 if typ!=2 else 1.07
        a.color=(c[0]*lift*1.08,c[1]*lift,c[2]*lift*.89,1)
    offset=node("ShaderNodeMath","局部草色起伏",-570,-95)
    offset.operation="MULTIPLY_ADD"
    offset.inputs[1].default_value=.67;offset.inputs[2].default_value=-.335
    links(wind.outputs[0],offset.inputs[0])
    blend=node("ShaderNodeMath","单叶差异",-470,205)
    blend.operation="ADD"
    links(offset.outputs[0],blend.inputs[0]);links(tint.outputs['Fac'],blend.inputs[1])
    links(blend.outputs[0],ramp.inputs["Fac"])
    links(ramp.outputs[0],shader.inputs["Base Color"])
    back=node("ShaderNodeBsdfTranslucent","薄叶透射",242,-310)
    links(ramp.outputs[0],back.inputs["Color"])
    add=node("ShaderNodeMixShader","叶缘逆光",556,145)
    add.inputs[0].default_value=.33
    links(shader.outputs[0],add.inputs[1]);links(back.outputs[0],add.inputs[2])
    out=nt.nodes.get("Material Output");out.location=(794,130)
    links(add.outputs[0],out.inputs["Surface"])
    leaf["source_status"]="inferred · R13 local leaf tint and translucence"
    return leaf


def patch_mesh(title,side,n,style,seed,mats,mask=None):
    rng=np.random.default_rng(seed)
    # Independent root samples with a jittered low-discrepancy sequence. No radial rosettes.
    index=np.arange(n)
    uv=(index[:,None]*np.array([.7548776662,.5698402910])+rng.random(2))%1.
    uv=(uv+rng.normal(0,.35/np.sqrt(n),size=(n,2)))%1.
    root=(uv-.5)*side
    if mask is not None:
        places=np.array([[(j%3-1)*.025,(j//3-1)*.025] for j in range(9) if mask&(1<<j)])
        cells=np.repeat(places,5,axis=0)
        root=cells+rng.uniform(-.0095,.0095,(n,2))
    z0=rng.uniform(-.0021,.0003,n)
    swirl=rng.uniform(-.52,.52)
    lie=swirl+.55*np.sin(root[:,0]*21+root[:,1]*3)+.36*np.sin(root[:,1]*18)
    theta=lie+rng.normal(0,1.08,n)
    theta[rng.random(n)<.32]+=pi
    along=np.column_stack((np.cos(theta),np.sin(theta)))
    sideways=np.column_stack((-np.sin(theta),np.cos(theta)))
    dry=rng.random(n)<(.088,.131,.257)[style]
    spent=(rng.random(n)<.137)|dry
    basal=rng.random(n)<.37
    blade_h=np.clip(rng.normal((.039,.043,.035)[style],.0079,n),.021,.058)
    blade_h+=.0029*np.sin(uv[:,1]*24.+swirl+root[:,0]*23)
    blade_h*=np.where(spent,rng.uniform(.53,.89,n),1.)*np.where(basal,.67,1.)
    blade_w=np.clip(rng.normal(.00277,.00056,n),.00155,.00349)
    lean=rng.uniform(.014,.043,n)*(1.+style*.067)
    lean=np.where(spent|basal,np.minimum(.049,lean*1.43),lean)
    if mask is not None:
        blade_h*=.869
        lean*=.62
    torsion=rng.uniform(-.90,.90,n)
    bend=rng.normal(0,.0039,n)
    tip=np.where(rng.random(n)<.68,rng.uniform(.27,.68,n),rng.uniform(.018,.12,n))
    shade=np.clip(rng.normal(0,.136,n),-.25,.30)
    tone=np.empty((n,4,3),dtype='f')
    positions=np.empty((n,4,3,3),dtype='f')
    for j,u in enumerate((0.,.356,.745,1.)):
        center=root+along*(lean*(.42*u+.58*u*u))[:,None]+sideways*(bend*u*u)[:,None]
        center=np.clip(center,-side*.5-.012,side*.5+.012)
        if mask is not None:
            center=np.clip(center,cells-.012,cells+.012)
        z=z0+blade_h*(1.52*u-.52*u*u)+np.where(spent|basal,blade_h*1.25*u*(1.-u),0.)
        width=blade_w*.5*([.58,1.,.78,tip][j])
        angle=torsion*(u-.24)
        S=sideways*np.cos(angle)[:,None]+along*np.sin(angle)[:,None]
        for k,(v,rise) in enumerate([(-1.,0.),(1.,0.),(.0,.49)]):
            positions[:,j,k,:2]=center+S*(width*v)[:,None]-along*(width*rise)[:,None]
            positions[:,j,k,2]=z+width*(rise+v*angle*.52)
            tone[:,j,k]=np.clip([.151,.447,.66,.796][j]+shade+rise*.087,0,1)
    base=np.arange(n,dtype=np.int32)[:,None]*12
    pattern=[]
    for j in range(3):
        for k in range(3):
            a=j*3+k;b=j*3+(k+1)%3
            pattern.append((a,b,b+3,a+3))
    # Windings follow each blade rather than facing a camera.
    quads=(base[:,None,:]+np.array(pattern,dtype=np.int32)[None,:,:]).reshape(-1,4)
    caps=(base[:,None,:]+np.array([[2,1,0],[9,10,11]],dtype=np.int32)[None,:,:]).reshape(-1,3)
    group=np.where(dry,2,np.where((rng.random(n)<(.22,.78,.10)[style]),1,0))
    m=bpy.data.meshes.new(title)
    m.vertices.add(n*12);m.vertices.foreach_set('co',positions.ravel())
    corners=np.concatenate([quads.ravel(),caps.ravel()])
    starts=np.concatenate([np.arange(0,quads.size,4),quads.size+np.arange(0,caps.size,3)]).astype(np.int32)
    m.loops.add(len(corners));m.loops.foreach_set("vertex_index",corners)
    m.polygons.add(len(starts));m.polygons.foreach_set("loop_start",starts)
    for material in mats:m.materials.append(material)
    slots=np.r_[np.repeat(group,9),np.repeat(group,2)].astype(np.int32)
    m.polygons.foreach_set("material_index",slots)
    m.update(calc_edges=True)
    attr=m.attributes.new("blade_colour","FLOAT","POINT")
    attr.data.foreach_set("value",tone.ravel())
    m.update()
    if m.validate(verbose=False):raise ValueError("Invalid leaf mesh "+title)
    m["blades"]=n
    m["support_m"]=float(side)
    m["profile"]="triangular folded section with irregular oblique clipped ends"
    m["width_p05_mm"],m["width_p95_mm"]=map(float,np.quantile(blade_w*1000,[.05,.95]))
    return m


def field_nodes(collection,title):
    g=bpy.data.node_groups.new(title,'GeometryNodeTree')
    g.interface.new_socket(name="Geometry",in_out="INPUT",socket_type="NodeSocketGeometry")
    sock=g.interface.new_socket(name="视口微草半径（米）",in_out="INPUT",socket_type="NodeSocketFloat")
    sock.default_value=17.;sock.min_value=0.;sock.max_value=550.
    g.interface.new_socket(name="Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
    def add(id,x,y,name=""):
        n=g.nodes.new(id);n.location=(x,y);n.label=name;return n
    link=g.links.new
    main=add("NodeGroupInput",-1050,255)
    end=add("NodeGroupOutput",380,200)
    ins=add("GeometryNodeInstanceOnPoints",135,215,"根点分布围绕真实地表，保持实例")
    ins.inputs["Pick Instance"].default_value=True
    link(main.outputs[0],ins.inputs["Points"])
    group=add("GeometryNodeCollectionInfo",-230,50,"无底板的封闭草叶")
    group.inputs["Collection"].default_value=collection
    group.inputs["Separate Children"].default_value=True
    group.inputs["Reset Children"].default_value=True
    link(group.outputs[0],ins.inputs["Instance"])
    for k,dtype,target,y in [("patch_index","INT","Instance Index",-168),("patch_rpy","FLOAT_VECTOR","Rotation",-375),
                             ("patch_scale","FLOAT_VECTOR","Scale",-584)]:
        attr=add("GeometryNodeInputNamedAttribute",-458,y,k)
        attr.data_type=dtype;attr.inputs['Name'].default_value=k
        output=attr.outputs["Attribute"]
        if k=="patch_rpy":
            convert=add("FunctionNodeEulerToRotation",-141,y)
            link(output,convert.inputs[0]);output=convert.outputs[0]
        link(output,ins.inputs[target])
    # Only interactive viewport is culled. F12, exports evaluated for rendering and Cycles keep all patches.
    cam=add("GeometryNodeInputActiveCamera",-1210,610)
    obj=add("GeometryNodeObjectInfo",-985,650)
    link(cam.outputs[0],obj.inputs["Object"])
    position=add("GeometryNodeInputPosition",-878,435)
    distance=add("ShaderNodeVectorMath",-672,585);distance.operation='DISTANCE'
    link(obj.outputs["Location"],distance.inputs[0]);link(position.outputs[0],distance.inputs[1])
    less=add("ShaderNodeMath",-473,532);less.operation="LESS_THAN"
    link(distance.outputs["Value"],less.inputs[0]);link(main.outputs[1],less.inputs[1])
    isview=add("GeometryNodeIsViewport",-451,739)
    normal=add("FunctionNodeBooleanMath",-244,715);normal.operation="NOT"
    link(isview.outputs[0],normal.inputs[0])
    select=add("FunctionNodeBooleanMath",-48,490);select.operation="OR"
    link(normal.outputs[0],select.inputs[0]);link(less.outputs[0],select.inputs[1])
    link(select.outputs[0],ins.inputs["Selection"])
    link(ins.outputs[0],end.inputs[0])
    return g


def make_fields(scene,trial=False):
    cells=load(ROOT/'复核/覆盖统计.json')
    layout=np.load(ROOT/'复核/短草布局.npz')
    parent=bpy.data.collections.new("R13 · 贴地细叶、斜伏与自然枯尖")
    scene.collection.children.link(parent)
    mats=[pitch('R13 · '+name,i) for i,name in enumerate(("日晒草叶","背阴草叶","陈叶与茎鞘"))]
    summary=[]
    for i in range(5):
        k=f'l{i}' if i<4 else 'fringe'
        field=cells[k]
        library=bpy.data.collections.new(f"R13 · 细叶种源 {i+1}")
        for j,count in enumerate(field.get('per_style',[])):
            for v in range(field['variants']):
                name=f"R13 细叶 {i}-{j}-{v}"
                data=patch_mesh(name,field['size_m'],count,j,139007+i*23490+j*137+v,mats)
                obj=bpy.data.objects.new(name,data)
                obj["variant_number"]=j*field["variants"]+v
                library.objects.link(obj)
        if k=='fringe':
            field["size_m"]=.075
            for idx,mask in enumerate(layout["fringe_codes"]):
                name=f"R13 边草 {idx:03d}"
                count=int(mask).bit_count()*5
                data=patch_mesh(name,.075,count,0,776023+int(mask)*11,mats,int(mask))
                obj=bpy.data.objects.new(name,data)
                obj["variant_number"]=idx
                obj["cell_bits"]=int(mask)
                library.objects.link(obj)
        xyz=layout[k+'_xyz']
        area=np.ones(len(xyz),bool)
        if trial:
            x,y=xyz[:,0],xyz[:,1]
            area=((x>291)&(x<353)&(y>338)&(y<389))|((x>229)&(x<303)&(y>293)&(y<331))|((x>383)&(x<430)&(y<306))
        title="R13 · 石边与树盘短草" if i==4 else f"R13 · 细叶草皮 {int(field['size_m']*1000)} mm"
        mesh=bpy.data.meshes.new(title)
        mesh.vertices.add(int(area.sum()))
        mesh.vertices.foreach_set("co",np.ascontiguousarray(xyz[area]).ravel())
        for attribute,source in [("patch_index","index"),("patch_rpy","rotation"),("patch_scale","scale")]:
            dtype,channel=("INT","value") if source=="index" else ("FLOAT_VECTOR","vector")
            a=mesh.attributes.new(attribute,dtype,"POINT")
            a.data.foreach_set(channel,np.ascontiguousarray(layout[k+"_"+source][area]).ravel())
        mesh.update()
        o=bpy.data.objects.new(title,mesh);parent.objects.link(o)
        o["component_id"]="R13/TURF/"+k
        o["entity_id"]="R13-SWARD"
        o["geometry_revision"]="R13-COURT-TURF-01"
        o["status"]="inferred leaf shapes and spacing / photo_estimated ground cover"
        o["source_records"]="A1 A2 A3 A5 B1 B5 + R12 visible terrain"
        group=field_nodes(library,title)
        mod=o.modifiers.new("短草 · 视口跟随当前场景相机","NODES")
        mod.node_group=group
        dist=layout[k+"_index"][area]
        leaves=int(np.array([ob.data["blades"] for ob in library.objects])[dist].sum())
        summary.append({"id":o["component_id"],"instances":len(mesh.vertices),"prototypes":len(library.objects),"blades":leaves})
        print("PATCH",summary[-1],flush=True)
    return summary


def apply(scene,trial=False):
    retired=[]
    for obj in scene.objects:
        key=obj.get("component_id","")
        if obj.type!="MESH" or obj.hide_render:continue
        if key.startswith("R11.PLANTS.TURF.") or (key.startswith("R10.COVER.") and key.split(".")[-1] in {"lawn","road","shade"}) or key in {
                "R10.GARDEN.plants.alumni","R10.GARDEN.plants.songtao_west","R10.GARDEN.plants.pavilion_dry"}:
            retired.append(key)
            obj["R13_archived_for"]="R13-SWARD"
            obj.hide_render=True;obj.hide_viewport=True
    bpy.context.view_layer.update()
    return {"retained_hidden":retired,"swards":make_fields(scene,trial)}
