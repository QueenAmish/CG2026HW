"""Connect soil, vegetation and the original maintenance masks without changing any approved geography."""
from project162 import *
import bpy,numpy as np,math
from materials152 import create,assign,mathnode,vector,mix,bsdf,noise
from capture162 import role
COMMON="R162 · 林荫土壤与草叶共用"
def scalar(t,op,a,b=None,c=None):return mathnode(t,op,a,b,c)
def clamp(t,x):return scalar(t,"MINIMUM",1.,scalar(t,"MAXIMUM",0.,x))
def rv(t,x,s,b=0.):return scalar(t,"MULTIPLY_ADD",x,s,b)
def times(t,a,b):return scalar(t,"MULTIPLY",a,b)
def plus(t,a,b):return scalar(t,"ADD",a,b)
def inv(t,a):return rv(t,a,-1.,1.)
def fade(t,x,a,b):
    n=create(t,"ShaderNodeMapRange")
    n.interpolation_type="SMOOTHSTEP";n.clamp=True
    for socket,v in zip(n.inputs,(x,a,b,0.,1.)):assign(t,socket,v)
    return n.outputs[0]
def group(name,outputs,inputs=()):
    t=bpy.data.node_groups.new(name,"ShaderNodeTree")
    for k,v in inputs:t.interface.new_socket(name=k,in_out='INPUT',socket_type=v)
    for k,v in outputs:t.interface.new_socket(name=k,in_out='OUTPUT',socket_type=v)
    return t
def tidy(t,span=275):
    # Topological layout for editable node trees. Drives retain original RNA names.
    nodes=list(t.nodes);ids={n:i for i,n in enumerate(nodes)};levels={}
    parents={n:[] for n in nodes}
    for e in t.links:parents[e.to_node].append(e.from_node)
    def depth(n):
        if n in levels:return levels[n]
        levels[n]=0;levels[n]=max([-1]+[depth(q) for q in parents[n]])+1
        return levels[n]
    columns={}
    for n in nodes:
        d=depth(n);h=columns.get(d,0)
        n.location=(d*span-1100,-h)
        columns[d]=h+(610 if n.type in ("BSDF_PRINCIPLED","VALTORGB") else 400 if n.type in ("TEX_IMAGE","TEX_NOISE","GROUP") else 230)
def load_image(p,colour):
    im=bpy.data.images.get("R162_"+p.name)
    if im is None:
        im=bpy.data.images.load(str(p),check_existing=False)
        im.name="R162_"+p.name
        im.colorspace_settings.name='sRGB' if colour else 'Non-Color'
        im.pack()
        im["sha256"]=digest(p)
    return im
def tex(t,p,uv,color=False,clip=False):
    im=load_image(p,color);v=create(t,"ShaderNodeTexImage",p.stem)
    v.image=im;v.extension="CLIP" if clip else "REPEAT"
    v.interpolation="Linear"
    assign(t,v.inputs["Vector"],uv)
    return v.outputs["Color"]
def rgb(t,col):
    n=create(t,"ShaderNodeSeparateColor");assign(t,n.inputs[0],col)
    return n.outputs[0],n.outputs[1],n.outputs[2]
