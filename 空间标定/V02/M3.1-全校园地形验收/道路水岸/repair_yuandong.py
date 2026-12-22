"""Restore the documented asphalt finish in the R06 Yuandong Road corridor."""

from collections import defaultdict
import sys

import numpy as np
import shapely as sh
from shapely.geometry import Point, box, mapping, shape
from shapely.ops import substring

from survey import ENTRIES, FEATURES, FROZEN, HERE, INTEGRATION, SITES, TIN, V02
from survey import MeshProbe, digest, read, write_gzip

sys.path.insert(0, str(INTEGRATION))
from mesh_fields import GRID, CampusTIN, Output, polygons, triangles


WAY = "way/301016542"
ASPHALT = 128
FIELD = 73
STATIONS = (20., 100.)
ENVIRONMENT = INTEGRATION / "全校园环境构件.json.gz"


def active_surface_overlaps(mask, exhibits):
    overlaps = []
    for saved in exhibits:
        xyz = np.asarray(saved["vertices"], dtype=float)
        if not len(xyz) or not box(*xyz[:, :2].min(axis=0), *xyz[:, :2].max(axis=0)).intersects(mask):
            continue
        faces = np.asarray(saved["faces"], dtype=int)
        faces = faces[saved["top_ids"]] if "top_ids" in saved else faces
        if not len(faces):
            continue
        mesh = MeshProbe(xyz, faces)
        near = mesh.tree.query(mask, predicate="intersects")
        area = float(sh.intersection(sh.union_all(mesh.geometry[near], grid_size=GRID), mask).area)
        if area > 1.e-6:
            overlaps.append({"part":saved.get("part"),"id":saved.get("component",saved.get("id")),"area_m2":area})
    return overlaps


def clip_support(field, domain):
    patch = Output()
    converted, original_by_code = 0., defaultdict(float)
    for i in field.index.query(domain, predicate="intersects"):
        clipped = sh.intersection(field.xy[i], domain, grid_size=GRID).buffer(0)
        old_code = int(field.faces[i,3])
        code = ASPHALT if old_code == FIELD else old_code
        for polygon in polygons(clipped):
            original_by_code[old_code] += polygon.area
            if old_code == FIELD:
                converted += polygon.area
            for triangle in triangles(polygon):
                patch.add([(*xy,field.z(xy,i)) for xy in triangle],code)
    return patch, converted, original_by_code


def material_checks(road, support, before, width):
    checks = []
    for s in np.arange(21.,100.,.42):
        p = np.array(road.interpolate(s).coords[0])
        tangent = np.array(road.interpolate(s+.15).coords[0]) - np.array(road.interpolate(s-.15).coords[0])
        normal = tangent[::-1] * np.array([-1.,1.]) / np.linalg.norm(tangent)
        for u in (-.38,-.19,0.,.19,.38):
            xy = p+normal*width*u
            coords = xy.reshape(1,2)
            _, old, z0 = before.matches(coords)
            _, new, z1 = support.matches(coords)
            if not len(old) or not len(new) or abs(max(z0)-max(z1))>5.e-5:
                raise ValueError(f"园东路补片复算误差：{xy.tolist()}")
            old_type = int(before.material[old[np.argmax(z0)]])
            new_type = int(support.material[new[np.argmax(z1)]])
            if new_type != (ASPHALT if old_type == FIELD else old_type):
                raise ValueError(f"园东路面层变更范围不符：{xy.tolist()}")
            checks.append({"kind":"terrain_material","xyz":[*xy.tolist(),float(max(z1))],"station_m":round(float(s),3),
                           "cross_offset_m":round(width*u,3),"material_index":new_type,"previous_material_index":old_type,
                           "z_change_m":float(max(z1)-max(z0))})
    return checks


