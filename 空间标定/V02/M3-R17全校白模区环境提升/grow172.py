"""Grow irregular, light-seeking cohorts from two independent canopy signals and occupied ground.
The DEM is never queried for a finished root. Final support comes from the signed scene meshes."""
from rim172 import *
from approach172 import CONTACT,ALPHA
from scipy.ndimage import gaussian_filter,uniform_filter,maximum_filter,distance_transform_edt,map_coordinates
from scipy.spatial import cKDTree
from shapely.ops import nearest_points
from shapely.geometry import Point,LineString
from shapely.prepared import prep
from collections import defaultdict
import time
sys.path.insert(0,str(ALPHA))
import transition_fields171 as cf
SETTLED=PLAN/'原位树冠草木172.json.gz'
AUDIT=VER/'乔冠补足与根域净空.json'
GROOT=TEMP/'林缘全图原场.npz'
AREAS=SETTLED.parent/'乔木约束备查172.json'
LOCK='c4b94579b9784eac37472f2b892675225e6c5847e12c434da4463656b55af8cd'
def field(xy):
    """Paired exact uppermost hits. Build at most one tile-sized STRtree at a time."""
    out=np.full((len(xy),5),np.nan);out[:,0]=-np.inf
    q=read(cf.INDEX);assert q['parent']==LOCK
    for ix,item in enumerate(q['objects']):
        lo=np.array(item['minimum'][:2]);hi=np.array(item['maximum'][:2])
        good=np.nonzero(((xy>=lo)&(xy<=hi)).all(1))[0]
        if not len(good):continue
        with np.load(cf.tile(item))as f:
            tri=f['tri'];lab=cf.support_kind(item,f);face=f['face']
        n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        keep=n[:,2]>1.e-7
        if not np.any(keep):continue
        idx=np.flatnonzero(keep)
        poly=sh.polygons(tri[keep,:,:2])
        tree=sh.STRtree(poly);i,k=tree.query(sh.points(xy[good]),predicate='covered_by')
        if len(k):
            k=idx[k];i=good[i]
            top=tri[k,0]
            z=top[:,2]-((xy[i]-top[:,:2])*n[k,:2]).sum(1)/n[k,2]
            slope=np.linalg.norm(n[k,:2],axis=1)/n[k,2]
            order=np.argsort(z);i0=i[order];valid=(z[order]>out[i0,0])
            j=order[valid]
            out[i[j]]=np.c_[z[j],lab[k[j]],slope[j],np.full(len(j),ix),face[k[j]]]
        del poly,tree,tri
    return out,q['objects']
def group(x,y):
    if y>300:return 'north_lakes'
    if x>495 and y>=70:return 'east_residences'
    if x>236 and y<80:return 'east_lake_hill'
    if x< -350 and y< -240:return 'west_lake_gate'
    if y< -248:return 'southern_academic'
    if x< -178:return 'west_courts'
    if y<85:return 'heritage_axis'
    return 'library_axis'
