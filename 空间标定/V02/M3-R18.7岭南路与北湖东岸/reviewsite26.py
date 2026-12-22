import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame26 import *
from verify23 import bvh
from mathutils import Vector
import runpy
sys.path.insert(0,str(SCHOOLS/'共享'))
import check_model
def inspect(i,s):
 dg=bpy.context.evaluated_depsgraph_get()
 footprint=read(CHECK/'院落装配.json')['objects'];obs={str(cid(o)):o for o in s.objects}
 sites={k:bvh(obs['R188/COURT/'+k],dg)for k in ['court','paths','kerb','forecourt','bed']}
 surfaces=[]
 for key in ['CAMPUS/TERRAIN/0/2/0','CAMPUS/TERRAIN/1/2/0','CAMPUS/TERRAIN/0/2/0/R17-LAKE']:
    if key in obs:surfaces.append(bvh(obs[key],dg))
 def z(q,t):
    return max((h.z for tree in t if (h:=tree.ray_cast((q[0],q[1],20),(0.,0.,-1.),24.)[0])),default=-100.)
 traces=[];r=read(CHECK/'踏面预审.json')
 for line in r:
    hits=np.array([z(q,sites.values()) for q in line['axis']])
    d=abs(hits-line['z'])
    traces.append(dict(key=line['entry'],offset=line['lateral'],n=len(hits),error=float(max(d)),dz=float(np.max(abs(np.diff(hits)))),height0=float(hits[0]),missing=int((hits<0).sum())))
 print('trace',len(traces),max(a['error']for a in traces),max(x['dz']for x in traces),flush=True)
 assert max(a['error']for a in traces)<.013 and max(a['dz']for a in traces)<.022
 p=np.load(DATA/'plants.npz')['p'][:,:3]
 h=np.array([z(x,surfaces)for x in p]);d=np.abs(h-p[:,2])
 print('garden',len(p),d.max(),sum(d>.003),'worst',p[d.argmax()],flush=True)
 near={k:bvh(obs['R188/COURT/'+k],dg)for k in ['liner','water','rim']}
 pool=read(CHECK/'庭院水池.json');q=np.array(pool['center'])
 probes=np.array([q+[np.cos(a)*r,np.sin(a)*r]for a in np.arange(32)*np.pi/16 for r in (.6,1.9,3.88)])
 surface=np.array([z(a,[near['water']])for a in probes]);clearance=surface-np.array([z(a,surfaces)for a in probes])
 print('basin',surface.min(),surface.max(),clearance.min(),flush=True)
 assert min(clearance)>.01 and np.ptp(surface)<.001
 hall={o.get('component_id'):o for group in ('R172_Out_000286','R172_In_000286')for o in bpy.data.collections[group].all_objects if o.type=='MESH'}
 check=check_model.validate_routes(read(B29/'model.json'),hall,dg)
 supports=0
 for row in read(REPORT/'286外阶扶手.json'):
    base=hall[row['key']];mesh=bvh(base,dg)
    for p0 in row['supports']:
        s0=mesh.ray_cast(Vector(p0)+Vector((0,0,.053)),Vector((0,0,-1)),.102)[0];assert s0 is not None and abs(s0.z-p0[2])<.01,(row,p0,s0)
        supports+=1
 print('stairs',check,supports,flush=True)
 result=dict(i=i,assembly=digest(FILES[i]),samples=traces,plants=len(p),over3mm=int((d>.003).sum()),max_root_error=float(d.max()),where=p[d.argmax()].tolist(),water_clearance=float(min(clearance)),level_range=float(np.ptp(surface)),handrails=supports,walk=check)
 write(CHECK/('复验%d.json'%i),result)
 assert d.max()<.003
if __name__=='__main__':
 i=int(sys.argv[-1])
 r=runpy.run_path(str(EXT/'独立复核.py'))['run'](i)
 inspect(i,bpy.context.scene)
 write(EXT/'复核/重开'/f'{i}.json',r)
 print('verified 188',i,flush=True)
