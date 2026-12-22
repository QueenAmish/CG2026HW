"""Refine low vegetation and the photographed high trees on the saved site."""

from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector, Quaternion
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plants_geometry import FAMILIES, UP, bark, instance_family, make_tree, shoots_on_points
from site_support import Site, SOFT

REVISION = "R12-SONGYUAN-VEGETATION-01"
PREFIX = "R12/PLANT/"
BASELINE_SHA = "5e0dcf37e5111f809549be6382dc8a084b479544c30c968790c48c679b48fa54"
KINDS = ("shrub","shelter","fern","sedge","broad","litter","twig")
WOODY = {"shrub","shelter"}
SETTINGS = {
    "shrub":(.68,1.16,.80,1.04),
    "shelter":(.66,1.06,.76,.98),
    "fern":(.70,1.36,.80,1.21),
    "sedge":(.66,1.18,.63,1.07),
    "broad":(.72,1.47,.76,1.20),
    "litter":(.68,1.31,.56,1.0),
    "mulch":(.62,1.10,.77,1.24),
    "twig":(.78,1.35,.67,1.11),
}
OPEN_SPACE = (
    (331.27,368.95,6.8,2.80,.38),
    (344.75,356.40,8.7,4.0,.50),
    (334.,401.7,22.0,9.0,.56),
    (393.6,284.6,13.0,3.65,.44),
    (415.5,288.80,9.0,1.84,.54),
    (292.3,339.9,7.4,4.1,.39),
)


def load(name):
    return json.loads((HERE / name).read_text(encoding="utf-8-sig"))


def mark(obj,cid,kind,part,source,state="inferred",entity=None):
    obj["component_id"] = cid
    obj["entity_id"] = entity or cid
    obj["part_id"] = "SYSU-SC-R12-VEGETATION/"+part
    obj["geometry_revision"] = REVISION
    obj["plant_form"] = kind
    obj["evidence_state"] = state
    obj["source_ids"] = source


def root_id(obj):
    return str(obj.get("id") or obj.get("component_id") or "")


def original_roots(scene):
    return {root_id(o):o for o in scene.objects if o.type=="EMPTY" and o.parent is None
            and root_id(o).startswith(("R10-T-","R10-U-","R10-BUFFER","R11-PL-SA-"))}


class Neighborhood:
    def __init__(self,cell=2.):
        self.cell=cell
        self.chunks=defaultdict(list)

    def index(self,x,y):
        return math.floor(x/self.cell),math.floor(y/self.cell)

    def add(self,x,y,value):
        self.chunks[self.index(x,y)].append((x,y,value))

    def nearby(self,x,y,distance):
        xx0,yy0 = self.index(x-distance,y-distance)
        xx1,yy1 = self.index(x+distance,y+distance)
        for i in range(xx0,xx1+1):
            for j in range(yy0,yy1+1):
                yield from self.chunks.get((i,j), ())


def current_tree_map(roots):
    spans = Neighborhood(7.)
    for obj in roots.values():
        if obj.hide_render or obj.get("form") in ("hedge","dark_hedge"):
            continue
        x,y,_=obj.matrix_world.translation
        diameter = float(obj.get("dbh_m",.27))
        height = float(obj.get("height_m",10.0))
        radius = max(1.75,min(5.4,.292*height))
        spans.add(x,y,(diameter,radius,height))
    return spans


def shade_at(spans,x,y):
    shadow = 0.
    for ax,ay,(dbh,reach,height) in spans.nearby(x,y,7.2):
        d = math.hypot(ax-x,ay-y)/(reach+1.2)
        if d<1:
            shadow += (1-d)*min(1.,height/9.)*(.68+dbh*.26)
    return min(1.0,shadow)


def thin_clear(spans,x,y,diameter):
    return all(math.hypot(ax-x,ay-y) > max(1.80,diameter*.90+old*1.2)
               for ax,ay,(old,reach,h) in spans.nearby(x,y,3.8))


def select_tree_site(site,spans,row,anchor=None):
    x,y = row["xy"]
    reach = max(.35,row["dbh"]*.83+.15)
    if anchor is not None:
        support = site.footing(x,y,reach)
        if support is None:
            # A directly read R11 tree may have wider basal roots than a young seedling.
            reach = max(.29,row["dbh"]*.60)
            support = site.footing(x,y,reach)
        return (x,y,support,reach) if support else None
    rng = random.Random(row["seed"]+19)
    phase = rng.uniform(0,math.tau)
    scan = [(x,y)]
    for radius in (.58,1.06,1.73,2.24):
        scan.extend((x+radius*math.cos(t*math.tau/15+phase),y+radius*math.sin(t*math.tau/15+phase)) for t in range(15))
    for a,b in scan:
        if not thin_clear(spans,a,b,row["dbh"]):
            continue
        support = site.footing(a,b,reach,footing_slope=.72)
        if support:
            return a,b,support,reach
    return None


