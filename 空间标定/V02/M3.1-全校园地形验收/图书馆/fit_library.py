"""Grade the west library forecourt and connect the saved steps to the campus walk."""

from pathlib import Path
import gzip
import json
import math
import sys

import numpy as np
from scipy.interpolate import PchipInterpolator
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
import triangle


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
R05 = V02 / "M3-中轴景观道精修R05"
R06 = V02 / "M3-入口与场地精修R06"
R07 = V02 / "M3-北门广场精修R07"
sys.path.insert(0, str(V02 / "M3-全校园环境集成"))
from mesh_fields import CampusTIN, GRID, Output, Terrain, compact, digest, expect_z, height_at, load, write

PART_ID = "SYSU-SC-DRAFT-PART-000288"
FEATURE_ID = "CAMPUS/R05/PAVING/east_lawn"
ORIGIN = np.array((164.917192, 44.170763))
ANGLE = np.deg2rad(-12.399337)
ROTATION = np.array([[np.cos(ANGLE), -np.sin(ANGLE)], [np.sin(ANGLE), np.cos(ANGLE)]])
W = 18.35
PATH_CUT = -66.0
PATH_END = -25.0
APRON_FOOT, FLOOR = 21.31, 25.65
CURB_LEVEL = 0.035
PARCEL_UV = Polygon([
    (-70, 10), (-43, 10), (-34, 8), (-32, -1.4), (-24, -5.25), (2.8, -5.25),
    (4.3, -2.0), (4.3, 31.9), (4.7, 36.3), (3.2, 40.7), (-1.0, 44.0),
    (-16, 44.0), (-32, 41.1), (-37, 29.4), (-44, 24), (-70, 21.0),
])
APRON_UV = box(-25, W-3.89, -15.72, W+3.89).union(box(-15.72, W-6.85, -12.49, W+6.85))
STEPS_UV = box(-12.502, W-6.25, -6.31, W+6.25).union(
    box(-6.322, W-5.64, -1.25, W+5.64)
).union(box(-1.25, W-6.07, 0, W+6.07))
NEAR_U = [-23, -20, -16, -14.7, -13.8, -12.49, -11.49, -9.8, -8.25, -7.75, -7.10,
          -6.31, -5.6, -3.3, -1.85, -1.25, -.65, .12]
NEAR_Z = [21.10, 21.18, 21.23, 21.23, 21.24, 21.27, 21.66, 22.40, 23.09, 23.29, 23.33,
          23.36, 23.62, 24.65, 25.28, 25.48, 25.49, 25.44]
FAR_U = [-30.0,-24.0,-19.2,-15.5,-12.0,-8.0,-4.0,-1.0,.35]
FAR_Z = [21.00,21.09,21.20,21.30,21.77,22.89,24.06,24.96,25.13]
CROSS_V = [-5.25, 1, 6, 11.50, 25.20, 31.5, 38, 44]
CROSS_Z = [21.805, 21.58, 21.36, APRON_FOOT-.018, APRON_FOOT-.018, 21.29, 21.29, 21.39]
EAST_V = [-5.25,-2.,31.9,36.3,40.7,44.0]
EAST_U = [2.8,4.3,4.3,4.7,3.2,-1.0]


def xy(coordinates):
    return np.asarray(coordinates) @ ROTATION.T + ORIGIN


def uv(coordinates):
    return (np.asarray(coordinates) - ORIGIN) @ ROTATION


def world(geometry):
    return sh.set_precision(sh.transform(geometry, xy), GRID)


def ease(value):
    value = float(np.clip(value, 0, 1))
    return value * value * (3 - 2 * value)


def uvz(u, v, z):
    return (*xy((u, v)).tolist(), float(z))


def top_surface(record):
    positions = np.asarray(record["vertices"], float)
    faces = np.asarray(record["faces"], int)
    r = positions[faces[:, :3]]
    z_cross = np.cross(r[:,1]-r[:,0], r[:,2]-r[:,0])[:,2]
    return Terrain(positions, faces[z_cross > 5e-8], record.get("materials", []))


def one_record(records, component):
    return next(r for r in records if r.get("component") == component and r.get("part") == "000288")


