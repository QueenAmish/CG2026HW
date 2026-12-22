"""Fit R17 street objects to the saved public surface. Void above the street, real contacts below."""
import bpy,sys,math,numpy as np,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project17 import *
sys.path[:0]=[str(R16/'生活细节'),str(ROOT/'道路/北门接回')]
from prop_assets162 import contact_points
from survey_candidates import source_grid,cast,saved_surface_kind,classification
import north_gate17
TD=ROOT/'公共设施'
BASEMAP=PRE/'北湖/去旧岸二次接合白模.blend'
LIGHT_TYPES=['street','lantern','globe','slim']
KERNEL='r17_street_placements'
LEGEND={'street':'校道悬臂灯','globe':'五球庭灯','slim':'单头细杆灯','lantern':'八棱园灯','bench':'木石长凳','bin':'两分类桶','bicycle':'停放单车','rack':'停放架','marker':'参观小牌'}
def grid_for(scene):
    return source_grid(scene,additional_collections=(north_gate17.ROOT_COLLECTION,))
def ground(xy,grid,dg):
    return cast(*xy,12.,grid,dg,above=31.,below=21.)
def eligible(hit,kind):
    if not hit:return False
    desc=str(hit['material'] or '').lower()
    if any(x in desc for x in ['水面','lake','water','屋','包边','顶盖','壁灯','栏杆','平台盖板','球场','桥拱','桥腹','隧道','行车','斑马','沥青','车行','道路','机动车']):return False
    if hit.get('saved_surface_kind') in ['stone','water','bank','bridge','lake']:return False
    if hit['normal_z']<.982:return False
    if any(x in desc for x in ['road','path','parking','driveway','车道','绿道','跑道']):return False
    if kind in LIGHT_TYPES:
        if hit['feature_id'].startswith(('CAMPUS/PAVE/','CAMPUS/R05','R17/BANK','R17/NORTH/JOIN')):
            return False
        if hit.get('saved_surface_kind') in ['paving','hard','bank_stone','stone','contact_hard']:return False
        if any(x in desc for x in ['石板','花岗岩','道路','paving','台阶','walk','踏面','缝面','铺','步行','frontage','广场','前场']):return False
    if kind in ['rack','bicycle'] and hit['normal_z']<.997:return False
    return True
def props(r):
    kind,key=r['kind'],r['key'];t=r['yaw'];xy=r['xy']
    if kind!='cycle_pair':return [dict(kind=kind,xy=xy,yaw=t,id=key)]
    q=np.array(xy);out=[]
    for p in read(R16/'生活细节/落位.json')['placements'][3:6]:
        angle=t-math.radians(79.);mat=np.array([[math.cos(angle),-math.sin(angle)],[math.sin(angle),math.cos(angle)]])
        body=mat@(np.array(p['center_m'])-np.array([45.,431.3]))
        out.append(dict(kind=p['kind'],xy=(q+body).tolist(),id=key+'/'+p['id'].split('/')[-1],yaw=angle+math.radians(p['yaw_degrees']),
            variant=p.get('variant',''),stand_side=p.get('stand_side',-1)))
    return out
