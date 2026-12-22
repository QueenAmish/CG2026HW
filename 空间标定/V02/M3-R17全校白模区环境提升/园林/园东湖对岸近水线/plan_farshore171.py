"""Project the two actual eyes onto the signed far shore, then choose dry, road-free planting pockets."""

from pathlib import Path
import hashlib
import json
import math

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape

HERE=Path(__file__).resolve().parent
GARDEN=HERE.parent
ROOT=GARDEN.parent
DATA=HERE/'对岸实面与树脚.npz'
RECORD=HERE/'对岸实面与树脚.json'
PLAN=HERE/'园东湖对岸补植控制.json'
AUDIT=HERE/'园东湖对岸树脚与视线复验.json'
MAP=HERE/'园东湖对岸补植与开敞口.geojson'
ANCIENT=GARDEN/'园东湖岸树群/园东湖上木与岸边约束R3.geojson'
WATER=16.06047058


# The two west bays continue the tree line between the known courts and the lake. The north bays
# stop before the 301 terrace and keep breaks seen between the two largest groups.
POCKETS = (
    ('西岸南段林下',Polygon([(472.0,-105.3),(480.8,-105.8),(485.8,-97.2),(475.8,-96.4),(471.0,-99.0)]),7,13,2),
    ('西岸球场前间断林缘',Polygon([(471.1,-92.0),(480.6,-92.0),(484.5,-85.5),(474.2,-84.2),(470.1,-87.4)]),7,16,3),
    ('西北弯前侧冠',Polygon([(471.7,-82.1),(481.6,-82.3),(484.9,-77.4),(484.1,-71.5),(477.3,-68.2),(470.9,-73.)]),9,16,3),
    ('西北折岸湿边后土',Polygon([(478.1,-71.7),(492.2,-70.2),(505.3,-62.0),(502.1,-55.),(491.5,-56.5),(483.7,-59.1),(479.,-66.0)]),9,17,3),
    ('北岸西段疏密口',Polygon([(502.5,-68.1),(515.9,-65),(521.0,-61.6),(519.4,-53.4),(508.1,-54.1),(504.2,-58.5)]),9,18,3),
    ('北岸东段较密背林',Polygon([(526.9,-63.0),(538.4,-62.3),(548.4,-57.3),(547.2,-50.2),(537.6,-49.4),(529.1,-53.4)]),11,21,4),
)
OPEN=(
    ('球场视线口一',box(467.4,-96.1,486.5,-92.5)),
    ('原西岸疏窗',box(466.7,-84.0,486.1,-82.0)),
    ('北岸旧疏冠口',Polygon([(519.7,-64.4),(526.8,-63.6),(527.7,-54.7),(521.3,-52.7)])),
    ('301曲廊前原开敞草坡',box(548.7,-87.5,571.7,-51.0)),
)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path,payload):
    path.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def sha(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file,'sha256').hexdigest()


class Surface:
    def __init__(self,rows):
        raw=np.asarray(rows,dtype=float).reshape((-1,3,3))
        n=np.cross(raw[:,1]-raw[:,0],raw[:,2]-raw[:,0])[:,2]
        usable=np.abs(n)>1.e-8
        self.xyz=raw[usable]
        self.tris=sh.polygons(self.xyz[:,:,:2])
        self.tree=sh.STRtree(self.tris)
        arms=self.xyz[:,1:]-self.xyz[:,0:1]
        self.slope=np.linalg.solve(arms[:,:,:2],arms[:,:,2:3]).reshape(-1,2)

    def sample(self,xy):
        xy=np.asarray(xy,dtype=float).reshape(-1,2)
        site,face=self.tree.query(sh.points(xy),predicate='intersects')
        corners=self.xyz[face,0]
        z=corners[:,2]+np.einsum('ij,ij->i',xy[site]-corners[:,:2],self.slope[face])
        result=np.full(len(xy),-np.inf)
        np.maximum.at(result,site,z)
        return result

    def outline(self):
        return sh.union_all(self.tris,grid_size=.0003)


def finite(value):
    return float(value) if np.isfinite(value) else None


def project(camera,xyz):
    matrix=np.asarray(camera['projection'],dtype=float)
    delta=np.asarray(xyz)-matrix[:3,3]
    local=delta@matrix[:3,:3]
    d=-local[:,2]
    f=camera['lens']/36.
    return np.c_[.5+local[:,0]*f/d,.5-local[:,1]*f/d/(602./964.),d]


def readback():
    note=read(RECORD)
    assert sha(DATA)==note['extracted_sha256']
    table=np.load(DATA)
    pools={}
    for key,source in note['sources'].items():
        role=source['case']
        pools.setdefault(role,[]).append(table[key])
    regions={role:Surface(np.concatenate(pieces)) for role,pieces in pools.items()}
    stale=read(ANCIENT)
    guard=next(shape(row['geometry']) for row in stale['features'] if row['id']=='buildings')
    scope=box(*note['native_scope'])
    water=regions['water'].outline().intersection(scope)
    hard=sh.union_all([regions['hard'].outline(),regions['sports'].outline(),guard.intersection(scope)])
    open_regions=sh.union_all([p for key,p in OPEN])
    return note,regions,water,hard,open_regions


