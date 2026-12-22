"""West Lake. Use the archived images to locate canopy masses, ground footprints only on live earth."""
from walk171 import *
from PIL import Image
import math
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
from shapely.geometry import mapping,shape
HERE=ROOT/'园林/西区餐厅林缘'
TARGET=PLAN/'西湖植被机会.json'
TABLE=VER/'西湖林缘地面排让.geojson'
MASK=ROOT/'道路/西湖桥头步路'
def real_field():
    L=np.load(ROOT/'园林/布局草案/layout_fields.npz')
    return L['upper_left_xy_m'],float(L['pixel_m']),L['chm_height_m'],L['esa_worldcover_class']
def reference():
    # Coarse evidence of coverage only. The reference photograph is never used as a texture.
    w=read(HERE/'W01机位与屋面米制核对.json')['aerial_control']['projected_outline_to_image']['Esri']
    a=HERE/'工作核图/Esri_内部坐标核图.png'
    c=np.array(Image.open(a).convert('RGB'),dtype=float)
    r,g,b=c.transpose(2,0,1)
    visible=(g-r>2.2)&(g-b>1.0)&(g>30)&(r<191)
    opaque=gaussian_filter(visible.astype('f'),5.81)
    return np.array(w['fit']),opaque,digest(a)
def targetshade(inputxy):
    (x0,y0),px,h,cover=real_field()
    ix=np.clip(((inputxy[:,0]-x0)/px).astype('i'),0,h.shape[1]-1)
    iy=np.clip(((y0-inputxy[:,1])/px).astype('i'),0,h.shape[0]-1)
    mat,vis,fp=reference()
    pos=np.c_[inputxy,np.ones(len(inputxy))]@mat
    a,b=np.rint(pos).astype('i').T
    available=(a>=0)&(a<vis.shape[1])&(b>=0)&(b<vis.shape[0])
    photo=np.zeros(len(inputxy));photo[available]=vis[b[available],a[available]]
    zone=np.maximum(gaussian_filter(h.astype('f'),1.7)[iy,ix],h[iy,ix]*.83)
    return zone,photo,cover[iy,ix],fp