def grade_along_stairs(u):
    return float(np.interp(u, [-12.502,-12.49,-7.75,-6.31,-1.25,0],
                           [APRON_FOOT,APRON_FOOT,23.41,23.41,FLOOR,FLOOR]))


class LibraryGrade:
    def __init__(self, base, old_road, apron, space):
        self.base = base
        self.apron = apron
        self.domain = world(PARCEL_UV)
        self.boundary = self.domain.boundary
        self.near = PchipInterpolator(NEAR_U, NEAR_Z)
        self.far = PchipInterpolator(FAR_U, FAR_Z)
        self.cross = PchipInterpolator(CROSS_V,CROSS_Z)
        road = next(r for r in space["roads"] if r["osm_id"] == "way/301016501")
        self.cross_uv = sh.transform(shape(road["geometry_local"]), uv).buffer(.74, cap_style="flat")
        self.existing = sh.transform(shape(next(
            r for r in space["mass_outlines"] if r["part_id"] == PART_ID
        )["shape"]), uv).union(box(-.17,33.33,8.23,47.56))
        edge_line = LineString([xy((PATH_CUT, 11)), xy((PATH_CUT, 19))])
        overlaps = old_road.index.query(edge_line, predicate="intersects")
        slab_edges = sh.intersection(old_road.xy[overlaps], edge_line)
        edge_uv = uv(sh.get_coordinates(slab_edges))
        self.old_edges = np.array([edge_uv[:,1].min(), edge_uv[:,1].max()])
        self.old_cap = np.array([
            expect_z(base, xy((PATH_CUT, v))) for v in self.old_edges
        ])
        self.apron_end = expect_z(apron, xy((PATH_END+.0001, W)))
        self.walk_rise = PchipInterpolator(
            [PATH_CUT,-63,-58,-53,-46,-39,-32,PATH_END],
            [0.,.375,.69,.91,.955,.979,.997,1.],
        )
        samples = np.linspace(PATH_CUT, PATH_END, 109)
        walk_limits = [self.walk_edges(u) for u in samples]
        self.walk_uv = Polygon([
            *((u,l) for u,(l,r) in zip(samples,walk_limits,strict=True)),
            *((u,r) for u,(l,r) in reversed(list(zip(samples,walk_limits,strict=True)))),
        ])

    def walk_edges(self, u):
        aligned = np.array([W-2.47,W+2.47])
        widened = np.array([W-3.89,W+3.89])
        alignment = ease((u-PATH_CUT)/18.0)
        flare = ease((u+32.0)/7.0)
        return self.old_edges + alignment*(aligned-self.old_edges) + flare*(widened-aligned)

    def walk_top(self, u, v):
        l, r = self.walk_edges(u)
        fraction = np.clip((v-l)/(r-l), 0, 1)
        edges = self.old_cap + .0035
        begin = float(edges[0] + fraction * (edges[1]-edges[0]))
        level = self.walk_rise(float(np.clip(u,PATH_CUT,PATH_END)))
        return begin + level * (self.apron_end-begin)

    def placement(self, p, u, v, z):
        fade = ease(p.distance(self.boundary)/1.65)
        wings = ease((abs(v-W)-6.62)/9.4)
        near = self.near(float(np.clip(u, NEAR_U[0], NEAR_U[-1])))
        far = self.far(float(np.clip(u, FAR_U[0], FAR_U[-1])))
        crest = near + wings * (far-near)
        east = float(np.interp(v,EAST_V,EAST_U))
        east_taper = ease((east-u)/max(east-.25,1.8))
        grade_weight = fade * ease((u+28)/9) * ease((v+5.25)/10.25) * ease((44-v)/12.0) * east_taper
        surface = z + grade_weight * (crest-z)

        local = Point(u,v)
        if -21.0 < u < -8.0:
            distance = self.cross_uv.distance(local)
            if distance < 1.65:
                # The transverse walk follows a gentle grade along the foot of the lawns.
                target = self.cross(float(np.clip(v,CROSS_V[0],CROSS_V[-1])))
                weight = fade * ease((1.65-distance)/1.65)
                surface += weight * (target-surface)

        if APRON_UV.distance(local) < .63:
            sample = np.clip(u, -24.99999, -12.49001)
            top = expect_z(self.apron, xy((sample, W)))
            weight = (1.-ease(APRON_UV.distance(local)/.63)) * fade
            surface += weight * (top-.025-surface)

        if PATH_CUT-.05 <= u <= PATH_END+.05 and self.walk_uv.distance(local) < .87:
            blend = ease((.87-self.walk_uv.distance(local))/.87)
            if u < PATH_CUT:
                blend *= ease((u-PATH_CUT+.05)/.05)
            top = self.walk_top(u, v)
            field_gap = .025 if u >= PATH_END else .006 + .019 * ease((u-PATH_END+2)/2)
            if PATH_CUT <= u < PATH_CUT+.28:
                blend *= ease((u-PATH_CUT)/.28)
            surface += blend * fade * (top-field_gap-surface)

        step_distance = STEPS_UV.distance(local)
        if step_distance < .38:
            cap = grade_along_stairs(u)-.065
            surface -= ease((.38-step_distance)/.38) * max(0,surface-cap)
        return surface

    def code(self, p, original):
        u,v = uv((p.x,p.y))
        local = Point(u,v)
        if self.walk_uv.covers(local):
            return 144
        if APRON_UV.covers(local) or STEPS_UV.covers(local):
            return 11
        if self.cross_uv.covers(local):
            return 1
        if u < PATH_CUT or p.distance(self.boundary) < .48:
            return original
        if original == 144 and u >= PATH_CUT and 12 < v < 19:
            return 0
        if u >= -32 and -4.7 < v < 43 and original in {0, 1, 6, 11, 131, 133, 151}:
            return 0
        return original


