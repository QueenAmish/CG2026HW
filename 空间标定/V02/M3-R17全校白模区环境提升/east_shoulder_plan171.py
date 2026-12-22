"""Metered, reversible shoulder behind the extant old stone waterline of East Lake.
Use only the two banks shown across from the previously surveyed foreground.
"""
from walk171 import *
import numpy as np,shapely as sh,math
from scipy.ndimage import gaussian_filter1d
from shapely.geometry import mapping,shape
from scipy.spatial import cKDTree
HERE=ROOT/'园林/园东湖对岸近水线'
ZONE=ROOT/'道路/园东湖西北岸承托'
ZONE.mkdir(exist_ok=True,parents=True)
CONTROL=HERE/'园东湖西北岸原岸与水位控制.json'
GEOS=HERE/'园东湖实测岸线水面与问题树脚.geojson'
BODY=ZONE/'园东湖后岸实面提取.npz'
LOG=ZONE/'园东湖岸顶转折与横断面.json'
DRY=ZONE/'园东湖北侧缓接与原树脚.geojson'
LAND=HERE/'对岸实面与树脚.npz'
profiles=read(CONTROL)
SH=profiles['water_display_m']
def sample(geom,order):
    q=np.concatenate([geom['t%03d'%n].astype(float)for n in order])
    w=object.__new__(Walk);n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
    w.xyz=q[n[:,2]>1.e-6];w.prepare()
    return w
def smoothstep(u):
    u=np.clip(u,0.,1.);return u*u*(3.-2.*u)
def mesh_flags(idx,rows):
    grid=np.arange(rows*idx,dtype='i').reshape(rows,idx)
    a=grid[:-1,:-1].ravel();b=grid[1:,:-1].ravel();c=grid[1:,1:].ravel();d=grid[:-1,1:].ravel()
    return np.vstack([np.c_[a,b,c],np.c_[a,c,d]])
def horizontal(path,p,q):
    return np.stack([np.interp(p,path,q[:,j])for j in range(q.shape[1])],-1)