def pos(t):return create(t,"ShaderNodeNewGeometry").outputs["Position"]
def tint(t,v,c):return vector(t,"MULTIPLY",v,c)
def scale(t,v,f):return vector(t,"SCALE",v,f)
def habitat():
    old=bpy.data.node_groups.get(COMMON)
    if old:return old
    t=group(COMMON,[("草叶色","NodeSocketColor"),("露土","NodeSocketFloat"),("湿度","NodeSocketFloat"),
        ("荫蔽","NodeSocketFloat"),("地被区域","NodeSocketFloat"),("草缘","NodeSocketFloat"),("短草生长","NodeSocketFloat")])
    dst=create(t,"NodeGroupOutput");p=pos(t)
    uv=vector(t,"MULTIPLY",vector(t,"SUBTRACT",p,(-64.,260.,0.)),(1./568,1./496,0.))
    # Refrain from moving hard occlusion edges. Only the habitat and patch fields get warped.
    n=create(t,"ShaderNodeTexNoise");n.inputs["Scale"].default_value=1.82;n.inputs["Detail"].default_value=4.
    assign(t,n.inputs["Vector"],p)
    uv2=vector(t,"ADD",uv,vector(t,"MULTIPLY",vector(t,"SUBTRACT",n.outputs["Color"],(.5,.5,.5)),(.00085,.00093,0)))
    shade,wet,expose=rgb(t,tex(t,DATA/"树荫水分与露土.png",uv2,False,True))
    edge,mask,field=rgb(t,tex(t,DATA/"通行压力与草缘.png",uv,False,True))
    clump=n.outputs["Fac"]
    micro=noise(t,p,11.5,2.8)
    lit=fade(t,plus(t,field,rv(t,clump,.34,-.17)),.25,.86)
    green=mix(t,lit,(.071,.143,.020,1),(.218,.250,.068,1))
    cool=mix(t,field,(.032,.081,.022,1),(.104,.174,.039,1))
    blade=mix(t,shade,green,cool)
    blade=mix(t,rv(t,wet,.62),blade,(.059,.144,.031,1))
    dry=clamp(t,plus(t,times(t,edge,rv(t,field,.46,.22)),rv(t,expose,.45)))
    blade=mix(t,dry,blade,(.236,.195,.079,1))
    blade=scale(t,blade,rv(t,clump,.52,.74))
    erosion=plus(t,plus(t,expose,rv(t,clump,.72,-.36)),rv(t,micro,.68,-.34))
    exposed=fade(t,erosion,.33,.79)
    wetness=clamp(t,plus(t,rv(t,shade,.37),rv(t,wet,.67)))
    growth=clamp(t,plus(t,rv(t,exposed,-.84,1.),rv(t,edge,-.27)))
    for value,sock in zip((blade,exposed,wetness,shade,mask,edge,growth),dst.inputs):
        assign(t,sock,value)
    tidy(t);return t
def ecology(t):
    n=create(t,"ShaderNodeGroup","土面与真实草叶共同读取");n.node_tree=habitat()
    return n.outputs
def soil():
    name="R162 · 红褐土、腐叶、苔与草底"
    if bpy.data.node_groups.get(name):return bpy.data.node_groups[name]
    g=group(name,[("表面","NodeSocketShader"),("新增遮罩","NodeSocketFloat")])
    p=pos(g);e=ecology(g);wet=e[2];shade=e[3]
    # Glints and reflectance are taken from actual scan roughness, normal and displacement data.
    samples=[]
    for j,(file,sz,turn) in enumerate([("brown_mud",1.24,.37),("brown_mud_leaves_01",1.82,-.78)]):
        uv=create(g,"ShaderNodeVectorRotate");uv.rotation_type='Z_AXIS'
        assign(g,uv.inputs[0],scale(g,p,1./sz));uv.inputs["Angle"].default_value=turn
        vals={k:tex(g,ROOT/"地表扫描"/(file+"_"+k+".jpg"),uv.outputs[0],k=="Diffuse") for k in ("Diffuse","nor_gl","Rough","Displacement","AO")}
        normal=create(g,"ShaderNodeNormalMap","实物土层法线 "+str(j+1))
        normal.space="WORLD";normal.inputs["Strength"].default_value=.53
        assign(g,normal.inputs["Color"],vals["nor_gl"])
        unrot=create(g,"ShaderNodeVectorRotate");unrot.rotation_type="Z_AXIS";unrot.inputs["Angle"].default_value=-turn
        assign(g,unrot.inputs[0],normal.outputs[0])
        samples.append((vals,unrot.outputs[0]))
    a,b=[v[0] for v in samples]
    pebble=noise(g,p,72.,3.)
    patch=noise(g,p,1.84,4.65)
    f=fade(g,plus(g,plus(g,patch,rv(g,shade,.29)),rv(g,e[5],-.16)),.37,.85)
    def ch(k):return mix(g,f,a[k],b[k])
    humus=mix(g,f,tint(g,a["Diffuse"],(1.39,.92,.72)),tint(g,b["Diffuse"],(.83,.87,.77)))
    humus=scale(g,humus,rv(g,ch("AO"),.4,.85))
    water_dark=rv(g,wet,-.32,1.08)
    clay=scale(g,humus,water_dark)
    uv=scale(g,p,.741)
    grass=tex(g,R152/"材质/grass_Color.jpg",uv,True)
    relief=tex(g,R152/"材质/grass_NormalGL.jpg",uv)
    fibre=rv(g,grass,3.75,.43)
    herb=scale(g,e[0],fibre)
    # Patches of moss stay low in the damp shaded transition around exposed mineral soil.
    pocket=times(g,wet,fade(g,noise(g,p,6.5,3.5),.40,.67))
    soil_tone=mix(g,rv(g,pocket,.50),clay,tint(g,herb,(.66,.77,.44)))
    blend=clamp(g,plus(g,rv(g,e[1],.81,.068),rv(g,e[5],.20)))
    final=mix(g,blend,scale(g,herb,rv(g,e[6],-.12,.99)),soil_tone)
    turfN=create(g,"ShaderNodeNormalMap");turfN.space="WORLD";turfN.inputs["Strength"].default_value=.45;assign(g,turfN.inputs["Color"],relief)
    wN=mix(g,f,samples[0][1],samples[1][1])
    midN=mix(g,blend,turfN.outputs[0],wN)
    normal=vector(g,"NORMALIZE",vector(g,"ADD",midN,create(g,"ShaderNodeNewGeometry").outputs["Normal"]))
    bump=create(g,"ShaderNodeBump","土粒、根茬和细砂")
    bump.inputs["Strength"].default_value=.45
    bump.inputs["Distance"].default_value=.009
    assign(g,bump.inputs["Height"],plus(g,times(g,ch("Displacement"),blend),rv(g,pebble,.16)))
    assign(g,bump.inputs["Normal"],normal)
    rough=clamp(g,plus(g,plus(g,rv(g,ch("Rough"),.32,.63),rv(g,wet,-.17)),rv(g,pebble,.062,-.031)))
    mat=bsdf(g,final,rough,bump.outputs[0]);mat.inputs["Specular IOR Level"].default_value=.21
    end=create(g,"NodeGroupOutput")
    assign(g,end.inputs[0],mat.outputs[0]);assign(g,end.inputs[1],e[4])
    tidy(g);return g

