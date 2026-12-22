"""R17 external North Gate, public grade layers and Pearl River interface."""

from collections import Counter
from itertools import pairwise
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from north_common import (APPROACH, ARCH, CAMPUS_Y_MIN, CITY, CLIP_NOTE, DECK, PAVING, PBR_LIB, R15, ROOT_COLLECTION,
                          RAW_MESH, TAG, WHITE_LIB, fingerprint, read)


SUBGROUPS={"gate":"北门牌坊与双面题额","forecourt":"校园舌端与北门广场","waterfront":"滨江步道、江岸与码头",
           "street":"滨江机动车与慢行下穿","planting":"外侧已取证乔木"}
OPENING_NAMES={"珠江一面":"國立中山大學","校内一面":"格致誠正修齊治平"}


def stable(obj):
    return obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id") or obj.name


def collect(scene):
    result={}
    for obj in scene.objects:
        if obj.type!="MESH" or not obj.get(TAG) or obj.hide_render:
            continue
        key=stable(obj)
        if key in result:
            raise ValueError(f"北门接回出现同名构件 {key}")
        result[key]=obj
    return result


def apply(scene, finish=True):
    """The installed stage is reversible as a single, separate collection."""
    existing=scene.collection.children.get(ROOT_COLLECTION)
    file=PBR_LIB if finish else WHITE_LIB
    phase="pbr" if finish else "white"
    if existing:
        attached=existing.get("r17_north_phase")
        if attached!=phase:
            raise ValueError(f"场景已追加北门 {attached} 版，目标是 {phase} 版")
        return {"collection":existing.name,"library":file.name,"phase":phase,"count":len(collect(scene)),"previously_loaded":True}
    if not file.is_file():
        raise FileNotFoundError(file)
    with bpy.data.libraries.load(str(file),link=False) as (archive,target):
        if ROOT_COLLECTION not in archive.collections:
            raise ValueError("北门小库缺少完整独立外接集合")
        target.collections=[ROOT_COLLECTION]
    group=target.collections[0]
    scene.collection.children.link(group)
    scene.view_layers[0].update()
    return {"collection":group.name,"library":file.name,"sha256":fingerprint(file),"phase":phase,"count":len(collect(scene))}


def world_vertices(obj):
    mesh=obj.data
    coordinates=np.empty((len(mesh.vertices),3),dtype="f4")
    mesh.vertices.foreach_get("co",coordinates.ravel())
    m=np.asarray(obj.matrix_world,dtype=float)
    return coordinates.astype(float)@m[:3,:3].T+m[:3,3]


def triangles(obj):
    obj.data.calc_loop_triangles()
    tri=np.empty((len(obj.data.loop_triangles),3),"i4")
    obj.data.loop_triangles.foreach_get("vertices",tri.ravel())
    return tri


def make_tree(objects):
    vertices=[]
    faces=[]
    m=0
    for obj in objects:
        world=world_vertices(obj)
        triangles_=triangles(obj)
        if len(world) and len(triangles_):
            vertices.extend(world.tolist())
            faces.extend((triangles_+m).tolist())
            m+=len(world)
    return BVHTree.FromPolygons(vertices,faces,all_triangles=True)


def native_trees(scene):
    objects=[]
    for obj in scene.objects:
        if obj.type!="MESH" or not stable(obj).startswith("CAMPUS/TERRAIN/") or obj.hide_render:
            continue
        box=np.array([list(obj.matrix_world@Vector(p)) for p in obj.bound_box])
        if box[:,1].max()>=628 and box[:,0].min()<=412 and box[:,0].max()>=-68:
            objects.append(obj)
    if objects:
        return make_tree(objects),"active R17 preserved terrain tiles"
    vertices=[]
    with np.load(RAW_MESH) as data:
        for key in sorted(data.files):
            if key.startswith("t") and key.endswith("_xyz"):
                vertices.extend(data[key].reshape(-1,3).tolist())
    return BVHTree.FromPolygons(vertices,np.arange(len(vertices)).reshape(-1,3).tolist(),all_triangles=True),"signed R17 shared-edge extraction"


