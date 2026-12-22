"""Coordinate frame and mesh primitives for Science Park Building B."""
import gzip
import json
import math
from collections import defaultdict
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt


ROOT = Path(__file__).resolve().parent
INPUT = json.loads((ROOT / "campus_input.json").read_text(encoding="utf-8"))
SCHEME = json.loads((ROOT / "骨架尺度与坐标.json").read_text(encoding="utf-8"))
TERRAIN = json.loads(gzip.decompress((ROOT / INPUT["context_terrain"]).read_bytes()))
LENGTH = SCHEME["axis_length_m"]
SW = SCHEME["world_origin_sw"]
EAST = SCHEME["east_u_dir"]
NORTH = SCHEME["north_v_dir"]
EAST_CORE = 64.20
SOUTH_CORRIDOR = 10.25
NORTH_CORRIDOR = 12.26
LEVELS = SCHEME["levels_display_z_m"]
ORDER = list(LEVELS)
TYP = SCHEME["level_10_display_boundary_uv_m"]
CROWN = SCHEME["crown_display_z_m"]
ROOF = LEVELS["RF"]
EAST_TERRACES = {"L07", "L10", "L13", "L16"}
SOUTH_FACADE_RANGE = SCHEME["south_concrete_grid_u_m"]
UPPER_RECESS = SCHEME["upper_recess_u_m"]
GROUND = [
    (0., .10), (9.1, .10), (9.1, .40), (13.7, .40),
    (13.7, .76), (68.75, .76), (68.75, 1.20), (80.95, 1.20),
    (LENGTH, 2.72), (LENGTH, 20.43), (64.45, 20.43),
    (64.45, 22.92), (0., 26.42), (0., 12.25),
    (1.1, 12.25), (1.1, 10.20), (0., 10.20),
]
PODIUM = [
    (0., 0.), (9.15, 0.), (9.15, 1.6), (13.7, 1.6),
    (13.7, .56), (68.75, .56), (68.75, 1.42), (80.95, 1.42),
    (LENGTH, 2.93), (LENGTH, 19.9), (64.45, 19.9),
    (64.45, 22.92), (0., 26.42), (0., 12.25),
    (1.1, 12.25), (1.1, 10.20), (0., 10.20),
]
BASEMENT = [(0., .10), (LENGTH, .10), (LENGTH, 19.90),
            (64.45, 19.90), (64.45,22.92), (0.,26.42)]
RF_OUTLINE = [(0., 0.), (LENGTH, 0.), (LENGTH,19.90), (64.45,19.9),
              (64.45,22.92),(48.,24.15),(0.,26.42)]
SOURCES = {
    "frozen": INPUT["frozen_source_ids"][0],
    "terrain": INPUT["frozen_source_ids"][-1],
    "plan": "T23-113-P03", "plan16": "T23-113-P04", "south": "T23-113-P01",
    "west": "T23-113-P02", "roof": "T23-113-P05", "works": "T23-113-D02",
    "fire": "T23-113-P08", "transfer": "T23-113-D09", "patents": "T23-113-P06",
    "showfront": "T23-113-P07", "rooms": "T23-113-I01",
    "earth": "T23-113-I02", "estimate": "T23-113-I03", "height": "T23-113-D03",
    "leasing": "T23-113-D12", "building": "T23-113-D04",
}


def xyz(u, v, z):
    return (SW[0] + EAST[0] * u + NORTH[0] * v,
            SW[1] + EAST[1] * u + NORTH[1] * v, z)


def uv(x, y):
    dx, dy = x - SW[0], y - SW[1]
    return (dx * EAST[0] + dy * EAST[1], dx * NORTH[0] + dy * NORTH[1])


def rounded(point):
    return [round(p, 6) for p in point]


def north_line(u, level=None):
    north = 26.42 - 3.50 * u / 64.45
    if level == "L16" and u <= 37.0:
        north += .93
    return north