def classify_roots(note,soil,water):
    roots=[]
    xyz=np.array([r['point'] for r in note['actual_tree_points']])
    z=soil.sample(xyz[:,:2])
    coords=sh.points(xyz[:,:2])
    on_water=sh.intersects(water,coords)
    distance=sh.distance(water,coords)
    for i,record in enumerate(note['actual_tree_points']):
        if note['cameras']['E07']['eye'][1]-4.0>xyz[i,1]:continue
        if distance[i]>14.0:continue
        # Below-water soil can still be on land in XY. A camera's line of sight then crosses
        # the water plane before it reaches the stem base. Preserve and identify that geometry.
        cameras={}
        for lid,camera in note['cameras'].items():
            eye=np.array(camera['eye'])
            uv=project(camera,xyz[i:i+1])[0]
            if uv[2]<=0. or not (-.07<=uv[0]<=1.07):continue
            below=xyz[i,2]<WATER
            if below:
                t=(WATER-eye[2])/(xyz[i,2]-eye[2])
                cross=Point((eye+t*(xyz[i]-eye))[:2])
                occluded=0.<t<1. and water.covers(cross)
            else:
                occluded=False
            cameras[lid]={'screen_xy_fraction':uv[:2].tolist(),'lake_in_front_of_actual_stem_toe':bool(occluded)}
        if cameras:
            roots.append(dict(record,display_wetting_distance_m=float(distance[i]),xy_on_visible_water=bool(on_water[i]),
                              terrain_z_m=finite(z[i]),root_minus_visible_soil_m=finite(xyz[i,2]-z[i]),
                              root_z_vs_water_m=float(xyz[i,2]-WATER),cameras=cameras))
    return roots


def profile(note,soil,water,hard):
    results={}
    for key,camera in note['cameras'].items():
        mx=np.asarray(camera['projection'])
        eye=mx[:3,3]
        foot=[]
        for u in (.015,.075,.13,.19,.24,.32,.40,.46,.52,.58,.65,.72,.79,.85,.91,.97):
            d=-mx[:2,2]+(u-.5)*36./camera['lens']*mx[:2,0]
            line=LineString([eye[:2],eye[:2]+d*180.])
            w=water.intersection(line)
            segments=[w] if w.geom_type=='LineString' else list(w.geoms) if hasattr(w,'geoms') else []
            if not segments:continue
            tip=np.array(segments[0].coords[-1])
            march=d/np.linalg.norm(d)
            offset=np.array([.15,.38,.72,1.15,1.75,2.65,4.15])
            loc=tip+offset[:,None]*march
            elevation=soil.sample(loc)
            foot.append({'screen_x_fraction':u,'far_shore_xy':tip.tolist(),'landward_distances_m':offset.tolist(),
                         'actual_soil_top_z_m':[finite(a) for a in elevation],
                         'stone_or_road_xy':[bool(hard.covers(Point(q))) for q in loc]})
        results[key]={'estimated_azimuth_east_of_north_deg':math.degrees(math.atan2(-mx[0,2],-mx[1,2])),
                      'far_shore_profiles':foot}
    return results


