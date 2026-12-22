from border24 import *
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
import random
def parts(g):
 return [t for t in sh.get_parts(sh.make_valid(g)) if t.geom_type=='Polygon'and t.area>.0001]
def data():
 seed=np.random.default_rng(24874)
 # The river, wharf and north shore belong to the existing R15/16 library. Keep their footprint clear.
 clip=BOUND.buffer(132.,quad_segs=18).intersection(box(-938.,-719.,941.,605.)).difference(BOUND)
 p=BOUND.boundary
 edge=np.load(WD24/'bound.npy')
 dist=sh.line_locate_point(p,sh.points(edge[:,:2]));v,idx=np.unique(dist.round(3),return_index=True)
 Z=edge[idx,2];coords=sh.get_coordinates(sh.line_interpolate_point(p,v))
 rim=cKDTree(coords)
 raw=sh.get_coordinates(p)
 marks=np.unique(np.concatenate([sh.line_locate_point(p,sh.points(raw)),v]))
 fine=sh.get_coordinates(sh.line_interpolate_point(p,marks))
 dense=Polygon(fine).buffer(0)
 clip=BOUND.buffer(132.,quad_segs=18).intersection(box(-938.,-719.,941.,605.)).difference(dense)
 with zipfile.ZipFile(zipdata)as z:
    def raster(key,xy):
        name=next(k for k in z.namelist() if key in k and k.endswith('.tif'))
        with rasterio.MemoryFile(z.read(name))as m,m.open()as img:
            a=np.array(transform('EPSG:32649',img.crs,*(xy+origin).T))
            row=(a[1]-img.transform.f)/img.transform.e-.5;col=(a[0]-img.transform.c)/img.transform.a-.5
            return map_coordinates(img.read(1).astype('f'),[row,col],order=1 if key=='fabdem'else 0,mode='nearest')
    # Street and building outlines are distinct outside-campus source geometries.
    ways=[];builds=[];evi=[]
    for q,l in shapeosm():
        tags=q['tags'];k=tags.get('highway')
        if not clip.intersects(l):continue
        if 'building' in tags and l.is_ring:
            foot=Polygon(l)
            if not clip.contains(foot) or foot.distance(BOUND)<1.55 or foot.area<15:continue
            try:h=float(tags.get('height',0)) or float(tags.get('building:levels',0))*3.14
            except:h=0
            flag='tag' if h else 'inferred'
            if not h:h=seed.uniform(5.8,11.6) if foot.area<190 else seed.uniform(10,19)
            builds.append((q['id'],foot,min(64,max(3,h)),flag))
        elif k and k not in ('construction','proposed') and not tags.get('tunnel'):
            w={'primary':14,'trunk':16,'tertiary':9,'secondary':12,'footway':1.75,'steps':1.8,'path':1.55,'residential':5.,'cycleway':2.5}.get(k,3.7)
            try:w=float(tags.get('width',w))
            except:pass
            ways.append(l.buffer(w*.5,quad_segs=5))
            evi.append(q['id'])
    road=sh.union_all(ways).intersection(clip);res=clip.difference(road)
    # Insert every saved campus boundary station and use constrained facets on each side of the street.
    from shapely.ops import split
    limits=sh.union_all([res.boundary,road.boundary])
    gx,gy=np.meshgrid(np.arange(-940,945,7.),np.arange(-723,611,7.))
    tiles=sh.box(gx.ravel(),gy.ravel(),gx.ravel()+7.,gy.ravel()+7.)
    def triangulate(zone):
        sh.prepare(zone)
        use=tiles[sh.intersects(zone,tiles)]
        tris=sh.get_parts(sh.constrained_delaunay_triangles(sh.intersection(zone,use)))
        return sh.get_coordinates(tris).reshape(-1,4,2)[:,:3]
    tr=triangulate(road);tg=triangulate(res)
    xy,f=np.unique(np.concatenate([tr,tg]).reshape(-1,2).round(6),return_inverse=True,axis=0)
    f=f.reshape(-1,3)
    print('mesh',len(xy),len(f),len(builds),flush=True)
    def grade(x):
        pos=sh.line_locate_point(p,sh.points(x));d=np.linalg.norm(sh.get_coordinates(sh.line_interpolate_point(p,pos))-x,axis=1)
        nearest=np.interp(pos,v,Z,period=p.length)
        dem=raster('fabdem',x).clip(1.75,32.)
        z=rim.query(x,k=7);scale=1./(z[0]+.2)**2
        avg=(Z[z[1]]*scale).sum(1)/scale.sum(1)
        edgez=nearest+(avg-nearest)*np.minimum(1,d/7.)
        w=np.clip(d/90.,0.,1.);return edgez+(dem-edgez)*w*w*(3-2*w)
    zz=grade(xy)
    near=sh.distance(sh.points(xy),p)<.00014
    zz[near]-=.001
    vtx=np.c_[xy,zz]
    mid=xy[f].mean(1)
    labels=raster('worldcover',mid)
    names=np.where(np.isin(labels,[10,20,30]),0,np.where(labels==80,3,1));names[:len(tr)]=2
    # Ensure each mass and every tree foot sits on the actual saved terrain triangle.
    from interface22 import trun,triindex
    sampler=triindex(vtx[f])
    houses=[]
    for oid,s,h,flag in builds:
        ring=np.array(s.exterior.coords)[:-1]
        q=trun(sampler,ring)
        if min(q)<0:continue
        houses.append(dict(id=oid,xy=ring.tolist(),lo=float(min(q)-.56),top=float(np.median(q)+h),basis=flag))
    ix=np.where((names==0)|(names==1))[0];seed.shuffle(ix)
    x=mid[ix]
    heights=raster('canopy',x);mask=(heights>5)&(raster('worldcover',x)!=80)
    x=x[mask];h=heights[mask]
    no=sh.union_all([road.buffer(.5),BOUND.buffer(4.3),*[a[1].buffer(1.5)for a in builds]])
    sh.prepare(no);ok=~sh.contains_xy(no,*x.T);x=x[ok];h=h[ok];v0=trun(sampler,x)
    trees=[];used={}
    for ii,(a,b)in enumerate(x):
        if v0[ii]<0:continue
        i,j=math.floor(a/6.),math.floor(b/6.)
        if any((a-m)**2+(b-n)**2<31. for ii0 in range(i-1,i+2)for jj0 in range(j-1,j+2)for m,n in used.get((ii0,jj0),[])):continue
        used.setdefault((i,j),[]).append((a,b))
        hh=float(np.clip(h[ii],5.,18.));trees.append([a,b,v0[ii],hh,hh*seed.uniform(.229,.335),int(seed.integers(0,10))])
    np.savez_compressed(WD24/'outskirts.npz',v=vtx.astype('f'),f=f.astype('i'),kind=names.astype('i'))
    write(WD24/'scenery.json',dict(builds=houses,trees=trees))
    report=dict(area=float(clip.area),growth_m=132.,groundfaces=len(f),buildings=len(houses),heights_tag=sum(q['basis']=='tag'for q in houses),streets=len(evi),trees=len(trees),source_OSM=digest(file),raster=digest(zipdata),border_samples=int(sum(near)),overlap_m2=float(BOUND.intersection(clip).area),status='inferred · context only, outside the campus, excluded from building inventory')
    write(CHECK24/'边界衬景.json',report);print(report,flush=True)
if __name__=='__main__':data()
