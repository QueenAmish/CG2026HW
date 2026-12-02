"""Prepare independent owned terrain, triangulated floor plates and photographed lettering."""
from __future__ import annotations
import gzip
from collections import defaultdict
import json
import math
from pathlib import Path

from matplotlib.tri import LinearTriInterpolator,Triangulation
import numpy as np
from shapely import get_parts,constrained_delaunay_triangles,union_all
from shapely.geometry import LineString,Polygon,Point,box,shape
from shapely.geometry.polygon import orient
from shapely.strtree import STRtree
from shapely.ops import polygonize,transform

from hdq_dimensions import (DIR,STUDY,SEATS,L1,LEVELS,ROOFS,STAIRS,stair_bounds,LIFT,HALL,
                            SITE_Y,WALK_RAMP_Y,to_local,to_world)


def read(name):
    return json.loads((DIR/name).read_text(encoding='utf-8'))


def geometry_local(data):
    def mapping(x,y,z=None):
        return to_local(np.asarray(x),np.asarray(y))
    return transform(mapping,shape(data))


def triangles(geometry):
    for part in get_parts(geometry):
        if part.geom_type!='Polygon' or part.area<1e-8:
            continue
        for face in get_parts(constrained_delaunay_triangles(part)):
            if face.area>1.e-8:
                yield list(orient(face,sign=1.).exterior.coords)[:3]


def smooth_curve(x_list):
    p=[np.array(a) for a in x_list]
    out=[]
    for j,(a,b) in enumerate(zip(p,p[1:])):
        previous=p[max(0,j-1)]
        following=p[min(len(p)-1,j+2)]
        for i in range(3):
            t=i/3.
            out.append((.5*((2*a)+(-previous+b)*t+(2*previous-5*a+4*b-following)*t*t+
                                 (-previous+3*a-3*b+following)*t*t*t)).tolist())
    return out+[p[-1].tolist()]


def outline():
    q=STUDY['planning_drawing'];r=STUDY['related_475_registration'];t=math.radians(r['rotation_deg_after_y_flip'])
    m=np.array(((math.cos(t),-math.sin(t)),(math.sin(t),math.cos(t))))
    original=[]
    for p in q['upper_a6_px']:
        # Their source uses the same 2022 sheet crop convention as the sealed 475 figure.
        coords=(np.array(q['crop_origin_pt'])+np.array(p)/q['scale_px_per_pt']-np.array((431,413)))*7.
        xy=np.asarray(r['translation_xy_m'])+r['scale_m_per_crop_pixel']*(m@(coords*np.array((1,-1))))
        original.append(to_local(*xy))
    arcs=smooth_curve(original[4:9])
    new=Polygon([*original[:4],*arcs,*original[9:]])
    a2=geometry_local(STUDY['outlines']['a2'])
    base=union_all([new,a2]).buffer(0)
    if base.geom_type!='Polygon':
        raise ValueError('Engineering wings lost their common line')
    return orient(new,sign=1.),orient(a2,sign=1.),orient(base,sign=1.),arcs


