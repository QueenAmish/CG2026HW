"""Render the same campus surfaces and libraries in small spatial views."""

import argparse
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_map import HERE, attach, camera, digest, library_collection, mesh_object, read, write


def intersects(box, bounds, margin=10.):
    return (box[1][0] >= bounds[0] - margin and box[0][0] <= bounds[2] + margin and
            box[1][1] >= bounds[1] - margin and box[0][1] <= bounds[3] + margin)


class ScopedRenderer:
    def __init__(self, root):
        self.root = root
        self.output = root / "预览"
        self.output.mkdir(exist_ok=True)
        self.manifest = read(root / "地图输入清单.json")
        self.details = {row["part_id"]: (row, read(root / "装配记录" / f"{row['part_id'][-6:]}.json"))
                        for row in self.manifest["detailed"]}
        surface = read(root / "组合地表.json.gz")
        self.verts = np.asarray(surface["vertices"], dtype=float)
        self.faces = np.asarray(surface["faces"], dtype=np.int32)
        self.palette = surface["materials"]
        xy = self.verts[self.faces[:, :3], :2]
        self.low, self.high = xy.min(axis=1), xy.max(axis=1)
        self.pilot = read(root / "环境样段.json")
        self.reports = {}

    def ground(self, scene, bounds):
        a, b, c, d = bounds
        keep = ((self.high[:, 0] >= a) & (self.low[:, 0] <= c) &
                (self.high[:, 1] >= b) & (self.low[:, 1] <= d))
        faces = self.faces[keep]
        used, mapped = np.unique(faces[:, :3].ravel(), return_inverse=True)
        output = np.column_stack([mapped.reshape(-1, 3), faces[:, 3]]).tolist()
        terrain = attach(scene.collection, "同一组合地表 · 出图裁片")
        mesh_object(terrain, "校园组合地表", self.verts[used].tolist(), output, self.palette)

    def scope(self, bounds, isolated=False):
        bpy.ops.wm.open_mainfile(filepath=str(self.root / "底图输入.blend"), load_ui=False, use_scripts=False)
        scene = bpy.context.scene
        for key in ("Terrain_Display", "Vegetation_Procedural_Proxies"):
            collection = bpy.data.collections[key]
            collection.hide_render = collection.hide_viewport = True
        if isolated:
            deck = bpy.data.collections.get("Deck_Preview")
            if deck:
                deck.hide_render = deck.hide_viewport = True
        self.ground(scene, (bounds[0] - 5, bounds[1] - 5, bounds[2] + 5, bounds[3] + 5))
        assembly = attach(scene.collection, "同一地图 · 可见楼栋")
        massing = bpy.data.collections["Building_Massing"]
        included = []
        for obj in list(massing.objects):
            part = obj.get("part_id")
            record = self.details.get(part)
            if record:
                source, local = record
                if intersects(local["bounds_xyz"], bounds):
                    assembly.children.link(library_collection(self.root / source["asset"], local["exterior"]))
                    included.append(part)
                massing.objects.unlink(obj)
            elif isolated:
                points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
                envelope = [[min(p[i] for p in points) for i in range(3)], [max(p[i] for p in points) for i in range(3)]]
                if not intersects(envelope, bounds):
                    massing.objects.unlink(obj)
        pilot = attach(scene.collection, "B3A-01 · 环境试制图层")
        if intersects(((577., -124.), (648., 9.)), bounds, margin=0.):
            for item in self.pilot["objects"]:
                mesh_object(pilot, item["name"], item["vertices"], item["faces"], [item])
        return scene, included

    def image(self, scene, name, resolution, view, entries, flat=False):
        scene.camera = view
        scene.render.engine = "BLENDER_WORKBENCH"
        scene.display.render_aa = "5"
        style = scene.display.shading
        style.light = "FLAT" if flat else "STUDIO"
        style.studio_light = "outdoor.sl"
        style.show_cavity = False
        style.show_shadows = False
        style.show_specular_highlight = False
        scene.render.image_settings.file_format = "PNG"
        scene.render.resolution_x, scene.render.resolution_y = resolution
        scene.render.resolution_percentage = 100
        path = self.output / (name + ".png")
        scene.render.filepath = str(path)
        print("RENDER", name, len(entries), flush=True)
        bpy.ops.render.render(write_still=True)
        self.reports[name] = {"sha256": digest(path), "loaded_building_parts": sorted(entries),
                              "camera_xyz_m": list(view.location), "size_px": list(resolution)}

    def mosaic(self, row, col):
        width, height = 440, 464
        left = -880 + col * width
        upper = 696 - row * height
        x, y = left + width / 2, upper - height / 2
        bounds = left, upper-height, left+width, upper
        scene, ids = self.scope(bounds)
        target = camera(bpy.data.collections["Review_Cameras"], "正射分区", (x, y, 460.), (x, y, 0.), ortho=width)
        target.data.sensor_fit = "HORIZONTAL"
        self.image(scene, f"ortho_{row}_{col}", (width, height), target, ids, flat=True)

    def neighbourhood(self, name):
        bounds = (415., -220., 789., 151.)
        scene, ids = self.scope(bounds, isolated=True)
        shots = bpy.data.collections["Review_Cameras"]
        stations = self.pilot["stations"]
        if name == "pilot_ortho":
            view = camera(shots, "园东俯瞰", (572., -51., 250.), (572., -51., 0.), ortho=195.)
        elif name == "lakeside":
            x, y, z = stations[15]["foot_xyz_m"]
            view = camera(shots, "湖岸眼高", (x,y,z+1.65), (550.,-54.,14.8), lens=30.)
        else:
            x, y, z = stations[-23]["foot_xyz_m"]
            view = camera(shots, "广场眼高", (x,y,z+1.65), (627.,-.70,z+1.35), lens=31.)
        self.image(scene, name, (1390, 1000), view, ids)


def run(root, scope):
    renderer = ScopedRenderer(root)
    if scope in {"pilot", "all"}:
        for shot in ("pilot_ortho", "lakeside", "square"):
            renderer.neighbourhood(shot)
    if scope in {"mosaic", "all"}:
        for row in range(3):
            for col in range(4):
                renderer.mosaic(row, col)
    if not renderer.reports:
        raise ValueError("无有效视图")
    write(renderer.output / ("分区出图-" + scope + ".json"), {"maps": renderer.reports,
          "map_sha256": digest(root / "中山大学南校园_校园地图.blend"),
          "scope": "Same asset libraries, derived ground, and pilot faces as the master map, clipped for render memory.",
          "workbench_shadow_and_cavity": False})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE)
    parser.add_argument("--scope", choices=("pilot", "mosaic", "all"), default="all")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    run(args.root.resolve(), args.scope)
