"""Metric raster review of the actual reopened campus. The visible owner is a scene object,
never an image layer. Evaluated instancing, editable academic mass context and 2x supersampling.
Use diagnostic diffuse colours rather than texture baking. No scene changes are saved."""
from pathlib import Path
import bpy,sys,numpy as np,time,ctypes as ct,struct,zlib,os,re
from collections import defaultdict,Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from ground17 import pull
D=ct.CDLL(str(ROOT/'atelier172.dll'))
D.setup.argtypes=[ct.c_int]*3+[ct.c_void_p]*2+[ct.c_float]
D.feed.argtypes=[ct.c_int]*3+[ct.c_void_p]*4+[ct.c_int,ct.c_void_p,ct.c_uint]
D.finish.argtypes=[ct.c_void_p]*3
for k in ['setup','feed','finish']:getattr(D,k).restype=None
TARGET=REV/'南校园_核心连续总图R17.2.blend'
SAMPLE=STATIC/'总图与原位复核'
SAMPLE.mkdir(parents=True,exist_ok=True)
CAM={
 'school':([6.,-33.,19.],[.254,-1.,1.56],2010.,1984,1544),
 'core':([190.,-3.,19.],[.155,-1.,1.55],1395.,1728,1596),
 'over':([144.,-24.,18.],[.003,-.002,1.],1290.,1520,1710),
 'walk':([218.,159.,18.],[.81,-1.,.96],382.,1760,1152),
 'courts':([355.,242.,18.],[-.58,1.,.95],259.,1704,1080),
 'houses':([228.,245.,18.],[.8,-1.,.8],188.,1512,1044),
 'west':([127.,138.,18.],[-1.28,-.84,.81],83.,1512,972),
 'slope':([672.,-157.,15.],[-.4,-1.,.92],143.,1536,1024),
 'axis':([63.,40.,18.],[.26,-1.,.91],586.,1728,1250),
 'north':([215.,423.,15.],[-.79,-1.,.89],589.,1712,1212),
 'east':([536.,153.,14.],[.37,-1.,1.16],560.,1712,1200),
 'south':([7.,-416.,14.],[-.31,-1.,1.16],586.,1712,1200),
}
def unit(v):return np.asarray(v)/np.linalg.norm(v)
def frame(o,d,w,h,pitch):
    d=unit(d);r=unit(np.cross([0,0,1],d));v=unit(np.cross(r,d))
    if np.linalg.norm(d[:2])<.02:r=unit(np.cross(d,[0,-1.,0]));v=unit(np.cross(r,d))
    a=np.asarray([r/pitch,v/pitch,d])
    return np.ascontiguousarray(np.vstack((a,np.array([(w-1)*.5,(h-1)*.5,0])-a@o)),dtype='f')
