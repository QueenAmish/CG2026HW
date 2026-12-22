from base23 import *
def install():
 s=(ORIG/'独立复核.py').read_text('utf8')
 s=s.replace("*R18.4.blend","*R18.5.blend").replace("revision='R18.4'","revision='R18.5'")
 s=s.replace("'R18_Road':334,'R18_Grove':34","'R18_Road':336,'R18_Grove':51")
 s=s.replace("len(h.data.polygons)==rd(QA/'绿地/新增生长面.json')['n']","len(h.data.polygons)==rd(QA/'东区与怀士堂/追加生长面.json')['final']")
 s=s.replace(" result=dict(revision='R18.5',",''' assert s['r185_edition']=='R18.5'
 assert control.get('r185_avoid')==3 and gn.get('r185_avoid')==7
 assert control.get('r185_athletic') and gn.get('r185_athletic')
 supplemental=QA/'东区与怀士堂'
 host=[o for o in s.objects if str(o.get('component_id','')).startswith('R185/129/')]
 assert len(host)==5 and sum(len(o.data.polygons)for o in host)>62000
 assert all(o.type=='MESH' and not o.hide_render and len(o.data.polygons)for o in host)
 assert len([o for o in s.objects if o.get('r185_site')])==7
 for rs in rd(supplemental/'场地分类.json'):
    ob=seen[rs['key']]
    assert ob['r185_site']==rs['id'] and abs(ob['r185_reassigned']-rs['area'])<.02
 for key in ('CAMPUS/R06/ENTRY/000129','CAMPUS/R06/HUAISHI/CURB'):
    assert seen[key].hide_render and seen[key].hide_viewport
 for item in rd(supplemental/'铺面装配.json')['cover']:
    ob=seen[item['key']]
    assert len(ob.data.polygons)==item['faces'] and not ob.hide_render
    top=np.empty(item['faces'],'?')
    ob.data.attributes['r185_top'].data.foreach_get('value',top)
    assert int(top.sum())==item['pieces']
 folders=[q for q in s.objects if q.get('r185_count')]
 assert len(folders)==17 and sum(len(o.data.vertices)for o in folders)==rd(supplemental/'群落装配.json')['total']
 assert all(not o.hide_render and len(o.modifiers)for o in folders)
 for k,(raw,status) in rd(supplemental/('看台分区%d.json'%i)).items():
    ob=seen[k]
    assert ob.get('r185_hold_count')==status and ob.modifiers[0].type=='NODES'
    assert 'r185_hold' in ob.data.attributes
 for k,(raw,status) in rd(supplemental/'看台共享层.json').items():
    assert seen[k].get('r185_hold_count')==status
 assert sum(int(q.get('r185_removed_axis',0))for q in s.objects if not q.library)==2
 for rise in range(1,13):
    bank=s.objects['YD.Arc.%02d'%rise]
    assert bank.get('r185_seat_sections')==1 and len(bank.data.polygons)==rd(supplemental/'分段看台重建.json')['segments'][rise-1]['n_faces']
 result=dict(revision='R18.5',tiles185=7,plant185=sum(len(o.data.vertices)for o in folders),hall129detail=len(host),''')
 (DELIVERY/'独立复核.py').write_text(s,encoding='utf8')
 q=DELIVERY/'复核/东区与怀士堂';q.mkdir(parents=True,exist_ok=True)
 for f in QA.iterdir():
    if f.suffix in ('.gz','.json') and not f.name.startswith('场景') and f.stat().st_size:shutil.copyfile(f,q/f.name)
if __name__=='__main__':install()