def generate(note,areas,water,hard,open_regions):
    soil=areas['soil']
    existing=areas.get('existing_detail')
    by_tree=np.array([r['point'][:2] for r in note['actual_tree_points'] if r['form']!='shrub'])
    r3_shrubs=np.array([r['point'][:2] for r in note['actual_tree_points'] if r['form']=='shrub'])
    rng=np.random.default_rng(39171103)
    planted=[]
    digest_rows=[]
    for name,parcel,shrubs,herbs,trees in POCKETS:
        xmin,ymin,xmax,ymax=parcel.bounds
        boxset=rng.uniform([xmin,ymin],[xmax,ymax],(1650,2))
        seeds=boxset[sh.intersects_xy(parcel,boxset[:,0],boxset[:,1])]
        actual=soil.sample(seeds)
        details=existing.sample(seeds) if existing is not None else np.full(len(seeds),-np.inf)
        pts=sh.points(seeds)
        away_water=sh.distance(pts,water)
        away_hard=sh.distance(pts,hard)
        away_window=sh.distance(pts,open_regions)
        # The measured rear land is locally below water level behind the retaining edge,
        # but stays dry in XY. Use the existing above-water strip only for wet-foot herbs.
        supported=np.isfinite(actual)&(details<actual+.028)
        anchors=[]
        for category,limit in [('young_broadleaf',trees),('low_woody',shrubs),('understory',herbs)]:
            count=0
            styles=range(4) if category!='young_broadleaf' else range(3)
            for i in np.flatnonzero(supported):
                if count==limit:break
                xy=seeds[i]
                radius,height={'young_broadleaf':(rng.uniform(1.35,2.2),rng.uniform(3.6,6.2)),
                               'low_woody':(rng.uniform(.52,1.04),rng.uniform(.92,2.04)),
                               'understory':(rng.uniform(.23,.46),rng.uniform(.24,.73))}[category]
                setback=.46 if category=='understory' and actual[i]>WATER+.027 else 1.15 if category=='low_woody' else 1.67
                if away_water[i]<radius+setback or away_hard[i]<radius+.35 or away_window[i]<radius+.12:
                    continue
                display_level=actual[i]+height
                if display_level<WATER+(.09 if category=='understory' else .35 if category=='low_woody' else 2.25):
                    continue
                if category=='understory' and actual[i]<=WATER and away_water[i]<2.6:
                    continue
                close=np.min(np.linalg.norm(by_tree-xy,axis=1)) if len(by_tree) else np.inf
                if close<{'young_broadleaf':2.2,'low_woody':.61,'understory':.39}[category]:
                    continue
                if len(r3_shrubs) and np.min(np.linalg.norm(r3_shrubs-xy,axis=1))<(.40 if category=='understory' else radius*.74):
                    continue
                if any(np.linalg.norm(q['xy']-xy) < ((q['radius_m']+radius)*
                       (.72 if category==q['type'] else .43)) for q in anchors+planted):
                    continue
                ring=xy+np.array([[.13,0],[-.13,0],[0.,.13],[0.,-.13]])
                levels=soil.sample(ring)
                if not np.isfinite(levels).all() or np.ptp(levels)>.27:
                    continue
                row={'id':f'R171-EAST-LOW-{len(planted)+len(anchors)+1:03d}','group':name,'type':category,
                     'xy':xy,'ground_z_m':float(actual[i]),'height_m':float(height),'radius_m':float(radius),
                     'variant':int(rng.choice(styles)),'bearing':float(rng.uniform(-math.pi,math.pi)),
                     'compression':float(rng.uniform(.75,1.04)),
                     'water_projection_distance_m':float(away_water[i]),'hard_projection_distance_m':float(away_hard[i]),
                     'clear_gap_projection_distance_m':float(away_window[i]),'nearest_retained_trunk_m':float(close),
                     'dry_land_behind_water_level':bool(actual[i]<WATER),'highest_estimate_m':float(display_level)}
                anchors.append(row)
                count+=1
            print(name,category,count,'/',limit,flush=True)
        planted.extend(anchors)
        digest_rows+=anchors
    for row in digest_rows:
        row['xy']=row['xy'].tolist()
    return digest_rows


def main():
    note,areas,water,hard,open_regions=readback()
    measured=classify_roots(note,areas['soil'],water)
    views=profile(note,areas['soil'],water,hard)
    problem=[r for r in measured if r['xy_on_visible_water'] or any(x['lake_in_front_of_actual_stem_toe'] for x in r['cameras'].values())]
    evidence={'environment_sha256':note['native_environment_sha256'],'water_surface_m':WATER,
              'surveyed_near_shore_tree_points':len(measured),'in_live_water_xy':[r for r in measured if r['xy_on_visible_water']],
              'water_before_toe_or_xy_below_problem':problem,'tree_points_checked':measured,'camera_profiles':views,
              'inference_status':'A strip of low dry soil and clumps is inferred from the same East Lake images; exact species and individual poses are inferred. Ground and water are original.'}
    write(AUDIT,evidence)
    rows=generate(note,areas,water,hard,open_regions)
    from collections import Counter
    totals=dict(Counter(r['type'] for r in rows))
    if totals.get('young_broadleaf',0)<7 or totals.get('low_woody',0)<20:
        raise ValueError(('insufficient real dry support for the intended visible understory',totals))
    write(PLAN,{'capture_sha256':note['extracted_sha256'],'reference_environment_sha256':note['native_environment_sha256'],
                'audit_sha256':sha(AUDIT),'water_elevation_m':WATER,'total':len(rows),'kind_totals':totals,
                'areas_planted':'existing East Lake far shore only','points':rows})
    all_shapes=[(name,poly,'existing_break_preserved') for name,poly in OPEN]
    all_shapes.extend((name,poly,'photographic_planting_pocket') for name,poly,*rest in POCKETS)
    all_shapes.extend((r['id'],Point(*r['xy'],r['ground_z_m']),r['type']) for r in rows)
    write(MAP,{'type':'FeatureCollection','reference':'EPSG:32649 V01 metre / EGM2008 display z',
               'features':[{'type':'Feature','geometry':mapping(geom),'properties':{'key':name,'kind':role}}
                           for name,geom,role in all_shapes]})
    print('FAR SHORE',totals,'near tree roots',len(measured),'apparent physical occlusions',len(problem),
          'in actual water XY',sum(r['xy_on_visible_water'] for r in measured),flush=True)


if __name__=='__main__':
    main()
