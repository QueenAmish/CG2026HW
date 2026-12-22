"""Second photo comparison: resolve the east entrance, inherited paving and lamp operation."""
from project162 import *
import bpy,numpy as np,math
from earth162 import create,assign,rv,clamp,inv,times,plus,fade,noise,scalar,vector,mix,pos,scale,tint,tidy
import weather162,lamps162
def air(s):
    g=s.world.node_tree;b=next(n for n in g.nodes if n.type=='BACKGROUND')
    # Treat open-sky night luminance as a small modulation on the Guangzhou urban light dome.
    # The reference is a city campus: remove the visible Milky Way sampled from the rural HDRI.
    sky=b.inputs[0].links[0].from_socket;bound=weather162.flag(s,g,"城市夜空","1. if ph>1.5 else 0.")
    weight=weather162.flag(s,g,"阴天与傍晚的天空亮度","1.13+0.27*cloud if ph<.5 else 1.49")
    xyz=next(n for n in g.nodes if n.type=='TEX_COORD').outputs['Generated']
    sep=create(g,"ShaderNodeSeparateXYZ");assign(g,sep.inputs[0],xyz)
    air=mix(g,fade(g,sep.outputs[2],-.045,.65),(.111,.129,.188,1.),(.037,.062,.125,1.))
    air=scale(g,air,rv(g,noise(g,xyz,3.4,3.2),.35,.87))
    air=mix(g,fade(g,sep.outputs[2],-.23,.074),scale(g,air,.22),air)
    night=plus(g,1.,0.)
    city=vector(g,'ADD',air,scale(g,sky,.033))
    color=mix(g,bound,scale(g,sky,weight),city)
    assign(g,b.inputs['Color'],color)
    tidy(g);s.update_tag();s.frame_set(1)
    return {"clear_factor":1.13,"overcast_factor":1.4,"twilight_factor":1.49,
       "urban_night":"no direct disk, attenuated star field, skyglow with gentle clouds"}
def shade(b,t,spatial,matrix):
    c=b.inputs['Base Color'];raw=c.links[0].from_socket if c.is_linked else tuple(c.default_value)
    color=mix(t,spatial,raw,tint(t,raw,matrix))
    assign(t,c,color)
def photo_entry(s):
    by={key(o):o for o in s.objects}
    canopy=by["east-rain-portico"]
    slot=canopy.material_slots[0]
    dark=slot.material.copy();dark.name='R16.2 · 伍沾德堂东雨篷 · 铸字下渗痕'
    slot.link='OBJECT';slot.material=dark
    t=dark.node_tree
    b=next(q for q in t.nodes if q.type=='BSDF_PRINCIPLED')
    p=pos(t)
    # The measured drip edge in the mesh is at Z=12.193. Use the local E facade direction.
    delta=vector(t,'SUBTRACT',p,(95.98,464.81,0.))
    lateral=vector(t,'DOT_PRODUCT',delta,(.2196,.9756,0.))
    high=vector(t,'DOT_PRODUCT',delta,(0.,0.,1.))
    plane=vector(t,'DOT_PRODUCT',delta,(.9756,-.2196,0.))
    levels=fade(t,high,11.44,12.20)
    broad=noise(t,p,2.95,4.1);fine=noise(t,p,25.,2.7)
    stretched=vector(t,'MULTIPLY',delta,(1.61,1.62,.15))
    drip=noise(t,stretched,9.6,4.7)
    trace=fade(t,plus(t,drip,rv(t,broad,.22)),.538,.739)
    surface=fade(t,plus(t,rv(t,broad,.78),rv(t,fine,.36)),.43,.66)
    run=times(t,rv(t,trace,.51,.47),rv(t,levels,.76,.23))
    face=times(t,fade(t,plane,5.08,5.164),fade(t,high,11.46,11.52))
    local=times(t,face,clamp(t,plus(t,plus(t,rv(t,surface,.36,.12),rv(t,run,.87)),rv(t,trace,.22))))
    shade(b,t,local,(.414,.442,.428))
    c=b.inputs['Base Color']
    pale=times(t,face,times(t,levels,fade(t,plus(t,fine,rv(t,drip,.49)),.837,.931)))
    assign(t,c,mix(t,rv(t,pale,.67),c.links[0].from_socket,(.61,.604,.578,1)))
    # Geometric joints have already been remeasured; retain the source construction and letter mesh.
    tidy(t,280)
    glass=next(m.material for m in by['east-upper-glazing'].material_slots if m.material and 'wz_front_glass' in m.material.name)
    glazing=glass.copy();glazing.name="R162 · 东立面淡绿色镀膜玻璃"
    bind=0
    for o in s.objects:
        if not str(o.get("part_id","")).endswith('000011') or o.type!='MESH':continue
        for slot in o.material_slots:
            if slot.material==glass:
                slot.link='OBJECT';slot.material=glazing;bind+=1
    u=glazing.node_tree
    for n in list(u.nodes):
        if n.type=='BSDF_TRANSPARENT' and n.inputs[0].default_value[0]<.87:n.inputs[0].default_value=(.52,.748,.625,1.)
        if n.type in ('BSDF_GLOSSY','BSDF_ANISOTROPIC'):
            c=n.inputs['Color']
            if c.is_linked:assign(u,c,tint(u,c.links[0].from_socket,(.642,1.038,.825)))
            else:c.default_value=(.605,.895,.759,1.)
            n.inputs['Roughness'].default_value=.092
    # Gentle green return and a window-by-window difference, avoiding a synthetic white band.
    old=next(n for n in u.nodes if n.type=='MIX_SHADER' and n.inputs[1].is_linked and n.inputs[1].links[0].from_node.type=='BSDF_TRANSPARENT')
    fac=old.inputs[0];v=fac.links[0].from_socket
    assign(u,fac,clamp(u,plus(u,v,rv(u,noise(u,pos(u),.48,2.1),.058,.047))))
    tidy(u)
    return {'weathering':dark.name,'glass_bindings':bind,'source':"011_2026东口雨篷.jpg + 011_学院东面.png"}
