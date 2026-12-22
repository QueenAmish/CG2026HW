"""Reuse the checked car and door family within each building's own registered shaft."""

import sys

from north_plan import HERE, rectangle
from white_mesh import Geometry

sys.path.insert(0, str(HERE.parent / "131-132宿舍"))
from lift_parts import Lift


class NorthLift(Lift):
    def add_top(self):
        super().add_top()
        left, right = self.left, self.right
        front, rear = self.old, self.div
        top = self.yard.top
        details = Geometry()
        for side, u in ((-1, left), (1, right)):
            line = u + side * .087
            # Deepened edge, drip, and brackets bear on the roof band.
            details.box(line - .037, line + .037, front + .016, rear + .012, top - .088, top + .014)
            details.box(line - .049, line + .049, front + .016, rear + .012, top - .091, top - .068)
            details.box(min(line, u) - .028, max(line, u) + .028, rear - .080, rear + .017, top - .127, top - .04)
            pipe_x = line + side * .05
            low = self.yard.base + .12
            details.tube((pipe_x, rear + .149, low), (pipe_x, rear + .149, top - .20), .039, 12)
            details.tube((pipe_x, rear + .149, top - .20), (line, rear - .037, top - .063), .041, 12)
            for v in self.yard.floors:
                details.box(min(pipe_x, u) - .014, max(pipe_x, u) + .014, rear + .074,
                            rear + .176, v + .26, v + .296)
        b = self.yard.b
        b.create("lift-roof-edge-and-downpipe", details, "gutter", "metal",
                 src=[b.tag + "-LIFT", b.tag + "-DESIGN"])

    def manifest(self):
        left, right, old, division, rear = self.left, self.right, self.old, self.div, self.end
        b = self.yard.b
        return {
            "primary_display_outline": self.geo(self.yard.f.uv_outline),
            "elevator_attachment": {
                "source_record_ids": [b.tag + "-LIFT", b.tag + "-PLAN", b.tag + "-FIT"],
                "horizontal_dimensions_state": "documented",
                "registration_and_elevations_state": "inferred",
                "documented_gfa_m2": self.spec["documented_addition_gfa_m2"],
                "documented_addition_floor_count": self.spec["documented_floor_count"],
                "local_uv_bounds_m": [left, old, right, rear],
                "gallery_local_uv_bounds_m": [left, old, right, division],
                "shaft_local_uv_bounds_m": [left, division, right, rear],
                "gallery_world_projection": self.geo(rectangle(left, right, old, division)),
                "shaft_world_projection": self.geo(rectangle(left, right, division, rear)),
                "static_open_cabin_on_level": self.spec["staging_cabin_floor"],
                "landings": self.landings,
            },
        }


def normalize_evidence(builder):
    """Set the reused geometries' sources to this building's own primary records."""
    for item in builder.model.all_objects:
        sources = item["source_ids_json"].replace("D132-", builder.tag + "-")
        sources = sources.replace(builder.tag + "-ROOM", builder.tag + "-DESIGN")
        item["source_ids_json"] = sources
        if item.get("bed_slot") or item.get("fixture_kind") in ("room_ac_unit", "ceiling_fan_and_lights"):
            item["evidence_state"] = "inferred"
        if "lift-shaft-enclosure" in item["component_id"]:
            item["evidence_state"] = "inferred"
