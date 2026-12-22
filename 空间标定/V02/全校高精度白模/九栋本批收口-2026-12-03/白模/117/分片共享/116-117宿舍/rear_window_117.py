"""Editable two-row rear window for the representative room in building 117."""

from dorm_mesh import Geometry, frame_opening


def make_window(rig, aperture, edge, depth, axis, detail):
    """Build the visible grid and seat all four glass edges in their profiles."""
    left, right, bottom, top = aperture
    midpoint = (left + right) / 2
    crossrail = bottom + detail["crossrail_height_fraction"] * (top - bottom)
    half_rail = detail["crossrail_width_m"] / 2
    half_mullion = detail["mullion_width_m"] / 2
    perimeter = .046
    sash_profile = .023
    seat = .002
    glass_depth = edge + .052
    glass_thickness = .012
    frames, glazing = Geometry(), Geometry()

    frame_opening(frames, aperture, edge, depth, axis, width=perimeter)
    frames.between(left + perimeter, right - perimeter, edge, edge + depth,
                   crossrail - half_rail, crossrail + half_rail, axis)
    for lower, lo, hi in (
        (True, bottom + perimeter, crossrail - half_rail),
        (False, crossrail + half_rail, top - perimeter),
    ):
        frames.between(midpoint - half_mullion, midpoint + half_mullion,
                       edge, edge + depth, lo, hi, axis)
        for a, b in ((left + perimeter, midpoint - half_mullion),
                     (midpoint + half_mullion, right - perimeter)):
            margin = -seat
            if lower:
                frame_opening(frames, (a, b, lo, hi), edge + .045, .043,
                              axis, width=sash_profile)
                margin = sash_profile - seat
            glazing.between(a + margin, b - margin, glass_depth, glass_depth + glass_thickness,
                            lo + margin, hi - margin, axis)

    sources = [*detail["source_ids"], "D117-DESIGN"]
    group = detail["room_id"] + "-rear-window"
    components = []
    for suffix, mesh, role, material in (
        ("frames", frames, "window_frame", "window"),
        ("glazing", glazing, "window", "pane"),
    ):
        item, _ = rig.add(group + "-" + suffix, mesh, role, material,
                          state="photo_estimated", src=sources, walk="obstacle",
                          room=detail["room_id"], fixture="rear-window-" + suffix)
        components.append(item["component_id"])
    detail["aperture_local_x_and_world_z_m"] = list(aperture)
    detail["installation_depth_local_m"] = [edge, edge + depth]
    detail["profile_component_ids"] = components
