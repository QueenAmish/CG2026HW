"""Locate saved Martin Hall tube pairs, structural bearings and stair landing wall faces."""

from dataclasses import dataclass
import gzip
import json
from pathlib import Path

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CODE = "000004"
INDEX = ROOT/"实景精修/装配/构件定位/000004.json.gz"
RAW = ROOT/"实景精修/建筑/材质库/000004.blend"
PACKED = ROOT/"实景精修/装配/实网格/000004.blend"
BUILDING = ROOT.parent/"全校高精度白模/批次01/000004_马丁堂"
PRIMARY = ("L1.S04","L1.N04","L2.N04","L1.S03","L2.S03")
OPTIONAL = ("L1.N01","L3.N02","L3.N03","L3.N05")
STAIR = {
    "L1.S03": {"landing":22.90,"light":24.16,"target":"interior.L1.south.divider2"},
    "L2.S03": {"landing":26.73,"light":27.99,"target":"interior.L2.south.divider2"},
}


def json_file(path):
    if path.suffix==".gz":
        with gzip.open(path,"rt",encoding="utf-8-sig") as stream:
            return json.load(stream)
    return json.loads(path.read_text(encoding="utf-8-sig"))


BASIS = json_file(BUILDING/"model.json")["basis"]
ORIGIN = Vector((*BASIS["origin_xy"],0.))
U = Vector((*BASIS["local_east"],0.))
V = Vector((*BASIS["local_north"],0.))
UP = Vector((0.,0.,1.))


def local(point):
    delta = point-ORIGIN
    return Vector((delta.dot(U),delta.dot(V),point.z))


def world(x,y,z):
    return ORIGIN+U*x+V*y+UP*z


def simple(point):
    return [round(float(v),6) for v in point]


@dataclass(frozen=True)
class Span:
    object: object
    face: int
    faces: int
    vertex: int
    vertices: int


def component_index(scene,index_path):
    raw = bpy.data.collections.get(f"Interior_{CODE}")
    packed = bpy.data.collections.get(f"R17_In_{CODE}")
    names = {obj.name for obj in scene.objects}
    if raw and any(obj.name in names for obj in raw.all_objects):
        results = {obj.get("component_id",obj.name):Span(obj,0,len(obj.data.polygons),0,len(obj.data.vertices))
                   for obj in scene.objects if obj.type=="MESH" and not obj.hide_render}
        return "editable",results
    if not packed or not any(obj.name in names for obj in packed.all_objects):
        return "absent",{}

    ref = json_file(index_path)
    if not ref["part_id"].endswith(CODE):
        raise ValueError("Martin Hall component map required")
    results = {}
    for values in ref["parts"].values():
        for item in values:
            r = dict(zip(ref["columns"],item,strict=True))
            obj = scene.objects.get(r["mesh"])
            if not obj or obj.type!="MESH" or obj.hide_render:
                continue
            f,n,v,m = (r[key] for key in ("face_start","face_count","vertex_start","vertex_count"))
            if not (0<=f<=f+n<=len(obj.data.polygons) and 0<=v<=v+m<=len(obj.data.vertices)):
                raise ValueError(f"Martin Hall component map has a mismatched range: {r['component_id']}")
            results[r["component_id"]] = Span(obj,f,n,v,m)
    return "packed",results


def tubes(span):
    parents = {}

    def find(k):
        while parents[k]!=k:
            parents[k] = parents[parents[k]]
            k=parents[k]
        return k

    for face in span.object.data.polygons[span.face:span.face+span.faces]:
        indices = list(face.vertices)
        for k in indices:
            if not span.vertex<=k<span.vertex+span.vertices:
                raise ValueError("A tube face has inconsistent vertex ownership")
            parents.setdefault(k,k)
        for k in indices[1:]:
            parents[find(k)] = find(indices[0])
    components = {}
    for key in parents:
        at = local(span.object.matrix_world@span.object.data.vertices[key].co)
        components.setdefault(find(key),[]).append(at)
    outputs = []
    for pts in components.values():
        b = [Vector((f(p.x for p in pts),f(p.y for p in pts),f(p.z for p in pts))) for f in (min,max)]
        a,c = b
        span_m = c-a
        if not (len(pts)==22 and .65<span_m.x<2.52 and .027<span_m.y<.036 and .027<span_m.z<.036):
            raise ValueError(f"Existing Martin Hall lamp shape changed: extent {simple(span_m)}")
        outputs.append({"bounds":b,"center":(a+c)/2.,"r":span_m.y/2.})
    order = sorted(outputs,key=lambda t:t["center"].y)
    assert len(order)%2==0
    result = []
    for a,b in zip(order[::2],order[1::2],strict=True):
        left,right = a["center"],b["center"]
        if not (.055<right.y-left.y<.073 and abs(left.z-right.z)<.002 and abs(left.x-right.x)<.002):
            raise ValueError("Original Martin Hall tube pair is out of alignment")
        result.append((a,b))
    return result


