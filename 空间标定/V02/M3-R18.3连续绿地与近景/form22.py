import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from detail22 import *
from collections import Counter
from mathutils import Vector
from math import sin,cos,pi
import bmesh
def revise284():
 p=DIST/'装配/实网格/000284.blend';s=op(p)
 tr=np.load(TMP/'000284.npz')['t7']
 verts=np.unique(tr.reshape(-1,3),axis=0)
 record={}
 for ob in s.objects:
    if ob.type!='MESH':continue
    me=ob.data
    v=xyz(ob);match=np.zeros(len(v),bool)
    for pt in verts:
        match|=np.linalg.norm(v-pt,axis=1)<.00062
    print('284',ob.name,match.sum(),len(verts),flush=True)
    if not match.any():continue
    bm=bmesh.new();bm.from_mesh(me)
    cut=[f for f in bm.faces if all(match[v.index] for v in f.verts)]
    n=sum(len(f.verts)-2 for f in cut)
    assert n==52,(n,ob.name)
    bmesh.ops.delete(bm,geom=cut,context='FACES')
    bm.to_mesh(me);me.update();bm.free()
    record[ob.name]=n
    ob['r184_split_north']=n
 assert record
 save(target(p));write(NOTES/'北侧入口源面.json',record)
def mat(name,col,rough=.60,metal=.0):
 m=bpy.data.materials.new('R184 · '+name);m.use_nodes=True;m.diffuse_color=colarr(col)
 bs=m.node_tree.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=m.diffuse_color
 bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough
 return m
def obj(col,g,mats,code):
 for m in mats:g.materials.append(m)
 o=bpy.data.objects.new(g.name,g);col.objects.link(o)
 o['evidence']='inferred';o['component_id']='R184/'+code;o['display_only']=True
 return o
def ground(col):
 v=[];f=[];idx=[]
 mats=[mat('卧缝','484542',.91)]+[mat('洗石收边'+str(i),h,.74)for i,h in enumerate(['999587','aea899','a29f96','b9b4a9'])]+[mat('球铁箅','454943',.53,.68),mat('槽底','191916',.91)]
 for mid,d,a in read(WD/'road.json'):
    n=len(a);b=len(v)
    v.extend(a);v.extend((x,y,z-d)for x,y,z in a)
    f.append(list(range(b,b+n)));idx.append(mid)
    for i in range(n):
        j=(i+1)%n;f.append([b+j,b+i,b+n+i,b+n+j]);idx.append(mid)
    f.append(list(reversed(range(b+n,b+n+n))));idx.append(0)
 g=bpy.data.meshes.new('生科北 · 路缘、排水与残留引道');g.from_pydata(v,[],f);g.update();g.polygons.foreach_set('material_index',np.array(idx,'i'))
 obj(col,g,mats,'ROAD/284')
