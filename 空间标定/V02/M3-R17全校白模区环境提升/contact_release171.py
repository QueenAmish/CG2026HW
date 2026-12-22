"""Independent spatial review of suspicious below-grade contacts in the saved lower-to-surface mesh.
Raw screening counts remain available beside the physical interpretation. No site geometry is modified.
"""
from thresholds171 import *
import csv,json
ROOTREC=VER/'下部净空与实际接合'
ROOTREC.mkdir(exist_ok=True)
def plate129():
    r=read(ROOT/'道路/怀士堂校友侧下沉梯/怀士堂下梯分面与通行回读.json')
    placement=np.array(r['local_origin'])
    mat=np.array([r['x_axis_east'],r['y_axis_north']])
    walk=r['full_width_checks'];supports=np.array([x['u_v']for x in walk])@mat+placement
    targets=np.array([x['tread_z']for x in walk])
    cover=Ground((supports.min(0)-2,supports.max(0)+2))
    cap,ix=cover.sample(supports)
    tri,_,_=interval('000129','lower-entry-landing')
    g=object.__new__(Walk);g.xyz=tri;g.prepare()
    real,idx=g.sample(supports)
    err=abs(real-targets)
    safety=cap-real
    original=r['uncut_approach_and_wall_checks']
    oldxy=np.array([q['u_v']for q in original])@mat+placement
    goal=np.array([v['prior']['z']for v in original])
    legacy=abs(cover.sample(oldxy)[0]-goal)
    return dict(passed=bool(np.max(err)<.002 and np.max(safety)<.001 and np.max(legacy)<.0003),
        positions=len(supports),step_z_error_m=float(np.max(err)),ground_peak_above_tread_m=float(np.max(safety)),protected=len(original),peak_outside_deviation_m=float(np.max(legacy)))
def plate168():
    npz=np.load(ROOT/'道路/东区168首层阳台/168首层阳台落地替换.npz')
    pts=npz['reference_plate_rays'];guard=npz['guard_rays']
    bounds=np.vstack([pts[:,:2],guard[:,:2]])
    z=Ground((bounds.min(0)-2,bounds.max(0)+2))
    key='CAMPUS/TERRAIN/3/1/0'
    soil=next(i for i,m in enumerate(probe.INDEXED['objects'])if m['key']==key)
    g=object.__new__(Walk);g.xyz=z.xyz[z.obj==soil];g.prepare()
    hs=g.sample(pts[:,:2])[0]
    actual=z.sample(pts[:,:2])[0]
    tags=pts[:,3].astype('i')
    diff=hs-pts[:,2]
    local=g.sample(guard[:,:2])[0]
    small=np.abs(z.sample(guard[:,:2])[0]-guard[:,2]);avail=np.isfinite(small)
    obs=read(ROOT/'道路/东区168首层阳台/168整列首层阳台复核.json')['balconies']
    threshold=min(q['deck_top_m']for q in obs.values())
    return dict(passed=bool(max(diff[tags==1])<.0007 and max(actual)<threshold-.0005 and avail.all()and max(small)<.00075),
          count=len(obs),top_limit=threshold,changed=int(sum(tags==1)),untouched=int(sum(tags==0)),
          highest_public_z_m=float(max(actual)),intersections=int(sum(actual>threshold+.0001)),
          high_target_error_m=float(np.max(abs(diff[tags==1]))),guard=int(len(small)),tile_guard=int(np.isfinite(local).sum()),neighbour_guard=int(sum(~np.isfinite(local))),guard_available=sum(avail),max_guard_m=float(np.max(small[avail])))
