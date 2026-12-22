"""Fit background silhouettes to the actual campus terrain and Pearl River banks.
No context item is registered as a new accepted building, tree or measured level."""
from project162 import *
import gzip,math,shapely as sh,numpy as np
from pyproj import Transformer
from scipy.spatial import cKDTree
from scipy.interpolate import LinearNDInterpolator
from collections import Counter
from opposite162 import P
MASS=V02/"M2-全校园体量/校园场景数据.json.gz"
TIN=V02/"M3-核心区步行接合R09/接地网格/精修后连续地表.npz"
def simple(m):
    if m.is_empty:return sh.Polygon()
    return sh.unary_union([sh.Polygon(f.exterior) for f in sh.get_parts(sh.make_valid(m)) if f.geom_type=="Polygon" and f.area>.01])
def area(t):
    # Use the actual trace of the saved triangles, rather than the diagonal of a tile.
    y=np.round(t[:,:,:2]*1000).astype(np.int64)
    uv,ix=np.unique(y.reshape(-1,2),axis=0,return_inverse=True)
    f=ix.reshape(-1,3);e=np.stack([f,np.roll(f,-1,axis=1)],axis=2).reshape(-1,2)
    e,c=np.unique(np.sort(e,axis=1),axis=0,return_counts=True)
    border=e[(c%2==1)&(e[:,0]!=e[:,1])]
    if len(border)<3:return sh.Polygon()
    return simple(sh.polygonize(sh.linestrings(uv[border]*.001)))
def triangles(a):
    t=sh.constrained_delaunay_triangles(sh.make_valid(a))
    return sh.get_coordinates(t).reshape(-1,4,2)[:,:3,:]
def clip(t,m):
    ok=sh.contains_xy(m,*t.mean(axis=1)[:,:2].T)
    outside=~sh.contains_xy(m.buffer(.8),*t[:,:,:2].reshape(-1,2).T).reshape(-1,3).all(1)
    core=t[ok&~outside]
    hit=(~sh.contains_xy(m,*t[:,:,:2].reshape(-1,2).T)).reshape(-1,3)
    use=(~hit.all(1))&hit.any(1);edge=t[use]
    core=t[~hit.any(1)]
    polys=sh.intersection(sh.polygons(edge[:,:,:2]),m)
    out=[];ix=[]
    for j,v in enumerate(polys):
        if v.area<.0002:continue
        xy=triangles(v)
        if len(xy):out.extend(xy);ix.extend([j]*len(xy))
    if not out:return core
    v=np.array(out);f=edge[ix]
    n=np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0])
    z=f[:,0,2,None]-((v-f[:,0:1,:2])*n[:,None,:2]).sum(-1)/n[:,2,None]
    extra=np.dstack([v,z]);return np.concatenate((core,extra))
def visible(a):
    e=sh.get_parts(a)
    return [np.asarray(b.exterior.coords)[:-1].tolist() for b in e if b.geom_type=='Polygon' and b.area>.03]
