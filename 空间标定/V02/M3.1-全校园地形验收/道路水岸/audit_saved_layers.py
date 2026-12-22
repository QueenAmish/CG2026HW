"""Check R06 surface assembly, recover the independent east-lake water and repeat prior controls."""

import numpy as np
import shapely as sh
from shapely.geometry import Point, box, shape

from survey import ENTRIES, FEATURES, FROZEN, HERE, INTEGRATION, R04, R05, R06, SITES, TIN, V02
from survey import MeshProbe, TiledTin, digest, read, to_json, write_gzip


ENV = INTEGRATION / "全校园环境构件.json.gz"
R04_ASSEMBLY = R04 / "精修场地网格.json.gz"
R05_ASSEMBLY = R05 / "中轴精修装配数据.json.gz"
R05_SCENE = R05 / "全校园R05保存版复核.json"
R05_PROFILE = R05 / "中轴接地与通行记录.json"
R06_SCENE = R06 / "全校园R06保存版复核.json"
R06_PROFILE = R06 / "入口接地与挖填记录.json"
R05_ENTRY_MESH = R06 / "R05入口保存网格.json.gz"
R03_WATER = V02 / "M3-园东湖岸实景03" / "R03精修几何.json.gz"


def mesh(record):
    return MeshProbe(record["vertices"],record["faces"])


def max_top(objects, coordinates):
    return np.maximum.reduce([obj.top(coordinates) for obj in objects])


def max_abs(values):
    return float(np.max(np.abs(values), initial=0.))


def require_finite(name, z):
    if not np.isfinite(z).all():
        raise ValueError(f"{name} 有 {sum(~np.isfinite(z))} 处无垂直命中")


def check_pavers(tin, base, r04, r05, r06):
    omit = set(r04["omit_environment_ids"]+r05["omit_environment_ids"])
    old = [r05["paving_grade_updates"].get(x["id"],x) for x in base
           if x["role"]=="granite_slabs" and x["id"] not in omit]
    added = [o for o in r04["new_objects"]+r05["new_objects"]+r06["objects"]
             if o["id"] not in {"R04/road/drain","CAMPUS/R06/HUAISHI/CURB"}]
    coordinates, lengths, rows = [], [], []
    for item in old+added:
        points = np.asarray(item["vertices"], dtype=float)
        faces = np.asarray(item["faces"], dtype=int)
        triangles = points[faces[:, :3]]
        area = np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])[:,2]/2.
        top = triangles[area>.0004]
        coordinates.append(top.mean(axis=1))
        lengths.append(len(top))
        rows.append({"feature_id":item["id"],"top_triangles":len(top),"plan_probe_area_m2":float(area[area>.0004].sum())})
    xyz = np.concatenate(coordinates)
    target = tin.sample(xyz[:,:2])["z"]
    for row, positions, base in zip(rows,coordinates,np.split(target,np.cumsum(lengths)[:-1]),strict=True):
        residual = positions[:,2] - base
        require_finite(row["feature_id"],base)
        row["max_top_above_support_m"] = float(residual.max())
        row["min_top_above_support_m"] = float(residual.min())
        row["top_probes_beyond_0_03_m"] = int(sum(np.abs(residual)>.03))
    return {"staged_mesh_batches":len(rows),"top_triangle_probes":len(xyz),"batches":rows,
            "max_absolute_finish_support_difference_m":max_abs(xyz[:,2]-target),
            "top_probes_beyond_0_03_m":int(sum(np.abs(xyz[:,2]-target)>.03))}


