from base18 import *
import plant_sites18 as P
from join_audit172 import Site,au
from shapely.geometry import shape
import shapely as sh
from scipy.spatial import cKDTree
def reserve():
 global roads
 geom=read(R09/'冻结空间索引.json')
 routes=read(ROOT/'道路/R09连续地表全校量化复核.json.gz')['roads']
 pieces=[[],[]]
 for r in routes:
    if r['mode'] not in ('road_finish_updated_from_documented_context','existing_grade_display_surface'):continue
    for seg in r['paths']:
        z=np.array(seg['stations'],float);valid=z[:,10]>.5
        for ix in np.split(np.where(valid)[0],np.where(np.diff(np.where(valid)[0])>1)[0]+1):
            if len(ix)<2:continue
            center=sh.LineString(z[ix,1:3]);width=float(np.median(z[ix,9]))
            if center.length>.05:pieces[int(r['highway'] in ('footway','path','pedestrian','steps','cycleway'))].append(center.buffer(.49*width,cap_style=2,quad_segs=6))
 roads=[sh.union_all(m) for m in pieces];roads[1]=roads[1].difference(roads[0])
 campus=shape(geom['terrain_clip_local_xy'])
 garden=sh.union_all([shape(r['geometry_local'])for r in geom['water']]+[shape(r['shape']).buffer(.14)for r in geom['mass_outlines']])
 footprint=sh.union_all(roads)
 trees=sh.points(P.st.xyz[:,:2]);conflict=sh.contains(footprint.buffer(.40),trees)
 masks=sh.union_all(sh.buffer(trees[conflict],.49,quad_segs=9))
 trim=sh.union_all([garden,masks])
 print('old roots near route',int(conflict.sum()),flush=True)
 gps=np.load(CHECK/'道路采样.npz');hit=gps['hit'];coords=gps['xy']
 inside=sh.contains_xy(campus.buffer(-.002),coords[:,:,0],coords[:,:,1])
 holes=inside&~np.isfinite(hit[:,:,0])
 write(CHECK/'地表边界.json',dict(missing_on_inside=coords[holes],edge_or_outside=int((~inside&~np.isfinite(hit[:,:,0])).sum()),inside_centre=int(holes[:,1].sum()),kept_tree_wells=int(conflict.sum())))
 return footprint,[sh.make_valid(r.difference(trim))for r in roads],coords,hit
def drape(over,coords,hit):
 out=[];code=[];tags=[];counts={}
 for i,f in enumerate(P.REC):
    if not f['key'].startswith('CAMPUS/TERRAIN/')or not f['key'].endswith('/0'):continue
    tile=sh.box(*f['lo'][:2],*f['hi'][:2]).buffer(.1)
    v,l,_,_=P.st.tile(i);n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
    keep=np.flatnonzero((l[:,3]==0)&(abs(n[:,2])>1.e-7)&(np.linalg.norm(n[:,:2],axis=1)<abs(n[:,2])*.28))
    if len(keep)==0:continue
    polygons=sh.polygons(v[keep,:,:2])
    for kind,area in enumerate(over):
        active=area.intersection(tile)
        if active.is_empty:continue
        sh.prepare(active)
        j=np.where(sh.intersects(active,polygons))[0]
        if not len(j):continue
        # Cut by connected region to avoid expensive global shape intersections.
        patches=sh.get_parts(active);patches=patches[sh.area(patches)>1.e-5]
        if not len(patches):continue
        ind,idx=sh.STRtree(patches).query(polygons[j],predicate='intersects')
        sel=j[ind]
        isect=sh.intersection(polygons[sel],patches[idx])
        flat,which=sh.get_parts(sh.make_valid(isect),return_index=True)
        used=(sh.get_type_id(flat)==3)&(sh.area(flat)>.00004)
        parts,ix=sh.get_parts(sh.constrained_delaunay_triangles(flat[used]),return_index=True)
        if not len(parts):continue
        ids=keep[sel[which[used][ix]]]
        q=sh.get_coordinates(parts).reshape(-1,4,2)[:,:3]
        z=v[ids,0,2,None]-np.sum((q-v[ids,0,None,:2])*n[ids,None,:2],2)/n[ids,2,None]
        p=np.dstack((q,z))
        swap=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])[:,2]<0
        p[swap]=p[swap,::-1]
        good=(sh.area(parts)>.000018)
        out.extend(p[good]);code.extend([kind]*int(good.sum()));tags.extend([i]*int(good.sum()))
 print('tri candidates',len(out),flush=True)
 tri=np.array(out);code=np.array(code);tags=np.array(tags)
 top=P.ground(tri[:,:,:2].mean(1))
 pick=(top[:,1]==tags)&(abs(top[:,0]-tri[:,:,2].mean(1))<.001)&(top[:,4]==0)
 tri,code,tags=tri[pick],code[pick],tags[pick]
 poly=sh.polygons(tri[:,:,:2])
 area=sh.area(poly)
 np.savez_compressed(D/'weave.npz',tri=tri,kind=code,tile=tags)
 ix=hit[:,1,4]==0
 count=np.unique(sh.STRtree(poly).query(sh.points(coords[ix,1]),predicate='covered_by')[0])
 write(CHECK/'支路连续铺面.json',dict(surface='inferred, V01 metres',base_hits=int(ix.sum()),overlay_hits=len(count),mesh_triangles=len(tri),overlay_m=.0035,m2=[float(area[code==k].sum())for k in [0,1]],existing_other_surface=int(ix.sum()-len(count)),note='仅用已登记地面道路与范围内原三角裁交。路基若是原单体硬地则作同标高上的面层区分。原有步行板、主路、水、建筑、树穴不重铺。'))
 print('area',sum(area),'points',len(count),flush=True)
