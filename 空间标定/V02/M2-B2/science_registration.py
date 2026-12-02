"""Check whether the published 408 plan supports new part geometry."""

import argparse
import json
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from shapely.geometry import Polygon

from registry_input import DEFAULT_DATABASE, HERE, read_registry, sha256_file, write_json

PLAN_IMAGE = Path(tempfile.gettempdir()) / "sysu-3building-elevations-q1aol_2o" / "science-update-1-preview.png"
PLAN_URL = "https://ghzyj.gz.gov.cn/attachment/7/7204/7204772/8689540.jpg"
# Centroids read on the 1500-pixel-wide planning preview. These are coarse ties.
TIES = [
    ("427", "way/301426269", (1011, 219)),
    ("425", "way/301426307", (995, 375)),
    ("415", "way/301426268", (1262, 278)),
]
ILLUSTRATIVE_BLOCK_EDGE = [(1116, 372), (1300, 421), (1241, 647), (1058, 604)]
CHECK_MAX_M = 2.0


def fit_similarity(pixels, meters):
    lhs = []
    for x, y in pixels:
        lhs += [[x, y, 1, 0], [-y, x, 0, 1]]
    a, b, tx, ty = np.linalg.lstsq(np.asarray(lhs), np.asarray(meters).ravel(), rcond=None)[0]
    return np.array([[a, b], [b, -a]]), np.array([tx, ty])


def audit(image_path, output):
    parts, _, _, _ = read_registry(DEFAULT_DATABASE)
    by_source = {p.osm_source_id: p for p in parts}
    selected = by_source["way/1554041545"]
    native = np.array([by_source[key].geometry.centroid.coords[0] for _, key, _ in TIES])
    pixels = np.array([pixel for _, _, pixel in TIES])
    image = plt.imread(image_path)
    if image.shape[1] != 1500:
        raise ValueError("配准检查的取点对应 1500 像素宽预览")
    matrix, offset = fit_similarity(pixels, native)
    residuals = np.linalg.norm(pixels @ matrix.T + offset - native, axis=1)
    held_out = []
    for i in range(len(TIES)):
        keep = np.arange(len(TIES)) != i
        m, t = fit_similarity(pixels[keep], native[keep])
        held_out.append(float(np.linalg.norm(pixels[i] @ m.T + t - native[i])))
    coarse = Polygon(np.asarray(ILLUSTRATIVE_BLOCK_EDGE) @ matrix.T + offset)
    overlap = coarse.intersection(selected.geometry).area / coarse.union(selected.geometry).area
    figure = {
        "source": PLAN_URL, "preview_file_sha256": sha256_file(image_path),
        "tolerance_proposed_m": CHECK_MAX_M, "model": "2D similarity, image y down to UTM north",
        "m_per_pixel": float(np.linalg.norm(matrix[0])),
        "tie_points": [
            {"campus_label": label, "osm_source_id": key, "pixel": list(pixel),
             "residual_m": float(residuals[i]), "held_out_error_m": held_out[i]}
            for i, (label, key, pixel) in enumerate(TIES)
        ],
        "rms_fit_m": float(np.sqrt(np.mean(residuals ** 2))),
        "rms_held_out_m": float(np.sqrt(np.mean(np.asarray(held_out) ** 2))),
        "approximate_whole_outline_iou": overlap,
        "labels_reviewed": ["A1/A2 主体 H=19.95 m", "中部二层屋面 H=8.90 m"],
        "new_geometry_revision": None,
        "conclusion": "批后总平仅用于图示高度定位。相似变换使用建筑质心粗控制，缺乏测绘控制及可确认的独立分部闭合线。",
    }
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "science_plan_registration.json", figure)
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "DejaVu Sans"]
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.imshow(image)
    inv = np.linalg.inv(matrix)
    xy = (np.asarray(selected.geometry.exterior.coords) - offset) @ inv.T
    ax.plot(xy[:, 0], xy[:, 1], color="#00bcc3", linewidth=2.2, linestyle="--", label="V01 整体来源面投回图纸")
    ax.scatter(pixels[:, 0], pixels[:, 1], s=38, color="#ef8354", edgecolor="white", label="三处校内建筑质心粗控制")
    for (label, _, _), (x, y) in zip(TIES, pixels, strict=True):
        ax.annotate(label, (x, y), (6, 8), textcoords="offset points", color="#7d3318",
                    bbox={"facecolor": "white", "alpha": .9, "edgecolor": "none"})
    ax.set_xlim(822, 1420)
    ax.set_ylim(700, 143)
    ax.set_axis_off()
    ax.legend(loc="lower left", fontsize=9)
    ax.set_title("408 栋规划调整图配准检查")
    fig.text(.5, .025, f"留一检核 RMS {figure['rms_held_out_m']:.2f} m。示意范围供审核。", ha="center", fontsize=9)
    fig.savefig(output / "science_plan_audit.png", bbox_inches="tight", dpi=165)
    plt.close(fig)
    return figure


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, default=PLAN_IMAGE)
    parser.add_argument("--output", type=Path, default=HERE / "results")
    args = parser.parse_args()
    print(json.dumps(audit(args.image, args.output), ensure_ascii=False))
