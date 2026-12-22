"""Trace the square and athletic surfaces on the integrated ground mesh."""

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box, shape

from fit_campus import feature, place_stones
from mesh_fields import (
    GRID, M2, ROOT, CampusTIN, Output, copy_area, load, polygons, put_gzip, shape2d, write, xy_content,
)


def axis_frame(polygon):
    corner=np.asarray(polygon.minimum_rotated_rectangle.exterior.coords)[:4]
    edges=np.roll(corner,-1,axis=0)-corner
    lengths=np.linalg.norm(edges,axis=1)
    i=int(np.argmax(lengths))
    along=edges[i]/lengths[i]
    across=np.array([-along[1],along[0]])
    lengths_m=lengths[i],lengths[(i+1)%4]
    return corner.mean(axis=0),along,across,lengths_m


def soccer_marks(geometry):
    origin,axis,side,(length,width)=axis_frame(geometry)
    basis=np.column_stack([axis,side])
    field=box(-length*.45,-width*.445,length*.45,width*.445)
    actual=sh.transform(field,lambda p:p @ basis.T+origin)
    if actual.intersection(geometry).area/actual.area<.985:
        return Polygon()
    mid=LineString([(0,-width*.445),(0,width*.445)])
    circle=Point(0,0).buffer(min(9.15,width*.144),quad_segs=28).boundary
    lines=[field.boundary,mid,circle]
    for side_sign in (-1.,1.):
        p=side_sign*length*.45
        tri=[(p,-width*.25),(p-side_sign*length*.145,-width*.25),
             (p-side_sign*length*.145,width*.25),(p,width*.25)]
        lines.append(LineString(tri))
    grown=sh.union_all([q.buffer(.043) for q in lines],grid_size=GRID)
    return shape2d(sh.transform(grown,lambda p:p @ basis.T+origin).intersection(geometry))


def loop_markings(region):
    # Use an inner and outer edge reading. Lane count awaits a separately traced reference.
    rings=[]
    for poly in polygons(region):
        for r in [poly.exterior,*poly.interiors]:
            rings.append(LineString(r.coords).buffer(.046))
    return shape2d(sh.union_all(rings,grid_size=GRID).intersection(region))


def run(root):
    g=load(M2/"校内空间数据.json")
    info=load(root/"全校园空间要素.json")
    index={r["id"]:r for r in info["open_spaces"]}
    stage=load(root/"全校园环境构件.json.gz")
    # Repeatability comes from reconstructing these layers from the fixed base fit.
    stage=[o for o in stage if o["role"]!="sport_line"]
    with np.load(root/"全校园连续地表.npz") as cache:
        tin=CampusTIN({"vertices":cache["vertices"],"faces":cache["faces"],"materials":info["surface_palette"]})
    sports=[{"name":"运动场 · 田径跑道低对比显示","hex":"#a78579"},
            {"name":"运动场 · 足球草面显示","hex":"#a3ad83"},
            {"name":"运动场 · 参考标线","hex":"#dedace"}]
    squares=[{"name":"广场 · 温灰铺板","hex":"#c9beab"},{"name":"广场 · 淡灰铺板","hex":"#cec6b5"},
             {"name":"广场 · 浅砂灰","hex":"#c5baa6"}]
    masks={o["osm_id"]:shape(o["geometry_local"]) for o in g["open_areas"]}
    save=[]
    for key,record in index.items():
        mode=record["kind"]
        sport=record["osm_tags"].get("sport")
        polygon=masks[key]
        if mode=="square":
            field=tin.surface(polygon)
            official_floor=xy_content(field,polygon,lambda code:code==1)
            early=next(o for o in stage if o["role"]=="legacy_pilot_square")
            ee=np.asarray(early["vertices"])[np.asarray(early["faces"])[:,:3],:2]
            existing=shape2d(sh.union_all(sh.polygons(ee),grid_size=GRID))
            paving=shape2d(official_floor.difference(existing))
            if paving.area>4:
                _,along,_,_=axis_frame(polygon)
                slab,count,_=place_stones(field,paving,along,1.06,[0,1,2],.003,.008)
                save.append(feature(f"CAMPUS/OPEN/{key}/tiles","亲新广场 · 既有试铺外围接续",
                                    "sport_line",[key,"SYSU-MAP", "M3-LEGACY-SQUARE"],slab,squares))
                record.update({"scene_treatment":"saved_first_section_plus_display_stone_finish",
                               "editable_finish_area_m2":paving.area,"added_stone_units":count})
            continue
        if mode!="track" and sport!="soccer":
            continue
        if mode=="track":
            # West-field track is a closed OSM envelope, while the eastern record has an inner ring.
            if key=="way/1100873670":
                inset=shape2d(polygon.buffer(-8.4,quad_segs=12))
                body=shape2d(polygon.difference(inset))
            else:
                body=polygon
            line=loop_markings(body)
            mat=0
            label="跑道轮廓"
        else:
            body=polygon
            line=soccer_marks(polygon)
            mat=1
            label="足球场显示边线"
        field=tin.surface(body)
        paved=xy_content(field,body,lambda code:code==5)
        if paved.area<body.area*.34:
            record["scene_treatment"]="verified_site_geometry_retained"
            continue
        # Preserve the site footprints and close the edge against the existing TIN datum.
        zone=Output()
        copy_area(zone,field,paved,mat,lambda xy,z:z+.004)
        mark=shape2d(line.intersection(paved))
        if mark.area>.01:
            copy_area(zone,field,mark,2,lambda xy,z:z+.007)
        save.append(feature(f"CAMPUS/OPEN/{key}",label+" · "+key.split("/")[-1],"sport_line",[key,"SYSU-SPORT"],zone,sports))
        record.update({"scene_treatment":"mapped_sports_surface_with_display_marking",
                       "edited_display_area_m2":paved.area,"estimated_marking_area_m2":mark.area})
    info["open_space_finish_objects"]=len(save)
    stage.extend(save)
    put_gzip(root/"全校园环境构件.json.gz",stage)
    write(root/"全校园空间要素.json",info)
    print("Open-space finishes",len(save),flush=True)


if __name__=="__main__":
    run(ROOT)
