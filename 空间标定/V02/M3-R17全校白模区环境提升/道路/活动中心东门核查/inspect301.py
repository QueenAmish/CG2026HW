"""Extract the signed 301 exterior and the adjoining public ground for a local review."""

from hashlib import file_digest
import gzip
import json
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
WORK = HERE / "工作"
BUILDING = STAGE / "实景精修/装配/实网格/000295.blend"
PACKED_INDEX = STAGE / "实景精修/装配/构件定位/000295.json.gz"
ENVIRONMENT = STAGE / "工作/精修/根土和花境.blend"
ENVIRONMENT_INDEX = STAGE / "工作/环境构件索引.json.gz"
OUT = "R17_Out_000295"
EAST_TILES = {"CAMPUS/TERRAIN/2/-1/0", "CAMPUS/TERRAIN/2/-1/1"}
GROUND_BOUNDS = (570., -47., 608., -13.)
PROFILES = (9., 10.7, 12.5, 14., 14.8, 15.6, 17.4, 19.8, 20.6, 21.2, 23., 25., 27.5, 30.)
TRACKED = (
    "L1.floor.00", "site.foundation.shoe", "site.east.", "L1.east.",
    "L1.entrance", "L1.south.terrace", "L1.EAST", "L1.portal", "site.south_terrace",
)
AXES = {
    "origin": (537.4, -16.35),
    "east": (0.9945218953682733, 0.10452846326765347),
    "south": (0.10452846326765347, -0.9945218953682733),
}


def world_xy(u, s):
    return tuple(AXES["origin"][i] + u * AXES["east"][i] + s * AXES["south"][i] for i in range(2))


def us(x, y):
    delta = (x - AXES["origin"][0], y - AXES["origin"][1])
    return tuple(sum(delta[i] * AXES[axis][i] for i in range(2)) for axis in ("east", "south"))


def overlaps(bounds, area):
    low, high = bounds
    return low[0] < area[2] and high[0] > area[0] and low[1] < area[3] and high[1] > area[1]


