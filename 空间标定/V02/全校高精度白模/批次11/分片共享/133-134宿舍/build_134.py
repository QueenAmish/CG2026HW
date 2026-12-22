"""Generate 134's eight modelled levels, private suites, and surveyed rear lift."""

import gzip
import json
import sys

import bpy
from mathutils import Vector

from north_plan import HERE, Plate134, rectangle
from north_lift import NorthLift, normalize_evidence
from fittings_134 import service_fittings, six_beds, suite_bath
from build_yard import Yard, camera_preview, read
from white_mesh import BuildingMeshes, Geometry, collection, frame_opening, glazing
from yard_fittings import furniture

sys.path.insert(0, str(HERE.parent / "124-125宿舍"))
from gallery_fittings import balcony_fixtures, ceiling_service
from gallery_stairs import StairCore


class PlateLift(NorthLift):
    def add_floor(self, n):
        super().add_floor(n)
        yard, record = self.yard, self.landings[-1]
        z = yard.floors[n]
        old_route = next(item for item in yard.paths if item["id"] == record["hall_access_route_id"])
        yard.paths.remove(old_route)
        yard.path(old_route["id"], record["level"],
                  [(self.mid, yard.cy, z), (self.mid, self.div - .763, z),
                   (self.mid, self.div - .331, z)], .226)
        # Here the bridge is part of the back gallery. The guards stay beyond
        # the east-west walking line, with a lateral opening at each side.
        guard = yard.b.active_floor.objects[record["walkway_guard"]]
        geometry = Geometry()
        for side in (self.left + .09, self.right - .09):
            geometry.tube((side, self.div - .72, z + 1.08), (side, self.div - .033, z + 1.08), .028)
            for k in range(5):
                y = self.div - .712 + k * .166
                geometry.tube((side, y, z), (side, y, z + 1.077), .014)
        guard.data.clear_geometry()
        guard.data.from_pydata([Vector(yard.f.xyz(p)) - guard.location for p in geometry.vertices],
                               [], geometry.faces)
        guard.data.update()
        if n == 0:
            self.link_wings(z)

    def link_wings(self, z):
        yard, b = self.yard, self.yard.b
        cap = yard.floors[1] - .229
        self.link_records = []
        for side, (left, right, front, rear) in zip(("west", "east"), yard.f.link_boxes(self.spec)):
            mid = (left + right) / 2
            key = "L1-lift-link-" + side
            floor, structure, rail = Geometry(), Geometry(), Geometry()
            floor.box(left, right, front, rear, z - .229, z)
            structure.chamfer_box(left + .012, right - .012, rear - .345, rear,
                                   cap - .199, cap - .002, .016)
            for u in (left + .075, right - .075):
                structure.chamfer_box(u - .074, u + .074, rear - .216, rear - .015, z, cap - .18, .014)
            rail.chamfer_box(left + .055, right - .055, rear - .229, rear - .051, z, z + .43, .012)
            rail.tube((left + .078, rear - .107, z + 1.06),
                      (right - .078, rear - .107, z + 1.06), .027, 12)
            for i in range(1, 9):
                u = left + .08 + i * (right - left - .16) / 9
                rail.tube((u, rear - .107, z + .43), (u, rear - .107, z + 1.06), .012)
            sources = ["D134-LIFT", "D134-DESIGN"]
            b.create(key + "-deck", floor, "floor", "floor", walk="both", src=sources)
            b.create(key + "-frame-and-soffit", structure, "wall", "structure", walk="obstacle", src=sources)
            b.create(key + "-handrail", rail, "railing", "metal", room=key, fixture="wing_handrail",
                     walk="obstacle", src=sources)
            yard.room(key, "L1", "elevator_wing", "首层加梯连接翼", [key + "-handrail"],
                      local_bounds_m=[left, front, right, rear], documented_floor_count=1)
            yard.path(key + "-access", "L1",
                      [(mid, yard.cy, z), (mid, rear - .72, z), (mid, rear - .39, z)], .162)
            self.link_records.append({"side": side, "state": "documented", "floor_count": 1,
                                      "bounds_m": [left, front, right, rear], "floor_mesh": key + "-deck",
                                      "approach_route_id": key + "-access", "guard_mesh": key + "-handrail",
                                      "projection": self.geo(rectangle(left, right, front, rear))})

    def add_top(self):
        front = self.old
        self.old = self.div - .585
        super().add_top()
        self.old = front

    def manifest(self):
        result = super().manifest()
        result["elevator_attachment"]["first_floor_only_link_wings"] = self.link_records
        return result


