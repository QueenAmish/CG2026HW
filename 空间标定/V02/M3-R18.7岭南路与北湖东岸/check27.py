import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sector27 import *
from verify23 import bvh
from mathutils import Vector
sys.path.insert(0,str(SCHOOLS/'共享'))
import check_model,runpy
def validate_trade(scene,i):
 dg=bpy.context.evaluated_depsgraph_get();results={}
 for code in ['000133','000275']:
    model=read(RELEASE/'复核/园东与西片'/code/'model.json')
    ob={str(cid(o)):o for c in ('R172_Out_'+code,'R172_In_'+code)for o in bpy.data.collections[c].all_objects if o.type=='MESH'}
    result=check_model.validate_routes(model,ob,dg)
    results[code]=result
    print('route',code,result,flush=True)
 write(TRACE/('商服通行%d.json'%i),results)
 return results
def proof(scene,i):
 q=read(RELEASE/'复核/英东南/model.json')
 by={str(cid(o)):o for o in scene.objects}
 group={str(cid(o)):o for c in ['R172_In_000103','R172_Out_000103']for o in bpy.data.collections[c].all_objects if o.type=='MESH'}
 mesh=bpy.context.evaluated_depsgraph_get()
 class Ground:
    def __init__(self,o):self.o=o
    def get(self,k):return 'support' if k=='walk_role' else self.o.get(k)
    def evaluated_get(self,g):return self.o.evaluated_get(g)
 cards=group.copy();top=[]
 for k in ['CAMPUS/TERRAIN/1/-2/0','CAMPUS/TERRAIN/2/-2/0','CAMPUS/TERRAIN/1/-2/1','CAMPUS/TERRAIN/2/-2/1','R18/NETWORK/KERB/160','R18/NETWORK/KERB/170','R182/FLAGS/paths/0281']:
    cards[k]=Ground(by[k]);top.append((k,bvh(by[k],mesh)))
 top.append(('patch',bvh(group['219/site.patch'],mesh)))
 route=check_model.validate_routes(q,cards,mesh)
 print('test',route,flush=True)
 core=np.array(q['site_display']['building_void_world_xy'])
 a=core[0];u=core[1]-a;length=np.linalg.norm(u);u=u/length;v=np.array([-u[1],u[0]])
 def hit(p):
    xy=(float(p[0]),float(p[1]),23)
    return max([(r[0].z,k)for k,t in top if (r:=t.ray_cast(xy,(0,0,-1),16.))[0]],default=(-99,''))
 checker=[hit(a+t*u+h*v)for t in np.arange(.1,length-.1,.29)for h in [1.26,3.05,4.11,5.34,6.6,7.84]]
 border=np.array(q['site_display']['mask_world_xy']);rec=[]
 for j,(b,e) in enumerate(zip(border,border[1:])):
    d=e-b;L=np.linalg.norm(d);n=np.array([-d[1],d[0]])/L
    ts=np.arange(.022,L-.022,.168)
    inner=[hit(b+t/L*d+.025*n)for t in ts];outer=[hit(b+t/L*d-.025*n)for t in ts]
    err=np.array([abs(x[0]-y[0])for x,y in zip(inner,outer)]);worst=int(np.argmax(err))
    rec.append(dict(edge=j,count=len(ts),peak=float(err[worst]),pos=b+ts[worst]/L*d,miss=sum(x[0]<0 or y[0]<0 for x,y in zip(inner,outer)),owners=[inner[worst],outer[worst]]))
 audit=dict(total=len(checker),intrusion=sum(x[0]>0 for x in checker),contact=rec,walk=route)
 write(TRACE/f'试验厅场地{i}.json',audit)
 print('hall',len(checker),audit['intrusion'],[(k['peak'],k['miss'])for k in rec],flush=True)
 assert audit['intrusion']==0 and max(v['peak'] for v in rec)<.031 and sum(k['miss']for k in rec)==0
if __name__=='__main__':
 i=int(sys.argv[-1])
 rec=runpy.run_path(str(RELEASE/'独立复核.py'))['run'](i)
 proof(bpy.context.scene,i)
 rec['trade_routes']=validate_trade(bpy.context.scene,i)
 write(RELEASE/'复核/重开'/f'{i}.json',rec)
 print('passed 189',i,flush=True)
