"""Slice the measured coordinate frame, drape material boundaries, and solve lake wave modes."""
from collections import Counter
import math
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import brentq
import shapely as sh
from shapely.geometry import LineString, Polygon, Point, box, mapping, shape
import triangle

from scene_io import CONFIG, DATA, ROOT, SOURCE, digest, read, write

sys.path.insert(0,str(ROOT.parent / "M3-全校园环境集成"))
from mesh_fields import GRID, CampusTIN, Output, append_arrays, compact, polygons, triangles


def wave_geometry(water_xyz):
    water = CONFIG["water"]
    raw = sh.union_all(sh.polygons(water_xyz[:,:,:2]),grid_size=GRID)
    # Close only microscopic slivers where the R09 tile triangulations meet.
    contiguous = raw.buffer(.0025,join_style="mitre").buffer(-.0010,join_style="mitre")
    longest = max(polygons(contiguous),key=lambda poly:poly.area)
    lake = sh.orient_polygons(Polygon(longest.exterior).simplify(.0012))
    if raw.symmetric_difference(lake).area > .65:
        raise ValueError("水线清理超出亚厘米接缝范围")
    outline = np.asarray(lake.exterior.coords)[:-1]
    boundary = np.arange(len(outline),dtype=np.int32)
    result = triangle.triangulate({"vertices":outline, "segments":np.column_stack((boundary,np.roll(boundary,-1)))},
                                  "pq22a0.024Q")
    xy = result["vertices"]
    face = result["triangles"].astype(np.int32)
    length = sh.distance(sh.points(xy),lake.boundary)
    edge = length < .00005
    phase = np.clip(length / water["shore_fade_m"],0.,1.)
    fade = phase*phase*(3.-2.*phase)
    h = water["reference_depth_m"]
    simulated_depth = water["minimum_depth_m"]+(h-water["minimum_depth_m"])*(1-np.exp(-length/3.15))
    level = float(np.median(water_xyz[:,:,2]))
    if np.ptp(water_xyz[:,:,2]) > .0001:
        raise ValueError("基准水位不平")
    rng = np.random.default_rng(water["seed"])
    modes, deltas = [], []
    for harmonic, amplitude in ((4,.0028),(5,.0022),(6,.0019),(7,.00145),(8,.00110),(9,.00090),(11,.00065),(13,.00038)):
        omega = math.tau*harmonic/water["loop_seconds"]
        k = brentq(lambda k:(9.80665*k+.0728/998.2*k**3)*math.tanh(k*h)-omega**2, .001, 100.)
        # A narrow wind spectrum with cross-wind components. Each pair is a travelling wave.
        clock = np.zeros((2,len(xy)),dtype=float)
        constituents=[]
        for strength in (.84,.42,.23):
            angle = math.radians(water["wind_direction_deg"]+rng.normal(0,32.))
            direction = [math.sin(angle),math.cos(angle)]
            shift = rng.uniform(0.,math.tau)
            argument = k*((xy-[275.,357.])@np.asarray(direction))+shift
            physical_amplitude = .62*amplitude*strength
            clock += physical_amplitude*np.asarray([np.sin(argument),-np.cos(argument)])
            constituents.append({"direction_xy":direction,"phase_rad":shift,"amplitude_m":physical_amplitude})
        clock *= fade
        clock[:,edge]=0.
        deltas.extend(clock)
        modes.append({"harmonic":harmonic,"angular_frequency":omega,"wave_number":k,
                      "wavelength_m":math.tau/k,"components":constituents})
    displacements = np.asarray(deltas,dtype=np.float32)
    # Build the strip from the actual oriented top edge, not the input polygon sampling order.
    edges = np.concatenate([face[:,[0,1]],face[:,[1,2]],face[:,[2,0]]])
    _,indices,counts = np.unique(np.sort(edges,axis=1),axis=0,return_index=True,return_counts=True)
    shoreline = edges[indices[counts==1]]
    if not np.all(edge[shoreline]) or np.any(counts>2):
        raise ValueError("水面边界未闭合")
    bed = level-simulated_depth
    np.savez_compressed(DATA/"松园湖波场.npz", xy=xy, faces=face, bed=bed, boundary=shoreline,
                        fade=fade, harmonics=np.asarray([m["harmonic"] for m in modes]), modes=displacements,
                        level=np.array(level),dist_to_shore=length)
    return {"level_m":level,"source_area_m2":float(raw.area),"domain_area_m2":float(lake.area),
            "surface_symmetric_difference_m2":float(raw.symmetric_difference(lake).area),
            "vertices":len(xy),"upper_triangles":len(face),"rim_segments":len(shoreline),
            "domain":mapping(lake),"modes":modes,"cycle_s":water["loop_seconds"],
            "status":"inferred_bathymetry_and_wind", "source":"R09 水面材料 141"}


