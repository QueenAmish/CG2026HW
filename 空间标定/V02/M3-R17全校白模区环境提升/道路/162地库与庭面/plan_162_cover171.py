"""Classify the reopened B1 flags and fit two concealed soffits below the shared courtyard."""

from pathlib import Path
from collections import Counter
import json

import numpy as np
import shapely as sh
from shapely.geometry import Polygon, box, mapping
from shapely.ops import transform

from plan_ground162171 import HERE, ROOT, SPEC, Surface, local, world, path, read_components, sha


READBACK = ROOT/'工作/精修/分栋查地/合并后回读'
INCIDENTS = READBACK/'000282原穿入筛点.npz'
RESULT = ROOT/'实景精修/复核/公共地表重开逐栋/000282.json'
ISSUE = HERE/'162地库余点二次复核.json'
KIT = HERE/'162双车槽庭下盖板控制.npz'
LIVE = HERE/'162双车槽庭下盖板指纹.json'
RANGE = (-18.568,-12.146)
UPPER_GUARD = -12.19
CENTER_CLEARANCE = 2.28
THICKNESS = .230
FLANGE_UNDERSIDE = 7.256
SEAT_HALF = 2.662
LANE_HALF = 2.45
DECK_HALF = 2.64
LOWER = 'R171/162/COVER/'


def read(f):
    return json.loads(Path(f).read_text(encoding='utf-8'))


def write(f,x):
    Path(f).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')


def boolean(x):
    return bool(np.isfinite(x))


def store(x):
    return float(x) if np.isfinite(x) else None


def source():
    note, data, by_id=read_components()
    parts={key:local(data[r['mesh_key']]) for (part,key),r in by_id.items() if part=='000282'}
    indexed=read(READBACK/'场地索引.json')
    all_terrain=[]
    for row in indexed['objects']:
        if row['key'] not in ('CAMPUS/TERRAIN/2/1/0','R171/162/SITE/SOIL-REJOIN'):
            continue
        f=READBACK/(row['file']+'.npz')
        assert sha(f)==row['sha']
        all_terrain.append(np.load(f)['tri'])
    return note, parts, indexed, Surface(local(np.concatenate(all_terrain)))


