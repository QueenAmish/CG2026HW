"""Audit the ten real ground-floor balcony slabs and confine a cut to signed 42 land triangles."""

from dataclasses import dataclass
from pathlib import Path
import gzip
import hashlib
import json
import sys

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT.parent/'全校高精度白模/九栋本批收口-2026-12-03/白模/168'
GROUND = ROOT/'工作/精修/分栋查地/合并后回读'
GROUND_HASH = '216fc46985abd9df67610d972bf0582e9b3191a76bd317d99af87100ffe0e218'
HOST = 'CAMPUS/TERRAIN/3/1/0'
PATCH = HERE/'168首层阳台落地替换.npz'
SURVEY = HERE/'168整列首层阳台复核.json'
RECEIPT = HERE/'168首层阳台原新三角指纹.json'
MAP = HERE/'168首层阳台修订及道路避让.geojson'
WORK_AREA = (748., 327., 841., 397.)
GRADE_FLOOR = 8.151
BASE_STRIP = .052
WIDE = 1.23
SPACING = .14
NO_CHANGE_ROAD = .22


def read(f):
    return json.loads(Path(f).read_text(encoding='utf-8'))


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def write(f,x):
    Path(f).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


class Surface:
    """Positive horizontal projection of saved triangles, retaining exact affine height."""

    def __init__(self, triangles):
        saved=np.asarray(triangles,dtype=float).reshape((-1,3,3))
        n=np.cross(saved[:,1]-saved[:,0],saved[:,2]-saved[:,0])[:,2]
        self.rows=np.flatnonzero(n>8.e-10)
        self.xyz=saved[self.rows]
        self.polys=sh.polygons(self.xyz[:,:,:2])
        self.tree=sh.STRtree(self.polys)
        d=self.xyz[:,1:]-self.xyz[:,0:1]
        self.g=np.linalg.solve(d[:,:,:2],d[:,:,2:3]).reshape(-1,2)

    def take(self,xy):
        xy=np.asarray(xy,dtype=float).reshape(-1,2)
        p,i=self.tree.query(sh.points(xy),predicate='intersects')
        q=self.xyz[i,0]
        z=q[:,2]+np.einsum('ij,ij->i',xy[p]-q[:,:2],self.g[i])
        elevated=np.full(len(xy),-np.inf)
        np.maximum.at(elevated,p,z)
        top=np.full(len(xy),-1,dtype=int)
        high=z==elevated[p]
        top[p[high]]=self.rows[i[high]]
        return elevated,top

    def outline(self,close=.000001):
        return sh.union_all(self.polys,grid_size=close)


def clips(t):
    i,j,k,l=WORK_AREA
    a=t.min(1);b=t.max(1)
    return (b[:,0]>=i)&(a[:,0]<=k)&(b[:,1]>=j)&(a[:,1]<=l)


def raster(rect,pitch):
    x,y=np.meshgrid(np.arange(rect[0]+.223*pitch,rect[2],pitch), np.arange(rect[1]+.507*pitch,rect[3],pitch))
    return np.c_[x.ravel(),y.ravel()]


def within(geom,coords):
    return sh.intersects_xy(geom,coords[:,0],coords[:,1])


def parts(geometry):
    if geometry.is_empty:
        return []
    if geometry.geom_type=='Polygon':
        return [geometry]
    return [p for item in geometry.geoms for p in parts(item)] if hasattr(geometry,'geoms') else []


def elevate(poly,triangle):
    center=triangle[0]
    step=triangle[1:]-center
    gradient=np.linalg.solve(step[:,:2],step[:,2])
    copy=[]
    for area in parts(poly):
        if area.area<1.e-10:continue
        for tri in sh.constrained_delaunay_triangles(area).geoms:
            xy=np.asarray(sh.orient_polygons(tri).exterior.coords)[:3]
            copy.append(np.c_[xy,center[2]+(xy-center[:2])@gradient])
    return copy


