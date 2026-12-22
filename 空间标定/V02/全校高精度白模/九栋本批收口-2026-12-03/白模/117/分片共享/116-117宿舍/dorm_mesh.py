"""Editable white-model geometry primitives and campus object metadata."""

import json
from math import cos, pi, sin

import bpy
from mathutils import Vector


class Geometry:
    def __init__(self):
        self.vertices = []
        self.faces = []

    def push(self, vertices, faces):
        n = len(self.vertices)
        self.vertices.extend(tuple(p) for p in vertices)
        self.faces.extend(tuple(n + i for i in face) for face in faces)

    def box(self, x0, x1, y0, y1, z0, z1):
        if min(x1 - x0, y1 - y0, z1 - z0) <= .0001:
            raise ValueError(f"Invalid box {(x0, x1, y0, y1, z0, z1)}")
        self.prism([(x0,y0), (x1,y0), (x1,y1), (x0,y1)], z0, z1)

    def prism(self, outline, base, top):
        """Extrude a convex ring with counterclockwise top normal."""
        if top <= base:
            raise ValueError("Prism requires positive height")
        n = len(outline)
        faces = [tuple(reversed(range(n))), tuple(range(n, n * 2))]
        faces.extend((j, (j+1)%n, (j+1)%n+n, j+n) for j in range(n))
        self.push([(x,y,z) for z in (base,top) for x,y in outline], faces)

    def chamfer_box(self, x0,x1,y0,y1,z0,z1,corner=.018):
        c = min(corner, (x1-x0)*.20, (y1-y0)*.20)
        self.prism([(x0+c,y0),(x1-c,y0),(x1,y0+c),(x1,y1-c),
                    (x1-c,y1),(x0+c,y1),(x0,y1-c),(x0,y0+c)], z0,z1)

    def tube(self, a,b,rad, n=10, rad_top=None):
        start,end = Vector(a),Vector(b)
        direction = end - start
        if direction.length < 1e-5:
            raise ValueError("Tube requires different endpoints")
        along = direction.normalized()
        side = along.cross(Vector((0,0,1) if abs(along.z) < .91 else (0,1,0))).normalized()
        up = along.cross(side)
        top = rad if rad_top is None else rad_top
        verts = [
            p + r * (side * cos(2*pi*i/n) + up * sin(2*pi*i/n))
            for p,r in ((start,rad),(end,top))
            for i in range(n)
        ]
        faces = [tuple(reversed(range(n))), tuple(range(n,n*2))]
        faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
        self.push(verts,faces)

    def between(self, x0,x1,y0,y1,z0,z1, side):
        """Wall-centric horizontal coordinate plus normal coordinate."""
        if side == "x":
            self.box(x0,x1,y0,y1,z0,z1)
        elif side == "y":
            self.box(y0,y1,x0,x1,z0,z1)
        else:
            raise ValueError(f"Unknown wall axis {side}")

    def add_mirrored(self, other, transform, mirror=False):
        faces = [tuple(reversed(face)) for face in other.faces] if mirror else other.faces
        self.push([transform(p) for p in other.vertices],faces)


def collection(parent, name):
    child = bpy.data.collections.new(name)
    parent.children.link(child)
    return child