def outline(level):
    if level.startswith("B"):
        return BASEMENT
    if level == "L01":
        return GROUND
    if level in {"L02", "L03"}:
        return PODIUM
    if level == "RF":
        return RF_OUTLINE
    points = [tuple(p) for p in TYP]
    if level == "L16":
        ix = points.index((0., 26.42))
        points[ix:ix+1] = [(37., north_line(37., "L18")),
                           (37., north_line(37., level)), (0., north_line(0., level))]
    if level == "L04":
        return [(u, v+.75 if 13.69 < u < 68.76 and v < .1 else v) for u, v in points]
    return points


def rectangle(x0, x1, y0, y1):
    return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]


def within(p, loop):
    u, v = p
    inside = False
    for (x0,y0),(x1,y1) in zip(loop, loop[1:]+loop[:1]):
        if (y0 > v) != (y1 > v):
            if u < (x1-x0)*(v-y0)/(y1-y0)+x0:
                inside = not inside
    return inside


def polygon_triangles(exteriors, holes=(), inner=()):
    """Constrain all boundary edges, then retain triangles in the plan domains."""
    points, edges = [], []
    for loop in [*exteriors, *holes]:
        start = len(points)
        points.extend(Vector(p) for p in loop)
        edges.extend((start+i,start+(i+1)%len(loop)) for i in range(len(loop)))
    points.extend(Vector(p) for p in inner)
    verts, _, faces, *_ = delaunay_2d_cdt(points, edges, [], 0, 1e-5)
    output = []
    for face in faces:
        if len(face) != 3:
            continue
        p = tuple(sum(verts[i][k] for i in face)/3.0 for k in range(2))
        if any(within(p, outer) for outer in exteriors) and not any(within(p, hole) for hole in holes):
            output.append(tuple(face))
    return [tuple(p) for p in verts], output


class FrozenTerrain:
    def __init__(self):
        ws = [Vector(point) for point in TERRAIN["vertices"]]
        self.tree = BVHTree.FromPolygons(ws, TERRAIN["faces"], all_triangles=True)
        self.bounds = TERRAIN["bounds_xy_m"]

    def direct(self, u, v):
        hit = self.tree.ray_cast(Vector(xyz(u, v, 35.)), Vector((0.,0.,-1.)), 27.)[0]
        return None if hit is None else hit.z

    def height(self, u, v):
        value = self.direct(u, v)
        if value is not None:
            return value
        near = self.tree.find_nearest(Vector(xyz(u, v, 13.80)))[0]
        if near is None:
            raise ValueError(f"No frozen reference surface near {u}, {v}")
        return near.z



