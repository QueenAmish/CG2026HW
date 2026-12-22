"""In-place receiving scene. Replace one signed mass by one native model with no transform.
R17.1 remains re-openable with its original 101 links. All revisions use the same public site."""
from pathlib import Path
import bpy,sys,os,json,time,hashlib,math
from mathutils import Vector
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library172 import *
from director17 import import_groups,group
from intake172 import PLANIN,COORDS,DEST
from metrics17 import mem
import link_land172 as land
import plant_guard172 as guard
from collections import Counter
from mathutils.bvhtree import BVHTree
BASE=OVERVIEW
FOOTPRINT=DOMAIN/'用户选定核心区配准.json'
QA2=VER/'全图原位重开.json'
KEY=next((x.split('=',1)[1]for x in sys.argv if x.startswith('district=')),'full')
PROTO=read(VER/'装配复验'/(KEY+'.json'))
RECEIVED_IN=read(VER/'装配记录'/(KEY+'.json'))['interiors']
if KEY!='full':
    BASE=REV/PROTO['file']
    MASTER=REV/'连片分区'/BASE.name
    MASTER.parent.mkdir(parents=True,exist_ok=True)
    RECEIPT=VER/'连片装配'/(KEY+'.json')
    QA2=VER/'连片实核'/(KEY+'.json')
    import grove_install172,pilot_light172
    grove_install172.LOOKUP=EXPORT/'构件定位/分区树控'/(KEY+'.json.gz')
    pilot_light172.REPORT_PATH=VER/'连片灯控'/(KEY+'.json')
def entry_note(s,scan):
    n=s['active_building_interiors']=len(RECEIVED_IN)+len(scan['new'])
    s['high_detail_exteriors']=scan['source_white']+len(scan['new'])-len(scan['extra_candidates'])
    s['r172_research_candidate']=','.join(scan['extra_candidates'])
    s['r172_receipt']=RECEIPT.relative_to(REV).as_posix()
    s['r17_scope']='连片总图与分区共用建筑位置。共计 '+str(n)+' 份启用室内，其中含单独候选。'
    s['scope']='R17.2 在原有地形上补建，新增室内随本体。原有 98 份室内按分区载入。'
    title='00 · R17.2 入口与显示口径'
    note=bpy.data.texts.new(title)
    note.write('中山大学广州校区南校园 · R17.2 保留真实楼号与推定区分。\\n')
    note.write(s['scope']+'\\n'+s['r17_scope']+'\\n')
    note.write('双击连片分区中的对应 .blend 即可切换原有室内。谱系与影像依据见交付根目录的连片导览和报告。\\n')
    note.write('场景选择 · '+KEY+'。342 等原校舍的历史功能与空间含推定。独立补录的 339 未写入原 296。\\n')
    note.write('照明 · 00 时段对应日间、傍晚、夜间，数值为0、1、2。灯具状态属于视觉预演。\\n')
    if s.get('r172_rod_pieces'):
        note.write('细杆与弯接 · '+str(s['r172_rod_pieces'])+' 组按源模型轴线推定。可关闭对应节点修改器在同一位置对照原接头。\\n')
    note.write('渲染和动画制作处于暂停。视觉验收图仅用于检查实物、材质与空间关系。\\n')
    return n
def live():
    a=read(PLANIN);assert a['base']==BASE_SHA172
    return a['placements']
def one_doc(k):return read(COORDS/(k+'.json.gz'))
def marks(s):
    allparents=s.collection.children_recursive
    ids=lambda pat:{g.name[len(pat):]for g in allparents if g.name.startswith(pat)}
    return ids('R17_Out_'),ids('R17_In_'),ids('R172_Out_'),ids('R172_In_'),ids('R172_Far_')
def check_link(s):
    links={};mistakes=[]
    for x in bpy.data.libraries:
        q=Path(bpy.path.abspath(x.filepath)).resolve()
        if not(q.is_file()and q.is_relative_to(REV)and x.filepath.startswith('//')and not x.is_missing):mistakes.append(x.name)
        else:links[q.relative_to(REV).as_posix()]=q.stat().st_size
    for gp in [bpy.data.materials,bpy.data.node_groups,bpy.data.collections,bpy.data.objects,bpy.data.images,bpy.data.meshes,bpy.data.worlds]:
        mistakes.extend(x.name for x in gp if x.is_missing)
    mistakes.extend(x.name for x in bpy.data.images if x.source=='FILE' and x.users and not x.packed_file)
    assert not mistakes,mistakes[:10]
    return links
