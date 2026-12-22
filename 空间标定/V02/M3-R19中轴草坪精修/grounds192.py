import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from work192 import *
def west(s):
 src=read(proof/'史达理堂石径.json');a,b=(np.array(src[j])for j in ['a','b'])
 v=[];f=[];mi=[]
 with gzip.open(buf/'westwalk.json.gz','rt',encoding='utf8')as source:pieces=json.load(source)
 pal=next(o for o in s.objects if key(o)=='R186/AXIS/paving').data.materials
 names=[m.name.split(' · ')[-1]for m in pal]
 for k,w,pts in pieces:
    m=len(pts);j=len(v);v+=pts;v.extend([x,y,z-w]for x,y,z in pts)
    f.extend([list(range(j,j+m)),list(range(j+m*2-1,j+m-1,-1))])
    for i in range(m):
        x=j+i;y=j+(i+1)%m;f.append((x,x+m,y+m,y))
    mi.extend([names.index(k)]*(m+2))
 col=next(c for c in s.collection.children if '地表与附属'in c.name)
 pave=make('史达理堂 · 北门双列石径',v,f,list(pal),mi,col,'WEST192')
 pave['evidence']='photo_estimated';pave['source']='536/m209 · surveyed host, north continuation inferred'
 axis=(b-a)/np.linalg.norm(b-a);right=np.array([axis[1],-axis[0]])
 seen=set()
 for o in bpy.data.objects:
    if not str(key(o)).startswith(('R185/MASK/new/','R185/MASK/short/'))or o.data in seen:continue
    seen.add(o.data)
    w=.51 if key(o).endswith('0')else .64
    bm=bmesh.new();bm.from_mesh(o.data)
    pts=[bm.verts.new((*q,-4.))for q in (a-w*right,a+w*right,b+w*right,b-w*right)]
    bm.faces.new([pts[0],pts[1],pts[2]]);bm.faces.new([pts[0],pts[2],pts[3]])
    bm.to_mesh(o.data);bm.free();o.data.update()
 deleted=[]
 for o in list(s.objects):
    if o.type!='MESH'or o.data.polygons or 'plant_scale'not in o.data.attributes or o.get('r19_borrow'):continue
    coords=xyz(o)[:,:2]-a;u=coords@right;t=coords@axis
    ix=np.flatnonzero((abs(u)<.62)&(t>=0)&(t<=np.linalg.norm(b-a)))
    if ix.size:
        bm=bmesh.new();bm.from_mesh(o.data);bm.verts.ensure_lookup_table();bmesh.ops.delete(bm,geom=[bm.verts[i]for i in ix],context='VERTS')
        bm.to_mesh(o.data);bm.free();o.data.update();deleted.append([o.name,len(ix)])
 s.view_layers[0].update()
 note('west vegetation',deleted[:4])
def westpath():
 r=read(proof/'史达理堂石径.json');p,q=np.array(r['a']),np.array(r['b']);w=(q-p)/np.linalg.norm(q-p)
 return ('史达理堂北门双列石径',interp([q,p+w*.40],.105),.35,False)
def setlanes():
 import work192
 original=work192.walkways
 def expanded():return original()+[westpath()]
 work192.walkways=expanded
 return expanded
def inspect(s):
 h=Surface(s)
 loc=read(buf/'stems.json')
 possible=[]
 for i in [477,653,648,280,1409,681,684,679,688,677,1604,1608]:
    name,ix,pt,hero,number=loc[i];p=np.array(pt[:2]);q=uv([pt])[0];dx=q[1]-off(q[0])
    z,k,o,*_=h.hit(*p);possible.append([i,dx,q[0],pt,z,k])
    note('basis',i,round(dx,1),round(q[0],1),k,round(z-pt[2],3))
 dump(proof/'旧根位复看.json',possible)
 for u,v in [(0,C),(-4,C),(4,C),(0,53.),(-15.,53.),(0,79.),(-6,82.77)]:
    x,y=pos(u,v);note('h',u,v,str(h.hits(x,y)[:2])[:150])
if __name__=='__main__':
 s=openfile(buf/'轴线白审.blend');west(s);inspect(s);setlanes();check(s,'west')