def road_masks():
    mapped = read(SOURCE/"冻结空间索引.json")
    roads = {row["osm_id"]:shape(row["geometry_local"]) for row in mapped["roads"]}
    garden = read(ROOT / "园林/构件与坐标.json")
    paths = {r["id"]:LineString(r["centerline_xy_m"]).buffer(r["clear_width_m"]/2,quad_segs=5)
             for r in garden["footpaths"]}
    # Clip the path surface into the same TIN. Suppress inferred grass in the seams of the real stone entry.
    extension = LineString([(307.55,323.82),(310.3,324.7),(314.3,325.15)]).buffer(.95)
    grove = LineString([(297.49,370.21),(302.3,368.5),(309.2,366.3),(316.,366.55),(324.95,366.66)]).buffer(.82)
    loop = LineString([(309.2,366.3),(312.5,359.3),(316.,350.2),(318.6,342.7),(320.3,334.8),(322.1,329.4)]).buffer(.83)
    shansi = Polygon([(197.8,323.2),(219.6,319.2),(243.3,317.5),(247.8,337.8),
                      (235.9,353.4),(201.3,359.6)])
    changes = {p["id"]:p for p in read(ROOT/"乔木/深化/落位修订.json")["plants"]}
    plants = read(ROOT/"乔木/placement.json")["plants"] + read(ROOT/"乔木/understory_placement.json")["plants"]
    for plant in plants:
        update = changes.get(plant["id"],{})
        point = Point(update.get("xy_m",plant["xy_z_m"][:2]))
        if shansi.covers(point):
            radius = update.get("opening_radius_m",max(1.05,plant["dbh_m"]*1.65))
            shansi = shansi.difference(point.buffer(radius,quad_segs=12))
    drive = sh.union_all([paths["access_road"],roads["way/301016530"].buffer(2.125),
                          roads["way/1001934876"].buffer(1.75)])
    return [(201,drive),(202,sh.union_all([paths["north_lake_path"],paths["pavilion_approach"],
                                         paths["alumni_existing_west"],extension,grove,loop])),
            (203,sh.union_all([paths["shansi_entry"],shansi])),
            (204,sh.union_all([paths["songtao_south"],roads["way/301016520"].buffer(.91),
                               roads["way/301016531"].buffer(.9),roads["way/301016537"].buffer(.9)]))]


def outer_canopy():
    info = read(SOURCE/"冻结空间索引.json")
    core = box(*CONFIG["core_bounds"])
    frame = box(*CONFIG["terrain_context_bounds"])
    belt = frame.buffer(-1.).difference(core.buffer(1.1))
    barriers = [shape(r["shape"]).buffer(1.8) for r in info["mass_outlines"] if shape(r["shape"]).intersects(frame)]
    barriers.extend(shape(r["geometry_local"]).buffer(3.25) for r in info["roads"] if shape(r["geometry_local"]).intersects(frame))
    belt = belt.difference(sh.union_all(barriers))
    seeds = read(SOURCE/"树冠试配点位与来源.json")["points"]
    accepted = []

    def accept(xy, height, record, spacing):
        if not belt.contains(Point(xy)) or any(math.dist(xy,r["xy"]) < spacing for r in accepted):
            return
        accepted.append({"xy":xy, "crown_height_target":float(height), "CHM_reference":record,
                         "position_status":"inferred_horizon_only"})

    for source in seeds:
        accept(source["xy_z_m"][:2],np.clip(source["height_m"],6.5,18.),source["id"],5.)
    rng=np.random.default_rng(278371)
    for x1,y1,x2,y2,goal in ((186.,415.,329.,432.,26),(330.,415.,465.,433.,12),
                             (164.,308.,183.,405.,14),(200.,277.,339.,294.,12),
                             (351.,276.,460.,293.,11),(467.,301.,482.,393.,9)):
        count=len(accepted)
        for _ in range(240):
            point=rng.uniform([x1,y1],[x2,y2]).tolist()
            accept(point,rng.uniform(6.6,15.6),None,5.75)
            if len(accepted)-count>=goal:
                break
    write(DATA/"取景缓冲林带.json",accepted)


