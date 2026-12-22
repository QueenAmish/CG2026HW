"""Metric bark reparameterization on the existing curved botanical skeletons, and root flares.
The original anchors, envelopes, crown geometry, trunk centerlines and source IDs remain in place."""
from project162 import *
import bpy,math,numpy as np,random
from math import cos,sin,tau,pi
from mathutils import Vector
from hashlib import sha256
from duff162 import sample,grounds
import project_r16
from living161 import Timber,bark_material,BARK,curve,horizontal,Z
FOCUS={"R10-T-EB-09","R10-T-AH-01","R10-T-AH-02","R151/LANDSCAPE/TREE/066",
       "R151/LANDSCAPE/TREE/026","R151/LANDSCAPE/TREE/027","R151/LANDSCAPE/TREE/046",
       "R151/LANDSCAPE/TREE/144","R151/LANDSCAPE/TREE/142"}
def randomkey(k):return int(sha256(k.encode()).hexdigest()[:8],16)
def rings(me):
    # Existing tree_geometry tubes start with a reversed ring and finish with the same size cap.
    loop=np.empty(len(me.loops),'i');me.loops.foreach_get("vertex_index",loop)
    co=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get("co",co);co=co.reshape(-1,3)
    idx=np.empty(len(me.polygons),'i');me.polygons.foreach_get("loop_start",idx)
    ns=np.diff(np.r_[idx,len(loop)])
    cap=np.flatnonzero((ns>3)&(loop[idx]==loop[idx+ns-1]+ns-1))
    final=np.flatnonzero((ns>3)&(loop[idx]+ns-1==loop[idx+ns-1])&(loop[idx]+1==loop[idx+1]))
    out=[]
    for a in cap:
        i=int(np.searchsorted(final,a))
        if i>=len(final):break
        b=final[i];n=int(ns[a])
        if n!=ns[b] or (b-a-1)%n:continue
        start=loop[idx[a]+n-1];end=loop[idx[b]]+n
        if end-start!=b-a-1+n or b-a<4:continue
        out.append((int(idx[a]),int(idx[b]),n,co[start:end].reshape(-1,n,3)))
    return out,co,loop
def map_surface(o,seed):
    me=o.data;chains,co,loop=rings(me)
    total=0;uv=np.zeros((len(loop),2),'f')
    rng=np.random.default_rng(seed);base=[]
    for start,end,n,pos in chains:
        nr=len(pos)-1
        # Use arc length around and along, with a dedicated wrap seam for each branch.
        centers=pos.mean(axis=1);r=np.linalg.norm(pos-centers[:,None,:],axis=2).mean(axis=1)
        length=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(centers,axis=0),axis=1))]
        grain=rng.uniform(1.19,1.87)
        wraps=tau*np.percentile(r,78)/grain
        if wraps>.68:wraps=max(1.,round(wraps))
        az=np.arange(n+1,dtype=float)/n*max(wraps,.039)+rng.random()*.92
        dy=length/grain+rng.random()*1.58
        corners=uv[start+n:end].reshape(nr,n,4,2)
        corners[:,:,:,0]=np.stack([az[:-1],az[1:],az[1:],az[:-1]],1)
        corners[:,:,:,1]=np.stack([dy[:-1],dy[:-1],dy[1:],dy[1:]],1)[:,None,:]
        angle=np.arange(n)*tau/n
        radial=np.c_[np.cos(angle),np.sin(angle)]*.176+.33
        uv[start:start+n]=radial[::-1];uv[end:end+n]=radial
        total+=2*n+4*nr*n
        if r[0]>.038:base.append((float(r[0]),pos,centers,r))
    if not base or total<.72*len(loop):return {"failed_uv":total/max(1,len(loop))},None
    unwrap=me.uv_layers.get(BARK) or me.uv_layers.new(name=BARK)
    unwrap.data.foreach_set("uv",uv.ravel());me.update()
    # Evaluate the primary root at the actual supporting object, never at a rounded GIS point.
    base.sort(key=lambda x:(x[0]*min(1.,max(.4,float(x[2][-1,2]-x[2][0,2])))),reverse=True)
    return {"loops":total,"channels":len(chains),"coverage":total/len(loop)},base[0]
