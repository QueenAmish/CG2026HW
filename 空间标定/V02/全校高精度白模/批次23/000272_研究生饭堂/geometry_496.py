"""Local metric mesh and model-record utilities for building 496."""

from collections import defaultdict
from dataclasses import dataclass
import json
import math

import bpy
from mathutils import Matrix, Vector


FACE_BOX = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
FINISHES = {
    "wall": (.76, .73, .68), "masonry": (.57, .53, .49), "band": (.63, .61, .58),
    "plinth": (.43, .43, .41), "plaster": (.83, .82, .78), "roof": (.37, .39, .39),
    "seam": (.47, .48, .47), "deck": (.63, .63, .59), "glass": (.29, .35, .36),
    "frame": (.41, .43, .42), "steel": (.56, .58, .57), "tile": (.72, .71, .67),
    "ground": (.59, .59, .53), "paving": (.68, .66, .62), "road": (.48, .49, .47),
    "slab": (.73, .72, .67), "wood": (.64, .61, .54), "seat": (.58, .59, .55),
    "porcelain": (.87, .86, .81), "prep": (.76, .76, .72), "text": (.41, .40, .37),
    "filter": (.44, .46, .45), "shadow": (.27, .29, .28), "accent": (.56, .54, .49),
}


class Parts:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.materials = []

    def mesh(self, vertices, polygons, finish):
        offset = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(offset + point for point in polygon) for polygon in polygons)
        self.materials.extend([finish] * len(polygons))

    def box(self, u0, v0, z0, u1, v1, z1, finish="wall"):
        if min(u1-u0, v1-v0, z1-z0) <= 1e-7:
            raise ValueError(f"Invalid box {(u0,v0,z0,u1,v1,z1)}")
        coords = [(u0,v0), (u1,v0), (u1,v1), (u0,v1)]
        self.mesh([(*p,z) for z in (z0,z1) for p in coords], FACE_BOX, finish)

    def frustum(self, u0, v0, u1, v1, z0, z1, inset, finish="steel"):
        base = [(u0,v0), (u1,v0), (u1,v1), (u0,v1)]
        upper = [(u0+inset,v0+inset), (u1-inset,v0+inset), (u1-inset,v1-inset), (u0+inset,v1-inset)]
        self.mesh([(*p,z0) for p in base] + [(*p,z1) for p in upper], FACE_BOX, finish)

    def tube(self, start, end, radius, finish="steel", sides=12, top_radius=None, caps=True):
        a, b = Vector(start), Vector(end)
        d = (b-a).normalized()
        x = Vector((0,0,1)).cross(d).normalized() if abs(d.z) < .95 else Vector((1,0,0)).cross(d).normalized()
        y = d.cross(x)
        ring = [(math.cos(math.tau*j/sides)*x + math.sin(math.tau*j/sides)*y) for j in range(sides)]
        upper = radius if top_radius is None else top_radius
        vertices = [tuple(a + radius*v) for v in ring] + [tuple(b + upper*v) for v in ring]
        faces = [(j,(j+1)%sides,(j+1)%sides+sides,j+sides) for j in range(sides)]
        if caps:
            faces += [tuple(reversed(range(sides))),tuple(range(sides,sides*2))]
        self.mesh(vertices, faces, finish)

    def hollow(self, u, v, z, radius, inner, depth, finish="porcelain", sides=18, slope=.65):
        rings = [(radius*slope,z), (radius,z+depth), (inner,z+depth), (inner*slope,z+.012)]
        vertices = [(u+r*math.cos(math.tau*j/sides),v+r*math.sin(math.tau*j/sides),h) for r,h in rings for j in range(sides)]
        faces = []
        for i in range(3):
            faces.extend((i*sides+j,i*sides+(j+1)%sides,(i+1)*sides+(j+1)%sides,(i+1)*sides+j) for j in range(sides))
        faces += [tuple(reversed(range(sides))),tuple(range(3*sides,4*sides))]
        self.mesh(vertices, faces, finish)


