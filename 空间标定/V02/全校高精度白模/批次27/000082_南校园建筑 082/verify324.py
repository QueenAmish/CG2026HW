"""Final check of views, saved geometry, native V01 append, doorway levels and neighbour strips."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
base=Path(__file__).resolve().parent
sys.path[:0]=[str(base),str(base.parents[1]/'共享')]
from readback import *
import check_link,check_model
from bpy_extras.object_utils import world_to_camera_view
import views

def main():
    data=read('保存版独立自检.json')
    assert all(data['tests'].values())
    rods=read('细杆接头实测.json')
    assert rods['model_sha256']==digest('model.blend') and not rods['alerts'] and rods['index_sha256']==digest('杆件接点索引.json')
    sills=read('内窗台复查.json')
    assert sills['sha256']==digest('model.blend')and not sills['visible_coincidence']and not sills['bearing_difference']
    for k,h in data['source_key_files'].items():assert digest(k)==h,k
    assert data['model']['sha256']==digest('model.blend') and data['scene']['sha256']==digest('scene.blend')
    pic=read('保存版视图.json')
    present={p.stem for p in (base/'visual').glob('*.png')}
    assert present==set(pic)
    required={'south','north','east','west','top','exterior','wall_site','wall_site_east','entry','section',
              'floor_L1','floor_L2','interior','room_upstairs','match_1927','roof','corner_SW','corner_NE',
              'stair','link','kitchen','service_entry'}
    assert required<=present,required-present
    for name in ['joint_turn','joint_turn_back','joint_half','joint_west','joint_lamp','joint_faucet','interior','exterior','floor_L1']:
        for axis in ('eye','aim','lens','size','shift'):assert pic[name][axis]==pic['before_'+name][axis],name
    for name,row in pic.items():
        file='visual/'+name+'.png'
        assert digest(file)==row['render_sha256'],name
        if not name.startswith('before_'):
            assert row['source']==('scene.blend' if row['color']else 'model.blend')
            assert digest(row['source'])==row['mesh_file_sha256'],name
        elif (PATH/row['source']).exists():assert digest(row['source'])==row['mesh_file_sha256']
        with (PATH/file).open('rb')as f:
            assert f.read(8)==bytes.fromhex('89504e470d0a1a0a')
            f.seek(16);w,h=struct.unpack('>II',f.read(8))
        assert w>=700 and h>=480 and row['size']==[w,h]
    white=check_model.validate(base,skip_images=False)
    objs={o['component_id']:o for o in bpy.data.collections['Campus_Model'].all_objects}
    geom={name:get_mesh(o)for name,o in objs.items()}
    # Actual extreme of this building, including chimney caps, handles, awnings and steps.
    allpoints=np.vstack([g[0]for g in geom.values()])
    neighbours=read('实楼接边.json')
    assert digest('R171.facing.json.gz')==neighbours['window_sha256']
    with gzip.open(PATH/'R171.facing.json.gz','rt',encoding='utf8')as f:edges=json.load(f)
    gaps={}
    for ref,row in neighbours['source'].items():
        assert edges[ref]['sha']==row['source_sha256']
        toward=local(edges[ref]['points'])
        ax=row['local_axis'];s=row['side']
        u=max(allpoints[:,ax]*s);v=min(toward[:,ax]*s)
        assert v>u
        gaps[ref]=dict(projected_axis='xy'[ax],our_extreme_m=u,facing_extreme_m=v,lower_bound_m=v-u,
                       input_mesh_sha256=edges[ref]['sha'])
    gt=get_mesh(next(o for o in bpy.data.collections['R171_original_context'].all_objects if o.type=='MESH'))
    ground=index([gt]);approach={}
    for p in contact['paths']:
        q=local(p['centreline_ground_xyz']);delta=np.gradient(q[:,:2],axis=0)
        direction=delta/np.linalg.norm(delta,axis=1,keepdims=True)
        side=np.stack([-direction[:,1],direction[:,0]],axis=1)
        half=np.linspace(p['start_width_m'],p['end_width_m'],len(q))*.5
        curves={}
        for label,mult in [('left',1.),('centre',0.),('right',-1.)]:
            shifts=side*mult*half[:,None]
            uv=q[:,:2]+shifts
            h=np.array([down(ground,x,y,2.,4.)for x,y in uv])
            steps=abs(np.diff(h))
            curves[label]=dict(samples=len(h),minmax_world_m=interval(h+orig[2]),max_station_step_m=float(max(steps)),
                               max_delta_from_centre_m=float(max(abs(h-q[:,2]))))
        x,y,z=local(p['threshold_xyz'])
        supports=index([geom[k]for k in (('L1.main',)if p['id']=='S'else ('L1.kitchen','north.flight'))])
        actual=down(supports,x,y,z+.076,.19)
        assert abs(z-actual)<.03
        approach[p['id']]=dict(curves=curves,threshold_error_m=abs(z-actual),threshold_world=world([x,y,actual]).tolist())
    c=read('校史复拍相机.json');s=bpy.context.scene
    cam=views.seteye(s,'Historic archive check',c['eye_local'],c['aim_local'],c['lens'],size=c['frame'])
    cam.data.sensor_fit='HORIZONTAL';cam.data.shift_x=c['shift_x'];cam.data.shift_y=c['shift_y']
    bpy.context.view_layer.update()
    px=[]
    for u in c['landmarks_local_m']:
        val=world_to_camera_view(s,cam,Vector(world(u)))
        px.append([180+542*val.x,111+374*(1-val.y)])
    error=np.linalg.norm(np.asarray(px)-c['observed'],axis=1)
    rerun=np.linalg.norm(np.asarray(px)-c['estimated'],axis=1)
    assert max(rerun)<.05
    linked=check_link.test([base])
    assert linked['passed']
    result=dict(**white,display_revision=meta['display_revision'],white_sha256=digest('model.blend'),scene_sha256=digest('scene.blend'),
        image_register_sha256=digest('保存版视图.json'),images_verified=len(pic),actual_images=sorted(present),
        camera_readback=dict(features=len(px),mean_px=float(error.mean()),max_px=float(error.max()),max_reprojection_method_px=float(max(rerun))),
        neighbour_extrema=gaps,original_site_approach=approach,append_single=linked,
        rod_ends=rods['ends_checked'],joint_pairs_checked=6,peak_rod_mismatch_mm=rods['peak_end_error_mm'],
        sill_bearings=dict(checked=sills['probes'],file='内窗台复查.json',corresponding_old='窗台修订前后.json'),
        checked_by='000082 制作自检。正式主审、R17.2 总装邻接和台账登记由主审另做。',
        time_s=sum(p['time_s']for p in pic.values()))
    report('自检记录.json',result)
    print('verified',len(pic),'views',white['components'],'components',gaps,flush=True)
if __name__=='__main__':main()