def check_models(s,added,proof,expected_interior=None):
    registered,inside,new,added_in,coarse=marks(s)
    standard=set(read(VER/'装配记录/full.json')['exteriors']);basic={r['code']for r in proof['rows']}
    sc=new & {'SCX339'};official=new-sc
    assert standard==registered and basic==official|coarse and not (coarse&new) and new==added_in==set(added)
    assert standard.isdisjoint(basic)and len(registered|official|coarse)==296
    if expected_interior!=None:assert set(expected_interior)==inside
    assert not any(t.name=='Building_Massing'for t in s.collection.children_recursive)
    assert not any(o.get('role')=='preview_massing_unapproved_source_height' and not o.hide_render for o in s.objects)
    arr=[]
    for k in new:
        d=one_doc(k);doc=d['model'];home=DEST/(k+'.blend')
        assert added[k]['library_sha']==digest(home) and added[k]['doc_sha']==digest(COORDS/(k+'.json.gz'))
        obs=[o for t in ['Out','In']for o in bpy.data.collections['R172_'+t+'_'+k].all_objects]
        models=[o for o in obs if o.type=='MESH'];by={cid(o):o for o in models}
        assert len(by)==len(models)and len(by)>25,(k,len(by),len(models))
        for o in models:
            origin=o.library or o.data.library
            assert origin and Path(bpy.path.abspath(origin.filepath)).resolve()==home.resolve()
            assert o.get('part_id','')==doc['part_id']and o.get('entity_id','')==doc['entity_id']and o.get('geometry_revision','')==doc['geometry_revision'],(k,o.name)
        vals=[]
        for t in doc['control_points']:
            n=by[t['component_id']];p=n.matrix_world@n.data.vertices[int(t['vertex_index'])].co
            vals.append(float(np.linalg.norm(np.asarray(p)-np.array(t['expected_xyz']))))
        assert len(vals)>=3 and max(vals)<=.01
        arr.append(dict(code=k,out_and_in_meshes=len(models),control_count=len(vals),control_max_m=max(vals),source_sha=added[k]['library_sha'],
                    floor_ids=[q['id']for q in doc['levels']],path_records=len(doc['paths']),area_records=len(doc['rooms']),native='identity link'))
    closed={r['code']:r for r in proof['rows']}
    for k in coarse:
        parent=bpy.data.collections[id2(k)]
        ob=next(o for o in parent.objects if o['role']=='visual_massing_unapproved')
        assert code(ob)==k and digest_m(ob.data)==closed[k]['body_sha']and np.array_equal(np.array(ob.matrix_world),np.eye(4))
    built={r['code']for r in read(FOOTPRINT)['parts']if r['relation']!='outside'}
    assert len(built)==180
    summary=dict(source_white=len(registered),extra_candidates=sorted(sc),retained_interiors_in_file=len(inside),original_mesh_faces=sum(len(o.data.polygons)for c in s.collection.children_recursive if c.name.startswith('R17_Out_')for o in c.objects if o.type=='MESH'),
             new=sorted(new),new_details=sorted(arr,key=lambda x:x['code']),unaccepted_masses=len(coarse),
             all_keys=296,core_total=len(built),core_white=len(built&registered),core_added=len(built&new),core_remaining=len(built&coarse),
             core_remaining_ids=sorted(built&coarse),coarse_outside=len(coarse-built))
    assert summary['original_mesh_faces']==read(VER/'装配复验/full.json')['exterior']['count']['faces']
    return summary
