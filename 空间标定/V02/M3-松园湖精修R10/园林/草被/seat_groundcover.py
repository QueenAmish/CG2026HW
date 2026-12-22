"""Retarget instancer roots after a subsequent R10 Z-only grading change."""

import numpy as np

from build_groundcover import GROUND_ID, SOIL_CODES, WET_LIMIT, tree_from_points, triangles, xyz_world


def seat_groundcover(ground, scene):
    """Preserve world XY and authored embed depth through the final road grading."""
    if ground.get("component_id") != GROUND_ID:
        raise ValueError("Expected the R10 continuous ground object")
    world = xyz_world(ground)
    faces = triangles(ground)
    shape = tree_from_points(world, faces)
    surface = np.asarray([code.value for code in ground.data.attributes["source_surface_code"].data])
    report = []
    for obj in scene.objects:
        cid = obj.get("component_id", "")
        if obj.type != "MESH" or not cid.startswith("R10.COVER."):
            continue
        if not np.allclose(np.asarray(obj.matrix_world), np.eye(4)):
            raise ValueError(f"Groundcover is no longer in the authored world transform: {cid}")
        mesh = obj.data
        size = len(mesh.vertices)
        coords = np.empty(size * 3, dtype=np.float32)
        embed = np.empty(size, dtype=np.float32)
        codes = np.empty(size, dtype=np.int32)
        index = np.empty(size, dtype=np.int32)
        mesh.vertices.foreach_get("co", coords)
        mesh.attributes["gc_root_embed_m"].data.foreach_get("value", embed)
        mesh.attributes["gc_surface_code"].data.foreach_get("value", codes)
        mesh.attributes["gc_saved_face"].data.foreach_get("value", index)
        coords = coords.reshape(-1, 3)
        old = coords[:, 2].copy()
        keep = np.ones(size, dtype=bool)
        for i, (x, y, _) in enumerate(coords):
            hit, normal, j, _ = shape.ray_cast((x, y, 66.), (0., 0., -1.), 90.)
            if hit is None or normal.z < .57:
                keep[i] = False
                continue
            code = surface[j]
            keep[i] = code in SOIL_CODES and (code not in {142, 143} or hit.z >= WET_LIMIT)
            if keep[i]:
                coords[i, 2] = hit.z - embed[i]
                codes[i] = code
                index[i] = j
        mesh.vertices.foreach_set("co", coords.ravel())
        mesh.attributes["gc_surface_code"].data.foreach_set("value", codes)
        mesh.attributes["gc_saved_face"].data.foreach_set("value", index)
        mesh.attributes["gc_keep"].data.foreach_set("value", keep)
        mesh.update()
        delta = coords[:, 2] - old
        report.append({"id": cid, "points": size, "moved_roots": int(np.count_nonzero(abs(delta) > .00006)),
                       "excluded_roots_on_invalid_final_surface": int(np.count_nonzero(~keep)),
                       "min_delta_z_m": float(delta.min()), "max_delta_z_m": float(delta.max())})
    return report
