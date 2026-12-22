"""Editable mesh and metadata helpers for the north building at 427."""
from __future__ import annotations

import json
from math import cos, pi, sin
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon


TONES = {
    "wall": (.85, .840, .815, 1), "plaster": (.90, .894, .870, 1),
    "pier": (.68, .650, .615, 1), "masonry": (.75, .733, .695, 1),
    "stone": (.79, .781, .751, 1), "joint": (.66, .651, .621, 1),
    "rail": (.83, .823, .796, 1), "roof": (.61, .60, .568, 1),
    "tile": (.69, .678, .630, 1), "soffit": (.81, .80, .759, 1),
    "metal": (.54, .552, .544, 1), "glass": (.63, .685, .682, 1),
    "shadow": (.485, .490, .474, 1), "slab": (.74, .751, .722, 1),
    "site": (.787, .791, .760, 1), "court": (.687, .711, .701, 1),
    "paint": (.87, .875, .849, 1), "wood": (.665, .630, .579, 1),
    "finish": (.755, .770, .745, 1), "light": (.96, .949, .92, 1),
    "cabinet": (.778, .788, .761, 1), "fixture": (.67, .683, .653, 1),
    "soft": (.595, .610, .595, 1), "letter": (.50, .479, .434, 1),
}


class Model:
    def __init__(self, folder):
        self.folder = folder
        self.input = json.loads((folder / "campus_input.json").read_text(encoding="utf8"))
        self.design = json.loads((folder / "开工图坐标.json").read_text(encoding="utf8"))
        self.site = json.loads((folder / "site_427.json").read_text(encoding="utf8"))
        axes = self.design["axes"]
        self.base = Vector([*axes["anchor_xy_m"], 0])
        self.u = Vector([*axes["u_unit"], 0])
        self.v = Vector([*axes["v_unit"], 0])
        self.levels = {row["id"]: row["floor_z_m"] for row in self.design["levels"]}
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.name = "427 曾宪梓堂北院"
        scene.unit_settings.system = "METRIC"
        scene.unit_settings.scale_length = 1.0
        scene.render.engine = "BLENDER_WORKBENCH"
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGB"
        scene.display.render_aa = "8"
        shading = scene.display.shading
        shading.light = "STUDIO"
        shading.studio_light = "paint.sl"
        shading.color_type = "MATERIAL"
        shading.show_shadows = True
        shading.show_cavity = True
        shading.cavity_type = "BOTH"
        shading.cavity_ridge_factor = 1.05
        shading.cavity_valley_factor = 1.15
        shading.curvature_ridge_factor = .95
        shading.curvature_valley_factor = 1.0
        shading.background_type = "WORLD"
        scene.world = bpy.data.worlds.new("427 neutral review")
        scene.world.color = (.72, .736, .755)
        self.scene = scene
        self.root = self.collection("Campus_Model", scene.collection)
        self.exterior = self.collection("427 外墙和入口", self.root)
        self.roof = self.collection("427 屋面", self.root)
        self.ground = self.collection("427 场地", self.root)
        alts = self.collection("427 多边附体候选", self.root)
        alts["description"] = "规划图端部轮廓显示候选，可分别关闭两子集合"
        self.alt = {key: self.collection(name, alts) for key, name in (
            ("west", "427 西端附体候选"), ("east", "427 东端附体候选"))}
        self.floor = {lv: self.collection(f"427 {lv} 楼层及室内", self.root) for lv in self.levels}
        self.review = self.collection("427 审阅相机", scene.collection)
        self.historical_candidates = self.collection("427 旧照陈设候选", scene.collection)
        self.historical_candidates.hide_viewport = True
        self.historical_candidates.hide_render = True
        self.historical_candidates["description"] = "候选单独启用。半身形体仅依旧正照估读，人物身份、侧背与现状待核。"
        self.materials = {}
        self.components = {}
        self.controls = []
        self.rooms = []
        self.paths = []
        self.contacts = []
        self.font = None
        choices = (
            Path("C:/Windows/Fonts/simhei.ttf"),
            Path("C:/Windows/Fonts/msyh.ttc"),
            Path("C:/Windows/Fonts/simsun.ttc"),
        )
        for path in choices:
            if path.is_file():
                try:
                    self.font = bpy.data.fonts.load(str(path))
                    break
                except RuntimeError:
                    continue

    @staticmethod
    def collection(name, parent):
        col = bpy.data.collections.new(name)
        parent.children.link(col)
        return col

    def world(self, point):
        return self.base + self.u * point[0] + self.v * point[1] + Vector((0., 0., point[2]))

    def add_metadata(self, obj, cid, role, level, state, refs, walk, room):
        if cid in self.components:
            raise ValueError(f"Repeated component id {cid}")
        obj["part_id"] = self.input["part_id"]
        obj["component_id"] = cid
        obj["role"] = role
        obj["evidence_state"] = state
        obj["source_ids_json"] = json.dumps(refs or [self.input["geometry_revision"]], ensure_ascii=False)
        if level:
            obj["level_id"] = level
        if room:
            obj["room_id"] = room
        if walk:
            obj["walk_role"] = walk
        self.components[cid] = obj

    def mat(self, name):
        found = self.materials.get(name)
        if found is None:
            found = bpy.data.materials.new("427 " + name)
            found.diffuse_color = TONES[name]
            self.materials[name] = found
        return found

    def mesh(self, cid, vertices, faces, role, material="wall", *, col=None, level=None, state="inferred", refs=None, walk=None, room=None, indices=None):
        bpy_mesh = bpy.data.meshes.new(cid)
        bpy_mesh.from_pydata([self.world(point) for point in vertices], [], faces)
        bpy_mesh.update()
        obj = bpy.data.objects.new(cid, bpy_mesh)
        (col if col is not None else (self.floor.get(level) if level else self.exterior)).objects.link(obj)
        names = [material] if isinstance(material, str) else material
        for name in names:
            bpy_mesh.materials.append(self.mat(name))
        if indices is not None:
            for polygon, index in zip(bpy_mesh.polygons, indices, strict=True):
                polygon.material_index = index
        self.add_metadata(obj, cid, role, level, state, refs, walk, room)
        return obj

    def box(self, cid, bounds, role, material="wall", **meta):
        u0, v0, z0, u1, v1, z1 = bounds
        if not u0 < u1 or not v0 < v1 or not z0 < z1:
            raise ValueError(f"Invalid box {cid}: {bounds}")
        return self.prism(cid, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], z0, z1, role, material, **meta)

    def prism(self, cid, polygon, z0, z1, role, material="wall", **meta):
        polygon = [tuple(p) for p in polygon]
        area = sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(polygon, polygon[1:] + polygon[:1])) / 2
        if area < 0:
            polygon.reverse()
        if abs(area) < 1e-9 or z1 <= z0:
            raise ValueError(f"Invalid prism {cid}")
        coordinates = [Vector((u, v, 0)) for u, v in polygon]
        by_point = {(round(float(p[0]), 7), round(float(p[1]), 7)): i for i, p in enumerate(coordinates)}
        tris = [[p if isinstance(p, int) else by_point[(round(float(p[0]), 7), round(float(p[1]), 7))] for p in tri] for tri in tessellate_polygon([coordinates])]
        n = len(polygon)
        top = [(u, v, z1) for u, v in polygon]
        floor = [(u, v, z0) for u, v in polygon]
        sides = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
        return self.mesh(cid, floor + top, [tuple(reversed(t)) for t in tris] + [tuple(i + n for i in t) for t in tris] + sides, role,
                         material, **meta)

    def grouped_boxes(self, cid, boxes, role, material="wall", **meta):
        vertices, faces = [], []
        for a,b,c,d,e,f in boxes:
            if not a < d or not b < e or not c < f:
                raise ValueError(f"Invalid joined box {cid}")
            i=len(vertices)
            vertices.extend(((a,b,c),(d,b,c),(d,e,c),(a,e,c),(a,b,f),(d,b,f),(d,e,f),(a,e,f)))
            faces.extend(tuple(i+j for j in q) for q in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)))
        return self.mesh(cid, vertices, faces, role, material, **meta)

    def world_anchor(self, obj, index):
        point = obj.matrix_world @ obj.data.vertices[index].co
        self.controls.append({"component_id": obj["component_id"], "vertex_index": index,
                              "expected_xyz": [round(float(v), 5) for v in point]})

    def path(self, identifier, lv, stations, clearance=.20):
        self.paths.append({"id": identifier, "level": lv,
                           "points": [[round(float(x), 5) for x in self.world(point)] for point in stations],
                           "clearance_m": clearance})

    def register_room(self, source, lv, fixtures):
        row = {"id": source["id"], "level": lv, "name": source["name"], "use": source["use"],
               "state": source["state"], "placement_state": "inferred",
               "fixture_ids": [x["component_id"] if not isinstance(x,str) else x for x in fixtures],
               "source_ids": source.get("source_ids", [])}
        self.rooms.append(row)


