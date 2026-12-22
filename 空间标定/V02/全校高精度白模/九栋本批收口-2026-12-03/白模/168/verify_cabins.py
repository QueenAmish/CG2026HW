"""Reopen the candidate and baseline and verify only the two cabin interiors changed."""
import argparse
import hashlib
import json
from math import hypot
from pathlib import Path
from struct import pack
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_lifts import Measurement, cabin_clearances, verify as verify_lifts


def component_signatures(model):
    result = {}
    for name, obj in model.mesh.items():
        body = hashlib.sha256()
        mesh = obj.data
        body.update(pack("<2I", len(mesh.vertices), len(mesh.polygons)))
        body.update(json.dumps([m.name for m in mesh.materials], separators=(",", ":")).encode())
        for vert in mesh.vertices:
            body.update(pack("<3f", *(obj.matrix_world @ vert.co)))
        for face in mesh.polygons:
            body.update(pack("<2I", len(face.vertices), face.material_index))
            body.update(pack("<" + "I" * len(face.vertices), *face.vertices))
        result[name] = body.hexdigest()
    return result


def same_as_before(model, baseline_manifest, before):
    after = component_signatures(model)
    existing = sorted(k for k in before.keys() & after.keys() if before[k] != after[k])
    added = sorted(after.keys() - before.keys())
    removed = sorted(before.keys() - after.keys())
    host = "_stationed_cabin_floor_panel_ceiling_and_rail"
    features = [
        "_cabin_artificial_marble_finish", "_cabin_control_housing", "_cabin_control_s304_skin",
        "_cabin_floor_and_accessible_buttons", "_cabin_lcd_active_area", "_cabin_lcd_bezel",
        "_cabin_rear_mounted_handrail", "_cabin_rear_s304_mirror",
    ]
    allowed = [f"L1_{side}_lift" for side in ("east", "west")]
    fields = ("part_id", "entity_id", "geometry_revision", "coordinates", "reconstruction_frame",
              "levels", "paths", "site_contacts", "openings", "rooms")
    invariant = {key: model.manifest[key] == baseline_manifest[key] for key in fields}
    expect_existing = sorted(x + host for x in allowed)
    expect_added = sorted(x + feat for x in allowed for feat in features)
    return {
        "passed": existing == expect_existing and added == expect_added and not removed and all(invariant.values()),
        "unchanged_mesh_components": len(before) - len(existing) - len(removed),
        "changed_mesh_components": existing, "added_mesh_components": added,
        "removed_mesh_components": removed, "identical_manifest_fields": invariant,
    }


def limits(model, name):
    obj = model.mesh[name]
    corners = [obj.matrix_world @ x.co for x in obj.data.vertices]
    output = []
    for axis in (model.u, model.v, model.z):
        coordinates = [(v-model.origin).dot(axis) for v in corners]
        output.append((min(coordinates), max(coordinates)))
    return output


def face(model, tree, coords, axis, sign=1):
    x, y, z = coords
    start = model.origin + x * model.u + y * model.v + z * model.z
    direction = (model.u, model.v, model.z)[axis] * sign
    point = tree.ray_cast(start, direction, .6)[0]
    if point is None:
        raise ValueError(f"Missing saved surface on ray {coords}, axis {axis}, sign {sign}")
    return (point - model.origin).dot((model.u, model.v, model.z)[axis])