def build():
    rng=np.random.default_rng(171275)
    w=Walk('西湖园林',lambda i,k,c:k.startswith(('CAMPUS/TERRAIN','R171/609')))
    x,y=np.meshgrid(np.arange(-518.,-390.,.415),np.arange(-429.,-334.,.415))
    pts=np.c_[x.ravel(),y.ravel()];pts+=rng.uniform(-.177,.177,pts.shape)
    z,f=w.sample(pts)
    k0=np.fromiter(('土草'in w.describe(q) for q in f),bool)
    elig=k0&(z>12.17)&(np.linalg.norm(w.n[f,:2],axis=1)<.51)
    pick=pts[elig];xyz=np.c_[pick,z[elig]]
    mp=read(R09/'冻结空间索引.json')
    bld=sh.union_all([shape(obj['shape'])for obj in mp['mass_outlines'] if shape(obj['shape']).distance(Point(-449,-385))<135.])
    # Reserve the bridge ends, their landing sightlines, building aprons and local gate approaches.
    bridge=shape(next(t['geometry_local'] for t in mp['roads'] if t['osm_id']=='way/301319408'))
    denied=[bridge.buffer(2.15),LineString([(-455,-370),(-453,-364),(-453.,-356)]).buffer(2.42),
       LineString([(-472.5,-399.2),(-474.,-403.6),(-481,-408.2)]).buffer(2.4),
       LineString([(-406.,-405.),(-410.8,-422)]).buffer(3.06),
       Point(-421.8,-425.).buffer(2.9),Point(-480,-338).buffer(1.94)]
    paths=list(MASK.glob('*.geojson'))
    if not paths:
        denied.extend([box(-465.,-370.,-451.,-359.),box(-480.,-405.,-470.,-397.)])
    for item in read(HERE/'餐厅周边排查与施工避让.geojson')['features']:
        if item['id']=='photo_estimated_roof':denied.append(shape(item['geometry']).buffer(1.30))
    for filename in MASK.glob('*.geojson'):
        for q in read(filename).get('features',[]):
            if not 'preview' in str(q.get('properties','')):denied.append(shape(q['geometry']).buffer(.53))
    for r in mp['roads']:
        line=shape(r['geometry_local'])
        if line.distance(Point(-455,-380))<135. and line.geom_type=='LineString':denied.append(line.buffer(2.72 if r['osm_id']=='way/301016544' else 1.35))
    for item in w.p['furniture']:denied.append(Point(*item['xy']).buffer(.68))
    former=[np.array(q[3][:2])for q in w.p['trees'] if not q[-1]]
    former.extend(q['xyz_m'][:2]for q in read(HERE/'609临湖两处阔叶冠定位.json')['trees'])
    shrubs=read(HERE/'餐厅林缘种植定位.json')['planting']
    denied.extend(Point(*q['xyz'][:2]).buffer(q['radius']*.49)for q in shrubs if q['id'].startswith('SHRUB'))
    pts2=sh.points(pick)
    building_distance=sh.distance(pts2,bld)
    avoid=sh.union_all(denied)
    proximity=sh.distance(pts2,avoid)
    chm,score,esa,proof=targetshade(pick)
    old=cKDTree(former).query(pick)[0]
    tree_dist=old.copy()
    accepted=[];controls=[]
    # Camera 22 discloses canopy at both ends and at the south/west shore with an opening to the window bays.
    sectors=[
        ('北桥头临湖',(-473.,-378.,-442.,-346.),9,.65,1.0),
        ('南石桥近岸',(-491.,-412.,-452.,-391.),12,.68,.95),
        ('南岸背景',(-511.,-429.,-444.,-401.),16,.54,1.),
        ('东南餐厅后缘',(-457.,-421.,-424.,-389.),5,.52,.85),
        ('北岸小径',(-501.,-362.,-451.,-333.),7,.39,.85),
        ('餐厅入口侧向',(-431.,-429.,-390.,-402.),8,.43,.78)]
    go=[False,True]
    for woody in go[::-1]:
        newdist=np.full(len(pick),99.)
        for label,window,want,minscore,ratio in sectors:
            a,b,c,d=window
            base=(pick[:,0]>a)&(pick[:,0]<c)&(pick[:,1]>b)&(pick[:,1]<d)
            near=((tree_dist<6.5)if not woody else np.ones(len(pick),bool))
            if woody:
                points=base&(building_distance>3.24)&(proximity>.48)&(old>4.3)
                prefer=score*.705+np.minimum(chm/10.,.98)*.39+np.where(esa==10,.116,.0)
                # Read the crown patch, never interpret a CHM grid centre as a surveyed trunk.
                points&=((score>.28)|(chm>3.1)|((esa==10)&(score>.06)))
                aim=want
                quality=prefer+rng.uniform(-.24,.24,len(points))+.10*np.minimum(1.,proximity*.42)
            else:
                points=base&(building_distance>1.21)&(proximity>.39)&(tree_dist>.86)&near
                aim=want*6
                pattern=.5+np.sin(.75*pick[:,0]+.48*pick[:,1])*.25+np.sin(pick[:,0]*1.42-pick[:,1]*1.1)*.23
                quality=.42*pattern+.50*score+np.where(esa==10,.083,0.)+.19*np.minimum(1.,chm/4)+rng.uniform(-.09,.32,len(points))
                points&=pattern>.41
            n=0
            order=np.flatnonzero(points);order=order[np.argsort(quality[order])[::-1]]
            for j in order:
                if n>=aim:break
                if woody and tree_dist[j]<4.49:continue
                if not woody and newdist[j]<rng.uniform(.76,1.31):continue
                if quality[j]<minscore:break
                at=xyz[j]
                # Soil must contain the complete stem foot or basal spread.
                rad=.46 if woody else .165
                phi=np.arange(10)*math.tau/10
                xx=at[:2]+np.c_[np.cos(phi),np.sin(phi)]*rad
                h,id0=w.sample(xx)
                if not np.isfinite(h).all() or max(abs(h-at[2]))>(.094 if woody else .06) or any('土草'not in w.describe(g)for g in id0):continue
                if woody:
                    shadow=min(1.,score[j]*.84+chm[j]*.027)
                    width=min(building_distance[j]*.62,rng.uniform(3.25,5.60)*(1.+.115*shadow))
                    rare=bool(rng.random()<.27)
                    # In deep shadow or where the canopy raster is low, retain a mixture of younger, mid-size figures.
                    height=np.clip(rng.uniform(8.,15.8)*(.89+.18*shadow)*ratio+chm[j]*.114,6.85,17.0)
                    if chm[j]<3.4 and rng.random()<.44:height*=.74;width*=.78
                    family=rng.choice(['open_canopy','fig_forked','fig_buttressed','rounded_broadleaf','tall_broadleaf'],p=[.09,.29,.11,.33,.18])
                    if width<2.64:family='small_dappled';height=min(height,9.)
                    spread=[width,width*rng.uniform(.78,1.09)]
                    variant=int(rng.integers(4))
                    tree_dist=np.minimum(tree_dist,np.linalg.norm(pick-at[:2],axis=1))
                else:
                    width=min(building_distance[j]*.58,proximity[j]*.81,rng.uniform(.47,1.05))
                    height=width*rng.uniform(1.1,2.1)
                    family=rng.choice(['wood_edge','lake_rounded','road_low'],p=[.30,.51,.19])
                    spread=[width,width*rng.uniform(.78,1.13)]
                    variant=int(rng.integers(3))
                    newdist=np.minimum(newdist,np.linalg.norm(pick-at[:2],axis=1))
                n+=1;index=('over_' if woody else 'low_')+str(len(accepted)+1).zfill(3)
                item=dict(id='R171/GREEN/WEST/'+index,sector=label,type='tree' if woody else 'shrub',
                    xyz=at,component=w.entries[w.obj[f[elig][j]]][0],profile=family,variant=variant,height_m=float(height),
                    radius=spread,angle=rng.random()*math.tau,cover_score=float(score[j]),chm=float(chm[j]),worldcover=int(esa[j]),
                    building_clearance=float(building_distance[j]),reserved_clearance=float(proximity[j]),evidence_status='inferred',
                    collar_clear=rad)
                accepted.append(item)
                controls.append(dict(type='Feature',geometry=mapping(Point(*at[:2]).buffer(.30 if woody else .091,quad_segs=6)),
                              properties={'kind':'root_clearance','id':item['id']}))
            print(label,'tree' if woody else 'shrub',n,flush=True)
    write(TARGET,dict(source=w.signature,controls_sha256=proof,entries=accepted))
    write(TABLE,dict(type='FeatureCollection',crs_info='V01-local, metres',features=controls))
    write(TAGS/'西湖覆盖与林缘推定.json',dict(source=w.signature,terrain=digest(PLAN/'西湖园林周边地表.npz'),
        image_control_sha256=proof,source_video='https://n.oeeee.com/nvideo/BAAFRD0000202608031637727',positions=accepted,
        policy='旧照只用于辨别两岸相对疏密。拟根、树种、冠高与修剪线据实景和现场模型推定。保留桥身和通路前景。'))
if __name__=='__main__':build()