def anchors(o,top):
    first,pos,centers,r=top
    w=o.matrix_world
    p=[w@Vector(v) for v in centers];width=[np.mean([((w@Vector(pt))-p[i]).length for pt in row]) for i,row in enumerate(pos)]
    return p,width
def interpolate(path,width,h):
    for j in range(1,len(path)):
        if path[j-1].z<=h<=path[j].z and path[j].z>path[j-1].z+.0001:
            t=(h-path[j-1].z)/(path[j].z-path[j-1].z)
            return path[j-1].lerp(path[j],t),width[j-1]*(1-t)+width[j]*t
    return path[0].copy(),width[0]
def trunk_flare(o,prim,root,polish,base,shade,floor,hard):
    ident=key(root);seed=randomkey(ident);rng=random.Random(seed)
    trace,wd=anchors(o,prim)
    origin=root.matrix_world.translation.copy()
    if (trace[0].xy-origin.xy).length>.55:return None
    xy=trace[0].xy
    s=sample(floor,xy.x,xy.y)
    if not s or abs(origin.z-s[0])>.24 or sample(hard,xy.x,xy.y):return None
    z,q=s
    start,r=interpolate(trace,wd,z+.38)
    if r<.068 or r>1.4 or max(v.z for v in trace)<z+.83:return None
    fig=("fig" in o.data.materials[0].name.lower() or r>.38 or '灰黑' in o.data.materials[0].name)
    # Junction positions are taken from the medial trunk, with the bottom set under the soil.
    collar=Timber(rng,[base,shade])
    count=rng.randint(5,9) if fig or polish else rng.randint(3,6)
    stats=[];phase=rng.random()*tau;rise=min(.97,r*2.61);old=(fig or polish)
    for j in range(count):
        a=phase+(j+rng.uniform(-.27,.27))*tau/count
        radial=horizontal(a);side=horizontal(a+pi/2);d=rng.uniform(.89,1.35)
        height=rise*d
        center,rr=interpolate(trace,wd,z+height)
        width=rng.uniform(.232,.44)*r
        p0=center+radial*(rr*.657)
        p2=interpolate(trace,wd,z+height*.29)[0]+radial*(r*1.22)
        p1=interpolate(trace,wd,z+height*.66)[0]+radial*(r*.924)
        p2.z=z+height*.265
        span=r*(rng.uniform(2.7,5.37) if fig else rng.uniform(1.78,3.22))
        if polish:span*=1.23
        bend=rng.uniform(-.27,.34)
        def toe(t):
            return start+radial*(r*1.25+(span-r*1.25)*t)+side*(span*bend*t*t)
        path=[p0,p1,p2];stops=[]
        for u in (.18,.45,.72,1.):
            m=toe(u)
            ground=sample(floor,m.x,m.y)
            if not ground or abs(ground[0]-z)>.23+u*.24 or sample(hard,m.x,m.y):break
            if any(sample(hard,m.x+sgn*side.x*width,m.y+sgn*side.y*width) for sgn in (-1.,1.)):break
            p=m.copy();p.z=ground[0]+width*(.34-.50*u+rng.uniform(-.15,.12))
            stops.append((p,ground[0]));path.append(p)
        if len(stops)<2:continue
        path[-1].z=stops[-1][1]-.038
        sm=curve(path,3 if old else 2)
        fractions=np.linspace(0,1,len(sm))
        radii=width*np.interp(fractions,[0,.16,.34,.50,.77,.94,1],[.46,.91,1.24,1.09,.71,.30,.112])
        if any(sample(hard,p.x,p.y) for p in sm[2:]):continue
        collar.tube([p-origin for p in sm],radii,12 if old else 9,.14,0,1.27 if fig else .98,rng.uniform(1.12,1.83),.11)
        stats.append([list(path[-1]),stops[-1][1]])
        if old and len(stops)>=3:
            p=stops[-2][0];v=radial+side*rng.choice((-.66,.67))
            end=p+v*rng.uniform(.14,.48)
            hit=sample(floor,end.x,end.y)
            if hit and abs(hit[0]-p.z)<.12 and not sample(hard,end.x,end.y):
                end.z=hit[0]-.03
                middle=p.lerp(end,.46)+side*rng.uniform(-.045,.05)
                bridge=curve([p,middle,end],4)
                if not any(sample(hard,h.x,h.y) for h in bridge):
                    collar.tube([i-origin for i in bridge],np.linspace(.40*width,.004,len(bridge)),7,.14,0,.86)
    if not stats:return None
    # A callused branch scarf follows the trunk normal, with recessed deadwood at its heart.
    if old and r>.125:
        for j in range(rng.choice([1,1,2]) if fig else 1):
            h=z+rng.uniform(.96,min(2.9,max(v.z for v in trace)-z-.02))
            p0,rh=interpolate(trace,wd,h)
            if not z+.59<p0.z or rh<.078:continue
            axis=horizontal(phase+j*2.35)+Z*.28;w=max(.019,rh*rng.uniform(.16,.29))
            pos=p0-origin
            line=[pos+axis*rh*t for t in (.75,.88,1.,1.07,1.09)]
            collar.tube(line,[w*x for x in [1.32,1.47,1.21,1.03,.83]],16,.148,0,1.49)
            collar.tube([line[-2],line[-1]+axis*.001],[w*.64,w*.69],14,.099,1,1.24)
    return collar,stats,origin,fig,float(r)