def stair113():
    records=read(ROOT/'建筑/科技园二期覆土/六井世界限界与清查.json')
    geo=records['scopes'];objects=probe.INDEXED['objects']
    p=[];v=[]
    for r in geo:
        coords=np.array(shape(r['polygon']).exterior.coords[:4])
        u=np.linspace(.017,.983,21);w=np.linspace(.019,.981,17)
        pp=coords[0]+(coords[1]-coords[0])[None,None,:]*u[None,:,None]+(coords[3]-coords[0])[None,None,:]*w[:,None,None]
        p.extend(pp.reshape(-1,2))
    q=np.asarray(p);a=Ground((q.min(0)-6.,q.max(0)+6.))
    h,k=a.sample(q)
    door=[]
    for t in records['saved_world_coordinate_verification']:door.extend(t['world_door_check_xy'])
    hall=np.array(door)[:,:2]
    after=a.sample(hall)[0]
    raw=np.load(SPACE/'合并后回读/场地005.npz')['tri'].astype('d')
    g=object.__new__(Walk);g.xyz=raw[np.cross(raw[:,1]-raw[:,0],raw[:,2]-raw[:,0])[:,2]>1.e-8];g.prepare()
    ground=object.__new__(Walk)
    ground.xyz=a.xyz[np.array([objects[y]['key']==records['tile_key']for y in a.obj])];ground.prepare()
    first=g.sample(hall)[0];now=ground.sample(hall)[0]
    available=np.isfinite(first)&np.isfinite(now)
    empty=np.isneginf(first)&np.isneginf(now)
    err=np.max(abs(now[available]-first[available]),initial=0.)
    return dict(passed=bool(len(geo)==6 and np.max(h)<7.32 and np.all(available|empty)and err<.0004),
        wells=len(geo),wells_occupied=len(p),peak_ground=float(np.max(h)),in_front=len(door),in_front_rechecked=int(sum(available)),empties=int(sum(empty)),maximum_change_m=err)
def equipment():
    records=[]
    for b in ('000113','000277','000282'):
        rule={'000113':'B1-STRUCTURAL-SLAB','000277':'369-L1-main-slab','000282':'B1-ROOF-DECK'}[b]
        mt,v,ids,fix,k,n,z,hz,lv=components(b)
        j=next(i for i,a in enumerate(mt['parts'])if a['id']==rule)
        soil=Ground([v[:,:,:2].min((0,1))-.21,v[:,:,:2].max((0,1))+.21])
        floor=min(lv)
        q=np.flatnonzero((fix[:,5]>floor-.085)&(fix[:,5]<floor+1.16))
        actual=soil.sample(fix[q,:2])[0]
        valid=actual>fix[q,5]+.041
        photos=sh.STRtree(sh.polygons(v[:,:,:2]))
        for index,alt in zip(q[valid],actual[valid]):
            xy=fix[index,:2];fi=photos.query(Point(xy),predicate='intersects')
            tx=fi[ids[fi]==j]
            a,b1=min(z[tx]),max(z[tx])
            inside=bool(a<alt<b1)
            covered=bool(alt>=b1)
            assert b1-a>.14
            assert min(a,alt)-floor>1.86 and (inside or covered)
            records.append(dict(code=b,fixture_index=int(index),source=mt['fixtures'][index],floor_m=floor,xyz=[*xy,alt],slab=rule,
                          slab_interval_m=[a,b1],classification='在上层实板厚度内'if inside else '位于真实顶板上方的保留覆土'))
    assert len(records)==15
    return records