def joined_box(parts, axis, fixed0, fixed1, lo, hi, z0, z1, finish="wall"):
    if axis == "u":
        parts.box(lo, fixed0, z0, hi, fixed1, z1, finish)
    else:
        parts.box(fixed0, lo, z0, fixed1, hi, z1, finish)


@dataclass(frozen=True)
class Opening:
    lo: float
    hi: float
    bottom: float
    top: float
    form: str = "window"


def clear_wall(parts, axis, span, fixed0, fixed1, z0, z1, openings, finish):
    sections = sorted({span[0],span[1],*(d.lo for d in openings),*(d.hi for d in openings)})
    for lo,hi in zip(sections,sections[1:]):
        slots = sorted((d for d in openings if d.lo <= lo and hi <= d.hi), key=lambda d:d.bottom)
        level = z0
        for slot in slots:
            if level < slot.bottom:
                joined_box(parts,axis,fixed0,fixed1,lo,hi,level,slot.bottom,finish)
            level = slot.top
        if level < z1:
            joined_box(parts,axis,fixed0,fixed1,lo,hi,level,z1,finish)


def inside(u, v, polygon):
    crossed = False
    for (a,b),(c,d) in zip(polygon,polygon[1:]+polygon[:1]):
        if (b>v) != (d>v) and u < a+(v-b)*(c-a)/(d-b):
            crossed = not crossed
    return crossed


