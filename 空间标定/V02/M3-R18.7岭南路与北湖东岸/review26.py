from edition26base import *
def install():
 qa=EXT/'复核/北湖东'
 qa.mkdir(exist_ok=True,parents=True)
 for p in CHECK.glob('*.json'):shutil.copyfile(p,qa/p.name)
 shutil.copyfile(DATA/'plants.npz',qa/'树群.npz')
 for p in ['model.json','evidence.json','资料与建模依据.md','轮廓核对.png']:shutil.copyfile(B29/p,qa/p)
 for p in ['286独立复核.json','北湖院楼取位.json','286白模取景.json']:shutil.copyfile(REPORT/p,qa/p)
 s=(BASE/'独立复核.py').read_text('utf8').replace('*R18.7.blend','*R18.8.blend').replace('len(links)==131','len(links)==132').replace("'R18_Grove':66","'R18_Grove':83")
 s=s.replace(" result=dict(revision='R18.7',",''' assert s['r188_edition']=='R18.8'
 sub=QA/'北湖东';b29=rd(sub/'model.json')
 obs={str(o.get('component_id')):o for c in ('R172_Out_000286','R172_In_000286')for o in bpy.data.collections[c].all_objects if o.type=='MESH'}
 assert len(obs)==rd(sub/'286独立复核.json')['components'] and '000286'in rooms
 assert seen['SYSU/R172/000286/body'].hide_render and seen['SYSU/R172/000286/body'].hide_viewport
 for row in b29['control_points']:
    obj=obs[row['component_id']];vert=obj.matrix_world@obj.data.vertices[row['vertex_index']].co
    assert np.linalg.norm(np.array(vert)-row['expected_xyz'])<.01
 for row in b29['rooms']:
    for key in row['fixture_ids']:assert obs[key]['room_id']==row['id']
 for k,num in rd(sub/'院落装配.json')['objects'].items():
    assert len(seen[k].data.polygons)==num and not seen[k].hide_render
 plants=np.load(sub/'树群.npz')['p'];total=[];err=[]
 for k,num in rd(sub/'树组装配.json')['counts'].items():
    ob=seen[k];me=ob.data;assert len(me.vertices)==num and ob.modifiers and not ob.hide_render
    ref=np.empty(num,'i');me.attributes['r188_index'].data.foreach_get('value',ref);total.extend(ref.tolist())
    pos=np.empty((num,3),'f');me.vertices.foreach_get('co',pos.ravel())
    err.append(float(np.max(np.abs(pos@np.asarray(ob.matrix_world)[:3,:3].T+np.asarray(ob.matrix_world)[:3,3]-plants[ref,:3]))))
 assert sorted(total)==list(range(len(plants))) and max(err)<.00018
 assert sum(o.get('r188_footprint',0)>0 for o in bpy.data.objects)>=3
 for row in rd(sub/'退植.json'):
    assert seen[row['key']].data.attributes['plant_scale'].data[row['index']].vector.length==0
 print('east',len(obs),len(plants),max(err),flush=True)
 result=dict(revision='R18.8',components286=len(obs),plant188=len(plants),''')
 assert "revision='R18.8'" in s
 (EXT/'独立复核.py').write_text(s,'utf8')
if __name__=='__main__':install()
