"""Validate world triangle identities and the native stair sides before integration."""

from pathlib import Path

import numpy as np

import prepare129 as p


HERE = Path(__file__).resolve().parent


def segment(start, orientation, triangles):
    edges1, edges2 = triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]
    skew = np.cross(orientation, edges2)
    denom = np.sum(edges1 * skew, axis=1)
    keep = abs(denom) > 1e-11
    if not np.any(keep):
        return None
    a, b, t, skew, denom = edges1[keep], edges2[keep], triangles[keep], skew[keep], denom[keep]
    relative = start - t[:, 0]
    pushed = np.cross(relative, a)
    u, v = np.sum(relative * skew, axis=1) / denom, (pushed @ orientation) / denom
    d = np.sum(b * pushed, axis=1) / denom
    okay = (u >= -1e-8) & (v >= -1e-8) & (u + v <= 1.00000001) & (d >= 0.) & (d <= .65)
    return float(min(d[okay])) if np.any(okay) else None


def packet_test(source, derived):
    selected = np.flatnonzero(np.isin(source["face"], derived["ids"]))
    exact = {(int(source["face"][i]), source["tri"][i].astype("f8").tobytes()): i for i in selected}
    keys = [(int(face), xyz.tobytes()) for face, xyz in zip(derived["ids"], derived["raw"], strict=True)]
    source_row = np.asarray([exact.get(key, -1) for key in keys])
    if any(source_row < 0) or len(set(source_row)) != len(source_row):
        raise ValueError("Current mesh triangles cannot be matched exactly to the recorded child of the original polygon")
    parents = derived["source_triangle"]
    child_faces_preserved = np.array_equal(derived["ids"][parents], derived["indices"])
    old, new = p.area(derived["raw"]), p.area(derived["new"])
    area_error = abs(np.bincount(parents, weights=new, minlength=len(old)) - old)
    zero = derived["owners"] == 0
    expected = p.as_height(derived["raw"][parents[zero]], derived["new"][zero, :, :2])
    kept_heights = float(np.max(abs(derived["new"][zero, :, 2] - expected)))
    flags = set(map(int, source["code"][source_row]))
    exterior_code104_untouched = 104 not in flags
    result = {"world_exact_source_rows": len(source_row), "exact_original_parent_indices": bool(child_faces_preserved),
              "maximum_projected_face_area_error_m2": float(area_error.max()), "outside_fragments_z_delta_m": kept_heights,
              "codes": sorted(flags), "existing_104_unchanged": exterior_code104_untouched,
              "passed": bool(child_faces_preserved and area_error.max() < 3e-6 and kept_heights < 1e-6
                             and flags == {0} and exterior_code104_untouched)}
    return source_row, result


def sides(stair, retainer):
    rows = []
    for v in np.linspace(-17.56, -14.40, 32):
        for u, sign, wall in ((8.690, -1., 8.530), (10.410, 1., 10.570)):
            point = p.xy((u, v))
            native = stair.at(*point, 18.05)
            if native is None:
                raise ValueError("Source stair changed within the signed near-wall surface")
            along = np.array((*p.AXES[0], 0.)) * sign
            original_side_range = abs(wall - u)
            for z in (16.292, min(native["z"] + .205, 17.72)):
                t = segment(np.array((*point, z)), along, retainer)
                rows.append({"u_v_z": [u, float(v), z], "signed_retainer_distance_m": t,
                             "passed": t is not None and abs(t - original_side_range) < .013})
    return rows


def bearing(stair, new_grade):
    supports = []
    for v in np.linspace(-17.55, -14.38, 17):
        for u in np.linspace(8.60, 10.50, 7):
            x, y = p.xy((u, v))
            slab = stair.at(x, y, 16.21)
            mesh = new_grade.at(x, y, 16.34)
            embed = None if slab is None or mesh is None else mesh["z"] - slab["z"]
            supports.append({"u_v": [float(u), float(v)], "tread_solid_bottom_z_m": slab["z"] if slab else None,
                             "current_public_subface_z_m": mesh["z"] if mesh else None, "actual_overlap_m": embed,
                             "passed": embed is not None and .22 <= embed <= .32})
    return supports


def main():
    state = p.read(p.META)
    signed = p.read(p.FIELD / "场地索引.json")
    _, digest, source = p.land(signed, p.SITE_KEY)
    if signed["parent"] != p.BASE_SHA or digest != state["source_tile_sha256"] or p.sha(p.TARGET) != state["candidate_sha256"]:
        raise ValueError("Wrong source or already superseded terrace patch")
    with np.load(p.TARGET) as q:
        patch = {k: q[k] for k in q.files}
    raw, packet = packet_test(source, patch)
    _, grade = p.baked_physical(source, patch, raw)
    wall_file = HERE / "怀士堂原护壁及踏步完整三角.npz"
    with np.load(wall_file) as original_full_height:
        lower = p.hits(original_full_height[p.GATE], p.GATE)
        native_walls = original_full_height[p.SIDE].astype(float)
    side_probes = sides(lower, native_walls)
    foot_probes = bearing(lower, grade)
    final = packet["passed"] and all(x["passed"] for x in side_probes + foot_probes)
    result = {"passed": bool(final), "candidate_sha256": state["candidate_sha256"], "parent": p.BASE_SHA,
              "native_full_height_walls_sha256": p.sha(wall_file),
              "packet": packet, "signed_side_horizontal_probes": side_probes,
              "original_tread_body_and_public_support": foot_probes}
    p.save(HERE / "怀士堂下梯父面及侧壁承托复验.json", result)
    if not final:
        raise ValueError([r for r in side_probes + foot_probes if not r["passed"]])
    print("129_source_indices_and_sides", len(raw), len(side_probes), len(foot_probes), flush=True)


if __name__ == "__main__":
    main()