def linework(grade):
    base, d = grade.base, grade.domain
    seam_facets = base.index.query(d.boundary, predicate="intersects")
    seam_segments = sh.intersection(base.xy[seam_facets], d.boundary, grid_size=GRID)
    domains = [grade.walk_uv, APRON_UV, STEPS_UV, grade.cross_uv, grade.existing]
    internal = [sh.segmentize(sh.intersection(world(p).boundary, d, grid_size=GRID),.40) for p in domains]
    new_edges = [d.boundary, *seam_segments, *internal]
    # Straight constraints follow the ledges and walkway join.
    for u, v0, v1 in [(PATH_CUT,11.5,19.1), (PATH_END,W-3.89,W+3.89),
                      (-7.75,W-6.25,W+6.25), (-6.31,W-6.25,W+6.25)]:
        new_edges.append(sh.segmentize(world(LineString([(u,v0),(u,v1)])),.40))
    return sh.union_all(new_edges, grid_size=GRID)


def make_patch(grade):
    edges = linework(grade)
    x_min,y_min,x_max,y_max = grade.domain.bounds
    vertices = []
    lookup = {}
    segments = set()

    def vindex(point):
        key = tuple(round(float(k),5) for k in point)
        if key not in lookup:
            lookup[key] = len(vertices)
            vertices.append(key)
        return lookup[key]

    for e in sh.get_parts(edges):
        if e.geom_type != "LineString":
            continue
        indices = [vindex(p) for p in e.coords]
        segments.update(tuple(sorted((a,b))) for a,b in zip(indices,indices[1:]) if a != b)
    for x in np.arange(x_min+.28,x_max,.47):
        for y in np.arange(y_min+.28,y_max,.47):
            p = Point(x,y)
            if grade.domain.covers(p) and p.distance(edges) > .12:
                vindex((x,y))
    result = triangle.triangulate({"vertices":vertices,"segments":sorted(segments)},"pQ")
    positions = np.asarray(result["vertices"])
    facets = np.asarray(result["triangles"])
    center = positions[facets].mean(1)
    facets = facets[sh.covers(grade.domain,sh.points(center))]
    source_z = np.array([expect_z(grade.base,p) for p in positions])
    target_z = np.array([grade.placement(Point(*p),*uv(p),z)
                         for p,z in zip(positions,source_z,strict=True)])
    # Preserve the precise source plane around the perimeter for the outside TIN clip.
    seam_vertices = sh.dwithin(sh.points(positions), grade.boundary, 1.4*GRID)
    target_z[seam_vertices] = source_z[seam_vertices]
    output = Output()
    for f in facets:
        middle = positions[f].mean(0)
        indices = grade.base.index.query(Point(middle),predicate="intersects")
        if not len(indices):
            indices = grade.base.index.query(Point(middle),predicate="dwithin",distance=10*GRID)
        original = int(grade.base.faces[min(indices),3])
        output.add([(*positions[k],target_z[k]) for k in f], grade.code(Point(middle),original))
    return output


