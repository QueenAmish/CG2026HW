
"""Mesh construction for the independent 359 cafeteria reconstruction."""

from __future__ import annotations

import json
from math import atan2, cos, hypot, pi, sin, sqrt
from collections import defaultdict

import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


LEVELS = {"B1": 9.05, "L1": 13.45, "L2": 17.60, "L3": 21.55, "L4": 25.50, "L5": 29.40}
NORTH_GRADE = 11.70
NORTH_AXIS = 402.0
WEST_POINT = (344.30, 337.00)
NW_TOWER = (385.30, 362.26)
NE_TOWER = (417.60, 361.73)
EAST_POINT = (459.30, 350.00)
EAST_KNEE = (449.10, 326.30)
SOUTH_BOW = [(442.00, 325.40), (435.10, 317.10), (428.90, 312.00),
             (422.10, 307.55), (414.60, 304.12), (407.90, 302.30), (400.80, 301.68),
             (393.60, 302.07), (386.30, 303.52), (379.40, 305.71),
             (372.90, 308.63), (366.30, 312.30), (360.00, 319.85)]
WEST_KNEE = (354.50, 317.45)

ATRIUM_CORNERS = [(379.90, 332.85), (384.70, 335.45), (395.50, 340.20),
                  (403.50, 342.50), (410.75, 341.98), (419.00, 339.77),
                  (428.12, 337.28), (428.50, 334.60), (424.75, 331.30),
                  (417.70, 326.80), (411.20, 324.02), (402.20, 322.30),
                  (394.60, 322.81), (388.15, 325.31), (382.01, 328.99)]

L5_SOUTH = [(438.15, 322.80), (431.30, 328.30), (425.45, 327.65),
            (417.20, 323.10), (408.70, 320.45), (399.10, 319.95),
            (392.30, 321.00), (385.45, 324.15), (381.55, 325.20),
            (375.40, 316.50), (371.80, 311.95)]
CORE_HOLE = [(437.15, 337.18), (442.54, 337.18), (442.54, 343.76), (437.15, 343.76)]
ESC_N = [(385.89,341.14),(386.10,338.73),(386.50,337.99),(387.29,337.54),
         (393.86,337.54),(394.88,337.91),(395.64,338.65),(396.39,340.59),
         (398.16,344.37),(386.16,344.65)]
ESC_S = [(385.67,323.02),(395.23,322.09),(395.96,325.23),(395.64,327.31),
         (394.87,328.11),(394.04,328.63),(387.21,328.63),(386.54,328.07),(386.18,327.16)]
ESC_BOTTOM_Y = 328.63
ESC_TOP_Y = 337.54
ESC_LANES = {
    ("L1","L2"): (388.63,390.69),
    ("L2","L3"): (389.74,391.80),
    ("L3","L4"): (390.70,392.76),
}


MATERIALS = {
    "shell": (.78, .756, .718), "pilaster": (.70, .680, .646),
    "stone": (.91, .902, .873), "rock": (.63, .638, .612),
    "roof": (.37, .426, .412), "roof_light": (.485, .542, .515),
    "glass": (.315, .442, .460), "frame": (.306, .342, .337),
    "skylight": (.72, .834, .844), "skylight_frame": (.52, .59, .591), "opal": (.89,.895,.84),
    "slab": (.81, .817, .788), "paver": (.712, .709, .677),
    "accent": (.605, .605, .575), "site": (.624, .651, .594),
    "soil": (.55, .571, .515), "paving_joint": (.51, .53, .512), "interior": (.91, .905, .864),
    "rail_glass": (.76, .827, .822), "metal": (.648, .681, .678),
    "casework": (.715, .659, .561), "wood": (.696, .636, .536),
    "seat": (.667, .644, .587), "soft": (.59, .605, .578),
    "dark": (.29, .293, .274), "green": (.64, .67, .54),
    "kitchen": (.72, .756, .742), "tray": (.46, .55, .52), "piano_case": (.621,.535,.41),
    "woven": (.345,.328,.285), "boothback": (.67,.576,.51),
    "upholstery_piping":(.472,.401,.335), "table_linen":(.67,.625,.568),
    "turntable_glass":(.76,.82,.79),
}


def north_y(x):
    delta = x - NORTH_AXIS
    return 365.40 - delta * delta * .0124 - delta * .042


def sample_north(x0, x1, segment_count):
    return [(x0 + (x1 - x0) * i / segment_count,
             north_y(x0 + (x1 - x0) * i / segment_count))
            for i in range(segment_count + 1)]


