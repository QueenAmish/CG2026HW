"""从 392 / 394 分栋实几何和逐件构件记录恢复模型。请用 blender -b -P rebuild_lingnan.py -- 输出目录 [--pbr]。"""
from pathlib import Path
import bpy,sys,numpy as np,json,gzip
src=Path(__file__).resolve().parent
def load(p):return json.loads(p.read_text(encoding='utf8'))
def restore(out,pbr=False):
    out=Path(out).resolve();out.mkdir(exist_ok=True,parents=True)
    target=out/('scene.blend'if pbr else 'model.blend')
    if target.exists():raise FileExistsError(target)
    source=src/target.name
    bpy.ops.wm.read_factory_settings(use_empty=True)
    md=load(src/'model.json')
    scene=bpy.context.scene;scene.name=md['scene'];scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1.
    with bpy.data.libraries.load(str(source),link=False)as (a,b):b.materials=list(a.materials)
    material={m.name.split(' · ')[-1]:m for m in b.materials if m}
    col=bpy.data.collections.new('Campus_Model');scene.collection.children.link(col)
    groups={}
    for k,l in [('exterior','Out'),('interior','In')]:
        g=bpy.data.collections.new('R172_'+l+'_000286');col.children.link(g);groups[k]=g
    data=json.loads(gzip.decompress((src/'构件坐标.json.gz').read_bytes()).decode('utf8'))
    for r in data:
        me=bpy.data.meshes.new(r['id']);me.from_pydata(r['vertices'],[],r['faces']);me.update()
        names=sorted(set(r['materials']));mp={a:i for i,a in enumerate(names)}
        for a in names:me.materials.append(material[a])
        me.polygons.foreach_set('material_index',np.array([mp[q]for q in r['materials']],'i'))
        me.polygons.foreach_set('use_smooth',np.array(r['smooth'],'?'));me.validate(clean_customdata=False)
        o=bpy.data.objects.new('286.'+r['id'],me);groups[r['group']].objects.link(o)
        for key in ['part_id','entity_id','geometry_revision','display_revision']:o[key]=md[key]
        for old,new in [('id','component_id'),('name','title'),('role','role'),('state','evidence_state'),('level','level'),('walk','walk_role'),('room','room_id')]:
            if r[old]is not None:o[new]=r[old]
        o['source_ids_json']=json.dumps(r['sources']);o['library_scope']=r['group']
    scene.view_layers[0].update()
    assert len(col.all_objects)==1210
    assert 'FINISHED'in bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:];restore(args[0],'--pbr'in args)
