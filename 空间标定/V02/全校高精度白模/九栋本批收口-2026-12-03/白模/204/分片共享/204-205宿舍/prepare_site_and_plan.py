"""Register the evidence-based display and compute the local terrain mesh."""

import argparse
import json
from pathlib import Path

from alignment import RegisteredPlan, plan_reference, read
from registration import SiteFrame
import prepare_site


def prepare(folder):
    doc = read(folder / "campus_input.json")
    n = 204 if doc["part_id"].endswith("060") else 205
    friend = "000059" if n == 204 else "000060"
    own = RegisteredPlan(doc["frozen_plan"])
    other = RegisteredPlan(next(row["shape"] for row in doc["nearby_buildings"] if row["part_id"].endswith(friend)))
    shell, addition = plan_reference(n, own, other)
    north = min(p[1] for p in shell if p[1] > 0)
    left, bottom = addition[0]
    right, tip = addition[2]
    # Add the vertical projection of the connection and annex to the display grade.
    ground = list(shell)
    segment = next(i for i, (x, y) in enumerate(shell) if x > right and y == north)
    ground[segment + 1:segment + 1] = [(right, north), (right, tip), (left, tip), (left, north)]
    protected_roads = {"way/301016519": 3.0, "way/301016542": 4.0}
    if n == 204:
        protected_roads["way/301016451"] = 3.0
    else:
        protected_roads.update({"way/301016466": 3.0, "way/301016547": 3.4})
    design = {
        "tag": f"D{n}", "display_name": f"南校园 {n} 栋学生宿舍",
        "entry_side": "west", "entry_road": "way/301016519",
        "entry_half_width_m": 1.20, "road_shoulder_m": 1.55,
        "protected_road_widths_m": protected_roads, "pad_clearance_m": 0.19, "low_toe_fill_m": 0,
        "floor_to_floor_m": [2.95] * 6, "middle_north_wall_m": north,
        "corridor_south_m": 4.96 if n == 204 else 5.58,
        "corridor_center_m": 5.77 if n == 204 else 6.43,
        "shell_outline_uv": shell, "ground_outline_uv": ground, "addition_plan_uv": addition,
        "gallery_actual_connection_m": round(bottom - north, 4),
        "staging_cabin_floor": "L1", "elevator_documented_gfa_m2": 96.12 if n == 204 else 79.98,
        "elevator_shaft_depth_m": 2.89 if n == 204 else 2.80,
    }
    if n==205:
        design.update(end_wing_north_m=8.82,west_end_wing_m=4.31,east_end_wing_m=4.49,
                      north_end_wing_source="D205-204-SEALED-OUTLINE")
    (folder / "design.json").write_text(json.dumps(design, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    prepare_site.YardPlan = lambda frozen: SiteFrame(frozen, design)
    prepare_site.prepare(folder)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building", type=Path)
    prepare(parser.parse_args().building.resolve())
