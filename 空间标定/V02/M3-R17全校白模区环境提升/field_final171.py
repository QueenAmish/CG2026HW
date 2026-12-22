"""Bring together the independent geometry, microsurfaces, school planting and real source contacts."""
import sys,bpy,numpy as np,json,math,gc,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
import continuous171 as c,world171,hard_shoulder171,plant_repair171,gate_move171,west_grove171,habitat171,sward171
from metrics17 import mem
from ground17 import pull
from north_io17 import get_xyz
from white_views17 import cam
from views17 import steps as basic
from eyes171 import field
sys.path[:0]=[str(ROOT/'园林/黑石屋西林'),str(ROOT/'园林/园东湖岸树群'),str(ROOT/'道路/西湖桥头步路')]
import blackstone_west171 as forest,east_lake_groves171 as east,westwalk171 as landing
import material_check171
OUT=TEMP/'校园地表复核候选.blend'
CONTROL=VER/'植被及场地联立验收.json'
def connect(s):
    recipe=read(VER/'低草实面与硬边遮罩.json')
    assert recipe['scene']==digest(c.BASE)
    assert recipe['habitat_digest']==digest(habitat171.GROVES)
    rules=[('原根复位',plant_repair171.apply),('北门六柱树',gate_move171.move),('桥头接路',landing.apply),
          ('西湖复层',west_grove171.apply),('东湖乔灌',east.apply),('黑石屋西林',forest.apply),('新冠与叶土',habitat171.wire),('低茬与落叶',sward171.apply)]
    proofs={'source':recipe['scene']}
    rules.append(('硬铺土表',material_check171.apply))
    for title,fun in rules:world171.apply_and_record(s,title,fun,proofs)
    s['identity_principle']='北门与湖岸修订是独立可逆的显示方案。没有改写实体、原始高程或登记轮廓。'
    s['archive_fingerprints']=json.dumps({k:digest(v)for k,v in [('入口参考',c.BASE),('东湖乔木',east.LIBRARY),('西湖小径',landing.ASSET),
      ('西湖植株',west_grove171.LOOK),('老树',forest.LICENSED_LIBRARY),('植被',sward171.BODY),('地表',habitat171.GROVES)]},ensure_ascii=False)
    s.name='中山大学南校园 R17.1 · 公共场地与景观'
    write(CONTROL,proofs)
    return proofs
def anatomy(s):
    holder=next(x for x in s.objects if cid(x)==sward171.PREFIX+'DISPERSION')
    data=holder.data
    original=np.load(sward171.BODY)
    delta=float(np.max(abs(get_xyz(holder)-original['vertices'])))
    same=np.array_equal(pull(data.loops,'vertex_index','i').reshape(-1,3),original['faces'])
    inherited=sward171.prior_bands()
    host=bpy.context.evaluated_depsgraph_get()
    no_faces=len(holder.evaluated_get(host).data.polygons)==0
    seed=read(TEMP/'草地小幅视角差异_full.json')
    immutable=all(p['pos']>0 and not p['change_12cm'] and not p['change_110cm']for p in seed.values())
    mixed=[x for x in bpy.data.objects if x.get('component_id','').startswith(sward171.PREFIX+'DUFF/')]
    shot=dict(passed=delta<.0001 and same and inherited and all(t['passed']for t in inherited) and no_faces and immutable and len(mixed)==24,
        anchor_displacements_m=delta,match_topology=same,never_return_the_host_surface=no_faces,controls=len(data.polygons),
        additional_leaf_and_duff_shapes=len(mixed),active_bands=inherited,relative_camera_data=seed,role=holder.get('role'))
    return shot
def build():
    verified=read(VER/'两湖与校道合并复验.json')
    assert verified['passed']and digest(c.BASE)==verified['sha256']
    bpy.context.preferences.edit.use_global_undo=False
    bpy.ops.wm.open_mainfile(filepath=str(c.BASE),load_ui=False,use_scripts=False)
    s=bpy.context.scene;world171.work(s)
    connect(s);gc.collect()
    bpy.context.preferences.filepaths.save_version=0
    # The source meshes needed to restore the old lake are marked as fake users by the reversible layer.
    bpy.data.orphans_purge(do_recursive=True)
    print('assembled',mem(),flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT),compress=True)
def verify_derived_trees(s):
    # At the parent version the complete modifier list is included in the identity digest.
    # Verify the new root treatment and original separately, using only the in-memory verification copy.
    out=__import__('landscape_join171').trees
    before=out.review(s)
    left=forest.review(s);assert left['passed']
    changes=read(forest.SCHEDULE)['evaluated_visibility_masks']
    masks,invalid=forest.mask_faces(s,changes)
    permitted=sorted(x.name for x in masks)
    names=sorted(set(x[0]for x in before.get('binding_failures',[])))
    assert not invalid and names==permitted and all(t[1]=='source pose or original mask changed' for t in before['binding_failures'])
    xyz={o.name:out.checksum_objects([o])for o in masks}
    removed=forest.revert(s)
    parent=out.review(s)
    restored=forest.apply(s);s.view_layers[0].update()
    again=forest.review(s)
    # A reinstalled modifier is allowed a .001 suffix on its generated node tree, but not a changed face list.
    same_masks=again==left
    passed=removed.get('passed')and parent.get('passed')and restored.get('passed') and same_masks and bool(permitted)
    return dict(passed=bool(passed),reason='逐级核对基础资产及黑石屋 R2 遮蔽修订。只在重开复验的内存副本中撤回、重挂。',declared_targets=permitted,
        active_modifier_input_signatures=xyz,unmodified_verifier_on_derived=before,prior_restored_in_memory=parent,
        undo=removed,forward=restored,verified_mask_after_restore=same_masks,active_root_controls=again)
def check(file=OUT):
    extra=c.EXTRA+[('树木地脚',plant_repair171.review),('北门石坊',gate_move171.review),('西湖短接',landing.review),
        ('西湖林带',west_grove171.review),('东湖林带',east.review),('历史核心林下',forest.review),('土色与长势',habitat171.check),('矮茬接入',anatomy)]
    extra=[(name,verify_derived_trees if name=='乔木复核'else step)for name,step in extra]
    extra+=EXTRA_FINAL
    proof=world171.reopen(file,'全校环境新库',extra)
    print('recheck',proof['failed'],len(proof['site_collections']),mem(),flush=True)
    for k in proof['failed']:print(k,str(proof['assessments'].get(k))[:405],flush=True)
    assert proof['passed'] and proof['route_amenities']['passed']
    assert len(proof['site_collections'])>=31 and sward171.GROUP in proof['site_collections']
    s=bpy.context.scene
    proof['inputs']=json.loads(s['archive_fingerprints'])
    proof['file']=SURF.name
    return proof
EXTRA_FINAL=[('材质所有活动分支',material_check171.review)]
def release():
    proof=check(OUT)
    assert OUT.is_relative_to(TEMP)and SURF.is_relative_to(REV)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    copy_verified(OUT,SURF)
    assert proof['sha256']==digest(SURF)
    write(VER/'连续环境重开.json',proof)
    print('published',proof['sha256'],SURF.stat().st_size,flush=True)
if __name__=='__main__':
    if 'verify'not in sys.argv:build()
    if 'stage'not in sys.argv:release()