def site():
    field=read(GROUND/'场地索引.json')
    assert field['parent']==GROUND_HASH
    core=None
    all_surface=[]
    rigid=[]
    terrain_source=[]
    for entry in field['objects']:
        x0,y0,z0=entry['minimum'];x1,y1,z1=entry['maximum']
        if x1<WORK_AREA[0] or y1<WORK_AREA[1] or x0>WORK_AREA[2] or y0>WORK_AREA[3]:
            continue
        f=GROUND/(entry['file']+'.npz')
        assert sha(f)==entry['sha']
        src=np.load(f)
        tri=src['tri']
        hit=clips(tri)
        if not hit.any():continue
        key=entry['key']
        if key==HOST:
            core=(entry,{k:src[k] for k in src.files})
        else:
            all_surface.append(tri[hit])
            if key.endswith('/1') or any(z in key for z in ('/PAVE/','/ROAD/','/R05/')):
                rigid.append(tri[hit])
                terrain_source.append(key)
    if not core:raise ValueError('The exact 216fc469… signed 168 soil tile is absent')
    assert rigid
    hard=Surface(np.concatenate(rigid))
    independent=np.concatenate(all_surface)
    return core,hard,independent,terrain_source


def extract():
    j=read(HERE/'168首层阳台与接地实网格.json')
    f=HERE/'168首层阳台与接地实网格.npz'
    assert j['mesh_extract_sha256']==sha(f)
    archived=np.load(f)
    decks={}
    for r in j['components']:
        if r['role']!='balcony_floor':continue
        t=archived[r['mesh_key']]
        upper=t[(np.ptp(t[:,:,2],axis=1)<.012)&(t[:,:,2].mean(1)>8.19)]
        surface=Surface(upper)
        deck=surface.outline()
        if deck.area<3.:raise ValueError(r['id'])
        r['deck_area_m2']=float(deck.area)
        r['deck_top_m']=float(np.max(upper[:,:,2]))
        decks[r['id'].split('_')[1]]=(deck,r)
    assert len(decks)==10
    return j,decks,archived


def describe(core,hard,alone,decks,archived,meta):
    m,src=core
    base=Surface(src['tri'])
    assembled=Surface(np.concatenate([src['tri'][clips(src['tri'])],alone]))
    roads=hard.outline()
    original=read(SOURCE/'campus_input.json')
    osm=sh.union_all([LineString(x['geometry_local']['coordinates']) for x in original['nearby_roads']])
    orig_file=SOURCE/'terrain_input.json.gz'
    with gzip.open(orig_file,'rt',encoding='utf-8') as file:
        data=json.load(file)
    orig=Surface(np.asarray(data['vertices'])[np.asarray(data['faces'])])
    report={}
    all_samples={}
    for name,(deck,r) in decks.items():
        query=raster(deck.bounds,.071)
        xy=query[within(deck.buffer(-.009),query)]
        old,idx=base.take(xy)
        active,_=assembled.take(xy)
        init,_=orig.take(xy)
        higher=active>r['deck_top_m']+.015
        code=src['code'][idx[idx>=0]]
        report[name]={'component_id':r['id'],'display_parent':r['layer'],'full_plate_area_m2':r['deck_area_m2'],
                      'deck_top_m':r['deck_top_m'],'tested_plate_locations':len(xy),'public_land_intrusion_points':int(higher.sum()),
                      'maximum_ground_over_deck_m':float(max(0.,np.max(active-r['deck_top_m']))),
                      'soil_tags':{str(j):int(ct) for j,ct in zip(*np.unique(code,return_counts=True))},
                      'minimum_gap_to_actual_hard_road_m':float(deck.distance(roads)),
                      'nearest_mapped_road_centerline_m':float(deck.distance(osm)),
                      'min_max_active_public_under_deck_m':[float(active.min()),float(active.max())],
                      'minimum_maximum_original_frozen_terrain_under_deck_m':[float(np.min(init)),float(np.max(init))],
                      'bounds':list(deck.bounds)}
        all_samples[name]=(xy,active)
    write(SURVEY,{'environment_sha256':GROUND_HASH,'building_sha256':meta['000130_final_asset_sha256'],'host_mesh_sha256':m['sha'],
                  'balconies':report,'source_terrain_sha256':sha(orig_file)})
    print(*[(k,v['public_land_intrusion_points'],round(v['maximum_ground_over_deck_m'],3),round(v['minimum_gap_to_actual_hard_road_m'],3),
             [round(x,3) for x in v['minimum_maximum_original_frozen_terrain_under_deck_m']]) for k,v in report.items()],sep='\n',flush=True)
    return report,roads,base,assembled,all_samples,osm


@dataclass
class Relief:
    name: str
    deck: object
    pad: object
    blend: object


