"""Vein coordinates on the real folded leaves; optically separate the upper and lower tissue."""
import bpy,numpy as np
from project162 import *
from earth162 import create,assign,plus,scalar,clamp,times,rv,inv,fade,scale,group,tidy,mix,tint,noise,pos
from math import pi
NAME="R162 · 叶脉 / 表皮与叶肉"
UV="leaf_sheet_162"
def register(me):
    if not me.polygons or "leaf_tone" not in me.attributes:return None
    count=len(me.vertices);f=np.empty(len(me.polygons),np.int32)
    me.polygons.foreach_get("loop_start",f)
    corners=np.empty(len(me.loops),np.int32);me.loops.foreach_get("vertex_index",corners)
    n=np.diff(np.r_[f,len(corners)])
    ix=np.minimum(np.arange(len(corners))+1,len(corners)-1)
    offsets=np.zeros((count,3),"f")
    # Leaf sets retain their original mesh and order. Match a complete topology signature.
    def patterns(shape,faces,vertex_count):
        m=np.flatnonzero((n==len(shape[0]))&(np.arange(len(f))<len(f)-faces+1))
        start=corners[f[m]]-shape[0][0]
        use=(start>=0)&(start+vertex_count<=count)
        for ix,seq in shape.items():
            start_i=f[m+ix]
            use&=n[m+ix]==len(seq)
            for k,j in enumerate(seq):
                use&=corners[np.minimum(start_i+k,len(corners)-1)]==start+j
        return np.unique(start[use])
    # 30 indexed vertices form five transverse sections with independent backs.
    a=patterns({0:[0,1,7,6],1:[3,9,10,4],2:[1,2,8,7],5:[2,5,11,8],
                18:[18,19,25,24],24:[3,4,1,0],27:[25,26,29,28]},28,30)
    # Evergreen lobes have a seven-point fan per side and a thin return.
    b=patterns({0:[6,0,1],1:[13,8,7],2:[7,8,1,0],15:[6,5,0],17:[12,7,0,5]},18,14)
    if not (len(a) or len(b)):return None
    if len(a):
        ids=a[:,None]+np.arange(30)
        offsets[ids,0]=np.tile([-1.,0.,1.],10)
        offsets[ids,1]=np.repeat([0,.22,.54,.82,1],6)
        offsets[ids,2]=1.
    if len(b):
        ids=b[:,None]+np.arange(14)
        offsets[ids,0]=np.tile([0.,-1.,-.78,0.,.78,1.,0.],2)
        offsets[ids,1]=np.tile([0.,.43,.76,1.,.76,.43,.43],2)
        offsets[ids,2]=1.
    attr=me.attributes.get(UV) or me.attributes.new(UV,'FLOAT_VECTOR','POINT')
    attr.data.foreach_set("vector",offsets.ravel())
    return {"broad":len(a),"fan":len(b),"vertices":int(np.count_nonzero(offsets[:,2]))}