def main():
    palette = read(ENTRIES)["palette"]
    geo = read(FROZEN)
    idx = next(row for row in read(FEATURES)["roads"] if row["osm_id"] == WAY)
    lookup = next(value for value in geo["roads"] if value["osm_id"] == WAY)
    road = shape(lookup["geometry_local"])
    width = float(next(piece for piece in idx["changed_segments"] if piece["style"] == "asphalt")["width_m"])
    corridor = substring(road,*STATIONS).buffer(width*.5,cap_style="flat",join_style="round")
    domain = sh.set_precision(corridor,GRID)
    if not shape(geo["terrain_clip_local_xy"]).covers(domain):
        raise ValueError("园东路补片超出冻结工作范围")
    feature_exclusions = [shape(row["shape"]) for row in geo["mass_outlines"]]
    feature_exclusions.extend(shape(row["geometry_local"]) for row in geo["water"])
    if sh.intersects(feature_exclusions,domain).any():
        raise ValueError("园东路补片触及冻结建筑或水体")
    with np.load(TIN) as data:
        field = CampusTIN({"vertices":data["vertices"],"faces":data["faces"],"materials":palette}).surface(domain)
    overlap = active_surface_overlaps(domain,[*read(SITES)["ground_candidates"],*read(ENVIRONMENT)])
    if overlap:
        raise ValueError(f"园东路补片与活动外场网格相交：{overlap}")
    patch, area, materials = clip_support(field,domain)
    mesh = MeshProbe(patch.vertices,patch.faces)
    coverage = sh.union_all(mesh.geometry,grid_size=GRID)
    holes = domain.difference(coverage).area
    extra = coverage.difference(domain).area
    if holes+extra>.002 or abs(sh.area(mesh.geometry).sum() - coverage.area)>.002 or not 250.<area<310.:
        raise ValueError("园东路补片覆盖、叠面或改材面积异常")
    old = MeshProbe(field.vertices,field.faces)
    checks = material_checks(road,mesh,old,width)
    edge = domain.boundary
    stations = np.linspace(0.,edge.length,401,endpoint=False)
    # Move 0.2 mm inside the cut edge to avoid counting float32 rounding at the exact XY clip line.
    inner = domain.buffer(-.0002).boundary
    coordinates = np.asarray([inner.interpolate(inner.project(edge.interpolate(s))).coords[0]
                              for s in stations])
    comparison = np.abs(mesh.top(coordinates)-old.top(coordinates))
    if not np.isfinite(comparison).all() or comparison.max()>5.e-5:
        raise ValueError("园东路沿边界高程继承异常")
    center = [row for row in checks if row["cross_offset_m"]==0]
    if any(row["material_index"] != ASPHALT for row in center):
        raise ValueError("园东路中心线还有非沥青断带")
    controls = [row for i,row in enumerate(checks) if i % 23 == 0 and row["previous_material_index"]==FIELD]
    for i in (2,len(checks)-3):
        controls.append(checks[i])
    for i in range(0,len(coordinates),27):
        xy = coordinates[i]
        controls.append({"kind":"ground_patch","xyz":[*xy.tolist(),float(mesh.top(xy.reshape(1,2))[0])]})

    used = sorted(set(face[3] for face in patch.faces))
    compact = {code:index for index,code in enumerate(used)}
    mesh_faces = [[*face[:3],compact[face[3]]] for face in patch.faces]
    assembly_controls = []
    for record in controls:
        row = record.copy()
        if "material_index" in row:
            row["material_index"] = compact[record["material_index"]]
            row["previous_material_name"] = palette[record["previous_material_index"]]["name"]
        assembly_controls.append(row)

    result={"schema_version":1,"method":"replace_supported_tin_faces_at_inherited_grade","patches":[{
        "id":"CAMPUS/M3.1/ROAD/YUANDONG-ASPHALT","name":"园东路 · 沥青面层续接","source_road_id":WAY,
        "domain": mapping(domain),"vertices":patch.vertices,"faces":mesh_faces,"palette":[palette[i] for i in used],
        "controls":assembly_controls,"source_material_indices":used,
        "source_status":{"road_material":"documented","centerline":"documented","width":"inferred",
                         "elevations":"inferred_R06_display_surface"},
        "materials_remap":{"73":128},"prior_material_areas_m2":dict(materials),"reassigned_area_m2":area,
        "domain_area_m2":domain.area,"converted_field_station_screen_m":[29.,91.],
        "assembly_station_m":list(STATIONS),"bounds_xy":list(domain.bounds),"width_display_m":width,
        "cut_m3_relative_to_R06":0.,"fill_m3_relative_to_R06":0.,"coverage_holes_m2":holes,"extra_cover_m2":extra,
        "boundary_profile_probe_count":len(coordinates),"max_boundary_z_delta_m":float(comparison.max()),
        "all_controls_count":len(checks),"max_control_z_delta_m":max(abs(x["z_change_m"]) for x in checks),
        "active_mesh_overlap_m2":sum(x["area_m2"] for x in overlap),
    }],"site_actions":[],"environment_actions":[],"notes":[
        "补齐 2014 年铺成的园东路现有沥青面层。旧球场材质覆盖约 63 米，沿冻结中心线连接前后既有路幅、保留交叉混凝土地面。",
        "全部顶点沿 R06 保存地表定尺。外缘高程、周边球场与园东湖分别核对。5.00 米为继承的显示路幅。",
    ],"source_fingerprints":[{"file":p.relative_to(V02).as_posix(),"sha256":digest(p)}
                               for p in (TIN,FROZEN,FEATURES,ENTRIES,SITES,ENVIRONMENT)],
        "sources":[{"id":"SYSU-2022-YIXIAN","url":"https://xiaobao.sysu.edu.cn/phone/content.aspx?id=4774",
                    "observation":"2022 年校报记载园东路 2014 年完成沥青道路维修。"},
                   {"id":"V01-OSM","url":"https://www.openstreetmap.org/way/301016542",
                    "observation":"项目冻结 OSM 快照的同一道路标名为园东路，surface=asphalt、lanes=2。"}]}
    write_gzip(HERE/"道路水岸措施.json.gz",result)
    write_gzip(HERE/"园东路补片逐点复核.json.gz",{
        "id":result["patches"][0]["id"],"material_probes":checks,"seam_xy":coordinates.tolist(),
        "seam_z_delta_m":comparison.tolist()})
    print(f"Y U A N D O N G   {area:.3f} m2 | {len(patch.faces)} faces | {len(checks)} grade probes",flush=True)


if __name__ == "__main__":
    main()
