from pathlib import Path
import sys,bpy,bmesh,gzip,math,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base193 import *
from probe19 import *
from mathutils import Vector
import base19
def make(col,k,n,v,f,mats,codes=None):
 data=bpy.data.meshes.new(n);data.from_pydata(v,[],f)
 for m in mats:data.materials.append(m)
 if codes is not None:data.polygons.foreach_set('material_index',np.asarray(codes,'i'))
 data.update()
 o=bpy.data.objects.new(n,data);col.objects.link(o)
 o['component_id']='R193/'+k;o['part_id']='R193-SITE-'+k.split('/')[0];o['entity_id']='SYSU-CENTRAL-SITE-'+k;o['geometry_revision']='R19.3';o['evidence']='inferred'
 return o
def group(s,n):
 c=bpy.data.collections.new(n);s.collection.children.link(c);return c
def add_paving(s,palette):
 col=group(s,'中轴 · 地表与附属 · R19.3 场地补全')
 for r in rec('场地分区.json'):
    with gzip.open(cache/r['file'],'rt',encoding='utf8')as fp:pieces=json.load(fp)
    v=[];f=[];mi=[];mnames=[]
    for st,d,p in pieces:
        a=len(v);n=len(p)
        if st not in mnames:mnames.append(st)
        v.extend(p);v.extend([(x,y,z-d)for x,y,z in p])

        f.append(list(range(a,a+n)));f.append(list(range(a+n,a+2*n))[::-1])
        for i in range(n):
            x=a+i;y=a+(i+1)%n
            f.append((x,x+n,y+n,y))
        mi.extend([mnames.index(st)]*(n+2))
    o=make(col,'CONTACT/'+r['file'][:8],r['title'],v,f,[palette[k]for k in mnames],mi)
    o['evidence']=r['confidence'];o['source']=r['basis'];o['r193_surface']=r['code']
 touched=set()
 for o in bpy.data.objects:
    if not str(key(o)).startswith(('R185/MASK/new/','R185/MASK/short/'))or o.data in touched:continue
    ix=int(key(o)[-1]);m=o.data;touched.add(m)
    q=np.load(cache/f'exclude{ix}.npz')
    bm=bmesh.new();bm.from_mesh(m);a=[bm.verts.new(x.tolist())for x in q['v']]
    for face in q['f']:bm.faces.new([a[j]for j in face])
    bm.to_mesh(m);bm.free();m.update()
 assert len(touched)==3
 s.view_layers[0].update()
def footprints(s):
 masks=read(cache/'surface.json')
 floors={}
 for i,r in enumerate(masks):
    if r['type']!='building' or r['pid']not in (3,4,7,43,67,91,96,98,135,136,139,288):continue
    a=np.load(cache/f'ground{i}.npz');v=a['v']
    area=np.abs(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])[:,2])
    where=area>.009
    if not where.any():continue
    t=v[where].reshape(-1,3)
    tr=BVHTree.FromPolygons(t.tolist(),np.arange(len(t)).reshape(-1,3).tolist(),all_triangles=True)
    floors.setdefault(r['pid'],[]).append((r['name'],r['bbox'],tr))
 def blocking(x,y,z,top=2.5):
    for k,arr in floors.items():
        for name,b,t in arr:
            if not (b[0]<=x<=b[3]and b[1]<=y<=b[4]):continue
            p=t.ray_cast(Vector((x,y,z+top)),Vector((0,0,-1)),top+.045)[0]
            if p and p.z>z+.017:return k,p.z,name
    return None
 return blocking
def replace_lamp(s,h,ob,blocked,lamps):
    v=xyz(ob);z=v[:,2].min();xy=v[v[:,2]<z+.024,:2].mean(0)
    n=key(ob).split('/')[-1];origin=Vector((*xy,z))
    if '6488-002'in n:proposals=[(151.7,56.53),(149.87,56.12),(153.86,73.94),(147.84,57.22)]
    elif '6481-016'in n:proposals=[(175.9,-6.47),(169.35,-4.99),(162.08,-3.34),(182.,-7.44)]
    else:return False
    for x,y in proposals:
        zz,k,host,face,slot=h.hit(x,y,39.,4.)
        if k!='soil' or blocked(x,y,zz):continue
        if not all(h.hit(x+u,y+w,39.,4.)[1]=='soil' for u,w in [(-.2,0),(.2,0),(0,.2),(0,-.2)]):continue
        delta=Vector((x,y,zz-.012))-origin
        pairs=[o for o in s.objects if o.type=='LIGHT'and n in o.name]
        if not pairs:pairs=[o for o in s.objects if o.type=='LIGHT'and np.linalg.norm(np.array(o.matrix_world.translation)[:2]-xy)<1.8]
        assert len(pairs)==1,(n,len(pairs))
        for item in [ob,*pairs]:
            mat=item.matrix_world.copy();mat.translation+=delta;item.matrix_world=mat
        lamps.append(dict(key=key(ob),matches=[q.name for q in pairs],old=list(origin),position=[x,y,zz],source=host,reason='inferred off stair and clear of circulation'))
        return True
    return False
def withdraw(s):
    h=Surface(s);blocked=footprints(s);lamps=[];changes=[];gone=[]
    newgeo={o.name for o in s.objects if o.get('r193_surface')}
    for o in list(s.objects):
        if o.type!='MESH' or o.get('r19_borrow'):continue
        if key(o)in ('R17/AMENITY/PATH-301016488-002','R17/AMENITY/PATH-301016481-016'):
            moved=replace_lamp(s,h,o,blocked,lamps);note('lamp',o.name,moved);continue
        if o.data.polygons or 'plant_scale'not in o.data.attributes:continue
        v=xyz(o);bad=[]
        big=any(x in o.name for x in ['broadleaf','open_canopy','small_dappled','fig_forked','林缘乔木','树群 2']) or any('乔木'in q.node_group.name for q in o.modifiers if q.type=='NODES')
        for j,(x,y,z)in enumerate(v):
            if 25.<x<81.5 and -115.<y<104.:continue
            if not big and (x>45 and x<85 and y>0):continue
            # Only evaluate close to actual surfaces. The footprint test also covers revised approach geometry.
            over=blocked(x,y,z,3.4 if big else 1.1)
            reason=None
            if over:reason='slab '+str(over[0])
            elif big and -40<x<-22 and -224<y<-186 and abs((y+206.83)+(x+27.8)*.187)<16.8:reason='487 forecourt'
            else:
                zz,kind,n,idx,slot=h.hit(x,y,z+1.7,z-.15)
                if kind=='road'and (n in newgeo or big and abs(zz-z)<.075):reason='paving'
            if reason:bad.append(j);gone.append([o.name,j,[x,y,z],reason,big])
        if not bad:continue
        if len(bad)>len(v)*.9 and len(v)>25:note('large removal',o.name,len(bad),len(v))
        bm=bmesh.new();bm.from_mesh(o.data);bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=[bm.verts[j]for j in bad],context='VERTS')
        bm.to_mesh(o.data);bm.free();o.data.update();changes.append([o.name,len(bad)])
    note('removed',len(gone),'tree',sum(t[-1]for t in gone))
    log('旧锚点避让.json',dict(rejected=gone,changed=changes,lamps=lamps))
    s.view_layers[0].update()
def test():
 s=openfile(prev)
 m=bpy.data.materials.new('gray')
 add_paving(s,collections.defaultdict(lambda:m));withdraw(s)
 note('done')
if __name__=='__main__':test()