def clip_and_treat(points, faces, palette):
    frame=box(*CONFIG["terrain_context_bounds"])
    raw = CampusTIN({"vertices":points,"faces":faces,"materials":palette})
    field = raw.surface(frame, .4)
    mask = sh.intersects(field.xy,frame)
    water_index = CONFIG["water"]["r09_material"]
    lake = mask & (field.faces[:,3]==water_index)
    metadata = wave_geometry(field.tri[lake])
    valid = mask & ~lake
    # Retain every uncut reference vertex. Only intersect a triangle again where a material changes.
    paths = road_masks()
    full = sh.covers(frame,field.xy)
    codes = field.faces[:,3].copy()
    assigned = np.zeros(len(codes),dtype=bool)
    edges = valid & ~full
    priority = np.isin(codes,[123,143,141])
    for code, region in paths:
        sh.prepare(region)
        candidate = valid & ~priority & ~assigned
        interior = candidate & sh.covers(region,field.xy)
        codes[interior] = code
        assigned |= interior
        edges |= candidate & ~interior & sh.intersects(region,field.xy)
    saved = field.faces.copy()
    saved[:,3] = codes
    v,f = compact(field.tri.reshape(-1,3),np.column_stack((np.arange(len(saved)*3).reshape(-1,3),codes))[valid & ~edges])
    rebuilt = Output()
    for i in np.flatnonzero(edges):
        clipped = sh.intersection(field.xy[i],frame,grid_size=GRID).buffer(0)
        if not priority[i]:
            for code,region in paths:
                portion = sh.intersection(clipped,region,grid_size=GRID).buffer(0)
                if portion.is_empty:
                    continue
                for piece in triangles(portion):
                    rebuilt.add([(*p,field.z(p,int(i))) for p in piece],code)
                clipped = sh.difference(clipped,portion,grid_size=GRID).buffer(0)
                if clipped.is_empty:
                    break
        for piece in triangles(clipped):
            rebuilt.add([(*p,field.z(p,int(i))) for p in piece],int(field.faces[i,3]))
    v,f = append_arrays(v,f,rebuilt.vertices,rebuilt.faces)
    _, ix, remap = np.unique(np.round(v,5),axis=0,return_index=True,return_inverse=True)
    v = v[ix]
    f[:,:3] = remap.ravel()[f[:,:3]]
    xy = v[f[:,:3],:2]
    determinant = ((xy[:,1,0]-xy[:,0,0])*(xy[:,2,1]-xy[:,0,1])
                   -(xy[:,1,1]-xy[:,0,1])*(xy[:,2,0]-xy[:,0,0]))
    flipped = determinant < 0
    f[flipped,1:3] = f[flipped,1:3][:,::-1]
    f = f[abs(determinant)>1e-9]
    np.savez_compressed(DATA/"园路与场地.npz",vertices=v,faces=f)
    return {"lake":metadata,"ground_vertices":len(v),"ground_faces":len(f),
            "material_counts":{str(key):int(count) for key,count in Counter(f[:,3].tolist()).items()},
            "reference_bounds":list(frame.bounds),"material_boundaries":[{"code":code,"area_m2":region.intersection(frame).area}
                                                                         for code,region in paths]}


def main():
    DATA.mkdir(exist_ok=True)
    surface = SOURCE/"接地网格/精修后连续地表.npz"
    changes = read(SOURCE/"R09接地措施.json.gz")
    if digest(surface)!=changes["terrain_sha256"]:
        raise ValueError("R09 地形指纹不同")
    with np.load(surface) as model:
        info = clip_and_treat(model["vertices"],model["faces"],changes["palette"])
    info["source_sha256"] = changes["terrain_sha256"]
    info["coordinate_reference"] = "V01 / EPSG:32649 / +X east +Y north +Z up / metres / EGM2008 display"
    write(DATA/"地表与波场计算.json",info)
    outer_canopy()
    print("GROUND",info["ground_faces"],"WATER",info["lake"]["upper_triangles"],
          "delta",info["lake"]["surface_symmetric_difference_m2"],flush=True)


if __name__ == "__main__":
    main()
