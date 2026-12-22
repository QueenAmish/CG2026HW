import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from angles24 import *
from verify23 import bvh
from mathutils import Vector
def check():
 s=bpy.context.scene if "--mounted"in sys.argv else op(CAMPUS);s.view_layers[0].update();dg=bpy.context.evaluated_depsgraph_get()
 pts=np.load(WD24/'vegetation.npz')['p'][:,:3]
 delta=np.full(len(pts),99.)
 samples=read(WD24/'tour.json')
 q=np.concatenate([np.array(a['pts'])for a in samples])
 row=np.concatenate([np.full(len(a['pts']),i)for i,a in enumerate(samples)])
 road=np.full(len(q),-100.);obs=[];sky=np.full(len(q),-100.)
 for o in s.objects:
    if o.hide_render or o.type!='MESH' or o.get('r17_garden_role') or not len(o.data.polygons):continue
    k=str(cid(o))
    terrain=k.startswith('CAMPUS/TERRAIN/')or bool(o.get('r185_site'))
    surface=terrain or k.startswith(('R185/PAVE/','R186/AXIS/paving','CAMPUS/PAVE/','R182/FLAGS/','CAMPUS/R05/PAVING/','CAMPUS/R17/EXTRA/','R18/NETWORK/LINK/','R18/NETWORK/KERB/','R172/APPROACH/','R171/ROAD','R15/NORTH','R12/ROAD','R11/PAVING','CAMPUS/OPEN/','R18/NETWORK/WEST','R184/EDGE/','R15/CITY/'))
    shell=k.startswith(('R17/DISPLAY','SYSU/R172/','R18/BUILD','R186/AXIS','R185/129/'))or o.name.startswith(('R17_Out_','R172_Out_','YD.'))
    if not (surface or shell):continue
    corners=np.array([o.matrix_world@Vector(v)for v in o.bound_box]);lo=corners.min(0);hi=corners.max(0)
    def candidates(u):
        return np.flatnonzero(((u[:,:2]>lo[:2]-.0005)&(u[:,:2]<hi[:2]+.0005)).all(1))
    ip=candidates(pts)if terrain else []
    iq=candidates(q)
    if not len(ip)and not len(iq):continue
    b=bvh(o,dg)
    if b is None:continue
    for j in ip:
        x,y,z=pts[j];h=b.ray_cast((x,y,z+.35),(0,0,-1),.7)[0]
        if h:delta[j]=min(delta[j],abs(z-h.z))
    for j in iq:
        x,y,z=q[j]
        if surface:
            h=b.ray_cast((x,y,z+.65),(0,0,-1),1.3)[0]
            if h:road[j]=max(road[j],h.z)
        if shell:
            h=b.ray_cast((x,y,147.),(0,0,-1),147.)[0]
            if h:sky[j]=max(sky[j],h.z)
            h=b.ray_cast((x,y,z+2.10),(0,0,-1),1.977)[0]
            if h:obs.append([int(row[j]),int(j),k,round(h.z-z,3)])
    del b
 np.savez_compressed(WD24/'supports.npz',delta=delta,road=road,sky=sky,q=q,row=row)
 print('plants',len(pts),'bad',sum(delta>.003),sum(delta>.03),np.round(pts[delta>.003][:3],2),flush=True)
 print('walk',len(q),'roadgap',int((road<0).sum()),'drift',int((abs(road-q[:,2])>.06).sum()),'obs',len(obs),obs[:5],flush=True)
 write(CHECK24/'实地表复核.json',dict(root_count=len(pts),root_over3mm=int(sum(delta>.003)),root_over3cm=int(sum(delta>.03)),root_peak=float(delta.max()),checks=len(q),miss=np.flatnonzero(road<0).tolist(),off=np.flatnonzero(abs(road-q[:,2])>.06).tolist(),obstructions=obs,under_roof=int((sky>q[:,2]+2.1).sum())))
check()