def pin_views(s):
    root=group(s,'R17.2 · 连续区域校核相机')
    data=[
      ('A02','核心区全景',[410.,-1573.,1609.],[175.,-40.,17.],1480.,44.),
      ('A03','教工寓所与松涛园',[241.,468.,208.],[362.,247.,20.],303.,48.),
      ('A04','一教至旧二教',[345.,83.,159.],[183.,198.,17.],294.,48.),
      ('A05','正北全图',[0.,0.,2118.],[0.,0.,10.],2000.,48.),
      ('A06','东区南端与校园边缘',[544.,-267.,106.],[661.,-141.,15.],205.,46.),
      ('A07','南部教学组团',[-290.,-826.,540.],[19.,-443.,18.],698.,48.),
      ('A08','中轴北半段与两旁新旧交界',[306.,-231.,359.],[61.,100.,19.],610.,46.)]
    for k,v in live().items():
        a=one_doc(k)['contact']
        approach=(a.get('paths') or [a])[0]
        chain=approach.get('polyline_xyz') or approach.get('existing_ground_only_xyz')
        if chain:
            p=np.asarray(chain[-1],float);u=p-np.asarray(chain[-2],float)
        elif 'axis'in approach:
            p=np.asarray(approach['axis'],float);u=p-np.asarray((approach['turns']or[approach['road']])[-1],float)
        else:
            p=np.asarray(approach['end_xyz'],float);u=p-np.asarray(approach['start_xyz'],float)
        u[2]=0.;u/=np.linalg.norm(u)
        side=np.array([u[1],-u[0],0.])
        side_dist=2.15;back=7.6
        if k=='000058':back,side_dist=3.76,-1.21
        if k in ('000057','000054'):back,side_dist=5.48,-1.51
        if k=='000045':back,side_dist=6.44,2.65
        if k=='000050':back,side_dist=4.37,-2.89
        if k=='000046':back,side_dist=4.41,2.21
        if k=='000087':back,side_dist=5.00,2.51
        if k=='000100':back,side_dist=5.40,2.84
        if k=='000112':back,side_dist=4.65,-1.12
        eye=p-back*u+side*side_dist+[0,0,1.70]
        aim=p+u*1.7+[0,0,2.18]
        data.append(('P'+k[-3:],'入口 '+k,eye.tolist(),aim.tolist(),None,30.))
    if '000045' in live():
        tel=read(HIGH/'批次26/000045_南校园建筑 045/北面复拍相机.json')
        data.append(('T346','原通讯楼北口 · 对照',tel['eye'],tel['aim'],None,tel['lens']))
    data.extend([('M00','松涛园上空 · 马岗顶',[365.,343.,87.],[380.,231.,20.],None,45.),
      ('M01','马岗顶东南坡',[438.,207.,16.33],[427.,218.,18.81],None,31.),
      ('T340','原附小二栋 · 西南',[170.5,158.,21.08],[184.,172.,22.44],None,32.),
      ('T338','马岗堂南庭 · 树荫下',[267.64,175.86,24.65],[270.15,190.12,26.49],None,29.),
      ('T339','附小旧址 · 补录独立候选',[155.46,140.94,21.11],[170.97,151.12,23.36],None,31.),
      ('T324','白德理屋 · 西南低翼',[374.4,184.48,18.30],[392.98,205.35,20.81],None,36.),
      ('T332','惠师礼屋 · 廊角',[340.85,225.96,19.81],[326.15,238.45,21.97],None,28.),
      ('T329','威林宾屋 · 北檐和老虎窗',[405.49,272.72,17.80],[422.42,259.53,19.58],None,31.),
      ('M02','331 至 328 的横向支路',[345.65,245.56,25.31],[334.07,221.80,20.62],None,31.),
      ('M03','马岗顶 · 航拍 07:12 屋脊约束',[372.5,427.11,161.65],[366.605,273.7067,-9.618],None,59.58)])
    if 'mondo'in sys.argv:
        photo=read(VER/'南庭麦冬形态与植床.json')['figure_camera']
        data.extend([('F273','马岗堂南院 · 校园影像273',photo['eye'],photo['target'],None,photo['lens']),
                    ('F338low','南庭麦冬 · 近地',[269.51,177.93,23.95],[269.87,180.53,23.38],None,43.),
                    ('F338foot','南庭麦冬 · 树下露土',[272.81,170.55,25.03],[271.85,172.10,23.38],None,46.)])
    for ident,label,xyz,aim,scale,lens in data:
        d=bpy.data.cameras.new('实位 '+ident);o=bpy.data.objects.new(ident+' · '+label,d)
        root.objects.link(o);o.location=xyz;o.rotation_euler=(Vector(aim)-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
        o['r17_anchor']=ident;o['r172_metric_camera']=True;d.display_size=.32;d.lens=lens
        if scale:d.type='ORTHO';d.ortho_scale=scale
        d.clip_start=.055;d.clip_end=5000.
        if ident=='M03':d.shift_x=-71./568.;d.shift_y=190./568.
        if ident=='A02':s.camera=o
    s.render.resolution_x=1570;s.render.resolution_y=1460;s.render.resolution_percentage=100
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            space=area.spaces.active;space.camera=s.camera;space.region_3d.view_perspective='CAMERA';space.region_3d.view_camera_zoom=7.
            space.clip_end=5110.;space.clip_start=.04;space.shading.type='SOLID';space.shading.color_type='MATERIAL'
            space.shading.light='STUDIO';space.overlay.show_overlays=False;space.region_3d.view_location=(175.,-40.,17.)
    return [r[0]for r in data]
def read_parent(path=BASE):
    assert digest(SURF)==BASE_SHA172
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    assert len(check_link(s))==101
    return s
def build():
    t0=time.time();added=live();proof=read(PROOF)
    assert proof['passed']and digest(CTX)==proof['library_sha']and PROTO['passed'] and PROTO['sha256']==digest(BASE)
    s=read_parent();print('surveyed parent',len(s.objects),mem(),flush=True)
    before=marks(s);original_camera=s.camera
    assert before[1]==set(RECEIVED_IN)
    if s.get(guard.GATE):
        # West-gate predecessor already contains an earlier, smaller mask. Preserve all original
        # point coordinates and lower modifiers, removing only this obsolete generated filter.
        assert KEY=='west_lake_gate'
        for obj in list(s.objects):
            if not obj.get(guard.OWN):continue
            assert not obj.library and not obj.data.library
            old=obj.modifiers[0]
            assert old.type=='NODES'and old.node_group.get(guard.GATE)==s[guard.GATE]
            obj.modifiers.remove(old)
            obj.data.attributes.remove(obj.data.attributes[guard.GATE])
        del s[guard.GATE]
        prior=bpy.data.node_groups.get(guard.NAME)
        if prior:prior.name='前轮校核 · 保留旧位'
    original=s.collection.children['Building_Massing']
    origins={code(o) for o in original.all_objects if o.type=='MESH' and not o.hide_render}
    assert set(added)-{'SCX339'}<=origins and len(origins)==198
    c=group(s,'R17.2 · 延续体量 · 未验收')
    import_groups(s,CTX,[id2(k)for k in sorted(origins-set(added))],parent=c)
    c=group(s,'R17.2 · 原位补建 · 室内与外观')
    for k in added:import_groups(s,DEST/(k+'.blend'),['R172_Out_'+k,'R172_In_'+k],parent=c)
    s.collection.children.unlink(original);s.view_layers[0].update()
    properties(s);s['r172_receipt']='复核/总图原位装配.json'
    s['scope']='B25 原位补建与道路。原场景的98份室内在分区载入，新增楼栋以原坐标同场显示。'
    s['R172_added']=sorted(added);s['project_stage']='R17.2 · 南校园核心连片 · 过程检查'
    s['r172_parent_sha']=digest(BASE);s['r172_projection_sha']=digest(FOOTPRINT)
    pin=pin_views(s)
    if 'grove'in sys.argv:
        import grove_install172
        grove_install172.prepare()
    geo=land.tie(s,added)
    print('grade',land.verify(s,geo),flush=True)
    extra={}
    if 'grove'in sys.argv:
        import grove_install172 as grove
        extra['grove']=grove.install(s)
    if 'rods'in sys.argv:
        import rod_install172 as rods
        hinges,table=rods.install(s)
        path=SHAPES/'细杆与弯接'/(KEY+'.json.gz');write(path,table)
        extra['rods']=dict(details=path.relative_to(REV).as_posix(),hash=digest(path),**hinges)
    if 'optics'in sys.argv:
        import pilot_light172 as optics
        extra['optics']=optics.install(s,added)
    if 'verge'in sys.argv:
        import verge172
        extra['verge']=verge172.install(s)
    if 'mondo'in sys.argv:
        import mondo_native172 as mondo
        extra['mondo']=mondo.install(s)
    if 'sports'in sys.argv:
        import sport_install172 as sport
        extra['sport']=sport.install(s)
    s.view_layers[0].update()
    scan=check_models(s,added,proof,RECEIVED_IN)
    entry_note(s,scan)
    if KEY!='full':
        s.camera=original_camera
        s.render.resolution_x=1360
        s.render.resolution_y=round(1360*2./3.)if PROTO['camera']=='F01'else 850
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type=='VIEW_3D':area.spaces.active.camera=original_camera
    print('native',scan['new'],scan['core_remaining'],mem(),flush=True)
    save(s,MASTER)
    write(RECEIPT,dict(version='R17.2',sha256=digest(MASTER),inputs=digest(PLANIN),initial=file_stamp(BASE),additions=added,rests=digest(CTX),
          scope=digest(FOOTPRINT),geometry=scan,land=geo,extras=extra,cameras=pin,profile=None,video=False,
          time=round(time.time()-t0,2),unchanged_ground_signature=BASE_SHA172,interpretation='脚点和高程均指保存模型，推定布局与高度不视为测量。'))
    print('saved',MASTER.stat().st_size,round(time.time()-t0,1),mem(),flush=True)
def file_stamp(p):return dict(filename=p.name,size=p.stat().st_size,hash=digest(p))
def verify():
    t0=time.time();log=read(RECEIPT);assert log['sha256']==digest(MASTER) and digest(PLANIN)==log['inputs']and digest(CTX)==log['rests']
    bpy.ops.wm.open_mainfile(filepath=str(MASTER),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    assert s['active_display_profile']=='null' and s['video_stage']=='paused' and s.frame_start==s.frame_end
    assert s.unit_settings.scale_length==1. and s['origin_guard']==digest(SURF)==BASE_SHA172
    assert s.camera['r17_anchor']==('A02'if KEY=='full'else PROTO['camera'])
    links=check_link(s)
    added=live();check=check_models(s,added,read(PROOF),RECEIVED_IN)
    actual_inside=sum(len(o.data.polygons)for c in s.collection.children_recursive if c.name.startswith('R17_In_')for o in c.objects if o.type=='MESH')
    assert actual_inside==PROTO['interior']['count']['faces'],(KEY,actual_inside,PROTO['interior']['count'])
    if KEY!='full':
        reference=read(VER/'总图原位装配.json')
        assert set(reference['geometry']['new'])==set(added)
        for key in ('approaches','cuts'):
            assert log['land'][key]==reference['land'][key],(KEY,key,'site mismatch')
    assert check==log['geometry']
    if 'grove'in log['extras']:
        import grove_install172
        guard.RECORD=grove_install172.OMIT
    check_site=land.verify(s,log['land'])
    print('positions',len(added),check_site,flush=True)
    confirm={}
    if 'grove'in log['extras']:
        import grove_install172 as grove
        confirm['grove']=grove.verify(s,log['extras']['grove'])
    if 'rods'in log['extras']:
        import rod_install172 as rods
        data=log['extras']['rods'];src=REV/data['details']
        assert digest(src)==data['hash'] and data['inputs']==digest(rods.STAMP)
        confirm['rods']=rods.verify(s,data,read(src))
        print('reopened joints',KEY,confirm['rods']['totals'],flush=True)
    if 'optics'in log['extras']:
        import pilot_light172 as optics
        confirm['optics']=optics.verify(s,log['extras']['optics'])
    if 'verge'in log['extras']:
        import verge172
        confirm['verge']=verge172.review(s)
        assert confirm['verge']==log['extras']['verge']
    if 'mondo'in log['extras']:
        import mondo_native172 as mondo
        confirm['mondo']=mondo.verify(s)
        assert confirm['mondo']==log['extras']['mondo']
    if 'sport'in log['extras']:
        import sport_install172 as sport
        confirm['sport']=sport.verify(s,log['extras']['sport'])
    lit=[o for o in s.objects if o.type=='LIGHT'and o.get('role')=='r17_area_lamp']
    assert len(lit)==492 and not any(a.data.energy>.001 for a in lit)
    assert len(links)==102+len(added)+int('verge'in log['extras'])+int('mondo'in log['extras'])
    write(QA2,dict(passed=True,scene=digest(MASTER),links=links,grade=check_site,extra=confirm,origin=[s['origin_east_m'],s['origin_north_m'],s['h0_display_m']],
           control=check,blender=bpy.app.version_string,scene_receipt=digest(RECEIPT),lights_at_day=0,archived_areas=8,exterior_lamps=len(lit),seconds=time.time()-t0,
           region=KEY,regional_interiors=RECEIVED_IN,regional_faces=actual_inside,entry_camera=s.camera.get('r17_anchor'),relative_file=MASTER.relative_to(REV).as_posix()))
    print('re-opened',check['core_white'],check['core_added'],check['core_remaining'],len(links),mem(),flush=True)
if __name__=='__main__':
    if 'build'in sys.argv:build()
    else:verify()