def clip_before_cut(points):
    retained = []
    for a,b in zip(np.roll(points,1,axis=0),points,strict=True):
        if (a[0] < PATH_CUT) != (b[0] < PATH_CUT):
            retained.append(a+(b-a)*(PATH_CUT-a[0])/(b[0]-a[0]))
        if b[0] <= PATH_CUT:
            retained.append(b)
    return retained


def pave_connector(old_record, grade):
    positions = np.array(old_record["vertices"], float)
    local = np.column_stack([uv(positions[:,:2]), positions[:,2]])
    data = np.asarray(old_record["faces"], int)
    old_faces = local[data[:,:3]]
    target = Output()
    trim = ((old_faces[:,:,0].max(1)>PATH_CUT)&(old_faces[:,:,0].min(1)<0)&
            (old_faces[:,:,1].min(1)>12.4)&(old_faces[:,:,1].max(1)<19.1))
    for f, keep in zip(data,~trim,strict=True):
        if keep:
            target.add(positions[f[:3]],int(f[3]))
        else:
            clipped = clip_before_cut(local[f[:3]])
            if len(clipped) < 3:
                continue
            for j in range(1,len(clipped)-1):
                target.add([uvz(*p) for p in (clipped[0],clipped[j],clipped[j+1])],int(f[3]))

    materials = old_record["materials"].copy()
    # The photographed west approach is subdued warm brick with stone margins.
    colors = ["#b6a496","#b9a699","#b4a094","#b8a598","#bba89a"]
    mat0 = len(materials)
    materials.extend({"name":f"M3.1 图书馆西引道铺砖 {i}","hex":c} for i,c in enumerate(colors,1))
    edge = len(materials)
    materials.append({"name":"M3.1 图书馆西引道浅石边","hex":"#bdb8a8"})
    z_sites = [PATH_CUT, *np.arange(PATH_CUT+.31,PATH_END,.33), PATH_END]
    for j,(u0,u1) in enumerate(zip(z_sites,z_sites[1:])):
        for k in range(2):
            s = (-1,1)[k]
            a0,b0 = grade.walk_edges(u0)
            a1,b1 = grade.walk_edges(u1)
            inner0,outer0 = ((a0+.13,a0) if s < 0 else (b0-.13,b0))
            inner1,outer1 = ((a1+.13,a1) if s < 0 else (b1-.13,b1))
            loop = [(u0,outer0),(u1,outer1),(u1,inner1),(u0,inner0)]
            if s > 0:
                loop.reverse()
            points = [uvz(u,v,grade.walk_top(u,v)+CURB_LEVEL*ease((PATH_END-u)/2)*ease((u-PATH_CUT)/1.2))
                      for u,v in loop]
            target.add(points[:3],edge)
            target.add([points[0],points[2],points[3]],edge)
            outside = (u0,outer0),(u1,outer1)
            top = [uvz(u,v,grade.walk_top(u,v)+CURB_LEVEL*ease((PATH_END-u)/2)*ease((u-PATH_CUT)/1.2))
                   for u,v in outside]
            bottom = [uvz(u,v,grade.walk_top(u,v)-.05) for u,v in outside]
            side = [top[0],bottom[0],bottom[1],top[1]]
            if s > 0:
                side.reverse()
            target.add(side[:3],edge)
            target.add([side[0],side[2],side[3]],edge)
        pos = sorted({0,1,*[k/18 for k in range(1,18)]})
        for i,(s0,s1) in enumerate(zip(pos,pos[1:])):
            u = u0 + (.003 if j else 0)
            v = u1 - (.003 if u1 < PATH_END else 0)
            l0,r0 = grade.walk_edges(u) + [.131,-.131]
            l1,r1 = grade.walk_edges(v) + [.131,-.131]
            gaps = .002 if u1 < PATH_END else .001
            loop = [(u,l0+(r0-l0)*s0+gaps), (v,l1+(r1-l1)*s0+gaps),
                    (v,l1+(r1-l1)*s1-gaps), (u,l0+(r0-l0)*s1-gaps)]
            points = [uvz(t,w,grade.walk_top(t,w)) for t,w in loop]
            code = mat0 + (11*i+13*j+((i*j)%7)) % len(colors)
            target.add(points[:3],code)
            target.add([points[0],points[2],points[3]],code)
    action_area = world(box(PATH_CUT,12.4,0,19.1).union(grade.walk_uv))
    return dict(feature_id=FEATURE_ID, action="replace", domain=mapping(action_area),
                vertices=target.vertices, faces=target.faces,materials=materials,
                replaced_original_face_count=int(trim.sum()))