def owned_site(base,source):
    raw=np.array([(*to_local(*q[:2]),q[2]) for q in source['vertices']],dtype=float)
    face_index=np.array(source['faces'],dtype=int)
    f=LinearTriInterpolator(Triangulation(raw[:,0],raw[:,1],triangles=face_index),raw[:,2])
    old_shell=geometry_local(STUDY['outlines']['saved_475_footprint'])
    own=geometry_local(STUDY['outlines']['478_ground_candidate_mask']).difference(base).difference(old_shell.buffer(.0015))
    old_border=geometry_local(STUDY['outlines']['prior_475_land']).boundary
    road=to_local(*STUDY['foot_access']['approach_road_center_xy_v01'])
    road_x=road[0]
    goal=16.11
    entry_u=float(base.boundary.intersection(LineString([(8.,SITE_Y),(16.,SITE_Y)])).x)
    outer=entry_u+3.24
    raw_datum=STUDY['foot_access']['reference_road_center_z_m']
    street_inputs=read('campus_input.json')['nearby_roads']
    street=LineString([to_local(*s) for s in street_inputs[0]['geometry_local']['coordinates']])
    roadway=street.buffer(1.68,cap_style='flat',join_style='round')
    walkway=box(entry_u,-11.0,road_x+1.0,-5.2).difference(roadway)

    def smooth(x):
        v=max(0.,min(1.,float(x)))
        return v*v*(3.-2.*v)

    def shift(x,y,z):
        station=(road_x-x)/(road_x-outer)
        target=raw_datum+(goal-raw_datum)*smooth(station)
        band=smooth((4.54-abs(y-SITE_Y))/2.59)
        if band==0.:
            return 0.
        seam=smooth(old_border.distance(Point(x,y))/1.78)
        return (target-z)*band*seam*smooth((x-entry_u+1.24)/1.2)*smooth((road_x+1.52-x)/1.85)

    native_geometry=[Polygon(raw[i,:2]) for i in face_index]
    fallback=STRtree(native_geometry)
    extent=own.intersection(union_all(native_geometry))
    active=box(entry_u-.70,-13.28,road_x+1.85,-2.23).intersection(extent)
    # Use a single noded graph. Coarse triangles and the paving boundaries both include every
    # crossing with the finer grid. A neighbor face never shares only part of an uncut edge.
    lines=[extent.boundary,roadway.boundary.intersection(extent),walkway.boundary.intersection(extent),active.boundary]
    lines.extend(q.boundary.intersection(extent) for q in native_geometry if q.intersects(extent))
    lines.extend(LineString([(x,-13.28),(x,-2.23)]).intersection(active) for x in np.arange(entry_u-.70,road_x+1.85,.333))
    lines.extend(LineString([(entry_u-.70,y),(road_x+1.85,y)]).intersection(active) for y in np.arange(-13.28,-2.23,.326))
    atoms=polygonize(union_all([q for q in lines if not q.is_empty]))

    def raw_height(x,y):
        z=f(x,y)
        if not np.ma.is_masked(z):
            return float(z)
        point=Point(x,y)
        nearby=sorted((native_geometry[n].distance(point),n) for n in fallback.query(point.buffer(.001)))
        if not nearby or nearby[0][0]>.0003:
            raise ValueError(f'Terrain vertex out of reference TIN {x} {y}')
        p,q,r=raw[face_index[nearby[0][1]]]
        w=np.linalg.solve(np.array(((p[0]-r[0],q[0]-r[0]),(p[1]-r[1],q[1]-r[1]))),[x-r[0],y-r[1]])
        return float(w[0]*p[2]+w[1]*q[2]+(1-w[0]-w[1])*r[2])

    def ground_by_rule(x,y):
        z=raw_height(x,y)
        return z+shift(x,y,z)

    lookup={}
    points,polys,tags=[],[],[]
    areas=[]
    info={'cut_m3':0.,'fill_m3':0.,'maximum_adjustment_m':0.}
    for item in atoms:
        test=item.representative_point()
        if item.area<1.e-9 or not extent.covers(test):
            continue
        tag='walk' if roadway.covers(test) else 'lining' if walkway.covers(test) else 'site'
        for triangle in triangles(item):
            face=[]
            deltas=[]
            for x,y in triangle:
                value=raw_height(x,y)
                adj=shift(x,y,value)
                deltas.append(adj)
                key=round(x,7),round(y,7)
                if key not in lookup:
                    lookup[key]=len(points)
                    points.append((x,y,value+adj))
                face.append(lookup[key])
            if len(set(face))!=3:
                continue
            area=Polygon(triangle).area
            polys.append(face)
            tags.append(tag)
            areas.append(area)
            info['cut_m3']+=area*sum(max(0.,-d) for d in deltas)/3.
            info['fill_m3']+=area*sum(max(0.,d) for d in deltas)/3.
            info['maximum_adjustment_m']=max(info['maximum_adjustment_m'],max(map(abs,deltas)))
    info['scope']='Area-weighted owned display surface adjustment, independently triangulated with no duplicated old surface.'
    values=np.asarray(points)
    norm=[]
    edges=defaultdict(list)
    inverted=0
    for i,inds in enumerate(polys):
        a,b,c=values[inds]
        n=np.cross(b-a,c-a)
        if n[2]<=0:inverted+=1
        norm.append(n/np.linalg.norm(n))
        for x,y in zip(inds,inds[1:]+inds[:1]):
            edges[tuple(sorted((x,y)))].append(i)
    internal=[]
    angles=[]
    for e,item in edges.items():
        a,b=values[list(e)]
        center=(a+b)*.5
        near=entry_u+.40<center[0]<road_x+.2 and abs(center[1]-SITE_Y)<4.36
        if not near:
            continue
        if len(item)==2:
            rad=math.acos(np.clip(float(np.dot(norm[item[0]],norm[item[1]])),-1.,1.))
            angles.append(math.degrees(rad))
        elif len(item)!=1 or extent.boundary.distance(Point(center[:2]))>.000019:
            internal.append({'point':center.tolist(),'incident_faces':len(item)})
    if inverted or internal:
        raise ValueError(f'Application-facing ground topology is not continuous: {inverted} inverted, {len(internal)} open/unmatched edges')
    topo={'grade_grid_xy_m':[.333,.326],'max_adjacent_facet_normal_angle_degrees':max(angles,default=0.),
          'adjacent_facet_angle_p95_degrees':float(np.percentile(angles,95)) if angles else None,
          'sampled_edges_in_apron':len(angles),'non_boundary_unmatched_edges_near_apron':len(internal),
          'clockwise_faces':inverted,'planar_face_area_sum_m2':sum(areas),'expected_xy_extent_area_m2':extent.area}
    route_layout={'entrance_wall_u':entry_u,'stair_toe_u':outer,'stair_foot_guess_Z_m':ground_by_rule(outer,SITE_Y),
         'stair_center_v':SITE_Y,'stair_source_road_u':road_x,'road_from_datum_Z':raw_datum,
         'ramp_center_v':WALK_RAMP_Y,'ramp_toe_u':24.46,'ramp_foot_guess_Z_m':ground_by_rule(24.46,WALK_RAMP_Y),
         'ramp_head_u':entry_u+2.07,'main_apron_level':goal}
    return {'vertices':points,'faces':polys,'materials':tags,'works':info,'entrance':route_layout,'topology':topo,
            'planar_overlap_with_475_m2':extent.intersection(geometry_local(STUDY['outlines']['prior_475_land'])).area}


