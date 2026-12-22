"""Build a small editable stone-railing and paving proposal in V01 coordinates."""

import gzip
import json
from math import ceil
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box, mapping

from shore_photo_fit import registered_lake, SOURCE


HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "M3-校园地图与环境试制"
MASSING = HERE.parent / "M2-全校园体量"
sys.path.insert(0, str(BASE))
from compose_terrain import Terrain, curve_parts, load, triangles, Output


SPAN = 1.60
BAYS = 4
LENGTH = SPAN * BAYS
SHOULDER = 1.60
END_BEDDING = .18
FRONT = .04
POST_LINE = .21
MEASUREMENTS = {"post_height_m": 1.16, "post_width_m": .223, "rail_coping_top_m": .875,
                "solid_dado_top_m": .555, "rail_post_module_m": SPAN, "paving_nominal_m": [.92, .48]}
ORIGINAL_PAVING_OFFSET = .019
SOLID_MATERIALS = {
    "bank": ("岸墙及基础", "#a49b87"), "under": ("铺面砂浆基底", "#a9a18e"),
    "stone": ("花岗岩石栏", "#d2c9b4"), "recess": ("浅雕线脚", "#b9ae99"),
    "pave0": ("浅灰石板", "#c8bca7"), "pave1": ("灰褐石板", "#bdb19b"),
    "pave2": ("中灰石板", "#c4b8a1"), "soil": ("局部地表过渡", "#a3af90"),
    "water": ("沿原湖面标高的岸边水面", "#6a99ac"),
}


def smoothstep(x):
    x = min(1., max(0., x))
    return x*x*(3.-2.*x)


class Shore:
    def __init__(self, terrain, original_walk, water, fit):
        lake = registered_lake()
        desired = Point(fit["shore_xy"])
        pts = list(lake.exterior.coords)
        edge = min((LineString([a, b]) for a, b in zip(pts, pts[1:]) if Point(a).distance(Point(b)) > LENGTH + .50),
                   key=lambda segment: segment.distance(desired))
        a, b = sorted(edge.coords, key=lambda xy: xy[1])
        a, b = np.array(a), np.array(b)
        along = (b-a) / np.linalg.norm(b-a)
        position = float(np.dot(np.asarray(desired.coords[0])-a, along))
        margin = END_BEDDING + .06
        start = np.clip(position - LENGTH*.5, margin, np.linalg.norm(b-a)-LENGTH-margin)
        self.origin = a + start * along
        self.along, self.land = along, np.array([along[1], -along[0]])
        if lake.covers(Point(self.xy(LENGTH/2, 1.))):
            raise ValueError("预选石栏的陆向轴落入水面")
        self.terrain, self.water = terrain, float(water)
        self.landward_water_edge = sh.transform(lake, lambda p: (p-self.origin) @ np.column_stack([self.along,self.land]))
        self.samples = np.linspace(-END_BEDDING-SHOULDER, LENGTH + END_BEDDING + SHOULDER, 63)
        self.widths = []
        self.land_z = []
        self.edge_z = []
        for u in self.samples:
            search = LineString([self.xy(u, FRONT), self.xy(u, 7.5)])
            cuts = list(curve_parts(search.intersection(original_walk)))
            if not cuts:
                raise ValueError(f"岸段与现有步道间没有明确接点 {u:.2f}")
            walk_edges = [self.uv(xy)[1] for piece in cuts for xy in piece.coords]
            v = min(max(walk_edges)-.34, min(walk_edges)+1.04)
            self.widths.append(v)
            self.land_z.append(terrain.z(self.xy(u,v)) + ORIGINAL_PAVING_OFFSET)
            self.edge_z.append(max(self.water + .150, terrain.z(self.xy(u, FRONT)) + .090))
        self.paving_domain = self.domain(-END_BEDDING, LENGTH + END_BEDDING)
        if self.paving_domain.intersection(self.landward_water_edge).area > .004:
            raise ValueError("铺面超出地理岸线")
        self.patch_domain = self.domain(-END_BEDDING-SHOULDER, LENGTH+END_BEDDING+SHOULDER).difference(self.landward_water_edge)

    def uv(self, xy):
        delta = np.asarray(xy)-self.origin
        return float(self.along @ delta), float(self.land @ delta)

    def xy(self, u, v):
        result = self.origin + self.along * u + self.land * v
        return float(result[0]), float(result[1])

    def width(self, u):
        return float(np.interp(u, self.samples, self.widths))

    def domain(self, start, end):
        us = [start, *[v for v in self.samples if start < v < end], end]
        return Polygon([(start, FRONT), (end, FRONT)] + [(u, self.width(u)) for u in reversed(us)])

    def deck_z(self, u, v):
        inside = float(np.interp(u, self.samples, self.edge_z))
        outside = float(np.interp(u, self.samples, self.land_z))
        across = min(1., max(0., (v-FRONT) / (self.width(u)-FRONT)))
        return inside + across * (outside-inside)

    def shoulder_z(self, u, v):
        actual = self.terrain.z(self.xy(u,v))
        if actual is None:
            raise ValueError("组合地表在试配范围内有缺口")
        past = max(-u-END_BEDDING, u-LENGTH-END_BEDDING, 0.)
        weight = smoothstep(1.-past/SHOULDER)
        # At the old pavers the outside ground meets the underside of the existing finish.
        return actual + weight*(self.deck_z(u,v) - .004 - actual)

    def world_polygon(self, geom):
        return sh.transform(geom, lambda p: p[:, 0, None]*self.along + p[:, 1, None]*self.land + self.origin)