def tree_rows(plan,roots):
    for i,(key,zone,xy,h,dbh,crown,habit,lean,bearing,source) in enumerate(plan["trees"]):
        yield dict(key=key,zone=zone,xy=xy,height=h,dbh=dbh,crown=crown,habit=habit,lean=lean,
                   bearing=bearing,source=source,seed=40957+8421*i,replace=None)
    for i,(key,h,dbh,crown,lean,bearing) in enumerate(plan["south_row"]):
        if key not in roots or roots[key].hide_render:
            continue
        o=roots[key]
        yield dict(key=f"SOUTH-{i+1:02d}",zone="CANTEEN",xy=tuple(o.matrix_world.translation.xy),
                   height=h,dbh=dbh,crown=crown,habit="gum",lean=lean,bearing=bearing,
                   source="ST-OPEN AIR24",seed=930154+5121*i,replace=key)
    key,h,dbh,crown,lean,bearing=plan["north_identity_candidate"]
    if key in roots and not roots[key].hide_render:
        o=roots[key]
        yield dict(key="NORTH-IRON-01",zone="NORTH",xy=tuple(o.matrix_world.translation.xy),
                   height=h,dbh=dbh,crown=crown,habit="iron",lean=lean,bearing=bearing,
                   source="LIB-IRON IRON-MORPH AIR24 ORTHO",seed=770463,replace=key)


def add_tree(site,spans,row,collection,assets,old):
    anchor = old.get(row["replace"])
    resolved = select_tree_site(site,spans,row,anchor)
    if resolved is None:
        return {"candidate":row["key"],"zone":row["zone"],"placed":False,"reason":"实体硬地、湖岸或旧树根距不足",
                "candidate_xy":list(row["xy"]),"would_replace":row["replace"]}
    x,y,sample,d = resolved
    z = sample[0]

    def ground(dx,dy):
        p = site.soft_point(x+dx,y+dy)
        return None if p is None else p[0]-z

    def clear(p,r):
        a, b, h = x+p.x,y+p.y,z+p.z
        for dx,dy in ((0,0),(r,0),(-r,0),(0,r),(0,-r)):
            xx,yy=a+dx,b+dy
            if site.building(xx,yy,h):
                return False
            terrain = site.ground_at(xx,yy)
            if terrain and h-terrain[0] < 2.47 and site.soft_point(xx,yy) is None:
                return False
        return True

    solid, form, points, pruned = make_tree(row,ground,clear)
    if form not in assets:
        assets[form] = instance_family(form)
    # Check the actual instance extrema as well. A shoot's axis can be clear even
    # when its lowest pinnae hang into a sloped walking surface.
    asset = assets[form]
    accepted = []
    trunk_xyz = np.asarray([x,y,z])
    for entry in points:
        base, i, axes, turn = entry
        orient = np.asarray(turn.to_matrix())
        p = (asset.points[i] * axes) @ orient.T + np.asarray(base) + trunk_xyz
        extrema = set(p.argmin(axis=0)) | set(p.argmax(axis=0))
        safe = True
        for j in extrema:
            xx,yy,zz = map(float,p[j])
            under = site.ground_at(xx,yy)
            if site.building(xx,yy,zz-.11) or (under and zz-under[0]<2.38 and site.soft_point(xx,yy) is None):
                safe = False
                break
        if safe:
            accepted.append(entry)
    pruned += len(points)-len(accepted)
    points = accepted
    if len(points)<70:
        return {"candidate":row["key"],"zone":row["zone"],"placed":False,"reason":"贴近建筑的冠枝净空不足",
                "candidate_xy":[x,y],"would_replace":row["replace"]}
    cid = PREFIX+row["zone"]+"/TREE-"+row["key"]
    root = bpy.data.objects.new(cid,None)
    collection.objects.link(root)
    root.location = (x,y,z)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = min(.43,row["dbh"]*.81)
    mark(root,cid,row["habit"],row["zone"],row["source"])
    root["r12_support_z"] = z
    root["r12_support_id"] = sample[3]
    root["r12_feet_radius_m"] = d
    root["dbh_m"] = row["dbh"]
    root["height_m"] = row["height"]
    root["crown_radii_m"] = row["crown"]
    root["identity_status"] = "documented locally, individual position inferred" if row["habit"]=="iron" else "inferred"
    root["replaced_root"] = row["replace"] or ""
    root["position_status"] = "inferred"
    stem_mat = "aged" if row["habit"]=="iron" else ("gum" if row["habit"]=="gum" else "young")
    stem = bpy.data.objects.new(cid+" · 可编辑主干与实枝",solid.mesh(cid+" · 木质枝网格",[bark(stem_mat)]))
    stem.parent = root
    collection.objects.link(stem)
    mark(stem,cid+".WOOD",row["habit"],row["zone"],row["source"],entity=cid)
    canopy = shoots_on_points(cid+" · 分层末端枝叶",points,assets[form].group)
    canopy.parent = root
    collection.objects.link(canopy)
    mark(canopy,cid+".CROWN",form,row["zone"],row["source"],entity=cid)
    if anchor is not None:
        for obj in [anchor,*anchor.children_recursive]:
            obj.hide_render=True
            obj.hide_viewport=True
    else:
        spans.add(x,y,(row["dbh"],max(row["crown"]),row["height"]))
    return {"component_id":cid,"zone":row["zone"],"placed":True,"xyz_m":[x,y,z],"support":sample[3],
            "support_code":sample[2],"root_radius_m":d,"height_estimate_m":row["height"],"dbh_m":row["dbh"],
            "crown_radii_estimate_m":row["crown"],"habit":row["habit"],"replaced":row["replace"],
            "lateral_shift_m":math.hypot(x-row["xy"][0],y-row["xy"][1]),"leafy_shoots":len(points),
            "clearance_pruned_segments_or_shoots":pruned,"source_ids":row["source"]}