def fences(col):
 mats=[mat('静绿喷涂钢','285748',.47,.24),mat('密焊网','396455',.58,.28),mat('锌扣','858c82',.48,.65),mat('浅石基脚','90877b',.86),mat('硬橡胶','2a3433',.81)]
 record=[]
 data=read(WD/'cage.json')
 for entry in data['courts']:
    vs=[];fs=[];mi=[];wire=[];heights=[];spans=[];vfoot=[];gates=[];anchors=set()
    H=entry['height'];Z=np.array([0,0,1.])
    def prism(base,x,y,z,mid):
        i=len(vs)
        vs.extend([base+x*a+y*b+z*c for c in (0,1)for a,b in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]])
        fs.extend([[i+v for v in row]for row in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))]);mi.extend([mid]*6)
    for s,side in enumerate(entry['sides']):
        pts=np.array(side['pts']);gaps=side['gaps'];L=len(pts)-1;step=side['span']/L
        X=(pts[-1]-pts[0])/side['span'];X[2]=0;Y=np.cross(Z,X)
        for k,p in enumerate(pts):
            if k in gaps and k-1 in gaps:continue
            pos=tuple(p.round(3))
            if pos in anchors:continue
            anchors.add(pos)
            pad=np.array(side['pad'][k]);bottom=pad.min()-.035;top=pad.max()+.055
            vfoot.append([len(vs),p.tolist(),pad.tolist()])
            prism([*p[:2],bottom],X*.214,Y*.214,Z*(top-bottom),3)
            prism([*p[:2],top-.004],X*.158,Y*.158,Z*.016,2)
            prism([*p[:2],top+.009],X*.083,Y*.083,Z*(p[2]+H-top-.009),0)
            prism(p+Z*(H-.012),X*.099,Y*.099,Z*.032,0)
            for a in [-1,1]:
                for b in [-1,1]:prism(np.array([*p[:2],top+.012])+X*a*.058+Y*b*.058,X*.016,Y*.016,Z*.011,2)
        for k,(a,b) in enumerate(zip(pts,pts[1:])):
            if k in gaps:
                gates.append(dict(side=s,between=[a.tolist(),b.tolist()],width=float(step-.214)));continue
            d=b-a
            h0=max(.124,side['delta']+.085)
            h1=H-.123
            # Recessed steel channels accept the welded mesh. Ends overlap the post wall by 9 mm.
            spans.append([len(vs),a.tolist(),b.tolist(),h0,h1])
            for h in (h0,h1):
                prism((a+b)/2+Z*(h-.024),d*(1.-.065/step),Y*.049,Z*.048,0)
            for p in (a,b):
                for h in (h0,h1):
                    prism(p+Z*(h-.034),X*.102,Y*.097,Z*.068,0)
                    prism(p+Z*(h-.006),X*.105,Y*.099,Z*.009,2)
            # Welded rectangular wire in two tangent planes, anchored through both rails and post sockets.
            for t in np.linspace(.082/step,1.-.082/step,1+round((step-.164)/.072)):
                foot=a+t*d-Y*.0019;wire.append((foot+Z*(h0+.014),foot+Z*(h1-.014)))
            for z in np.linspace(h0+.068,h1-.068,1+round((h1-h0-.136)/.115)):
                wire.append((a+Z*z+d*(.031/step)+Y*.0019,b+Z*z-d*(.031/step)+Y*.0019))
    # Weld mesh is solid wire geometry. Four-sided wires have flat mating faces.
    base=len(vs);ab=np.array(wire);src=ab[:,0];dst=ab[:,1];axis=dst-src;axis/=np.linalg.norm(axis,axis=1)[:,None]
    axis2=np.broadcast_to(np.array([0.,0.,1.]),axis.shape).copy()
    upright=abs(axis[:,2])>.99
    axis2[upright]=np.array([1.,0.,0.])
    side=np.cross(axis,axis2);side*=.00192/np.linalg.norm(side,axis=1)[:,None]
    side2=np.cross(axis,side)
    sec=np.stack([-side-side2,side-side2,side+side2,-side+side2],1)
    wirev=(np.concatenate([src[:,None]+sec,dst[:,None]+sec],axis=1)).reshape(-1,3)
    wiref=np.array([[3,2,1,0],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]])[None]+(base+8*np.arange(len(ab)))[:,None,None]
    v=np.vstack([vs,wirev]).astype('f');f=np.vstack([fs,wiref.reshape(-1,4)]).astype('i')
    ix=np.ones(len(f),'i');ix[:len(mi)]=mi
    g=bpy.data.meshes.new('沿场围网 · '+entry['base'])
    g.vertices.add(len(v));g.vertices.foreach_set('co',v.ravel());g.loops.add(f.size);g.loops.foreach_set('vertex_index',f.ravel())
    g.polygons.add(len(f));g.polygons.foreach_set('loop_start',np.arange(0,f.size,4,dtype='i'));g.polygons.foreach_set('material_index',ix);g.update(calc_edges=True)
    obj(col,g,mats,'COURT/'+entry['base'])
    record.append(dict(key=entry['base'],uprights=vfoot,spans=spans,gates=gates,wires=len(wire),faces=len(f),height=H,min_setback=entry['fixture_clear']))
 write(NOTES/'围网分段.json',dict(courts=record,held=data['held']))
 print('cage',len(record),sum(len(c['uprights'])for c in record),sum(c['faces']for c in record))
def make_roads():
 s=op(ROADS21)
 c=bpy.data.collections.new('R18.4 · 场边与校道');bpy.data.collections['R18_Road'].children.link(c)
 ground(c);fences(c)
 from finish22 import roads
 roads()
 save(target(ROADS21))
if __name__=='__main__':
 for task in sys.argv[sys.argv.index('--')+1:]:
    {'284':revise284,'road':make_roads}[task]()