def plan():
    assert digest(LAND)==profiles['current_geometry_npz_sha256']
    stored=np.load(LAND)
    water=shape(read(GEOS)['features'][0]['geometry'])
    footprint=sh.union_all(sh.polygons(np.vstack([stored['t002'],stored['t006']])[:,:,:2]),grid_size=.0002)
    view=box(*read(HERE/'对岸实面与树脚.json')['native_scope'])
    assert footprint.intersection(view).symmetric_difference(water).area<.035
    ground=sample(stored,[1,4,5,16,17,18,25,26,31,32,33])
    rigid=sample(stored,[0,3,*range(7,16),25,30])
    # Keep the original .2 m stone toe, the short verge and the observed living wet edge.
    line=LineString(list(water.exterior.coords)[:52]).simplify(.019)
    ruler=np.linspace(0.,line.length,int(math.ceil(line.length/.136))+1)
    xx=np.asarray([list(line.interpolate(v).coords)[0]for v in ruler])
    ds=ruler[1]
    main=gaussian_filter1d(xx,.94/ds,axis=0,mode='nearest')
    e=np.gradient(main,axis=0)
    e=gaussian_filter1d(e,.85/ds,axis=0)
    e=e/np.linalg.norm(e,axis=1)[:,None]
    norm=np.c_[-e[:,1],e[:,0]]
    inplan=sh.distance(sh.points(main),water.boundary)
    side=np.where(sh.contains_xy(water,*main.T),1.,-1.)
    def offset(d):
        return main+norm*(np.asarray(d)+inplan*side)[:,None]
    def at(dist):
        xy=offset(dist)
        h,k=ground.sample(xy)
        assert np.all(np.isfinite(h)),('land',dist if np.isscalar(dist)else 'var',xy[~np.isfinite(h)][:4])
        return h
    dist=1.414+np.sin(ruler*.44)*.017+.015*np.sin(ruler*.89)
    path=offset(dist)
    # Height and surface form are display estimates informed by the far-side silhouette, not survey results.
    end=5.40+.11*np.sin(ruler*.119)+.061*np.sin(ruler*.38+.63)
    roots=read(HERE/'园东湖对岸树脚与视线复验.json')['tree_points_checked']
    pos=np.array([t['point'][:2]for t in roots])
    nearest=cKDTree(pos)
    for d in range(18):
        gap=nearest.query(offset(end))[0]
        if np.min(gap)>.8:break
        end-=gaussian_filter1d(np.maximum(.92-gap,0),.43/ds)*.72
    amp=smoothstep(np.minimum(ruler,line.length-ruler)/3.6)
    crest=(SH+.336+.018*np.sin(.37*ruler)+.011*np.sin(.71*ruler+.72)+.016*np.cos(.14*ruler-.3))
    approach=(at(dist)-.024)*(1.-amp)+crest*amp
    new_xy=[];original=[];proposed=[];distances=[]
    a,b=at(dist),at(end)
    T=np.array([0.,.029,.059,.091,.137,.18,.234,.288,.348,.405,.471,.53,.590,.657,.717,.771,.823,.874,.922,.96,.982,1.])
    for t in T:
        d=dist*(1-t)+end*t
        h=at(d)
        cover=(1.-t+.022*np.sin(2*math.pi*t))
        raw=(b-.033)+(approach-b+.033)*cover
        irregular=.007*np.sin(.861*ruler+8.*t)+.005*np.cos(2.12*ruler-6.2*t)+.012*np.sin(.451*ruler-5.*t)
        draw=raw+.004*amp+irregular*math.sin(np.pi*t)*amp
        draw=h-.032+np.maximum(0.,draw-h+.032)*amp
        new_xy.append(offset(d));original.append(h);proposed.append(draw);distances.append(d)
    xy=np.stack(new_xy,axis=1);raw=np.stack(original,axis=1);top=np.stack(proposed,axis=1)
    upper=np.concatenate([xy,top[...,None]],-1).reshape(-1,3)
    bot=np.concatenate([xy,np.minimum(raw-.058,top-.075)[...,None]],-1).reshape(-1,3)
    n=len(upper);faces=mesh_flags(len(T),len(ruler))
    tri=upper[faces]
    normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    print('faces',len(tri),normals[:,2].min(),int(sum(normals[:,2]<=0)),flush=True)
    assert np.min(normals[:,2])>1.e-7,tri[normals[:,2].argmin()]
    slopes=np.linalg.norm(normals[:,:2],axis=1)/normals[:,2]
    # Boundary segments follow the original grid in surface orientation.
    grid=np.arange(n,dtype='i').reshape(len(ruler),len(T))
    rim=np.r_[grid[:,0],grid[-1,1:],grid[-2::-1,-1],grid[0,-2:0:-1]]
    rim_poly=Polygon(upper[rim,:2])
    assert rim_poly.is_valid
    by_side=offset(dist-.192)
    wall_poly=Polygon(np.vstack([by_side,offset(dist+.222)[::-1]]))
    hard=sh.union_all(rigid.geom,grid_size=.0005)
    original_water_error=water.intersection(rim_poly).area
    clearance=min(water.distance(rim_poly),water.distance(wall_poly))
    planted=read(HERE/'园东湖对岸补植控制.json')['points']
    proposed_roots=np.array([m['xy']for m in planted])
    conflicts=[m['id']for m in planted if wall_poly.distance(Point(m['xy']))<.03]
    assert not conflicts,conflicts
    protected=min(rim_poly.distance(Point(t))for t in pos)
    assert original_water_error<1.e-6 and clearance>1.11 and protected>.69,(clearance,protected)
    assert rim_poly.intersection(hard).area<.0001 and wall_poly.intersection(hard).area<.0001
    mean=tri.mean(1)
    prev_h=ground.sample(mean[:,:2])[0]
    assert np.all(np.isfinite(prev_h))
    delta=mean[:,2]-prev_h
    cum=np.maximum(0.,delta)@(normals[:,2]/2.)
    print('rise',max(delta),'grade',np.percentile(slopes,[25,75,95,99,100]),'m3',cum,'clearance',clearance,'root',protected,flush=True)
    assert max(delta)<1.37 and max(slopes)<.88
    wall_top=top[:,0]+.036
    toe=np.min(np.stack([at(dist+t)for t in [-.189,-.098,0.,.105,.191]]),axis=0)-.121
    # One long sealed backing for the hand-laid faces. Smooth joints along the upper line.
    vtx=np.stack([np.c_[offset(dist-.096),toe],np.c_[offset(dist+.143),toe],np.c_[offset(dist+.143),wall_top-.051],np.c_[offset(dist-.096),wall_top-.051]],axis=1)
    eligible=amp>.7
    keep=np.flatnonzero(eligible)
    vtx=vtx[keep]
    assert np.min(vtx[:,:,2].max(1)-vtx[:,:,2].min(1))>.125
    np.savez_compressed(BODY,top=upper,bottom=bot,faces=faces,rim=rim,ruler=ruler,original=raw,measured_soil_grid=xy,
         path=path,norm=norm,wall_top=wall_top,backing=vtx,foot=toe,left=keep[0],right=keep[-1],emission=(delta>.060)&(slopes<.56),
         edge=xx)
    checks=[]
    for ref in profiles['side_profiles']:
        a=np.array(ref['water_edge_xy']);j=np.argmin(np.linalg.norm(xx-a,axis=1))
        checks.append(dict(key=ref['id'],near_station=int(j),water_xy=a,old=raw[j],new=top[j],xy=xy[j],
             crest_above_water_m=wall_top[j]-SH,core_gap=float(max(top[j]-raw[j]))))
    data=dict(passed=True,reference=digest(CONTROL),raw_mesh=digest(LAND),water_level_m=SH,
        reference_media='2026 校方园东湖 00:44 / 2021、2024斜航拍 / 校方 2019 修树、草带、2024 三湖提升',
        limitations='照片只证实石脚与林带。推定的肩宽、灰石构造及地表高差留在显示层。保留旧水面与全部既有树，旧软地不挖改。',
        geometry=digest(BODY),rows=len(ruler),cross=len(T),plan_area_m2=float(rim_poly.area),stations_m=float(ruler[-1]),
        visible_wall_length_m=float(ruler[keep[-1]]-ruler[keep[0]]),estimated_foreground_clearance_m=clearance,
        old_tree_count=len(roots),nearest_old_root_m=protected,guarded_road_and_sports_intersection_m2=rim_poly.intersection(hard).area,
        overlapping_water_m2=original_water_error,crest_above_water_range_m=[float(min(wall_top[amp>.99])-SH),float(max(wall_top[amp>.99])-SH)],
        visual_addition_volume_m3=float(cum),peak_difference_m=float(max(delta)),slope_median_p95_peak=np.percentile(slopes,[50,95,100]),
        transverse_sections=checks)
    write(LOG,data)
    write(DRY,dict(type='FeatureCollection',crs_info='V01 XY local · EPSG:32649 公开场地米制',features=[
       dict(type='Feature',geometry=mapping(poly),properties=dict(id=role,state='inferred',reference_geometry=digest(LAND)))for role,poly in [('低岸坡肩',rim_poly),('挡缘范围',wall_poly)]]))
if __name__=='__main__':plan()