def ctrl(label, kind, u, v, z, feature=None):
    row = dict(label=label,kind=kind,xyz=uvz(u,v,z), tolerance_m=.03)
    if feature:
        row["surface"] = feature
    return row


def measure(grade, result, road, stair, old_checks):
    controls = []
    for label,u,v in [("南坡肩中段",-8,6),("北坡肩中段",-8,30.8),
                      ("南坡脚",-17.5,7.5),("北坡脚",-18.0,31.5),
                      ("南柱廊前高坡",-1.75,7.9),("北柱廊前高坡",-1.55,28.7),
                      ("近马丁堂过渡",-8,-4.8),("北端缓接",-5,42.8),
                      ("西外缝", -57.0,15.0)]:
        controls.append(ctrl(label,"terrain",u,v,expect_z(result,xy((u,v)))))
    for u,v,label in [(-65.07,13.95,"上游引道接缝"),(-52.04,18.15,"引道调整至西门轴"),
                      (-30.11,W+.115,"西门砖道"),(-25.27,W+.133,"引道接西门原铺面")]:
        controls.append(ctrl(label,"visible",u,v,expect_z(road,xy((u,v))), FEATURE_ID))
    for u,v,label in [(-24.7,W,"西门铺面外口"),(-17.3,W,"西门铺面"),(-13.15,W,"阶脚铺面")]:
        controls.append(ctrl(label,"visible",u,v,expect_z(grade.apron,xy((u,v))),"W-APPROACH"))
    for u,v,label in [(-12.34,W,"下跑第一踏面"),(-9.6,W,"下跑中段"),(-6.15,W,"上跑第一踏面"),
                      (-2.0,W,"上跑近顶"),(-1.39,W,"上跑末踏面")]:
        controls.append(ctrl(label,"visible",u,v,expect_z(stair,xy((u,v))),"W-STAIR"))
    for u,z,label in [(-7.01,23.41,"双跑间休息台"),(-.55,FLOOR,"顶平台")]:
        controls.append(ctrl(label,"visible",u,W,z,"W-LANDING"))
    superseded = [r for r in old_checks if r["district"]=="east_lawn"
                  and PATH_CUT < uv(r["xyz"][:2])[0] < 0 and 12.4 < uv(r["xyz"][:2])[1] < 19.1]
    return controls,superseded