def draft(core,hard,alone,decks,archived,meta):
    report,road,base,full,all_samples,osm=describe(core,hard,alone,decks,archived,meta)
    hosts,src=core
    geom=sh.polygons(src['tri'][:,:,:2])
    signed_land=sh.union_all(geom[src['code']==42],grid_size=.000005)
    hold=sh.union_all([road.buffer(NO_CHANGE_ROAD),osm.buffer(1.72,join_style=2)])
    eligible=signed_land.difference(hold).buffer(-.025,quad_segs=4)
    relief=[]
    for name,(foot,tag) in decks.items():
        if not report[name]['public_land_intrusion_points']:continue
        ctr=foot.buffer(BASE_STRIP,quad_segs=5)
        outer=ctr.buffer(WIDE,quad_segs=7)
        if not eligible.covers(outer):
            raise ValueError(('fixed road or soil edge limits a verified balcony shoulder',name))
        relief.append(Relief(name,foot,ctr,outer))
    assert {p.name for p in relief}=={'EN2','ESH4'}

    # Cut only the independently sampled host. A single world lattice is shared across original triangle edges.
    union=sh.union_all([x.blend for x in relief])
    hit=np.flatnonzero((src['code']==42)&sh.intersects(geom,union))
    for name in ('face','mat','code'):
        assert len(src[name])==len(geom)
    assert len(np.unique(src['face'][hit]))==len(hit)
    pads=sh.union_all([r.pad for r in relief])
    xa,ya,xb,yb=union.bounds
    x=np.arange(np.floor(xa/SPACING)*SPACING,xb+SPACING,SPACING)
    y=np.arange(np.floor(ya/SPACING)*SPACING,yb+SPACING,SPACING)
    tiles=[box(a,b,c,d) for a,c in zip(x,x[1:]) for b,d in zip(y,y[1:])]
    index=sh.STRtree(tiles)

    def height(tris):
        p=np.array(tris,dtype=float)
        all_xy=p[:,:,:2].reshape(-1,2)
        influence=np.zeros(p.shape[:2],dtype=float)
        for rr in relief:
            sep=sh.distance(rr.pad,sh.points(all_xy)).reshape(-1,3)
            inf=np.clip(1.-sep/WIDE,0.,1.)
            influence=np.maximum(influence,(3.-2.*inf)*inf**2)
        p[:,:,2]+=np.minimum(0.,GRADE_FLOOR-p[:,:,2])*influence
        return p

    remaining=[]
    novel=[]
    marks=[]
    raw_count=0
    for i in hit:
        poly=geom[i]
        material=src['tri'][i]
        active=poly.intersection(union)
        if active.area<=1.e-10 or material[:,2].max()<=GRADE_FLOOR+.000001:
            continue
        out=elevate(poly.difference(union),material)
        add=[]
        for cell in index.query(active,predicate='intersects'):
            touch=active.intersection(tiles[cell])
            if touch.area<=1.e-10:continue
            add.extend(elevate(touch.intersection(pads),material))
            add.extend(elevate(touch.difference(pads),material))
        if not add:continue
        baked=height(add)
        if np.max(np.asarray(add)[:,:,2]-baked[:,:,2])<=.000001:continue
        seen=np.concatenate((np.asarray(out).reshape(-1,3,3),baked))
        residue=abs(sh.area(sh.polygons(seen[:,:,:2])).sum()-poly.area)
        if residue>.000001:
            raise ValueError(('exact projected coverage was not preserved',int(src['face'][i]),residue))
        remaining.append(i)
        novel.extend(seen)
        marks.extend([raw_count]*len(seen))
        raw_count+=1

    if not remaining:raise ValueError('No signed land triangles matched the repair')
    remaining=np.asarray(remaining)
    novel=np.asarray(novel)
    marks=np.asarray(marks,dtype=int)
    selected=src['tri'][remaining]
    live=np.ones(len(src['tri']),dtype=bool)
    live[remaining]=False
    evaluated=Surface(np.concatenate((src['tri'][live],novel,alone)))
    road_protect=road.buffer(.05).intersection(box(*WORK_AREA))
    forced=union.buffer(.011)
    before_after={}
    atlas_probes=[]
    for name,(xy,old) in all_samples.items():
        h,_=evaluated.take(xy)
        hits=h>decks[name][1]['deck_top_m']+.015
        before_after[name]={'points':len(xy),'resolved_overlap':int(((old>decks[name][1]['deck_top_m']+.015)&~hits).sum()),
                            'surface_remaining_above_deck':int(hits.sum()),'maximum_height_change_m':float(np.max(abs(h-old))),
                            'new_maximum_ground_height_m':float(h.max()),'shortest_outdoor_clearance_below_deck_m':float(decks[name][1]['deck_top_m']-h.max())}
        atlas_probes.append(np.c_[xy,h,np.full(len(h),int(name in ('EN2','ESH4')))])
    xy=raster(WORK_AREA,.33)
    xy=xy[within(road_protect,xy) | ~within(forced,xy)]
    old,_=full.take(xy)
    current,_=evaluated.take(xy)
    available=np.isfinite(old)
    xy,old,current=xy[available],old[available],current[available]
    maximum_guard=float(np.max(abs(current-old)))
    guard_roads=int(np.sum(within(road_protect,xy)))
    route_points=[[820.9976375231703,369.0358312437336],[825.2417066666206,366.5424337350565]]
    y0,_=full.take(route_points)
    y1,_=evaluated.take(route_points)
    ramps=[]
    for rr in relief:
        p=raster(rr.blend.bounds,.049)
        p=p[within(rr.blend,p)]
        old_h,_=full.take(p)
        new_h,_=evaluated.take(p)
        ramp={'balcony':rr.name,'patch_area_m2':float(rr.blend.area),'maximum_drop_m':float(np.max(old_h-new_h)),
              'minimum_to_mapped_road_centerline_m':float(rr.blend.distance(osm)),
              'minimum_to_native_hard_road_m':float(rr.blend.distance(road))}
        assert np.isfinite(old_h).all() and np.isfinite(new_h).all()
        ramps.append(ramp)
    passes=(all(v['surface_remaining_above_deck']==0 for v in before_after.values()) and maximum_guard<=.00015
            and all(v['maximum_height_change_m']<=.00015 for k,v in before_after.items() if k not in ('EN2','ESH4')))
    if not passes:
        raise ValueError((before_after,maximum_guard))
    np.savez_compressed(PATCH,raw=selected,ids=src['face'][remaining],new=novel,indices=src['face'][remaining][marks],
                        owners=np.full(len(novel),130,dtype=np.int32),source_triangle=marks,
                        source_code=src['code'][remaining],source_material=src['mat'][remaining],
                        reference_plate_rays=np.concatenate(atlas_probes),guard_rays=np.c_[xy,old],
                        flagged_endpoint_rays=np.c_[route_points,y0,y1])
    summary={'passed':bool(passes),'environment_sha256':GROUND_HASH,'building_sha256':meta['000130_final_asset_sha256'],
             'host':HOST,'host_archive_sha256':hosts['sha'],'host_file':hosts['file']+'.npz','patch_sha256':sha(PATCH),
             'source_mesh_key_match':'signed world-coordinate triangle geometry; original face index stored only for parent stage',
             'original_faces':len(selected),'replacement_triangles':len(novel),'far_guard_count':len(xy),
             'native_road_zone_control_count':guard_roads,'max_grade_delta_outside_edit_m':maximum_guard,
             'balcony_results':before_after,'blending_layers':ramps,'protected_road_source_space':'hard terrain triangles and 1.72 m buffer on retained map road centerlines',
             'retained_balcony_threshold_z':8.196,'balcony_contact_ground_z':GRADE_FLOOR,
             'forward_runtime_upstream':'Use original signed host shape reconstructed from currently versioned ground tile'}
    write(RECEIPT,summary)
    shapes=[]
    for rr in relief:
        shapes.extend([(rr.name+'原阳台',rr.deck,'saved_balc_footprint'),
                       (rr.name+'可调地表',rr.blend,'allowed_grade_limit')])
    shapes.append(('既有实铺保护范围',road_protect,'hard_road_keep'))
    shapes.extend([(name+'既有原位阳台',geom,'other_balcony_keep') for name,(geom,_) in decks.items() if name not in ('EN2','ESH4')])
    write(MAP,{'type':'FeatureCollection','reference':'V01 XY meters, EPSG:32649 original origin, EGM2008 display Z',
               'features':[{'type':'Feature','geometry':mapping(geom),'properties':{'kind':kind,'name':name}} for name,geom,kind in shapes]})
    print('168 precise scope',len(selected),len(novel),ramps,'fixed public',len(xy),maximum_guard,'source',hosts['sha'],flush=True)
    return summary


def main():
    metadata,decks,arch=extract()
    core,hard,alone,road_sources=site()
    draft(core,hard,alone,decks,arch,metadata)


if __name__=='__main__':
    main()
