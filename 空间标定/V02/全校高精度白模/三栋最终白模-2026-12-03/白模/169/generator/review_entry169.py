"""Render paired entrance and living-room views after reopening each saved file."""
import argparse
import gzip
import json
from pathlib import Path
import sys

import bpy


PAIRED = {
    "entry", "court_approach", "court_ramp_join", "south_entry_reveal", "interior",
}


def render(building, out, before, views):
    from render import Review

    r = Review(building, out, views or (PAIRED if before else None))
    r.outside()
    r.picture("court_approach", (23.65, 6.18, 11.70), (28.62, 13.01, 9.34), "PERSP", 25)
    r.picture("court_ramp_join", (32.53, 11.48, 10.54), (26.88, 14.5, 8.93), "PERSP", 27)
    r.picture("court_turn_platform", (30.01, 10.41, 10.9), (34.21, 14.22, 8.59), "PERSP", 25)
    r.picture("court_ramp_above", (28.93, 11.91, 20.2), (28.93, 11.91, 8), "ORTHO", 14.6, top=True)
    r.picture("court_canopy_wall", (21.25, 12.01, 10.21), (24.58, 15.55, 11.10), "PERSP", 31)
    r.inside()


def sections(base, building, destination):
    from capture_sections import export, export_layer

    export(building, destination)
    with gzip.open(destination, "rt", encoding="utf8") as f:
        shots = json.load(f)
    model = json.loads((building / "model.json").read_text(encoding="utf8"))
    schema = model["reconstruction_frame"]
    ids = set(model["south_entry_review"]["geometry_edited_component_ids"]) | {
        "entrance_stone_forecourt_plane", "street_stair_risers_and_front_stone_platform", "front_stair_anti_slip_insets",
    }
    campus = bpy.data.collections["Campus_Model"]
    entry_objects = [ob for ob in campus.all_objects if ob.get("component_id") in ids]
    l1_box = shots["floor_L1"]["limits"]
    l1_entry = export_layer(entry_objects, schema, "floor", -(8.24+1.27), l1_box)
    shots["floor_L1"]["layers"].extend(l1_entry)
    shots["floor_L1"]["layers"].sort(key=lambda row: row[0])
    by_id = {ob.get("component_id"):ob for ob in campus.all_objects}
    terrain = "view_grade_local_closed_transition"
    street_stairs = "street_stair_risers_and_front_stone_platform"
    forecourt = "entrance_stone_forecourt_plane"
    canopy = "entry_recess_flat_canopy_with_concrete_edges"
    ramp = "south_court_step_free_approach_and_two_flight_ramp"
    ramp_rail = "south_court_ramp_edge_guards_with_dual_handrails"
    parts = {
        "south_threshold_section": (
            "west", 24.46, (8.92,18.42,7.04,11.47),
            [terrain, forecourt, street_stairs, "front_stair_anti_slip_insets", canopy],
            ["L1_actual_plate_1", "L2_actual_plate_1", "L1_facade_1_05",
             "L1_facade_1_05_sash_reveal_and_threshold", "L1_facade_1_05_projecting_floor_belt_and_true_ribs"],
        ),
        "south_ramp_join_section": (
            "south", 14.57, (21.44,35.24,7.04,9.78),
            [terrain, street_stairs, ramp, ramp_rail, "entrance_treads_bolted_handrails"],
            [],
        ),
    }
    for key,(axis, station, bounds, features, shell) in parts.items():
        args=(schema,axis,station,bounds)
        layers=export_layer([by_id[k] for k in features],*args)
        layers.extend(export_layer([by_id[k] for k in shell],*args,depth_m=.22))
        shots[key] = {"limits":bounds, "layers":sorted(layers,key=lambda row:row[0]),
                      "labels":[], "scale_length_m":2}

    with gzip.open(destination, "wt", encoding="utf8", compresslevel=5) as f:
        json.dump(shots, f, separators=(",", ":"), ensure_ascii=False)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("base",type=Path)
    p.add_argument("building",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--before",action="store_true")
    p.add_argument("--sections",action="store_true")
    p.add_argument("--views",nargs="+")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0, str(a.base.resolve() / "generator"))
    if a.sections:
        sections(a.base.resolve(), a.building.resolve(), a.out.resolve())
    else:
        render(a.building.resolve(), a.out.resolve(), a.before, a.views)



