import sys,bpy,bmesh,numpy as np,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base19 import *
from mathutils import Vector
edge=read('evidence.json')['apron']
eps=0.00006
def points(o):
 m=o.data;v=np.empty((len(m.vertices),3),'f')
 m.vertices.foreach_get('co',v.ravel());a=np.array(o.matrix_world)
 return v@a[:3,:3].T+a[:3,3]
def contains_xy(x,y):
 ok=np.zeros(len(x),bool)
 for a,b,c,d in regions:ok|=(x>=a-eps)&(x<=c+eps)&(y>=b-eps)&(y<=d+eps)
 return ok
def cut_geo(o):
 m=o.data
 if not len(m.vertices):return False
 b=bounds(o)
 if any(contains(b,r) for r in regions):return True
 if not hit(b):return False
 v=points(o);ok=contains_xy(v[:,0],v[:,1])
 if not len(m.polygons):
    if not ok.any():return False
    if ok.all():return True
    if m.users>1:o.data=m=m.copy()
    bm=bmesh.new();bm.from_mesh(m)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.verts[i]for i in np.flatnonzero(~ok)],context='VERTS')
    bm.to_mesh(m);bm.free();m.update();return True
 # Find only the faces intersecting the perimeter. Retain original shape, materials, loop data and UVs inside.
 loop=np.empty(len(m.loops),'i');st=np.empty(len(m.polygons),'i')
 m.loops.foreach_get('vertex_index',loop);m.polygons.foreach_get('loop_start',st)
 p=v[loop,:2];lo=np.minimum.reduceat(p,st,axis=0);hi=np.maximum.reduceat(p,st,axis=0)
 touch=np.zeros(len(lo),bool);commands=[]
 for a,z in zip(edge,edge[1:]):
    j=0 if a[0]==z[0]else 1
    pos=a[j];start,end=sorted((a[1-j],z[1-j]))
    if b[j]>=pos or b[j+3]<=pos or b[1-j]>end or b[4-j]<start:continue
    at=(lo[:,j]<pos-eps)&(hi[:,j]>pos+eps)&(lo[:,1-j]<end+eps)&(hi[:,1-j]>start-eps)
    if at.any():touch|=at;commands.append((j,pos,start,end,np.flatnonzero(at)))
 centre=(lo+hi)*.5
 keep=contains_xy(centre[:,0],centre[:,1])|touch
 if not keep.any():return False
 if keep.all() and not commands:return True
 if m.users>1:o.data=m=m.copy()
 bm=bmesh.new();bm.from_mesh(m)
 bm.faces.ensure_lookup_table()
 plans=[(j,x,y,z,[bm.faces[i]for i in ids])for j,x,y,z,ids in commands]
 if not keep.all():
    dead=[bm.faces[i]for i in np.flatnonzero(~keep)]
    bmesh.ops.delete(bm,geom=dead,context='FACES');del dead
 # Newly split fragments may also cross the next perimeter edge at a corner.
 mw=o.matrix_world.copy();inv=mw.inverted()
 fragments=set()
 for j,pos,start,end,candidate in plans:
    pick={f for f in candidate if f.is_valid}
    for f in fragments:
        if not f.is_valid:continue
        xy=[mw@t.co for t in f.verts]
        if min(p[j]for p in xy)<pos-eps and max(p[j]for p in xy)>pos+eps and min(p[1-j]for p in xy)<=end+eps and max(p[1-j]for p in xy)>=start-eps:pick.add(f)
    if not pick:continue
    ed={e for f in pick for e in f.edges}
    normal=Vector((1-j,j,0));normal_l=(mw.to_3x3().transposed()@normal).normalized()
    result=bmesh.ops.bisect_plane(bm,geom=list(pick)+list(ed)+list({v for e in ed for v in e.verts}),dist=1.e-6,plane_co=inv@(normal*pos),plane_no=normal_l)
    fragments.update(f for f in result['geom']if isinstance(f,bmesh.types.BMFace))
    fragments.update(pick)
    for e in result['geom_cut']:
        if e.is_valid:fragments.update(e.link_faces)
 if fragments:
    dead=[]
    for f in fragments:
        if not f.is_valid:continue
        x,y,_=mw@f.calc_center_median()
        if not any(a-eps<=x<=c+eps and b-eps<=y<=d+eps for a,b,c,d in regions):dead.append(f)
    if dead:bmesh.ops.delete(bm,geom=dead,context='FACES')
 bm.normal_update();bm.to_mesh(m);bm.free();m.update()
 return len(m.polygons)>0
def main():
 s=openfile(TMP/'本地化.blend')
 note('loaded',len(s.objects),len(bpy.data.libraries))
 bygroup={o:c.name for c in s.collection.children for o in c.all_objects}
 record=[];drop=[];total=0
 for o in list(s.objects):
    if o.type!='MESH':continue
    g=bygroup.get(o,'')
    if not any(suf in g for suf in ['地表与附属','林木与花灌','根系与地被']):continue
    n=len(o.data.vertices);f=len(o.data.polygons);k=key(o)
    if o.name.startswith('339.')or k.startswith('339.') or k in ['R172/APPROACH/000050','R172/APPROACH/000039']:drop.append(o);continue
    if n>300000:note('large',o.name,n)
    live=cut_geo(o)
    if not live:drop.append(o)
    record.append([o.name,k,n,f,len(o.data.vertices)if live else 0,len(o.data.polygons)if live else 0])
    total+=1
    if total%80==0:note('clipped',total)
 if drop:bpy.data.batch_remove(ids=drop)
 gc();note('drops',len(drop),'faces',sum(len(o.data.polygons)for o in s.objects if o.type=='MESH'))
 dump(QA/'边界裁切.json',record)
 for sc in bpy.data.screens:
    for a in sc.areas:
        if a.type=='VIEW_3D':
            a.spaces.active.region_3d.view_distance=404
 save(local)
 note('baseline',local.stat().st_size,sha(local))
if __name__=='__main__':main()
