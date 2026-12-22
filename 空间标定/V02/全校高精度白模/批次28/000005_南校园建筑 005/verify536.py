"""Final neutral-view, shot, witness and 537/536 same-coordinate append check."""
from pathlib import Path
import sys,struct,json,hashlib
base=Path(__file__).resolve().parent;sys.dont_write_bytecode=True
sys.path[:0]=[str(base),str(base.parents[1]/'共享')]
from align536 import *
import bpy,check_model,check_link
def main():
    checks=load('保存版独立自检.json')
    assert all(checks['tests'].values())
    model=load('model.json')
    before=checks['white']['sha256'];scene=checks['scene']['sha256']
    assert sha(HERE/'model.blend')==before and sha(HERE/'scene.blend')==scene
    assert checks['white']['mesh_digest']==checks['scene']['mesh_digest']
    delta=load('檐口实修与变更指纹.json')
    assert delta['changed_components']==['eaves.bearings']and delta['unchanged_components']==1218
    assert delta['final_library']==scene and delta['final']==before
    assert sha(HERE/'contacts_R172.json')==model['placement_sha256']
    assert load('细件落座检查.json')['white_sha256']==before and not load('细件落座检查.json')['detached']
    rods=load('细杆接头实测.json');reg=load('宣传片关键细节回读.json')
    assert rods['model_sha256']==before and not rods['alerts'] and rods['index_sha256']==sha(HERE/'杆件接点索引.json')
    assert reg['source_sha256']==scene and reg['path_sha256']==sha(HERE/'宣传片机位与对焦.json')
    assert not any(v['blocked']for v in reg['off_axis']if v['frame']in (95,118,144))
    images=load('保存版视图.json')
    assert set(images)==set(p.stem for p in (HERE/'visual').glob('*.png'))
    minimum={'top','roof','corner_SE','corner_NW','entry','entry_east','entry_west','wall_site_east','stair_section',
             'landing','joint_turn','joint_turn_back','joint_side','joint_mic','joint_mic_back','window_lock',
             'microscope','optics_room','slit_close','optics_001','optics_144','stairs_001','stairs_144','208','312'}
    assert minimum<=set(images),minimum-set(images)
    keyframes=load('宣传片机位与对焦.json')['shots']
    for n,row in images.items():
        p=HERE/'visual'/(n+'.png')
        assert sha(p)==row['image_sha256']
        if n.startswith('before_'):
            assert row['mesh_file_sha256']==delta['first']
            for fld in ('eye','aim','size','lens'):assert row[fld]==images[n[7:]][fld]
            continue
        assert sha(HERE/row['source'])==row['mesh_file_sha256']
        assert row['source']==('scene.blend'if row['colour']else'model.blend')
        with p.open('rb')as f:
            assert f.read(8)==bytes.fromhex('89504e470d0a1a0a')
            f.seek(16);x,y=struct.unpack('>II',f.read(8))
        assert [x,y]==row['size']and x>=700 and y>=480,n
        if n.startswith(('optics_','stairs_'))and n[-1].isdigit():
            key=keyframes[0 if n.startswith('optics')else 1]['frames'][int(n[-3:])-1]
            assert math.dist(row['eye_world'],key['eye'])<.00001 and math.dist(row['target_world'],key['aim'])<.00001
            assert abs(row['lens']-key['lens_mm'])<.0001 and x==2*y
    record=check_model.validate(HERE,skip_images=False)
    files=[HERE];west=HERE.parent/'000014_南校园建筑 014'
    if (west/'model.blend').is_file() and (west/'model.json').is_file():files.append(west)
    append=check_link.test(files);assert append['passed']
    summary=dict(**record,white_sha256=before,scene_sha256=scene,mesh_digest=checks['white']['mesh_digest'],
        views_complete=len(images),earlier_same_camera=sum(n.startswith('before_')for n in images),image_registry_sha256=sha(HERE/'保存版视图.json'),
        scene_append=append,rod_ends=rods['ends_checked'],peak_rod_mismatch_mm=rods['peak_end_error_mm'],
        inspected_members=rods['total_members'],lens_checks=reg['slots'],camera_frames=2*len(keyframes[0]['frames']),
        sampled_floor_to_head=sum(p['count']for p in checks['paths'].values()),minimum_headroom_m=min(p['min_clear_m']for p in checks['paths'].values()),
        checked_by='536 单栋制作复核。基于 R17.1 及本栋半地下室裁地，主审和接入总装后检查另做。')
    write('自检记录.json',summary);print('verified',len(images),len(files),summary['minimum_headroom_m'],flush=True)
if __name__=='__main__':main()
