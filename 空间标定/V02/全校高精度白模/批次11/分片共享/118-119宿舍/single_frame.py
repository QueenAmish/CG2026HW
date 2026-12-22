"""Frozen frame with the chosen corridor's axis for the approach and views."""

from plate_layout import Gate, PlatePlan


class SinglePlatePlan(PlatePlan):
    def door(self,opts):
        self.corridor_south=opts["corridor_south_m"]
        self.corridor_y=opts["corridor_center_m"]
        return Gate(self,opts)
