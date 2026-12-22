"""Read the visible site and physical paving at their saved V01 coordinates."""

from collections import defaultdict
import json
import math
from pathlib import Path

from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
INDEX = V02 / "M3-核心区步行接合R09" / "冻结空间索引.json"
PRIMARY = "R11/SITE/GROUND/359-BASEMENT-CLIP"
SOFT = frozenset({0, 4, 5, 10, 13, 19, 31, 42, 46, 52, 71, 99, 120, 130, 142, 143})
EDGE_DAMP = frozenset({4, 143})
WET_LIMIT = 8.704


def world_vertices(obj):
    raw = np.empty(len(obj.data.vertices)*3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", raw)
    matrix = np.asarray(obj.matrix_world)
    return raw.reshape(-1, 3).astype(np.float64) @ matrix[:3, :3].T + matrix[:3, 3]


def triangles(obj):
    obj.data.calc_loop_triangles()
    faces = np.empty(3*len(obj.data.loop_triangles), dtype=np.int32)
    obj.data.loop_triangles.foreach_get("vertices", faces)
    return faces.reshape(-1, 3)


def bvh(xyz, faces):
    return BVHTree.FromPolygons(xyz.tolist(), faces.tolist(), all_triangles=True)


def material_indices(obj, attr):
    values = np.empty(len(obj.data.polygons), dtype=np.int32)
    attr.foreach_get("value", values)
    if len(values) == len(obj.data.loop_triangles):
        return values
    owners = np.empty(len(obj.data.loop_triangles), dtype=np.int32)
    obj.data.loop_triangles.foreach_get("polygon_index", owners)
    return values[owners]


def contains(x,y,ring):
    inside = False
    ax,ay = ring[-1]
    for bx,by in ring:
        if (ay > y) != (by > y) and x < ax+(bx-ax)*(y-ay)/(by-ay):
            inside = not inside
        ax,ay = bx,by
    return inside


def range_xy(vertices):
    return (*vertices[:,:2].min(0), *vertices[:,:2].max(0))


def covers(bounds,x,y):
    minx,miny,maxx,maxy = bounds
    return minx <= x <= maxx and miny <= y <= maxy


def component(obj):
    return str(obj.get("component_id") or "")


class Surface:
    def __init__(self, obj, with_codes=False, assumed_code=0):
        p, f = world_vertices(obj), triangles(obj)
        self.identity = component(obj)
        self.bounds = range_xy(p)
        self.tree = bvh(p, f)
        self.codes = material_indices(obj, obj.data.attributes["source_surface_code"].data) if with_codes else None
        self.assumed_code = assumed_code

    def below(self,x,y,z=65.0):
        if not covers(self.bounds,x,y):
            return None
        point, normal, i, _ = self.tree.ray_cast((x,y,z),(0,0,-1),90)
        if point is None:
            return None
        code = int(self.codes[i]) if self.codes is not None else self.assumed_code
        return (float(point.z), normal, code, self.identity)


def collect_bounds(scene):
    actual_tops = defaultdict(float)
    for obj in scene.objects:
        pid = obj.get("part_id")
        if not pid or obj.type != "MESH" or obj.hide_render or obj.get("role") not in (
            "roof", "wall", "parapet", "building", "slab", "significant_structure"
        ):
            continue
        top = max((obj.matrix_world @ Vector(p)).z for p in obj.bound_box)
        actual_tops[pid] = max(actual_tops[pid], float(top))
    shape_rows = json.loads(INDEX.read_text(encoding="utf-8-sig"))["mass_outlines"]
    result = []
    for obj in shape_rows:
        geo = obj["shape"]
        outline = geo["coordinates"] if geo["type"] == "MultiPolygon" else [geo["coordinates"]]
        for face in outline:
            boundary = face[0]
            bounds = range_xy(np.asarray(boundary))
            if bounds[2]<145 or bounds[0]>477 or bounds[3]<269 or bounds[1]>428:
                continue
            result.append((bounds, boundary, actual_tops.get(obj["part_id"], 44.)))
    return result


def is_hard(obj):
    cid = component(obj)
    if (obj.data.attributes.get("source_surface_code") is not None or
        cid == "R11.SHORE.north.regraded-legacy-earth" or
        cid.startswith(("R11.SHORE.soft.", "R10.GARDEN.shore.herbs"))):
        return False
    for prefix in (
        "R11/PAVING/", "R12/PAVING/", "R12/ROAD/", "R11.STREET.MARKS.", "R11.STREET.CURB.",
        "R11/GYM369/EDGE/", "R11.SHORE.north.", "R11.SHORE.south.", "R12.386.lake.",
        "R10.GARDEN.shore.", "R10.GARDEN.road.", "R10.GARDEN.pavilion.terrace.",
        "R10/INNER386/踏石", "court.planting_kerb.", "R10.GARDEN.pavilion.plinth"
    ):
        if cid.startswith(prefix):
            return True
    if cid.startswith(("west-walk", "west-step", "west-deck", "north-fan-steps", "north-arcade-platform",
                       "south-steps", "south-entrance-platform", "south-porch-slab", "369-S-planting-beds")):
        return True
    part = str(obj.get("part_id",""))
    return (obj.get("walk_role") == "support" and
            part.endswith(("000274","000278","000286","000287")) and
            any(h in cid for h in ("ramp","platform","step","sidewalk","portico","stair","threshold")))


class Site:
    def __init__(self, scene):
        self.ground, self.court = [], []
        self.earth = None
        self.lake = None
        self.protected = []
        self.buildings = collect_bounds(scene)
        positions, faces = [], []
        offset = 0
        for o in scene.objects:
            if o.type != "MESH" or o.hide_render or len(o.data.polygons)==0:
                continue
            cid = component(o)
            if o.data.attributes.get("source_surface_code") is not None and (
                    cid.startswith(("R12/SITE/GROUND", "R11/SITE/GROUND")) or cid=="R10/SITE/GROUND"):
                self.ground.append(Surface(o, with_codes=True))
            elif cid == "R11.SHORE.north.regraded-legacy-earth":
                self.earth = Surface(o, assumed_code=142)
            elif cid == "R10/LAKE/BED":
                self.lake = Surface(o)
            elif cid.startswith("court.planting_bed."):
                self.court.append(Surface(o, assumed_code=142))
            if is_hard(o):
                p, f = world_vertices(o), triangles(o)
                bounds = range_xy(p)
                if bounds[2]<145 or bounds[0]>477 or bounds[3]<269 or bounds[1]>428:
                    continue
                positions.append(p)
                faces.append(f+offset)
                offset += len(p)
                self.protected.append((cid,len(f)))
        ranks = {"R12/SITE/":0, "R11/SITE/":1, "R10/SITE/":2}
        self.ground.sort(key=lambda q:ranks.get(q.identity[:9],8))
        if not self.ground or not self.court or not faces or not self.lake:
            raise ValueError("R12 栽植需见保存场地、内院土床和实际硬铺。")
        self.hard = bvh(np.vstack(positions), np.vstack(faces))
        self.cache = {}

    def building(self, x,y,z=None):
        return any(covers(b,x,y) and (z is None or z < top+.28) and contains(x,y,p)
                   for b,p,top in self.buildings)

    def ground_at(self, x,y, court=False):
        key = round(x,4),round(y,4),court
        if key in self.cache:
            return self.cache[key]
        rows = self.court if court else self.ground
        hit = next((value for s in rows if (value := s.below(x,y)) is not None),None)
        if not court and hit and hit[2] in SOFT and self.earth:
            covered = self.earth.below(x,y)
            if covered and hit[0]+.008 < covered[0] < hit[0]+1.1:
                hit = covered
        self.cache[key] = hit
        return hit

    def hard_at(self,x,y,z):
        sample, _, _, _ = self.hard.ray_cast((x,y,z+6.), (0,0,-1), 6.028)
        return sample is not None

    def soft_point(self,x,y,court=False):
        base = self.ground_at(x,y,court)
        if base is None or base[2] not in SOFT or base[1].z < .63:
            return None
        if not court and (base[0] < WET_LIMIT or base[2] in EDGE_DAMP) and self.lake.below(x,y) is not None:
            return None
        if (not court and self.building(x,y)) or self.hard_at(x,y,base[0]):
            return None
        return base

    def footing(self,x,y,reach,court=False,footing_slope=None):
        base = self.soft_point(x,y,court)
        if base is None or (footing_slope is not None and base[1].z<footing_slope):
            return None
        if reach:
            for s in range(12):
                bearing = s*math.tau/12
                probe = self.soft_point(x+reach*math.cos(bearing),y+reach*math.sin(bearing),court)
                if probe is None or abs(probe[0]-base[0])>max(.21,reach*.76):
                    return None
        return base

    def plant_stem(self,x,y,z):
        hit, _, _, _ = self.hard.ray_cast((x,y,z+.50),(0,0,-1),.56)
        return hit is None