class Geometry:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.slots = []

    def add(self, vertices, faces, material):
        base = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(i+base for i in face) for face in faces)
        self.slots.extend([material]*len(faces))
        return self

    def box(self, x0, x1, y0, y1, z0, z1, mat="stone"):
        if min(x1-x0, y1-y0, z1-z0) <= .0001:
            return self
        return self.add([(x,y,z) for z in (z0,z1) for x,y in rectangle(x0,x1,y0,y1)],
                        [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)

    def prism(self, outer, z0, z1, mat="stone", holes=()):
        verts, tris = polygon_triangles([list(outer)], holes)
        n = len(verts)
        if not tris or z1 <= z0:
            raise ValueError("A structural solid has no thickness or no triangulable plan.")
        # Recover all exposed boundary edges after constrained tessellation.
        exterior = {}
        top_faces = []
        for face in tris:
            a,b,c = (verts[j] for j in face)
            if (b[0]-a[0])*(c[1]-a[1]) < (b[1]-a[1])*(c[0]-a[0]):
                face = tuple(reversed(face))
            top_faces.append(face)
            for i,j in zip(face, face[1:]+face[:1]):
                key = tuple(sorted((i,j)))
                if key in exterior:
                    exterior.pop(key)
                else:
                    exterior[key] = (i,j)
        used = sorted(set(i for tri in top_faces for i in tri))
        remap = {i:j for j,i in enumerate(used)}
        vtx = [(verts[i][0],verts[i][1],z) for z in (z0,z1) for i in used]
        n = len(used)
        faces = [tuple(remap[i] for i in reversed(face)) for face in top_faces]
        faces.extend(tuple(remap[i]+n for i in face) for face in top_faces)
        faces.extend((remap[i], remap[j], remap[j]+n, remap[i]+n) for i,j in exterior.values())
        return self.add(vtx, faces, mat)

    def plane_edge(self, a, b, side0, side1, z0, z1, mat="stone"):
        """Rectangular extrusion around a plan segment, with an explicit finish plane offset."""
        if min(math.dist(a,b),side1-side0,z1-z0) <= .0001:
            return self
        dx,dy=b[0]-a[0],b[1]-a[1]
        d=math.hypot(dx,dy)
        off=lambda p,e: (p[0]-dy/d*e,p[1]+dx/d*e)
        base=[off(a,side0),off(b,side0),off(b,side1),off(a,side1)]
        return self.add([(x,y,z) for z in (z0,z1) for x,y in base],
                        [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)

    def beam(self, a, b, width, thickness, mat="metal"):
        p,q=Vector(a),Vector(b)
        axis=(q-p).normalized()
        side = axis.cross(Vector((0.,0.,1.)))
        if side.length < 1e-5:
            side=Vector((1.,0.,0.))
        side=side.normalized()*width*.5
        up=axis.cross(side).normalized()*thickness*.5
        corners = (-side-up, side-up, side+up, -side+up)
        return self.add([tuple(o+v) for o in (p,q) for v in corners],
                       [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)

    def cylinder(self,u,v,z0,z1,r,mat="metal",segments=12):
        circle=[(u+r*math.cos(2*math.pi*i/segments),v+r*math.sin(2*math.pi*i/segments)) for i in range(segments)]
        faces=[tuple(reversed(range(segments))),tuple(range(segments,segments*2))]
        faces.extend((i,(i+1)%segments,(i+1)%segments+segments,i+segments) for i in range(segments))
        return self.add([(x,y,z) for z in (z0,z1) for x,y in circle],faces,mat)


MATERIALS = {
    "stone":(.78,.77,.74), "soffit":(.66,.65,.63), "plinth":(.30,.30,.30),
    "wall":(.84,.83,.80), "insulation":(.64,.63,.61), "floor":(.69,.68,.65),
    "tile":(.76,.75,.73), "concrete":(.64,.64,.62), "joint":(.44,.44,.43),
    "screen":(.29,.30,.31), "louver":(.49,.47,.43), "frame":(.39,.40,.41),
    "glass":(.43,.46,.48), "glass_clear":(.70,.73,.73), "metal":(.45,.46,.47),
    "fabric":(.62,.61,.58), "equipment":(.64,.66,.67), "white":(.88,.86,.82),
    "dark":(.26,.27,.28), "wood":(.69,.66,.60), "garden":(.49,.51,.46),
    "earth":(.61,.62,.58), "plaza":(.72,.71,.67), "road":(.56,.56,.54),
}


class Build:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = bpy.context.scene
        self.scene.name="SYSU 705 · Science Park B"
        self.scene.unit_settings.system="METRIC"
        self.scene.unit_settings.scale_length=1.
        self.materials={}
        for name,color in MATERIALS.items():
            material=bpy.data.materials.new(name)
            material.diffuse_color=(*color,1.)
            material.roughness=.73
            self.materials[name]=material
        self.campus=bpy.data.collections.new("Campus_Model")
        self.scene.collection.children.link(self.campus)
        self.reference=bpy.data.collections.new("Reference_Frozen_and_Cameras")
        self.scene.collection.children.link(self.reference)
        self.shell=self.child(self.campus,"Facade and envelope")
        self.structure=self.child(self.campus,"Primary structure")
        self.site=self.child(self.campus,"Building contact and approaches")
        self.floors=self.child(self.campus,"Interior and rooms")
        self.layers={lev:self.child(self.floors,lev) for lev in ORDER}
        self.objects={}
        self.rooms={}
        self.points=[]
        self.paths=[]
        self.contacts=[]
        self.stair_specs={}
        self.checks=defaultdict(list)

    @staticmethod
    def child(parent,name):
        collection=bpy.data.collections.new(name)
        parent.children.link(collection)
        return collection

    def mesh(self, key, geom, role, evidence, refs, dest=None, lev=None, room=None, walk=None,
             name=None, feature=None):
        if key in self.objects or not geom.faces:
            raise ValueError((key, len(geom.faces), "duplicate component or empty mesh"))
        mesh=bpy.data.meshes.new(key)
        mesh.from_pydata([xyz(*v) for v in geom.vertices], [], geom.faces)
        mesh.update(calc_edges=True)
        index={}
        for slot in dict.fromkeys(geom.slots):
            index[slot]=len(mesh.materials)
            mesh.materials.append(self.materials[slot])
        for face, slot in zip(mesh.polygons,geom.slots):
            face.material_index=index[slot]
        obj=bpy.data.objects.new(name or key,mesh)
        if dest is None:
            dest=self.layers[lev] if lev else self.structure
        dest.objects.link(obj)
        for ident in ("part_id","entity_id","geometry_revision"):
            obj[ident]=INPUT[ident]
        obj["component_id"]=key
        obj["role"]=role
        obj["evidence_state"]=evidence
        obj["source_ids_json"]=json.dumps([SOURCES.get(ref,ref) for ref in refs],ensure_ascii=False)
        if lev:
            obj["level_id"]=lev
        if feature:
            obj["feature"]=feature
        if room:
            obj["room_id"]=room
            self.rooms[room]["fixture_ids"].append(key)
        if walk:
            obj["walk_role"]=walk
        self.objects[key]=obj
        return obj

    def room(self, lev, key, name, use, bounds, evidence, refs):
        rid=f"{lev}-{key}"
        if rid in self.rooms:
            raise ValueError(rid)
        self.rooms[rid]={"id":rid,"name":name,"use":use,"level":lev,"state":evidence,
                         "source_ids":[SOURCES.get(r,r) for r in refs],
                         "bounds_uv_m":[round(q,3) for q in bounds],"fixture_ids":[]}
        return rid

    def anchor(self,key,index=0):
        object=self.objects[key]
        raw=object.data.vertices[index].co
        self.points.append({"component_id":key,"vertex_index":index,"expected_xyz":rounded(raw)})

    def contact(self,key,p):
        self.contacts.append(dict(id=key,xyz=rounded(xyz(*p))))

    def route(self,key,level,points,clearance=.22):
        self.paths.append(dict(id=key,level=level,clearance_m=clearance,
                               points=[rounded(xyz(*p)) for p in points]))

    def manifest(self):
        result={key:INPUT[key] for key in ("part_id","entity_id","geometry_revision")}
        result.update(name="705 栋中山大学科技园 B 座",scene=self.scene.name,
                      collection=self.campus.name,display_revision="2026-use-R01",
                      display_period="2026-11",levels=[
            {"id":level,"floor_z_m":height,"state":"inferred","count_evidence":"T23-113-D04" if level.startswith("B") else "T23-113-D03"}
            for level,height in LEVELS.items()],rooms=list(self.rooms.values()),control_points=self.points,
                      paths=self.paths,site_contacts=self.contacts,special_readback=self.checks,
                      display_outline_by_level_world_m={level:[rounded(xyz(*p,LEVELS[level]))[:2]
                                                               for p in outline(level)] for level in ORDER})
        if len(self.points) < 3 or any(not row["fixture_ids"] and row["use"] != "circulation" for row in self.rooms.values()):
            raise ValueError("Control points or physical equipment are incomplete.")
        return result
