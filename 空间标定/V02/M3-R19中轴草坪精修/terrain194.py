import sys,bpy,bmesh,math,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from center194 import *
from touch193 import Surface,Vector,xyz,make,group,note,bounds,key
from finish194 import finish
def cut(s):
 plan=read(job/'cuts.json');o=s.objects[plan['base']];m=o.data;assert len(m.polygons)==92631
 assert np.max(np.abs(np.array(o.matrix_world)-np.eye(4)))<.000001
 bm=bmesh.new();bm.from_mesh(m);bm.faces.ensure_lookup_table()
 take=[bm.faces[i]for i in plan['remove']]
 center=np.array([f.calc_center_median() for f in take])
 assert np.all((abs(center[:,0]-210)<24)|(abs(center[:,0]-86)<22))
 bmesh.ops.delete(bm,geom=take,context='FACES')
 vdict={tuple(np.round(v.co,5)):v for v in bm.verts}
 for q,mt in plan['replace']:
    vs=[]
    for p in q:
        k=tuple(np.round(np.array(p,'f'),5))
        if k not in vdict:vdict[k]=bm.verts.new(p)
        vs.append(vdict[k])
    if len(set(vs))<3:continue
    if bm.faces.get(vs):continue
    f=bm.faces.new(vs);f.material_index=mt
 bm.normal_update();bm.to_mesh(m);bm.free();m.update()
 v=xyz(o)
 # The former basement was imprinted on the terrain. Its apron belongs to the old location only.
 a=np.array([.9889834,-.14802646]);b=np.array([.14802646,.9889834])
 u=(v[:,:2]-[157.47176871,-101.9235813])@a;w=(v[:,:2]-[157.47176871,-101.9235813])@b
 inside=(abs(u)<13.35)&(w>-13)&(w<3.)&(v[:,2]<20.61)
 before=v[inside,2].copy()
 v[inside,2]=np.maximum(v[inside,2],20.668-.005*np.maximum(-w[inside]-5.,0)-.004*np.abs(u[inside]))
 m.vertices.foreach_set('co',v.astype('f').ravel());m.update()
 hist=dict(cut_faces=len(take),restored=len(before),old_min=float(before.min())if len(before)else None,cut_area=plan['surface'])
 note('cut',hist);return hist
def contains(xy,arr,limit=0.):
 mask=np.zeros(len(xy),bool)
 x,y=xy.T
 for ring in arr:
    points=np.asarray(ring)
    a,b=points.min(axis=0)[:2];c,d=points.max(axis=0)[:2]
    ix=np.where((x>=a-limit)&(x<=c+limit)&(y>=b-limit)&(y<=d+limit))[0]
    if not len(ix):continue
    X=x[ix];Y=y[ix];inside=np.zeros(len(ix),bool);near=inside.copy()
    for (u,v),(p,q)in zip(points,points[1:]):
        inside^=((v>Y)!=(q>Y))&(X<(p-u)*(Y-v)/(q-v+1.e-20)+u)
        if limit>0:
            t=np.clip(((X-u)*(p-u)+(Y-v)*(q-v))/max(1.e-15,(p-u)**2+(q-v)**2),0,1)
            near|=(X-u-(p-u)*t)**2+(Y-v-(q-v)*t)**2 < limit**2
    mask[ix]|=inside|near
 return mask
