"""Editable white-model meshes shared by the building generator."""

import json
import math

import bpy
from mathutils import Vector


PALETTE = {
    "wall": (.82, .806, .773, 1),
    "interior": (.88, .865, .829, 1),
    "stone": (.67, .657, .627, 1),
    "trim": (.91, .891, .850, 1),
    "roof": (.625, .609, .578, 1),
    "roof_cap": (.76, .741, .705, 1),
    "frame": (.51, .49, .457, 1),
    "glass": (.71, .746, .75, 1),
    "dark": (.36, .341, .311, 1),
    "board": (.55, .562, .541, 1),
    "floor": (.774, .758, .721, 1),
    "slab": (.695, .67, .625, 1),
    "desk": (.82, .795, .748, 1),
    "seat": (.67, .655, .619, 1),
    "metal": (.60, .595, .567, 1),
    "ceramic": (.91, .89, .851, 1),
    "earth": (.709, .721, .679, 1),
    "paving": (.779, .769, .725, 1),
    "road": (.665, .655, .619, 1),
    "band": (.69, .671, .638, 1),
}
DETAIL_DESIGN = ["I02", "I03"]
ROOM_DESIGN = ["I01"]


class Shape:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.materials = []

    def add(self, vertices, faces, material):
        start = len(self.vertices)
        self.vertices.extend(tuple(v) for v in vertices)
        self.faces.extend(tuple(start + i for i in face) for face in faces)
        self.materials.extend([material] * len(faces))
        return self

    def box(self, x0, x1, y0, y1, z0, z1, material):
        if min(x1-x0, y1-y0, z1-z0) <= 1e-7:
            raise ValueError((x0, x1, y0, y1, z0, z1, material))
        return self.prism([(x0,y0), (x1,y0), (x1,y1), (x0,y1)], z0,z1,material)

    def prism(self, xy, low, high, material):
        count = len(xy)
        return self.add(
            [(x,y,z) for z in (low,high) for x,y in xy],
            [tuple(reversed(range(count))), tuple(range(count,2*count))] +
            [(i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count)],
            material,
        )

    def skin(self, plan, thickness, material):
        n = len(plan)
        return self.add(
            [(x,y,z-thickness) for x,y,z in plan] + list(plan),
            [tuple(reversed(range(n))), tuple(range(n,2*n))] +
            [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],
            material,
        )

    def rod(self, start, end, radius, material, sides=10, end_radius=None):
        a, b = Vector(start), Vector(end)
        v = (b-a).normalized()
        q = v.cross(Vector((0,0,1)))
        if q.length < .01:
            q = v.cross(Vector((0,1,0)))
        q.normalize()
        p = v.cross(q)
        angles = [2*math.pi*i/sides for i in range(sides)]
        ring = [math.cos(t)*q+math.sin(t)*p for t in angles]
        rr = radius if end_radius is None else end_radius
        return self.add(
            [a+radius*r for r in ring]+[b+rr*r for r in ring],
            [tuple(reversed(range(sides))),tuple(range(sides,2*sides))]+
            [(i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides)],
            material,
        )

    def ring_profile(self, x, y, profile, material, sides=24, y_scale=1):
        """Revolved profile, with the wall thickness defined by the complete profile."""
        radial = [(math.cos(2*math.pi*i/sides),math.sin(2*math.pi*i/sides)*y_scale)
                  for i in range(sides)]
        v = [(x+a*rr,y+b*rr,z) for rr,z in profile for a,b in radial]
        f = []
        for a in range(len(profile)-1):
            for i in range(sides):
                j=(i+1)%sides
                f.append((a*sides+i,a*sides+j,(a+1)*sides+j,(a+1)*sides+i))
        return self.add(v,f,material)

    def append(self, shape, translation=(0,0,0), angle=0):
        a, b = math.cos(angle), math.sin(angle)
        dx,dy,dz = translation
        vertices = [(x*a-y*b+dx,x*b+y*a+dy,z+dz) for x,y,z in shape.vertices]
        offset = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(i+offset for i in f) for f in shape.faces)
        self.materials.extend(shape.materials)
        return self


