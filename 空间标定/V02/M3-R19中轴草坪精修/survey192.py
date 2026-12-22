import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sites191 import *
NEW=D/'中轴草坪R19.2';NEW.mkdir(exist_ok=True)
target=NEW/'南校园_中央草坪R19.2.blend'
buf=TMP/'R192';buf.mkdir(exist_ok=True)
proof=QA/'R192';proof.mkdir(exist_ok=True)
old=read(TMP/'routes.json')
edge=np.array(old[3]['pts'])[:,:2]
U=np.array([N,E])
ax=(edge-S)@U.T
def off(t):
 return float(np.interp(t,ax[:,0],ax[:,1]))
def axis(t,u=0):return S+t*N+E*(off(t)+u)
def uv(p):return (np.asarray(p)[:,:2]-S)@U.T
def sweep(s,before=True):
 h=Surface(s)
 strips=[];src=collections.Counter();catalog={}
 for t in np.arange(-118,31.01,.45):
    q=[]
    for u in np.arange(-6.,6.01,.1):
        x,y=axis(t,u)
        z,k,o,i,slot=h.hit(x,y)
        q.append([u,z,k,o,i,slot])
        if k=='road' and abs(u)<3:
            src[o]+=1
            if o not in catalog:catalog[o]=[(j,m.name[:60])for j,m in enumerate(s.objects[o].data.materials)if m]
    strips.append([t,q])
 tag='before'if before else'after'
 dump(buf/(tag+'-cross.json'),strips)
 dump(buf/(tag+'-catalog.json'),catalog)
 note('surfaces',src.most_common(8))
 if not before:return
 trees=[];visited=collections.Counter()
 widths={}
 for o in s.objects:
    if o.type!='MESH':continue
    if o.get('r191_role')=='wood':
        k=o['r191_tree'];p=read(QA/'191实景树位.json')[k]['point'];trees.append([o.name,-1,p,True,k])
    if len(o.data.polygons) or o.get('r19_borrow')or o.get('r191_role'):continue
    if not (any(st in o.name for st in ('fig_forked','rounded_broadleaf','tall_broadleaf','open_canopy','small_dappled','林缘乔木'))or o.name.startswith(('R185 · 树群 2','林缘 · R17 ·'))):continue
    v=xyz(o)
    for i,pt in enumerate(v):
        if any(bool(a.data[i].value)for a in o.data.attributes if a.domain=='POINT' and ('hold'in a.name or 'guard'in a.name)):continue
        trees.append([o.name,i,pt,False,None])
 dump(buf/'stems.json',trees)
 for o in s.objects:
    if o.name not in catalog:continue
    m=o.data;v=xyz(o)
    m.calc_loop_triangles()
    f=np.empty((len(m.loop_triangles),3),'i');mi=np.empty(len(f),'i');idx=np.empty(len(f),'i')
    m.loop_triangles.foreach_get('vertices',f.ravel());m.loop_triangles.foreach_get('material_index',mi);m.loop_triangles.foreach_get('polygon_index',idx)
    file='flags%02d.npz'%len(widths)
    np.savez_compressed(buf/file,v=v,f=f,m=mi,i=idx)
    widths[o.name]=file
 dump(buf/'files.json',widths)
 note('written',len(widths),len(trees))
if __name__=='__main__':
 s=openfile(updated);sweep(s)
