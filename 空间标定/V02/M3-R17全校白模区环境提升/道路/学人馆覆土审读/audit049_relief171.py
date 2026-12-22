"""Independently compare the signed 049 building, North Lake and proposed ground triangles."""

from pathlib import Path
import hashlib
import json
import sys

import numpy as np
import shapely as sh
from shapely.geometry import Polygon, Point, LineString, mapping, shape, box


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT.parent / '全校高精度白模/批次18/000049_中大学人馆'
WORK = ROOT / '工作/精修/分栋查地'
PLAN = WORK / '下部让位'
MODEL = '000049'
TERRAIN = 'CAMPUS/TERRAIN/0/2/0'
NEIGHBOR = 'CAMPUS/TERRAIN/0/2/0/R17-LAKE'
APPROACH = Polygon([(125.07,579.54),(134.53,577.98),(132.77,567.33),(123.31,568.90)])
CLIP = (81.0,500.0,154.0,638.0)


def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def sha(p):
    with Path(p).open('rb') as handle:
        return hashlib.file_digest(handle,'sha256').hexdigest()


def write(p,x):
    Path(p).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')


def cross(projected):
    return np.cross(projected[:,1]-projected[:,0],projected[:,2]-projected[:,0])[:,2]


class Surface:
    def __init__(self, tris):
        work=np.asarray(tris,dtype=float).reshape((-1,3,3))
        n=cross(work)
        self.xyz=work[n>1.e-9]
        self.shape=sh.polygons(self.xyz[:,:,:2])
        self.index=sh.STRtree(self.shape)
        d=self.xyz[:,1:]-self.xyz[:,0:1]
        self.slope=np.linalg.solve(d[:,:,:2],d[:,:,2:3]).reshape(-1,2)

    def sample(self,xy):
        xy=np.asarray(xy,dtype=float).reshape(-1,2)
        pts,tri=self.index.query(sh.points(xy),predicate='intersects')
        raw=self.xyz[tri,0]
        z=raw[:,2]+np.einsum('ij,ij->i',xy[pts]-raw[:,:2],self.slope[tri])
        hit=np.full(len(xy),-np.inf)
        np.maximum.at(hit,pts,z)
        return hit

    def outline(self):
        return sh.union_all(self.shape,grid_size=.000001)


def raster(rect,pitch):
    x,y=np.meshgrid(np.arange(rect[0]+pitch*.227,rect[2],pitch),
                    np.arange(rect[1]+pitch*.581,rect[3],pitch))
    return np.c_[x.ravel(),y.ravel()]


def inside(geom,xy):
    return sh.intersects_xy(geom,xy[:,0],xy[:,1])


def clipped(t):
    a=t.min(1);b=t.max(1)
    return (b[:,0]>=CLIP[0])&(a[:,0]<=CLIP[2])&(b[:,1]>=CLIP[1])&(a[:,1]<=CLIP[3])


def slice_z(points,z,upper):
    ring=[]
    if not len(points):
        return ring
    p=points[-1]
    for q in points:
        i=p[2]<z if upper else p[2]>z
        j=q[2]<z if upper else q[2]>z
        if i!=j:
            ring.append(p+(q-p)*((z-p[2])/(q[2]-p[2])))
        if j:
            ring.append(q)
        p=q
    return ring


def occupied_area(surface,outline,lower,upper):
    # A continuous triangle-strip check catches narrow slivers between regular rays.
    z=surface.xyz[:,:,2]
    candidates=((z.max(1)>lower)&(z.min(1)<upper))
    tri=surface.index.query(outline,predicate='intersects')
    areas=[]
    for face in surface.xyz[tri[candidates[tri]]]:
        ring=slice_z(slice_z(face,lower,False),upper,True)
        if len(ring)<3:continue
        footprint=Polygon(np.asarray(ring)[:,:2])
        if not footprint.is_valid:
            footprint=sh.make_valid(footprint)
        part=footprint.intersection(outline)
        if part.area>1.0e-10:
            areas.append(part)
    return float(sh.union_all(areas).area) if areas else 0.


