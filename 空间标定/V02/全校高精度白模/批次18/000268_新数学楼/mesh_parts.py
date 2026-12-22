"""Reusable meter-scale editable primitives for the single 266 building."""
import json
import math

import bpy
from mathutils import Vector
from pathlib import Path

COLORS = {
    "brick": (.70,.681,.651,1), "rib": (.76,.746,.715,1), "mortar": (.576,.56,.53,1),
    "plinth": (.53,.54,.531,1), "concrete": (.76,.771,.757,1), "white": (.91,.907,.886,1),
    "wall": (.86,.855,.827,1), "glass": (.625,.718,.742,1), "frame": (.32,.36,.36,1),
    "wood": (.66,.622,.579,1), "seat": (.59,.57,.54,1), "dark": (.31,.323,.322,1),
    "metal": (.48,.496,.495,1), "floor": (.78,.784,.755,1), "paving": (.69,.698,.670,1),
    "earth": (.695,.713,.654,1), "ceiling": (.86,.865,.833,1), "road": (.618,.632,.610,1),
    "board": (.44,.48,.454,1), "ceramic": (.90,.908,.885,1), "sculpture": (.884,.875,.835,1),
}
DETAIL = ["SYSU-OCT24-MAP","FLYBY-2024"]
DESIGN = ["SYSU-OCT24-MAP","FROZEN-268"]