def wall_coords(a, b, along, normal, height):
    origin = Vector(a)
    axis = (Vector(b) - origin).normalized()
    outward = Vector((axis.y, -axis.x))
    point = origin + along * axis + normal * outward
    return (point.x, point.y, height)


def wall_prism(model, cid, a, b, s0, s1, n0, n1, z0, z1, role, material, **meta):
    polygon = [wall_coords(a, b, s, n, 0)[:2] for s,n in ((s0,n0),(s1,n0),(s1,n1),(s0,n1))]
    return model.prism(cid, polygon, z0, z1, role, material, **meta)


def wall(model, cid, a, b, z0, z1, openings, *, thickness, material="wall", **meta):
    """Build a wall with hollow apertures and continuous true-depth jambs."""
    span = (Vector(a) - Vector(b)).length
    opens = [(max(0., l), min(span, r), max(z0, bot), min(z1, top))
             for l,r,bot,top in openings if r > 1e-5 and l < span - 1e-5 and bot < z1 and top > z0]
    xp = sorted(set(round(v, 5) for v in [0., span] + [v for op in opens for v in op[:2]]))
    zp = sorted(set(round(v, 5) for v in [z0, z1] + [v for op in opens for v in op[2:]]))
    good = set()
    for i,(left,right) in enumerate(zip(xp, xp[1:])):
        for j,(below,above) in enumerate(zip(zp,zp[1:])):
            x,z = (left+right)/2, (below+above)/2
            if not any(l <= x <= r and bot <= z <= top for l,r,bot,top in opens):
                good.add((i,j))
    faces, index = [], {}
    def vertex(i,j,side):
        key = (i,j,side)
        if key not in index:
            index[key] = len(index)
        return index[key]
    for i,j in sorted(good):
        a0,b0,c0,d0 = vertex(i,j,0),vertex(i+1,j,0),vertex(i+1,j+1,0),vertex(i,j+1,0)
        a1,b1,c1,d1 = vertex(i,j,1),vertex(i+1,j,1),vertex(i+1,j+1,1),vertex(i,j+1,1)
        faces.extend(((a1,b1,c1,d1), (d0,c0,b0,a0)))
        if (i-1,j) not in good:
            faces.append((a0,a1,d1,d0))
        if (i+1,j) not in good:
            faces.append((b1,b0,c0,c1))
        if (i,j-1) not in good:
            faces.append((a0,b0,b1,a1))
        if (i,j+1) not in good:
            faces.append((d1,c1,c0,d0))
    vertices = [wall_coords(a,b,xp[i],(.5 if side else -.5)*thickness,zp[j]) for i,j,side in index]
    return model.mesh(cid, vertices, faces, "wall", material, walk="obstacle", **meta)