def integrate(grade, newer):
    # Intersect the two meshes, then integrate their piecewise linear difference exactly.
    older=grade.base
    query_a, query_b = older.index.query(newer.xy,predicate="intersects")
    polygons = sh.intersection(newer.xy[query_a],older.xy[query_b])
    areas = sh.area(polygons)
    selected = areas > 1e-10
    polygons,query_a,query_b = polygons[selected],query_a[selected],query_b[selected]
    volumes = [0.,0.]
    zone_names=["外露草坡和路径边坡","铺面与阶梯底部","墙后与柱廊投影内"]
    zones={name:dict(area_m2=0.,cut_m3=0.,fill_m3=0.) for name in zone_names}
    nz = sh.points(uv(newer.tri[:,:,:2].mean(1)))
    under_hard = sh.covers(APRON_UV.union(STEPS_UV).union(grade.walk_uv).union(grade.cross_uv),nz)
    under_solid = sh.covers(grade.existing,nz)
    low,high=0.,0.
    highest_xy,lowest_xy=None,None
    for polygon,i,j in zip(polygons,query_a,query_b,strict=True):
        parts = sh.get_parts(polygon)
        for part in parts:
            if part.geom_type!="Polygon" or part.area<=1e-10:
                continue
            zone=zones[zone_names[2 if under_solid[i] else int(under_hard[i])]]
            zone["area_m2"]+=part.area
            qq=np.array(part.exterior.coords[:-1])
            dz=(newer.anchor[i,2] + (qq-newer.anchor[i,:2]) @ newer.gradient[i] -
                older.anchor[j,2] - (qq-older.anchor[j,:2]) @ older.gradient[j])
            i_low,i_high=int(dz.argmin()),int(dz.argmax())
            if low>dz[i_low]:
                low=float(dz[i_low])
                lowest_xy=qq[i_low].tolist()
            if high<dz[i_high]:
                high=float(dz[i_high])
                highest_xy=qq[i_high].tolist()
            shape_z=np.column_stack([qq,dz])
            for si,sign in enumerate([-1,1]):
                pp=shape_z*np.array([1,1,sign])
                clipped=[]
                for a,b in zip(np.roll(pp,1,axis=0),pp,strict=True):
                    if (a[2]>=0)!=(b[2]>=0):
                        clipped.append(a+(b-a)*a[2]/(a[2]-b[2]))
                    if b[2]>=0:
                        clipped.append(b)
                for k in range(1,len(clipped)-1):
                    a,b,c=clipped[0],clipped[k],clipped[k+1]
                    area=abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2
                    volume=area*(a[2]+b[2]+c[2])/3
                    volumes[si]+=volume
                    zone["fill_m3" if sign>0 else "cut_m3"]+=volume
    return dict(cut_m3=volumes[0],fill_m3=volumes[1],max_cut_m=-low,max_fill_m=high,
                max_cut_xy_m=lowest_xy,max_fill_xy_m=highest_xy,
                common_projected_area_m2=float(areas[selected].sum()), area_and_earthwork_by_use=zones)


def trace(grade,new,road,stairs):
    specs=[
        ("W",(-54,W),(0,W),"西门轴线"),
        ("S",(-27,6),(.5,6),"南侧坡肩纵剖"),
        ("N",(-27,30.8),(.5,30.8),"北侧坡肩纵剖"),
        ("X",(-4,-5.25),(-4,44.0),"上跑横剖"),
        ("F",(-14.5,-5.25),(-14.5,44.0),"坡脚与横向铺面横剖"),
    ]
    profiles={}
    for key,a,b,name in specs:
        distance=math.dist(a,b)
        points=np.linspace(a,b,int(math.ceil(distance/.14))+1)
        rows=[]
        for u,v in points:
            p=xy((u,v))
            old=height_at(grade.base,p)
            finished=height_at(new,p)
            walks= [h for layer in (road,grade.apron,stairs) if (h:=height_at(layer,p)) is not None]
            if -7.75 <= u <= -6.31 and abs(v-W) <= 6.25:
                walks.append(23.41)
            if -1.25 <= u <= 0 and abs(v-W) <= 6.07:
                walks.append(FLOOR)
            rows.append(dict(station_m=math.dist(a,(u,v)),uv_m=[u,v],
                             xy_m=p.tolist(),old_z_m=old,grade_z_m=finished,
                             visible_z_m=max(walks+[finished if finished is not None else old])))
        profiles[key]=dict(label=name, from_uv=a,to_uv=b,points=rows)
    return profiles


