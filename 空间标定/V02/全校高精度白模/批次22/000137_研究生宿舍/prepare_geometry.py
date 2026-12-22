"""Prepare 488 building profiles in metre coordinates for the Blender generator."""
from pathlib import Path
import gzip
import json

import numpy as np
import matplotlib.tri as tri
from shapely import constrained_delaunay_triangles
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parent
FIRST_FLOOR = 15.81
ENTRY = 27.15
LEVELS = [0., 3.4, 6.3, 9.2, 12.1, 15., 17.9, 20.8, 23.671, 26.6, 29.5, 32.4, 35.3]
BODY = [(-1.62, 4.89), (0., 4.89), (0., 0.), (25.2, 0.), (25.2, -.60),
        (31.20, -.60), (31.20, 3.40), (27.48, 3.40), (26.34, 6.60), (42.50, 6.60),
        (42.50, 18.10), (21.00, 18.10), (21.00, 14.84), (20.68, 14.84),
        (20.68, 11.50), (4.20, 11.50), (4.20, 12.10), (-1.62, 12.10)]
WEST_HOLE = (-1.47, 5.08, 2.70, 7.78)
MAIN_HOLE = (20.80, 11.59, 24.40, 14.20)
ELEVATORS = [(21.90, 6.80, 24.03, 8.85), (21.90, 9.25, 24.03, 11.28)]
ANNEX = (-1.70, 11.55, 4.44, 15.23)


def surface_mesh(geom):
    verts = []
    indices = {}
    faces = []
    for polygon in getattr(geom, 'geoms', (geom,)):
        if polygon.is_empty or polygon.geom_type != 'Polygon':
            continue
        for triangle in constrained_delaunay_triangles(polygon).geoms:
            face = []
            for raw in triangle.exterior.coords[:-1]:
                key = tuple(round(n, 5) for n in raw)
                if key not in indices:
                    indices[key] = len(verts)
                    verts.append(key)
                face.append(indices[key])
            if len(set(face)) == 3:
                a,b,c = [verts[i] for i in face]
                if (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]) < 0:
                    face.reverse()
                faces.append(face)
    return {'verts': verts, 'faces': faces}


def smooth(a, b, value):
    v = np.clip((value-a)/(b-a), 0., 1.)
    return v*v*(3.-2.*v)


def ground_surface(origin, east, north):
    with gzip.open(ROOT/'terrain_input.json.gz', 'rt', encoding='utf-8') as source:
        payload = json.load(source)
    v = np.array(payload['vertices'])
    orig = tri.Triangulation(v[:,0],v[:,1],np.array(payload['faces']))
    source_z = tri.LinearTriInterpolator(orig, v[:,2])
    # Rebuild only the courtyard and road approach bounded by the four campus paths.
    us = np.unique(np.r_[np.arange(-10., 52.01, .60), 52., ENTRY, ENTRY-2.1, ENTRY+2.1])
    vs = np.unique(np.r_[np.arange(-12., 24.01, .60), 24., -4.6, -3.3, -2.10, -.60, 12., 20.])
    grid_u,grid_v = np.meshgrid(us,vs)
    xs = origin[0]+grid_u*east[0]+grid_v*north[0]
    ys = origin[1]+grid_u*east[1]+grid_v*north[1]
    raw_ground = source_z(xs,ys)
    if np.any(np.ma.getmaskarray(raw_ground)):
        raise ValueError('Courtyard overlay extends outside supplied terrain')
    blend = (1.-smooth(2.10, 4.7, np.abs(grid_u-ENTRY))) * smooth(-7.8, -4.6, grid_v) * (1.-smooth(-.6, .6, grid_v))
    stable = np.asarray(raw_ground)
    selected = stable+(FIRST_FLOOR-.6-stable)*blend
    verts = np.column_stack((grid_u.ravel(),grid_v.ravel(),selected.ravel())).tolist()
    faces=[]
    width=len(us)
    for y in range(len(vs)-1):
        row=y*width
        for x in range(width-1):
            a=row+x
            faces.append((a,a+1,a+width+1))
            faces.append((a,a+width+1,a+width))
    delta = selected-stable
    projected_area = np.outer(np.diff(vs),np.diff(us))
    average_change = (delta[:-1,:-1]+delta[:-1,1:]+delta[1:,:-1]+delta[1:,1:])*.25
    fill = float(np.sum(np.maximum(0.,average_change)*projected_area))
    cut = float(np.sum(np.maximum(0.,-average_change)*projected_area))
    report = {'fill_m3':fill,'cut_m3':cut,'max_change_m':float(np.max(np.abs(delta))),
              'frozen_contact_min_m':float(stable.min()),'frozen_contact_max_m':float(stable.max()),
              'edge_change_max_m':float(max(np.max(np.abs(delta[:,0])),np.max(np.abs(delta[:,-1])),np.max(np.abs(delta[0,:])),np.max(np.abs(delta[-1,:]))))}
    return {'verts': verts, 'faces': faces, 'u': us.tolist(), 'v': vs.tolist(), 'z':selected.tolist()}, report


def main():
    site = json.loads((ROOT/'预审同坐标数据.json').read_text(encoding='utf-8'))
    axis = json.loads((ROOT/'预审骨架参数.json').read_text(encoding='utf-8'))
    origin = np.array(axis['axis_origin_v01_xy']); east = np.array(axis['axis_east_unit_xy']); north = np.array(axis['axis_north_unit_xy'])
    world = np.array(site['paper_outline_xy']); coords = (world-origin) @ np.stack((east,north)).T
    traced = Polygon(coords).simplify(.11,preserve_topology=True)
    body = Polygon(BODY)
    upper_outline = traced.union(body)
    ground_outline = upper_outline.union(box(*ANNEX))
    stair_and_lift = unary_union([box(*WEST_HOLE),box(*MAIN_HOLE),*[box(*r) for r in ELEVATORS]])
    print('check footprints',traced.area,body.area,upper_outline.area,ground_outline.area)
    site_vertices, report = ground_surface(origin,east,north)
    extra_footprint = box(*ANNEX).difference(upper_outline)
    data = {'origin':origin.tolist(),'east':east.tolist(),'north':north.tolist(),
            'first_floor_z':FIRST_FLOOR,'levels_relative':LEVELS,'entry_u':ENTRY,
            'body_ring':BODY,'outer_ring':[list(row) for row in upper_outline.exterior.coords],
            'annex_box':ANNEX,'stair_holes':{'east':MAIN_HOLE,'west':WEST_HOLE},'elevators':ELEVATORS,
            'slabs':{'ground':surface_mesh(ground_outline),
                     'second':surface_mesh(ground_outline.difference(stair_and_lift)),
                     'bedroom':surface_mesh(upper_outline.difference(stair_and_lift)),
                     'roof':surface_mesh(upper_outline.difference(stair_and_lift)),
                     'foundation':surface_mesh(body.union(box(*ANNEX))),
                     'annex':surface_mesh(extra_footprint)},
            'terrain':site_vertices,'site_metrics':report}
    (ROOT/'layout.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    (ROOT/'场地挖填与剖面.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