def inspect(note, parts, indexed, soil):
    ground_flags=np.load(INCIDENTS)['samples']
    points=ground_flags[ground_flags[:,2]<6.]
    uvz=local(points[:,:3])
    uv=uvz[:,:2]
    soil_z,_=soil.sample(uv)
    if not np.allclose(soil_z,points[:,3],atol=.00004,rtol=0.):
        raise ValueError('The selected saved 162 soil tiles do not account for these reopened points')
    room_roof=Surface(parts['B1-ROOF-DECK'])
    room_l1=Surface(parts['L1-FLOOR-PLATE'])
    roof,_=room_roof.sample(uv)
    l1,_=room_l1.sample(uv)
    w, _=path(parts['B1-DRIVE-WEST']).sample(uv)
    e, _=path(parts['B1-DRIVE-EAST']).sample(uv)
    wtop,_=Surface(parts['B1-DRIVE-WEST-WALLS']).sample(uv)
    etop,_=Surface(parts['B1-DRIVE-EAST-WALLS']).sample(uv)
    sat=np.maximum(w,e)
    structure=np.maximum(wtop,etop)
    local_center_list=np.array(SPEC['north_ramp_u_m'])
    side=np.argmin(abs(uv[:,0:1]-local_center_list),axis=1)
    lane_offset=abs(uv[:,0]-local_center_list[side])
    shaft_records=[]
    for i,row in enumerate(points):
        if boolean(roof[i]):
            meaning='soil above intact roof deck'
        elif uv[i,1]<-12.18 and boolean(sat[i]):
            meaning='covered courtyard driving lane without a soffit'
        elif uv[i,1]<-12.18:
            meaning='covered courtyard shoulder beside lane'
        elif uv[i,1]<12.16:
            meaning='building-side strip outside driving surface'
        else:
            meaning='north open cut shoulder outside driving surface'
        r={'row_after_b1_filter':i,'xy_v01':row[:2].tolist(),'uv162':uv[i].tolist(),
           'floor_m':float(row[2]),'read_public_top_m':float(soil_z[i]),'b1_roof_top_m':store(roof[i]),'l1_roof_top_m':store(l1[i]),
           'ramp_top_m':store(sat[i]),'retaining_wall_m':store(structure[i]),'halfwidth_offset_m':float(lane_offset[i]),
           'classification':meaning,'side':('WEST','EAST')[side[i]],
           'source':indexed['objects'][int(row[5])]['key'],'source_face':int(row[6])}
        shaft_records.append(r)
    labels=Counter(r['classification'] for r in shaft_records)
    affected=[r for r in shaft_records if r['classification']=='covered courtyard driving lane without a soffit']
    strata=read(RESULT)['low_levels'][0]
    components=read(ROOT/'工作/精修/分栋查地/000282.json')['fixtures']
    anchors=np.load(ROOT/'工作/精修/分栋查地/000282.npz')['anchors']
    fixtures=[]
    for hit in strata['occupied_probe']:
        xy=np.asarray(hit[:2])
        ref=int(np.argmin(np.linalg.norm(anchors[:,:2]-xy,axis=1)))
        world_xyz=np.r_[xy,hit[2]]
        home=local(world_xyz)
        zroof,_=room_roof.sample(home[:2])
        live,_=soil.sample(home[:2])
        assert abs(float(live[0])-hit[3])<.0001
        fixtures.append({'source_component_id':components[ref][0],'room':components[ref][1],
                         'floor_m':hit[2],'world_xy':list(hit[:2]),'uv':home[:2].tolist(),
                         'soil_top_m':float(live[0]),'intact_roof_top_m':store(zroof[0]),
                         'cover_above_deck_m':float(live[0]-zroof[0])})
    assert len(shaft_records)==295 and len(affected)==199 and len(fixtures)==6
    assert all(row['intact_roof_top_m'] is not None and row['cover_above_deck_m']>0 for row in fixtures)
    result={'passed':True,'capture_sha256':sha(INCIDENTS),'reopened_terrain_sha256':indexed['parent'],'building_sha256':note['162_mesh_sha256'],
            'method':'Actual saved UV roof, drive, wall and highest soil sampled from reopened per-tile mesh triangles. Independent left and right vehicle surfaces.',
            'counts':dict(labels),'actual_driving_lane_in_cleared_section':int((np.isfinite(sat)&(uv[:,1]>=-12.18)).sum()),
            'courtyard_original_unlined_soil_clearance_above_drive_m':[
                float(min(r['read_public_top_m']-r['ramp_top_m'] for r in affected)),
                float(max(r['read_public_top_m']-r['ramp_top_m'] for r in affected))],
            'roofed_facility_anchors':fixtures,'samples':shaft_records}
    write(ISSUE,result)
    return result, affected


def coordinates(uv,center,ramp):
    uv=np.asarray(uv,dtype=float)
    centre=np.c_[np.full(len(uv),center),uv[:,1]]
    drive,_=ramp.sample(centre)
    height=np.maximum(FLANGE_UNDERSIDE,drive+CENTER_CLEARANCE)
    across=np.clip((SEAT_HALF-abs(uv[:,0]-center))/(SEAT_HALF-LANE_HALF),0.,1.)
    return FLANGE_UNDERSIDE+(height-FLANGE_UNDERSIDE)*across