def weeds(s):
 raw=read(job/'avoid.json');high=raw['high'];low=raw['low'];foot=list(raw['blocks'].values())
 def corridor(ps,w):
    a,b=np.array(ps);d=b-a;n=w*np.array([-d[1],d[0]])/np.linalg.norm(d)
    return [a-n,b-n,b+n,a+n,a-n]
 for p,w in [([[131.78,-138.7],[130.44,-135.4]],1.35),([[156.4,-186.7],[150.3,-187.27]],1.3),([[63.94,-83.47],[80.99,-86.04]],1.34)]:
    ring=corridor(p,w);high.append(ring);low.append(ring)
 fieldnames={r['name'] for j,r in enumerate(read(TMP/'field.json')) if 1<=j<=30 and j not in (6,12,16)}
 roots=np.array([r['base'][:2]for r in read(report/'重点树形.json')])
 bc=[];gone=[];unlinked=[];hit=[]
 for o in list(s.objects):
    if o.type=='EMPTY' and '黑石屋西入口' in o.name:unlinked.append(o);continue
    if o.type!='MESH':continue
    k=key(o);name=o.name
    if 'BLACKSTONE_W_' in name or k.startswith('R193/GARDEN/11/bole1/')or name in ['黑石屋西门 · 榕下石铺','黑石屋北阶 · 前坪连接']:
        unlinked.append(o);continue
    if not o.data.polygons and 'plant_scale'in o.data.attributes:
        v=xyz(o);tree=bool(o.name in fieldnames or any(w in name for w in ['上层林冠','broadleaf','fig_forked','open_canopy','small_dappled','林缘乔木']))
        ix=contains(v[:,:2],high if tree else low,.61 if tree else .026)
        if tree:
            ix|=np.min(np.linalg.norm(v[:,None,:2]-roots[None,:,:],axis=2),axis=1)<2.21
            ix|=(v[:,0]>136)&(v[:,0]<146)&(v[:,1]>-108)&(v[:,1]<-95)
            for p in v[ix]:hit.append(p)
        if not ix.any():continue
        if o.data.users>1:o.data=o.data.copy()
        m=o.data;bm=bmesh.new();bm.from_mesh(m);bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=[bm.verts[j]for j in np.flatnonzero(ix)],context='VERTS')
        bm.to_mesh(m);bm.free();m.update();gone.append((name,int(ix.sum()),tree))
        continue
    if o.type=='MESH'and len(o.data.polygons)and any(q in name for q in ['根际实叶','伏根','贴地根','相接的根','树下枯落','根束','落叶']):
        bc.append(o)
 for o in bc:
    if o in unlinked:continue
    v=xyz(o);ix=contains(v[:,:2],low,.025)
    for p in hit:ix|=np.sum((v[:,:2]-p[:2])**2,axis=1)<.36
    if not ix.any():continue
    if o.data.users>1:o.data=o.data.copy()
    m=o.data;bm=bmesh.new();bm.from_mesh(m);bm.verts.ensure_lookup_table()
    todo={bm.verts[j]for j in np.flatnonzero(ix)};allv=set()
    while todo:
        a=todo.pop()
        if a in allv:continue
        allv.add(a);todo.update(e.other_vert(a)for e in a.link_edges if e.other_vert(a)not in allv)
    bmesh.ops.delete(bm,geom=list(allv),context='VERTS');bm.to_mesh(m);bm.free();m.update()
    if not len(m.polygons):unlinked.append(o)
 result={'retired':[o.name for o in unlinked],'anchors':gone,'old_tree_points':[list(p)for p in hit]}
 if unlinked:bpy.data.batch_remove(ids=unlinked)
 s.view_layers[0].update()
 return result
def paths(s,col):
    h=Surface(s);out=[];dark=finish(91,'slate','压边');warm=finish(91,'stone','入口石',.93);light=finish(91,'stone','浅纹',1.063)
    def place(id,name,start,end,w,columns,num):
        p=np.array(start);q=np.array(end);a=q-p;length=np.linalg.norm(a);a=a/length;b=np.array([-a[1],a[0]])
        v=[];f=[];j=[];points=[]
        edge=np.linspace(-w*.5+.122,w*.5-.122,columns+1);edge=np.r_[-w*.5,edge,w*.5]
        def where(t,u):
            x,y=p+t*a+u*b
            z,kind,*_=h.hit(x,y,23.,11.);assert z>10.
            return (x,y,z+.012)
        for ix in range(num):
            t0=length*ix/num;t1=t0+length/num-.003
            for iy,(r0,r1)in enumerate(zip(edge,edge[1:])):
                r1-=.002
                ring=[where(t,r)for t,r in [(t0,r0),(t1,r0),(t1,r1),(t0,r1)]]
                k=len(v);v.extend(ring+[(x,y,z-.126)for x,y,z in ring])
                fs=[(0,1,2),(0,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
                f.extend([[k+a for a in f0]for f0 in fs]);j.extend([2 if iy in (0,columns+1)else (ix+iy+ix//3)%2]*len(fs))
            points.append(where((t0+t1)*.5,.045))
        ob=make(col,id,name,v,f,[warm,light,dark],j)
        ob['geometry_revision']='R19.4';ob['component_id']='R194/LINK/'+id;ob['role']='paving';ob['evidence_state']='inferred'
        out.append(dict(id=id,name=name,positions=points,width=w,run=length,cells=num*(columns+2)))
    place('306','黑石屋西门 · 接逸仙路林下石径',[74.368,-85.059],[63.905,-83.462],2.684,6,26)
    place('305','希伦高屋 · 北向接坡',[159.199,-90.301],[159.673,-87.144],2.65,6,8)
    place('279','护养院门前 · 接康乐路',[131.813,-138.801],[130.446,-135.394],2.49,6,9)
    return out
