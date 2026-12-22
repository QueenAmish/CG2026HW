"""Read back the real thresholds after the basement correction. 
The old tests run too, including every single trigger on sites that have changed ownership.
"""
import bpy,sys,hashlib,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
import world171 as main
import north_join17 as north
import floor_capture171 as floor
from north_io17 import get_xyz
from ground17 import pull
from mathutils import Vector
ARCH='r171_accessible_soil_input'
def floor_pair(code,role,xy):
    # Independently prove the old diagnostic point is now inside two *real* floor surfaces.
    desc=read(floor.SPACE/(code+'.json'))
    assert digest(LIBS/(code+'.blend'))==desc['input']
    f=floor.SPACE/(code+'.npz')
    assert digest(f)==desc['result']
    with np.load(f)as field:
        vertices=field['tri'][np.isin(field['owner'],[i for i,r in enumerate(desc['parts'])if r['id']==role])]
    assert len(vertices),role
    bvh=BVHTree.FromPolygons(vertices.reshape(-1,3).tolist(),np.arange(3*len(vertices)).reshape(-1,3).tolist(),all_triangles=True)
    top=bvh.ray_cast((*xy,60.),(0.,0.,-1.),90.)[0]
    low=bvh.ray_cast((*xy,-7.),(0.,0.,1.),90.)[0]
    assert top is not None and low is not None,(role,xy)
    return [float(low.z),float(top.z)]
def song_check(s):
    x=main.song_doors17
    q=x.review(s)
    source,sites=x.terrain_objects(s)
    current=x.ray_reader(s,sites)
    failures=[];below=[]
    menu=read(x.PLAN)['preview']
    border=menu['278_south']['retained_boundary']
    for r in q['failed']:
        if r['site']!='278_south'or r.get('reason')!='local_seam_has_no_surface':
            failures.append(r);continue
        # These old outer-ring points are actually in a room, underneath the structural ceiling.
        xy=r['xy']
        z0=next(y['public_z_m']for y in border if y['xy']==xy)
        basement=floor_pair('000278','slab-B1',xy)
        l1=floor_pair('000278','slab-L1',xy)
        ok=bool(basement[-1]<z0<l1[0] and current(*xy)is None)
        below.append(dict(xy=xy,retired_public_z=z0,lower_bounds=basement,upper_bounds=l1,no_intrusion=ok))
        if not ok:failures.append(r)
    assert q['receiver_stamp_preserved']
    outside=0
    for key,entry in menu.items():
        for route in entry['routes']:
            h=current(*route['xy'])
            if h is None or abs(h-route['final_ground_z_m'])>.01 or h-route['tread_z_m']>.018:
                failures.append((key,route['xy'],'tread elevation'))
            else:outside+=1
    return dict(passed=bool(not failures and len(below)==23 and outside==sum(len(y['routes'])for y in menu.values())),
       failed=failures,verified_route_controls=outside,retained_and_moved_contacts=q['reviewed_surfaces'],
       old_screen=q,changed_controls=below,reason='门下原公共地面筛点处于9.05至13.18之间的真实房间内，保留它们会堵塞地库。用地库顶底板和楼梯复核。')
def parent_stamp(o):
    m=o[ARCH]
    co=pull(m.vertices,'co','f',3).astype(float)@np.array(o.matrix_world.to_3x3()).T+np.array(o.matrix_world.translation)
    h=hashlib.sha256()
    for q in (co,pull(m.polygons,'loop_start','i'),pull(m.loops,'vertex_index','i'),pull(m.polygons,'material_index','i')):
        h.update(np.ascontiguousarray(q).tobytes())
    return h.hexdigest()