def kit(variant, center, parts, soil, affected):
    ramp=path(parts['B1-DRIVE-'+variant])
    v=np.linspace(*RANGE,36)
    u,vv=np.meshgrid(np.array([-SEAT_HALF,-DECK_HALF,-LANE_HALF,0.,LANE_HALF,DECK_HALF,SEAT_HALF])+center,v)
    uv=np.c_[u.ravel(),vv.ravel()]
    z=coordinates(uv,center,ramp)
    finish, _=soil.sample(uv)
    buried=uv[:,1]<UPPER_GUARD
    if not np.all(np.isfinite(finish[buried])):
        raise ValueError(('No retained soil over signed courtyard lane',variant))
    soil_depth=finish[buried]-z[buried]-THICKNESS
    if soil_depth.min()<.036:
        raise ValueError(('Planned soffit would interrupt the retained public courtyard',variant,float(soil_depth.min())))
    mesh=np.r_[np.c_[uv,z+THICKNESS],np.c_[uv,z]]
    rows,cols=u.shape
    count=rows*cols
    faces=[]
    for i in range(rows-1):
        for j in range(cols-1):
            a=i*cols+j
            q=[a,a+1,a+cols+1,a+cols]
            faces.append(q)
            faces.append([k+count for k in reversed(q)])
    rim=[*range(cols),*range(2*cols-1,count,cols),*range(count-2,count-cols-1,-1),*range(count-2*cols,0,-cols)]
    for a,b in zip(rim,rim[1:]+rim[:1]):
        faces.append([b,a,a+count,b+count])

    picked=[r for r in affected if r['side']==variant]
    ctl_uv=np.asarray([r['uv162'] for r in picked])
    cap_z=coordinates(ctl_uv,center,ramp)
    cap_probe=world(np.c_[ctl_uv,cap_z,[r['ramp_top_m'] for r in picked]])
    anchor_u, anchor_v=np.meshgrid(np.linspace(center-SEAT_HALF+.008,center+SEAT_HALF-.008,11),
                                   np.linspace(RANGE[0]+.012,UPPER_GUARD-.012,27))
    mask_guides=np.c_[anchor_u.ravel(),anchor_v.ravel()]
    guard_z,_=soil.sample(mask_guides)
    assert np.isfinite(guard_z).all()
    guard=world(np.c_[mask_guides,guard_z])
    area=(RANGE[1]-RANGE[0])*2*SEAT_HALF
    cover={'side':variant,'source_deck_void_width_m':2*DECK_HALF,'resulting_soffit_area_m2':area,
           'attached_existing_roof_margin_m':SEAT_HALF-DECK_HALF,'extent_uv_m':[center-SEAT_HALF,RANGE[0],center+SEAT_HALF,RANGE[1]],
           'minimum_public_cover_above_soffit_m':float(soil_depth.min()),'occupied_projection_checks':len(cap_probe),
           'minimum_drive_clearance_at_reported_gap_points_m':float(np.min(cap_z-np.array([r['ramp_top_m'] for r in picked])))}
    return (world(mesh),np.asarray(faces,dtype=np.int32),cap_probe,guard),cover


def main():
    note,parts,field,soil=source()
    evidence, ids=inspect(note,parts,field,soil)
    output={}
    entries=[]
    features=[]
    for direction,left_center in zip(('WEST','EAST'),SPEC['north_ramp_u_m']):
        bundle, details=kit(direction,left_center,parts,soil,ids)
        for suffix,arr in zip(('vertices','faces','cap_controls','public_controls'),bundle):
            output[direction.lower()+'_'+suffix]=arr
        entries.append(details)
        local_poly=box(*details['extent_uv_m'])
        def draw_world(x,y,z=None):
            pts=world(np.stack((x,y),axis=1))
            return pts[:,0],pts[:,1]
        features.append({'type':'Feature','geometry':mapping(transform(draw_world,local_poly)),
                         'properties':{'side':direction,'kind':'bounded inferred concealed soffit','preserve_ground_above':True}})
    np.savez_compressed(KIT,**output)
    write(LIVE,{'physics':'independent inferred vehicle soffits below preserved 161–162 courtyard',
                'source_capture_sha256':evidence['capture_sha256'],'reopened_terrain_sha256':field['parent'],
                'control_sha256':sha(KIT),'ground_audit_sha256':sha(ISSUE),'elements':entries,
                'rear_extent_v_m':RANGE,'nominal_centerline_clearance_m':CENTER_CLEARANCE,
                'advancing_to_north_open_mouth':False})
    write(HERE/'162保留庭面下盖板范围.geojson',{'type':'FeatureCollection','reference':'EPSG:32649 V01 world metre','features':features})
    print('162 roof check',evidence['counts'],evidence['courtyard_original_unlined_soil_clearance_above_drive_m'],entries,flush=True)


if __name__=='__main__':
    main()
