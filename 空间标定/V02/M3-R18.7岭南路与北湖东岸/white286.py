import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sector25 import *
from facade23 import finish
sys.path.insert(0,str(SCHOOLS/'共享'))
import check_model
folder=next((SCHOOLS/'批次29').glob('000286*'))
model=read(folder/'model.json')
palette={'alloy':'565751','alu':'52554f','basecap':'88867f','beech':'caa174','chalk':'e5e2d9','concrete':'a49e8f','cream':'fff0d9','floor':'b9b3a4','frame':'263135','glass':'304145','joint':'595750','lightglass':'607979','limestone':'b8b3aa','membrane':'716c62','nose':'b1a99b','oak':'735747','plaster':'ddd4be','rim':'d8d6c7','rose':'ae6751','sash':'646e70','screen':'262522','seat':'3f4b58','shade':'66625a','shadowline':'514d48','shell':'d6cfc1','silver':'949a9e','wine':'894439'}
def material(name,pbr):
 if not pbr:
    m=bpy.data.materials.new('灰模 · '+name)
    k=.313 if 'glass' in name else .417 if name in ('frame','screen','shade','alu','joint','sash','shadowline','alloy')else .661 if name in ('shell','chalk','rim')else .577
    m.diffuse_color=(k,k,k,1);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs[0].default_value=m.diffuse_color
    if 'glass' in name:bs.inputs['Transmission Weight'].default_value=.37
    return m
 t='iron' if name in ('alu','alloy','silver')else 'teak' if name in ('beech','oak')else 'pane'if 'glass'in name else 'ashlar'
 m=finish(t,palette[name]);m.name='392 & 394 · '+name
 del m['r185_basis'];m['r187_scope']='inferred'
 if 'glass'in name:m.node_tree.nodes.get('Principled BSDF').inputs['Transmission Weight'].default_value=.54
 return m
def build(pbr=False):
 bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.name=model['scene']
 s.unit_settings.system='METRIC';s.unit_settings.scale_length=1
 col=bpy.data.collections.new('Campus_Model');s.collection.children.link(col)
 groups={}
 for k,l in [('exterior','Out'),('interior','In')]:
    g=bpy.data.collections.new('R172_'+l+'_000286');col.children.link(g);groups[k]=g
 mats={k:material(k,pbr)for k in palette}
 rows=read(SCR/'b286.json.gz')
 bad=[]
 for rec in rows:
    me=bpy.data.meshes.new(rec['id']);me.from_pydata(rec['vertices'],[],rec['faces']);me.update()
    labels=sorted(set(rec['materials']));mp={n:i for i,n in enumerate(labels)}
    for k in labels:me.materials.append(mats[k])
    me.polygons.foreach_set('material_index',np.array([mp[a]for a in rec['materials']],'i'));me.polygons.foreach_set('use_smooth',np.array(rec['smooth'],'?'))
    if me.validate(clean_customdata=False):bad.append(rec['id'])
    ob=bpy.data.objects.new('286.'+rec['id'],me);groups[rec['group']].objects.link(ob)
    for key in ['part_id','entity_id','geometry_revision','display_revision']:ob[key]=model[key]
    for src,field in [('id','component_id'),('name','title'),('role','role'),('state','evidence_state'),('level','level'),('walk','walk_role'),('room','room_id')]:
        if rec[src]is not None:ob[field]=rec[src]
    ob['source_ids_json']=json.dumps(rec['sources']);ob['library_scope']=rec['group']
 print('generated',len(rows),'validation_changes',len(bad),bad[:4],flush=True)
 assert not bad
 s.view_layers[0].update();bpy.context.preferences.filepaths.save_version=0
 out=folder/('scene.blend'if pbr else 'model.blend')
 assert 'FINISHED'in bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
 if not pbr:
    results=check_model.validate(folder,True);write(REPORT/'286候选初检.json',results)
if __name__=='__main__':build('pbr'in sys.argv)