def detail(model, side, center):
    prefix = f"L1_{side}_lift"
    z = model.manifest["levels"][0]["floor_z_m"]
    finish_id = prefix + "_cabin_artificial_marble_finish"
    steel_id = prefix + "_cabin_control_s304_skin"
    control_id = prefix + "_cabin_control_housing"
    lcd_id = prefix + "_cabin_lcd_active_area"
    rail_id = prefix + "_cabin_rear_mounted_handrail"
    mirror_id = prefix + "_cabin_rear_s304_mirror"
    host = prefix + "_stationed_cabin_floor_panel_ceiling_and_rail"
    finish_bounds = limits(model, finish_id)
    steel_bounds = limits(model, steel_id)
    control_bounds = limits(model, control_id)
    lcd_bounds = limits(model, lcd_id)
    lcd_d = hypot(*(lcd_bounds[axis][1] - lcd_bounds[axis][0] for axis in (1, 2)))
    steel_t = steel_bounds[0][1] - steel_bounds[0][0]
    finish_t = finish_bounds[2][1] - finish_bounds[2][0]
    finish, car, rail, mirror, buttons = (model.surface(name) for name in (
        finish_id, host, rail_id, mirror_id, prefix + "_cabin_floor_and_accessible_buttons"))
    floor_points = (
        (center, 14.33), (center - .809, 14.33), (center + .809, 14.33),
        (center, 13.485), (center, 15.105), (center, 13.551), (center + .76, 14.85),
    )
    contacts = []
    for x, y in floor_points:
        top_face = face(model, finish, (x, y, z + .095), 2, -1)
        underside = face(model, finish, (x, y, z - .07), 2)
        foundation = face(model, car, (x, y, z + .095), 2, -1)
        contacts.append({
            "mesh_sample_xy": (x, y), "finish_thickness_m": top_face - underside,
            "support_gap_m": underside - foundation, "walking_surface_above_level_m": top_face - z,
        })
    rear_contacts = []
    for x in (center - .796, center + .797):
        wall = face(model, car, (x, 15.05, z + 1.03), 1)
        mount_rear = face(model, rail, (x, 15.23, z + 1.03), 1, -1)
        rear_contacts.append(mount_rear - wall)
    mirror_rear = face(model, mirror, (center, 15.24, z + 1.35), 1, -1)
    mirror_wall = face(model, car, (center, 15.01, z + 1.35), 1)
    the_panel_wall = face(model, car, (center + .68, 13.90, z + 1.37), 0)
    button_hits = []
    for elev in (1.04, 1.125, 1.21, .927):
        for offset in (-.104, 0., .104):
            button_hits.append(face(model, buttons, (center + .74, 13.93 + offset, z + elev), 0))
    errors = {
        "lcd_diagonal": abs(lcd_d - .1397), "steel_thickness": abs(steel_t - .0015),
        "finish_thickness": abs(finish_t - .015), "lcd_backs_to_steel": abs(lcd_bounds[0][1] - steel_bounds[0][0]),
        "steel_backs_to_housing": abs(steel_bounds[0][1] - control_bounds[0][0]),
        "panel_into_lining_by_design_2mm": abs(control_bounds[0][1] - the_panel_wall - .002),
        "mirror_backs_to_rear_lining": abs(mirror_rear - mirror_wall),
        "rail_embeds_into_rear_lining_by_design_1mm": max(abs(gap - .001) for gap in rear_contacts),
        "floor_underside_backs_to_structure": max(abs(x["support_gap_m"]) for x in contacts),
        "floor_top_matches_display_height_6mm": max(abs(x["walking_surface_above_level_m"] - .006) for x in contacts),
        "floor_piece_thickness_samples": max(abs(x["finish_thickness_m"] - .015) for x in contacts),
        "button_caps_6p5mm_proud_of_face": max(abs(steel_bounds[0][0] - hit - .0065) for hit in button_hits),
    }
    return {
        "passed": max(errors.values()) <= .00018, "mesh_coordinate_tolerance_m": .00018,
        "side": side, "lcd_active_diagonal_m": lcd_d, "steel_skin_thickness_m": steel_t,
        "artificial_marble_thickness_m": finish_t, "handrail_mounts_wall_embed_m": rear_contacts,
        "button_center_rays": len(button_hits), "floor_support": contacts, "checks_absolute_error_m": errors,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("baseline", type=Path)
    cli.add_argument("output", type=Path)
    opts = cli.parse_args(sys.argv[sys.argv.index("--") + 1:])
    stops = verify_lifts(opts.root)
    baseline = Measurement(opts.baseline)
    # Blender invalidates RNA objects from a previously opened file. Save signatures first.
    baseline_signature = component_signatures(baseline)
    baseline_manifest = baseline.manifest
    sides = (("west", 21.33), ("east", 48.65))
    old_clearances = {side: cabin_clearances(baseline, side, center) for side, center in sides}
    model = Measurement(opts.root)
    del baseline
    difference = same_as_before(model, baseline_manifest, baseline_signature)
    rows = [detail(model, side, center) for side, center in sides]
    for row, (side, center) in zip(rows, sides):
        row["vertical_clearance_floor_to_ceiling_and_light_m"] = {
            "baseline": old_clearances[side], "candidate": cabin_clearances(model, side, center)
        }
    def saved_sha(folder):
        with (folder / "model.blend").open("rb") as handle:
            return hashlib.file_digest(handle, "sha256").hexdigest()

    outputs = {
        "passed": stops["passed"] and difference["passed"] and all(row["passed"] for row in rows),
        "scope": "saved-mesh comparison and interior fitout geometry. Installed finish and product layout remain unverified.",
        "candidate_sha256": saved_sha(opts.root),
        "baseline_sha256": saved_sha(opts.baseline),
        "unchanged_scope": difference, "stops_verified": stops["stops_checked"], "cabin_fitout": rows,
    }
    opts.output.write_text(json.dumps(outputs, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(json.dumps({"passed":outputs["passed"], "verification": [x["passed"] for x in rows],
                      "diff_passed":difference["passed"]}, separators=(",", ":")))
    if not outputs["passed"]:
        raise SystemExit(2)