def tube(model, cid, a, b, radius, role, material, *, radius_b=None, sides=12, **meta):
    a,b = Vector(a),Vector(b)
    axis=(b-a).normalized()
    cross=axis.cross(Vector((0,0,1)))
    if cross.length < .001:
        cross=axis.cross(Vector((1,0,0)))
    cross.normalize()
    second=axis.cross(cross).normalized()
    radii=(radius, radius if radius_b is None else radius_b)
    verts=[]
    for i, centre in enumerate((a,b)):
        verts += [tuple(centre + radii[i] * (cos(2*pi*j/sides)*cross + sin(2*pi*j/sides)*second)) for j in range(sides)]
    faces=[tuple(reversed(range(sides))), tuple(range(sides,2*sides))]
    faces += [(i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides)]
    return model.mesh(cid, verts, faces, role, material, **meta)


def pole_between(model, cid, points, radius, role, material, **meta):
    for i,(a,b) in enumerate(zip(points, points[1:])):
        tube(model,f"{cid}-{i+1}",a,b,radius,role,material,**meta)


def lettering(model,cid,text,position,width,height,role="trim",material="letter",**meta):
    if model.font is None:
        raise RuntimeError("No installed CJK font for building signs")
    txt = bpy.data.curves.new(cid,"FONT")
    txt.font = model.font
    txt.body = text
    txt.align_x = "CENTER"
    txt.align_y = "CENTER"
    txt.extrude = .025
    txt.bevel_depth = .004
    holder = bpy.data.objects.new(cid,txt)
    col = meta.pop("col",model.exterior)
    col.objects.link(holder)
    txt.materials.append(model.mat(material))
    bpy.context.view_layer.objects.active = holder
    holder.select_set(True)
    bpy.context.view_layer.update()
    dims=holder.dimensions
    scale_x,scale_y=width/max(dims.x,.01),height/max(dims.y,.01)
    offset=model.world(position)
    facing=-1 if meta.pop("facing", "south")=="north" else 1
    axis_u=model.u*scale_x*facing
    axis_h=Vector((0,0,scale_y))
    axis_n=-model.v*facing
    holder.matrix_world=Matrix(((axis_u.x,axis_h.x,axis_n.x,offset.x),
                               (axis_u.y,axis_h.y,axis_n.y,offset.y),
                               (axis_u.z,axis_h.z,axis_n.z,offset.z),
                               (0,0,0,1)))
    bpy.ops.object.convert(target="MESH")
    obj=bpy.context.view_layer.objects.active
    obj.select_set(False)
    model.add_metadata(obj,cid,role,meta.get("level"),meta.get("state","photo_estimated"),meta.get("refs"),None,None)
    return obj