def apply(s):
    floor,hard=grounds(s);audit={};mapped=0;rooted=0;exclusion=[]
    col=bpy.data.collections.new("R16.2 · 贴地伏根与木质瘤");s.collection.children.link(col)
    pal={k:bark_material(k) for k in ('brown','light','silver','old','hollow')}
    maps={}
    for o in list(s.objects):
        k=key(o)
        if o.type!='MESH' or o.hide_render or not o.parent or not k.upper().endswith('WOOD') or not len(o.data.materials):continue
        if k.startswith('R16/TREES/'):continue
        m=o.data.materials[0]
        if not m or 'palm' in m.name.lower() or any(i in m.name for i in ('棕榈','叶鞘','海枣')):continue
        root=o.parent;ident=key(root);seed=randomkey(ident);focus=ident in FOCUS
        if o.data.name not in maps: maps[o.data.name]=map_surface(o,seed)
        data,prim=maps[o.data.name];row=dict(data);audit[k]=row
        if prim is None:continue
        tune=('old' if 'fig' in m.name or '灰黑' in m.name else
              'silver' if '浅皮' in m.name or 'smooth' in m.name else ['brown','light','brown'][seed%3])
        skin=pal[tune]
        objstate=trunk_flare(o,prim,root,focus,skin,pal['hollow'],floor,hard)
        if objstate:
            timber,toes,origin,fig,rad=objstate
            me=timber.finish(ident+' · 根系与瘤节')
            ob=bpy.data.objects.new('R162 根系 '+ident,me);col.objects.link(ob);ob.location=origin
            ob["component_id"]="R162/ROOTS/"+ident;ob["entity_id"]=root.get('entity_id',ident)
            ob["geometry_revision"]="R162-COLLAR-02";ob["role"]="root_flare"
            ob["evidence_state"]="inferred";ob["source_record_id"]=ident;ob["display_radius_m"]=rad
            row.update(roots=toes,object=ob.name,root_swell=fig,rad=rad);rooted+=1
        else:exclusion.append(ident)
        for slot in o.material_slots:
            slot.link='OBJECT';slot.material=skin
        row.update(surface=skin.name,trunk_id=k);o["r162_bark_only"]=True;mapped+=1
    print("wood",mapped,"flared",rooted,"possible",len(audit),"maps",len(maps),flush=True)
    return {"trunks":mapped,"flares":rooted,"exclusions":exclusion,"trees":audit,"unique":len(maps)}
