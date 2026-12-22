"""Shared local frame for grading, mesh placement and saved-model review."""

from alignment import RegisteredPlan


class SiteFrame(RegisteredPlan):
    def __init__(self, frozen, opts):
        super().__init__(frozen)
        self.corridor_y = opts["corridor_center_m"]
        self.corridor_south = opts["corridor_south_m"]
        self.uv_outline = [tuple(p) for p in opts["ground_outline_uv"]]
        self.spine = opts["middle_north_wall_m"]