def check_water_east(tin, base, screen):
    east = next(row for row in read(FROZEN)["water"] if row["osm_id"]=="way/262345157")
    expected = next(row["display_z_m"] for row in read(FEATURES)["water"] if row["id"]==east["osm_id"])
    study = shape(east["geometry_local"]).buffer(-1.15)
    a,b,c,d = study.bounds
    x,y = np.meshgrid(np.arange(a+.9,c,1.7),np.arange(b+.9,d,1.7))
    xy = np.column_stack([x.ravel(),y.ravel()])
    xy = xy[sh.contains_xy(study,xy[:,0],xy[:,1])]
    pieces = [r for r in base if r["role"] in {"water_connection","water"}]
    edge = [r for r in base if r["sources"]==["R03-SAVED"] and r["role"] not in {"water_connection","water"}]
    water_meshes = [mesh(row) for row in pieces]
    ground_meshes = [mesh(row) for row in edge]
    terrain = tin.sample(xy,full=True)
    other = max_top(water_meshes,xy)
    wet = np.fmax(terrain["water_z"],other)
    dry = np.fmax(terrain["dry_z"],max_top(ground_meshes,xy))
    wet_yes = np.isfinite(wet)
    dry_yes = np.isfinite(dry)
    edition = np.asarray(read(R03_WATER)["water_probes"],dtype=float)
    independent = max_top(water_meshes,edition[:,:2])
    require_finite("园东湖 R03 水面控制",independent)
    if max_abs(independent-edition[:,2])>.01:
        raise ValueError("园东湖独立水面脱离既有显示口径")

    ground_gaps = [xy for tile in screen["tile_coverage"] for xy in tile["gap_xy"]]
    grid = np.asarray(ground_gaps,dtype=float).reshape((-1,2))
    filled = np.isfinite(max_top(water_meshes+ground_meshes,grid))
    reopened = [{"xy":xy,"recovered_by_R03_mesh":bool(h)} for xy,h in zip(ground_gaps,filled,strict=True)]

    rect = box(546.,-109.,622.,-57.)
    points = tin.vertices[tin.faces[:,:3],:2]
    candidate = ((points.max(axis=1)>=rect.bounds[:2]).all(axis=1)&
                 (points.min(axis=1)<=rect.bounds[2:]).all(axis=1))
    local = MeshProbe(tin.vertices,tin.faces[candidate])
    terrain_only = sh.union_all(local.geometry,grid_size=.00001)
    components = sh.union_all(np.concatenate([obj.geometry for obj in water_meshes+ground_meshes]),grid_size=.00001)
    residual = sh.difference(rect,sh.union(terrain_only,components,grid_size=.00001),grid_size=.00001)
    return {"id":east["osm_id"],"level_m":expected,"R03_water_component_ids":[row["id"] for row in pieces],
            "reference_in_frozen_core":{"checks":len(xy),"TIN_water_hits":int(np.isfinite(terrain["water_z"]).sum()),
                "combined_water_hits":int(wet_yes.sum()),"bank_or_dry_support_hits":int(sum(~wet_yes&dry_yes)),
                "unsupported_checks":int(sum(~wet_yes&~dry_yes)),"unsupported_xy":xy[~wet_yes&~dry_yes].round(5).tolist(),
                "height_error_m":max_abs(wet[wet_yes]-expected)},
            "R03_saved_water_control_count":len(edition),"R03_saved_water_control_max_error_m":max_abs(independent-edition[:,2]),
            "tile_grid_gaps_on_R06_TIN":reopened,"east_integration_rectangle_uncovered_area_m2":float(residual.area),
            "east_integration_rectangle_largest_remaining_piece_m2":float(max([p.area for p in sh.get_parts(residual)],default=0.))}