class BuildingMeshes:
    """Attach every physical component to a stable campus identity."""

    def __init__(self, scene, frame, inputs, evidence_prefix):
        self.frame, self.inputs, self.tag = frame, inputs, evidence_prefix
        self.model = collection(scene.collection, "Campus_Model")
        self.context = collection(scene.collection, "Ground_reference_context")
        self.rig = collection(scene.collection, "Review")
        self.site = collection(self.model, "Ground_and_entries")
        self.found = collection(self.model, "Footing")
        self.roof = collection(self.model, "Roof_shell")
        self.materials = {}
        self.verify_points = []
        self.active_floor = None
        specs = {
            "plaster": (0.77,0.77,0.76), "pilaster": (0.86,0.86,0.85),
            "base": (.50,.51,.51), "roof": (.52,.53,.53),
            "window": (.42,.43,.44), "pane": (.74,.76,.77),
            "metal": (.52,.53,.53), "structure": (.68,.69,.69),
            "floor": (.72,.73,.72), "door": (.60,.61,.62),
            "interior": (.81,.81,.80), "ceramic": (.83,.83,.82),
            "furniture": (.72,.71,.69), "seat_cushion":(.45,.48,.50), "bed": (.82,.82,.81),
            "ground": (.57,.59,.58), "paving": (.66,.67,.66),
            "text": (.33,.34,.34), "darker": (.47,.47,.46),
            "facing": (.62,.601,.585), "brick": (.63,.608,.586), "mortar": (.52,.51,.50),
            "stonework": (.50,.497,.48), "portal_trim": (.87,.867,.85),
            "portal_glass": (.38,.42,.43), "frosted": (.72,.75,.75), "nameplate":(.235,.239,.239),
            "seat_metal": (.34,.35,.35), "seat_wood": (.665,.638,.594),
            "seat_polymer": (.31,.33,.34), "seat_arm": (.64,.615,.587),
            "stage_textile": (.356,.34,.334), "window_textile": (.63,.608,.584),
            "hall_floor": (.53,.554,.565), "screen": (.33,.354,.373),
            "light_screen": (.82,.823,.823), "luminaire": (.97,.972,.966),
        }
        for label,rgb in specs.items():
            m=bpy.data.materials.new(label)
            m.diffuse_color=(*rgb,1.0)
            m.roughness=.75
            self.materials[label]=m

    def add(self, key, geometry, role, mat, *, layer=None, state="inferred",
            src=None, walk=None, room=None, fixture=None, bed_slot=None, world=False):
        owner = layer if layer is not None else self.active_floor
        if owner is None:
            raise ValueError(f"No collection for {key}")
        if not geometry.faces:
            raise ValueError(f"Empty component {key}")
        mesh = bpy.data.meshes.new(key)
        points = geometry.vertices if world else [self.frame.xyz(c) for c in geometry.vertices]
        # Store small local coordinates at an absolute world translation. This
        # retains float precision and allows component-level manipulation.
        local_origin = points[0]
        local_vertices = [tuple(p[i]-local_origin[i] for i in range(3)) for p in points]
        mesh.from_pydata(local_vertices, [], geometry.faces)
        mesh.update()
        mesh.materials.append(self.materials[mat])
        item = bpy.data.objects.new(key,mesh)
        owner.objects.link(item)
        item.location = local_origin
        item["part_id"] = self.inputs["part_id"]
        item["entity_id"] = self.inputs["entity_id"]
        item["geometry_revision"] = self.inputs["geometry_revision"]
        item["component_id"] = key
        item["role"] = role
        item["evidence_state"] = state
        item["source_ids_json"] = json.dumps(src or [self.tag+"-DESIGN"], ensure_ascii=False)
        if walk is not None:
            item["walk_role"] = walk
        if room is not None:
            item["room_id"] = room
        if fixture is not None:
            item["fixture_kind"] = fixture
        if bed_slot is not None:
            item["bed_slot"] = bed_slot
        return item, points

    def create(self, key, geometry, role, mat, **kwargs):
        return self.add(key, geometry, role, mat, **kwargs)[0]

    def add_checks(self, obj, points, point_ids):
        for index in point_ids:
            self.verify_points.append({"component_id":obj["component_id"],
                                       "vertex_index":index, "expected_xyz":list(points[index])})

    def wall_bands(self, geometry, lo, hi, inner, outer, bottom, top, openings, axis="x"):
        """Run a wall between fully cut horizontal openings.

        Each opening is (run_min, run_max, sill, head) in wall coordinates.
        """
        x = lo
        for left,right,sill,head in sorted(openings):
            if not (x <= left + 1e-7 and left < right <= hi + 1e-7 and bottom <= sill < head <= top):
                raise ValueError(f"Invalid opening {lo,hi,bottom,top,left,right,sill,head}")
            if left - x > .0002:
                geometry.between(x,left,inner,outer,bottom,top,axis)
            if sill - bottom > .0002:
                geometry.between(left,right,inner,outer,bottom,sill,axis)
            if top - head > .0002:
                geometry.between(left,right,inner,outer,head,top,axis)
            x = right
        if hi - x > .0002:
            geometry.between(x,hi,inner,outer,bottom,top,axis)


def frame_opening(geometry, opening, edge, thickness, axis="x", width=.043, open_floor=False):
    l,r,b,t = opening
    geometry.between(l,l+width,edge,edge+thickness,b,t,axis)
    geometry.between(r-width,r,edge,edge+thickness,b,t,axis)
    geometry.between(l+width,r-width,edge,edge+thickness,t-width,t,axis)
    if not open_floor:
        geometry.between(l+width,r-width,edge,edge+thickness,b,b+width,axis)


def glazing(frames, glass, opening, edge, thickness, axis="x", panes=2, transom=False):
    l,r,b,t = opening
    frame_opening(frames,opening,edge,thickness,axis,width=.043)
    for idx in range(1,panes):
        u = l + idx*(r-l)/panes
        frames.between(u-.022,u+.022,edge,edge+thickness,b+.043,t-.043,axis)
    upper = t - .35 if transom else t
    if transom:
        frames.between(l+.043,r-.043,edge,edge+thickness,upper-.018,upper+.018,axis)
    for idx in range(panes):
        x0 = l + idx*(r-l)/panes + (.043 if idx == 0 else .022)
        x1 = l + (idx+1)*(r-l)/panes - (.043 if idx == panes-1 else .022)
        d = edge + thickness*.60
        glass.between(x0,x1,d,d+.012,b+.043,upper-(.019 if transom else .043),axis)
        if transom:
            glass.between(x0,x1,d,d+.012,upper+.019,t-.043,axis)


def readable_sign(text, xyz, rig, collection_owner, side="north", size=.28, *, font=None, material="text"):
    """Convert location signage to an editable mesh without external fonts."""
    import math
    name="Wayfinding_" + text
    data=bpy.data.curves.new(name,"FONT")
    data.body=text
    if font is not None:
        data.font=font
    data.align_x="CENTER"
    data.align_y="CENTER"
    data.size=size
    data.extrude=.006
    data.materials.append(rig.materials[material])
    obj=bpy.data.objects.new(name,data)
    collection_owner.objects.link(obj)
    obj.location=rig.frame.xyz(xyz)
    az=math.atan2(rig.frame.long[1],rig.frame.long[0])
    side_rotation={"north":math.pi,"south":0.,"west":-math.pi/2,"east":math.pi/2}
    obj.rotation_euler=(math.pi*.5,0.,az+side_rotation[side])
    bpy.context.view_layer.update()
    mesh=bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    item=bpy.data.objects.new(name,mesh)
    collection_owner.objects.link(item)
    item.matrix_world=obj.matrix_world.copy()
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.curves.remove(data)
    item["part_id"]=rig.inputs["part_id"]
    item["entity_id"]=rig.inputs["entity_id"]
    item["geometry_revision"]=rig.inputs["geometry_revision"]
    item["component_id"]=name
    item["role"]="signage"
    item["evidence_state"]="documented"
    item["source_ids_json"]=json.dumps([rig.tag+"-MAP"])
    return item