def curved(points, subdivisions=5, closed=False):
    """Interpolate the surveyed directions through the photo-estimated turning points."""
    count = len(points)
    result = []
    for i in range(count if closed else count - 1):
        a = points[(i - 1) % count] if closed or i > 0 else points[i]
        b = points[i]
        c = points[(i + 1) % count]
        d = points[(i + 2) % count] if closed or i + 2 < count else points[-1]
        for step in range(subdivisions):
            t = step / subdivisions
            result.append(tuple(.5 * (2 * bv + (-av + cv) * t
                                     + (2 * av - 5 * bv + 4 * cv - dv) * t * t
                                     + (-av + 3 * bv - 3 * cv + dv) * t * t * t)
                                for av, bv, cv, dv in zip(a, b, c, d)))
    if not closed:
        result.append(points[-1])
    return result


NORTH_CENTER = sample_north(NW_TOWER[0], NE_TOWER[0], 30)
SOUTH = curved(SOUTH_BOW, 4)
ATRIUM = curved(ATRIUM_CORNERS, 4, True)
BASE_PLAN = [WEST_POINT, *NORTH_CENTER, EAST_POINT, EAST_KNEE, *SOUTH, WEST_KNEE]
FIFTH_PLAN = [(353.1,342.40), *NORTH_CENTER, (452.0,351.98), (446.70,328.15),
              (440.05,325.61), *L5_SOUTH, (366.65,313.0), (360.65,320.4),
              (355.5,320.94), (350.52,331.35)]


def inside(point, polygon):
    x, y = point
    result = False
    x0, y0 = polygon[-1]
    for x1, y1 in polygon:
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            result = not result
        x0, y0 = x1, y1
    return result


def shifted(points, offset):
    """Inset toward the room side of an ordered clockwise outline."""
    result = []
    for i, p in enumerate(points):
        a, b = points[i - 1], points[(i + 1) % len(points)]
        ux, uy = p[0] - a[0], p[1] - a[1]
        vx, vy = b[0] - p[0], b[1] - p[1]
        m1, m2 = hypot(ux, uy), hypot(vx, vy)
        n1 = (uy / m1, -ux / m1)
        n2 = (vy / m2, -vx / m2)
        factor = offset / max(.4, 1.0 + n1[0] * n2[0] + n1[1] * n2[1])
        result.append((p[0] + factor * (n1[0] + n2[0]), p[1] + factor * (n1[1] + n2[1])))
    return result


def polygon_area(points):
    return .5 * sum(a[0] * b[1] - b[0] * a[1]
                    for a, b in zip(points, [*points[1:], points[0]]))


class Centerline:
    def __init__(self, points):
        self.points = points
        self.distance = [0.0]
        for a, b in zip(points, points[1:]):
            self.distance.append(self.distance[-1] + hypot(b[0] - a[0], b[1] - a[1]))
        self.length = self.distance[-1]

    def at(self, value, offset=0.0):
        from bisect import bisect_right
        idx = min(len(self.points) - 2, max(0, bisect_right(self.distance, value) - 1))
        a, b = self.points[idx:idx+2]
        length = self.distance[idx + 1] - self.distance[idx]
        ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        d = value - self.distance[idx]
        return a[0] + d * ux + offset * uy, a[1] + d * uy - offset * ux

    def sweep(self, start, end, offset, step=1.0):
        n = max(1, int(abs(end - start) / step + .9))
        return [self.at(start + (end - start) * i / n, offset) for i in range(n + 1)]

    def forward(self, value):
        p = self.at(value - .01)
        q = self.at(value + .01)
        return atan2(q[1] - p[1], q[0] - p[0])


def box_points(cx,cy,width,depth,angle=0.0):
    sn,cs=sin(angle),cos(angle)
    return [(cx + ux * cs - uy * sn, cy + ux * sn + uy * cs)
            for ux,uy in [(-width/2,-depth/2),(width/2,-depth/2),(width/2,depth/2),(-width/2,depth/2)]]


def rectangle(x0,y0,x1,y1):
    return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]


def triangulated(loops, inclusion=None, extra=(), cuts=()):
    """Constrain floor, opening and ground edges, then select the desired cells."""
    vertices, edges = [Vector(p) for p in extra], []
    for points in loops:
        base = len(vertices)
        vertices.extend(Vector(p) for p in points)
        edges.extend((base+i,base+(i+1)%len(points)) for i in range(len(points)))
    for a,b in cuts:
        i=len(vertices)
        vertices.extend((Vector(a),Vector(b)))
        edges.append((i,i+1))
    new_verts, _, tris, _, _, _ = delaunay_2d_cdt(vertices, edges, [], 0, .00001, False)
    vs = [tuple(v) for v in new_verts]
    if inclusion is None:
        def inclusion(p):
            return inside(p, loops[0]) and not any(inside(p, hole) for hole in loops[1:])
    kept = []
    for a,b,c in tris:
        p,q,r=vs[a],vs[b],vs[c]
        if inclusion(((p[0]+q[0]+r[0])/3, (p[1]+q[1]+r[1])/3)):
            kept.append((a,b,c))
    return vs,kept


