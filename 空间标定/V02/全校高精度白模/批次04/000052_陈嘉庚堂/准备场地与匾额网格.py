"""Cut the existing display terrain around the building and prepare the photographed inscription."""
from pathlib import Path
from hashlib import file_digest
import gzip
import json
import math

import numpy as np
from matplotlib.tri import LinearTriInterpolator, Triangulation
from shapely import constrained_delaunay_triangles, get_parts
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from cjk_dimensions import (DIR, HALF_LENGTH, HALF_WIDTH, EXTERNAL_Y, EXTERNAL_Z, FIRST_STAIR_X,
                            WELL_Y, to_local)


def input_json(name):
    return json.loads((DIR/name).read_text(encoding='utf-8'))


def smooth(x):
    x=max(0.,min(1.,float(x)))
    return x*x*(3.-2.*x)


def add_profile(glyph):
    parts=[Polygon(chunk['exterior'],chunk['holes']).buffer(0) for band in glyph['records'] for chunk in band['polygons']]
    ink=unary_union(parts).intersection(box(.01,.01,.99,.99))
    stone=box(0,0,1,1).difference(ink)
    def tris(area):
        return [list(item.exterior.coords)[:3] for geom in get_parts(area)
                if geom.area>1e-8 for item in get_parts(constrained_delaunay_triangles(geom))]
    shallow=[{'coordinates':list(ring.coords),'is_hole':edge>0} for s in get_parts(ink)
             for edge,ring in enumerate((s.exterior,*s.interiors))]
    probes=[]
    for band in glyph['records']:
        pix=max((Polygon(g['exterior'],g['holes']) for g in band['polygons']),key=lambda p:p.area)
        q=pix.representative_point()
        probes.append({'glyph':band['glyph_label'],'uv':[q.x,q.y]})
    return {'surface_triangles':tris(stone),'groove_triangles':tris(ink),'groove_edges':shallow,
            'letters_probes':probes,'white_face_probes':[[.104,.49],[.826,.48],[.52,.90]],
            'source_id':glyph['evidence_record_id'],'reference_sha256':glyph['reference_sha256']}


def prepare_site(campus, terrain):
    raw=np.asarray(terrain['vertices'],dtype=float)
    local=np.array([(*to_local(*q[:2]),q[2]) for q in raw])
    index=np.asarray(terrain['faces'],dtype=int)
    tin=LinearTriInterpolator(Triangulation(local[:,0],local[:,1],triangles=index),local[:,2])
    domain=box(-20.,-15.,20.,15.)
    shell=box(-HALF_LENGTH,-HALF_WIDTH,HALF_LENGTH,HALF_WIDTH)
    wells=unary_union([box(-HALF_LENGTH-.73,y-.69,-HALF_LENGTH+.003,y+.69) for y in WELL_Y])
    removed=shell.union(wells)
    # The exterior paved edge is inferred from the photographed walk and the existing centreline.
    road_line=LineString([to_local(*xy) for xy in campus['nearby_roads'][0]['geometry_local']['coordinates']])
    road=road_line.buffer(1.29, cap_style='flat', join_style='round')
    path=box(-17.50,-7.55,-HALF_LENGTH+.001,7.43).intersection(domain).difference(road)
    target={c:z for c,z in zip(EXTERNAL_Y,EXTERNAL_Z,strict=True)}
    points,faces,tags=[],[],[]
    canonical={}
    works={'cut_m3':0.,'fill_m3':0.,'maximum_adjustment_m':0.}

    def delta(x,y,z):
        for lane,desired in target.items():
            side=smooth((1.32-abs(y-lane))/.62)
            run=smooth((1.43-abs(x-FIRST_STAIR_X))/.85)
            if side*run>0:
                return side*run*(desired-z)
        return 0.

    def bind(q,dz):
        h=q[2]+dz
        key=(round(q[0],8),round(q[1],8),round(h,8))
        if key not in canonical:
            canonical[key]=len(points)
            points.append([*q[:2],h])
        return canonical[key]

    def det(p,q):
        return p[0]*q[1]-p[1]*q[0]

    def height(q,source):
        a,b,c=source
        raw=det(b[:2]-a[:2],c[:2]-a[:2])
        x=det(b[:2]-q,c[:2]-q)/raw
        y=det(c[:2]-q,a[:2]-q)/raw
        return float(x*a[2]+y*b[2]+(1.-x-y)*c[2])

    for face in index:
        v=local[face]
        parcel=Polygon(v[:,:2]).intersection(domain).difference(removed)
        chunks=((parcel.intersection(road),'walk'),(parcel.intersection(path),'lining'),
                (parcel.difference(road.union(path)),'site'))
        for p,tag in chunks:
            for part in get_parts(p):
                if part.geom_type!='Polygon' or part.area<1e-8:
                    continue
                for t in get_parts(constrained_delaunay_triangles(part)):
                    if t.area<1e-8:
                        continue
                    xs=list(t.exterior.coords)[:3]
                    tri=[(x,y,height((x,y),v)) for x,y in xs]
                    shift=[delta(*q) for q in tri]
                    works['cut_m3']+=t.area*sum(max(-dz,0.) for dz in shift)/3.
                    works['fill_m3']+=t.area*sum(max(dz,0.) for dz in shift)/3.
                    works['maximum_adjustment_m']=max(works['maximum_adjustment_m'],max(abs(dz) for dz in shift))
                    f=[bind(q,s) for q,s in zip(tri,shift,strict=True)]
                    if (xs[1][0]-xs[0][0])*(xs[2][1]-xs[0][1]) < (xs[1][1]-xs[0][1])*(xs[2][0]-xs[0][0]):
                        f.reverse()
                    faces.append(f)
                    tags.append(tag)

    paths=[]
    for lane,z in target.items():
        cut=road_line.intersection(LineString([(-24.,lane),(-11.,lane)]))
        if cut.geom_type!='Point':
            raise ValueError('road connection must be one point')
        paths.append({'lane':lane,'from_road_x':cut.x,'first_stair_x':FIRST_STAIR_X,'foot_z':z})
    works['scope']='vertex quadrature of independent small display surface adjustment; building and basement geometric cutout are outside volume accounting'
    return {'vertices':points,'faces':faces,'materials':tags,'site_works':works,'route_approaches':paths,
            'reference_node_count':len(raw),'reference_face_count':len(index)}


def main():
    campus=input_json('campus_input.json')
    glyph=input_json('实拍匾字轮廓策划.json')
    src=DIR/'terrain_input.json.gz'
    with gzip.open(src,'rt',encoding='utf-8') as f:
        terrain=json.load(f)
    output={'terrain':prepare_site(campus,terrain),'plaque':add_profile(glyph)}
    reproducible=json.dumps(output,ensure_ascii=False,separators=(',',':')).encode('utf-8')
    (DIR/'场地与匾额网格输入.json.gz').write_bytes(gzip.compress(reproducible,compresslevel=6,mtime=0))
    print(json.dumps({'site_nodes':len(output['terrain']['vertices']),'site_triangles':len(output['terrain']['faces']),
                      'works':output['terrain']['site_works'],'plaque_cut_loops':len(output['plaque']['groove_edges'])},ensure_ascii=False))


if __name__=='__main__':
    main()