class Shape:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.materials = []

    def add(self, vertices, faces, material):
        index = len(self.vertices)
        self.vertices.extend(tuple(v) for v in vertices)
        self.faces.extend(tuple(index+i for i in f) for f in faces)
        self.materials.extend([material]*len(faces))
        return self

    def prism(self, points, z0, z1, mat):
        if z1 <= z0 or len(points) < 3:
            return self
        n = len(points)
        vertices = [(x,y,z) for z in (z0,z1) for x,y in points]
        faces = [tuple(reversed(range(n))),tuple(range(n,2*n))]
        faces.extend((a,(a+1)%n,(a+1)%n+n,a+n) for a in range(n))
        return self.add(vertices,faces,mat)

    def box(self,x0,x1,y0,y1,z0,z1,mat):
        if min(x1-x0,y1-y0,z1-z0) <= 1e-6:
            return self
        return self.prism([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],z0,z1,mat)

    def patch(self,triangles,z0,z1,material):
        """Extrude a tessellated domain with watertight outer and hole walls."""
        result = {}
        mesh_xy = []
        top = []
        edge_count = {}
        for poly in triangles:
            idx = []
            for pt in map(tuple,poly):
                if pt not in result:
                    result[pt] = len(mesh_xy)
                    mesh_xy.append(pt)
                idx.append(result[pt])
            if len(set(idx)) < 3:
                continue
            top.append(tuple(idx))
            for a,b in zip(idx,idx[1:]+idx[:1]):
                pair = tuple(sorted((a,b)))
                entries = edge_count.setdefault(pair,[])
                entries.append((a,b))
        offset = len(mesh_xy)
        faces = [tuple(reversed(face)) for face in top]
        faces.extend(tuple(i+offset for i in face) for face in top)
        faces.extend((a,b,b+offset,a+offset) for entries in edge_count.values() if len(entries)==1 for a,b in entries)
        vertices = [(u,v,z) for z in (z0,z1) for u,v in mesh_xy]
        return self.add(vertices,faces,material)

    def rod(self,a,b,r,material,sides=10,r2=None):
        a,b = Vector(a),Vector(b)
        if (b-a).length < 1e-5:
            return self
        w = (b-a).normalized()
        side = w.cross(Vector((0.,0.,1.)))
        if side.length < .1:
            side = w.cross(Vector((0.,1.,0.)))
        side.normalize()
        up = w.cross(side)
        circle = [side*math.cos(i*math.tau/sides)+up*math.sin(i*math.tau/sides) for i in range(sides)]
        vertices = [a+r*v for v in circle] + [b+(r if r2 is None else r2)*v for v in circle]
        faces = [tuple(reversed(range(sides))),tuple(range(sides,2*sides))]
        faces.extend((i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides))
        return self.add(vertices,faces,material)

    def ellipsoid(self,center,radii,material,sides=18,bands=12):
        x,y,z = center
        rx,ry,rz = radii
        vertices = [(x,y,z-rz)]
        indices = range(sides)
        for j in range(1,bands):
            theta = math.pi*j/bands
            for i in indices:
                phi = math.tau*i/sides
                vertices.append((x+rx*math.sin(theta)*math.cos(phi),y+ry*math.sin(theta)*math.sin(phi),
                                 z-rz*math.cos(theta)))
        vertices.append((x,y,z+rz))
        faces = [(0,1+(i+1)%sides,1+i) for i in indices]
        for j in range(bands-2):
            start = 1+j*sides
            for i in indices:
                k = (i+1)%sides
                faces.append((start+i,start+k,start+k+sides,start+i+sides))
        last = len(vertices)-1
        faces.extend((last,last-sides+i,last-sides+(i+1)%sides) for i in indices)
        return self.add(vertices,faces,material)

    def engraved_label(self,text,center,size,material):
        body=bpy.data.curves.new("Review font work",type="FONT")
        body.body=text
        body.align_x="CENTER"
        body.size=size
        body.extrude=.004
        font_path=Path("C:/Windows/Fonts/msyh.ttc")
        if font_path.is_file():
            body.font=bpy.data.fonts.load(str(font_path),check_existing=True)
        label=bpy.data.objects.new("Review font work",body)
        bpy.context.scene.collection.objects.link(label)
        bpy.context.view_layer.update()
        mesh=bpy.data.meshes.new_from_object(label.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        x,y,z=center
        self.add([(x+v.co.x,y-v.co.z,z+v.co.y) for v in mesh.vertices],
                 [tuple(p.vertices) for p in mesh.polygons],material)
        bpy.data.objects.remove(label,do_unlink=True)
        bpy.data.meshes.remove(mesh)
        used_font=body.font
        bpy.data.curves.remove(body)
        if font_path.is_file() and used_font.users==0:
            bpy.data.fonts.remove(used_font)
        return self

    def append(self,other,xy=(0.,0.),z=0.,angle=0.):
        c,s = math.cos(angle),math.sin(angle)
        x,y = xy
        offset = len(self.vertices)
        self.vertices.extend((x+c*u-s*v,y+s*u+c*v,w+z) for u,v,w in other.vertices)
        self.faces.extend(tuple(offset+i for i in face) for face in other.faces)
        self.materials.extend(other.materials)
        return self

    def reframe(self,transform):
        self.vertices = [tuple(transform(*v)) for v in self.vertices]
        return self


def collection(parent,name):
    col = bpy.data.collections.new(name)
    parent.children.link(col)
    return col


class Building:
    def __init__(self,scene,plan,campus):
        self.scene = scene
        self.plan = plan
        self.campus = campus
        b = plan["local_sketch_basis"]
        self.origin = b["origin_xy_m"]
        self.u,self.v = b["u"],b["v"]
        self.root = collection(scene.collection,"Campus_Model")
        self.groups = {key:collection(self.root,label) for key,label in (
            ("site","00 Site and accessible entry"),("shell","01 Exterior masonry"),("roof","09 Roof terraces"),
            ("signs","10 Architectural signs"))}
        self.levels = {f["id"]:collection(self.root,f["id"]+" Interior") for f in plan["levels"]}
        diagnostics=collection(scene.collection,"Diagnostics 266 · Unapproved portrait")
        diagnostics.hide_render=True
        diagnostics.hide_viewport=True
        self.groups["portrait_candidate"] = diagnostics
        self.anchors = []
        self.paths = []
        self.openings = []
        self.rooms = []
        self.stair_records = []
        self.contacts = []
        self.ids = set()
        self.materials = {}
        for key,rgba in COLORS.items():
            material = bpy.data.materials.new(key.title())
            material.diffuse_color = rgba
            self.materials[key] = material

    def world(self,x,y,z):
        return (self.origin[0]+x*self.u[0]+y*self.v[0],
                self.origin[1]+x*self.u[1]+y*self.v[1],z)

    def local(self,x,y,z):
        a,b = x-self.origin[0],y-self.origin[1]
        return (a*self.u[0]+b*self.u[1],a*self.v[0]+b*self.v[1],z)

    def add(self,key,role,mesh,group,label=None,state="inferred",sources=None,room=None,
            level=None,walk=None,view=None,anchors=()):
        if key in self.ids or not mesh.faces:
            raise ValueError(f"Mesh id duplicated or geometry empty: {key}")
        self.ids.add(key)
        positions = [self.world(*v) for v in mesh.vertices]
        ox,oy,oz = positions[0]
        data = bpy.data.meshes.new(key)
        data.from_pydata([(x-ox,y-oy,z-oz) for x,y,z in positions], [], mesh.faces)
        data.update()
        mats = dict.fromkeys(mesh.materials)
        for material in mats:
            data.materials.append(self.materials[material])
        map_idx = {name:i for i,name in enumerate(mats)}
        for face,material in zip(data.polygons,mesh.materials,strict=True):
            face.material_index = map_idx[material]
        obj = bpy.data.objects.new(label or key,data)
        (self.groups.get(group) or self.levels[group]).objects.link(obj)
        obj.location = (ox,oy,oz)
        for field in ("part_id","entity_id","geometry_revision"):
            obj[field] = self.campus[field]
        obj["display_revision"] = "WM-266-R1"
        obj["campus_building_number"] = "266"
        obj["component_id"] = key
        obj["role"] = role
        obj["evidence_state"] = state
        obj["source_ids_json"] = json.dumps(sources or DESIGN,ensure_ascii=False)
        if room:
            obj["room_id"] = room
        if walk:
            obj["walk_role"] = walk
        if level:
            obj["floor_id"] = level
        if view:
            obj["view_group"] = view
        for index in anchors:
            self.anchors.append({"component_id":key,"vertex_index":index,"expected_xyz":positions[index]})
        return obj

    def path(self,key,level,points,clear=.24):
        if len(points) >= 2:
            self.paths.append({"id":key,"level":level,"points":[self.world(*p) for p in points],"clearance_m":clear})

    def contact(self,key,p):
        self.contacts.append({"id":key,"xyz":self.world(*p)})
