"""Re-identify active R09 geometry. No source scene or linked library is written."""
from pathlib import Path
import sys,bpy,numpy as np,hashlib,ctypes,os
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project17 import *
DETAILS="现有白模 · 高精度外观"
def health(label):
    a=(ctypes.c_uint64*8)();a[0]=64
    if os.name=='nt':
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(a))
        print(label,round(a[2]/2**30,2),round(a[4]/2**30,2),flush=True)
def active():
    parent=bpy.data.collections[DETAILS]
    visible=[o for o in parent.children_recursive if o.get("integration_scope")=="exterior"]
    assert len(visible)==98,len(visible)
    return {code(o):o for o in visible}
def bounds(o):
    points=np.array([o.matrix_world@Vector(c)for c in o.bound_box])
    return np.vstack((points.min(0),points.max(0)))
def collect(scene,save_arrays=False):
    values={};meta={};areas={};geom=[];tiles=[];models=active()
    for c,col in sorted(models.items()):
        a=read(R09/'装配记录'/(c+'.json'));by={}
        for o in col.all_objects:
            if o.type!='MESH':continue
            k=o.get('component_id',o.name)
            if k in by:raise ValueError((c,k))
            by[k]=o
        controls=[];skipped=[]
        for rec in a.get('anchors',[]):
            o=by.get(rec['component_id'])
            if o is None or rec['vertex_index']>=len(o.data.vertices):skipped.append(rec['component_id']);continue
            p=o.matrix_world@o.data.vertices[rec['vertex_index']].co
            controls.append([rec['component_id'],int(rec['vertex_index']),list(p),float((p-Vector(rec['world_xyz'])).length)])
        digestor=hashlib.sha256();vertices=0;faces=0;rows=[];foot={}
        for key,o in sorted(by.items()):
            m=o.data;shape=bounds(o)
            item=dict(id=key,role=str(o.get("role","")),name=o.name,bounds=shape,vertices=len(m.vertices),faces=len(m.polygons),source="linked" if o.library else "local",hidden=bool(o.hide_render))
            vertices+=len(m.vertices);faces+=len(m.polygons)
            h=hashlib.sha256();h.update(str((key,len(m.vertices),len(m.loops),len(m.polygons))).encode())
            h.update(np.asarray(o.matrix_world,dtype='<f4').tobytes())
            raw=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get("co",raw);h.update(raw.tobytes())
            loop=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',loop);h.update(loop.tobytes())
            item['coords_and_faces']=h.hexdigest();digestor.update(h.digest());rows.append(item)
            if save_arrays and o.type=='MESH' and m.polygons and not o.hide_render and (
                 key in {i["component"] for i in a.get('site_components',[])}
                 or item['role'] in ('site','site_geometry','ground','exterior_ground','step','stair','steps','foundation','column')
                 or any(k in key.lower() for k in ('ground','apron','stair','ramp','porch','approach','site_','site.','platform','floor_1','entry','steps','plinth'))):
                m.calc_loop_triangles();f=np.empty(len(m.loop_triangles)*3,'i');m.loop_triangles.foreach_get('vertices',f)
                xyz=raw.reshape(-1,3)@np.array(o.matrix_world.to_3x3()).T+np.array(o.matrix_world.translation)
                foot[str(len(rows)-1)]=xyz[f.reshape(-1,3)].astype('f')
        if save_arrays and foot:
            d=WORK/"场地与脚点";d.mkdir(exist_ok=True)
            np.savez_compressed(d/(c+'.npz'),**foot)
        values[c]=dict(group=col.name,source=col.library.name if col.library else 'R09_LOCAL',n=len(by),vertices=vertices,faces=faces,geometry=digestor.hexdigest(),anchors=controls,missing_or_revised=skipped,recorded_sites=len(foot))
        meta[c]=rows
    if save_arrays:write(WORK/"外观构件索引.json.gz",meta)
    return values
from mathutils import Vector
def base():
    assert digest(BASE)==BASE_SHA==read(R09/'R09保存版复核.json')['blend_sha256']
    bpy.context.preferences.edit.use_global_undo=False
    bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
    s=bpy.context.scene;health("full loaded")
    m=active();assert len(m)==98
    world=[dict(name=o.name,visible=not(o.hide_render or o.hide_viewport),count=len(o.all_objects),children=len(o.children),lib=bool(o.library)) for o in s.collection.children]
    ids=read(INDEX)['detailed']
    print("scene groups",str(world)[:1500],flush=True)
    write(PRE/"R09全图结构.json",dict(scene=s.name,base=BASE_SHA,root_groups=world,objects=len(s.objects),links=len(bpy.data.libraries),materials=len(bpy.data.materials),
        active={k:o.name for k,o in m.items()},camera=s.camera.name if s.camera else None,scene_props={k:str(v)[:85] for k,v in s.items()}))
    x=collect(s,True);write(PRE/'R09部件实网格.json',x)
    print("saved full",len(x),sum(i['vertices']for i in x.values()),flush=True)
    health('before unload')
    # Drop linked object datablocks from an independent process after recording them. No source edits.
    col=bpy.data.collections[DETAILS]
    for p in [s.collection,*list(s.collection.children_recursive)]:
        if col.name in p.children:p.children.unlink(col)
    for o in list(s.objects):
        if o.library or (o.type=='EMPTY'and o.instance_collection and o.instance_collection.library):
            for p in list(o.users_collection):
                if not p.library:p.objects.unlink(o)
    bpy.data.orphans_purge(do_recursive=True)
    for lib in list(bpy.data.libraries):
        if not lib.users_id:bpy.data.libraries.remove(lib)
    s.view_layers[0].update()
    print("environment",len(s.objects),len(bpy.data.libraries),flush=True)
    items=[];props=set()
    for o in s.objects:
        if o.type not in ('MESH','CURVE','FONT'):continue
        slots=[p.material.name if p.material else None for p in o.material_slots]
        a=dict(id=cid(o),name=o.name,kind=o.type,group=','.join(c.name for c in o.users_collection),visible=not o.hide_render,bounds=bounds(o),
              properties={k:str(v)[:90]for k,v in o.items()},materials=slots)
        if o.type=='MESH':a.update(vertices=len(o.data.vertices),faces=len(o.data.polygons),attributes=[v.name for v in o.data.attributes])
        items.append(a)
    write(WORK/'环境构件索引.json.gz',items)
    if len(bpy.data.libraries):
        print("linked remnant",[(t.name,len(t.users_id)) for t in bpy.data.libraries][:5],flush=True)
        # Local test copy contains just real environment collections, using no external resources.
        bpy.data.batch_remove(ids=[q for l in bpy.data.libraries for q in l.users_id])
        bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(SITE),compress=True,relative_remap=False)
    write(PRE/'环境抽取.json',dict(file=SITE.name,sha256=digest(SITE),base_sha256=BASE_SHA,objects=len(s.objects),env_mesh_count=len(items),external_libraries=len(bpy.data.libraries)))
    print('exported',SITE.name,SITE.stat().st_size,flush=True)
if __name__=='__main__':base()
