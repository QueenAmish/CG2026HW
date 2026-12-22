"""Independent building frames and dimensions read from the two sealed lift plans."""

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent / "批八构件基准"))
from yard_layout import YardPlan
from frame import BuildingFrame


class Courtyard133(YardPlan):
    def __init__(self, outline, options):
        super().__init__(outline)
        self.left_wing = options["west_inner_wing_m"]
        self.uv_outline[5] = (self.left_wing, self.spine)
        self.uv_outline[6] = (self.left_wing, self.depth)

    def lift_box(self, options):
        left = self.left_wing + options["west_clear_offset_m"]
        right = left + options["width_m"]
        division = self.spine + options["gallery_depth_m"]
        rear = division + options["shaft_depth_m"]
        if not (self.left_wing < left < right < self.right_wing and rear < self.depth):
            raise ValueError("133 核实附体未落在本栋院内")
        return left, right, self.spine, division, rear

    def footing_plan(self, options):
        left, right, attachment, _, rear = self.lift_box(options)
        ring = self.uv_outline
        self.uv_outline = [*ring[:5], (right, attachment), (right, rear),
                           (left, rear), (left, attachment), *ring[5:]]
        return self


class NorthGate:
    side = "north"

    def __init__(self, plan, options):
        self.lateral = options["entry_x_m"]
        self.wall = plan.depth

    def uv(self, u, d):
        return u, self.wall + d

    def station(self, d):
        return self.uv(self.lateral, d)


class Plate134(BuildingFrame):
    def __init__(self, outline):
        super().__init__(outline)
        self.spine = self.depth
        self.corridor_south = 9.88
        self.corridor_y = 11.16
        self.uv_outline = rectangle(0., self.length, 0., self.depth)

    def door(self, options):
        return NorthGate(self, options)

    def lift_box(self, options):
        right = self.length - options["east_clear_offset_m"]
        left = right - options["width_m"]
        division = self.depth
        front = division - options["gallery_depth_m"]
        end = division + options["shaft_depth_m"]
        return left, right, front, division, end

    def link_boxes(self, options):
        left, right, front, division, _ = self.lift_box(options)
        west, east = options["single_storey_wing_widths_m"]
        return (left - west, left, front, division), (right, right + east, front, division)

    def footing_plan(self, options):
        left, right, _, division, end = self.lift_box(options)
        return [(0., 0.), (self.length, 0.), (self.length, division),
                (right, division), (right, end), (left, end), (left, division),
                (0., division), (0., 0.)]


def rectangle(left, right, front, rear):
    return [(left, front), (right, front), (right, rear), (left, rear), (left, front)]
