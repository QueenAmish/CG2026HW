"""Fit the North Gate plaza and tie its documented plan to the saved campus surface."""

from functools import lru_cache
import gzip
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
from pyproj import Transformer
from scipy.interpolate import PchipInterpolator
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.ops import nearest_points, polygonize


ROOT = Path(__file__).resolve().parent
V02 = ROOT.parent
R05 = V02 / "M3-中轴景观道精修R05"
R06 = V02 / "M3-入口与场地精修R06"
INTEGRATION = V02 / "M3-全校园环境集成"
OSM = ROOT.parents[2] / "资料" / "南校园_OSM快照_2026-11-30.json.gz"
sys.path[:0] = [str(R05), str(INTEGRATION)]
from fit_axis import build_stones, highest, patches
from fit_campus import zip_compact
from mesh_fields import (CampusTIN, GRID, Output, Terrain, append_arrays, curve_parts, digest, load, polygons,
                         put_gzip, shape2d, write)
from polish_fields import add_buffer, area_m2, ease, prism, row


class Axes:
    def __init__(self, cfg):
        self.origin = np.asarray(cfg["photo_constrained_gate_center_xy_m"])
        a = np.asarray(cfg["across_east"], dtype=float)
        a /= np.linalg.norm(a)
        self.matrix = np.column_stack([a, [-a[1], a[0]]])

    def to_xy(self, u, v):
        return tuple(self.origin + self.matrix @ np.array([u, v]))

    def uv(self, point):
        return (np.asarray(point) - self.origin) @ self.matrix

    def local(self, geom):
        return sh.transform(geom, lambda x:(x-self.origin) @ self.matrix)

    def world(self, geom):
        return sh.transform(geom, lambda x:x @ self.matrix.T + self.origin)


def source_plan(cfg):
    data = load(OSM)["elements"]
    locations = {e["id"]:(e["lon"],e["lat"]) for e in data if e["type"]=="node"}
    elements = {f"way/{e['id']}":e for e in data if e["type"]=="way"}
    projection = Transformer.from_crs(4326,32649,always_xy=True)
    origin = np.array(projection.transform(113.2925,23.0996))

    def points(name):
        row = elements[name]
        ll = row.get("geometry")
        pair = [(p["lon"],p["lat"]) for p in ll] if ll else [locations[k] for k in row["nodes"]]
        return [(x-origin[0],y-origin[1]) for x,y in projection.itransform(pair)]

    plaza = Polygon(points(cfg["quadrilateral_source"]))
    walkway = LineString(points(cfg["campus_footpath"]))
    path_ids = [f"way/{n}" for n in range(999069196,999069210)
                if f"way/{n}" in elements and n!=999069204]
    walks = {p:LineString(points(p)) for p in path_ids}
    return plaza, walkway, walks


class Grade:
    def __init__(self, frozen, archived, native, axes, cfg):
        self.campus = frozen
        self.archived=archived
        self.native=native
        self.axes=axes
        self.gate_z=cfg["arch_footing_display_z_m"]
        self.trend = PchipInterpolator([636.,654.,673.,690.,705.,719.,740.],
                                      [2.59,2.63,2.86,3.19,3.38,3.46,3.44])

    @lru_cache(maxsize=180000)
    def old(self, xy):
        return highest(self.archived, xy, .025)[0]

    @lru_cache(maxsize=180000)
    def height(self, xy):
        old=self.old(xy)
        if old is not None:
            return old
        x,y=xy
        u,v=self.axes.uv(xy)
        fallback=float(self.trend(np.clip(y,636.,740.)))
        coarse,_=highest(self.native,xy)
        if coarse is not None:
            # Coarse source nodes inform the trend; the path and plaza are locally graded.
            fallback += float(ease((y-648.)/11.)*.57*np.clip(coarse-fallback,-.44,.44))
        if y<665.:
            target=nearest_points(Point(xy),self.campus)[1]
            h,_=highest(self.archived,target.coords[0],.23)
            if h is not None:
                local_offset=h-float(self.trend(target.y))
                fallback+=local_offset*float(ease(1.-Point(xy).distance(target)/21.))
        as_pad=float(ease(1.-max(0.,abs(u)-13.8)/3.)*ease(1.-max(0.,abs(v)-5.3)/8.))
        return (1.-as_pad)*fallback+as_pad*self.gate_z


