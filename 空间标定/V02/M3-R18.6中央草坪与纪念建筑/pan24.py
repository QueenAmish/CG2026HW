import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from axis24 import *
PRE=PIC
sys.path.insert(0,str(OLD))
from views import AREAS
HOST=CAMPUS
ROOTC=ROOT24
AREAS=[*AREAS,('校园全图',[5.,-22.,17.],[.17,-1.,1.81],1810.)]
import aerial172 as A
from aerial172 import D,mesh_data,color,frame,sports_reference,save_png
import time,numpy as np
from collections import Counter
def main():
 t=time.time()
 a=sys.argv[sys.argv.index('--')+1:]
 selected=[AREAS[int(i)-1]for i in (['2','3','5','9'] if a==['5','9'] else a)]if a else AREAS
 assert digest(CAMPUS)==read(OUT24/'复核/重开/0.json')['sha256']
 bpy.ops.wm.open_mainfile(filepath=str(HOST),load_ui=False,use_scripts=False)
 s=bpy.context.scene
 s.view_layers[0].update();dg=bpy.context.evaluated_depsgraph_get()
 print('opened',len(s.objects),len(bpy.data.libraries),flush=True)
 assert len(bpy.data.libraries)==129 and not any(q.is_missing for q in bpy.data.libraries)
 def fmt(M):
    r=np.asarray(M,dtype='f');return np.vstack((r[:3,:3],r[:3,3])).reshape(4,3)
 sky=set(o for c in s.collection.children if '日照' in c.name or '远岸' in c.name for o in c.all_objects)
 bodies=[]
 for ob in s.objects:
    if ob.type!='MESH' or ob in sky or ob.hide_render or (ob.hide_viewport and not ob.visible_get()):continue
    if '矮茬实际承托'in ob.name or ob.get('component_id')=='R183/TURF':continue
    ev=ob.evaluated_get(dg)
    if not ev.data or not len(ev.data.polygons):continue
    M=fmt(ev.matrix_world)
    corners=np.asarray(ev.bound_box,'f')@M[:3].T+M[3]
    if np.ptp(corners,axis=0).max()>3100:continue
    bodies.append((ob,M.reshape(1,4,3),np.r_[corners.min(0),corners.max(0)]))
 print('structure',len(bodies),time.time()-t,flush=True)
 groups={};mcache={};skip=set();n=0;batches=[]
 def flush(w):
    if w[1]:
        batches.append((w[2],w[0][:w[1]].copy()));w[1]=0
 for item in dg.object_instances:
    if not item.is_instance:continue
    o=item.object
    if o.type!='MESH'or not o.data or not len(o.data.polygons):continue
    par=item.parent
    if par and par.hide_render:continue
    oid=o.original.as_pointer()
    if oid not in mcache:mcache[oid]=any(sl.link=='OBJECT'for sl in o.material_slots)
    key=(o.data.as_pointer(),oid)if mcache[oid]else o.data.as_pointer()
    if key in skip:continue
    w=groups.get(key)
    if w is None:
        if par and ('草叶和林下地被'in par.name or '矮茬实际承托'in par.name):skip.add(key);continue
        q=mesh_data(o.data,subpixel=True)
        if not q:skip.add(key);continue
        if isinstance(key,tuple)and len(o.material_slots)==len(q[3]):q=(*q[:3],np.asarray([color(sl.material)for sl in o.material_slots],np.uint32))
        w=[np.empty((1024 if '枝叶'in o.data.name else 128,4,3),'f'),0,q]
        groups[key]=w
    u=w[0][w[1]];M=item.matrix_world
    u[0]=M[0][:3];u[1]=M[1][:3];u[2]=M[2][:3];u[3]=M.translation
    n+=1;w[1]+=1
    if w[1]==len(w[0]):flush(w)
 for w in groups.values():flush(w)
 print('instances',n,len(batches),time.time()-t,flush=True)
 def send(q,m,i):
    v,f,mi,c=q
    x=np.ascontiguousarray(m,dtype='f')
    D.feed(len(v),len(f),len(m),v.ctypes.data,f.ctypes.data,mi.ctypes.data,c.ctypes.data,len(c),x.ctypes.data,i)
 for name,centre,eye,span in selected:
    w,h,ss=(1440,960,2)if span<1000 else (2280,1830,2);W=w*ss;H=h*ss;sw=5512
    cam=frame(centre,eye,W,H,span/W);sun=frame(centre,[-.53,-.69,1.04],sw,sw,(span*1.48+110.)/sw)
    D.setup(W,H,sw,cam.ctypes.data,sun.ctypes.data,.84)
    atlas=sports_reference()
    R=cam[:2].T
    idx=0;total=0
    for ob,M,corn in bodies:
        center=(corn[:3]+corn[3:])/2
        offset=(corn[3:]-corn[:3])*.5@np.abs(R)
        at=center@R+cam[3,:2]
        if (at+offset<(-55*W/span)).any()or(at-offset>[W+55*W/span,H+55*W/span]).any():continue
        ev=ob.evaluated_get(dg);q=mesh_data(ev.data)
        if not q:continue
        if len(ev.material_slots)==len(q[3]):q=(*q[:3],np.asarray([color(sl.material)for sl in ev.material_slots],np.uint32))
        idx+=1;send(q,M,idx)
    count=idx
    for q,x in batches:
        screen=x[:,3,:]@R+cam[3,:2]
        keep=(screen[:,0]>=-W*45/span)&(screen[:,0]<=W*(1.+45/span))&(screen[:,1]>=-W*45/span)&(screen[:,1]<=H+W*45/span)
        if not np.any(keep):continue
        idx+=1;total+=int(keep.sum());send(q,x[keep],idx)
    pic=np.empty((H,W,3),'u1');height=np.empty((H,W),'f');owner=np.empty((H,W),'u4')
    D.finish(pic.ctypes.data,height.ctypes.data,owner.ctypes.data)
    pic=np.rint(np.mean(pic.reshape(h,ss,w,ss,3),axis=(1,3),dtype='f')).astype('u1')
    out=PRE/(name+'_更新.png')
    save_png(out,pic)
    write(PRE/(name+'_更新.json'),dict(model=HOST.name,hash=digest(HOST),title=name,camera=[centre,eye,span,w,h],matrix=cam,structure=count,instances=total,hash_image=digest(out),mode='从 R18.6 总图读取对象材质代表色、网格和实际实例变换。正交视图，2× 超采样。远处枝梢简化，近地细草按距离退出。'))
    print(name,count,total,round(time.time()-t,2),flush=True)
    del pic,height,owner
if __name__=='__main__':main()