def apply(scene):
    g=soil();modifications=[]
    # The existing mix still owns its paths, thresholds and indoor exclusion. Only replace the ground subset.
    for name in ("R15.2 · 草叶与土层的微表面","R16 · 四栋短草根层"):
        ng=bpy.data.node_groups[name]
        end=next(n for n in ng.nodes if n.type=="GROUP_OUTPUT")
        node=create(ng,"ShaderNodeGroup",g.name);node.node_tree=g;node.location=(end.location.x-270,end.location.y+260)
        assign(ng,end.inputs[0],node.outputs[0])
        modifications.append(name)
    # The south sample originally used one simple base for its lawn slots.
    for mat in list(bpy.data.materials):
        if not mat.use_nodes or not mat.name.startswith(("松园 · 湖畔草坡","松园 · 林下落叶土")):continue
        nt=mat.node_tree
        end=next(v for v in nt.nodes if v.type=="OUTPUT_MATERIAL" and v.is_active_output)
        node=create(nt,"ShaderNodeGroup",g.name);node.node_tree=g
        assign(nt,end.inputs[0],node.outputs[0]);node.location=(end.location.x-280,end.location.y+140)
        modifications.append(mat.name)
    # The R16 grass/stone split may treat exposed roots as stone. Recover only the thin collar.
    for owner in scene.objects:
        if not owner.type=="MESH" or owner.hide_render:continue
        for slot in owner.material_slots:
            m=slot.material
            if m is None or not m.name.startswith("R16 · 草地与石路承托") or m.get("r162_collar"):continue
            t=m.node_tree
            node=next((n for n in t.nodes if n.type=="GROUP" and n.node_tree.name=="R16 · 四栋短草根层"),None)
            if node is None:continue
            w=node.outputs[1]
            destinations=[l.to_socket for l in w.links if l.to_node.type=="MIX_SHADER"]
            # Soft bare earth is physically present right down to the collar. Do not put it on pavers.
            geo=pos(t);uv=vector(t,"MULTIPLY",vector(t,"SUBTRACT",geo,(-50.,318.,0.)),(1./215.,1./199.,0.))
            collar,_,blocked=rgb(t,tex(t,R16/"西廊近景R16.1/参数/根冠与路侧保留域.png",uv,False,True))
            merged=scalar(t,"MAXIMUM",w,times(t,fade(t,collar,.015,.14),inv(t,blocked)))
            for dst in destinations:assign(t,dst,merged)
            m["r162_collar"]=True
    assert len(modifications)>=3
    return {"layered_ground":modifications,"materials":len(modifications),"packed_scans":len(read(DATA/"地表扫描来源.json"))}