def polygons(geometry):
    if geometry.is_empty:
        return
    if geometry.geom_type == "Polygon":
        yield sh.orient_polygons(geometry)
    else:
        for child in getattr(geometry, "geoms", []):
            yield from polygons(child)


def rounded(a, b, c, d, radius):
    return box(a+radius, b+radius, c-radius, d-radius).buffer(radius, quad_segs=5)


def chamfer_ring(u, v, width, depth, cut):
    a, b, c, d = u-width/2, v-depth/2, u+width/2, v+depth/2
    return [(a+cut, b), (c-cut, b), (c,b+cut), (c,d-cut), (c-cut,d), (a+cut,d), (a,d-cut), (a,b+cut)]


def surface_prism(output, domain, lower, upper, world, swap=False):
    """Create a slab, or an upright stone after exchanging depth and local elevation."""
    def point(p, height):
        # Upright geometry is represented in (along, elevation). The extrusion is across the rail.
        return world(p[0], height, p[1]) if swap else world(p[0], p[1], height)

    def add(face, opposite=False):
        # The along/land frame has negative determinant in projected coordinates.
        flip = (not swap) ^ opposite
        output.add(face[::-1] if flip else face, 0)

    for polygon in polygons(domain):
        for tri in triangles(polygon):
            add([point(p, upper(*p)) for p in tri])
            add([point(p, lower(*p)) for p in tri], opposite=True)
        for ring in [polygon.exterior, *polygon.interiors]:
            for a,b in zip(ring.coords, list(ring.coords)[1:]):
                lo_a, lo_b = point(a,lower(*a)), point(b,lower(*b))
                hi_a, hi_b = point(a,upper(*a)), point(b,upper(*b))
                add([lo_a,lo_b,hi_b]); add([lo_a,hi_b,hi_a])


def rail_opening(a, b):
    # Broad flat-topped openings with re-entrant shoulders leave the hanging stone blocks visible.
    profile=[(0.,.548),(1.,.548),(1.,.602),(.974,.602),(.974,.637),(.940,.651),
             (.940,.687),(.890,.710),(.875,.749),(.836,.765),(.818,.783),(.182,.783),
             (.163,.765),(.125,.750),(.110,.710),(.061,.687),(.061,.651),(.028,.637),
             (.028,.602),(0.,.602)]
    return Polygon([(a+(b-a)*u,w) for u,w in profile]).buffer(-.002).buffer(.002,quad_segs=4)


def carved_stone(output, panel, outer, inner, on_pad):
    """Tessellate both faces and the two stone recess steps as one body."""
    outside, inset = sh.union_all(outer), sh.union_all(inner)

    def q(point, local_depth):
        return on_pad(point[0], POST_LINE+local_depth, point[1])

    def rim(curve, low, high, reverse=False):
        for a,b in zip(curve.coords,list(curve.coords)[1:]):
            points=[q(a,low),q(b,low),q(b,high),q(a,high)]
            if reverse:
                points.reverse()
            output.add(points[:3],0); output.add([points[0],points[2],points[3]],0)

    surfaces=((panel.difference(outside),.071),(outside.difference(inset),.061),(inset,.053))
    for side in (-1.,1.):
        for region,depth in surfaces:
            for facet in triangles(region):
                points=[q(p,side*depth) for p in facet]
                output.add(points if side>0 else points[::-1],0)
        for values,d0,d1 in ((outer,.061,.071),(inner,.053,.061)):
            lo,hi=sorted((side*d0,side*d1))
            for piece in values:
                rim(sh.orient_polygons(piece).exterior,lo,hi,reverse=True)
    for polygon in polygons(panel):
        for edge in [polygon.exterior,*polygon.interiors]:
            rim(edge,-.071,.071)