def identifier(obj):
    return str(obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id") or obj.name)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read_gz(path):
    with gzip.open(path, "rt", encoding="utf8") as stream:
        return json.load(stream)


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def append_scope(scene):
    with bpy.data.libraries.load(str(BUILDING), link=False) as (available, selected):
        if OUT not in available.collections:
            raise ValueError("Missing the signed exterior collection")
        selected.collections = [OUT]
    exterior = selected.collections[0]
    scene.collection.children.link(exterior)
    source_records = read_gz(ENVIRONMENT_INDEX)
    records = [row for row in source_records if row["visible"] and row.get("bounds")
               and overlaps(row["bounds"], GROUND_BOUNDS) and (
                   row["id"] in EAST_TILES or row["id"].startswith(("CAMPUS/PAVE/", "CAMPUS/OPEN/",
                   "SYSU-SC/B3A-01/walk", "SYSU-SC/B3A-01/square", "SYSU-SC/B3A-01/curb"))
                   or row["name"].startswith("路面实景 · 园东路"))]
    names = {row["name"] for row in records}
    with bpy.data.libraries.load(str(ENVIRONMENT), link=False) as (available, selected):
        selected.objects = [name for name in available.objects if name in names]
    public = bpy.data.collections.new("301 Local Public Ground · read-only copies")
    scene.collection.children.link(public)
    for obj in selected.objects:
        public.objects.link(obj)
    if not EAST_TILES <= {identifier(obj) for obj in public.objects if not obj.hide_render}:
        raise ValueError("Missing one of the actual public tiles")
    scene.view_layers[0].update()
    return exterior, public


def cut_public(obj, bbox):
    """Build a BVH of exact nearby triangles, retaining the source polygon IDs."""
    world = obj.matrix_world
    points = [world @ v.co for v in obj.data.vertices]
    obj.data.calc_loop_triangles()
    faces, polygons = [], []
    for triangle in obj.data.loop_triangles:
        pp = [points[i] for i in triangle.vertices]
        if (max(p.x for p in pp) < bbox[0] or min(p.x for p in pp) > bbox[2]
                or max(p.y for p in pp) < bbox[1] or min(p.y for p in pp) > bbox[3]):
            continue
        faces.append(tuple(triangle.vertices))
        polygons.append(triangle.polygon_index)
    if not faces:
        return None
    indices = sorted({i for face in faces for i in face})
    mapping = {old: new for new, old in enumerate(indices)}
    vertices = [points[i] for i in indices]
    triangles = [tuple(mapping[i] for i in face) for face in faces]
    return vertices, triangles, polygons


def read_components(exterior):
    lookup = {obj.name: obj for obj in exterior.all_objects if obj.type == "MESH"}
    components = {}
    for cid, role, name, vertex_start, vertex_count, face_start, face_count, room in read_gz(PACKED_INDEX)["parts"][OUT]:
        obj = lookup[name]
        world, mesh = obj.matrix_world, obj.data
        polygons = mesh.polygons[face_start:face_start + face_count]
        points = [world @ vertex.co for vertex in mesh.vertices[vertex_start:vertex_start + vertex_count]]
        low = [min(v[i] for v in points) for i in range(3)]
        high = [max(v[i] for v in points) for i in range(3)]
        if not overlaps((low, high), GROUND_BOUNDS) or high[2] < 13.3:
            continue
        if low[2] > 17.5 and not cid.startswith(TRACKED):
            continue
        faces = [tuple(index - vertex_start for index in face.vertices) for face in polygons]
        if min(i for face in faces for i in face) < 0 or max(i for face in faces for i in face) >= len(points):
            raise ValueError(f"Face span differs from the signed packing index for {cid}")
        components[cid] = (points, faces, role, [face.material_index for face in polygons], [low, high])
    return components


def derive_report(exterior, public):
    components = read_components(exterior)
    built = {name: BVHTree.FromPolygons(row[0], row[1]) for name, row in components.items()}
    ground, terrain_triangles = {}, {}
    for obj in public.objects:
        if obj.type != "MESH" or obj.hide_render or not (clip := cut_public(obj, GROUND_BOUNDS)):
            continue
        vertices, triangles, polygons = clip
        tree = BVHTree.FromPolygons(vertices, triangles, all_triangles=True)
        terrain_triangles[identifier(obj)] = {
            "vertices": [[*us(v.x, v.y), v.z] for v in vertices], "triangles": triangles,
            "slots": [obj.data.polygons[j].material_index for j in polygons],
            "codes": [obj.data.attributes["source_surface_code"].data[j].value for j in polygons]
            if "source_surface_code" in obj.data.attributes else None,
            "slots_from_saved_data": [slot.material.name if slot.material else None for slot in obj.material_slots],
        }
        ground[identifier(obj)] = (obj, tree, polygons)
    surfaces = {}
    for s in PROFILES:
        section = []
        for ui in range(370, 611):
            u = ui / 10.
            x, y = world_xy(u, s)
            origin = Vector((x, y, 16.28))
            bearing = []
            for cid, (obj, tree, polygons) in ground.items():
                where, normal, face, _ = tree.ray_cast(origin, Vector((0., 0., -1.)), 2.0)
                if where is not None and normal.z > .1:
                    attr = obj.data.attributes.get("source_surface_code")
                    code = attr.data[polygons[face]].value if attr else None
                    bearing.append((cid, round(where.z, 5), code))
            for cid, tree in built.items():
                where, normal, face, _ = tree.ray_cast(origin, Vector((0., 0., -1.)), 2.0)
                if where is not None and normal.z > .1:
                    bearing.append((cid, round(where.z, 5), None))
            if bearing:
                section.append((u, bearing))
        surfaces[str(s)] = section
    return {
        "axes": AXES,
        "sources": {str(path.relative_to(STAGE)): sha(path) for path in (BUILDING, PACKED_INDEX, ENVIRONMENT)},
        "wear": {"scene": "signed exterior + latest saved public mesh, no complete campus loaded"},
        "public": terrain_triangles,
        "components": {cid: {"vertices": [[*us(v.x, v.y), v.z] for v in row[0]], "faces": row[1],
                             "role": row[2], "slots": row[3], "bounds_xy_z": row[4]}
                       for cid, row in components.items()},
        "sections": surfaces,
    }


def main():
    WORK.mkdir(exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.threads_mode, scene.render.threads = "FIXED", 3
    exterior, public = append_scope(scene)
    report = derive_report(exterior, public)
    with gzip.open(WORK / "东门签位网格与截面.json.gz", "wt", encoding="utf8") as stream:
        json.dump(report, stream, ensure_ascii=False, separators=(",", ":"))
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(WORK / "签名外壳与原地表.blend"), compress=True)
    print("301_EXTRACTED", len(report["components"]), len(report["public"]), flush=True)


if __name__ == "__main__":
    main()
