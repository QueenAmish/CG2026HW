"""Independent read-only audit of the two saved files, with no import of the construction routines."""
from pathlib import Path
import sys,os,json,math,gzip,hashlib,struct
sys.dont_write_bytecode=True
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[key]='1'
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from collections import Counter,defaultdict
PATH=Path(__file__).resolve().parent
sys.path.insert(0,str(PATH))
def read(name):return json.loads((PATH/name).read_text('utf8'))
def digest(name):
    with open(PATH/name,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def report(name,x):(PATH/name).write_text(json.dumps(x,ensure_ascii=False,allow_nan=False,indent=2)+'\n',encoding='utf8')
meta=read('model.json');src=read('campus_input.json');contact=read('contacts_R172.json')
ring=np.array(src['frozen_plan']['coordinates'][0][:4])
orig=np.array(meta["origin"])
e=ring[0]-ring[1];e=e/np.linalg.norm(e)
M=np.array([[e[0],e[1],0],[-e[1],e[0],0],[0,0,1.]])
def world(pts):return np.asarray(pts)@M+orig
def local(pts):return (np.asarray(pts)-orig)@M.T
def get_mesh(o):
    m=o.data;px=np.empty(len(m.vertices)*3,dtype='f');m.vertices.foreach_get('co',px)
    tr=np.array(o.matrix_world)
    verts=local(px.reshape(-1,3)@tr[:3,:3].T+tr[:3,3])
    ids=np.empty(len(m.loop_triangles)*3,dtype='i')
    m.loop_triangles.foreach_get('vertices',ids)
    return verts,ids.reshape(-1,3)
def read_all(fname):
    bpy.ops.wm.open_mainfile(filepath=str(PATH/fname),load_ui=False)
    bpy.context.view_layer.update()
    assert len(bpy.data.libraries)==0
    if fname=='scene.blend':
        assert sorted(bpy.data.collections.keys())==['R172_In_000082','R172_Out_000082']
        objs=list(bpy.context.scene.objects);assert not any(o.type!='MESH'for o in objs)
        assert all(not o.hide_render for o in objs)
    else:objs=list(bpy.data.collections['Campus_Model'].all_objects)
    assert all(o.get('part_id')==src['part_id'] and o.get('geometry_revision')==src['geometry_revision']and o.get('entity_id')==src['entity_id']for o in objs)
    check=hashlib.sha256()
    data={}
    for o in sorted(objs,key=lambda o:o['component_id']):
        key=o['component_id']
        assert key not in data
        vv,faces=get_mesh(o)
        assert len(vv)>0 and len(faces)>0 and np.isfinite(vv).all()
        check.update(key.encode('utf8'));check.update(vv.tobytes());check.update(faces.tobytes())
        check.update(o['role'].encode('utf8'));check.update(o.get('room_id','').encode('utf8'))
        data[key]=(vv,faces)
    used={m for ob in objs for m in ob.data.materials}
    assert all(m.node_tree is not None and not m.library and not any(n.type=='TEX_IMAGE'for n in m.node_tree.nodes)for m in used)
    assert not any(o.modifiers for o in objs)
    stamp=dict(sha256=digest(fname),mesh_digest=check.hexdigest(),instances=len(objs),materials=len(used),external_files=list(bpy.utils.blend_paths(absolute=True,packed=False,local=False)),
               names=sorted(bpy.data.collections.keys()),triangles=sum(len(a[1])for a in data.values()),vertices=sum(len(a[0])for a in data.values()))
    print(fname,stamp,flush=True)
    return data,stamp
def index(meshes,eps=0.):
    v=[];f=[];j=0
    for verts,faces in meshes:
        v.append(verts);f.append(faces+j);j+=len(verts)
    assert f
    return BVHTree.FromPolygons(np.vstack(v).tolist(),np.vstack(f).tolist(),all_triangles=True,epsilon=eps)
def down(tree,x,y,z=1.,limit=4.):
    t=tree.ray_cast((x,y,z),(0.,0.,-1.),limit)[0]
    if t is None:raise ValueError(('downward miss',x,y,z,limit))
    return float(t[2])
def up(tree,x,y,z=-1.,limit=4.):
    t=tree.ray_cast((x,y,z),(0.,0.,1.),limit)[0]
    if t is None:raise ValueError(('upward miss',x,y,z,limit))
    return float(t[2])
def interval(t):return [float(min(t)),float(max(t))]