def scatter_cells(rng):
    cells = []
    for i in range(rng.randint(4,7)):
        t = rng.uniform(0,math.tau)
        rad = rng.uniform(.15,.79)
        level = rng.uniform(.12,.35)
        cells.append((math.cos(t)*rad,math.sin(t)*rad,level))
    return cells


def ecological_position(patch,cells,rng,kind):
    _,_,(cx,cy),(rx,ry),degrees,*_ = patch
    # Most plants share small irregular microsites. The remainder are wider gaps and outliers.
    if rng.random() < (.94 if kind in ("fern","shelter","litter","mulch","twig") else .82):
        sx,sy,sd = rng.choice(cells)
        a,b = rng.gauss(sx,sd),rng.gauss(sy,sd*.77)
    else:
        a,b = rng.uniform(-1.,1.),rng.uniform(-1.,1.)
    t = math.radians(degrees)
    if a*a+b*b>1.0:
        return None
    return (cx+rx*a*math.cos(t)-ry*b*math.sin(t),cy+rx*a*math.sin(t)+ry*b*math.cos(t))


def open_limit(x,y,height):
    return all(height <= limit or ((x-a)/rx)**2+((y-b)/ry)**2>=1.0 for a,b,rx,ry,limit in OPEN_SPACE)


def slope_rotation(normal,heading):
    factor = UP.lerp(normal,.89)
    return (UP.rotation_difference(factor)*Quaternion(UP,heading)).to_euler()


def scatter_one(patch,kind,count,spans,site,spacing,asset,cells,seed):
    rng = random.Random(seed)
    zname = patch[1]
    court = zname=="COURT"
    result = []
    low,high,zlo,zhi = SETTINGS[kind]
    if zname in ("ALUMNI","GYM","CANTEEN") and kind not in ("litter","mulch","twig"):
        high*=.89
        zhi*=.90
    for _ in range(max(count*18,100)):
        if len(result)==count:
            break
        p = ecological_position(patch,cells,rng,kind)
        if p is None:
            continue
        x,y = p
        v = rng.randrange(len(asset.width))
        shade = 1. if court else shade_at(spans,x,y)
        if kind in ("shelter","fern") and rng.random() > .54+.44*shade:
            continue
        if kind=="sedge" and rng.random()>.97-.33*shade:
            continue
        scale = rng.uniform(low,high)
        axes = (scale,scale*rng.uniform(.84,1.13),scale*rng.uniform(zlo,zhi))
        height = asset.height[v]*axes[2]
        if not open_limit(x,y,height):
            continue
        radius = asset.width[v]*max(axes[:2])
        margin = .12 if kind in WOODY else (.072 if kind in ("fern","broad","sedge") else .034)
        span = radius+margin
        if kind in ("litter","mulch","twig"):
            span = max(radius,.88*radius+height)+margin
        minimum = max(.040, radius*(.64 if kind in WOODY else .51))
        if any(math.hypot(x-ax,y-ay) < minimum+gap for ax,ay,gap in spacing.nearby(x,y,2.25)):
            continue
        if any(math.hypot(x-ax,y-ay)<.69*dbh+.055 for ax,ay,(dbh,r,h) in spans.nearby(x,y,1.5)):
            continue
        support = site.footing(x,y,span,court,footing_slope=.78 if kind in ("litter","mulch","twig") else .67)
        if support is None:
            continue
        z = support[0] - .0015
        heading = rng.uniform(-math.pi,math.pi)
        angle = slope_rotation(support[1],heading) if kind in ("litter","mulch","twig") else (0.,0.,heading)
        spacing.add(x,y,minimum)
        result.append(((x,y,z),v,axes,angle,span,support[0],support[2]))
    return result