class Model:
    def __init__(self, campus, scene):
        self.campus = campus
        self.scene = scene
        raw = campus["frozen_plan"]["coordinates"][0]
        self.origin = Vector(raw[3])
        b = Vector(raw[2])-self.origin
        self.width = b.length
        self.u = b.normalized()
        self.v = Vector((-self.u.y,self.u.x))
        self.depth = (Vector(raw[0])-self.origin).dot(self.v)
        self.root = self.collection("Campus_Model",scene.collection)
        self.collections = {
            "site":self.collection("01 Site and foundations",self.root),
            "envelope":self.collection("02 Masonry and exterior joinery",self.root),
            "roof":self.collection("03 Hipped roof",self.root),
        }
        self.rooms = []
        self.paths = []
        self.contact = []
        self.controls = []
        self.openings = []
        self.stair_checks = []
        self.support_checks = []
        self.floorings = {}
        self.materials = {}
        self.components = set()
        for key, rgba in PALETTE.items():
            mat = bpy.data.materials.new(key.replace("_"," ").title())
            mat.diffuse_color = rgba
            mat.roughness = .69 if key == "glass" else .82
            self.materials[key] = mat

    @staticmethod
    def collection(name,parent):
        col = bpy.data.collections.new(name)
        parent.children.link(col)
        return col

    def world(self,x,y,z=0):
        a = self.origin+self.u*x+self.v*y
        return float(a.x),float(a.y),float(z)

    def local(self,x,y):
        q = Vector((x,y))-self.origin
        return q.dot(self.u),q.dot(self.v)

    def level(self,index):
        if index not in self.floorings:
            self.floorings[index] = self.collection(f"L{index+1:02d} · Interior",self.root)
        return self.floorings[index]

    def add(self, component, role, shape, collection, state="inferred", sources=DETAIL_DESIGN,
            level=None, room=None, walk=None, group=None, name=None, anchor_indices=()):
        if component in self.components or not shape.faces:
            raise ValueError(f"Duplicate or empty mesh {component}")
        self.components.add(component)
        vertices = [self.world(*v) for v in shape.vertices]
        ox,oy,oz = vertices[0]
        mesh = bpy.data.meshes.new(component)
        mesh.from_pydata([(x-ox,y-oy,z-oz) for x,y,z in vertices],[],shape.faces)
        mesh.update()
        slots = list(dict.fromkeys(shape.materials))
        for material in slots:
            mesh.materials.append(self.materials[material])
        lookup = {n:i for i,n in enumerate(slots)}
        for poly,key in zip(mesh.polygons,shape.materials,strict=True):
            poly.material_index = lookup[key]
        obj = bpy.data.objects.new(name or component,mesh)
        collection.objects.link(obj)
        obj.location = ox,oy,oz
        obj["part_id"] = self.campus["part_id"]
        obj["entity_id"] = self.campus["entity_id"]
        obj["geometry_revision"] = self.campus["geometry_revision"]
        obj["display_revision"] = "WM-336-R1"
        obj["component_id"] = component
        obj["role"] = role
        obj["evidence_state"] = state
        obj["source_ids_json"] = json.dumps(sources,ensure_ascii=False)
        if level is not None:
            obj["level_index"] = level
        if room:
            obj["room_id"] = room
        if walk:
            obj["walk_role"] = walk
        if group:
            obj["view_group"] = group
        for index in anchor_indices:
            self.controls.append({"component_id":component,"vertex_index":index,
                                  "expected_xyz":vertices[index]})
        return obj

    def path(self, path_id, level, points, clearance=.27):
        self.paths.append({"id":path_id,"level":f"L{level+1}",
                           "points":[self.world(*p) for p in points],"clearance_m":clearance})

    def contact_at(self, contact_id, x, y, z):
        self.contact.append({"id":contact_id,"xyz":self.world(x,y,z)})

