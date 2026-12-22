"""Use current exterior elements as precise vegetation breaks.
A display-only grade can include grass and stone under one material. Their real meshes decide the edge.
"""
from thresholds171 import *
from shapely.geometry import Polygon,shape,mapping
import re,gc,math
FLOORS=TEMP/'硬铺真实表面'
INHIBIT=PLAN/'真实台阶停草域.npz'
LEDGER_V=VER/'实板与门阶停草复核.json'
TRACE=PLAN/'实板与门阶停草边界.json.gz'
KEEP=re.compile('loggia|threshold|landing|stairs|forecourt|apron|curb|step|tread|porch|path|ramp|approach|pav|plinth|column|\bdoor\b|base..wall|排水|坡道|踏|石阶|梯段|外廊|入口|前坪|门槛|走廊',re.I)
SOFT=re.compile('soil|lawn|landscape|gabion|grass|ground[-_ ]?cover|planter|moss|garden[-.]bed|habitat|planting|green-land|泥土|种植|草皮|树穴|花池|地被|草地|地形|草坡|土壤',re.I)
GENERIC=re.compile('^grade|^site(/|[-_.]?ground|[-_.]?surface)?$|terrain|ground[-_.]?surface|context_perimeter|perimeter_cut|site[-_.]?adjust|terrain[-_.]?patch|^earth(work)?$',re.I)
EXCLUDE={'wall','window','door','window_frame','door_frame','handle','equipment','furniture','rail','railing','roof','ornament','balcony_glass','door_leaf','decoration','screen','wall_detail','opening','window_sill','detail'}
SOURCE_ROOT=SPACE/'下沉梯回读'
def use_all():
    assert AFTER==SOURCE_ROOT,'use final as the first argument'
    set_mode(False)
    assert probe.INDEXED['parent']==read(VER/'连续环境重开.json')['sha256']
def unique_faces(tri):
    order=np.lexsort((tri[:,:,1],tri[:,:,0]),axis=1)
    flat=np.ascontiguousarray(np.take_along_axis(tri[:,:,:2],order[...,None],axis=1).round(4).astype('f').reshape(-1,6))
    flat[flat==0]=0.
    key=flat.view('V24').reshape(-1)
    return np.sort(np.unique(key,return_index=True)[1])
def actual_ground(b):
    d=read(FLOORS/(b+'.json'))
    assert d['source_sha']==read(VER/'实网格分库'/(b+'.json'))['sha256']
    src=FLOORS/(b+'.npz')
    assert digest(src)==d['summary']
    x=np.load(src);p=x['tri'].astype('d');ids=x['id'];mats=x['mat']
    eligible=np.array([v['role']not in EXCLUDE and not SOFT.search(v['id']) and
        (bool(KEEP.search(v['id']))or v['role']in ['floor','stair','stair_structure','stair_landing','column','pier','plinth','foundation','floor_finish','steps','landing','threshold','paving','door_sill','balcony','porch','platform']or
          v['role']in ['site','site_detail'] and not GENERIC.search(v['id'])and len(v['id'])>4)
        and v['id']not in ('B1-ROOF-DECK','B1-FLOOR') for v in d['parts']],bool)
    eligible&=np.array([not q['id'].endswith('wall-cap')for q in d['parts']])
    keep=eligible[ids] & np.array([not SOFT.search(name)for name in d['slots']],bool)[mats]
    if not np.any(keep):return Polygon(),{},len(p)
    a=p[keep].min((0,1))[:2]-.1;z=p[keep].max((0,1))[:2]+.1
    land=Ground((a,z))
    keep&=(p[:,:,2].min(1)<land.h.max()+3.9)&(p[:,:,2].max(1)>land.xyz[:,:,2].min()-.23)
    steps=np.array([k['role'] in ('step','stair','landing','stairs','site_path','stair_landing','ramp','porch','paving')or bool(KEEP.search(k['id']))for k in d['parts']])
    screen=np.zeros(len(p),bool)
    U=np.flatnonzero(keep)
    pv=p[U]
    # Include actual contact skins and near-land stair treads. High open balconies do not remove their courtyard.
    for weights in [[1/3]*3,[.72,.14,.14],[.14,.72,.14],[.14,.14,.72]]:
        pts=np.einsum('i,kij->kj',np.array(weights),pv)
        h,_=land.sample(pts[:,:2]);dz=pts[:,2]-h
        okay=((dz>-.22)&(dz<.82))|(steps[ids[U]]&(dz>-.46)&(dz<3.36))
        screen[U[okay]]=True
    q=np.flatnonzero(screen)
    if not len(q):return Polygon(),{},len(p)
    selected=q[unique_faces(p[q])]
    faces=sh.polygons(p[selected,:,:2])
    poly=sh.union_all(faces,grid_size=.0008)
    poly=valid(poly.buffer(.014,quad_segs=2,join_style='mitre',mitre_limit=1.5).buffer(-.013,quad_segs=2,join_style='mitre',mitre_limit=1.5).simplify(.003))
    groups=Counter(d['parts'][j]['id']for j in ids[q])
    return poly,dict(groups),len(p)
