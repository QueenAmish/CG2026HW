"""Second look after the west-flare inspection. Work on unlinked botanical masters only."""
from project162 import *
import bpy,numpy as np,math
from earth162 import *
from lamina162 import NAME,UV
from capture162 import fields,attr
from hashlib import sha256
def fold(me):
    # UV scaffold verifies both skins and individual sections. Keep the petiole endpoints.
    a=me.attributes.get(UV)
    if not a or not len(a.data) or me.get('r162_fold'):return 0
    u=np.empty(len(a.data)*3,'f');a.data.foreach_get('vector',u);u=u.reshape(-1,3)
    start=np.flatnonzero((u[:,0]<-.99)&(u[:,1]==0.)&(u[:,2]>.99))
    start=start[start+29<len(u)]
    start=start[(u[start+4,0]==0)&(u[start+6,1]>.209)&(u[start+6,1]<.23)&(u[start+29,1]>.99)&(u[start+2,0]>.99)]
    if not len(start):return 0
    ix=start[:,None]+np.arange(30)
    assert len(np.unique(ix))==len(ix)*30
    xyz=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',xyz)
    xyz=xyz.reshape(-1,3)
    n=len(start);rng=np.random.default_rng(int(sha256(me.name.encode()).hexdigest()[:8],16))
    initial=xyz[ix].reshape(n,5,2,3,3)
    axis=initial[:,:,0,1]-initial[:,:,1,1]
    old=np.linalg.norm(axis,axis=-1,keepdims=True)
    N=axis/np.maximum(old,1.e-8)
    # Leaf edge thickness remains real. Within a leaflet both surfaces warp together.
    tip=initial[:,:,0,1]-initial[:,0:1,0,1];extent=np.linalg.norm(tip[:,-1,:],axis=1)
    mid=initial.mean(axis=2)
    midline=mid[:,:,1];blade=mid[:,:,2]-mid[:,:,0]
    W=np.linalg.norm(blade,axis=-1,keepdims=True)
    F=np.array([0.,.22,.54,.82,1.])[None,:,None]
    droop=extent[:,None,None]*rng.uniform(-.17,.066,(n,1,1))*F**2.2
    droop=np.maximum(droop,-.57*np.maximum(.0,midline[:,:,2:3]-midline[:,0:1,2:3])) if me.name.startswith('草间') else droop
    mid[:,:,:,2]+=droop
    # Asymmetric terminal growth, slight curl and local edge loss. No global placement noise.
    drift=blade[:,2:3]*rng.uniform(-.185,.21,(n,1,1))*F**1.41
    mid+=drift[:,:,None,:]
    spin=rng.uniform(-.32,.34,(n,1,1))
    for k,sign in [(0,-1.),(2,1.)]:
        roll=spin*sign*F+rng.uniform(-.10,.106,(n,5,1))
        wear=(rng.random((n,5,1))<.058)*rng.uniform(.08,.31,(n,5,1))
        mid[:,:,k]+=W*roll*N-blade*sign*wear*.39
    # Uniform skin distances caused a white rim in direct light. Use leaf-scale tissue.
    off=np.clip(old*rng.uniform(.18,.37,(n,1,1)),.000032,.00052)*.5
    half=off*N
    final=np.stack([mid+half[:,:,None,:],mid-half[:,:,None,:]],axis=2)
    xyz[ix]=final.reshape(-1,30,3)
    me.vertices.foreach_set('co',xyz.ravel());me.update()
    me['r162_fold']=n
    return int(n)