def place_understory(site,plan,spans,collections,assets):
    space = {k:Neighborhood() for k in KINDS}
    space["shelter"]=space["shrub"]
    batches = defaultdict(list)
    notes = []
    for j,patch in enumerate(plan["patches"]):
        key,zone,_,_,_,*counts=patch
        rng = random.Random(80595+3941*j)
        cells = scatter_cells(rng)
        stats = {"patch":key,"zone":zone,"center_xy":patch[2],"areas_radius_m":patch[3],"accepted":{},
                 "capacity_from_local_shade_and_routes":dict(zip(KINDS,counts,strict=True))}
        for i,(kind,count) in enumerate(zip(KINDS,counts,strict=True)):
            if count==0:
                continue
            if kind not in assets:
                assets[kind]=instance_family(kind)
            chosen = scatter_one(patch,kind,count,spans,site,space[kind],assets[kind],cells,60879+9293*j+177*i)
            batches[zone,kind].extend(chosen)
            stats["accepted"][kind] = len(chosen)
        notes.append(stats)
    asset = assets["mulch"]=instance_family("mulch")
    fallen = Neighborhood()
    for j,(key,zone,xy,radius,bearing,count) in enumerate(plan["litter_pockets"]):
        patch=(key,zone,xy,radius,bearing)
        seed=483001+j*511
        cells=scatter_cells(random.Random(seed))
        chosen=scatter_one(patch,"mulch",count,spans,site,fallen,asset,cells,seed+227)
        batches[zone,"mulch"].extend(chosen)
        notes.append({"patch":key,"zone":zone,"center_xy":xy,"areas_radius_m":radius,
                      "accepted":{"mulch":len(chosen)},"capacity_from_local_shade_and_routes":{"mulch":count}})
    totals = Counter()
    for (zone,kind),points in batches.items():
        if not points:
            continue
        identity=PREFIX+zone+"/"+kind.upper()
        target=shoots_on_points(identity+" · "+FAMILIES[kind][0],[a[:4] for a in points],assets[kind].group)
        collections[zone].objects.link(target)
        mark(target,identity,kind,zone,plan["zones"][zone][1])
        target["r12_court_bed_support"] = zone=="COURT"
        target["r12_instance_count"]=len(points)
        for key,datatype,i in (("r12_protection_radius","FLOAT",4),("r12_support_z","FLOAT",5),("r12_support_code","INT",6)):
            attr=target.data.attributes.new(key,datatype,"POINT")
            attr.data.foreach_set("value",[t[i] for t in points])
        totals[kind]+=len(points)
    return notes,dict(totals)


def apply(scene):
    recorded = scene.get("r12_plants_receipt")
    if recorded:
        return json.loads(recorded)
    if not scene.get("r11_plants_revision") or not any(str(o.get("component_id","")).startswith("R11/PAVING/") for o in scene.objects):
        raise ValueError("植被深化须在 R11 最终树草和铺石已有实体之后运行。")
    plan = load("planting_areas.json")
    parent = bpy.data.collections.new("R12 · 松园湖乔木与林下")
    parent["geometry_revision"]=REVISION
    parent["model_state"]="mapped ecological planting"
    scene.collection.children.link(parent)
    collections = {}
    for zone,(name,src) in plan["zones"].items():
        col=bpy.data.collections.new("R12 · "+name)
        col["source_ids"]=src
        parent.children.link(col)
        collections[zone]=col
    site = Site(scene)
    old = original_roots(scene)
    spans = current_tree_map(old)
    assets = {}
    rows = [add_tree(site,spans,row,collections[row["zone"]],assets,old)
            for row in tree_rows(plan,old)]
    notes, totals = place_understory(site,plan,spans,collections,assets)
    bpy.context.view_layer.update()
    receipt = {
        "revision":REVISION, "baseline_expected_sha256":BASELINE_SHA, "support_ids":[s.identity for s in site.ground],
        "hard_components_considered":len(site.protected),"hard_triangles_considered":sum(n for _,n in site.protected),
        "trees":rows,"instances_by_kind":totals, "placement_cells":notes,
        "prototype_variants":{k:len(a.width) for k,a in assets.items()},
        "prototype_faces":{k:sum(a.count_faces) for k,a in assets.items()},
    }
    scene["r12_plants_receipt"]=json.dumps(receipt,ensure_ascii=False,allow_nan=False)
    return receipt