def road_rhythm(s):
    # Grooves, worn edges and cohesive local aggregate on the long unbroken coping.
    o=next(o for o in s.objects if key(o)=="R10.GARDEN.shore.north.retaining_tread")
    me=o.data
    v=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get("co",v);v=v.reshape(-1,3)
    # The original swept ribbon has 145 cross-sections of 4 vertices, ordered by station.
    sea=np.asarray([tuple(o.matrix_world@x.co) for x in me.vertices])
    if len(sea)%4:raise ValueError(me.name)
    a=sea.reshape(-1,4,3);center=np.mean(a[:,:,:2],axis=1)
    station=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(center,axis=0),axis=1))]
    if max(np.ptp(a[:,:,:2],axis=1).max(1))>6.0 or station[-1]>150.:
        # Some revisions store four long strips instead of one array of sections.
        a=sea.reshape(4,-1,3).transpose(1,0,2);center=np.mean(a[:,:,:2],axis=1)
        station=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(center,axis=0),axis=1))]
    distance=np.min([((sea[:,0]-x)**2+(sea[:,1]-y)**2) for x,y in center],axis=0)
    assert 12<station[-1]<160 and math.sqrt(max(distance))<2.
    loc=np.empty(len(sea));deviation=np.empty(len(sea))
    for j,w in enumerate(sea):
        # Closest station on the local line without forcing the profile to one axis.
        p=center[:-1];e=center[1:]-p
        z=np.clip(np.sum((w[:2]-p)*e,1)/np.maximum(np.sum(e*e,1),1.e-7),0.,1.)
        vec=w[:2]-p-e*z[:,None];k=np.argmin(np.linalg.norm(vec,axis=1))
        loc[j]=station[k]*(1-z[k])+station[k+1]*z[k]
        deviation[j]=np.linalg.norm(vec[k])
    name="r162_walk_chainage";me.attributes.new(name,"FLOAT","POINT").data.foreach_set("value",loc.astype('f'))
    m=o.material_slots[0].material.copy();m.name='R162 · 曲岸步道 / 依弧长切缝';o.material_slots[0].link='OBJECT';o.material_slots[0].material=m
    t=m.node_tree;b=next((n for n in t.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not b:return {"skipped":m.name}
    attr=create(t,"ShaderNodeAttribute");attr.attribute_name=name
    chain=attr.outputs["Fac"];f=scalar(t,'FRACT',rv(t,chain,1/1.47,.029))
    seam=scalar(t,'MINIMUM',f,inv(t,f))
    cut=inv(t,fade(t,seam,.00073,.0027));dust=inv(t,fade(t,seam,.00093,.023))
    wear=plus(t,rv(t,cut,.69),times(t,dust,noise(t,pos(t),55.,3.)))
    patch=rv(t,noise(t,pos(t),1.238,2.68),.45,.04)
    shade(b,t,clamp(t,plus(t,wear,patch)),(.312,.344,.370))
    height=create(t,'ShaderNodeBump','水洗石伸缩缝');height.inputs['Distance'].default_value=.003
    height.inputs['Strength'].default_value=.61
    assign(t,height.inputs['Height'],inv(t,cut));normal=b.inputs['Normal']
    if normal.is_linked:assign(t,height.inputs['Normal'],normal.links[0].from_socket)
    assign(t,normal,height.outputs[0]);tidy(t)
    return {"chain":float(station[-1]),"sections":len(a),"gaps":"recessed worn contraction joints, inferred"}
def execute(s):
    out={"lamps":lamps162.place(s),"weather":air(s),"east":photo_entry(s),"shore":road_rhythm(s)}
    for phase in [0,1,2,0]:
        weather162.set_state(s,phase)
        watts={key(o):o.data.energy for o in s.objects if o.type=='LIGHT' and key(o).startswith(lamps162.A)}
        out.setdefault("wattage",{})[str(phase)]={"on":sum(q>.001 for q in watts.values()),"sum":sum(watts.values())}
    print("third",out["wattage"],out["east"],out["shore"],flush=True)
    return out