class Dorm134(Yard):
    def __init__(self, folder, scene):
        self.root, self.scene = folder, scene
        self.input, self.opt = read(folder / "campus_input.json"), read(folder / "design.json")
        self.surface = json.loads(gzip.decompress((folder / "site_display.json.gz").read_bytes()))
        self.f = Plate134(self.input["frozen_plan"])
        self.gate = self.f.door(self.opt)
        self.b = BuildingMeshes(scene, self.f, self.input, "D134")
        self.l, self.d, self.s = self.f.length, self.f.depth, self.f.spine
        self.w, self.e = 0., self.l
        self.c, self.cy = self.f.corridor_south, self.f.corridor_y
        self.cores = (StairCore(1.646, 4.92, 6.185, 9.302),
                      StairCore(self.l - 1.65, 4.92, 6.185, 9.302))
        self.cuts = [3.235 + i * (self.l - 6.47) / 12 for i in range(13)]
        self.suite_bounds = list(zip(self.cuts, self.cuts[1:]))
        self.floors, self.paths, self.rooms = [], [], []
        self.loft = furniture("134-dorm-six")
        self.base = self.surface["floor_z_m"]
        z = self.base
        for height in self.opt["floor_to_floor_m"]:
            self.floors.append(z)
            z += height
        self.top = self.max_top = z
        self.attachment = self.opt["elevator_attachment"]
        self.registered_lift = PlateLift(self, self.attachment)

    def slab(self, level, z, up, holes, *, roof=False):
        # The surveyed lift strip reaches the deck edge, so the last slab
        # tile is only added where there is remaining depth.
        name = "main-plate-roof-slab" if roof else level
        xs = sorted({0., self.l, *(x for left, right, _, _ in holes for x in (left, right))})
        panel = Geometry()
        for left, right in zip(xs, xs[1:]):
            u = (left + right) / 2
            spans = sorted((near, far) for l, r, near, far in holes if l < u < r)
            south = 0.
            for near, far in spans:
                if south < near:
                    panel.box(left, right, south, near, z - .229, z)
                south = far
            if south < self.d:
                panel.box(left, right, south, self.d, z - .229, z)
        role = "roof" if roof else "floor"
        item, points = self.b.add(name, panel, role, role, walk="both", src=["D134-PLAN", "D134-DESIGN"])
        if level in {"L1-continuous-slab", "L6-continuous-slab"}:
            self.b.add_checks(item, points, (0, 2, 6))

    def stairs(self, level, n, z, cap, part, frames):
        for j, stair in enumerate(self.cores, 1):
            left, right = (0., 3.235) if j == 1 else (self.l - 3.235, self.l)
            key = f"{level}-stair-{j}"
            ops = stair.openings(z)
            self.b.wall_bands(part, left, right, self.c - .124, self.c, z, cap, ops)
            for op in ops:
                frame_opening(frames, op, self.c - .123, .115, open_floor=True)
            rib = right - .112 if j == 1 else left
            part.box(rib, rib + .112, .221, self.c - .119, z, cap)
            if n:
                stair.floor_guard(self.b, level, z, key, left, right)
            self.room(key, level, "stairwell", "端部双跑楼梯", [])
            if n + 1 < len(self.floors):
                up = f"L{n+2}"
                route = stair.span_stairs(self.b, key, z, self.floors[n+1] - z, self.cy)
                self.path(f"{level}-to-{up}-stair-{j}", up, route, .183)

    def rear_face(self, level, n, z, cap, ext, frames, glass, trim):
        left, right, _, _, _ = self.f.lift_box(self.attachment)
        if not n:
            left = self.f.link_boxes(self.attachment)[0][0]
            right = self.f.link_boxes(self.attachment)[1][1]
        y = self.d
        door_x = self.gate.lateral
        for a, c in ((0., left), (right, self.l)):
            openings = []
            count = max(1, round((c - a) / 4.3))
            for i in range(count):
                u = a + (c - a) * (i + .50) / count
                half = min(1.25 + .24 * (i % 4 == 1), (c - a) / count * .408)
                if not n and abs(u - door_x) < half + 1.125:
                    continue
                op = (u - half, u + half, z + 1.155, z + 2.272)
                openings.append(op)
                if i % 4 == 0:
                    glazing(frames, glass, op, y - .127, .081, panes=2, transom=True)
                else:
                    for j in range(1, 9):
                        x = u - half + j * 2 * half / 9
                        trim.tube((x, y - .111, op[2]), (x, y - .111, op[3]), .014)
                    trim.tube((op[0], y - .111, op[2] + .123), (op[1], y - .111, op[2] + .123), .021)
                trim.chamfer_box(op[0] - .057, op[1] + .057, y - .20, y + .075,
                                 op[2] - .077, op[2], .010)
            if not n and a < door_x < c:
                door = (door_x - .987, door_x + .987, z, z + 2.434)
                openings.append(door)
                frame_opening(frames, door, y - .141, .117, open_floor=True, width=.058)
                frames.box(door[0] + .064, door[0] + .105, y - .841, y - .012, z + .017, z + 2.383)
                frames.tube((door[0] + .105, y - .736, z + 1.045),
                            (door[0] + .133, y - .736, z + 1.045), .015)
            self.b.wall_bands(ext, a, c, y - .229, y, z, cap, openings)
            trim.chamfer_box(a, c, y - .014, y + .105, cap - .122, cap + .172, .016)

    def ends(self, n, z, cap, ext, frames, glass, trim):
        for i, (left, right) in enumerate(((0., .229), (self.l - .229, self.l))):
            mid = left + .091
            windows = [(v - .615, v + .615, z + 1.08, z + 2.24) for v in (2.20, 6.39, 9.66, 11.10)]
            if i == 0:
                windows[0] = (1.41, 2.96, z + .918, z + 2.284)
            else:
                windows[2] = (8.78, 10.44, z + 1.012, z + 2.314)
            self.b.wall_bands(ext, 0., self.d - .229, left, right, z, cap, windows, axis="y")
            for opening in windows:
                glazing(frames, glass, opening, mid, .078, axis="y", panes=2, transom=True)
            outside = right + .047 if i else left - .047
            trim.tube((outside, 3.31, z - .02), (outside, 3.31, cap + .231), .040, 14)
            trim.box(min(outside, left) - .021, max(outside, right) + .021,
                     3.263, 3.364, z + 1.48, z + 1.519)
        for a, c in ((0., 3.235), (self.l - 3.235, self.l)):
            middle = (a + c) / 2
            opening = (middle - .712, middle + .712, z + .94, z + 2.39)
            self.b.wall_bands(ext, a, c, 0., .221, z, cap, [opening])
            glazing(frames, glass, opening, .098, .091, panes=2, transom=True)

    def balcony(self, level, key, left, right, z, cap, part, frames, glass, trim):
        u = (left + right) / 2
        edge = 1.239
        door = (u - .582, u + .582, z, z + 2.24)
        window = (u + .69, right - .231, z + .917, z + 2.238)
        self.b.wall_bands(part, left, right, edge, edge + .226, z, cap, [door, window])
        frame_opening(frames, door, edge + .025, .137, open_floor=True, width=.045)
        glazing(frames, glass, window, edge + .041, .091, panes=2)
        p = (door[0] - .49, door[0] - .019, z + .033, z + 2.192)
        glazing(frames, glass, p, edge + .062, .073, panes=1)
        trim.box(door[0] - .492, door[1] + .047, edge + .039, edge + .136, z - .012, z + .006)
        trim.chamfer_box(left + .062, right - .062, .024, .173, z, z + .468, .012)
        trim.tube((left + .074, .101, z + 1.078), (right - .076, .101, z + 1.078), .029, 14)
        for j in range(1, 13):
            x = left + .09 + j * (right - left - .18) / 13
            trim.tube((x, .101, z + .469), (x, .101, z + 1.077), .012)
        trim.chamfer_box(left, right, -.108, -.006, cap - .058, cap + .185, .017)
        name = key + "-balcony"
        self.room(name, level, "balcony", "独立南阳台",
                  [balcony_fixtures(self.b, name, left, right, z, cap)],
                  linked_to_suite=key, local_bounds_m=[left, .024, right, edge])
        self.path(name + "-entry-from-suite", level,
                  [(u, 2.27, z), (u, 1.52, z), (u, 1.15, z), (u, .57, z)], .142)

    def suite(self, level, i, left, right, z, cap, part, frames, glass, trim):
        key = f"{level}-dormitory-{i+1:02}"
        c, u = self.c, (left + right) / 2
        self.b.wall_bands(part, left, right, c - .042, c + .127, z, cap,
                          [(u + .41 - .491, u + .41 + .491, z, z + 2.214)])
        door_x = u + .41
        opening = (door_x - .491, door_x + .491, z, z + 2.214)
        frame_opening(frames, opening, c + .011, .111, open_floor=True)
        frames.box(opening[1] - .057, opening[1] - .019, c - .721, c + .017, z + .016, z + 2.179)
        frames.tube((opening[1] - .076, c - .671, z + 1.047),
                    (opening[1] - .108, c - .671, z + 1.047), .013)
        part.chamfer_box(left - .062, left + .062, .052, c - .040, z, cap, .006)
        wash = key + "-ensuite"
        bath_left, bath_right, near, far = left + .13, left + 1.672, 7.93, c - .040
        assets, mouth = suite_bath(self.b, wash, bath_left, bath_right, near, far, z, cap, part, frames)
        self.room(wash, level, "private_bath", "寝室独立卫生间", assets, en_suite_for=key,
                  local_bounds_m=[bath_left, near, bath_right, far])
        self.path(wash + "-entry-from-suite", level,
                  [(door_x, 8.187, z), (door_x, mouth, z), (bath_right + .221, mouth, z),
                   (bath_right - .194, mouth, z), (bath_right - .597, mouth, z)], .142)
        pieces = six_beds(self.loft, self.b, key, left, right, z)
        pieces.append(ceiling_service(self.b, key, left, right, z, cap))
        self.room(key, level, "dormitory", "六人寝室", pieces, beds=6,
                  local_bounds_m=[left, 1.465, right, c], private_bathroom_id=wash, balcony_id=key + "-balcony")
        self.path(key + "-entry-from-hall", level, [(door_x, self.cy, z), (door_x, c + .20, z),
                  (door_x, c - .34, z), (door_x, 8.187, z), (u, 7.778, z), (u, 2.27, z)], .134)
        self.balcony(level, key, left, right, z, cap, part, frames, glass, trim)

    def services(self, z, cap, ext, part, frames, glass, trim):
        options = [
            (0, 2, 2.51, "001", "laundry", "洗衣房", "D134-SERV2019", 51.18, 2019),
            (2, 3, 6.62, "003", "shoe_repair", "鞋履和皮具修理", "D134-SERV2019", 11.07, 2019),
            (3, 4, 3.42, "004", "cycle_repair", "自行车维修", "D134-SERV2019", 22.13, 2019),
            (4, 5, 2.07, "005", "electronics", "电子维修", "D134-SERV2024", 26.83, 2024),
            (5, 6, 2.07, "006", "sewing", "衣物缝补", "D134-SERV2024", 26.83, 2024),
            (6, 7, 2.24, "print", "print", "校园文印", "D134-PRINT", None, 2023),
            (7, 8, 5.21, "duty", "duty", "值班接待", "D134-DESIGN", None, None),
        ]
        for i, j, front, number, use, title, basis, area, year in options:
            left, right = self.cuts[i], self.cuts[j]
            mid, c = (left + right) / 2., self.c
            key = "L1-service-" + number
            hole = (mid - .529, mid + .529, z, z + 2.255)
            self.b.wall_bands(part, left, right, c - .042, c + .126, z, cap, [hole])
            frame_opening(frames, hole, c + .025, .096, open_floor=True)
            frames.box(hole[0] + .035, hole[0] + .074, c - .815, c + .001, z + .017, z + 2.186)
            part.box(left - .063, left + .063, front, c - .042, z, cap)
            part.box(right - .063, right + .063, front, c - .042, z, cap)
            display = (left + .34, right - .34, z + .78, z + 2.397)
            self.b.wall_bands(ext, left, right, front - .192, front, z, cap, [display])
            glazing(frames, glass, display, front - .145, .098, panes=3, transom=True)
            ext.chamfer_box(left + .014, left + .306, .023, .324, z, cap, .015)
            trim.chamfer_box(left, right, -.095, .008, cap - .21, cap + .18, .016)
            trim.chamfer_box(left + .10, right - .07, .04, .153, z, z + .445, .008)
            trim.tube((left + .107, .089, z + 1.04), (right - .079, .089, z + 1.04), .026, 12)
            for k in range(1, 12):
                u = left + .10 + (right - left - .17) * k / 12.
                trim.tube((u, .089, z + .444), (u, .089, z + 1.035), .012)
            items = service_fittings(self.b, key, use, left, right, front + .048, c - .06, z, basis)
            self.room(key, "L1", use, title, items, source_ids=[basis], source_year=year,
                      documented_area_m2=area, public_premises_label=number if area else None,
                      local_bounds_m=[left, front, right, c], layout_state="inferred")
            self.path(key + "-access", "L1", [(mid, self.cy, z), (mid, c + .28, z),
                      (mid, c - .37, z), (mid, max(front + .91, c - 2.25), z)], .184)

    def storey(self, n):
        b = self.b
        level = f"L{n+1}"
        z = self.floors[n]
        top = self.floors[n + 1] if n + 1 < len(self.floors) else self.top
        cap = top - .229
        b.active_floor = collection(b.model, level)
        left, right, a, c, _ = self.f.lift_box(self.attachment)
        holes = [s.hole for s in self.cores] + [(left, right, a, c)]
        if not n:
            west, east = self.f.link_boxes(self.attachment)
            holes = [(west[0], east[1], a, c)]
        self.slab(level + "-continuous-slab", z, top, holes)
        ext, part, frames, glass, trim = (Geometry() for _ in range(5))
        self.rear_face(level, n, z, cap, ext, frames, glass, trim)
        self.ends(n, z, cap, ext, frames, glass, trim)
        self.stairs(level, n, z, cap, part, frames)
        rooms = self.suite_bounds if n else self.suite_bounds[8:]
        for i, (left, right) in enumerate(rooms, 0 if n else 8):
            self.suite(level, i, left, right, z, cap, part, frames, glass, trim)
        if not n:
            self.services(z, cap, ext, part, frames, glass, trim)
        self.registered_lift.add_floor(n)
        lights = Geometry()
        for u in [self.l * f for f in (.08, .195, .31, .425, .54, .655, .77, .89)]:
            lights.chamfer_box(u - .52, u + .52, self.cy - .066, self.cy + .066, cap - .052, cap, .013)
        b.create(level + "-gallery-lights", lights, "equipment", "ceramic")
        b.create(level + "-exterior-and-columns", ext, "wall", "plaster", walk="obstacle", src=["D134-PLAN", "D134-DESIGN"])
        b.create(level + "-interior-partitions", part, "wall", "interior", walk="obstacle")
        b.create(level + "-entry-and-balcony-door-frames", frames, "window", "window", walk="obstacle")
        b.create(level + "-opening-glass", glass, "window", "pane", walk="obstacle")
        b.create(level + "-rail-sills-and-drainage", trim, "trim", "structure", walk="obstacle")
        self.room(level + "-continuous-gallery", level, "corridor", "北侧连续走廊", [])
        self.path(level + "-continuous-gallery-walk", level,
                  [(u, self.cy, z) for u in (.63, self.l * .24, self.l * .51, self.l * .75, self.l - .66)], .234)

    def roof(self):
        Yard.roof(self)
        self.registered_lift.add_top()

    def run(self):
        data = Yard.run(self)
        data.update(self.registered_lift.manifest())
        data["display_geometry_revision"] = "SYSU-SC-DISPLAY-B11-000028-R001"
        data["primary_floor_count_basis"] = {"actual_lower_bound": 6, "display_count": 8, "state": "inferred",
                                           "source_ids": ["D134-LEVEL", "D134-LIFT", "D134-FIT"]}
        for i, level in enumerate(data["levels"]):
            level["existence_state"] = "documented" if i < 6 else "inferred"
            level["existence_sources"] = ["D134-LEVEL", "D134-LIFT"]
        count = sum(r["use"] == "dormitory" for r in self.rooms)
        data["dorm_capacity_basis"] = {"beds_per_dorm_suite": 6, "constructed_suite_count": count,
            "constructed_beds": count * 6, "constructed_private_bathrooms": count,
            "constructed_balconies": count, "public_gross_area_per_student_m2": 8.5, "source_ids": ["D134-FIT"]}
        normalize_evidence(self.b)
        return data


def build(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.name = "SYSU 134 Gallery Dorm"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.
    dorm = Dorm134(folder, scene)
    data = dorm.run()
    camera_preview(dorm, scene)
    scene["display_name"] = data["display_name"]
    scene["part_id"] = data["part_id"]
    (folder / "model.json").write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                                      encoding="utf-8")
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "model.blend"), compress=True)
