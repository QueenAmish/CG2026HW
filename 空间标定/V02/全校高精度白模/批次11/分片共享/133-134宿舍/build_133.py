"""Generate the editable six-level display model for 133, with actual north lift landings."""

import json

import bpy

from north_plan import Courtyard133
import build_yard as shared
from north_lift import NorthLift, normalize_evidence
from white_mesh import frame_opening, glazing
from yard_fittings import public_wet


class Dorm133(shared.Yard):
    def __init__(self, folder, scene):
        super().__init__(folder, scene)
        self.lift = NorthLift(self, self.opt["elevator_attachment"])

    def wing(self, level, z, cap, n, panel, frames):
        groups = [(0., self.w, 3.295, self.w - .228, self.stairs[0], False),
                  (self.e, self.l, self.e + .218, self.l - 3.343, self.stairs[1], True)]
        for i, (left, right, start, stop, stair, shower) in enumerate(groups, 1):
            name = level + ("-public-wash-and-shower" if shower else "-public-toilet")
            fixtures, door, routes = public_wet(self.b, name, start, stop, self.s, self.d - .249, z, cap, shower)
            use, label = ("public_shower", "共用盥洗淋浴") if shower else ("public_toilet", "公共卫生间")
            self.room(name, level, use, label, fixtures)
            for j, route in enumerate(routes, 1):
                u = route[0][0]
                self.path(f"{name}-stall-{j}", level, [(u, self.cy, z), (u, self.s - .209, z), *route], .126)
            openings = [*stair.openings(z), door]
            self.b.wall_bands(panel, left, right, self.s - .108, self.s, z, cap, openings)
            for opening in openings:
                frame_opening(frames, opening, self.s - .104, .077, open_floor=True)
            if n:
                stair.guard(self.b, f"{level}-stair-{i}", z)
            self.room(f"{level}-stair-{i}", level, "stairwell", "双跑实体梯间", [])
            if n + 1 < len(self.floors):
                route = stair.connect(self.b, f"{level}-stair-{i}", z, self.floors[n + 1] - z, self.cy)
                self.path(f"{level}-to-L{n+2}-stair-{i}", f"L{n+2}", route, .205)

    def perimeter(self, n, z, cap, wall, frames, panes, trim):
        b = self.b
        south = []
        for i, (a, c) in enumerate(zip(self.bays, self.bays[1:])):
            x = (a + c) / 2
            for u in (x - 1.08, x + 1.08):
                opening = (u - .793, u + .793, z + .933, z + 2.283)
                south.append(opening)
                glazing(frames, panes, opening, .094, .076, panes=2, transom=True)
                trim.chamfer_box(opening[0] - .087, opening[1] + .087, -.216, .014,
                                 opening[2] - .082, opening[2], .013)
            if i:
                trim.chamfer_box(a - .112, a + .112, -.198, -.002, z - .005, cap - .105, .020)
            trim.chamfer_box(x - 1.998, x + 1.998, -.231, -.001, z + 2.322, z + 2.418, .019)
        b.wall_bands(wall, 0., self.l, 0., .232, z, cap, south)
        # The horizontal belt covers the actual slab edge. Vertical ribs stop at the belt.
        trim.chamfer_box(0., self.l, -.142, -.004, cap - .111, cap + .181, .016)

        entry = self.lift.shell_portal(z)
        north = [entry]
        frame_opening(frames, entry, self.s - .125, .114, open_floor=True, width=.068)
        for a, c in zip(self.bays, self.bays[1:]):
            x = (a + c) / 2.
            opening = (x - 1.108, x + 1.108, z + 1.081, z + 2.211)
            if opening[0] <= self.w + .21 or opening[1] >= self.e - .21:
                continue
            if opening[0] <= entry[1] + .26 and opening[1] >= entry[0] - .26:
                continue
            north.append(opening)
            glazing(frames, panes, opening, self.s - .171, .085, panes=3)
            trim.chamfer_box(opening[0] - .088, opening[1] + .088, self.s - .005, self.s + .126,
                             opening[2] - .091, opening[2], .011)
        b.wall_bands(wall, self.w, self.e, self.s - .23, self.s, z, cap, north)

        for left, right, core in ((0., self.w, self.stairs[0]), (self.e, self.l, self.stairs[1])):
            wet = (left + right) / 2 + (1.62 if left == 0. else -1.58)
            openings = [(core.x - .69, core.x + .69, z + .936, z + 2.471),
                        (wet - .66, wet + .66, z + 1.59, z + 2.299)]
            b.wall_bands(wall, left, right, self.d - .233, self.d, z, cap, openings)
            for opening in openings:
                glazing(frames, panes, opening, self.d - .165, .079, panes=2)
            top = openings[1][3]
            for j in range(4):
                h = top - .623 + .147 * j
                trim.box(wet - .603, wet + .603, self.d - .059, self.d + .046, h, h + .026)

        for a in (self.w - .217, self.e):
            openings = [(self.s + 1.41, self.s + 2.725, z + 1.37, z + 2.195),
                        (self.s + 4.014, self.s + 5.201, z + 1.45, z + 2.205)]
            b.wall_bands(wall, self.s, self.d - .233, a, a + .217, z, cap, openings, axis="y")
            for opening in openings:
                glazing(frames, panes, opening, a + .08, .079, axis="y", panes=2)

        for side, u in (("west", 0.), ("east", self.l - .231)):
            openings = [(1.317, 2.923, z + 1.03, z + 2.318),
                        (self.s + 1.74, self.s + 3.46, z + 1.08, z + 2.45)]
            if side == "east":
                openings.append((self.s + 4.02, self.s + 5.28, z + 1.426, z + 2.228))
            for opening in openings:
                glazing(frames, panes, opening, u + .065, .079, axis="y", panes=2, transom=True)
            if n == 0 and side == "west":
                door = (self.cy - 1.007, self.cy + 1.007, z, z + 2.43)
                openings.append(door)
                frame_opening(frames, door, .066, .109, axis="y", open_floor=True, width=.064)
                frames.box(.129, .988, self.cy - .931, self.cy - .893, z + .016, z + 2.353)
                frames.tube((.87, self.cy - .88, z + 1.086), (.87, self.cy - .851, z + 1.086), .018)
            b.wall_bands(wall, 0., self.d - .233, u, u + .231, z, cap, openings, axis="y")

    def storey(self, n):
        super().storey(n)
        self.lift.add_floor(n)

    def roof(self):
        super().roof()
        self.lift.add_top()

    def run(self):
        data = super().run()
        data.update(self.lift.manifest())
        data["display_geometry_revision"] = "SYSU-SC-DISPLAY-B11-000019-R001"
        data["primary_floor_count_basis"] = {
            "actual_lower_bound": 6, "state": "inferred",
            "source_ids": ["D133-LEVEL", "D133-LIFT", "D133-ROOF"],
        }
        for level in data["levels"]:
            level["existence_state"] = "documented"
            level["existence_sources"] = ["D133-LEVEL", "D133-LIFT"]
        normalize_evidence(self.b)
        return data


def build(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.name = "SYSU 133 Courtyard Dorm"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.
    options = shared.read(folder / "design.json")
    shared.YardPlan = lambda outline: Courtyard133(outline, options)
    dorm = Dorm133(folder, scene)
    manifest = dorm.run()
    shared.camera_preview(dorm, scene)
    scene["display_name"] = manifest["display_name"]
    scene["part_id"] = manifest["part_id"]
    (folder / "model.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                                      encoding="utf-8")
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "model.blend"), compress=True)