def pasture(s):
    # Six biological forms share a multiscale water / exposure mask; damp-edge blades grow in
    # interleaved patches, not a repeated row. Collapse the poorest patches toward stubble.
    a=np.load(DATA/"草地分组.npz")
    all={r['key']:r['token'] for r in read(WORK/'草簇索引.json')};q={}
    seed=np.random.default_rng(162039)
    for obj in fields(s):
        name=key(obj);tok=all[name]
        if tok=='p00':continue
        me=obj.data;N=len(me.vertices)
        xy=np.zeros(N*3,'f');me.vertices.foreach_get('co',xy)
        x,y,z=xy.reshape(-1,3).T
        press=a[tok+'_gap'];kind=a[tok+'_kind']
        wave=np.sin(x*1.834-y*1.74+.8*np.sin(y*5.54))*.39+np.cos(y*5.39+x*5.39)*.225+np.cos(x*12.87-y*5.746)*.32
        vary=wave*.24+seed.normal(0.,.046,N)
        g=attr(obj,'r162_growth')
        stress=np.clip((press*1.14+wave*.25-.56)*2.06,0.,.85)
        g=np.clip(g*(1+vary)*(1.-stress)*np.where(kind==3,.79,.95),.12,1.245)
        # Use a seeded change in yaw but stay inside the recorded subcell masks.
        if tok in ('p05','p06','p07','p08','p09','p10'):
            from mathutils import Euler
            v=attr(obj,"patch_rpy").reshape(-1,3)
            # A square cell cannot turn a free angle; round patches can.
            sel=(np.abs(v[:,0])+.1*np.abs(v[:,1]))<.04
            jitter=seed.uniform(-1.3,1.3,N)
            sel&=(np.abs(v[:,0])+np.abs(v[:,1])<.006)
            v[sel,2]+=jitter[sel]
            me.attributes['patch_rpy'].data.foreach_set("vector",v.astype('f').ravel())
        me.attributes['r162_growth'].data.foreach_set('value',np.ascontiguousarray(g,'f'));me.update()
        q[name]=dict(total=N,short=int((g<.42).sum()),average=float(g.mean()))
    return q
def apply(s):
    excluded={o.data.name for o in s.objects if o.type=='MESH'}
    folds={me.name:fold(me) for me in bpy.data.meshes if UV in me.attributes and me.name not in excluded}
    # Add three scales of mesophyll irregularity and genuine neighboring leaf variation.
    g=bpy.data.node_groups[NAME];end=next(n for n in g.nodes if n.type=='GROUP_OUTPUT')
    uv=create(g,"ShaderNodeAttribute","同片叶的生长方向");uv.attribute_name=UV
    q=create(g,'ShaderNodeSeparateXYZ');assign(g,q.inputs[0],uv.outputs["Vector"])
    a,b,ok=q.outputs[:3];u=scalar(g,'ABSOLUTE',a)
    pat=plus(g,rv(g,b,6.8),times(g,u,rv(g,u,.39,-1.44)))
    delta=scalar(g,'ABSOLUTE',scalar(g,'SINE',rv(g,pat,math.pi)))
    secondary=times(g,inv(g,fade(g,delta,.027,.199)),times(g,fade(g,u,.025,.095),inv(g,fade(g,u,.53,.86))))
    rib=times(g,ok,plus(g,inv(g,fade(g,u,.021,.081)),times(g,secondary,.60)))
    tex=pos(g);grain=noise(g,tex,96.,3.22);sub=noise(g,tex,16.8,2.1)
    pollen=times(g,fade(g,grain,.571,.68),fade(g,sub,.36,.67))
    umber=times(g,times(g,fade(g,u,.48,.95),pollen),ok)
    old=[x.links[0].from_socket for x in end.inputs if x.is_linked]
    diffuse=mix(g,rv(g,rib,.67),old[0],tint(g,old[0],(2.45,1.78,1.08)))
    tone=mix(g,rv(g,umber,.77),diffuse,(.183,.090,.016,1.))
    tone=tint(g,tone,(.956,.965,.934))
    assign(g,end.inputs[0],tone);assign(g,end.inputs[1],mix(g,.63,old[1],tint(g,tone,(1.33,1.36,.73))))
    assign(g,end.inputs[2],clamp(g,plus(g,old[2],rv(g,grain,.19,-.042))))
    bump=create(g,'ShaderNodeBump','叶面次脉、卷边和斑驳')
    bump.inputs["Distance"].default_value=.00022;bump.inputs['Strength'].default_value=.34
    assign(g,bump.inputs['Normal'],old[3]);assign(g,bump.inputs["Height"],rv(g,rib,.64))
    assign(g,end.inputs[3],bump.outputs[0])
    tidy(g)
    # Retain the biological shape, reduce the repeated straw cap on each identical grass cell.
    for m in bpy.data.materials:
        if 'r162_habit' not in m or not m.use_nodes:continue
        b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        b.inputs['Sheen Weight'].default_value=.003;b.inputs['Specular IOR Level'].default_value=.142
        t=m.node_tree;pin=b.inputs['Base Color'];orig=pin.links[0].from_socket
        band=ecology(t)
        fadeout=times(t,fade(t,noise(t,pos(t),3.8,2.8),.304,.633),.37)
        col=mix(t,fadeout,orig,tint(t,band[0],(.664,.791,.681)))
        assign(t,pin,col);tidy(t)
    field=pasture(s)
    print("geometry leaves reprofiled",sum(folds.values()),len(field),"grass banks",flush=True)
    return {"independent_curved_leaves":sum(folds.values()),"banks":len(folds),"grass":field}