class Mesh:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.materials = []
        self.smoothing = []

    def add(self, points, faces, material, smooth=False):
        base = len(self.vertices)
        face_list = list(faces)
        self.vertices.extend(points)
        self.faces.extend(tuple(base + index for index in face) for face in face_list)
        self.materials.extend([material] * len(face_list))
        self.smoothing.extend([smooth] * len(face_list) if isinstance(smooth,bool) else smooth)

    def solid(self, points, low, high, material):
        count = len(points)
        if count == 4:
            faces = [(3,2,1,0),(4,5,6,7)] + [(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
            self.add([(x,y,z) for z in (low,high) for x,y in points], faces, material)
            return
        outlined = list(points if polygon_area(points)>0 else reversed(points))
        self.thick_cells([outlined],lambda p,h:(p[0],p[1],h),low,high,material)

    def box(self, x,y,low,width,depth,height, material,angle=0.0):
        self.solid(box_points(x,y,width,depth,angle),low,low+height,material)

    def thick_cells(self, loops, lift, low, high, material, inclusion=None, cuts=(), smooth=False):
        points, triangles = triangulated(loops, inclusion, cuts=cuts)
        count = len(points)
        faces, edge_counts = [], defaultdict(int)
        for face in triangles:
            p,q,r = [points[i] for i in face]
            if (q[0]-p[0])*(r[1]-p[1]) - (q[1]-p[1])*(r[0]-p[0]) < 0:
                face=tuple(reversed(face))
            faces.append(tuple(reversed(face)))
            faces.append(tuple(i+count for i in face))
            for a,b in zip(face, [*face[1:],face[0]]):
                if (b,a) in edge_counts:
                    edge_counts.pop((b,a))
                else:
                    edge_counts[(a,b)]=1
        smooth_mask=[smooth]*len(faces)+[False]*len(edge_counts)
        faces.extend((a,b,b+count,a+count) for a,b in edge_counts)
        self.add([lift(p,h) for h in (low,high) for p in points],faces,material,smooth_mask)

    def panel(self, outline, holes, line, offset_pair, material):
        def lift(point,offset):
            x,y = line.at(point[0], offset)
            return x,y,point[1]
        a,b=min(p[0] for p in outline),max(p[0] for p in outline)
        z0,z1=min(p[1] for p in outline),max(p[1] for p in outline)
        cuts=[((value,z0),(value,z1)) for value in line.distance[1:-1] if a+.001<value<b-.001]
        self.thick_cells([outline,*holes],lift,*offset_pair,material,cuts=cuts,smooth=bool(cuts))

    def upright(self, x,y,low,radius,height,material,sides=12,top_radius=None):
        radii = radius, radius if top_radius is None else top_radius
        src = [(x+r*cos(i*2*pi/sides),y+r*sin(i*2*pi/sides),z)
               for r,z in zip(radii,(low,low+height)) for i in range(sides)]
        self.add(src,[tuple(reversed(range(sides))),tuple(range(sides,2*sides))]
                 +[(i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides)],material)

    def tube(self, a,b,radius,material,sides=8):
        direction=Vector(b)-Vector(a)
        if direction.length < .00001:
            return
        normal=direction.normalized()
        u=normal.cross(Vector((0,0,1)))
        if u.length < .002:
            u=Vector((1,0,0))
        u.normalize()
        v=normal.cross(u)
        rings = [tuple(Vector(p)+radius*(u*cos(i*2*pi/sides)+v*sin(i*2*pi/sides)))
                 for p in (a,b) for i in range(sides)]
        self.add(rings,[tuple(reversed(range(sides))),tuple(range(sides,2*sides))]
                 +[(i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides)],material)

    def strip(self, left,right,z_left,z_right, thickness,material):
        """Create a sloped continuous ribbon using matching rails."""
        count = len(left)
        def height(value,i):
            return value if isinstance(value,(int,float)) else value[i]
        points = [(x,y,height(zlist,i)+dz)
                  for dz in (-thickness,0)
                  for edge,zlist in ((left,z_left),(right,z_right))
                  for i,(x,y) in enumerate(edge)]
        faces = []
        for i in range(count-1):
            lower=(i,i+count,i+count+1,i+1)
            upper=tuple(x+2*count for x in reversed(lower))
            faces.extend((lower,upper,
                          (i,i+1,i+1+2*count,i+2*count),
                          (i+count,i+3*count,i+3*count+1,i+count+1)))
        faces.extend([(0,2*count,3*count,count),
                      (count-1,2*count-1,4*count-1,3*count-1)])
        self.add(points,faces,material)

    def edge_beam(self,a,b,depth,low,high,material):
        angle=atan2(b[1]-a[1],b[0]-a[0])
        self.box((a[0]+b[0])/2,(a[1]+b[1])/2,low,
                 hypot(b[0]-a[0],b[1]-a[1]),depth,high-low,material,angle)


class Building:
    def __init__(self, campus):
        self.campus = campus
        self.scene = bpy.context.scene
        self.scene.name = "松涛园食堂 359"
        self.scene.unit_settings.system = 'METRIC'
        self.scene.unit_settings.scale_length = 1.0
        self.collection = bpy.data.collections.new("Campus_Model")
        self.scene.collection.children.link(self.collection)
        self.diagnostics = bpy.data.collections.new("Inspection")
        self.scene.collection.children.link(self.diagnostics)
        self.groups = {}
        self.controls = []
        self.records = []
        self.room_lookup = {}
        self.paths = []
        self.contacts = []
        self.object_lookup = {}
        self.materials = {}
        for name, color in MATERIALS.items():
            material = bpy.data.materials.new(name)
            material.diffuse_color = (*color,1.0)
            material.use_nodes = True
            bsdf = material.node_tree.nodes.get("Principled BSDF")
            bsdf.inputs["Base Color"].default_value = (*color,1.0)
            bsdf.inputs["Roughness"].default_value = .29 if "glass" in name else .63
            if name in ("skylight","opal"):
                bsdf.inputs["Emission Color"].default_value=(*color,1.0)
                bsdf.inputs["Emission Strength"].default_value=.63 if name=="skylight" else .84
            if name in ("rail_glass","glass","turntable_glass"):
                material.surface_render_method="DITHERED"
                bsdf.inputs["Alpha"].default_value={"rail_glass":.18,"glass":.76,"turntable_glass":.32}[name]
                bsdf.inputs["Roughness"].default_value=.16
            self.materials[name]=material

    def group(self, name):
        if name not in self.groups:
            container=bpy.data.collections.new(name)
            self.collection.children.link(container)
            self.groups[name]=container
        return self.groups[name]

    def issue(self, component, label, mesh, role, group, source, state="inferred", walk="", room=None):
        if component in self.object_lookup:
            raise ValueError(f"duplicate component {component}")
        if not mesh.faces:
            raise ValueError(f"empty component {component}")
        instance_mesh=bpy.data.meshes.new(component)
        instance_mesh.from_pydata(mesh.vertices,[],mesh.faces)
        slot_names=list(dict.fromkeys(mesh.materials))
        slots={n:i for i,n in enumerate(slot_names)}
        for n in slot_names:
            instance_mesh.materials.append(self.materials[n])
        instance_mesh.polygons.foreach_set("material_index",[slots[n] for n in mesh.materials])
        instance_mesh.polygons.foreach_set("use_smooth",mesh.smoothing)
        instance_mesh.update()
        obj=bpy.data.objects.new(label,instance_mesh)
        self.group(group).objects.link(obj)
        obj["component_id"]=component
        obj["part_id"]=self.campus["part_id"]
        obj["entity_id"]=self.campus["entity_id"]
        obj["geometry_revision"]=self.campus["geometry_revision"]
        obj["role"]=role
        obj["evidence_state"]=state
        obj["source_ids_json"]=json.dumps(["ST359-"+s for s in source])
        obj["white_model_group"]=group
        if walk:
            obj["walk_role"]=walk
        if room:
            obj["room_id"]=room
            self.room_lookup[room]["fixture_ids"].append(component)
        self.object_lookup[component]=obj
        return obj

    def room(self, room_id, level, name, function_name, state, source, boundaries=None):
        record={"id":room_id,"level":level,"name":name,"use":function_name,"state":state,
                "source_ids":["ST359-"+s for s in source], "fixture_ids":[]}
        if boundaries:
            record["bounds_xy_m"]=boundaries
        self.records.append(record)
        self.room_lookup[room_id]=record
        return record

    def control(self,obj,idx):
        point=tuple(obj.data.vertices[idx].co)
        self.controls.append({"component_id":obj["component_id"],"vertex_index":idx,
                              "expected_xyz":list(point)})