def top(tree, xy, z=17.):
    point=tree.ray_cast((*xy,z),(0.,0.,-1.),42.)[0]
    return float(point.z) if point is not None else None


def walk_path(native,support,anchor):
    seam=[]
    for p in anchor["foot_way"]:
        xy=p["xy"]
        q=top(native,xy); edge=top(support,xy)
        z=max([v for v in (q,edge) if v is not None],default=None)
        seam.append(p|{"campus_z_m":q,"new_forecourt_z_m":edge,"top_z_m":z})
    jump=max((abs(a["top_z_m"]-b["top_z_m"]) for u in (-.73,0.,.73) for a,b in
              pairwise([p for p in seam if p["side"]==u and p["top_z_m"] is not None])),default=0.)
    core=np.asarray([[181.45,644.79],[181.839,646.483],[184.461,657.636],[189.244,678.075],
                     [190.425,683.123],[188.8,691.8],[187.9,714.65],[190.1,723.47],[191.3,737.3],[191.7,745.0]])
    extended=[]
    for a,b in pairwise(core):
        for xy in np.linspace(a,b,max(2,int(np.linalg.norm(b-a)/.24)),endpoint=False):
            z=top(support,xy)
            if z is None:
                z=top(native,xy)
            extended.append({"xy":xy.tolist(),"z_m":z})
    zpath=[p["z_m"] for p in extended if p["z_m"] is not None]
    gap=[p for p in seam if p["top_z_m"] is None]
    longer_gap=[p for p in extended if p["z_m"] is None]
    climb=max((abs(a-b) for a,b in pairwise(zpath)),default=0.)
    return {"passed":not gap and not longer_gap and jump<.067 and climb<.17,"seam_probes":len(seam),"seam_gap_points":gap,
            "maximum_seam_adjacent_step_m":jump,"walk_to_river_probes":len(extended),"walk_gaps":longer_gap,
            "maximum_extended_step_m":climb,
            "seam_shared_probes":[v for v in seam if v["campus_z_m"] is not None and v["new_forecourt_z_m"] is not None]}


def arch_controls(objects,support):
    settings=read(R15.parent / "M3-北门广场精修R07" / "北门参数.json")
    center=np.array(settings["photo_constrained_gate_center_xy_m"])
    east=np.array(settings["across_east"])
    east/=np.linalg.norm(east)
    north=np.array([-east[1],east[0]])
    gear=make_tree([o for key,o in objects.items() if key.startswith(ARCH)])
    spans=[]
    for a,b in pairwise(settings["column_axes_m"]):
        hits=0
        for u in np.linspace((a+b)/2-.60,(a+b)/2+.60,7):
            xy=center+east*u-north*5.3
            for z in (3.76,4.36,5.04,5.52):
                hits+=gear.ray_cast((*xy,z),(*north,0.),10.60)[0] is not None
        spans.append(hits)
    seats=[]
    for v,side in zip(settings["front_and_rear_column_centers_m"],("校内一面","珠江一面"),strict=True):
        for j,u in enumerate(settings["column_axes_m"],1):
            oid=f"{ARCH}{side}/P{j:02d}/shaft"
            if oid not in objects:
                continue
            feet=make_tree([objects[oid]])
            for dx,dy in ((0.,0.),(-.32,0.),(.32,0.),(0.,-.32),(0.,.32)):
                xy=center+east*(u+dx)+north*(v+dy)
                bottom=feet.ray_cast((*xy,2.),(0.,0.,1.),9.)[0]
                t=top(support,xy,4.3)
                if bottom is not None and t is not None:
                    seats.append(t-float(bottom.z))
    titles={side:objects[f"{ARCH}{side}/inscription"].get("reading_order") for side in OPENING_NAMES}
    return {"passed":len(seats)==60 and min(seats,default=-1.)>.045 and not any(spans) and titles==OPENING_NAMES,
            "parts":sum(key.startswith(ARCH) for key in objects),"title_records":titles,"opening_obstructions":spans,
            "supports":len(seats),"minimum_foot_embed_m":min(seats,default=None)}