def hit(scene,origin,direction,limit):
    deps = bpy.context.evaluated_depsgraph_get()
    at = origin.copy()
    remaining = limit
    for _ in range(18):
        result,p,n,face,obj,_ = scene.ray_cast(deps,at,direction,distance=remaining)
        if not result:
            break
        at = p+direction*.001
        remaining = limit-(at-origin).length
        if remaining<=0:
            break
        if not obj.hide_render and not obj.get("r171_martin_lighting_piece"):
            return obj,face,p,n
    return None


def belongs(record,span):
    if not record or not span:
        return False
    return record[0].name==span.object.name and span.face<=record[1]<span.face+span.faces


def tube_support(scene,paired,housing):
    room_center = (paired[0]["center"]+paired[1]["center"])/2.
    first,last = paired[0]["bounds"]
    points = []
    for k in (.23,.77):
        x = first.x+(last.x-first.x)*k
        hold = hit(scene,world(x,room_center.y,room_center.z-.045),UP,.16)
        if not belongs(hold,housing):
            raise ValueError("The saved tubes do not seat into their fixture housing")
        z_housing = max(local(housing.object.matrix_world@housing.object.data.vertices[i].co).z
                        for i in range(housing.vertex,housing.vertex+housing.vertices))
        ceiling = hit(scene,world(x,room_center.y,z_housing+.001),UP,.19)
        if not ceiling or abs(ceiling[3].z)<.85:
            raise ValueError("The saved lighting housing has no structural bearing overhead")
        points.append({"local_xy": [x,room_center.y],"housing_top":z_housing,"structural_underside":ceiling[2].z,
                       "structural_face":ceiling[1],"structural_mesh":ceiling[0].name,
                       "housing_face":hold[1],"housing_surface_z":hold[2].z})
    floor = hit(scene,world(room_center.x,room_center.y,room_center.z-.053),-UP,6.)
    if not floor or not 1.7<(room_center.z-floor[2].z)<4.3:
        raise ValueError("The proposed Martin Hall fixture points through a ceiling or into the next layer")
    return {"supports":points,"below_mesh":floor[0].name,"clear_down_m":room_center.z-floor[2].z}


def stair_support(scene,spans,room):
    row = STAIR[room]
    landing = hit(scene,world(-7.14,3.11,row["landing"]+.24),-UP,.55)
    if not landing or abs(landing[2].z-row["landing"])>.012:
        raise ValueError(f"Expected the actual Martin Hall midpoint landing at {room}")
    mount = hit(scene,world(-6.32,3.11,row["light"]),U,.7)
    if not belongs(mount,spans.get(row["target"])) or mount[3].dot(-U)<.95:
        raise ValueError(f"Expected a confirmed west stair wall, not an exterior opening: {room}")
    tread = hit(scene,world(-9.42,5.55,row["landing"]-.11),-UP,1.75)
    lower = room.split(".",1)[0]
    if not belongs(tread,spans.get(f"interior.{lower}.stairs.upward.stone")):
        raise ValueError(f"No saved west stair tread in the proposed light path {room}")
    corners = []
    for dy,dz in ((-.11,-.073),(.11,-.073),(-.11,.073),(.11,.073)):
        corner = hit(scene,world(-6.32,3.11+dy,row["light"]+dz),U,.70)
        if not belongs(corner,spans[row["target"]]):
            raise ValueError("A stair light plate corner misses its wall support")
        corners.append(simple(corner[2]))
    return {"wall":row["target"],"wall_face":mount[1],"world_center":simple(mount[2]),"wall_normal":simple(mount[3]),
            "corner_supports":corners,"landing_z":landing[2].z,"landing_world":simple(landing[2]),
            "aim_tread_world":simple(tread[2]),
            "source_kind":"inventoried stair lacks a native fixture; wall-mounted design estimate"}
