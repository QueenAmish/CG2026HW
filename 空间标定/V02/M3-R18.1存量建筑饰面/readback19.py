import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scope19 import *
from assets18 import geometry
import bpy
from shader_walk171 import colors
from classify19 import *
def scan(m):
 if not m or not m.node_tree:return (False,False,False)
 nodes=[x for x in m.node_tree.nodes if x.type=='OUTPUT_MATERIAL'and x.is_active_output];seen=set();pic=applied=transmission=False
 while nodes:
    n=nodes.pop()
    if n in seen:continue
    seen.add(n)
    if n.type=='GROUP' and n.node_tree and n.node_tree.name.startswith(('R181 · ','R18 / ')):
        maps=[a for a in n.node_tree.nodes if a.type=='TEX_IMAGE'and a.image and a.image.packed_file and a.outputs[0].is_linked]
        assert len(maps)==4,(m.name,len(maps))
        pic=True
        if n.node_tree.name.startswith('R181 · '):applied=True
    if n.type=='BSDF_PRINCIPLED':
        tr=n.inputs['Transmission Weight']
        if tr.is_linked or tr.default_value>.12:transmission=True
    elif n.type in ('BSDF_TRANSPARENT','BSDF_GLASS'):transmission=True
    nodes.extend(q.from_node for s in n.inputs for q in s.links)
 return pic,applied,transmission
def one(f):
 p=OUT19/f;k=Path(f).stem;source=read(DATA/'survey'/(k+'.json.gz'));s=op(p)
 assert geometry()==source['mesh_hash'],k
 assert all(not q.is_missing and Path(bpy.path.abspath(q.filepath)).resolve().is_relative_to(OUT19) for q in bpy.data.libraries)
 seen=source['seen'].get('samples',{})
 mats={x.name:x for x in bpy.data.materials}
 table={}
 for obj in s.objects:
    if obj.type!='MESH':continue
    mesh=obj.data;n=len(mesh.polygons);idx=np.empty(n,'i');mesh.polygons.foreach_get('material_index',idx)
    for j in np.unique(idx):
        assert j<len(obj.material_slots) and obj.material_slots[j].material,(k,obj.name,j)
        m=obj.material_slots[j].material
        if m.name in table:continue
        pic,ap,tr=scan(m)
        old=source['materials'][m.name]
        if old['src']=='pane':
            assert tr and ap and m.get('r181_kind')=='玻璃',(k,m.name)
        table[m.name]=dict(old=old['image'],image=pic,r181=ap,glass=tr,was_pane=(old['src']=='pane'),color=colorstr(m.diffuse_color),category=m.get('r181_kind')or'原专用',default=any(x['status']=='neutral_default' for x in colors(m)))
 metrics={}
 for j,r in FIRST.get(k,{}).items():
    total=sum(t['area']for t in r)
    if not total:continue
    def area(key):return sum(t['area']for t in r if table.get(t['name'],{}).get(key))
    metrics[j]=dict(area=total,before=area('old'),after=area('image'),r181=area('r181'))
 b=np.zeros((3,5))
 for n,v in seen.items():
    if n not in table:continue
    b[0]+=v
    if table[n]['old']:b[1]+=v
    if table[n]['image']:b[2]+=v
 result=dict(k=k,source=source['file'],sha=digest(p),unchanged_meshes=len(source['mesh_hash']),visible=b,areas=metrics,materials=table)
 write(DATA/'validation'/(k+'.json.gz'),result);print('read',k,len(table),flush=True)
if __name__=='__main__':
 for f in BFILES+[MASS]:
    if not sys.argv[sys.argv.index('--')+1:]or Path(f).stem in [comp(t)for t in sys.argv[sys.argv.index('--')+1:]]:one(f)