def tissue():
    if bpy.data.node_groups.get(NAME):return bpy.data.node_groups[NAME]
    t=group(NAME,[("漫反射","NodeSocketColor"),("透射色","NodeSocketColor"),("粗糙度","NodeSocketFloat"),
                  ("微法线","NodeSocketVector"),("叶背透光","NodeSocketFloat")],
                   [("母色","NodeSocketColor"),("背面","NodeSocketFloat"),("干叶","NodeSocketFloat"),("细叶","NodeSocketFloat")])
    src=create(t,"NodeGroupInput");base,back,dry,linear=src.outputs[:4]
    dst=create(t,"NodeGroupOutput")
    attr=create(t,"ShaderNodeAttribute","按叶片网格折面展开");attr.attribute_name=UV
    s=create(t,"ShaderNodeSeparateXYZ");assign(t,s.inputs[0],attr.outputs["Vector"])
    u,v,enabled=s.outputs[:3]
    a=scalar(t,"ABSOLUTE",u)
    p=pos(t);tiny=noise(t,p,255.,2.5);leaf=noise(t,p,27.5,3.7)
    irr=noise(t,p,3.45,3.2)
    # Vascular ridges thin toward the tip. Curved subordinate ribs on either side
    # meet the primary rib instead of forming a repeated world-space stripe.
    x=plus(t,a,rv(t,tiny,.026,-.013))
    main=times(t,enabled,inv(t,fade(t,x,.011,.063)))
    bend=plus(t,rv(t,v,7.6),plus(t,rv(t,a,-1.69),rv(t,times(t,a,a),.75)))
    wave=scalar(t,"ABSOLUTE",scalar(t,"SINE",rv(t,bend,pi)))
    rib=times(t,enabled,times(t,inv(t,fade(t,wave,.016,.24)),times(t,fade(t,a,.028,.14),inv(t,fade(t,a,.65,.97)))))
    vein=plus(t,main,times(t,rib,rv(t,linear,-.26,.34)))
    rim=times(t,enabled,fade(t,a,.84,.999))
    tip=times(t,enabled,fade(t,v,.76,1.))
    hue_node=create(t,"ShaderNodeObjectInfo")
    factor=plus(t,rv(t,leaf,.65,-.22),plus(t,rv(t,irr,.52,-.15),rv(t,hue_node.outputs['Random'],.34,-.07)))
    natural=mix(t,factor,tint(t,base,(.72,.96,.79)),tint(t,base,(1.53,1.1,.67)))
    on_both=scale(t,natural,rv(t,tiny,.54,.84))
    desat=mix(t,rv(t,back,.29),on_both,tint(t,on_both,(1.18,1.13,1.08)))
    veins=mix(t,rv(t,vein,.44),desat,tint(t,on_both,(2.22,1.60,1.11)))
    freckle=times(t,fade(t,leaf,.65,.78),fade(t,tiny,.38,.59))
    brown=clamp(t,plus(t,rv(t,times(t,tip,fade(t,irr,.54,.75)),.60),
                   plus(t,rv(t,times(t,rim,freckle),.66),rv(t,freckle,.34))))
    face=mix(t,brown,veins,(.192,.082,.017,1))
    lit=tint(t,face,(1.29,1.34,.69))
    # Bright through the thinner tips, muted under a thick midrib or a spent leaf.
    trans=times(t,rv(t,dry,-.72,1.),clamp(t,plus(t,rv(t,back,.058,.235),
                   plus(t,rv(t,vein,-.115),plus(t,rv(t,rim,.084),rv(t,tip,.059))))))
    rough=clamp(t,plus(t,rv(t,back,.061,.56),plus(t,rv(t,dry,.12),plus(t,rv(t,leaf,.18,-.04),rv(t,tiny,.14,-.061)))))
    bump=create(t,"ShaderNodeBump","中脉、支脉和微小起伏")
    bump.inputs["Strength"].default_value=.36;bump.inputs["Distance"].default_value=.00046
    assign(t,bump.inputs["Height"],plus(t,rv(t,vein,.68),plus(t,rv(t,tiny,.092),rv(t,leaf,.24))))
    for sock,val in zip(dst.inputs,(face,lit,rough,bump.outputs[0],trans)):assign(t,sock,val)
    tidy(t,248);return t

def apply(scene, additions=None):
    records={};materials={};shared=tissue()
    for me in bpy.data.meshes:
        if additions is not None and me.name not in additions:continue
        if not me.users or "leaf_tone" not in me.attributes:continue
        if r:=register(me):records[me.name]=r
        for m in me.materials:
            if not m or not m.use_nodes:continue
            if any(n.type=="ATTRIBUTE" and n.attribute_name=="leaf_tone" for n in m.node_tree.nodes):
                materials[m.name]=m
    active=[]
    for name,m in materials.items():
        if m.get("r162_tissue"):continue
        t=m.node_tree;b=next((n for n in t.nodes if n.type=="BSDF_PRINCIPLED"),None)
        if not b:continue
        sock=b.inputs["Base Color"]
        old=sock.links[0].from_socket if sock.is_linked else tuple(sock.default_value)
        g=create(t,"ShaderNodeGroup","纹理随叶片弯曲，不用统一亮面");g.node_tree=shared
        g.location=(b.location.x-325,b.location.y-300)
        assign(t,g.inputs[0],old)
        g.inputs[1].default_value=float("abaxial" in name)
        g.inputs[2].default_value=float(any(k in name for k in ("枯","落叶","old","spent","dead")))
        g.inputs[3].default_value=float(any(k in name for k in ("羽","蕨","棕榈","线叶","sedge","gum","iron")))
        for i,k in ((0,"Base Color"),(2,"Roughness"),(3,"Normal")):assign(t,b.inputs[k],g.outputs[i])
        b.inputs["Coat Weight"].default_value=.003
        b.inputs["Specular IOR Level"].default_value=.185 if not g.inputs[1].default_value else .105
        b.inputs["IOR"].default_value=1.42
        for n in list(t.nodes):
            if n.type=="BSDF_TRANSLUCENT":
                assign(t,n.inputs["Color"],g.outputs[1]);assign(t,n.inputs["Normal"],g.outputs[3])
            if n.type=="MIX_SHADER" and n.inputs[2].is_linked and n.inputs[2].links[0].from_node.type=="BSDF_TRANSLUCENT":
                assign(t,n.inputs[0],g.outputs[4])
        m["r162_tissue"]=True;active.append(name)
    if additions is None:
        assert len(active)>25 and sum(r['broad'] for r in records.values())>500
    else:
        assert len(records)>0 and sum(r['broad'] for r in records.values())>0
    return {"textures":active,"prototype_meshes":records,"leaves":sum(r['broad']+r["fan"] for r in records.values())}
