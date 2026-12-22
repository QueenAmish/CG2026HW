"""Check the west apron, original top riser and landscape transition from saved meshes."""

import numpy as np

import footprint091 as footprint
import probe_h10 as source


HERE = source.HERE
WEST_STAIR = "BS-W-entry-stairs"


def terrain_state(controls, origin, axes):
    index = source.read(source.FIELD / "场地索引.json")
    row = next(r for r in index["objects"] if r["key"] == controls["receiver_component"])
    path = source.FIELD / (row["file"] + ".npz")
    if source.sha(path) != controls["raw_tile_sha256"]:
        raise ValueError("Wrong current 091 terrain input")
    with np.load(path) as field:
        poly = field["tri"]
        frames = (poly[..., :2] - origin) @ axes.T
        keep = ((frames.max(1) > (-17., -3.2)) & (frames.min(1) < (-11.2, 1.2))).all(1)
        return source.Rays(poly[keep], [controls["receiver_component"]] * int(keep.sum()), field["code"][keep], field["face"][keep])


def native_stair():
    data = source.read(source.WORK / "000091.json")
    which = {r["id"]: i for i, r in enumerate(data["parts"])}
    if WEST_STAIR not in which:
        raise ValueError("The signed west stone staircase is missing")
    with np.load(source.WORK / "000091.npz") as f:
        t = f["tri"][f["owner"] == which[WEST_STAIR]]
        return source.Rays(t, [WEST_STAIR] * len(t), ["signed tread"] * len(t), range(len(t)))


def main():
    placement = source.read(footprint.CONTROL)
    origin, axes = np.asarray(placement["world_origin_xy"]), np.asarray(placement["axis_uv"])
    ground, stairs = terrain_state(placement, origin, axes), native_stair()

    def locate(surface, u, v):
        xy = origin + (u, v) @ axes
        return surface.hit(np.asarray((*xy, 21.40)), np.asarray((0., 0., -1.)))

    edge = []
    for v in np.linspace(-2.32, .32, 15):
        hard, next_ground = locate(ground, -16.097, v), locate(ground, -16.143, v)
        delta = None if hard is None or next_ground is None else hard["coordinates"][2] - next_ground["coordinates"][2]
        edge.append({"centerline_v": float(v), "inside": hard, "outside": next_ground, "delta_m": delta,
                     "passed": delta is not None and abs(delta) < .030})
    stair = []
    for v in np.linspace(-2.18, .18, 13):
        apron, riser = locate(ground, -12.035, v), locate(stairs, -11.972, v)
        delta = None if apron is None or riser is None else riser["coordinates"][2] - apron["coordinates"][2]
        stair.append({"centerline_v": float(v), "ground": apron, "stair": riser, "rise_m": delta,
                      "passed": delta is not None and .115 < delta < .183})
    out = {"passed": all(row["passed"] for row in edge + stair), "ground_sha256": source.SIGNATURE,
           "original_west_walk_edge": edge, "original_first_riser": stair,
           "near_edge_stepping_height_span_m": [min(r["delta_m"] for r in edge if r["delta_m"] is not None),
                                                max(r["delta_m"] for r in edge if r["delta_m"] is not None)],
           "first_riser_height_span_m": [min(r["rise_m"] for r in stair if r["rise_m"] is not None),
                                         max(r["rise_m"] for r in stair if r["rise_m"] is not None)]}
    source.save(HERE / "黑石屋西硬面及第一阶接缝实测.json", out)
    print(out["passed"], out["near_edge_stepping_height_span_m"], out["first_riser_height_span_m"], flush=True)


if __name__ == "__main__":
    main()