def audit(section_data=False):
    manifest=read(WORK/'000049.json')
    packed=np.load(WORK/'000049.npz')
    assert sha(WORK/'000049.npz')==manifest['result']
    assert sha(ROOT/'实景精修/装配/实网格/000049.blend')==manifest['input']
    raw,owner=packed['tri'],packed['owner']
    ids=np.asarray([row['id'] for row in manifest['parts']])
    original_model=SOURCE/'model.blend'
    report=read(WORK/'场地索引.json')
    edited=read(PLAN/'逐面改动.json')
    assert report['parent']==edited['source']
    assert sha(PLAN/'有效范围.json')==edited['volumes']
    rows=[r for r in edited['tiles'] if MODEL in r['owners']]
    possible={row['key']:row for row in rows}
    terrain0,terrain1,description={},{},[]
    changed=[]
    for source in report['objects']:
        x0,y0,zz=source['minimum'];x1,y1,z1=source['maximum']
        if x1<CLIP[0] or y1<CLIP[1] or x0>CLIP[2] or y0>CLIP[3]:
            continue
        key=source['key']
        f=WORK/(source['file']+'.npz')
        assert sha(f)==source['sha']
        array=np.load(f)
        t=array['tri'];retain=clipped(t)
        if not retain.any():continue
        terrain0[key]=t[retain]
        terrain1[key]=terrain0[key]
        if key not in possible:
            continue
        entry=possible[key]
        q=PLAN/entry['file']
        assert sha(q)==entry['digest'] and entry['source_digest']==source['sha']
        new=np.load(q)
        removed=np.isin(array['face'],new['ids'])
        assert np.array_equal(array['tri'][removed],new['raw'])
        t_new=new['new']
        terrain1[key]=np.r_[t[retain&~removed],t_new[clipped(t_new)]]
        mine=(new['owners']==int(MODEL))
        changed.append(t_new[mine])
        description.append({'component':key,'source_triangles':int(removed.sum()),'new_assigned':int(mine.sum()),
                            'source_sha256':source['sha'],'edit_sha256':entry['digest']})
    before=Surface(np.concatenate(list(terrain0.values())))
    after=Surface(np.concatenate(list(terrain1.values())))
    edited_xyz=np.concatenate(changed)
    cut_hot=Surface(edited_xyz).outline()
    upper_pl=raw[(ids[owner]=='L1-structural-floor')&(raw[:,:,2].mean(1)>4.13)]
    lower_pl=raw[(ids[owner]=='B1-structural-floor')&(raw[:,:,2].mean(1)>.611)]
    upper,lower=Surface(upper_pl).outline(),Surface(lower_pl).outline()
    lid=upper.buffer(-.35)
    room=lower.buffer(-.35)
    # Reconstruct the two shaft outlines directly from the existing slab and actual physical treads.
    holes=lower.difference(upper).intersection(room)
    holes=sh.union_all([g for g in holes.geoms if g.area>.2])
    steps={}
    for i in range(2):
        q=raw[np.char.startswith(ids[owner],f'B1-L1-{i}-switchback')]
        steps[str(i+1)]=Surface(q)
    guard_plan=read(ROOT/'预审/北湖/三栋门坪与墙脚复验.json')
    front_control=next(x for x in guard_plan['controls'] if x['part']=='000049')
    stone_centres=np.asarray(front_control['centres'],dtype=float)
    lattice=raster(lower.bounds,.235)
    z0,z1=before.sample(lattice),after.sample(lattice)
    basement=inside(room,lattice)
    street=inside(lid,lattice)
    void=inside(holes,lattice)
    exterior=lower.buffer(2.5).difference(lower.buffer(.052))
    exterior_lattice=raster(exterior.bounds,.195)
    exterior_lattice=exterior_lattice[inside(exterior,exterior_lattice)]
    cut_outside=cut_hot.difference(lower.buffer(.0001))
    used_terrain=before.sample(stone_centres[:,:2])
    result_terrain=after.sample(stone_centres[:,:2])

    def difference(name,dx, sample):
        all_valid=np.isfinite(dx)
        return {'name':name,'samples':len(dx),'coverage_gaps':int((~all_valid).sum()),
                'max_delta_m':float(np.max(abs(dx[all_valid]),initial=0.)),
                'changed_over_1mm':int(np.sum(abs(dx[all_valid])>.001)),
                'first_changed_xy':sample[all_valid&(abs(dx)>.001)][:6].tolist()}

    def indoors(name,mask,low,high):
        orig=mask&(z0>low)&(z0<high)
        next_=mask&(z1>low)&(z1<high)
        points=lattice[next_]
        return {'name':name,'footprint_samples':int(mask.sum()),'intruding_before':int(orig.sum()),
                'intruding_after':int(next_.sum()),'first_remaining_xy':points[:10].tolist(),
                'highest_remaining_m':float(np.max(z1[next_],initial=0.))}

    fixed=[difference('stone apron source supports',result_terrain-used_terrain,stone_centres[:,:2])]
    exterior0,exterior1=before.sample(exterior_lattice),after.sample(exterior_lattice)
    avail=np.isfinite(exterior0)|np.isfinite(exterior1)
    fixed.append(difference('real perimeter outside saved lower floor',exterior1[avail]-exterior0[avail],exterior_lattice[avail]))
    road_shapes={}
    for key,t in terrain0.items():
        if any(s in key for s in ('CAMPUS/PAVE/','R17/NORTH/JOIN/049','CAMPUS/R05/PAVING/')) or key.endswith('/1/R17-LAKE'):
            geom=Surface(t).outline().intersection(box(*CLIP))
            if geom.is_empty:continue
            road_shapes[key]=geom
            probes=raster(geom.bounds,.21)
            probes=probes[inside(geom,probes)]
            base_z=before.sample(probes);post_z=after.sample(probes)
            fixed.append(difference(key,post_z-base_z,probes))

    real_rooms=[indoors('B1 under the ceiling between exterior walls',basement&~void,.642,3.90),
                indoors('L1 room above the signed slab',street,4.164,9.06),
                indoors('both actual B1–L1 stair openings',basement&void,.642,4.164)]
    remaining_exact = {name:occupied_area(after,geom,low,high) for name,geom,low,high in
                       [('B1',room.difference(holes),.642,3.90),('L1',lid,4.164,9.06),
                        ('stair_shafts',holes,.642,4.164)]}
    stair_set={}
    for index,s in steps.items():
        geom=s.outline()
        xy=raster(geom.bounds,.095)
        xy=xy[inside(geom,xy)]
        track=s.sample(xy)
        old,new=before.sample(xy),after.sample(xy)
        high=4.145
        stair_set[index]={'area_m2':float(geom.area),'walk_samples':len(xy),
                          'terrain_in_stair_before':int(((old>track+.025)&(old<high)).sum()),
                          'terrain_in_stair_after':int(((new>track+.025)&(new<high)).sum()),
                          'terrain_above_highest_under_floor_before':int((old>high).sum()),
                          'terrain_above_highest_under_floor_after':int((new>high).sum())}
    result={'passed':not any(r['intruding_after'] for r in real_rooms) and not any(r['changed_over_1mm'] for r in fixed)
                     and not any(r['terrain_in_stair_after'] for r in stair_set.values()) and cut_outside.area<.00001
                     and max(remaining_exact.values())<.00001,
            'scope':MODEL,'original_white_model_sha256':sha(original_model),'published_mesh_sha256':manifest['input'],
            'mother_environment_sha256':edited['source'],'parent_plan_sha256':sha(PLAN/'逐面改动.json'),
            'planned_native_terrain':description,
            'B1_gross_footprint_m2':float(lower.area),'L1_slab_m2':float(upper.area),
            'planned_changed_area_m2':float(cut_hot.area),'outside_B1_area_m2':float(cut_outside.area),
            'upper_slab_gap_inside_B1_m2':float(holes.area),
            'finished_interior_subfloor_ground_range_m':[float(z1[basement].min()),float(z1[basement].max())],
            'lower_shell_footing_convention':'faces sweep 0–0.323 m into CCW footprint below L1; relief starts at 0.005 m inside',
            'stone_apron_projected_overlap_m2':float(cut_hot.intersection(APPROACH).area),
            'stone_plate_support_gap_before_m':float(np.max(stone_centres[:,2]-used_terrain)),
            'stone_plate_support_gap_after_m':float(np.max(stone_centres[:,2]-result_terrain)),
            'continuous_residual_in_occupied_slice_m2':remaining_exact,
            'proof_inside':real_rooms,'proof_stairs':stair_set,'stable_exterior':fixed}
    write(HERE/'学人馆覆土与通行复验.json',result)
    features=[]
    for tag,geom in [('B1实有封闭地板投影',lower),('L1实有承托板',upper),('真实梯井',holes),('原有效减让',cut_hot),
                     ('原东门石坪保护',APPROACH),('坡脚固定检查带',exterior),*road_shapes.items()]:
        features.append({'type':'Feature','geometry':mapping(geom),'properties':{'name':tag}})
    write(HERE/'学人馆可动与保留范围.geojson',{'type':'FeatureCollection','reference':'EPSG:32649 V01 world metre',
                                               'features':features})
    print('049',result['passed'],'changed',result['planned_changed_area_m2'],'outside',result['outside_B1_area_m2'],
          'entrance intersection m2',result['stone_apron_projected_overlap_m2'],flush=True)
    print('interior',real_rooms,'stairs',stair_set,'continuous residual',remaining_exact,flush=True)
    print('exterior',fixed,flush=True)
    if section_data:
        return result, before, after, lower, upper, cut_hot
    return result


if __name__=='__main__':
    audit()
