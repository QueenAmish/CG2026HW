from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe19 import *
import clip19 as clip
def collect():
 # Only collect original tree emitters and support terrain. Nothing is synthesized on the central lawn.
 s=openfile(TMP/'本地化.blend')
 f=read(TMP/'field.json')
 groups0=groups(s)
 trees=[];notes=[]
 for ix,z in enumerate(f):
    if not (any(st in z['name']for st in ('fig_forked','rounded_broadleaf','tall_broadleaf','open_canopy','small_dappled','林缘乔木'))or ix in (68,69,70,71)):continue
    o=s.objects.get(z['name'])
    if not o:continue
    pts=xyz(o)
    for i,(x,y,h) in enumerate(pts):
        if y<121 or y>246 or x< -43 or x>187 or within(x,y):continue
        if any(bool(a.data[i].value)for a in o.data.attributes if a.domain=='POINT' and ('hold'in a.name or 'guard'in a.name)):continue
        vals=o.data.attributes
        trees.append([ix,[x,y,h],list(vals['plant_scale'].data[i].vector),list(vals['plant_rotation'].data[i].vector),vals['plant_variant'].data[i].value])
 note('trees',len(trees))
 # North end, subtract the existing return bays of buildings 007,043 and 288.
 regions[:]=[(-43,121,-19,246),(-19,154,57,246),(57,121,96,246),(96,139,139,246),(139,184,187,246)]
 clip.edge=[[-43,121],[-19,121],[-19,154],[57,154],[57,121],[96,121],[96,139],[139,139],[139,184],[187,184],[187,246],[-43,246],[-43,121]]
 surf=[]
 for o in list(s.objects):
    if o.type!='MESH' or not (o.name.startswith('E+')or o.name.startswith('E-'))or not ('接地与绿地'in o.name or '地面道路与广场'in o.name):continue
    if not clip.cut_geo(o):continue
    m=o.data;v=xyz(o);m.calc_loop_triangles();f=np.empty((len(m.loop_triangles),3),'i')
    m.loop_triangles.foreach_get('vertices',f.ravel())
    tag='r19-background-%d.npz'%len(surf)
    np.savez(TMP/tag,v=v,f=f)
    surf.append([o.name,tag,'soil'if '绿地'in o.name else 'stone'])
    note('land',o.name,len(v),len(f))
    surf0=BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get())
    inv=o.matrix_world.inverted_safe()
    for n,(j,pt,_,_,_) in enumerate(trees):
        p=inv@Vector((pt[0],pt[1],pt[2]+.65));d=inv.to_3x3()@Vector((0,0,-1))
        hit=surf0.ray_cast(p,d,1.4)[0]
        if hit is None:continue
        delta=float((o.matrix_world@hit).z-pt[2])
        if abs(delta)<.38 and surf[-1][2]=='soil':notes.append((n,delta))
 best={}
 for k,diff in notes:
    if k not in best or abs(diff)<abs(best[k]):best[k]=diff
 for k,diff in best.items():trees[k][1][2]+=diff
 dump(TMP/'horizon.json',dict(trees=[trees[k]for k in best],ground=surf,source=len(trees),notes=notes))
 note('seated',len(best))
if __name__=='__main__':collect()