def planting_cells(plaza, raw_walks, axes):
    # The frozen path network defines the planting reservations. Close only actual
    # bounded cells, without projecting strips across the main door approaches.
    paths=sh.union_all(list(raw_walks.values()),grid_size=.0001)
    by_network=[]
    for cell in polygonize(paths):
        if 42.<cell.area<590.:
            inside=shape2d(cell.buffer(-.92,join_style="round").intersection(plaza))
            if not inside.is_empty:
                by_network.append(inside)
    # Narrow islands immediately south of the arch are confirmed by the 2026 view.
    fallback=[axes.world(box(a,-25.4,b,-20.35).buffer(.30,join_style="round"))
              for a,b in ((-19.4,-10.1),(10.1,19.4))]
    used=[r.intersection(plaza.buffer(-1.8)) for r in fallback
          if not any(s.distance(r)<.55 for s in by_network)]
    return shape2d(sh.union_all([*by_network,*used],grid_size=GRID))


def boundary_stone(out, domain, g, palette, material, height=.14):
    for poly in polygons(domain.buffer(-.11)):
        border=poly.exterior
        full=border.length
        chunk_count=int(np.ceil(full/.78))
        for j in range(chunk_count):
            a,b=(border.interpolate(full*(j+t)/chunk_count) for t in (.012,.988))
            if a.distance(b)<.01:
                continue
            band=LineString([a,b]).buffer(.102,cap_style="flat").intersection(domain)
            prism(out,band,lambda q:g.height(tuple(q))+height,.23,material)