def construct(root):
    scope = load(root / "岸线影像配准.json")
    terrain = load(BASE / "组合地表.json.gz")
    field = Terrain(terrain["vertices"], terrain["faces"], terrain["materials"])
    pilot = load(BASE / "环境样段.json")
    earlier_walk = next(o for o in pilot["objects"] if o["key"] == "walk")
    faces = np.asarray(earlier_walk["faces"])[:, :3]
    original_walk = sh.union_all(sh.polygons(np.asarray(earlier_walk["vertices"])[faces, :2]), grid_size=.00001)
    water_mode=next(row for row in load(MASSING / "全校园体量统计.json")["water_modes"] if row["name"]=="园东湖")
    water=water_mode["display_water_z_m"]
    shore = Shore(field, original_walk, water, scope["distinct_best"][0])
    meshes = []
    controls = []
    apertures = []

    def mesh_entry(key, role, name, color):
        rec = {"id": f"SYSU-SC/B3A-01/EASTBANK-R01/{key}", "role": role, "name": name,
               "material": SOLID_MATERIALS[color][0], "hex": SOLID_MATERIALS[color][1], "mesh": Output()}
        meshes.append(rec)
        return rec["mesh"]

    def located(u,v,z):
        return (*shore.xy(u,v), z)

    def on_pad(u,v,w):
        return located(u,v,shore.deck_z(u,v)+w)

    # Continue the existing horizontal lake plane across the old display-only inset at this site.
    fade = 3.10
    inner_water = shore.landward_water_edge.buffer(-water_mode["bank_band_width_m"])
    fringe = []
    for u in np.linspace(-END_BEDDING-fade,LENGTH+END_BEDDING+fade,113):
        old_line=inner_water.intersection(LineString([(u,.02),(u,-9.)]))
        old_v=old_line.bounds[3] if not old_line.is_empty else -6.65
        change=smoothstep(1.-max(-u-END_BEDDING,u-LENGTH-END_BEDDING,0.)/fade)
        fringe.append((u,max(-7.14,old_v-.04+change*(.004-old_v+.04))))
    wet_outline = Polygon(fringe+[(fringe[-1][0],-7.20),(fringe[0][0],-7.20)])
    wet_domain = wet_outline.intersection(shore.landward_water_edge)
    water_face = mesh_entry("water-connection","water_connection","石栏下方接续原水平湖面","water")
    for face in triangles(wet_domain):
        water_face.add([located(u,v,shore.water) for u,v in reversed(face)],0)

    # The bed contains a continuous floor under the stone paving. The small overlap at the base is intentional.
    bed = mesh_entry("bedding", "walk_underlay", "石板铺面连续承托层", "under")
    surface_prism(bed, shore.paving_domain, lambda u,v: -.115, lambda u,v: -.014, on_pad)
    foundation = mesh_entry("shore-cap", "shore_wall", "临水石砌收口与压顶", "bank")
    wall_shape = box(-END_BEDDING-.025, -.055, LENGTH+END_BEDDING+.025, .125)
    surface_prism(foundation, wall_shape, lambda u,v: shore.water-.126, lambda u,v: shore.deck_z(u, FRONT)+.022, located)
    wall_joints = mesh_entry("shore-joints", "shore_trim", "岸墙竖向拼缝", "recess")
    for distance in np.arange(.56,LENGTH,.56):
        groove = box(distance-.004,-.061,distance+.004,-.055)
        surface_prism(wall_joints, groove, lambda u,v: shore.water-.068, lambda u,v: shore.deck_z(u, FRONT)-.023, located)

    # Separate landing stones with staggered joints and a shallow bevel at the exposed perimeter.
    paving_count = 0
    paving_tests = []
    for row in range(ceil(max(shore.widths)/.48)):
        v0 = FRONT + row*.48
        start = -END_BEDDING-(.46 if row % 2 else 0.)
        for k,u0 in enumerate(np.arange(start, LENGTH+END_BEDDING, .92)):
            contour = shore.paving_domain.intersection(box(float(u0)+.003, v0+.003, float(u0)+.916, v0+.477))
            for polygon in polygons(contour):
                if polygon.area < .008:
                    continue
                stone = mesh_entry(f"paver-{paving_count+1:02}", "paving", f"错缝铺石 {paving_count+1:02}", f"pave{(row+2*k)%3}")
                # Thin inset joints separate neighbouring stones.
                upper = polygon.buffer(-.003, join_style=2)
                if upper.area < .004:
                    upper = polygon
                surface_prism(stone, upper, lambda u,v:-.064, lambda u,v:.002+(row%3-1)*.0008, on_pad)
                test=upper.centroid if upper.covers(upper.centroid) else upper.representative_point()
                paving_tests.append(list(on_pad(test.x,test.y,.002)))
                paving_count += 1

    def rock_prism(code, label, role, shape_uv, w0, w1, shade="stone"):
        q = mesh_entry(code, role, label, shade)
        surface_prism(q, Polygon(shape_uv), lambda u,v:w0, lambda u,v:w1, on_pad)
        return q

    for i in range(BAYS+1):
        u = SPAN*i
        plinth = chamfer_ring(u,POST_LINE,.275,.245,.018)
        rock_prism(f"pier-{i+1}-base", f"石柱 {i+1:02} · 倒棱柱脚", "post", plinth, -.011,.078)
        shaft = chamfer_ring(u,POST_LINE,.223,.206,.011)
        rock_prism(f"pier-{i+1}-shaft", f"石柱 {i+1:02} · 方形柱身", "post", shaft, .071,.896)
        for detail,(w,d,z0,z1) in enumerate([
                (.231,.207,.892,.916),(.199,.185,.912,.949),(.213,.199,.947,.979),
                (.216,.201,.975,1.141),(.231,.217,1.138,1.151),(.209,.195,1.149,MEASUREMENTS["post_height_m"])]):
            rock_prism(f"pier-{i+1}-cap-{detail+1}",f"石柱 {i+1:02} · 柱颈柱帽 {detail+1}","post",
                       chamfer_ring(u,POST_LINE,w,d,.018), z0,z1)
        controls.append({"id":f"post-{i+1}","u_m":u,"bottom_xyz":list(on_pad(u,POST_LINE,-.011)),
                         "expected_pad_xyz":list(on_pad(u,POST_LINE,0.002)),
                         "intended_top_xyz":list(on_pad(u,POST_LINE,MEASUREMENTS["post_height_m"]))})

    for i in range(BAYS):
        start,end = i*SPAN+.104,(i+1)*SPAN-.104
        middle=(start+end)*.5
        spans = [(start+.063,middle-.073),(middle+.073,end-.063)]
        panel = box(start,.042,end,.834).difference(sh.union_all([rail_opening(a,b) for a,b in spans]))
        stone = mesh_entry(f"panel-{i+1}","pierced_panel",f"双孔栏板 {i+1:02}","stone")
        cap = mesh_entry(f"coping-{i+1}","coping",f"厚顶板及滴水边 {i+1:02}","stone")
        for w0,w1,depth in ((.808,.832,.174),(.829,.863,.196),(.861,.875,.180)):
            surface_prism(cap,box(start-.010, w0, end+.010, w1),lambda u,w:POST_LINE-depth/2,
                          lambda u,w:POST_LINE+depth/2,on_pad,swap=True)
        dado = mesh_entry(f"panel-{i+1}-relief","panel_moulding",f"下沿石作线脚 {i+1:02}","stone")
        moulding_outer, moulding_inner = [], []
        for a,b in ((start+.077,middle-.023),(middle+.023,end-.077)):
            moulding_outer.append(rounded(a,.141,b,.501,.061))
            moulding_inner.append(rounded(a+.020,.161,b-.020,.481,.044))
        carved_stone(stone,panel,moulding_outer,moulding_inner,on_pad)
        for side in (-1.,1.):
            lo,hi=sorted([POST_LINE+side*.0705,POST_LINE+side*.076])
            for low in (.060,.080,.103):
                groove=box(start+.023,low,end-.023,low+.008)
                surface_prism(dado,groove,lambda u,w:lo,lambda u,w:hi,on_pad,swap=True)
        for a,b in spans:
            apertures.append({"id":f"{i+1}-{a:.3f}","open_ray_origin":list(on_pad((a+b)*.5,POST_LINE+.55,.665)),
                              "solid_ray_origin":list(on_pad((a+b)*.5,POST_LINE+.55,.386))})

    verge = mesh_entry("shoulders", "seam_terrain", "试配段两端地表过渡", "soil")
    for a,b in [(-END_BEDDING-SHOULDER,-END_BEDDING),(LENGTH+END_BEDDING,LENGTH+END_BEDDING+SHOULDER)]:
        us = np.linspace(a,b,20)
        for u0,u1 in zip(us,us[1:]):
            for f0,f1 in zip(np.linspace(0.,1.,19)[:-1],np.linspace(0.,1.,19)[1:]):
                quad=[]
                for u,f in [(u0,f0),(u1,f0),(u1,f1),(u0,f1)]:
                    v=FRONT+f*(shore.width(u)-FRONT)
                    quad.append((u,v))
                for face in triangles(Polygon(quad).difference(shore.landward_water_edge)):
                    verge.add([located(u,v,shore.shoulder_z(u,v)) for u,v in reversed(face)],0)

    increments=[]
    left, right = -END_BEDDING-SHOULDER, LENGTH+END_BEDDING+SHOULDER
    for u in np.linspace(left,right,54):
        for v in np.linspace(FRONT,shore.width(u),17):
            if shore.landward_water_edge.covers(Point(u,v)):
                continue
            new=shore.deck_z(u,v) if -END_BEDDING<=u<=LENGTH+END_BEDDING else shore.shoulder_z(u,v)
            increments.append(new-field.z(shore.xy(u,v)))
    fill_volume, cut_volume = 0.0, 0.0
    du=(right-left)/80.
    for u in np.arange(left+.5*du,right,du):
        dv=(shore.width(u)-FRONT)/22.
        for v in FRONT+(np.arange(22)+.5)*dv:
            if shore.landward_water_edge.covers(Point(u,v)):
                continue
            z=shore.deck_z(u,v) if -END_BEDDING<=u<=LENGTH+END_BEDDING else shore.shoulder_z(u,v)
            difference=z-field.z(shore.xy(u,v))
            fill_volume += max(0.,difference)*du*dv
            cut_volume += max(0.,-difference)*du*dv
    seam=[]
    for u in np.linspace(.05,LENGTH-.05,16):
        v=shore.width(u)-.012
        seam.append({"u_m":float(u), "new_walk_expected_xyz":list(on_pad(u,v,.002)),
                     "old_walk_expected_xyz":list(located(u,v+.029,field.z(shore.xy(u,v+.029))+ORIGINAL_PAVING_OFFSET))})
    for t in meshes:
        buffer=t.pop("mesh")
        t.update(vertices=buffer.vertices,faces=buffer.faces)
    output={"case":"B3A-01/EASTBANK-R01","lake_id":SOURCE,"vertical_status":"display_level_with_photographic_trial_fit",
            "water_display_z_m":water,"origin_xy":shore.origin.tolist(),"along_xy":shore.along.tolist(),"land_xy":shore.land.tolist(),
            "rail_spans":BAYS,"span_length_m":SPAN,"rail_length_m":LENGTH,"paving_stones":paving_count,
            "proposed_footing_raise_m":max(increments),"proposed_max_local_cut_m":max(0.,-min(increments)),
            "paved_area_m2":shore.paving_domain.area,
            "water_connection_area_m2":wet_domain.area,
            "estimated_display_fill_volume_m3":fill_volume,"estimated_display_cut_volume_m3":cut_volume,
            "crossfall_m_per_m":max((a-b)/(w-FRONT) for a,b,w in zip(shore.edge_z,shore.land_z,shore.widths)),
            "section_samples":[{"v_m":float(v),"old_ground_z_m":field.z(shore.xy(LENGTH/2,v)),
                                "new_deck_z_m":shore.deck_z(LENGTH/2,v)} for v in np.linspace(FRONT,shore.width(LENGTH/2),31)],
            "mesh_objects":meshes,"controls":controls,"aperture_tests":apertures,"seam_tests":seam,
            "patch_world":mapping(shore.world_polygon(shore.patch_domain)),"paving_world":mapping(shore.world_polygon(shore.paving_domain)),
            "water_world":mapping(shore.world_polygon(wet_domain)),
            "water_tests":[list(located(u,v,shore.water)) for u in (.8,2.4,4.,5.6) for v in (-.25,-1.2,-3.4,-6.28,-7.24)],
            "paving_tests":paving_tests,
            "camera_hint":scope["distinct_best"][0]}
    with gzip.open(root/"岸段几何.json.gz","wt",encoding="utf-8",compresslevel=5) as stream:
        json.dump(output,stream,ensure_ascii=False,separators=(",", ":"))
    small={k:v for k,v in output.items() if k not in {"mesh_objects","patch_world","paving_world","aperture_tests","seam_tests","water_world","water_tests","paving_tests"}}
    small["component_count"]=len(meshes)
    (root/"试配尺寸与剖面.json").write_text(json.dumps(small,ensure_ascii=False,indent=2)+"\n","utf-8")
    print(json.dumps({k:small[k] for k in ("rail_length_m","paving_stones","proposed_footing_raise_m","proposed_max_local_cut_m","crossfall_m_per_m","component_count")},ensure_ascii=False))


if __name__=="__main__":
    construct(HERE)
