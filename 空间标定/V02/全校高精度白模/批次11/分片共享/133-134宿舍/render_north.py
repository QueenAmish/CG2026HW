"""Render the final saved white model, including the two independent cuts."""

import argparse
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bmesh
import bpy
from mathutils import Vector

from north_plan import HERE, Courtyard133, Plate134
import render_yard as standard

sys.path.insert(0, str(HERE.parent / "131-132宿舍"))
from render_stage import inspect_lift_section, show_lift


class Review133(standard.Review):
    def __init__(self, folder, views):
        # The known courtyard axis remains unchanged by the west inner-wall revision.
        super().__init__(folder, views)
        plan = json.loads((folder / "campus_input.json").read_text(encoding="utf-8"))["frozen_plan"]
        self.f = Courtyard133(plan, self.opts)

    def junctions(self):
        foot = self.z
        left, front, right, division = self.model["elevator_attachment"]["gallery_local_uv_bounds_m"]
        middle = (left + right) / 2
        self.render("west_return_site", (self.f.left_wing + .39, self.s + 3.91, foot + .53),
                    (left - .05, self.d + 11.30, foot + 3.79), scale=11.25, res=(1320, 870))
        self.render("lift_rain_edge", (middle, division - .58, self.cap - .39),
                    (right + 7.1, division + 9.8, self.cap + 4.62), scale=10.75, res=(1340, 920))
        self.render("lift_site", (middle, division + .56, foot + .26),
                    (right + 7.0, self.d + 11.6, foot + 3.02), scale=11.82, res=(1360, 900))