def slab_geometry(polygon, height, thickness, void=None, finish="slab"):
    points = polygon + (void or [])
    us,vs = (sorted({p[i] for p in points}) for i in range(2))
    cells = set()
    for i,(a,b) in enumerate(zip(us,us[1:])):
        for j,(c,d) in enumerate(zip(vs,vs[1:])):
            u,v = (a+b)/2,(c+d)/2
            if inside(u,v,polygon) and not (void and inside(u,v,void)):
                cells.add((i,j))
    p = Parts()
    vertices,index,faces = [],{},[]

    def point(i,j,k):
        key = (i,j,k)
        if key not in index:
            index[key] = len(vertices)
            vertices.append((us[i],vs[j],height if k else height-thickness))
        return index[key]

    for i,j in sorted(cells):
        ring = [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
        bottom = [point(a,b,0) for a,b in ring]
        top = [point(a,b,1) for a,b in ring]
        faces += [tuple(reversed(bottom)),tuple(top)]
        for k,neighbor in enumerate(((i,j-1),(i+1,j),(i,j+1),(i-1,j))):
            if neighbor not in cells:
                n = (k+1)%4
                faces.append((bottom[k],bottom[n],top[n],top[k]))
    p.mesh(vertices,faces,finish)
    return p


class Building:
    def __init__(self, design, campus):
        self.design = design
        self.campus = campus
        self.floors = design["floors_m"]
        self.scene = bpy.context.scene
        self.scene.name = "496 学一食堂"
        self.scene.unit_settings.system = "METRIC"
        self.scene.unit_settings.scale_length = 1.
        if self.scene.world is None:
            self.scene.world = bpy.data.worlds.new("496 World")
        self.scene.world.color = (.72,.73,.71)
        self.model = self.collection("Campus_Model",self.scene.collection)
        self.collections = {key:self.collection(name,self.model) for key,name in {
            "shell":"围护和门窗", "B1":"B1 负一层", "L1":"L1 一层", "L2":"L2 二层",
            "roof":"屋面和机电", "site":"场地和入口", "stairs":"公共楼梯及层站",
        }.items()}
        self.diagnostics = self.collection("参照及相机",self.scene.collection)
        self.materials = {}
        for finish,color in FINISHES.items():
            material = bpy.data.materials.new(f"496 {finish}")
            material.diffuse_color = (*color,1)
            material.roughness = .65 if finish in {"glass","steel"} else .83
            self.materials[finish] = material
        frame = design["local_frame"]
        a,b,o = frame["u_unit"],frame["v_unit"],frame["origin_xy_m"]
        self.frame = Matrix(((a[0],b[0],0,o[0]),(a[1],b[1],0,o[1]),(0,0,1,0),(0,0,0,1)))
        self.objects = {}
        self.rooms = {}
        self.room_paths = {}
        self.routes = []
        self.control_points = []
        self.site_contacts = []

    @staticmethod
    def collection(name,parent):
        coll = bpy.data.collections.new(name)
        parent.children.link(coll)
        return coll

    def world(self, p):
        return [round(float(x),7) for x in self.frame @ Vector(p)]

    def add(self,key,parts,collection,role,state,sources,*,level=None,room=None,walk=None):
        if not parts.faces or key in self.objects:
            raise ValueError(f"No faces or duplicate component ID {key}")
        data = bpy.data.meshes.new(key)
        data.from_pydata(parts.vertices,[],parts.faces)
        data.update()
        indices = {}
        for finish in dict.fromkeys(parts.materials):
            indices[finish] = len(data.materials)
            data.materials.append(self.materials[finish])
        for polygon,finish in zip(data.polygons,parts.materials):
            polygon.material_index = indices[finish]
        obj = bpy.data.objects.new(key,data)
        self.collections[collection].objects.link(obj)
        obj.matrix_world = self.frame
        obj["component_id"] = key
        for attr in ("part_id","entity_id","geometry_revision"):
            obj[attr] = self.campus[attr]
        obj["display_revision"] = self.design["design_id"]
        obj["role"] = role
        obj["evidence_state"] = state
        obj["source_ids_json"] = json.dumps(sources)
        self.objects[key] = obj
        if level:
            obj["level_id"] = level
        if room:
            obj["room_id"] = room
            self.rooms[room]["fixture_ids"].append(key)
        if walk:
            obj["walk_role"] = walk
        return obj

    def room(self,key,level,name,use,state="inferred",sources=None):
        self.rooms[key] = {
            "id":key,"level":level,"name":name,"use":use,"state":state,
            "source_ids":sources or ["496-LAYOUT"],"fixture_ids":[],
        }
        return key

    def path(self,key,level,locals_,clearance=.20,room=None):
        record = {"id":key,"level":level,"clearance_m":clearance,"points":[self.world(p) for p in locals_]}
        if room:
            record["room_id"] = room
            self.room_paths[room] = key
        self.routes.append(record)

    def control(self,key,local_point):
        obj = self.objects[key]
        index = min(range(len(obj.data.vertices)),key=lambda j:(Vector(local_point)-obj.data.vertices[j].co).length)
        if (Vector(local_point)-obj.data.vertices[index].co).length > .00005:
            raise ValueError(f"Construction vertex missing: {key} {local_point}")
        self.control_points.append({"component_id":key,"vertex_index":index,"expected_xyz":self.world(local_point)})

    def contact(self,key,point):
        self.site_contacts.append({"id":key,"xyz":self.world(point)})

    def record(self):
        result = {k:self.campus[k] for k in ("part_id","entity_id","geometry_revision")}
        result.update({
            "name":self.design["name"],"campus_building_number":self.design["campus_number"],
            "aliases":self.design["aliases"],"display_revision":self.design["design_id"],
            "coordinates":self.campus["coordinates"],"scene":self.scene.name,"collection":"Campus_Model",
            "levels":[{"id":k,"floor_z_m":v,"state":"inferred","level_existence_state":"documented",
                       "source_ids":["496-PAPER15","496-ZWC19","496-GZ19","496-LAYOUT"]} for k,v in self.floors.items()],
            "rooms":list(self.rooms.values()),"control_points":self.control_points,
            "paths":self.routes,"site_contacts":self.site_contacts,
            "level_room_paths":self.room_paths,
            "frozen_reference_ids":self.campus["frozen_source_ids"],
        })
        return result