def save_png(path,a):
    h,w,_=a.shape
    def pkt(tag,buf):return struct.pack('>I',len(buf))+tag+buf+struct.pack('>I',zlib.crc32(tag+buf)&0xffffffff)
    scan=np.zeros((h,w*3+1),np.uint8);scan[:,1:]=a.reshape(h,-1)
    with open(path,'wb')as stream:
        stream.write(b'\x89PNG\r\n\x1a\n'+pkt(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+pkt(b'IDAT',zlib.compress(scan.tobytes(),5))+pkt(b'IEND',b''))
def srgb(x):return round(255*min(1.,max(0.,(x*12.92 if x<=.0031308 else 1.055*x**(1/2.4)-.055))))
def sports_reference():
    candidates=[m for m in bpy.data.materials if m.get('r17_sport_atlas_extent_xy')]
    if not candidates:return None
    m=candidates[0];bounds=m['r17_sport_atlas_extent_xy']
    tex=next(n.image for n in m.node_tree.nodes if n.bl_idname=='ShaderNodeTexImage'and n.image and n.image.colorspace_settings.name=='sRGB')
    w,h=tex.size[:];v=np.empty((h,w,4),dtype='f')
    tex.pixels.foreach_get(v.ravel());assert v.max()>.18
    D.bind_court.argtypes=[ct.c_void_p,ct.c_int,ct.c_int]+[ct.c_float]*4;D.bind_court.restype=None
    D.bind_court(v.ctypes.data,w,h,*list(bounds));return v
def color(m):
    if not m:return 0xd1c6b7
    k=m.name.lower()
    rgb=list(m.diffuse_color[:3])
    tag=0
    if any(t in k for t in ['叶面','叶背','树叶','枝叶','嫩叶','· 叶 ','叶丛','leaflet','叶正','叶反','羽片','叶绿','阔叶']):tag=1
    elif any(t in k for t in ['水面','湖水','水平水','水体','珠江 · 水','湖面','水域','池中水','池水','水纹']):tag=2
    elif any(t in k for t in ['土草过渡','草坪和绿地','背景地表']):tag=3
    if m.get('r17_sport_atlas_extent_xy'):tag=4
    r,g,b=[srgb(x)for x in rgb];return (tag<<24)+(r<<16)+(g<<8)+b
def mesh_data(m,subpixel=False):
    xyz=pull(m.vertices,'co','f',3)
    if not len(xyz)or not len(m.polygons):return None
    cols=np.asarray([color(v)for v in m.materials]or[0xbfb8ad],np.uint32)
    # For airborne overviews alone, use an envelope of the repeated sub-pixel leafy branch.
    # Each terminal cluster uses its own original 3D support vertices and complete transform.
    if subpixel and '枝叶' in m.name and len(xyz)>400:
        from mathutils import Vector
        from mathutils.geometry import convex_hull_2d
        dirs=np.array([[1,0,0],[0,1,0],[0,0,1],[-1,0,0],[0,-1,0],[0,0,-1],
                         [1,1,1],[-1,-1,1],[1,-1,-1],[-1,1,-1],[1,-1,1],[-1,1,1],[-1,-1,-1],[1,1,-1]])
        pts=np.unique(np.argmax(xyz@dirs.T,axis=0))
        # Build the hull without generating Blender datablocks.
        import bmesh
        bm=bmesh.new();vs=[bm.verts.new(p)for p in xyz[pts]]
        bmesh.ops.convex_hull(bm,input=vs,use_existing_faces=False)
        bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.verts.index_update()
        v=np.array([tuple(x.co)for x in bm.verts],'f')
        f=np.asarray([tuple(t.index for t in x.verts)for x in bm.faces],'i');bm.free()
        if len(f)>3:
            look=np.where(np.arange(len(f))%5==0,min(len(cols)-1,2),min(len(cols)-1,1)).astype('i')
            return (v,f,look,cols)
    m.calc_loop_triangles()
    tris=pull(m.loop_triangles,'vertices','i',3)
    mi=pull(m.loop_triangles,'material_index','i')
    if not len(mi):return None
    return xyz,tris,mi,cols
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
        if not q:continue
        idx+=1;records[idx]=(cid(o),code(o),o.name)
        send(q,M,idx);counter['scene_mesh']+=1
    print('structures',counter,round(time.time()-t0,3),flush=True)
    # Bounded batches. Terminal leaf transforms are collected from evaluated geometry nodes.
    groups={};skip=set();packsize=2048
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
        key=o.data.as_pointer()
        if key in skip:continue
        v=groups.get(key)
        if v is None:
            if span>=200 and (('草叶和林下地被'in (par.name if par else '')) or '矮茬实际承托'in (par.name if par else '')):
                skip.add(key);continue
            q=mesh_data(o.data,subpixel=span>285 and not exact)
            if not q:skip.add(key);continue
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
        source='保存版独立禁脚本打开，依赖图实面及实例世界矩阵。材质取视口漫反射色，太阳及环境遮蔽用于几何判读。远距不绘草簇和细粒，末级小枝按本簇支撑点凸壳取样。近景按实际细枝读取。未作照片合成。',exact_branchlets=exact or span<=285,ss=ss,
        visits=dict(counter),objects_visible=len(vis)-1,elapsed_s=round(time.time()-t0,3),image_sha=digest(SAMPLE/(out+'.png'))))
    # Retain a click-through owner lookup for fault finding.
    rows={i:[*r,presence[i]]for i,r in records.items()if i in presence}
    write(TEMP/(out+'_owners.json.gz'),rows)
    np.savez_compressed(TEMP/(out+'_id.npz'),owner=owner[::ss,::ss],height=np.rint(height[::ss,::ss]*100).astype('i'))
    print('recorded',out,len(rows),round(time.time()-t0,3),flush=True)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    base=OVERVIEW if args[0]=='base'else TARGET
    run(base,args[1],args[2],int(args[3])if len(args)>3 else 2,exact='exact'in args)
