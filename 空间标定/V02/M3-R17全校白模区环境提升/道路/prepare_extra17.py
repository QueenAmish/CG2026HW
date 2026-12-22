"""Prepare L06, N01 and East Lake geometry against locked R09 world triangles."""

from collections import Counter, defaultdict
from itertools import pairwise
import json

import numpy as np
import shapely as sh
from shapely import intersection, polygons as vector_polygons, union_all
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.ops import nearest_points, substring

from 制作道路补件 import CampusTIN, GRID, Output, flat_z, frame, polygons, prism_faces, triangles
from 预审道路网 import ASSEMBLY, AXIS, FROZEN, HERE, R09, TIN, V02, display_layers
from survey import MeshProbe, TiledTin, digest, read, write_gzip


ROOT = HERE.parent
PACKAGE = HERE / "R17道路片区补件.json.gz"
DISTRICTS = ROOT / "预审" / "问题像素与地面控制.json"
BASE_TRACE = HERE / "N01原台基与地表射线.json"
R16 = V02 / "M3-R16北湖西岸岭南学院连续景观"
R16_MESH_PROOF = R16 / "道路" / "plan_r16.py"
OLD_PARK = R09 / "R09保存版复核.json"
OLD_SLOTS = HERE / "R09地表原始槽位.json.gz"
WZ_TOE = np.array([100.86351886272914, 463.70936144726244, 7.077145531881896])
WZ_AXIS = np.array([115.72536383830943, 460.36379032466846, 7.942351429662002])
WZ_EDGE = np.array([[-.124,-4.48], [2.0,-4.62], [5.4,-4.41], [9.1,-3.7], [11.75,-2.85],
                    [14.6,-1.32], [14.6,1.31], [11.75,2.35], [9.15,3.28], [5.45,4.08],
                    [2.0,4.40], [-.124,4.46]])
MAT_WALK = "全校 · 步行与场地"
MAT_SOD = "全校 · R05 · 湖前草坡"
MAT_WZ = "全校 · R05 · 伍沾德堂前场石面"
MAT_EAST_GRADE = "全校 · 建筑场地间 · 干侧地形过渡"
MAT_EAST_STONE = "全校 · 岸墙及基础"


def smooth01(value):
    t = min(1., max(0., value))
    return t*t*(3-2*t)


def bounded(line, start, end):
    return substring(line, line.project(Point(start)), line.project(Point(end)))


def tiny_clip(field, domain, codes=None):
    parts = []
    for i in field.index.query(domain, predicate="intersects"):
        if codes is not None and field.faces[i, 3] not in codes:
            continue
        surface = intersection(field.xy[i], domain, grid_size=GRID)
        parts.extend(poly for poly in polygons(surface) if poly.area > 8e-7)
    return union_all(parts, grid_size=GRID).buffer(0) if parts else Polygon()


def projected_site(part, key):
    record = ROOT / "工作" / "场地与脚点" / f"{part}.npz"
    with np.load(record) as data:
        a = data[str(key)].copy()
    v = a.reshape((-1, 3))
    index = np.arange(len(v)).reshape(-1, 3)
    return {"vertices": v, "faces": np.column_stack([index, np.zeros(len(index), dtype=int)])}


