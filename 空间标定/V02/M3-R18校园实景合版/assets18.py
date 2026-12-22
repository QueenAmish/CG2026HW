import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base18 import *
from shader_walk171 import colors
import hashlib,csv,gc
def geometry():
 out={}
 for o in bpy.data.objects:
    if o.type!='MESH':continue
    me=o.data;H=hashlib.sha256(np.asarray(o.matrix_world,dtype='<f4').tobytes())
    for seq,k,dtype,d in [(me.vertices,'co','f',3),(me.loops,'vertex_index','i',1),(me.polygons,'loop_start','i',1),(me.polygons,'material_index','i',1)]:
        a=np.empty(len(seq)*d,dtype);seq.foreach_get(k,a);H.update(a.tobytes())
    out[o.name]=H.hexdigest()
 return out
def active(mat):
 if not mat or not mat.node_tree:return False
 tree=mat.node_tree;seen=set();nodes=[n for n in tree.nodes if n.type=='OUTPUT_MATERIAL'and n.is_active_output]
 while nodes:
    x=nodes.pop()
    if x in seen:continue
    seen.add(x)
    if x.type=='GROUP'and x.node_tree and x.node_tree.name.startswith('R18 / '):
        maps=[v for v in x.node_tree.nodes if v.type=='TEX_IMAGE']
        assert len(maps)==4 and all(y.image and y.image.packed_file for y in maps)
        return True
    nodes.extend(i.from_node for s in x.inputs for i in s.links)
 return False
def inspect(row):
 result=[]
 for k,vals in row.items():
    mats={m.name:m for m in bpy.data.materials}
    hits=[];blank=[];tots=0.;on=0.
    for item in vals:
        name=item['name'];m=mats[name];area=item['area']
        if active(m):hits.append(name);on+=area
        tots+=area
        if any(x['status']=='neutral_default'for x in colors(m)):blank.append(name)
    result.append(dict(group=k,mapped=hits,all_area=tots,image_area=on,default=blank))
 return result
if __name__=='__main__':
 reg=read(CHECK/'原材质逐面.json.gz');pre=read(CHECK/'输入.json')
 records={};tot=0
 for f in FILES:
    if '实网格'not in f and '新增入图库'not in f:continue
    k=Path(f).stem
    input_=REV/f;output=DST/f
    assert digest(input_)==pre['libraries'][f]
    op(input_);a=geometry()
    op(output);b=geometry()
    assert a==b and a,(k,len(a),len(b),set(a)^set(b))
    assert not [o.name for o in bpy.data.objects if o.is_missing]
    assert all((not lib.is_missing) and (DST.resolve() in Path(bpy.path.abspath(lib.filepath)).resolve().parents)for lib in bpy.data.libraries)
    traces=inspect(reg[k])
    assert any(g['mapped'] for g in traces),k
    records[k]=dict(active=traces,mesh_objects=len(a),saved=digest(output),control=hashlib.sha256(json.dumps(a,sort_keys=True).encode()).hexdigest())
    tot+=len(a)
    if len(records)%16==0:print('finished',k,len(records),flush=True)
 write(CHECK/'逐栋保存验证.json.gz',records)
 print('done',len(records),tot,'default',sum(len(g['default']) for row in records.values()for g in row['active']))