def main():
    a6,a2,base,arc=outline()
    opts={}
    path=DIR/'terrain_input.json.gz'
    with gzip.open(path,'rt',encoding='utf-8') as f:
        terrain=json.load(f)
    opts['site']=owned_site(base,terrain)
    opts['shell']={'a6':list(a6.exterior.coords),'a2':list(a2.exterior.coords),'ground':list(base.exterior.coords),'rounded_samples':arc,
                   'xy_areas_m2':{'total':base.area,'A6':a6.area,'A2':a2.area}}
    holes=union_all([box(*stair_bounds(x)) for x in STAIRS.values()]+[box(*LIFT)])
    opts['floors']={'L1':list(triangles(base.difference(box(*HALL)))),
                    'higher':list(triangles(a6.difference(holes))),
                    'first_whole':list(triangles(base)),'A6_roof':list(triangles(a6)),'A2_roof':list(triangles(a2))}
    start=HALL[0]
    deck=[]
    rows=SEATS['seat_rows']
    for i,row in enumerate(rows):
        end=HALL[2] if i+1==len(rows) else (row['u_m']+rows[i+1]['u_m'])*.5
        clipped=base.intersection(box(start,HALL[1],end,HALL[3]))
        deck.append({'start_u':start,'end_u':end,'top_display_z_m':row['floor_z_m'],'faces':list(triangles(clipped))})
        start=end
    opts['hall_seating_support']=deck
    shapes=[]
    for reg in read('实拍题字矢量轮廓.json')['glyph_patches_uv']:
        tmp=[Polygon(s['outline'],s['holes']).buffer(0) for s in reg['outlines']]
        shapes.append({'letter':reg['letter'],'triangles':list(triangles(union_all(tmp))),
                          'edges':[list(r.coords) for g in tmp for p in get_parts(g) if p.geom_type=='Polygon' for r in (p.exterior,*p.interiors)],
                          'test_uv':list(max(tmp,key=lambda p:p.area).representative_point().coords[0])})
    opts['signage']=shapes
    out=DIR/'贺丹青堂可复现网格底稿.json.gz'
    out.write_bytes(gzip.compress(json.dumps(opts,separators=(',',':'),ensure_ascii=False).encode('utf-8'),compresslevel=6,mtime=0))
    print(json.dumps({'site_count':len(opts['site']['faces']),'works':opts['site']['works'],
        'terrain_topology':opts['site']['topology'],'shape_areas':opts['shell']['xy_areas_m2'],'approach':opts['site']['entrance']},ensure_ascii=False))


if __name__=='__main__':
    main()