def test(r,it,grid,dg,fail):
    kind=it['kind'];xy=it['xy'];u=it['yaw'];rot=np.array([[math.cos(u),-math.sin(u)],[math.sin(u),math.cos(u)]])
    h=ground(xy,grid,dg)
    if not eligible(h,kind):fail['no_or_wrong_surface']+=1;return
    if kind in LIGHT_TYPES:
        contacts=np.array([[math.cos(j*math.pi/4)*.14,math.sin(j*math.pi/4)*.14]for j in range(8)]+[[0.,0.]])
    else:contacts=np.array(contact_points(it))
    ground_points=[]
    for p in contacts:
        hit=ground(xy+rot@p,grid,dg)
        if not eligible(hit,kind):fail['patch_seam_or_curb']+=1;return
        ground_points.append(hit)
    ground_z=np.array([f['z_m']for f in ground_points])
    a=np.column_stack((contacts, np.ones(len(contacts))))
    coeff=np.linalg.lstsq(a,ground_z,rcond=None)[0];slope=float(np.linalg.norm(coeff[:2]))
    err=float(max(abs(a@coeff-ground_z)))
    if slope>(.115 if kind in LIGHT_TYPES else .063) or err>(.005 if kind in LIGHT_TYPES else .011):fail['grade_or_residual']+=1;return
    if kind=='bench':
        # Include feet and chair approach. Do not place a seat looking into a wall or a steep drop.
        for p in [[-.46,-.74],[.46,-.74]]:
            c=ground(xy+rot@p,grid,dg)
            if not c or abs(c['z_m']-coeff[2])>.139:fail['bench_front']+=1;return
    return dict(**it,position=[*xy,float(coeff[2])],name=r['name'],support=h['feature_id'],district=r['district'],
         source=r['source'],late=r['late'],near=r['nearest_part'],original=r['survey_target'],inclination=coeff[:2].tolist(),surface=h['material'],
         max_residual=err,grade=slope,tree_distance=r['tree_clearance'],contact_local=contacts.tolist(),ground_z=ground_z.tolist())
def planned_candidates(scene,grid,dg):
    pool=read(TD/'落位候选.json.gz')['proposals'];result=[];flags=Counter()
    for k,rows in sorted(pool.items(),key=lambda item:(item[0].startswith('PATH'),item[0].startswith('KEEP'),item[0])):
        kind=rows[0]['kind'];lamp=kind in LIGHT_TYPES
        for r in rows:
            x,y=r['xy']
            if any((x-q['xy'][0])**2+(y-q['xy'][1])**2<(14.1 if lamp and q['kind']in LIGHT_TYPES else 2.25)**2 for q in result):
                flags['spacing']+=1;continue
            parts=[test(r,it,grid,dg,flags)for it in props(r)]
            if all(parts):
                result+=parts;break
    return result,flags
def test_grounds(records,grid,dg):
    bad=[];checked=0;maximum=0
    for q in records:
        x,y=q['xy'];sy=math.sin(q['yaw']);cy=math.cos(q['yaw'])
        for i,(p,g) in enumerate(zip(q['contact_local'],q['ground_z'])):
            c=ground([x+p[0]*cy-p[1]*sy,y+p[0]*sy+p[1]*cy],grid,dg)
            checked+=1
            if not c or abs(c['z_m']-g)>.018:
                bad.append((q['id'],i,None if not c else c['z_m']-g))
            else:maximum=max(maximum,abs(c['z_m']-g))
    return dict(count=checked,miss=bad,max_error_m=maximum,passed=not bad)
def run():
    bpy.ops.wm.open_mainfile(filepath=str(BASEMAP),load_ui=False,use_scripts=False)
    scene=bpy.context.scene;north_gate17.apply(scene,False)
    scene.view_layers[0].update()
    grid=grid_for(scene);dg=bpy.context.evaluated_depsgraph_get()
    records,flags=planned_candidates(scene,grid,dg)
    special=read(R16/'生活细节/落位.json')['placements'][0]
    row=dict(name=special['label'],kind='bench',key='NORTH/WEST-GROVE/BENCH-01',xy=special['center_m'],
        yaw=math.radians(special['yaw_degrees']),district='north_lakes',source=['R16.2','lawn'],late=False,
        nearest_part='000049',survey_target=special['center_m'],tree_clearance=None)
    extra=test(row,props(row)[0],grid,dg,flags)
    if extra and 2.3<extra['position'][-1]<3.85:records.append(extra)
    report=test_grounds(records,grid,dg)
    assert report['passed']
    out=dict(mode='display_inferred',baseline=digest(BASEMAP),candidates=digest(TD/'落位候选.json.gz'),
        guards=flags,applied_counts=Counter(r['kind']for r in records),by_district=Counter(r['district']for r in records),
        grouped=Counter(k for k in LIGHT_TYPES for r in records if r['kind']==k and r['late']),support_tests=report,objects=records)
    write(TD/'现场落位.json',out)
    print('controls',report,flush=True);print(out['applied_counts'],out['by_district'],flush=True)
if __name__=='__main__':run()