def check_clipping_edge(tin, frozen, screen):
    scope = shape(frozen["terrain_clip_local_xy"])
    boundary = scope.boundary
    result = []
    directions = np.column_stack([np.cos(np.arange(24)*np.pi/12.),np.sin(np.arange(24)*np.pi/12.)])
    for road in screen["roads"]:
        for piece in road["paths"]:
            for xy in piece["center_gaps_xy"]:
                point = Point(xy)
                distance = boundary.distance(point)
                probes = xy + .01*directions
                inset = probes[sh.contains_xy(scope,probes[:,0],probes[:,1])]
                result.append((road["id"],xy,distance,inset))
    coordinates = np.concatenate([r[3] for r in result])
    support = tin.sample(coordinates)["z"]
    counts = np.cumsum([len(r[3]) for r in result])[:-1]
    matches = []
    for r,z in zip(result,np.split(support,counts),strict=True):
        matches.append({"id":r[0],"xy":r[1],"distance_to_scope_boundary_m":r[2],"inset_probes":len(z),
                        "inset_hits":int(np.isfinite(z).sum()),"confirmed_clip_edge":bool(r[2]<.00001 and np.isfinite(z).any())})
    return matches


def check_wu_zhan_de_hall(tin, saved, r05, checks, r05_audit):
    current = next(row for row in saved["selected_supports"] if row["part"]=="000011" and row["component"]=="site-ground")
    archived = r05["site_display_copies"]["000011"]["site-ground"]
    vertices = np.asarray(current["vertices"],dtype=float)
    positions = np.asarray(archived["vertices"],dtype=float)
    if len(current["faces"])!=len(archived["faces"]) or vertices.shape!=positions.shape:
        raise ValueError("伍沾德堂 R05 场地副本的拓扑变化")
    archive_error = max_abs(vertices-positions)
    if archive_error>.01:
        raise ValueError("伍沾德堂 R05 场地副本的坐标变化")
    cover = mesh(current)
    stone = next(row for row in r05["new_objects"] if row["id"]=="CAMPUS/R05/PAVING/west_north")
    old = next(row for row in checks["sections"] if row["district"]=="west_north")["cuts"]
    rays = np.array([probe for station,items in old for probe in items],dtype=float)
    stone_top = mesh(stone).top(rays[:,1:3])
    ground = tin.sample(rays[:,1:3])["z"]
    site = cover.top(rays[:,1:3])
    as_built = np.fmax(ground,stone_top)
    reference = np.asarray(r05_audit["districts"]["west_north"]["readback_stations"])[:,1:].ravel()
    assert len(reference)==len(as_built)
    region = (rays[:,2]>=419.7)&(rays[:,2]<=506.)
    stand = np.flatnonzero(region)
    visible_delta = as_built[stand]-reference[stand]
    require_finite("伍沾德堂段西景观道",as_built[stand])
    restored_road_covered = site[stand]>as_built[stand]+.03
    if max_abs(visible_delta)>.022 or restored_road_covered.any():
        raise ValueError("伍沾德堂段西景观道支承超出接地限值")
    return {"part_id":"000011","retained_component":current["component"],"retained_triangles":len(current["faces"]),
            "retained_top_area_m2":current["area_top_m2"],"max_component_vertex_error_m":archive_error,
            "R05_west_road_profile_checks":len(stand),"max_profile_error_m":max_abs(visible_delta),
            "old_display_ground_cover_hits_over_0_03_m":int(sum(restored_road_covered)),
            "profiles":[{"xyz":[rays[i,1],rays[i,2],float(as_built[i])],"R05_saved_top_m":float(reference[i]),
                         "old_component_top_m":to_json(site[i])} for i in stand]}