def bank():
    osm=json.loads(gzip.decompress(P.read_bytes()))['elements'];ways={int(r['id']):r for r in osm if r['type']=='way'}
    tfm=Transformer.from_crs(4326,32649,always_xy=True)
    nodes={n['id']:np.array(tfm.transform(n['lon'],n['lat']))-[734809.8384190148,2556389.1946327644] for n in osm if n['type']=='node'}
    def footprint(k):
        xx=ways[k]['nodes']
        return simple(sh.Polygon([nodes[i] for i in xx]))
    island=footprint(29327738)
    channel=footprint(9768213)
    window=sh.box(-1090.,707.,1380.,2040.)
    wet=channel.intersection(window).difference(island);sh.prepare(wet)
    inland=window.difference(wet)
    # Use the far side only. The paved promenade and campus-side retaining wall stay unchanged.
    plots=[];rnd=np.random.default_rng(116235)
    trees=[]
    for k,w in ways.items():
        tags=w.get('tags',{})
        if not tags.get('building') or tags.get('building') in ('train_station','roof','no','construction') or w['nodes'][0]!=w['nodes'][-1]:continue
        poly=footprint(k)
        if poly.area<27 or not window.contains(poly.centroid) or poly.centroid.y<948. or wet.contains(poly.centroid):continue
        h=tags.get('height');levels=tags.get('building:levels')
        try:x=float(h.split('m')[0].strip()) if h else float(levels)*3.23
        except (ValueError,TypeError,AttributeError):x=None
        source="OSM height" if h else "OSM levels scale inferred" if levels else "inferred silhouette"
        if not x:
            n=tags['building'];a=poly.area
            if n=='detached':h=rnd.uniform(7,11)
            elif n in ('residential','apartments'):h=rnd.choice([8,9,11,13])*3.02 if island.contains(poly.centroid) else rnd.choice([8,9,13,16,20,26])*3.06
            elif n in ('hospital','hotel','commercial','school'):h=rnd.choice([6,7,9,12])*3.48
            else:h=rnd.uniform(7.,13.) if a<300 else rnd.uniform(12.,29.) if a<950 else rnd.uniform(18.,43.)
            x=h
        for ring in visible(poly.simplify(.33,preserve_topology=True)):
            plots.append(dict(id="way/"+str(k),xy=ring,h=float(np.clip(x,3.,137.)),status=source,kind=tags['building']))
    existing=sh.unary_union([sh.Polygon(q["xy"]) for q in plots])
    def isle(u,v):
        if inland.covers(sh.Point(u,v)) and not existing.contains(sh.Point(u,v)):
            trees.append([u,v,3.14,rnd.uniform(7.,18.),rnd.uniform(3,7.9),int(rnd.integers(0,10))])
    for part in sh.get_parts(island.buffer(-5.5)):
        if part.geom_type!='Polygon':continue
        ln=part.exterior
        for t in np.arange(0,ln.length,6.62):
            p=ln.interpolate(t+rnd.uniform(0,2.))
            if window.covers(p) and rnd.uniform()>.097:isle(p.x,p.y)
    for x,y in rnd.uniform([-860,1110],[1024,1920],size=(2850,2)):isle(x,y)
    return dict(channel=channel,wet=wet,island=island,inland=inland,plots=plots,trees=trees)