class Review134(standard.Review):
    def __init__(self, folder, views):
        previous = standard.YardPlan
        try:
            standard.YardPlan = Plate134
            super().__init__(folder, views)
        finally:
            standard.YardPlan = previous

    def exteriors(self):
        l, d, z = self.l, self.d, self.z
        aim = (l * .49, d * .57, z + 11.05)
        context = bpy.data.collections["Ground_reference_context"]
        context.hide_render = True
        for key, dr, span, res in [
            ("south", (0,-100,0), 56., (1550, 940)), ("north", (0,100,0), 56., (1550, 940)),
            ("east", (100,0,0), 37., (1120, 1000)), ("west", (-100,0,0), 37., (1120, 1000)),
        ]:
            self.render(key, aim, (0., 0., 0.), scale=span, res=res, global_direction=dr)
        context.hide_render = False
        self.render("exterior", aim, (l + 35., -71., z + 51.), scale=63., res=(1530, 1030))
        self.render("rear_gallery", aim, (l + 21., d + 77., z + 46.), scale=64., res=(1530, 1000))
        self.render("roof", (l/2, d*.57, self.cap), (l/2, d*.57, self.cap + 80.), scale=55.,
                    res=(1530, 850), top=True)
        self.render("roof_oblique", (l/2, d*.56, self.cap), (l*.63, d + 37., self.cap + 62.),
                    scale=57., res=(1490, 900))
        for key, target, position in [
            ("corner_sw", (3.40, 1.90, z + 5.57), (-11., -15., z + 10.15)),
            ("corner_se", (l - 3.29, 2.02, z + 4.64), (l + 10., -13., z + 9.09)),
            ("corner_ne", (l - 4.64, d - .15, z + 4.12), (l + 12., d + 15., z + 9.30)),
            ("corner_nw", (3.58, d - .91, z + 4.50), (-12., d + 15., z + 9.72)),
        ]:
            self.render(key, target, position, scale=21., res=(1350, 925))
        gate = self.f.door(self.opts)
        self.render("entry", (gate.lateral, d + 1.7, z + .82), (gate.lateral + 7.8, d + 13.8, z + 4.92),
                    scale=16.5, res=(1420, 955))
        self.render("wall_site", (l - 1.92, 1.14, z - .54), (l + 7.9, -10.9, z + 3.06),
                    scale=15.6, res=(1420, 940))
        self.render("west_return_site", (1.26, d - 1.21, z + .53), (-8.03, d + 10.82, z + 4.17),
                    scale=12.5)

    def interiors(self):
        shades = self.scene.display.shading
        prior = shades.studio_light, shades.show_shadows
        shades.studio_light = "studio.sl"
        shades.show_shadows = False
        second = self.model["levels"][1]["floor_z_m"]
        room = next(r for r in self.model["rooms"] if r["id"] == "L2-dormitory-06")
        left, _, right, _ = room["local_bounds_m"]
        x = (left + right) / 2.
        self.render("interior", (x, 2.97, second + 1.42), (x + .018, 7.77, second + 1.59),
                    lens=15.9, res=(1460, 950))
        self.render("furniture_close", (left + .82, 3.93, second + 1.28), (x + .075, 6.93, second + 1.53),
                    lens=17.8)
        self.render("private_bath", (left + .434, 8.72, second + 1.198),
                    (left + 2.12, 8.62, second + 1.492), lens=13.5, res=(1390, 960))
        self.render("private_bath_fittings", (left + .93, 9.36, second + 1.06),
                    (left + .91, 8.12, second + 1.58), lens=11.4, res=(1360, 980))
        self.render("balcony", (x + .53, .37, second + 1.02), (x - .265, 2.08, second + 1.56),
                    lens=16.1, res=(1430, 930))
        self.render("corridor", (self.l - 3., self.f.corridor_y, second + 1.44),
                    (7.68, self.f.corridor_y, second + 1.58), lens=20.)
        self.render("stairs", (1.68, 6.30, second + 2.17), (1.05, 9.54, second + 1.53), lens=17.8)
        for key, name in [("001", "laundry"), ("003","shoe_repair"), ("004", "cycle_repair"),
                          ("005", "electronics_repair"), ("006", "sewing"), ("print", "print_room"),
                          ("duty", "duty_room")]:
            room = next(r for r in self.model["rooms"] if r["id"] == "L1-service-" + key)
            left, near, right, far = room["local_bounds_m"]
            x = (left + right) / 2.
            eye_y = near + 3.23 if key in {"005", "006"} else far - .66
            self.render(name, (left + 1.00, near + 1.05, self.z + 1.01), (x, eye_y, self.z + 1.53),
                        lens=18.5, res=(1360, 900))
            if key == "004":
                self.render("cycle_detail", (left + .70, near + 1.87, self.z + .57),
                            (x + .47, near + 2.94, self.z + 1.21), lens=16.4, res=(1410, 950))
                self.render("cycle_workbench", (right - .60, near + 2.46, self.z + .92),
                            (x - .06, near + 3.78, self.z + 1.62), lens=20.4, res=(1400, 930))
        shades.studio_light, shades.show_shadows = prior

    def junctions(self):
        z = self.z
        left, front, right, div = self.model["elevator_attachment"]["gallery_local_uv_bounds_m"]
        x = (left + right) / 2.
        self.render("lift_exterior", (x, div + .59, z + 11.42), (x + 10.7, div + 32.1, z + 18.25),
                    scale=38.5, res=(1480, 1120))
        self.render("lift_gallery_side", (x - .31, div + .81, z + 6.31),
                    (left - 12.5, div + 14.63, z + 8.52), scale=18.9, res=(1460, 1000))
        self.render("lift_wing_east", (right + .63, div - .74, z + 1.05),
                    (right + 6.9, div + 6.4, z + 3.35), scale=10.35, res=(1470, 960))
        self.render("lift_wing_west", (left - .42, div - .71, z + 1.04),
                    (left - 6.82, div + 6.38, z + 3.34), scale=10.25, res=(1470, 960))
        self.render("lift_site", (x, div + .82, z - .49),
                    (right + 8.1, div + 12.6, z + 2.96), scale=12.9)
        self.render("lift_rain_edge", (x, div + .13, self.cap + .33),
                    (right + 8.7, div + 9.4, self.cap + 4.87), scale=13.75)
        shades = self.scene.display.shading
        prior = shades.studio_light, shades.show_shadows
        shades.studio_light, shades.show_shadows = "studio.sl", False
        second = self.model["levels"][1]["floor_z_m"]
        self.render("lift_landing_closed", (x + .10, div + .10, second + 1.22),
                    (x - .267, div - 1.3, second + 1.53), lens=16.4)
        self.render("lift_parked_car", (x + .13, div + 1.66, z + 1.18),
                    (x - .251, div - .716, z + 1.58), lens=16.5)
        shades.studio_light, shades.show_shadows = prior

    def section(self):
        self.cut("section", 1.646, self.d*.53)

    def cut(self, name, u, v):
        if not self.requested(name):
            return
        origin = self.point((u, v, self.z))
        direction = (self.point((u + 1, v, self.z)) - origin).normalized()
        bpy.data.collections["Ground_reference_context"].hide_render = True
        bpy.context.view_layer.update()
        for item in self.scene.objects:
            if item.type != "MESH":
                continue
            distance = [(item.matrix_world @ Vector(q) - origin).dot(direction) for q in item.bound_box]
            if max(distance) < -1.e-5:
                item.hide_render = True
            elif min(distance) < -1.e-5:
                mesh = bmesh.new()
                mesh.from_mesh(item.data)
                normal = (item.matrix_world.to_3x3().transposed() @ direction).normalized()
                bmesh.ops.bisect_plane(mesh, geom=[*mesh.verts, *mesh.edges, *mesh.faces], dist=.00007,
                    plane_co=item.matrix_world.inverted() @ origin, plane_no=normal,
                    clear_inner=True, clear_outer=False)
                mesh.to_mesh(item.data)
                mesh.free()
        self.render(name, (u, v, self.z + 11.55), (u - 72., v, self.z + 14.68), scale=34.4,
                    res=(1230, 1110))


def render(folder, views):
    data = json.loads((folder / "design.json").read_text(encoding="utf-8"))
    if data["tag"] == "D134":
        review = Review134(folder, views)
        review.exteriors()
        review.interiors()
        review.plans()
        review.junctions()
        review.section()
        if review.requested("lift_section"):
            reopened = Review134(folder, views)
            left, _, right, _ = reopened.model["elevator_attachment"]["shaft_local_uv_bounds_m"]
            reopened.cut("lift_section", (left + right)/2., reopened.d*.67)
        return
    review = Review133(folder, views)
    review.exteriors()
    review.interiors()
    review.plans()
    review.junctions()
    lift = review.model["elevator_attachment"]
    show_lift(review, lift)
    review.section()
    if review.requested("lift_section"):
        lift_review = Review133(folder, views)
        left, _, right, back = lift["shaft_local_uv_bounds_m"]
        inspect_lift_section(lift_review, (left + right) / 2, back)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--views", nargs="+")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    render(args.folder.resolve(), args.views)