def check_teaching(tin, saved, r06, entry_prior, r06_audit, r06_profile):
    approved = r06_audit["entrances"]["first_teaching"]
    current = next(row for row in saved["selected_supports"] if row["part"]=="000291" and
                   row["component"]=="continuous_stone_paving_at_both_stair_toes")
    apron = np.asarray(current["vertices"],dtype=float)
    if len(current["faces"])!=12 or apron[:,0].min()<193.5:
        raise ValueError("第一教学楼西侧已剔除的原铺地仍出现在候选中")
    staged = next(row for row in r06["objects"] if row["id"]=="CAMPUS/R06/ENTRY/000291")
    stair = next(row for row in entry_prior["cases"]["000291"]["site_and_entries"]
                 if row["component"]==r06_profile["sites"]["first_teaching"]["foot_component"])
    feet = r06["controls"]["first_teaching"]["stairs"]
    xy = np.asarray([row["foot"] for row in feet])
    toe_z = np.fmax(tin.sample(xy)["z"],mesh(staged).top(xy))
    tread_z = mesh(stair).top(np.asarray([row["tread"] for row in feet]))
    require_finite("一教西门首阶脚点",toe_z)
    require_finite("一教西门首阶阶面",tread_z)
    measured = np.asarray([row["risers_m"] for row in approved["toe_points"]],dtype=float)
    rises = tread_z-toe_z
    footing_error = max_abs(rises-measured)
    if footing_error > .01:
        raise ValueError("一教西门首阶复核偏差超 0.01 米")
    path = [row for trace in approved["path_traces"] for row in trace["samples"]]
    coords = np.asarray([row["xy"] for row in path],dtype=float)
    path_z = np.fmax(tin.sample(coords)["z"],mesh(staged).top(coords))
    require_finite("一教西门接道",path_z)
    deviation = path_z-np.asarray([row["saved_finished_z_m"] for row in path],dtype=float)
    if max_abs(deviation)>.01:
        raise ValueError("一教西门接道复核偏差超 0.01 米")
    return {"part_id":"000291","west_stair_component":stair["component"],"east_only_component":current["component"],
            "east_only_component_triangles":len(current["faces"]),"east_only_component_min_x":float(apron[:,0].min()),
            "stair_toe_probes":[{"xyz":[*p.tolist(),float(z)],"tread_z_m":float(t),"rise_m":float(t-z)}
                                for p,z,t in zip(xy,toe_z,tread_z,strict=True)],
            "toe_saved_rise_max_error_m":footing_error,"west_path_probes":len(path),"west_path_max_error_m":max_abs(deviation)}


def main():
    saved, prior, r04, r05, r06 = map(read,[SITES,R05_ENTRY_MESH,R04_ASSEMBLY,R05_ASSEMBLY,ENTRIES])
    base, screen = read(ENV),read(HERE/"道路水岸量化筛查.json.gz")
    r05_audit,r06_audit = map(read,[R05_SCENE,R06_SCENE])
    if saved["scene_sha256"]!=r06_audit["blend_sha256"] or prior["source_blend_sha256"]!=r05_audit["blend_sha256"]:
        raise ValueError("入口或场地提取与原保存版指纹不符")
    tin = TiledTin(TIN)
    report = {"R06_scene_sha256":r06_audit["blend_sha256"],
              "sources":[{"file":p.relative_to(V02).as_posix(),"sha256":digest(p)}
                         for p in (ENV,SITES,TIN,R04_ASSEMBLY,R05_ASSEMBLY,ENTRIES,R05_SCENE,R06_SCENE,
                                   R05_PROFILE,R06_PROFILE,R05_ENTRY_MESH,R03_WATER)],
              "paving_material_seams":check_pavers(tin,base,r04,r05,r06),
              "east_lake":check_water_east(tin,base,screen),
              "frozen_boundary_road_probe_misses":check_clipping_edge(tin,read(FROZEN),screen),
              "000011":check_wu_zhan_de_hall(tin,saved,r05,read(R05_PROFILE),r05_audit),
              "000291":check_teaching(tin,saved,r06,prior,r06_audit,read(R06_PROFILE))}
    write_gzip(HERE/"道路水岸图层复核.json.gz",report)
    print("R06 GEO READBACK",report["paving_material_seams"]["top_triangle_probes"],
          report["east_lake"]["R03_saved_water_control_count"],len(report["frozen_boundary_road_probe_misses"]),
          report["000011"]["R05_west_road_profile_checks"],report["000291"]["west_path_probes"],flush=True)


if __name__=="__main__":
    main()