def surface_checks(mesh, clipped_faces, terrain, purpose, stride=32):
    # Omit only micron-scale coordinate clipping slivers from the ray control sample.
    tris = mesh[clipped_faces[:, :3], :2]
    u,v = tris[:, 1]-tris[:, 0],tris[:, 2]-tris[:, 0]
    areas = .5 * abs(u[:,0]*v[:,1]-u[:,1]*v[:,0])
    use = np.flatnonzero(areas > 2.0e-4)
    sampled = use[::max(1, len(use)//stride)]
    output = []
    for j in sampled:
        xy = tris[j].mean(axis=0)
        support = flat_z(terrain, xy)[0]
        top_z = float(mesh[clipped_faces[j,:3],2].mean())
        output.append({"xy": xy.tolist(), "old_tin_z_m": support, "target_z_m": top_z, "purpose": purpose})
    return output


def split_boundary_touches(vertices,faces):
    """Keep two cap shells that meet at one projected corner separately manifold."""
    incidence = defaultdict(list)
    top_edges = defaultdict(list)
    original = faces[:,:3].copy()
    for face_index, row in enumerate(original):
        triangle = row.tolist()
        for v in triangle:
            incidence[v].append(face_index)
        for edge in pairwise(triangle+[triangle[0]]):
            top_edges[tuple(sorted(edge))].append(face_index)
    boundary_degree = Counter(v for edge, uses in top_edges.items() if len(uses)==1 for v in edge)
    data = vertices.tolist()
    for vertex, count in boundary_degree.items():
        if count<=2:
            continue
        incident = set(incidence[vertex]); chains=[]
        while incident:
            todo=[incident.pop()]; group=[]
            while todo:
                i=todo.pop();group.append(i)
                for other in original[i]:
                    if other==vertex:
                        continue
                    for neighbour in top_edges[tuple(sorted((vertex,int(other))))]:
                        if neighbour in incident:
                            todo.append(neighbour);incident.remove(neighbour)
            chains.append(group)
        for group in chains[1:]:
            changed = faces[group,:3].copy()
            changed[changed==vertex] = len(data)
            faces[group,:3] = changed
            data.append(data[vertex])
    return np.asarray(data)


def overlay(name, key, zone, field, height, material, basis, role="hard", stride=40, cells=None):
    pieces = Output()
    cell_index=sh.STRtree(cells) if cells else None
    for i in field.index.query(zone, predicate="intersects"):
        clip = intersection(field.xy[i], zone, grid_size=GRID)
        original = int(field.faces[i,3])
        divisions=[clip] if cell_index is None else [intersection(clip,cells[k],grid_size=GRID)
                    for k in cell_index.query(clip,predicate="intersects")]
        for patch in divisions:
            for triangle in triangles(patch):
                pieces.add([(*xy, height(xy, field.z(xy, i))) for xy in triangle], original)
    if len(pieces.faces) < 2:
        return None
    vertices = np.asarray(pieces.vertices)
    original = np.asarray(pieces.faces, dtype=int)
    _, cleaned = np.unique(np.sort(original[:,:3],axis=1),axis=0,return_index=True)
    original = original[np.sort(cleaned)]
    vertices = split_boundary_touches(vertices,original)
    lower = np.asarray([[x, y, flat_z(field, (x, y))[0]-.064] for x,y,_ in vertices])
    tops = original[:,:3].tolist()
    faces = prism_faces(tops, len(vertices))
    original_codes = [int(code) for code in original[:,3]]*2
    # Caps and their bottoms keep the actual face source. Vertical closing faces carry no terrain class.
    original_codes.extend([-1]*(len(faces)-len(original_codes)))
    edges = Counter(tuple(sorted(pair)) for f in faces for pair in pairwise(f+[f[0]]))
    if any(v!=2 for v in edges.values()):
        raise ValueError(f"道路补片有异常边 {name}: {dict(Counter(edges.values()))}")
    u = vertices[original[:,1],:2]-vertices[original[:,0],:2]
    v = vertices[original[:,2],:2]-vertices[original[:,0],:2]
    areas = .5 * abs(u[:,0]*v[:,1]-u[:,1]*v[:,0])
    slices = vertices[original[:,:3]].mean(axis=1)
    grade = np.asarray([flat_z(field, xy[:2])[0] for xy in slices])
    union = union_all(vector_polygons(vertices[original[:,:3],:2]), grid_size=GRID)
    return {"component_id": key, "name": name, "material": material, "role": role, "basis": basis,
            "vertices": np.concatenate([vertices,lower]).tolist(), "faces": faces, "source_face_codes": original_codes,
            "geometry": mapping(union), "support_area_m2": union.area, "domain_m2": zone.area,
            "maximum_raise_m": float(np.max(slices[:,2]-grade)), "display_fill_m3": float(areas@(slices[:,2]-grade)),
            "surface_controls": surface_checks(vertices, original, field, role, stride)}


def l06(tin, ways, axis):
    raw = ways["way/301016541"]
    line = bounded(raw, (77.6,109), (130.,99.5))
    limit = bounded(raw, (77.6,109), (104.45,104.1))
    old_axis = shape(axis["districts"]["total"])
    field = tin.surface(line.buffer(5.0))
    crossing = limit.buffer(.925, cap_style="flat", join_style="round")
    hard = crossing.difference(old_axis.buffer(-.003)).buffer(0)
    soft = crossing.buffer(.78, cap_style="flat").difference(crossing.buffer(.023)).difference(old_axis.buffer(.045))
    soft = tiny_clip(field, soft, {1,144})
    meshes = [overlay("数学楼南横道 · 西引贯通及交口", "CAMPUS/R17/EXTRA/L06/WALK", hard, field,
                      lambda p,z:z+.009, MAT_WALK, ["way/301016541", "L06-GOOGLE", "L06-R09", "R05-AXIS"]),
              overlay("数学楼南横道 · 旧三角外侧草肩收口", "CAMPUS/R17/EXTRA/L06/VERGE", soft, field,
                      lambda p,z:z+.006, MAT_SOD, ["L06-R09", "L06-GOOGLE"], "soft")]
    stations = np.linspace(raw.project(Point(limit.coords[0]))+.24, raw.project(Point(line.coords[-1]))-.03, 190)
    route = [{"station": float(s), "xy": [float(x) for x in xy + t*normal], "offset_m": t}
             for s in stations for xy, normal in [frame(raw, s)] for t in (-.60, 0., .60)]
    return [item for item in meshes if item], route


def n01(tin, axis):
    a, b = WZ_TOE[:2], WZ_AXIS[:2]
    forward = (b-a)/np.linalg.norm(b-a)
    normal = forward[::-1]*[-1.,1.]
    shape_xy = a + WZ_EDGE[:,:1]*forward + WZ_EDGE[:,1:]*normal
    apron_plan = Polygon(shape_xy)
    field = tin.surface(apron_plan.buffer(3.2))
    protected_axis = shape(axis["districts"]["total"])
    # Start at the visible front edge of the original first step. Preserve the actual R05 axis flagstones.
    apron = apron_plan.difference(protected_axis.buffer(-.006)).buffer(0)
    shoulders = apron_plan.buffer(1.62, join_style="round").difference(apron_plan).difference(protected_axis.buffer(.028))
    local = np.array([[-.12,-8.1],[15.1,-8.1],[15.1,8.1],[-.12,8.1]])
    shoulders = shoulders.intersection(Polygon(a+local[:,:1]*forward+local[:,1:]*normal))

    def core_height(point, original):
        u,v = (np.asarray(point)-a) @ np.column_stack([forward,normal])
        base = WZ_TOE[2] + (WZ_AXIS[2]-WZ_TOE[2])*max(0.,u)/np.linalg.norm(b-a)
        desired = base-.018*float(v)*smooth01(u/3.)
        taper = 1.-smooth01((u-11.5)/2.63)
        return original+.007 + max(0., desired-original-.007)*taper

    def soft_height(point, original):
        nearest, _ = nearest_points(apron_plan.exterior, Point(point))
        near = tuple(nearest.coords[0]); d = float(nearest.distance(Point(point)))
        native = flat_z(field, near)[0]
        matched = core_height(near,native)
        return original+.007+max(0.,matched-original-.007)*(1.-smooth01(d/1.62))

    mats = [overlay("伍沾德堂东入口 · 铺装与阶脚实体承托", "CAMPUS/R17/EXTRA/N01/FORECOURT", apron, field,
                    core_height, MAT_WZ, ["N01-R09", "N01-R16-JT-E-PLAZA", "N01-JT26", "000011:entry-east-steps"],
                    stride=78),
            overlay("伍沾德堂东入口 · 两翼草坡同坡收口", "CAMPUS/R17/EXTRA/N01/VERGE", shoulders, field,
                    soft_height, MAT_SOD, ["N01-R09", "N01-R16-JT-E-PLAZA", "N01-ORT"], "soft", 62)]
    probes = [{"station": float(s), "xy": (a+s*forward+t*normal).tolist(), "offset_m": t}
              for s in np.linspace(.006,np.linalg.norm(b-a),118) for t in (-.42,0.,.42)]
    toe = [{"xy": (a-.101*forward+t*normal).tolist(), "target_z_m": WZ_TOE[2]}
           for t in (-3.65,-2.1,-.42,0.,.42,2.1,3.65)]
    return [item for item in mats if item], probes, toe


def n01_bearing(tin):
    sources = read(BASE_TRACE)
    measured = np.asarray(sources["east_face_xy_m"])
    face_tangent = measured[-1]-measured[0]
    face_tangent /= np.linalg.norm(face_tangent)
    outward=face_tangent[::-1]*[1.,-1.]
    foot_z=float(sources["bottom_vertex_z_m"])
    a,b=[measured[0]+face_tangent*(y-measured[0,1])/face_tangent[1] for y in (470.92,480.22)]
    length=float(np.linalg.norm(b-a))
    plan=Polygon([a-.145*outward,b-.145*outward,b+2.20*outward,a+2.20*outward])
    field=tin.surface(plan.buffer(.4))

    def accepting_ground(xy,z):
        dxy=np.asarray(xy)-a
        v,u=float(dxy@outward),float(dxy@face_tangent)
        sides=1.-smooth01((v-.08)/2.1)
        ends=smooth01(u/.93)*smooth01((length-u)/.93)
        return z+.007+max(0.,foot_z+.016-z-.007)*sides*ends

    across = [-.145,-.047,.08,.31,.70,1.13,1.65,2.20]
    along = sorted({0.,.46,.93,length-.93,length-.46,length,
                    *np.linspace(1.23,length-1.23,15).tolist()})
    cells = [Polygon([a+u*face_tangent+v*outward for u,v in ((u0,v0),(u1,v0),(u1,v1),(u0,v1))])
             for u0,u1 in pairwise(along) for v0,v1 in pairwise(across)]
    solid=overlay("伍沾德堂东墙北端 · 台基下原草坡支承", "CAMPUS/R17/EXTRA/N01/EAST-FOOTING", plan,
                  field, accepting_ground,MAT_SOD,["N01-PIXEL-TRACE", "R09-000011:base-east-bearing", "N01-R16"],
                  "soft",32,cells)
    contacts=[{"xy":(a+s*face_tangent-.06*outward).tolist(),"target_z_m":foot_z+.016,"bearing_bottom_z_m":foot_z}
              for s in np.linspace(1.2,length-1.2,19)]
    return solid, contacts


def lake_wet_polygon(tin, banks):
    local = tin.surface(box(468., -130.,620.,-54.))
    old = local.xy[local.faces[:,3]==3]
    reference = [MeshProbe(piece["vertices"],piece["faces"]).geometry for piece in banks]
    union = union_all(np.concatenate([old,*reference]), grid_size=.00005).buffer(.00010).buffer(-.00010)
    # Tiny inherited seams are represented in the original independent layer readback.
    main = max(polygons(union.buffer(0)), key=lambda x: x.area)
    return main.simplify(.00045, preserve_topology=True), local


def shore(tin, water_objects):
    wet, field = lake_wet_polygon(tin,water_objects)
    r03_owned = box(545.65,-110.25,623.,-53.)
    r03_keepout = r03_owned.buffer(.95, join_style="round")
    suitable = box(473.,-126.,585.,-61.).difference(r03_keepout)
    softened = wet.buffer(-2.20, quad_segs=11).buffer(2.055, quad_segs=11)
    allowed = wet.buffer(-.012, quad_segs=12)
    bounded_new = softened.union(wet.buffer(-.64)).intersection(allowed)
    land_overlap = wet.difference(bounded_new).intersection(suitable).buffer(0)
    shore_zone = land_overlap.union(land_overlap.buffer(.44).difference(wet).intersection(suitable)).buffer(0)
    lake_z = 16.060470581054688

    def shore_top(point, native):
        q = Point(point)
        scale = smooth01(q.distance(r03_keepout)/1.2)
        wet_line = float(bounded_new.boundary.distance(q))
        edge = lake_z+.007+min(wet_line,.82)*.024*scale
        return max(native+.007,edge)

    land = overlay("园东湖西与南岸 · 实体缓岸收圆", "CAMPUS/R17/EXTRA/E03-E04/SOFT-BANK", shore_zone, field,
                   shore_top, MAT_EAST_GRADE, ["E03-ORTHO", "E03-AIR-2014", "R09-TIN", "R03-PROTECTED"], "bank", 85)

    # The orthophoto resolves a pale linear retained crest only on this north-west reach.
    bounds = wet.boundary.intersection(box(488.0,-78.8,524.05,-66.0))
    bank_line = max((part for part in sh.get_parts(bounds) if part.geom_type=="LineString"),key=lambda q:q.length)
    sections = []
    for p in sh.get_parts(bank_line.segmentize(.55)):
        coords = list(p.coords)
        sections.extend(LineString([a,b]) for a,b in pairwise(coords) if Point(a).distance(Point(b))>.04)
    new_top = [line.buffer(.135, cap_style="flat", join_style="round") for line in sections]
    cap_plan = union_all(new_top,grid_size=GRID).intersection(suitable).buffer(0)
    # Put the narrow crest over the actual wet/dry break, with the backing extending down into support.
    crest = overlay("园东湖北西岸 · 航拍可见低铺边", "CAMPUS/R17/EXTRA/E03/NORTH-EDGE", cap_plan, field,
                    lambda p,z:max(z+.02,lake_z+.095), MAT_EAST_STONE,
                    ["E03-ORTHO", "E03-AIR-2014"], "bank_stone", 38)
    controls = []
    for loop in [LineString(p.exterior.coords) for p in polygons(bounded_new) if p.area>1.]:
        for s in np.arange(.82,loop.length-.4,4.6):
            q,n=frame(loop,s)
            if suitable.boundary.distance(Point(q))<.48 or not suitable.covers(Point(q)):
                continue
            if bounded_new.covers(Point(q+.065*n)):
                n=-n
            wet_point,dry_point=Point(q-.16*n),Point(q+.065*n)
            if not bounded_new.covers(wet_point) or not shore_zone.covers(dry_point):
                continue
            controls.append({"wet_xy":list(wet_point.coords[0]),"dry_xy":list(dry_point.coords[0])})
    if len(controls)<12:
        raise ValueError("园东湖用于检验的干湿成对控制不足")
    detail = {"existing_wet_area_m2": wet.area, "old_boundary_length_m": wet.boundary.length,
              "candidate_bank_over_original_water_m2": land_overlap.area, "section_plan": mapping(land_overlap),
              "held_R03_domain": mapping(r03_keepout), "max_plan_waterline_narrowing_m": .64,
              "pale_edge_reference_length_m": bank_line.length,
              "elevations_and_edge_dimensions": "inferred", "water_display_level_m": lake_z,
              "wet_dry_controls":controls}
    return [item for item in [land,crest] if item], detail


def junction_audit(screen, ways, earth):
    clips = [("library_axis", (98.,109.), 78.),("north_lakes", (114.,458.), 127.),
             ("east_lake_hill", (544.,-91.), 126.)]
    configs = []
    for group, anchor, max_distance in clips:
        nodes = [row for row in screen["shared_osm_node_junctions"] if not row["special_structure"]
                 and Point(row["xy"]).distance(Point(anchor)) <= max_distance]
        nodes.sort(key=lambda row:Point(row["xy"]).distance(Point(anchor)))
        for row in nodes[:12]:
            q = np.asarray(row["xy"])
            probes = []
            for key in row["routes"]:
                g = ways[key]
                if g.geom_type!="LineString" or g.length<=1.:
                    continue
                s = g.project(Point(q))
                for sign in (-1,1):
                    for delta in (1.1,3.1,5.1):
                        u = s+delta*sign
                        if .03 < u < g.length-.03:
                            a,n = frame(g,u)
                            probes.extend([a + w*n for w in (-.52,0.,.52)])
            if probes:
                configs.append({"group":group,"center_xy_m":q.tolist(),"ways":row["routes"],"points":np.asarray(probes)})
    if len(configs)<24:
        raise ValueError(f"分区路口独立筛查不足 24 处 {len(configs)}")
    all_pts=np.concatenate([c["points"] for c in configs])
    out=earth.sample(all_pts,full=True)
    docs=[]; offset=0
    hard_codes={i for i,label in enumerate(read(ASSEMBLY)["palette"]) if any(k in label["name"].lower() for
                    k in ("path","road","walk","pav","步行","铺","石","道","沥青","混凝土"))}-{129,130,133,140,141,142,143,151,159,166}
    for c in configs:
        p=c.pop("points"); win=slice(offset,offset+len(p)); offset += len(p)
        z=out["z"][win]; palette=out["material"][win]; no_hard=np.flatnonzero(~np.isin(palette,list(hard_codes)))
        docs.append(c | {"station_count": len(p),"support_hits": int(np.isfinite(z).sum()),
                         "baseline_continuous_hard_code_hits": int(len(p)-len(no_hard)),
                         "same_xy_height_stack_max_m": round(float(np.max(np.nan_to_num(out["z_spread"][win],nan=0.))),5),
                         "nonhard_class_locations": p[no_hard].round(3).tolist(),
                         "code_hits": dict(Counter(int(i) for i in palette))})
    return {"review_edition":"R09 original horizontal triangles","focus_note":"独立铺装和楼场另验。分类缺位仅作表层筛查。",
            "junction_count":len(docs),"point_count":len(all_pts),"junctions":docs}


def run():
    index, assembly, axis = [read(path) for path in (FROZEN, ASSEMBLY, AXIS)]
    if digest(TIN)!=assembly["terrain_sha256"]:
        raise ValueError("R09 地表冻结指纹变更")
    old_masks = read(OLD_SLOTS)
    if old_masks["terrain_sha256"] != assembly["terrain_sha256"]:
        raise ValueError("R09 地表槽位不对应此版")
    ways = {r["osm_id"]:shape(r["geometry_local"]) for r in index["roads"]}
    with np.load(TIN) as numpy_data:
        tin = CampusTIN({"vertices": numpy_data["vertices"],"faces":numpy_data["faces"],"materials":assembly["palette"]})
    _, _, independent_water = display_layers()
    math, lm = l06(tin, ways, axis)
    nt, wn, toes = n01(tin, axis)
    footing, bearing_contacts = n01_bearing(tin)
    bank, lake = shore(tin, independent_water)
    original = TiledTin(TIN)
    data = {"baseline_terrain_sha256":assembly["terrain_sha256"], "scene_sha256":read(OLD_PARK)["blend_sha256"],
            "geometry":math+nt+[footing]+bank, "routes":{"L06":lm,"N01":wn}, "n01_step_toe":toes,
            "n01_outer_bearing":bearing_contacts,"east_lake":lake,
            "provenance":[{"path":path.relative_to(V02).as_posix(),"sha256":digest(path)}
                          for path in (TIN,FROZEN,ASSEMBLY,AXIS,DISTRICTS,R16_MESH_PROOF,BASE_TRACE)],
            "control_z_tolerance_m":.01,"soft_seam_height_tolerance_m":.03}
    write_gzip(PACKAGE,data)
    audited=junction_audit(read(HERE/"R09连续地表全校量化复核.json.gz"),ways,original)
    (HERE/"R17道路接头系统预审.json").write_text(json.dumps(audited,ensure_ascii=False,indent=2)+"\n","utf8")
    mask = {"type":"FeatureCollection", "coordinate_contract":"V01 local EPSG:32649 metres",
            "features":[{"type":"Feature","id":o["component_id"],"geometry":o["geometry"],
                         "properties":{"id":o["component_id"],"kind":"paving" if o["role"]=="hard" else o["role"],
                                       "source_component":o["basis"][0]}} for o in data["geometry"]]}
    (HERE/"R17片区道路与岸缘避让.geojson").write_text(json.dumps(mask,ensure_ascii=False,separators=(",",":"))+"\n","utf8")
    print([(i["component_id"],len(i["faces"]),round(i["support_area_m2"],3),round(i["maximum_raise_m"],3)) for i in data["geometry"]])
    print("junctions",audited["junction_count"],audited["point_count"])


if __name__=="__main__":
    run()
