from pathlib import Path
import sys,numpy as np,bpy,math,collections
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base19 import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
S=np.array([53.63302785,-1.35117353]);P=np.array([66.86174555,80.35397017])
N=(P-S)/np.linalg.norm(P-S);E=np.array([N[1],-N[0]])
def pxy(u,v):return S+E*u+N*v
def xyz(o):
 m=o.data
 v=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',v.ravel())
 a=np.array(o.matrix_world)
 return v@a[:3,:3].T+a[:3,3]
def groups(s):return {o:c.name for c in s.collection.children for o in c.all_objects}
class Surface:
 def __init__(self,s):
    self.sources=[];self.groups=g=groups(s);self.dg=bpy.context.evaluated_depsgraph_get()
    for o in s.objects:
        if o.type!='MESH'or o.hide_render or not o.data.polygons:continue
        k=key(o)
        area=g.get(o,'')
        if '地表与附属' in area:
            if any(x in o.name for x in ['园灯','路灯','树灯','花木','树池','腐屑','灌木','灯具','树皮','灯槽']):continue
            kind='soil' if ('接地与绿地'in o.name or '草肩'in o.name or '绿边还原'in o.name)else 'road'
        elif k in ('R186/AXIS/terrace','R186/AXIS/paving','R186/AXIS/platform')or k.startswith('R187/ENTRY/000005'):kind='paving'
        elif pid(o)==5 and any(t in o.name.lower() for t in ['floor','slab','entry','stair','step','landing','corridor','地板','踏步','地坪','平台','楼板','地面']):kind='room'
        else:continue
        b=bounds(o)
        if b[2]>23:continue
        self.sources.append((o,kind,b,None))
    self.tris={};self.index={}
    for a in self.sources:
        o,k,b,_=a
        for x in range(int(b[0]//6),int(b[3]//6)+1):
            for y in range(int(b[1]//6),int(b[4]//6)+1):self.index.setdefault((x,y),[]).append(a)
 def hits(self,x,y,top=22.,low=11.,only=None):
    results=[];p=Vector((x,y,top))
    for o,k,b,_ in self.index.get((int(x//6),int(y//6)),()):
        if only and k not in only:continue
        if b[2]>top or b[5]<low or x<b[0]or x>b[3]or y<b[1]or y>b[4]:continue
        if o not in self.tris:
            inv=o.matrix_world.inverted_safe()
            self.tris[o]=(BVHTree.FromObject(o,self.dg),inv,inv.to_3x3()@Vector((0,0,-1)))
        tree,m,d=self.tris[o]
        co,no,i,dist=tree.ray_cast(m@p,d,top-low+1.)
        if co is None:continue
        z=float((o.matrix_world@co).z)
        if z<low:continue
        slot=o.data.polygons[i].material_index if i<len(o.data.polygons)else -1
        results.append((z,k,o.name,i,slot))
    return sorted(results,reverse=True)
 def hit(self,*a,**kw):
    h=self.hits(*a,**kw)
    return h[0]if h else (-100,'missing','-',-1,-1)
def sections(s,surf):
 out={}
 rows=read('evidence.json')['links']
 a=np.array(rows[0]['start']);b=np.array(rows[0]['end'])
 legs={'east':(a,(b-a)/np.linalg.norm(b-a),-1.8,11.2,.56),'north':(S,N,3.18,29,.49),'ting':(P,N,-12.3,12.3,.59),'west':(S,E,-23.,-6.77,.42),'eastStone':(S,E,6.78,23,.42)}
 for k,(p,v,st,en,offset)in legs.items():
    u=np.array((v[1],-v[0]))
    for off in [-offset,0,offset]:
        rows=[]
        for t in np.arange(st,en,.055):
            x,y=p+v*t+off*u;z,c,o,idx,mi=surf.hit(x,y,19.84 if k=='east'else 20.1)
            rows.append((round(t,4),x,y,z,c,o,idx,mi))
        hit=np.array([v[3] for v in rows]);j=np.abs(np.diff(hit))
        out[k+'/'+str(off)]=dict(missing=int(sum(hit<0)),soil=sum(v[4]=='soil'for v in rows),peak=float(j.max()),worst=rows[int(j.argmax())][:6],count=len(hit),trace=rows)
 return out
def run(p,tag):
 s=openfile(p);g=groups(s)
 note('start',tag,len(s.objects),len(bpy.data.libraries))
 h=Surface(s);note('surfaces',len(h.sources))
 dump(TMP/(tag+'-surfaces.json'),[[k,o.name,key(o),b,[x.name if x else ''for x in o.data.materials]]for o,k,b,_ in h.sources])
 a=sections(s,h);dump(TMP/(tag+'-sections.json'),a)
 sample={k:{u:v for u,v in row.items()if u!='trace'}for k,row in a.items()}
 for k,r in sample.items():
    if '/0' in k:note(k,r['missing'],r['soil'],round(r['peak'],4),r['worst'][5][:24])
 dump(QA/(tag+'-三线剖面.json'),sample)
 trees=[];seen=collections.Counter();num=0;outside=[];flags=[];anchors={}
 for o in s.objects:
    if o.type!='MESH':continue
    i=pid(o);k=key(o);b=bounds(o)
    if i in targets:seen[i]+=1
    if k.startswith('R186/AXIS/')or i in [129,5,14] and len(o.data.polygons)>20000:
        A=xyz(o);v=A[[0,len(A)//2,-1]]
        anchors[k]=dict(points=v,n=len(A),bounds=b)
    if o.data.polygons:num+=len(o.data.polygons)
    if not o.data.polygons and len(o.data.vertices):
        v=xyz(o)
        if '林木' in g.get(o,''):
            trees.append([o.name,k,len(v),[q.name for q in o.data.attributes],list(o.keys())[:8]])
        continue
    if i==5 and b[2]<19.65 and b[5]>17.8 and b[3]>25. and b[0]<35. and b[1]<46. and b[4]>39.:flags.append([o.name,k,b])
    if i not in targets and not hit(b):outside.append([o.name,b])
 dump(TMP/(tag+'-plants.json'),trees);dump(TMP/(tag+'-entry.json'),flags)
 dump(QA/(tag+'-控制点.json'),anchors)
 dump(QA/(tag+'-重开.json'),dict(scene=s.name,file=p.name,sha256=sha(p),objects=len(s.objects),parts=dict(seen),faces=num,unpacked=[x.name for x in bpy.data.images if x.source=='FILE' and not x.packed_file],libraries=[l.filepath for l in bpy.data.libraries],missing=[q.name for q in bpy.data.objects if q.is_missing],outside=outside,bad_modifier=[o.name for o in s.objects for q in o.modifiers if q.type=='NODES'and not q.node_group]))
 note('inventory',len(anchors),len(seen),num,len(outside))
if __name__=='__main__':
 tag=sys.argv[-1]
 run(local if tag=='before'else final,tag)