def report(grade, new, action, stair, controls):
    old, d=grade.base, grade.domain
    grades=np.linalg.norm(new.gradient,axis=1)
    centroids=new.tri[:,:,:2].mean(axis=1)
    visible=~sh.covers(grade.existing.buffer(.18), sh.points(uv(centroids)))
    current_uv=uv(centroids)
    shoulder=(new.faces[:,3]==0)&visible&(current_uv[:,0]>-19)&(current_uv[:,0]<-.19)
    old_grade=np.linalg.norm(old.gradient,axis=1)
    mid=old.tri[:,:,:2].mean(axis=1)
    shoulders=sh.covers(d,sh.points(mid))&~sh.covers(grade.existing.buffer(.18),sh.points(uv(mid)))
    m=uv(mid)
    shoulders&=(m[:,0]>-19)&(m[:,0]<-.19)&((m[:,1]<W-6.59)|(m[:,1]>W+6.59))
    bnd=new.vertices[sh.dwithin(sh.points(new.vertices[:,:2]),grade.boundary,1.4*GRID)]
    deltas=[abs(expect_z(old,v[:2])-v[2]) for v in bnd]
    area_sh=sh.area(new.xy[shoulder])
    metrics=integrate(grade,new)
    metrics.update(dict(area_m2=grade.domain.area,
        vertex_count=len(new.vertices),face_count=len(new.faces),
        mesh_projected_area_m2=float(sh.area(new.xy).sum()),
        seam_node_count=len(bnd),
        seam_max_z_disagreement_m=max(deltas),
        old_shoulder_area_share_above_50pct=float(np.sum(sh.area(old.xy[shoulders])*(
            old_grade[shoulders]>.50))/sh.area(old.xy[shoulders]).sum()),
        new_shoulder_area_share_above_50pct=float(np.sum(area_sh*(grades[shoulder]>.50))/area_sh.sum()),
        new_shoulder_area_m2=float(area_sh.sum()),
        new_shoulder_slope_max_pct=float(grades[shoulder][area_sh>1e-4].max()*100),
    ))
    profiles=trace(grade,new,action,stair)
    write(HERE/"图书馆挖填与断面.json", dict(method="old/new triangle overlap; split each plane difference at zero",
          domain=mapping(d), metrics=metrics, sections=profiles,controls=controls))
    return metrics


def assemble():
    baseline_path=R06/"精修后连续地表.npz"
    data=np.load(baseline_path)
    palette=load(R06/"入口装配数据.json.gz")["palette"]
    tin=CampusTIN(dict(vertices=data["vertices"],faces=data["faces"],materials=palette))
    base=tin.surface(world(PARCEL_UV).buffer(5))
    space=load(R05/"冻结空间索引.json")
    doc=load(R05/"中轴精修装配数据.json.gz")
    pavement=next(r for r in doc["new_objects"] if r["id"]==FEATURE_ID)
    support=load(R07/"R06场地保存网格.json.gz")["selected_supports"]
    apron=top_surface(one_record(support,"W-APPROACH"))
    stair=top_surface(one_record(support,"W-STAIR"))
    grade=LibraryGrade(base,top_surface(pavement),apron,space)
    terrain=make_patch(grade)
    new=Terrain(terrain.vertices,terrain.faces,palette)
    use,facets=compact(new.vertices,new.faces)
    new=Terrain(use,facets,palette)
    action=pave_connector(pavement,grade)
    paved=top_surface(action)
    controls,superseded=measure(grade,new,paved,stair,doc["reference_checks"])
    stats=report(grade,new,paved,stair,controls)
    active=sorted(set(f[3] for f in new.faces))
    translated={original:k for k,original in enumerate(active)}
    materials=[palette[m] for m in active]
    faces=np.column_stack((new.faces[:,:3],[translated[f[3]] for f in new.faces])).tolist()
    payload=dict(part_id=PART_ID,display_revision="M3.1-WEST-LIBRARY",domain=mapping(grade.domain),
                 baseline_sha256=digest(baseline_path),vertices=new.vertices.tolist(),faces=faces,palette=materials,
                 controls=controls,statistics=stats,environment_actions=[action],site_actions=[],
                 superseded_r05_reference_checks=superseded,source_ids=["W26A","W26B","W22",
                    "R06-SAVED-SITE","R06-TIN","R05-PAVING","FROZEN-PLAN"])
    with (HERE/"图书馆补片.json.gz").open("wb") as file:
        buffer=json.dumps(payload,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode("utf-8")
        file.write(gzip.compress(buffer,compresslevel=6,mtime=0))
    print(json.dumps(stats,ensure_ascii=False,indent=2))


if __name__=="__main__":
    assemble()