def foliage(foot):
 x=np.load(D/'plot.npz');p=x['sites'];g=x['rays']
 nonverge=foot.buffer(.84,quad_segs=3);sh.prepare(nonverge)
 good=~sh.contains_xy(nonverge,p[:,0],p[:,1])
 ids={(i,j)for i,a in enumerate(P.REC)for j,m in enumerate(a['slots'])if '草' in m or '背景地表' in m}
 ground=np.array([all((int(m[1]),int(m[3]))in ids for m in t)for t in g]);good&=ground
 # Infill near the southern stand and shady crescent outside the two bends, leaving the piste and apron clear.
 rng=np.random.default_rng(1107)
 uv=rng.uniform([-109,-85],[109,79],(6800,2))
 a,b=abs(uv[:,0]),uv[:,1]
 d=np.hypot(np.maximum(a-42.195,0),b)
 zone=((d>52.)&(d<68.)&(a>82))|((b< -68)&(b> -84)&(a<89))|((b>58)&(b<74)&(a<83))
 xy=uv[zone]@np.array([[.9947,-.10282],[.10282,.9947]])+[356.7991,-183.9057]
 actual=np.concatenate([P.st.xyz[:,:2],p[good&(p[:,3]<6),:2],np.array([r['root'][:2]for r in read(TRACK.parent/'场地/设施落位.json')if 'palm'in r['kind']])])
 gd=cKDTree(actual).query(xy)[0]
 away=~sh.contains_xy(foot.buffer(1.3),*xy.T)
 roof=sh.union_all([shape(r['geometry']).buffer(4.35)for r in read(TAGS/'全校部件XY.json')['features']])
 extra=xy[(gd>3.6)&away&~sh.contains_xy(roof,*xy.T)]
 rng.shuffle(extra)
 if len(extra):
    ring=np.arange(8)*np.pi/4;grid=np.vstack(([0.,0.],np.c_[np.cos(ring),np.sin(ring)]*.66))
    hits=P.ground((extra[:,None]+grid).reshape(-1,2)).reshape(-1,9,6)
    more=[];rays=[]
    for q,rec in zip(extra,hits):
        if not (np.isfinite(rec).all() and (rec[:,4]==0).all()and max(rec[:,5])<.33 and all((int(t[1]),int(t[3]))in ids for t in rec)):continue
        if any(math.dist(q,u[:2])<4.6 for u in more):continue
        more.append([*q,rec[0,0],rng.choice([0,1,2]),*rng.uniform(1.,1.27,3),rng.uniform(-3.14,3.14),*rec[0,1:4],-1.,1.3,float(cKDTree(actual).query(q)[0]),-1.])
        rays.append(rec)
    if more:
        p=np.vstack((p[good],np.array(more)));g=np.concatenate([g[good],np.array(rays)])
    else:p=p[good];g=g[good]
 else:p=p[good];g=g[good];more=[]
 np.savez_compressed(CHECK/'林地与九点复核.npz',sites=p,rays=g)
 count=collections.defaultdict(lambda:[0,0,0])
 for x,y,z,k,*a in p:count[P.group(x,y)][int(k>=6)+int(k>=9)]+=1
 write(CHECK/'林地净空.json',dict(areas=count,near_stadium=len(more),previously_proposed=len(good),excluded=int((~good).sum()),confirmed_contact=len(p),columns='xyz variant scale_xyz yaw surface face slot chm hard_clearance prior_root_distance shade; -1 missing'))
 print('kept',len(p),len(more),flush=True)
if __name__=='__main__':
 P.st=Site();P.REC=P.st.surfaces
 footprint,over,coords,hit=reserve()
 foliage(footprint);drape(over,coords,hit)