def study():
    begin=time.time();seed=260215325;rng=np.random.default_rng(seed)
    baseline=read(ALPHA/'全图树冠参照.json');assert digest(GROOT)==baseline['sha']
    g=cf.Grid();dom=read(CONTACT);scope=read(SCOPE2)
    crop=g.raster(shape(scope['outline']))
    with np.load(GROOT)as q:d={k:v.copy()for k,v in q.items()}
    reservations=shape(dom['protection']['shape'])
    # Reserve known near-term structures and sight lines by evidence, even before their delivery.
    candidates=[reservations]
    for f in sorted((PLAN/'未来屋面遮让').glob('*.geojson')):
        candidates.extend(shape(rec['geometry'])for rec in read(f)['features'])
    cad=[(170.,151.,20.,12.,-11.0),(183.,172.,21.,12.,-11.5),(135.,144.,26.,25.,-10.7),(138.,182.,37.,22.,-10.7)]
    from shapely.affinity import rotate
    for x,y,w,t,ang in cad:
        candidates.append(rotate(box(x-w*.5,y-t*.5,x+w*.5,y+t*.5),ang))
    # Keep the heart of the central promenade, the front arc of the hall and athletic lawns legible.
    new_edges=sh.union_all(candidates,grid_size=.001)
    trigger=g.raster(new_edges)
    reserve_dist=distance_transform_edt(~trigger,sampling=g.pitch).astype('f')
    chm=d['chm'];available=(d['available']>0)&~trigger
    normals=read(DEV/'实际建筑与母地形.json')['buildings']
    order=list(normals)
    lots=[shape(normals[i]['shape'])for i in order]
    bn=sh.STRtree(lots)
    filled=g.raster(sh.union_all(lots,grid_size=.002))
    building=np.minimum(distance_transform_edt(~filled,sampling=g.pitch),d['building_distance'])
    ok=d['woodland_fidelity']>0
    margin=np.minimum(d['distance'],reserve_dist);margin=np.minimum(margin,building)
    with np.load(ALPHA/'现行实例树位.npz')as q:
        old=q['plants'];keys=q['id'];oldforms=q['form']
    off={v['tree']for v in read(DEV/'树脚与实楼交叠.json')['offending']}
    keep=np.array([x not in off for x in keys])
    old=old[keep];keys=keys[keep];oldforms=oldforms[keep]
    cached=cf.shade_from_points(g,old)>0
    light=np.clip(1.-gaussian_filter(cached.astype('f'),sigma=6.5)*1.13,.01,1.)
    dense=d['contiguous']/255.
    height=gaussian_filter(np.clip(chm,0.,24.),sigma=2.7)
    # Retain lawn, open courts, historic gaps and access routes; only fall back to aesthetic inference
    # for sheltered gaps attached to existing woody patches, never for disconnected empty land.
    has=(ok & (height>5.51) & (dense>.317))|((height>6.35)&(dense>.565)&(chm>5.15))
    basic=available&(margin>1.53)&(building>3.5)&(d['hard_distance']>1.56)&(reserve_dist>2.4)
    keep_inferred=(d['mixing']>0)&(dense>.31)&(height>3.45)&(light<.95)&(light>.28)&crop
    suited=basic&~cached&(has|keep_inferred)
    # Avoid crowding minor roadside cameras with low branches.
    score=(.38+.62*light)*(.50+.5*np.minimum(height/16.,1.))*(.86+.14*np.clip(margin/4.,0,1))*(.54+.46*ok)
    score*=.82+.18*crop
    cloud=gaussian_filter(rng.normal(size=score.shape).astype('f'),sigma=3.8)
    score*=np.clip(1.+cloud,.77,1.26)
    quality=np.where(suited,score*(.48+.52*rng.random(score.shape)),0.)
    hot=suited & (quality==maximum_filter(quality,4))
    iy,ix=np.where(hot);idx=np.argsort(quality[iy,ix])[::-1]
    xy=g.positions(iy,ix);xy+=rng.uniform(-.31,.31,(len(ix),2))
    candidates=sh.points(xy)
    target,neighbor,mindist=(*bn.query_nearest(candidates,all_matches=False,return_distance=True)[0],None)
    closest=sh.distance(candidates,np.array(lots,dtype=object)[neighbor])
    assert np.array_equal(target,np.arange(len(target)))
    trunk=cKDTree(old[:,:2]);prev=cKDTree(old[:,:2]+old[:,5:7])
    near,ii=trunk.query(xy,k=4);lightgap,jj=prev.query(xy,k=6)
    patch=defaultdict(list);sites=[];grid=9.
    from garden_places172 import open_glade
    for j in idx:
        x,y=xy[j];r,c=iy[j],ix[j]
        if open_glade((x,y)):continue
        if x>202 and x<266 and 406<y<452:continue
        high=height[r,c];ash=light[r,c];allowed=bool(crop[r,c])
        if near[j,0]<2.95:continue
        if not has[r,c] and rng.random()>.37:continue
        if not allowed and rng.random()>.47:continue
        key=(int(x//grid),int(y//grid))
        local=[pt for a in range(key[0]-2,key[0]+3)for b in range(key[1]-2,key[1]+3)for pt in patch.get((a,b),())]
        hc=high*rng.uniform(.82,1.14)+rng.uniform(.4,1.55)
        if high<7:hc*=.90
        if not has[r,c]:hc=min(hc,7.)
        hc=max(4.1,min(22.8,hc))
        tall=hc>12.7
        s=0 if hc<7.01 else 2 if tall else 1
        likelihood=[(.58,.34,.03,.04,.01),(.08,.30,.32,.12,.18),(.0,.18,.28,.33,.21)][s]
        form=rng.choice(['small_dappled','open_canopy','rounded_broadleaf','tall_broadleaf','fig_forked'],p=likelihood)
        fadj={'small_dappled':.344,'rounded_broadleaf':.39,'open_canopy':.416,'tall_broadleaf':.311,'fig_forked':.448}[form]
        rad=max(1.53,min(8.4,hc*fadj*rng.uniform(.77,1.16)))
        near_old=np.min(near[j]/(.82*old[ii[j],3]+.68*rad))
        if near_old<(.85 if s else .73):continue
        if np.min(lightgap[j]/(old[jj[j],3]+rad))<(.62 if s else .54):continue
        if hc<7.0 and min(d['hard_distance'][r,c],reserve_dist[r,c])<rad*.91+1.3:continue
        if closest[j]<rad*1.31+1.38:rad=min(rad,(closest[j]-1.02)*.72)
        if rad<1.36 or rad<hc*.20 or closest[j]<3.55:continue
        if any((x-i)**2+(y-p)**2<max(3.28,(rad+l)*.88)**2 for i,p,l in local):continue
        # Direct the mature scaffold away from the nearest obstruction and into light.
        angles=np.arange(12)*math.pi/6
        signals=np.c_[np.cos(angles),np.sin(angles)]
        loc=np.c_[r-signals[:,1]*rad/g.pitch,c+signals[:,0]*rad/g.pitch].T
        dist=map_coordinates(margin,loc,order=1)
        window=map_coordinates(light,loc,order=1)
        weight=np.minimum(1.,dist/4.)*.58+window*.42
        facing=np.argmax(weight+rng.uniform(-.16,.16,len(weight)))
        direction=signals[facing]+rng.uniform(-.12,.12,2);drift=direction*rng.uniform(.058,.21)*rad
        margin_dist=min(float(d['hard_distance'][r,c]),float(reserve_dist[r,c]),float(closest[j]))
        girth=np.clip(rad*rng.uniform(.083,.152),.17,.98)
        patch[key].append((x,y,rad))
        sites.append(dict(id=f'R172_GROVE_{r:04}_{c:04}',form=str(form),district=group(x,y),xy_z_m=[x,y,0.],
            column=int(c),row=int(r),height_m=hc,crown_radius_m=rad,original_rotation_rad=float(rng.uniform(0.,math.tau)),crown_offset_xy_m=drift,
            crown_sector_scales=list(np.clip(.68+weight*.45+rng.uniform(-.07,.07,12),.64,1.16)),diameter_m=girth,
            evidence='inferred_CHM_and_cover_or_ortho'if ok[r,c]else 'inferred_from_contiguous_growth' if has[r,c]else 'inferred_small_tree',
            available_m=margin_dist,building_clearance_m=closest[j],closest_code=order[neighbor[j]],old_nearest_trunk_m=near[j,0],
            target_band='core'if allowed else 'peripheral',local_chm_mean_m=float(high),visual_band='near'if allowed and hc>8.9 else'context'))
    print('seeds',len(sites),Counter(s['evidence']for s in sites),flush=True)
    # A separate small root survey per feeder tree traces each proposed root across the real TIN.
    positions=[];domains=[]
    for i,r in enumerate(sites):
        start=np.asarray(r['xy_z_m'][:2]);positions.append(start);domains.append((i,-1))
        if r['visual_band']=='near':
            reach=min(r['available_m']-.46,max(.53,r['diameter_m']*2.29))
            for l in range(6):
                angle=(l/6*math.tau+r['original_rotation_rad']+rng.uniform(-.28,.28))
                vec=np.array([math.cos(angle),math.sin(angle)])
                steps=(reach*rng.uniform(.65,1.06))*np.array([.29,.53,.78,1.])
                for j,s in enumerate(steps):
                    p=start+vec*s+np.array([-vec[1],vec[0]])*rng.uniform(-.054,.054)
                    positions.append(p);domains.append((i,l))
    positions=np.array(positions)
    table,fields=field(positions)
    projections=defaultdict(lambda:defaultdict(list))
    for j,(i,l)in enumerate(domains):projections[i][l].append(j)
    made=[];reject=Counter();trials={}
    for i,row in enumerate(sites):
        j=projections[i][-1][0];z,lab,sl,who,face=table[j]
        if not np.isfinite(z)or lab!=1 or sl>.53:reject['unconfirmed_ground']+=1;continue
        row['xy_z_m'][2]=float(z);row['origin_face']=int(face);row['tile']=fields[int(who)]['key'];row['surface_index']=int(who)
        if row['visual_band']=='near':
            anchors=[]
            for k,val in projections[i].items():
                if k<0:continue
                chk=table[val];pt=positions[val]
                if np.any(chk[:,1]!=1)or np.any(~np.isfinite(chk))or np.any(chk[:,2]>.54):continue
                if np.max(np.abs(np.diff(np.r_[z,chk[:,0]])))>.13:continue
                anchors.append(dict(anchors=[dict(xy_z_m=[*p,float(a[0])],tile=int(a[3]),face=int(a[4]))for p,a in zip(pt,chk)]))
            if len(anchors)>=3:trials[row['id']]=dict(root_trials=anchors)
            else:row['visual_band']='context'
        made.append(row)
    xy=np.array([r['xy_z_m'][:2]for r in made])
    zneigh=cKDTree(xy).query(xy,k=2)[0][:,1]
    rows=np.array([[*r['xy_z_m'],r['crown_radius_m'],r['height_m'],*r['crown_offset_xy_m']]for r in made])
    newcover=cached|(cf.shade_from_points(g,rows)>0)
    metrics={}
    for key,subset in [('selected',crop&(d['scope']>0)),('all',d['scope']>0),('verified_woodland',ok&available),('transitions',(d['mixing']>0)&available)]:
        metrics[key]=dict(area_m2=round(subset.sum()*g.pitch*g.pitch,3),initial=round(float(cached[subset].mean()),6),proposal=round(float(newcover[subset].mean()),6))
    summary=dict(ground=LOCK,seed=seed,source_2d=digest(GROOT),mask=digest(GATES2),target_scope=digest(SCOPE2),occupied_count=len(old),
           added=len(made),root_survey=len(trials),sources=Counter(s['evidence']for s in made),area=metrics,district=Counter(s['district']for s in made),
           previous_clearance_min_m=float(min(r['old_nearest_trunk_m']for r in made)),within_clearance_min_m=float(zneigh.min()),
           nearest_building_m=float(min(r['building_clearance_m']for r in made)),form=Counter(s['form']for s in made),in_core=Counter(s['target_band']for s in made),
           declined=reject,source_note='不将遥感中心当作树干。树干位置、形态与根展为同址冠高、地类、局部实图及组团遮挡约束下的试显。按冠幅圆估算投影比，非实测绿化率。')
    write(SETTLED,dict(summary=summary,rows=made,roots=trials))
    write(AUDIT,dict(plan=digest(SETTLED),**summary))
    print('passed',len(made),'roots',len(trials),metrics,round(time.time()-begin,1),flush=True)
GATES2=PLAN/'入户地被退出172.npz'
if __name__=='__main__':study()
