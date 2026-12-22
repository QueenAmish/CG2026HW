import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from grass21 import *
from aerial172 import *
from grass21 import SCENE,VIS21,WORK21
SAMPLE=VIS21
TEMP=WORK21
CAM['校园总览']=([5.,-22.,17.],[.17,-1.,1.81],1810.,2280,1830)
# Derived from aerial172 for an effective material check before rasterizing.
def run(base,k,prefix,ss=2,exact=False):
    t0=time.time()
    bpy.ops.wm.open_mainfile(filepath=str(base),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    s.view_layers[0].update();dg=bpy.context.evaluated_depsgraph_get()
    centre,eye,span,w,h=CAM[k];W=w*ss;H=h*ss;sw=min(6688,max(W,H)+896)
    cam=frame(centre,eye,W,H,span/W);sun=frame(centre,[-.53,-.69,1.04],sw,sw,(max(span,span*h/w)*1.42+90.)/sw)
    D.setup(W,H,sw,cam.ctypes.data,sun.ctypes.data,.84)
    atlas=sports_reference()
    track={};records={};counter=Counter();idx=0
    def send(q,mat,ident):
        vs,fs,mi,cols=q
        xq=np.ascontiguousarray(mat.reshape(-1,4,3),'f')
        D.feed(len(vs),len(fs),len(xq),vs.ctypes.data,fs.ctypes.data,mi.ctypes.data,cols.ctypes.data,len(cols),xq.ctypes.data,ident)
        counter['triangle_visits']+=len(fs)*len(xq)
    def visible(mat,extent):
        if span>=1520.:return np.ones(len(mat),bool)
        p=mat[:,3,:]@cam[:3].T+cam[3]
        b=extent*W/span
        return (p[:,0]>=-b)&(p[:,0]<=W+b)&(p[:,1]>=-b)&(p[:,1]<=H+b)
    sky=set(o for c in s.collection.children if '日照' in c.name or '远岸' in c.name for o in c.all_objects)
    def fmt(M):
        r=np.asarray(M,dtype='f')
        return np.hstack([r[:3,:3].ravel(),r[:3,3]]).reshape(4,3)
    for o in s.objects:
        if o.hide_render or o.type!='MESH'or o in sky:continue
        if not o.visible_get()and o.hide_viewport:continue
        if '矮茬实际承托'in o.name:continue
        ev=o.evaluated_get(dg)
        if not ev.data or not len(ev.data.polygons):continue
        M=fmt(ev.matrix_world)
        bbox=np.asarray(ev.bound_box,'f')@M[:3].T+M[3]
        if np.ptp(bbox,axis=0).max()>3100:continue
        xy=bbox@cam[:2].T+cam[3,:2]
        ex=42.*W/span
        if np.any(xy.max(0)<-ex)or np.any(xy.min(0)>np.array([W,H])+ex):continue
        q=mesh_data(ev.data)
        if q and ev.material_slots:
            # Resolve the OBJECT link first. A mesh can be shared by distinct material assignments.
            cols=np.asarray([color(slot.material)for slot in ev.material_slots],np.uint32)
            if len(q[3])==len(cols):q=(*q[:3],cols)
        if not q:continue
        idx+=1;records[idx]=(cid(o),code(o),o.name)
        send(q,M,idx);counter['scene_mesh']+=1
    print('structures',counter,round(time.time()-t0,3),flush=True)
    # Bounded batches. Terminal leaf transforms are collected from evaluated geometry nodes.
    groups={};skip=set();packsize=2048;material_keys={}
    def flush(v):
        n=v[1]
        if not n:return
        a=v[0][:n];flags=visible(a,45.)
        if np.any(flags):send(v[2],a[flags],v[3]);counter['instances_in_frame']+=int(flags.sum())
        v[1]=0
    for oi in dg.object_instances:
        if not oi.is_instance:continue
        o=oi.object
        if o.type!='MESH'or not o.data or not len(o.data.polygons):continue
        par=oi.parent
        if par and par.hide_render:continue
        oid=o.original.as_pointer()
        if oid not in material_keys:
            material_keys[oid]=any(sl.link=='OBJECT'for sl in o.material_slots)
        key=(o.data.as_pointer(),oid) if material_keys[oid] else o.data.as_pointer()
        if key in skip:continue
        v=groups.get(key)
        if v is None:
            if span>=200 and (('草叶和林下地被'in (par.name if par else '')) or '矮茬实际承托'in (par.name if par else '')):
                skip.add(key);continue
            q=mesh_data(o.data,subpixel=span>285 and not exact)
            if not q:skip.add(key);continue
            if isinstance(key,tuple)and len(q[3])==len(o.material_slots):
                q=(*q[:3],np.asarray([color(sl.material)for sl in o.material_slots],np.uint32))
            idx+=1;records[idx]=('DEPGRAPH','',o.data.name)
            use=packsize if '枝叶'in o.data.name else 128
            v=[np.empty((use,4,3),'f'),0,q,idx]
            groups[key]=v
        a=v[0][v[1]];M=oi.matrix_world
        a[0]=M[0][:3];a[1]=M[1][:3];a[2]=M[2][:3];a[3]=M.translation
        v[1]+=1;counter['instance_seen']+=1
        if v[1]==len(v[0]):flush(v)
    for v in groups.values():flush(v)
    print('instances',counter,round(time.time()-t0,3),flush=True)
    picture=np.empty((H,W,3),'u1');height=np.empty((H,W),'f');owner=np.empty((H,W),'u4')
    D.finish(picture.ctypes.data,height.ctypes.data,owner.ctypes.data)
    vis,cnt=np.unique(owner,return_counts=True);presence={int(i):int(n)for i,n in zip(vis,cnt)}
    if ss!=1:picture=np.rint(np.mean(picture.reshape(h,ss,w,ss,3),axis=(1,3),dtype='f')).astype('u1')
    out=prefix+'_'+k
    save_png(SAMPLE/(out+'.png'),picture)
    write(SAMPLE/(out+'.json'),dict(scene=base.name,scene_sha=digest(base),projection=CAM[k],view_matrix=cam,
        source='保存版独立禁脚本打开，依赖图实面及实例世界矩阵。优先读取对象有效材质的视口漫反射色，太阳及环境遮蔽用于几何判读。远距不绘草簇和细粒，末级小枝按本簇支撑点凸壳取样。近景按实际细枝读取。未作照片合成。',exact_branchlets=exact or span<=285,ss=ss,
        visits=dict(counter),objects_visible=len(vis)-1,elapsed_s=round(time.time()-t0,3),image_sha=digest(SAMPLE/(out+'.png'))))
    # Retain a click-through owner lookup for fault finding.
    rows={i:[*r,presence[i]]for i,r in records.items()if i in presence}
    write(TEMP/(out+'_owners.json.gz'),rows)
    np.savez_compressed(TEMP/(out+'_id.npz'),owner=owner[::ss,::ss],height=np.rint(height[::ss,::ss]*100).astype('i'))
    print('recorded',out,len(rows),round(time.time()-t0,3),flush=True)

if __name__=='__main__':run(SCENE,'校园总览','R183',2)
