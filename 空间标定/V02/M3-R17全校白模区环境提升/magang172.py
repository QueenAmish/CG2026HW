"""Calibrate the skylines and interleaving canopies in the former school and Magang ridge.
Use roof-centre scale and the negative space in aerial 07:12. Trunk positions are estimates."""
from grow172 import *
from approach172 import unit
from constraint172 import TARGETS
from shapely.geometry import mapping
from shapely.ops import nearest_points
from shapely.affinity import rotate
from scipy.spatial import cKDTree
from collections import defaultdict
from apron340_172 import SIGN as GRADEFILE,REPORT as GRADE_REPORT
from court172 import OVER,DIR
RAWONLY=PLAN/'大图冠位初案.json.gz'
REVISIT=VER/'林缘实图调整.json'
VARIED=PLAN/'林下散布可用域.npz'
def retain():
    if not RAWONLY.exists()or'source_snapshot'not in read(SETTLED)['summary']:
        write(RAWONLY,read(SETTLED))
def branch():
    retain()
    tr=np.load(ALPHA/'现行实例树位.npz');old=tr['plants'];names=tr['id'].tolist();names_to_index={n:j for j,n in enumerate(names)}
    a=read(RAWONLY);before=a['rows'];review=read(TARGETS)
    aperture=read(CONTACT)
    root_mask=shape(aperture['protection']['shape'])
    previous=read(DEV/'实际建筑与母地形.json')['buildings']
    buildings={k:shape(row['shape'])for k,row in previous.items()}
    extras=[]
    for f in OVER.glob('*.geojson'):
        for feature in read(f)['features']:
            row=feature['properties'];t=shape(feature['geometry'])
            if row['use']=='building':buildings[row['code']]=t
            elif row['use']=='reserve':extras.append(t)
    # The parent view is 2021 footage from the north. Approximate stand hierarchy and vegetation openings.
    # Ground calibration uses native metres and the repeatable signed terrain. No replacement of real XY.
    g=cf.Grid();src=np.load(GROOT);chm=src['chm'];real=src['woodland_fidelity']
    target=box(265.,172.,479.,293.).union(box(110,119,275,309))
    wood=sh.union_all([p for p in buildings.values()if p.distance(target)<35]+extras,grid_size=.001)
    solid=wood.union(root_mask)
    paths=sh.union_all([shape(c['geometry'])for c in aperture['paths'].values()])
    bmask=g.raster(wood)
    ground_support=src['available']>0
    roads=np.minimum(src['hard_distance'],distance_transform_edt(~g.raster(paths),sampling=g.pitch))
    building_dist=distance_transform_edt(~bmask,sampling=g.pitch)
    usable=ground_support&~g.raster(root_mask)&~bmask
    loc=distance_transform_edt(usable,sampling=g.pitch)
    np.savez_compressed(VARIED,valid=usable,distance=loc.astype('f'),road=roads.astype('f'),building=building_dist.astype('f'))
    active_names=set(review['old_exclusions']) | {r['tree']for r in review['blocked']}
    retained=np.array([n not in active_names for n in names])
    current=old[retained].copy();oldid=np.asarray(names)[retained];oldforms=tr['form'][retained]
    zero=np.array([[*r['xy_z_m'],r['crown_radius_m'],r['height_m'],*r['crown_offset_xy_m']]for r in before])
    occupied=np.r_[current,zero]
    code=oldid.tolist()+[r['id']for r in before]
    offsets=read(GRADE_REPORT)['changes']+read(VER/'338庭院与329转角复验.json')['changes']
    dz={v['id']:v['dz']for v in offsets}
    rng=np.random.default_rng(1702318)
    massing=box(306,186,453,281);neighbour=box(115,127,267,307)
    corrections={};tallies=Counter();extra_anchor={}
    for j,x in enumerate(occupied):
        name=code[j]
        point=Point(*x[:2])
        dense=massing.covers(point)
        if not dense and not neighbour.contains(point):continue
        if not name.startswith('R17_CHM')and not name.startswith('R172_GROVE_'):continue
        gap=wood.distance(point)
        if gap<3.1 or paths.distance(point)<.98:continue
        row,col=g.indices(x[None,:2]);r,c=int(row[0]),int(col[0])
        weight=math.exp(-.5*sum(np.square((x[:2]-[378,233])/[93,56])))
        # Matched roof-line ratios: some trees just above one storey, mature neighbours over four.
        dd=float(chm[r,c]);mature=dd>8.9 or rng.random()<(.63 if dense else .49)
        if not mature:continue
        h=max(x[4],min(20.,(.54*x[4]+.46*max(10.,dd))*1.17+rng.uniform(1.2,3.7)))
        if dense and x[4]>8:h=max(h,rng.uniform(13.3,17.9))
        cap=max(x[3],min(h*rng.uniform(.329,.46),gap*.92,7.89))
        cap=min(x[3]*1.57,cap)
        if x[4]<6.9:h=min(h,10.1)
        h=min(h,x[4]*1.69)
        if name in review['adjust']:
            cap=x[3]
            h=min(h,1.15*x[4])
        if j<len(current):
            sf=np.asarray([cap/x[3],cap/x[3],h/x[4]])
            corrections[name]=dict(factor=sf,reason='马岗顶 07:12 封闭树冠和低楼檐线'if dense else '东北旧校舍树下近照和林带',source_xyz=x[:3].copy())
        else:
            record=before[j-len(current)];record['crown_radius_m']=cap;record['height_m']=h
        if np.linalg.norm([cap-x[3],h-x[4]])>.07:tallies['held_larger']+=1
        occupied[j,3:5]=[cap,h]
    # Use non-uniform proposals and the neighbouring canopies, preserve the planted axes.
    coverage=cf.shade_from_points(g,occupied)
    targetmask=g.raster(target)
    allowed=targetmask&usable&(building_dist>3.42)&(loc>1.46)&(roads>1.43)
    rr,cc=np.where(allowed)
    q=g.positions(rr,cc)+rng.uniform(-.38,.38,(len(rr),2))
    dist,i=cKDTree(occupied[:,:2]).query(q,k=4)
    qshape=sh.points(q);heights=gaussian_filter(chm,3.1)
    score=(.47+.53*np.minimum(dist[:,0]/7.,1.))*(1-.39*np.minimum(coverage[rr,cc],1))*rng.uniform(.46,1.,len(rr))
    prev=[];picked=[]
    priority=[]
    from garden_places172 import open_glade
    for j in np.argsort(score)[::-1]:
        x,y=q[j];r=rr[j];c=cc[j];yc=heights[r,c]
        if open_glade((x,y)):continue
        mg=306<x<454 and 185<y<285
        # Avoid densifying over the unplanted sports centre and front plazas.
        if y>277 and x>296:continue
        if not mg and (x<112 or (x<160 and y>207)or (x>247 and y<157)):continue
        if not mg and yc<3.3 and real[r,c]==0:continue
        if dist[j,0]<3.43:continue
        if (x-201)**2+(y-118)**2<33**2:continue
        if any((x-x1)**2+(y-y1)**2<3.71**2 for x1,y1,_,_ in prev):continue
        p=Point(x,y);gap=wood.distance(p);road=paths.distance(p)
        if gap<3.29 or road<1.24:continue
        one=rng.uniform()
        if one<.49:habit='rounded_broadleaf'
        elif one<.71:habit='fig_forked'
        elif one<.87:habit='tall_broadleaf'
        else:habit='open_canopy'
        large=gap>4.34 and dist[j,0]>4.76
        h=(rng.uniform(12.45,20.4)if large else rng.uniform(6.05,11.89))
        h=min(21.8,(h*.86+min(yc+5,19.5)*.14))
        if not large and rng.random()<.42:habit='small_dappled'
        rad=min(gap*.96,max(1.98,h*rng.uniform(.324,.466)),7.)
        base_clear=max(3.53,.72*rad+2.11)
        if dist[j,0]<base_clear:continue
        if (dist[j]/(rad+occupied[i[j],3])).min()<(.627 if mg else .71):continue
        if any(math.hypot(x-x1,y-y1)<max(.80*(ra+rad),4.3)for x1,y1,ra,_ in prev):continue
        if not mg and road<1.45 and h<8.8:continue
        # More interlock above the lanes than on either facade.
        free_edge=nearest_points(p,wood)[1];delta=unit(np.asarray([x,y])-np.asarray(free_edge.coords[0]))
        angle=math.atan2(delta[1],delta[0])+rng.uniform(-.24,.24);slope=rng.uniform(.027,.123)
        vec=np.array([math.cos(angle),math.sin(angle)])
        record=dict(id=f'R172_CANOPY_{r:04}_{c:04}',form=habit,district=group(x,y),xy_z_m=[x,y,0],height_m=float(h),crown_radius_m=float(rad),
                    original_rotation_rad=angle,crown_offset_xy_m=vec*slope*rad*1.54,crown_sector_scales=rng.uniform(.71,1.23,12),diameter_m=rad*rng.uniform(.103,.168),
                    target_band='core',local_chm_mean_m=float(yc),visual_band='near',closest_code=None,building_clearance_m=gap,
                    available_m=float(min(road,loc[r,c])),old_nearest_trunk_m=dist[j,0],evidence='photo_scaled_stand_inferred_site',
                    tilt=slope,row=int(r),column=int(c),public_reference='航拍 07:12'if mg else'340 西南及 346 北侧、旧校舍树群')
        prev.append((x,y,rad,h));picked.append(record)
    from garden_places172 import photo_trees,C,A
    for key,x,y,form,h,r,az,tilt in photo_trees():
        pos=C+np.array([x,y])@A;pt=Point(pos)
        assert paths.distance(pt)>1.21 and wood.distance(pt)>2.8
        picked.append(dict(id='R172_PHOTO_'+key,form=form,district='library_axis',xy_z_m=[*pos,0.],height_m=h,crown_radius_m=r,
            original_rotation_rad=az,crown_offset_xy_m=.31*np.array([math.cos(az),math.sin(az)]),crown_sector_scales=[1.]*12,
            diameter_m=.87 if key=='338-OLD'else .367,target_band='core',visual_band='near',closest_code='000046',
            available_m=min(paths.distance(pt),wood.distance(pt),3.4),building_clearance_m=wood.distance(pt),old_nearest_trunk_m=float(cKDTree(current[:,:2]).query(pos)[0]),
            evidence='photo_estimated',public_reference='马岗堂南院 · 2021 校园影像第273张，未测树位',tilt=tilt))
    print('supports',len(picked),len(corrections),tallies,flush=True)
    # Complete root contact, constrained by public and unpaved clearance.
    centres=np.array([o['xy_z_m'][:2]for o in picked])
    rays=[];lengths=[]
    for j,row in enumerate(picked):
        angles=np.arange(6)*math.tau/6+row['original_rotation_rad']+rng.uniform(-.21,.21,6)
        scale=np.minimum(row['available_m']-.23,row['diameter_m']*rng.uniform(1.56,2.61,6))
        ray=centres[j]+(np.column_stack([np.cos(angles),np.sin(angles)])*scale[:,None])[:,None,:]*np.array([.23,.52,.79,1.])[None,:,None]
        rays.extend([centres[j],*ray.reshape(-1,2)])
    rays=np.asarray(rays)
    stats,record=field(rays)
    with np.load(GRADEFILE)as q,np.load(PLAN/'329坡脚连续过渡.npz')as hills:
        graded=au.TriangleField(np.concatenate([q['new'],hills['new']]))
        z,_=graded.hit(rays);idx=np.isfinite(z);stats[idx,0]=z[idx]
    where=stats.reshape(-1,25,5);rays=rays.reshape(-1,25,2)
    woodland=[];keepers=[]
    for j,row in enumerate(picked):
        z,lab,sl,who,face=where[j,0]
        if not math.isfinite(z)or lab!=1 or sl>.41:continue
        row['xy_z_m'][2]=float(z);row['origin_face']=int(face);row['tile']=record[int(who)]['key'];row['surface_index']=int(who)
        probes=[]
        for r in range(6):
            first=r*4+1;trial=where[j,first:first+4];xy=rays[j,first:first+4]
            if np.any(trial[:,1]!=1) or np.max(abs(np.diff(np.r_[z,trial[:,0]])))>.109:continue
            if root_mask.distance(LineString(xy))<.16:continue
            probes.append(dict(anchors=[dict(xy_z_m=[*p,float(v[0])],tile=int(v[3]),face=int(v[4]))for p,v in zip(xy,trial)]))
        if len(probes)>=3:a['roots'][row['id']]=dict(root_trials=probes)
        else:row['visual_band']='context'
        if row['public_reference'].startswith('航拍'):woodland.append(row['id'])
        keepers.append(row)
    assert sum(r['id'].startswith('R172_PHOTO_338') for r in keepers)==3,[(r['id'],where[i,0].tolist())for i,r in enumerate(picked)if r['id'].startswith('R172_PHOTO_338')]
    a['rows']=before+keepers
    # Re-sample every root, including sites selected by broad-area CHM before the local terraces.
    for row in a['rows']:
        extra=a['roots'].get(row['id'],{}).get('root_trials',[])
        positions=[row['xy_z_m']]+[p['xy_z_m']for q in extra for p in q['anchors']]
        xy=np.asarray(positions)[:,:2];x,y=xy[0]
        if not (161.<x<427. and 145.<y<277.):continue
        at,_=graded.hit(xy)
        for z,p in zip(at,positions):
            if np.isfinite(z):p[2]=float(z)
    a['environment_growth']=dict(previous_size=corrections,shift_with_grade=offsets)
    # Test actual stand density in the same world windows before/after. Crown radii are *proxies*.
    trial=np.array([[*x['xy_z_m'],x['crown_radius_m'],x['height_m'],*x['crown_offset_xy_m']]for x in keepers])
    res=np.vstack([occupied,trial])
    start=cf.shade_from_points(g,np.vstack([old[retained],zero]))>0
    end=cf.shade_from_points(g,res)>0
    acres={}
    for name,win in [('马岗顶六栋',box(315,201,440,267)),('原附小斜列',box(170,159,271,305)),('中轴东北段',target)]:
        mask=g.raster(win)
        acres[name]=dict(before=float(start[mask].mean()),after=float(end[mask].mean()),proposal_trunks=int(np.count_nonzero(sh.contains_xy(win,res[:,0],res[:,1]))))
    photo=HIGH/'批次25/magang-courts/private/21_432.jpg'
    note=dict(original=digest(RAWONLY),photo=digest(photo),when='BV1Y3411i7wY · 07:12',site='屋脊上下分布、林冠互穿与林隙，不推断每一株树种和中心',
              verified_magang_new=len(woodland),existing_calibrated=len(corrections),stand_scales=acres,
              supplemental=len(keepers),anchors=len(a['roots']),changed_whole=sum(v['dz']<-.01 for v in offsets))
    write(REVISIT,note)
    a['summary'].update(source_snapshot=digest(RAWONLY),contact_revision=digest(REVISIT),added=len(a['rows']),root_survey=len(a['roots']),
        calibration=note,occupied_count=len(current),sources=Counter(v['evidence']for v in a['rows']),district=Counter(v['district']for v in a['rows']),
        form=Counter(v['form']for v in a['rows']),in_core=Counter(v['target_band']for v in a['rows']))
    for k,subset in [('selected',g.raster(shape(read(SCOPE2)['outline']))&(src['scope']>0)),('all',src['scope']>0),
      ('verified_woodland',(real>0)&(src['available']>0)),('transitions',(src['mixing']>0)&(src['available']>0))]:
        a['summary']['area'][k]['proposal']=float(end[subset].mean())
    write(SETTLED,a);write(AUDIT,dict(plan=digest(SETTLED),**a['summary']))
    print('real',len(keepers),len(woodland),acres,flush=True)
if __name__=='__main__':branch()