def classify():
    rows=[];scores=Counter()
    wells=read(ROOT/'建筑/科技园二期覆土/合并版筛点分辨与车坡两头.json')['classified_samples']
    listed113={(round(v['world_xy'][0],4),round(v['world_xy'][1],4),round(v['floor_z_m'],2)):v['class'] for v in wells}
    deck=read(ROOT/'道路/162地库与庭面/162地库余点二次复核.json')
    plates=[(r['code'],r['z'],shape(r['plate']))for r in read(VOLUME)['floors']]
    # Extra full-width stair and ramp guards now exist as independent meshes.
    info,t,actors,_,classes,normal,zz,horizontal,levels=probe.components('000113')
    concrete=sh.STRtree(sh.polygons(t[:,:,:2]))
    for r in sorted(VER_ACTUAL.glob('??????.json')):
        b=r.stem;rec=read(r);before=read(OUT/r.name)
        assert rec['field_digest']==probe.INDEXED['parent']
        if not r.is_file():continue
        samples=np.load(AFTER/(b+'原穿入筛点.npz'))['samples']
        assert len(samples)==rec['incidents']
        classes=Counter();pending=[]
        if len(samples):
            for xy in samples:
                a,y,z,h,ceil,oi,fi=xy
                scope=[poly for code,depth,poly in plates if b==code and abs(z-depth)<.06]
                owner=probe.INDEXED['objects'][int(oi)]['key']
                if b=='000282':
                    if z>7:tag='已建地库顶板上方的保留庭面'
                    else:
                        j=next(t for t in deck['samples']if abs(t['xy_v01'][0]-a)<.00008 and abs(t['xy_v01'][1]-y)<.00008)
                        tag={'covered courtyard driving lane without a soffit':'庭面下车槽，补有独立盖板',
                            'covered courtyard shoulder beside lane':'庭下车槽侧缘','building-side strip outside driving surface':'楼内车槽侧壁外缘',
                            'north open cut shoulder outside driving surface':'北侧露天车槽肩部'}[j['classification']]
                elif b=='000113':
                    tag0=listed113.get((round(float(a),4),round(float(y),4),round(float(z),2)),'')
                    tag={'signed_garage_ramp_board_thickness':'车坡实板厚度带',
                         'retained_cover_beyond_L01_occupied_outline':'首层外覆土保留区',
                         'L01_slab_or_void_edge_near_structural_taper':'上板边或孔边收口'}.get(tag0,'科技园井后墙、板缘或坡端待核')
                    if '待核'in tag:
                        faces=concrete.query(Point(a,y),predicate='intersects')
                        mapped=[info['parts'][int(actors[v])]['id']for v in faces if t[v,:,2].max()>z-.04 and t[v,:,2].min()<h+3.66]
                        if owner.endswith(('/SOUTH-FASCIA','/NORTH-FASCIA')):tag='科技园内坡两侧独立压边'
                        elif any('CONCRETE-LIFT-SHAFTS'in x for x in mapped):tag='科技园实梯井后墙'
                        elif any('RETAINING-WALLS'in x for x in mapped):tag='科技园原周边挡土墙'
                        else:pending.append([a,y,z,h,tag0])
                elif b=='000272':tag='学一饭堂周壁保留带'
                elif b=='000278':tag='松涛园地库周壁保留带'if z<12 else '南门平台实板内部'
                elif b=='000102'and 'LINER'in owner:tag='西门入口两侧实体挡壁'
                elif b=='000288'and z>25:tag='南图西门平台内部'
                elif scope and min(u.boundary.distance(Point(a,y))for u in scope)<.0345:tag='实板外缘内侧窄收口'
                elif b=='000277' and 8.3395<h<8.7:tag='新馆主层实板厚度带'
                else:
                    tag='待逐点判读'
                    pending.append([a,y,z,h,owner])
                classes[tag]+=1
        scores.update(classes)
        row=dict(code=b,previous=before['incidents'],saved=rec['incidents'],probes=rec['samples'],classes=classes,unresolved=pending,
           fixtures=rec['labelled_occupied'],max_gap_m=max([p['peak_ground_over_floor_m'] for p in rec['low_levels']]))
        rows.append(row)
    assert len(rows)==98 and sum(scores.values())==sum(q['saved']for q in rows)
    return scores,rows
def run():
    assert AFTER.name in ['下沉梯回读','总装前通路复核']
    set_mode(False)
    observations={}
    for step in [HistoricHouse,SouthStone]:
        x=step();q=check(x,True,actual_path=AFTER)
        q['passed']=q['terrain_above']==0 and q['maximum_tread_error']<.001
        observations[x.key]=q
    for k,fn in [('000129',plate129),('000130',plate168),('000113',stair113)]:observations[k]=fn()
    for k,r in observations.items():print(k,r,flush=True)
    checked=equipment()
    tally,rows=classify()
    total_in=sum(q['previous']for q in rows);hits=sum(tally.values())
    assert sum(q['fixtures']for q in rows)==len(checked)
    print('screen',total_in,hits,tally,flush=True)
    result=dict(derived_surface=probe.INDEXED['parent'],source_fields=INDEXED['parent'],before=total_in,signals=hits,
        raw_test_points=sum(q['probes']for q in rows),sum_measured_signals=tally,by_building=rows,
        checked_fixture_probes=checked,detailed_checks=observations,verified_approaches=all(v['passed']for v in observations.values()),
        caution='信号是楼板上方的公共显示面高差，包含顶板覆土、墙芯、实体厚度及收边。检测只对采样点有效，不能直接推算问题数量、全楼通行性或工程土方。')
    write(VER/'下部空间逐项复核.json',result)
    with (TAGS/'地表与室内逐栋筛查.csv').open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.writer(f);w.writerow(['部件尾号','初筛','重开复筛','原筛基点','上方另有板或覆土的设备点','分类','尚需定位'])
        for x in rows:w.writerow([x['code'],x['previous'],x['saved'],x['probes'],x['fixtures'],'、'.join(k+' '+str(v)for k,v in x['classes'].items()),len(x['unresolved'])])
    for r in rows:
        if r['unresolved']:print('pending',r['code'],len(r['unresolved']),r['unresolved'][:1])
    assert result['verified_approaches']
if __name__=='__main__':run()
