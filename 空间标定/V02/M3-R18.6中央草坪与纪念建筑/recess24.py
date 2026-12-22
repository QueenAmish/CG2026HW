import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from axis24 import *
from facade23 import O,axes
import bmesh
def towers():
 s=op(HUA)
 o=bpy.data.objects['R17_Out_000129_001'];m=o.data
 bm=bmesh.new();bm.from_mesh(m);bm.verts.ensure_lookup_table()
 v=xyz(o).astype(float);x,w=((v[:,:2]-O)@axes.T).T;z=v[:,2]
 orig=list(bm.verts);seen=set();bye=[];new=0
 for i in np.flatnonzero((abs(abs(x)-7.15)<1.32)&(np.minimum(abs(z-23.03),abs(z-26.245))<.66)&(abs(w-.012)<.00008)):
    if i in seen:continue
    stack=[orig[i]];piece=set(stack)
    while stack:
        a=stack.pop()
        for edge in a.link_edges:
            other=edge.other_vert(a)
            if other not in piece:piece.add(other);stack.append(other)
    I=[a.index for a in piece];seen.update(I)
    if len(I)>24:continue
    l,r=x[I].min(),x[I].max();b,t=z[I].min(),z[I].max()
    pos=np.sign(x[i])*7.15;zc,bw,bh=(23.03,1.86,.602)if z[i]<24 else (26.245,1.87,.903)
    X,Y=pos-bw/2,pos+bw/2;B,T=zc-bh/2,zc+bh/2
    if r<=X or l>=Y or b>=T or t<=B:continue
    assert len(I)==8 and abs(w[I].min()+.006)<.0001,(I,w[I])
    mat=next(iter(piece)).link_faces[0].material_index
    bye.extend(piece)
    for ll,rr,bb,tt in [(l,min(X,r),b,t),(max(Y,l),r,b,t),(max(l,X),min(r,Y),b,min(B,t)),(max(l,X),min(r,Y),max(T,b),t)]:
        if rr-ll<.0008 or tt-bb<.0008:continue
        pts=[bm.verts.new((*((np.array([u,y])@axes)+O),h))for h in (bb,tt)for u,y in [(ll,-.006),(rr,-.006),(rr,.012),(ll,.012)]]
        for ff in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:bm.faces.new([pts[k]for k in ff]).material_index=mat
        new+=1
 assert len(bye)>350,len(bye)
 bmesh.ops.delete(bm,geom=bye,context='VERTS');bm.to_mesh(m);bm.free();m.update()
 print('cut bricks',len(bye)//8,new,flush=True)
 for k in ['tower-east','tower-west']:
    ob=next(q for q in s.objects if cid(q)=='R185/129/'+k)
    r=read(WD24/(k+'.json.gz'));me=ob.data;me.clear_geometry();me.from_pydata(r['v'],[],r['f']);me.update()
    ids={m.name.split(' · ')[-1]:i for i,m in enumerate(me.materials)}
    me.polygons.foreach_set('material_index',np.array([ids[n]for n in r['mat']],'i'))
    me.update();ob['r186_inlay']=.012;ob['r186_sources']='W12 HS-02'
 save24(active24(HUA))
 write(CHECK24/'双塔嵌砌.json',dict(previous=[.094,.142],wall=.012,new=.012,bricks_cut=len(bye)//8,reused=new,reference='W12, HS-02',panels=4))
towers()