def main():
    rng=np.random.default_rng(162554)
    with gzip.open(MASS,'rt',encoding='utf8') as f:m=json.load(f)
    with np.load(WORK/'场地.npz') as a:
        q=read(WORK/'地表索引.json')
        soils=[a[v['token']] for v in q if v['kind'] in ('soil','water','city') and v['token'] in a]
        wat=area(a['m052'])
    trace=[]
    for f in soils:
        n=np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0])
        fine=f[np.abs(n[:,2])>1e-7]
        if not len(fine):continue
        rings=sh.polygons(fine[:,:,:2].astype(float))
        # Non-manifold terrain subsets have internal cuts. Union the actual XY triangles
        # rather than trusting polygonised boundary loops around those cuts.
        chunks=[]
        for j in range(0,len(fine),7600):
            chunks.append(sh.unary_union(rings[j:j+7600],grid_size=.002))
        p=simple(sh.unary_union(chunks,grid_size=.002))
        if not p.is_empty:trace.append(p)
    import ast
    def region(p,k):
        tree=ast.parse(p.read_text("utf-8-sig"))
        a=next(n.value for n in tree.body if isinstance(n,ast.Assign) and getattr(n.targets[0],"id",None)==k)
        return sh.Polygon(ast.literal_eval(a.args[0] if isinstance(a,ast.Call) else a))
    trace.extend([region(R16/'project_r16.py','SCOPE'),region(R15/'plan_context.py','CONTEXT'),sh.box(163,274,485,434)])
    site=simple(sh.unary_union(trace,grid_size=.002).buffer(.28).buffer(-.28))
    assert site.contains(sh.Point(300,310)) and site.contains(sh.Point(88,399))
    write(DATA/"连片保护线.geojson",json.loads(sh.to_geojson(site)))
    print('site limits',site.bounds,site.area,flush=True)
    nxt=TIN
    with np.load(nxt) as raw:
        xyz=raw['vertices'];f=raw['faces'][:,:3].astype('i')
    p=xyz[f]
    keep=(p[:,:,1].max(1)>65.)&(p[:,:,0].max(1)>-342.)&(p[:,:,0].min(1)<729.)&(p[:,:,1].min(1)<658.)
    p=p[keep]
    n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);p=p[np.abs(n[:,2])>.00001]
    # Filter using the actual existing site. Cut back hidden surfaces by 25 cm before reaching an edge.
    outside=sh.box(-348.,58.,738.,654.).difference(site.buffer(-.23))
    sh.prepare(outside);sel=sh.contains_xy(outside,*p.mean(axis=1)[:,:2].T)
    margin=sh.box(-348.,58.,738.,654.).difference(site.buffer(-6.))
    near=sh.contains_xy(margin,*p.mean(axis=1)[:,:2].T)
    g=clip(p[near|sel],outside)
    assert len(g)>100
    # Follow the saved grade on the near side. The far-side context surface never covers the real route.
    A=np.concatenate([v.reshape(-1,3) for v in soils])
    E=sh.get_coordinates(site.boundary.segmentize(.75))
    lows=cKDTree(A[:,:2]);z=A[lows.query(E)[1],2]
    d,ix=cKDTree(E).query(g[:,:,:2].reshape(-1,2))
    u=np.clip(d/9.,0,1);old=g[:,:,2].ravel()
    target=np.minimum(old-.11,z[ix]-.073)
    g[:,:,2]=(np.where(d<.32,target,z[ix]-.095)*(1-u)+old*u).reshape(-1,3)
    inside=site.buffer(-.331)
    overlap=sh.contains_xy(inside,*g.mean(axis=1)[:,:2].T)
    # Exclude any long TIN chord crossing a sharp re-entrant corner of the outer cut.
    g=g[~overlap]
    assert not sh.contains_xy(inside,*g.mean(axis=1)[:,:2].T).any()
    # Interpolate continuous supporting elevations for the non-authoritative backdrop.
    point=g.reshape(-1,3);tree=cKDTree(point[:,:2])
    def contact(v):
        ds,ids=tree.query(v,k=4);w=1./np.maximum(ds,.009)**2
        return np.sum(point[ids,2]*w,axis=-1)/np.sum(w,axis=-1)
    copied=[];shapes=[]
    for row in m['objects']:
        if row['layer']!='Building_Massing':continue
        mesh=row['mesh'];src=row['stable_id']
        if str(src)[-6:] in ('000002','000010','000011','000037','000038','000049','000274','000277','000278','000287','000289'):continue
        if str(row.get('provenance',{}).get('role','')).lower().startswith(('unresolved','missing')):continue
        v=np.array(mesh['vertices'])+np.array(mesh.get('location',[0,0,0]))
        outline=sh.MultiPoint(v[:,:2]).convex_hull
        if outline.is_empty or not outside.covers(outline) or outline.distance(site)<2.8:continue
        if str(src)[-6:] in ('000109',) or '围合' in row.get('name','') or '学五饭堂' in row.get('name','') or '叶葆定' in row.get('name',''):continue
        # Silhouettes are existing M2 volumes only. Extend the lowest apron into the support if necessary.
        minZ=v[:,2].min();feet=v[:,2]<minZ+1.5
        v[feet,2]=np.minimum(v[feet,2],contact(v[feet,:2])-.24)
        copied.append(dict(id=src,label=row['name'],verts=v,faces=mesh['faces'],mode="M2 display mass only"))
        shapes.append(outline)
    b=sh.unary_union(shapes).buffer(1.6)
    trees=[]
    for t in m['trees']:
        x,y,_=t['xyz'];p=sh.Point(x,y)
        if not outside.covers(p) or site.distance(p)<5.5 or b.covers(p) or tree.query([x,y])[0]>3.4:continue
        trees.append([x,y,float(contact([x,y])),t['proxy_height_m'],t['proxy_radius_m'],int(rng.integers(10)),t['id']])
    shore=bank()
    water=shore['wet'].difference(wat).difference(site.buffer(.005))
    # Suppress city-side triangles south of the original cove. Water is on the same display level.
    land=shore['inland'].intersection(sh.box(-1090.,947.,1380.,2040.))
    farwater=triangles(water)
    farland=triangles(land)
    np.savez_compressed(DATA/'边界延续.npz',south=g.astype('f'),river=farwater.astype('f'),land=farland.astype('f'))
    write(DATA/'背景建筑与树群.json',dict(mass=copied,trees=trees,bank=shore['plots'],groves=shore['trees']))
    rec=dict(source_m2=digest(MASS),source_r09=digest(TIN),source_osm=digest(P),context_only=True,
             source_channel="way/9768213",island="way/29327738",offcampus_attribution="© OpenStreetMap contributors, ODbL",
             context_ground=len(g),bank_trees=len(shore['trees']),local_trees=len(trees),m2_masses=len(copied),OSM_heights=Counter(x['status'] for x in shore['plots']),
             protected_area=site.area,support_xyz_range=[point.min(0),point.max(0)])
    print(rec,flush=True);write(CHECK/'远景数据.json',rec)
if __name__=='__main__':main()