def north_check(s):
    state=read(north.D/'岸石与水面白模复验.json')['installation']
    visible={cid(o):o for o in s.objects if o.get('r17_north_display')and o.type=='MESH'}
    assert set(visible)==set(state['geometry'])
    changed=[k for k,o in visible.items()if north.gsig(o)!=state['geometry'][k]]
    assert changed==[state['changes']['P14']['updated']],changed
    key=changed[0];edit=visible[key]
    assert parent_stamp(edit)==state['geometry'][key]
    # Identity of all unedited assets and of the source of P14 is therefore fixed.
    # Re-run the archived check on the parent. The live test below reads the actual lake geometry by XY.
    active=edit.data
    oldslots=[(x.material,x.link)for x in edit.material_slots]
    try:
        edit.data=edit[ARCH]
        prior=north.recheck(s,state)
        assert prior['passed']
    finally:
        edit.data=active
        for slot,(p,l)in zip(edit.material_slots,oldslots):
            if slot.link!=l:slot.link=l
            if slot.material!=p:slot.material=p
        s.view_layers[0].update()
    assert north.gsig(edit)!=state['geometry'][key]
    tables={k:north.cast_for(o)for k,o in visible.items()}
    site={k:tables[g['updated']]for k,g in state['changes'].items()if g['updated']}
    grade=[v for k,v in site.items()if k>='P11']
    dry=tables['R152/SHORE/CAP'];base=tables['R152/SHORE/MORTAR'];water=tables[north.constants.LAKE]
    meta=read(north.D/'地表转接记录.json')
    shore=np.load(north.PLAN);xy=shore['rim_center'];norm=shore['rim_normal']
    z=float(north.constants.DISPLAY_Z);bank=[]
    for i,(a,n) in enumerate(zip(xy,norm)):
        j=(i+1)%len(xy)
        land=north.highest(grade,a+.355*n)
        center=(xy[j]+a)*.5
        stone=north.at(dry,center);mortar=north.at(base,center);lake=north.at(water,a-.65*n)
        assert all(v is not None for v in (land,stone,mortar,lake))
        bank.append([abs(lake-z),mortar-z,stone-z,abs(land-meta['spts'][i]),land-stone])
    bank=np.asarray(bank)
    assert max(bank[:,0])<.0001 and min(bank[:,2])>.27 and max(bank[:,3])<.0004
    paving=[]
    for control in read(north.D/'原石板随坡.json')['controls']:
        h=north.at(site[control['key']],control['xyz'][:2])
        assert h is not None
        paving.append(abs(h-control['xyz'][2]))
    assert max(paving)<.006
    held=[];below=[]
    for control in meta['checks']:
        if control['kind']!='land':continue
        k=control['k'];old=control['xyz']
        if k!='P14':xyz=site[k][1][control['ix']].mean(0)
        else:
            h=north.at(site[k],old[:2]);assert h is not None
            xyz=np.array([old[0],old[1],h])
        r=float(np.linalg.norm(xyz-old))
        if r<.00015:held.append(r);continue
        assert k=='P14'and control['ix']==1141,control
        lo,hi=floor_pair('000049','B1-structural-floor',old[:2])
        assert lo<xyz[2]<hi and abs(xyz[2]-.559)<.0001
        below.append(dict(old=old,actual=xyz,plate=[lo,hi],header=k,index=control['ix'],case='学人馆实体地库板内'))
    assert len(below)==1 and len(held)+len(below)==prior['terrain']['points']
    all_ground=grade.copy()
    for o in s.objects:
        if o.type!='MESH'or o.hide_render or cid(o)in visible or not cid(o).startswith('CAMPUS/TERRAIN/'):continue
        bb=np.array([o.matrix_world@Vector(q)for q in o.bound_box])
        lo,hi=bb.min(0),bb.max(0)
        if lo[0]<213 and hi[0]>92 and lo[1]<635 and hi[1]>456:all_ground.append(north.cast_for(o))
    liquid=[]
    for delta in [.55,1.5,2.25,5.6]:
        for t in xy-delta*norm:
            if north.at(water,t)is not None:liquid.append(north.highest(all_ground,t))
    assert len(liquid)==prior['whole']['north']['liquid_probes'] and max(liquid)<z-.02
    landings={}
    for k,v in read(north.D/'两处门坪接砖.json')['controls'].items():
        plate=tables['R17/NORTH/JOIN/'+k];soil=site[v['sheet']]
        errors=[];deltas=[]
        for x,y,_,h in v['contact']:
            p=north.at(plate,(x,y));g=north.at(soil,(x,y))
            errors.append(abs(p-h));deltas.append(p-g)
        assert max(errors)<.001 and min(deltas)>.004 and max(deltas)<.009
        landings[k]=dict(test_n=len(errors),max_error_m=max(errors),exposure=[min(deltas),max(deltas)])
    return dict(passed=True,archived_test=prior,changed=changed,held_controls=len(held),held_maximum_m=max(held),moved_into_real_slab=below,
        pavement=dict(points=len(paving),maximum_error_m=max(paving)),site_joint=landings,
        whole=dict(controls=len(bank),max_water_error=max(bank[:,0]),max_soil_error=max(bank[:,3]),
         north=dict(liquid_probes=len(liquid),relict_terrain_above_water=0)),live_checksum=north.gsig(edit))