def masks():
    all_polys={};info={}
    for b in sorted(p.stem for p in LIBS.glob('??????.blend')):
        poly,roster,num=actual_ground(b)
        if poly.area:all_polys[b]=poly
        info[b]=dict(exterior_triangles=num,selected_components=len(roster),selected_projection_m2=poly.area,
                    surfaces=sorted(roster),ref=digest(FLOORS/(b+'.npz')))
        if int(b)%11==0 or b=='000091':print('solid',b,num,len(roster),round(poly.area,2),flush=True)
    # Precise single-element cases and excavations that would otherwise retain plants from the uncut surface.
    changed=read(VER/'楼板下方地形分层实装.json')
    folder=SPACE/'净空复验裁接'
    for d in changed['tiles']:
        t=folder/d['file']
        assert digest(t)==d['digest']
        raw=np.load(t);tri=raw['new'];base=raw['raw'][raw['source_triangle']]
        n=np.cross(base[:,1]-base[:,0],base[:,2]-base[:,0])
        h=base[:,0:1,2]-((tri[:,:,:2]-base[:,:1,:2])*(n[:,:2]/n[:,2:])[:,None,:]).sum(2)
        hit=(raw['owners']>0)&((h-tri[:,:,2]).max(1)>.003)
        masks=sh.polygons(tri[hit,:,:2])
        surface=sh.union_all(masks,grid_size=.0005)
        surface=valid(surface.buffer(.007,quad_segs=2).buffer(-.006,quad_segs=2).simplify(.003))
        if surface.area:all_polys['below-grade-'+d['file']]=surface
    for b,accepted in [('000278',['slab-B1','south-entrance-platform']),('000272',['496.B1.StructuralSlab'])]:
        t=components(b)
        idx=[i for i,a in enumerate(t[0]['parts'])if a['id']in accepted]
        layer=t[1][np.isin(t[2],idx)&t[7]&(abs(t[5][:,2])>.002)]
        assert len(layer)
        all_polys['covered-'+b]=repaired_plate(layer)
    for f in [ROOT/'道路/黑石屋西阶净面/黑石屋西阶净面避草.geojson',ROOT/'道路/一教西门收口/一教新平坪保持通行域.geojson',VER/'一教平台侧翼灰地范围.geojson']:
        d=read(f)
        all_polys[f.stem]=valid(sh.union_all([shape(x['geometry'])for x in d['features']]))
    shore=ROOT/'道路/西湖东北临水步道实景/西湖北岸新近步面排草.geojson'
    assert digest(shore)=='97dd98270a016a526bbf09fd29650ee21d06c3d0c5ba7fe5083421d2613403c6'
    for f in [shore,ROOT/'道路/黑石屋西阶净面/黑石屋北门硬面避草.geojson']:
        all_polys[f.stem]=valid(sh.union_all([shape(u['geometry'])for u in read(f)['features']]))
    return all_polys,info
def design():
    use_all()
    layers,records=masks()
    geo=sh.union_all(list(layers.values()),grid_size=.001)
    exact=valid(geo.buffer(.024,quad_segs=3,join_style='mitre',mitre_limit=1.55).simplify(.003))
    shells=[];areas=0.;largest=0
    for g in pieces(exact):
        if g.area<.00025:continue
        poly=sh.constrained_delaunay_triangles(g)
        a=np.array([t.exterior.coords[:3]for t in poly.geoms if t.area>1.e-8])
        if not len(a):continue
        shells.append(a);areas+=g.area;largest=max(largest,len(a))
    triangles=np.concatenate(shells)
    xy,idx=np.unique(triangles.astype('f').reshape(-1,2),axis=0,return_inverse=True)
    idx=idx.reshape(-1,3).astype('i')
    a=xy[idx].astype('d')
    e=a[:,1]-a[:,0];f=a[:,2]-a[:,0];n=e[:,0]*f[:,1]-e[:,1]*f[:,0]
    idx[n<0]=idx[n<0,::-1];idx=idx[abs(n)>1.e-8]
    actual=.5*abs(n).sum()
    assert abs(areas-actual)<.2
    print('edge',len(xy),len(idx),areas,actual,'largest',largest,flush=True)
    np.savez_compressed(INHIBIT,xyz=np.c_[xy,xy[:,1]*0.].astype('f'),faces=idx)
    write(TRACE,dict(sources={k:mapping(g)for k,g in layers.items()},mask=mapping(exact)))
    md=read(VER/'连续环境重开.json')
    controls={}
    src=np.load(PLAN/'矮茬控制场.npz');a=src['dist'];pixel=src['px'];x0,y0=src['upper']
    for b,poly in layers.items():
        # Control samples are an indication of coverage and are not a count of cut blades.
        bounds=np.array(poly.bounds)
        if poly.is_empty:continue
        xi=np.arange(max(0,int((bounds[0]-x0)/pixel)-1),min(a.shape[1]-1,int((bounds[2]-x0)/pixel)+2))
        yi=np.arange(max(0,int((y0-bounds[3])/pixel)-1),min(a.shape[0]-1,int((y0-bounds[1])/pixel)+2))
        x,y=np.meshgrid(xi,yi)
        sh.prepare(poly);ok=sh.intersects_xy(poly,x0+(x+.5)*pixel,y0-(y+.5)*pixel)
        controls[b]=int(sum(a[y[ok],x[ok]]>12))
    check=layers['黑石屋西阶净面避草']
    assert check.difference(exact).area<1.e-5
    write(LEDGER_V,dict(display_surface_sha=md['sha256'],cases=records,intermediate=md['inputs'],hash=digest(INHIBIT),trace_sha=digest(TRACE),
        measure='原室外构件的平面实投影，排除明显高架和跨空面。原草地分布仍保留，新增构件仅抑制会触及实体的近地实例。',
        total_contour_area_m2=areas,usable_mesh_m2=actual,vertices=len(xy),triangles=len(idx),raster_pitch=pixel,
        prior_possible_seeds=controls,building_captures=len(records),old_root_samples_inside=sum(v>0 for k,v in controls.items()if k.isnumeric()),
        evidence='来自保存场景的构件接触检查。投影覆盖面积不代表植被面积或实地变化。'))
if __name__=='__main__':design()