def municipal(objects,checks):
    pavement=make_tree([objects[CITY+"GROUND/carriageway"]])
    slow=make_tree([objects[CITY+"GROUND/slow_grade_black"],objects[CITY+"GROUND/slow_covered_concrete"]])
    roof=make_tree([objects[CITY+"STRUCT/BOX/ROOF"]])
    city_upper=make_tree([objects[key] for key in (DECK,CITY+"GROUND/city_ground",CITY+"GROUND/registered_context") if key in objects])
    pear=make_tree([objects[CITY+"GROUND/pearl_water"]])
    quay=make_tree([objects[CITY+"WATER/QUAY/WALL"],objects[CITY+"WATER/QUAY/COPING"]])
    x0,x1=124.6,225.5
    miss=[]; clear=[]; outside=[]
    for row in checks["carriageway"]:
        x,y,z=row["xyz"]
        actual=top(pavement,(x,y),z+.35)
        if actual is None or abs(actual-z)>.023:
            miss.append(row|{"actual_z_m":actual})
            continue
        if x0+1.2<x<x1-1.2:
            p=roof.ray_cast((x,y,actual+.18),(0.,0.,1.),10.)[0]
            if p is not None:
                clear.append(p.z-actual)
        elif x<x0-1.2 or x>x1+1.2:
            p=city_upper.ray_cast((x,y,actual+.15),(0.,0.,1.),6.)[0]
            if p is not None:
                outside.append({"road_xyz_m":[x,y,actual],"overlaid_z_m":float(p.z)})
    slow_fail=[]
    for x,y,z in checks["slow_underpass"]:
        s=top(slow,(x,y),z+.25)
        if s is None or abs(s-z)>.061:
            slow_fail.append({"xy":[x,y],"expected":z,"actual":s})
    coast=[]
    for x,y,z in checks["quay_source"]:
        k=top(quay,(x,y),z+1.)
        w=top(pear,(x,y+.37),z+1.)
        if w is not None and k is not None:
            coast.append({"xy":[x,y],"crest":k,"water_z_m":w})
    tide=[row["water_z_m"] for row in coast]
    return {"passed":not miss and not outside and not slow_fail and len(clear)>=8 and min(clear,default=0.)>=5.65 and
            len(coast)>=10 and max((abs(z-1.28) for z in tide),default=1.)<.015,
            "checked_carriageway_points":len(checks["carriageway"]),"carriageway_misses":miss,
            "checked_under_cover_motor_clearances":len(clear),"minimum_motor_clearance_m":min(clear,default=None),
            "unintended_covers_over_open_road":outside,"slow_lane_misses":slow_fail,"shore_water_pairs":coast}


def review(scene):
    plan=read(CLIP_NOTE)
    objects=collect(scene)
    if len(objects)<100:
        return {"passed":False,"reason":"north_gate_collection_missing_or_inactive","component_count":len(objects)}
    native,reference=native_trees(scene)
    support=make_tree([obj for key,obj in objects.items() if key in (DECK,PAVING,APPROACH,"R15/ROAD/NATIVE-GROUND",
                     CITY+"GROUND/edge_paving",CITY+"GROUND/promenade",CITY+"GROUND/city_ground",CITY+"GROUND/CAMPUS-WEST-COLLAR")])
    walks=walk_path(native,support,plan)
    arch=arch_controls(objects,support)
    city=municipal(objects,plan)
    repeated=Counter(stable(obj) for obj in scene.objects if obj.type=="MESH" and stable(obj) in objects)
    collisions={oid:count for oid,count in repeated.items() if count>1}
    south=min(float(world_vertices(obj)[:,1].min()) for obj in objects.values())
    boundary={"new_geometry_min_y_m":south,"responsibility_min_y_m":CAMPUS_Y_MIN,"overlapping_component_ids":collisions,
              "passed":south>=CAMPUS_Y_MIN-.00005 and not collisions}
    return {"passed":walks["passed"] and arch["passed"] and city["passed"] and boundary["passed"],
            "reference":"V01 local EPSG:32649 / EGM2008 display","boundary":boundary,
            "components":len(objects),"baseline_interface":reference,"walk":walks,"gate":arch,"layering":city}
