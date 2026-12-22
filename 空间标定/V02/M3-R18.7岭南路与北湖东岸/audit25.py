from sector25 import *
import shutil
def build():
 s=(OUT24/'独立复核.py').read_text('utf8').replace('*R18.6.blend','*R18.7.blend').replace('len(links)==129','len(links)==131')
 s=s.replace("sorted((ROOT/'连片分区').glob('*.blend'))[i-1]","next((ROOT/'连片分区').glob('%02d_*.blend'%i))")
 s=s.replace(" result=dict(revision='R18.6',",''' assert s.get('r187_edition')=='R18.7'
 sub=QA/'岭南路与北湖东岸'
 for code,n in [('000005',1219),('000014',1572)]:
    old=seen['SYSU/R172/'+code+'/body']
    assert old.hide_render and old.hide_viewport and old.get('r187_replaced')
    assert code in rooms
    parts={o.get('component_id'):o for c in ['R172_Out_'+code,'R172_In_'+code]for o in bpy.data.collections[c].all_objects if o.type=='MESH'}
    assert len(parts)==n and all(q.get('part_id','').endswith(code) for q in parts.values())
    for ref in rd(sub/(code+'控制.json')):
        q=parts[ref['component_id']];pos=q.matrix_world@q.data.vertices[ref['vertex_index']].co
        assert np.linalg.norm(np.array(pos)-ref['expected_xyz'])<.01
 for row in rd(sub/'门前五路.json'):
    q=seen['R187/ENTRY/'+row['key']];assert not q.hide_render and q.data.polygons
 for row in rd(sub/'微地形.json'):
    q=seen[row['key']]
    assert q.get('r187_cut')==row['removal']
    assert len(q.data.polygons)==row['original']-row['removal']+row['added']+row['walls']
 for row in rd(sub/'门阶避让.json'):
    assert all(not seen[row['key']].data.attributes['plant_scale'].data[j].vector.length for j in row['ids'])
 assert sum(o.get('r187_guard',0)>0 for o in bpy.data.objects)>=3
 result=dict(revision='R18.7',B28=2,entries187=5,''')
 assert "revision='R18.7'"in s
 (OUT/'独立复核.py').write_text(s,'utf8')
 sub=OUT/'复核/岭南路与北湖东岸';sub.mkdir(exist_ok=True,parents=True)
 for k in CODES:write(sub/(k+'控制.json'),B28[k]['control_points'])
 for p in REPORT.glob('*.json'):shutil.copyfile(p,sub/p.name)
 for fn in ('资料与建模依据.md','evidence.json'):shutil.copyfile(W/fn,sub/fn)
if __name__=='__main__':build()
