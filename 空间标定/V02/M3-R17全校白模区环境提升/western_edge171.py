"""On the new 609 pedestrian strip, shift the few encroaching shrubs in situ. Preserve original sources."""
from pathlib import Path
import sys,bpy,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
import west_grove171 as west
from north_io17 import get_xyz
from ground17 import pull
SRC=VER/'园西湖北岸通路林下避让.json'
BANK=ROOT/'道路/西湖东北临水步道实景/西湖北岸步道与护岸限界.json'
FLAG='r171_609_saved_root_moves'
def current(s):
    return next(o for o in s.collection.children[west.GROUP].objects if cid(o)==west.CODE+'UNDER')
def verified(s):
    p=read(SRC)
    assert p['passed']and digest(BANK)==p['geometry']and p['plant_input']==digest(west.LOOK)
    entry=read(west.RECEIPT);cfg={v['id']:v for v in read(west.LOOK)['entries'] if v['id']not in entry['excluded']}
    targets={v['id']:v for v in p['controls']}
    assert len(targets)==20 and p['root_hits']==13
    ob=current(s);keys=list(ob['r171_w01_ids'])
    assert set(keys)=={k for k,v in cfg.items()if v['type']=='shrub'}
    ids=np.array([keys.index(k)for k in targets],dtype='i')
    for i in targets:
        assert targets[i]['soil']==cfg[i]['component']and np.max(abs(np.asarray(cfg[i]['xyz'])-targets[i]['from_xyz']))<.00001
    return ob,cfg,targets,ids
def fix(s,restore=False):
    ob,base,edited,ids=verified(s)
    world=get_xyz(ob);v=pull(ob.data.vertices,'co','f',3)
    assert not ob.library and not ob.data.library
    start=np.asarray([x['from_xyz'] for x in edited.values()])-[0.,0.,.003]
    dest=np.asarray([x['to_xyz'] for x in edited.values()])-[0.,0.,.003]
    if restore:start,dest=dest,start
    if abs(world[ids]-dest).max()<.00008:return
    assert abs(world[ids]-start).max()<.00008
    inv=np.asarray(ob.matrix_world.inverted())
    v[ids]=dest@inv[:3,:3].T+inv[:3,3]
    ob.data.vertices.foreach_set('co',v.ravel());ob.data.update()
    if restore:del ob[FLAG]
    else:ob[FLAG]=digest(SRC)
    s.view_layers[0].update()
def review(s):
    ob,base,editing,ids=verified(s)
    assert ob.get(FLAG)==digest(SRC)
    for k,case in editing.items():base[k]['xyz']=case['to_xyz']
    answer=west.checked_contacts(s,list(base.values()))
    report=read(SRC)
    return dict(passed=answer['passed']and report['minimum_crown_spare_m']>.08,all_original_controls=answer,
        prescribed=report['root_hits'],expanded_for_actual_leaf_reach=len(editing),unchanged_understory=report['kept'],
        minimum_crown_spare_m=report['minimum_crown_spare_m'],displacement_max_m=report['maximum_relocation_m'],revision=ob[FLAG])
def sweep(s):
    post=review(s);fix(s,True);prior=west.review(s);fix(s);restored=review(s)
    assert prior['passed'] and post['passed'] and restored==post
    return dict(passed=True,previous=prior,current=post,repeat_identical=True)
