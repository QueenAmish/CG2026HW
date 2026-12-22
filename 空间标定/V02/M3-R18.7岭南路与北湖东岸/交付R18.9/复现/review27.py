from sector27 import *
folder=next((SCHOOLS/'批次29').glob('000103*'))
def install():
 d=RELEASE/'复核/英东南';d.mkdir(exist_ok=True,parents=True)
 for f in [*[TRACE/q for q in ['219地形改接.json','219避让.json','219拼合.json','吊灯.json']],*[folder/n for n in ['model.json','制作回读.json','资料与建模依据.md','evidence.json','验收记录.md']]]:
    shutil.copyfile(f,d/f.name)
 s=(PREV/'独立复核.py').read_text('utf8').replace('*R18.8.blend','*R18.9.blend').replace('len(links)==132','len(links)==135').replace("'R18_Grove':83","'R18_Grove':100")
 c=RELEASE/'复核/园东与西片';c.mkdir(exist_ok=True,parents=True)
 for k in ['000133','000275']:
    p=next((SCHOOLS/'批次30').glob(k+'*'))
    a=c/k;a.mkdir(exist_ok=True)
    for name in ['model.json','site_handoff.geojson','资料与建模依据.md','evidence.json','主审回读.json','主审联查.json','主审指纹.json','主审结论.md','商服入口证据与修订.md','R03快递入口复验.md','验收记录.md']:
        if (p/name).is_file():shutil.copyfile(p/name,a/name)
 for f in TRACE.glob('*.json'):
    if f.name.startswith(('西片','生活区','公共面测试点','商铺吊顶灯位','体量屋面内部缝','门外单车','园东路商铺步道','园东路三株','树池冠幅','园东店面柱间接缝','351','275','屋面补件','保存窗位配件')):shutil.copyfile(f,c/f.name)
 shutil.copyfile(TEMP/'streetplants.npz',c/'西片锚点.npz')
 s=s.replace('def run(i):',(W/'verifyMarket27.py').read_text('utf8')+'\ndef run(i):')
 assert 'def inspect_neighborhood' in s
 s=s.replace(" result=dict(revision='R18.8',",''' assert s['r189_edition']=='R18.9'
 sub=QA/'英东南'
 b103=rd(sub/'model.json')
 tank={str(o.get('component_id')):o for c in ('R172_Out_000103','R172_In_000103')for o in bpy.data.collections[c].all_objects if o.type=='MESH'}
 assert len(tank)==87 and '000103' in rooms and len(tank['219/site.patch'].data.polygons)==tank['219/site.patch']['r189_patch']
 assert seen['SYSU/R172/000103/body'].hide_render and seen['SYSU/R172/000103/body'].hide_viewport
 for row in rd(sub/'219地形改接.json'):assert len(seen[row['key']].data.polygons)==row['final']
 for row in b103['control_points']:
    obj=tank[row['component_id']];vert=obj.matrix_world@obj.data.vertices[row['vertex_index']].co
    assert np.linalg.norm(np.array(vert)-row['expected_xyz'])<.01
 for row in b103['rooms']:
    for key in row['fixture_ids']:assert tank[key]['room_id']==row['id']
 hide=rd(sub/'219避让.json')
 for row in hide['drop']+hide['shift']:assert seen[row['key']].data.attributes['plant_scale'].data[row['j']].vector.length==0
 assert sum(o.get('r189_mask',0)>0 for o in bpy.data.objects)>=3
 neighborhood=inspect_neighborhood(s,seen,rooms)
 result=dict(revision='R18.9',neighborhood=neighborhood,tank219=len(tank),''')
 assert "revision='R18.9'" in s
 (RELEASE/'独立复核.py').write_text(s,'utf8')
if __name__=='__main__':install()