def main():
    cfg=load(ROOT/"北门参数.json")
    prevloc=load(R06/"交付位置.json")
    original=Path(prevloc["scene"])
    if digest(original)!=prevloc["scene_sha256"]:
        raise ValueError("R06 场景与归档指纹不同")
    axes=Axes(cfg)
    frozen=load(R05/"冻结空间索引.json")
    campus=shape(frozen["terrain_clip_local_xy"])
    old_pave=load(R05/"中轴精修装配数据.json.gz")
    old_environment=load(INTEGRATION/"全校园空间要素.json")
    important={cfg["campus_footpath"],"way/1554389150","way/300917758"}
    link_keep=sh.union_all([shape(c["shape"]) for r in old_environment["roads"]
                           if r["osm_id"] in important for c in r["changed_segments"]],grid_size=GRID)
    water=next(shape(e["geometry_local"]) for e in frozen["water"] if e["osm_id"]=="way/291549766")
    plaza,walker,raw=source_plan(cfg)
    corridor=walker.buffer(1.74,cap_style="flat",join_style="round").difference(link_keep)
    site=shape2d(plaza.union(corridor).difference(water.buffer(.58)))
    extra=shape2d(plaza.difference(campus))
    old=np.load(R06/"精修后连续地表.npz")
    palette=load(R06/"入口装配数据.json.gz")["palette"].copy()
    tin=CampusTIN(dict(vertices=old["vertices"],faces=old["faces"],materials=palette))
    old.close()
    raw_native=load(V02/"M2-全校园体量"/"校园场景数据.json.gz")["native"]
    ground=Terrain(raw_native["vertices"],np.column_stack((raw_native["faces"],np.zeros(len(raw_native["faces"]),int))),[])
    grade=Grade(campus,tin.surface(site.buffer(9)),ground,axes,cfg)
    plants=planting_cells(plaza,raw,axes)
    hard=shape2d(site.difference(plants))
    field=Output()
    mortar=add_buffer(palette,"文献支持 · R07 北门广场分缝","#b4afa4")
    grass=add_buffer(palette,"R07 · 广场绿岛","#87916f")
    curb=add_buffer(palette,"R07 · 花岗岩边石","#b3b2a4")
    kinds=[add_buffer(palette,f"R07 · 铺石 {i+1}", col) for i,col in enumerate(
        ("#c5c2b5","#c1bdaf","#c9c6bb","#bdbbad","#c7c6ba"))]
    for region,material in ((hard,mortar),(plants,grass)):
        for tri in patches(region,cfg["grid_m"]):
            field.add([(*q,grade.height(tuple(q))) for q in tri],material)

    support=Terrain(field.vertices,field.faces,palette)
    # Large-format stones are fitted independently to the same world mesh at all
    # five door bays. Smaller stone edges use the verified R05 fitter.
    design=SimpleNamespace(id="north_gate",label="北门广场",origin=axes.origin,basis=axes.matrix,
                           cfg={"flush_edge_width_m":.15,"stone_dimensions_m":cfg["paving_pitch_m"],"joint_m":.008},
                           core=hard,junctions=[],
                           sources=[(cfg["quadrilateral_source"],[]),(cfg["campus_footpath"],[])])
    paving, counts, controls, paving_area=build_stones(design,hard,support,palette,curb,kinds)
    paving.update({"id":"CAMPUS/R07/NORTH/PAVING","name":"北门广场 · 花岗岩铺面",
                   "role":"north_plaza_stone_units",
                   "source_ids":[cfg["quadrilateral_source"],cfg["campus_footpath"],"NORTH-FRONT-2026"]})
    edges=Output()
    boundary_stone(edges,plants,grade,palette,curb)
    curbs=row("CAMPUS/R07/NORTH/PLANTER-EDGE","北门广场 · 绿岛挡边","north_plaza_planter_edges",
              edges,palette,["OSM-PLAZA","NORTH-FRONT-2021"])
    v,f,remaining=tin.outside([site])
    for piece in (remaining,field):
        v,f=append_arrays(v,f,piece.vertices,piece.faces)
    v,f=zip_compact(v,f)
    np.savez_compressed(ROOT/"精修后连续地表.npz",vertices=v,faces=f)
    points=[]
    # The link line spans the original lakeside pavement, the boundary and the
    # beginning of the source plaza. Reopen this line independently in Blender.
    for s in np.linspace(.15,walker.length+13.,101):
        if s<=walker.length:
            xy=walker.interpolate(s).coords[0]
        else:
            offset=np.asarray(walker.coords[-1])-np.asarray(walker.coords[-2])
            offset/=np.linalg.norm(offset)
            xy=tuple(np.asarray(walker.coords[-1])+offset*(s-walker.length))
        points.append({"station_m":float(s),"xyz":[*xy,grade.height(xy)],"raw_native_m":highest(ground,xy)[0]})
    gate_points=[]
    for across in cfg["column_axes_m"]:
        for depth in cfg["front_and_rear_column_centers_m"]:
            xy=axes.to_xy(across,depth)
            if not hard.covers(Point(xy)):
                raise ValueError("石柱偏出广场实体铺面")
            gate_points.append([*xy,grade.height(xy)])
    count_support=sum(p["raw_native_m"] is not None for p in points)
    plan={"plaza_raw":mapping(plaza),"campus_connector":mapping(walker),"plaza_display":mapping(site),
          "planting":mapping(plants),"new_context_area_m2":extra.area,
          "modeled_area_m2":site.area,"stone_top_area_m2":paving_area,"stone_units":counts,
          "campus_connector_length_m":walker.length,"control_native_coverage_count":count_support,
          "walk_checks":points,"base_foot_checks":gate_points,
          "grade_status":"site_interpolation_and_display_continuation"}
    write(ROOT/"北门广场地形与铺装.json",plan)
    put_gzip(ROOT/"北门场地装配.json.gz",{"source_sha256":prevloc["scene_sha256"],
             "affected_tiles":[[0,2]],"palette":palette,"objects":[paving,curbs],"paving_checks":controls})
    print("R07 PLAZA",round(site.area,2),"outside",round(extra.area,2),counts,flush=True)


if __name__=="__main__":
    main()
