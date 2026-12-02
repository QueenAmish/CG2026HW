"""Trace GBA height and scope for the source polygon labelled 叶保定堂."""

import argparse
import hashlib
import json
import math
from pathlib import Path
from tempfile import gettempdir
from zipfile import ZipFile

import matplotlib.pyplot as plt
import numpy as np
import rasterio
from matplotlib.lines import Line2D
from rasterio.windows import from_bounds
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from review_geometry import B2, HERE, ROOT, Registry, YE, compare, draw_boundaries, format_axis, setup_plot, signature
from registry_input import load_comparisons, load_gba, read_json, read_registry, require, sha256_file, source_polygon, write_json

CAMPUS_MAP = Path(gettempdir()) / "sysu-missing-heights-7dnkgecg" / "overview-map.jpg"
CAMPUS_URL = "https://www.sysu.edu.cn/images/map-south-2024-10.jpg"
FLOORS_URL = ("https://graduate.sysu.edu.cn/sites/default/files/2019-01/"
              "%E5%8D%97%E6%A0%A1%E5%9B%AD%E9%BB%84%E4%BC%A0%E7%BB%8F%E5%A0%82%EF%BC%88"
              "%E9%BB%84%E9%93%AD%E8%A1%8D%E5%A0%82%E3%80%81%E6%9E%97%E6%8A%A4%E5%A0%82%EF%BC%89"
              "%E8%80%83%E5%9C%BA%E5%88%86%E5%B8%83%E5%9B%BE.pdf")
TIES = {"way/1415928029": (2284, 622), "way/1415928030": (2293, 681), "way/300957332": (1532, 1057),
        "way/300957327": (1632, 1086), "way/301319540": (1408, 1329), "way/301319518": (2054, 1438),
        "way/301426307": (1064, 1782), "way/301426269": (1069, 1719), "way/952731576": (2331, 1163)}


def raster_context(g):
    p = B2 / "references" / "CNBH10m_X113Y23_campus.tif"
    with rasterio.open(p) as src:
        require(src.crs.to_epsg() == 32649, "CNBH CRS mismatch")
        window = from_bounds(*g.bounds, src.transform)
        clipped = src.read(1)
        weights = []
        area = 0.0
        for row in range(max(0, math.floor(window.row_off)), min(src.height, math.ceil(window.row_off + window.height))):
            for col in range(max(0, math.floor(window.col_off)), min(src.width, math.ceil(window.col_off + window.width))):
                a = src.transform * (col, row)
                b = src.transform * (col + 1, row + 1)
                size = g.intersection(box(a[0], b[1], b[0], a[1])).area
                value = float(clipped[row, col])
                if size > 0 and math.isfinite(value) and value > 0:
                    weights.append((value, size))
                    area += size
    weights.sort()
    running, q50 = 0.0, None
    for value, weight in weights:
        running += weight
        if running >= area / 2:
            q50 = value
            break
    return {"status": "neighborhood_context_2020", "effective_pixel_count": len(weights), "effective_area_ratio": area / g.area,
            "weighted_median_m": q50, "range_m": [weights[0][0], weights[-1][0]] if weights else None,
            "sha256": sha256_file(p)}


def county_map_diagnostic(path, parts, target, origin):
    by_osm = {p.osm_source_id: p for p in parts}
    eo = np.array([origin["easting_m"], origin["northing_m"]])

    def local(geom):
        a = np.array(geom.centroid.coords[0]) - eo
        return np.r_[a, 1.]

    arr = np.array([local(by_osm[k].geometry) for k in TIES])
    pixels = np.array(list(TIES.values()))
    fit = np.linalg.lstsq(arr, pixels, rcond=None)[0]
    rms = float(np.sqrt(np.mean(np.sum((arr @ fit - pixels) ** 2, axis=1))))
    image = plt.imread(path)
    require(image.shape[1] == 2600, "本次校园概览图匹配点适用 2600 像素宽")
    x0, y0, x1, y1 = 1492, 250, 1559, 436
    patch = image[y0:y1, x0:x1, :3].astype(float)
    if patch.max() <= 1:
        patch *= 255
    mask = (patch[:, :, 0] > 155) & (patch[:, :, 0] - patch[:, :, 1] > 35) & (patch[:, :, 2] - patch[:, :, 1] > 24)
    ys, xs = np.where(mask)
    require(len(xs) > 3000, "学人馆符号提取异常")
    anchor = np.array((x0 + xs.mean(), y0 + ys.mean()))
    shift = anchor - local(by_osm["way/301102119"].geometry) @ fit

    def image_line(points):
        world = np.asarray(points) - eo
        return np.c_[world, np.ones(len(world))] @ fit + shift

    fig, ax = plt.subplots(figsize=(10.8, 7.5), facecolor="#f7faf9")
    fig.subplots_adjust(top=.85, bottom=.12, left=.06, right=.96)
    ax.imshow(image)
    ax.set_xlim(1470, 1895)
    ax.set_ylim(440, 146)
    for p in target.geoms if target.geom_type == "MultiPolygon" else (target,):
        for ring in (p.exterior, *p.interiors):
            xy = image_line(ring.coords)
            ax.plot(xy[:, 0], xy[:, 1], color="#005964", lw=3, linestyle="--")
            ax.plot(xy[:, 0], xy[:, 1], color="#85f1f0", lw=1, linestyle="--")
    ax.scatter(*anchor, s=29, c="#4158c2", edgecolor="#f0f5f7", linewidth=.7)
    ax.annotate("588 学人馆定位", xy=anchor, xytext=(-103, 9), textcoords="offset points", va="center",
                fontsize=9, color="#27323b", arrowprops={"arrowstyle": "->", "color": "#27323b"},
                bbox={"facecolor": "white", "alpha": .9, "edgecolor": "none"})
    ax.set_axis_off()
    fig.suptitle("北门东侧围合院楼 · 校图范围核对", fontsize=22, fontweight="bold", x=.06, ha="left", y=.96)
    fig.text(.06, .891, "青色虚线为冻结 relation/4003088 的外环及庭院，沿 588 作局部平移。",
             fontsize=10.5, color="#41545e")
    fig.text(.06, .035, "校图用于辨认围合体和平面相邻关系，断面与分部边界仍需测绘或竣工图。",
             fontsize=10, color="#41545e")
    fig.savefig(HERE / "叶葆定堂_校图范围核对.png", dpi=168)
    plt.close(fig)
    return {"map_url": CAMPUS_URL, "overview_sha256": sha256_file(path), "global_affine_control_rms_pixels": rms,
            "global_control_count": len(TIES), "nearby_landmark": "588 中大学人馆，way/301102119",
            "local_translation_px": list(shift), "landmark_symbol_centroid_px": list(anchor),
            "scope": "independent local shift for visual identification; not a building survey"}


def plot_sources(g, matched, secondary, reference):
    xo, yo = g.centroid.coords[0]
    from shapely.affinity import translate

    local = lambda p: translate(p, xoff=-xo, yoff=-yo)
    g = local(g)
    data = [
        ("GBA 源面与 CMAB 对照", [("GBA 37.081 m", matched, "#407ca6"),
                               ("CMAB 最大重叠候选", secondary["cmab_v7"][0], "#cf7d3c")]),
        ("3D-GloBFP 的部分重叠要素", [
            (f"{n + 1}   {row['height_m']:.2f} m   IoU {row['iou']:.3f}", row, "#388571")
            for n, row in enumerate(secondary["globfp_2264"])])
    ]
    fig, axes = plt.subplots(1, 2, figsize=(11.3, 7.5), facecolor="#f7faf9")
    fig.subplots_adjust(left=.08, right=.97, top=.81, bottom=.26, wspace=.32)
    fig.suptitle("围合轮廓的估高源面核对", fontsize=22, fontweight="bold", x=.075, y=.955, ha="left")
    fig.text(.075, .88, "黑线为 B1.1 R001。其他虚线为原数据源范围，同一局部米制窗口。",
             fontsize=10.5, color="#41545e")
    bounds = g.bounds
    pad = 13
    for ax, (title, layers) in zip(axes, data, strict=True):
        ax.set_title(title, fontsize=13)
        handles = [Line2D([], [], color="#202628", label="B1.1 围合轮廓")]
        draw_boundaries(ax, g, "#202628", "-", 2.1)
        for label, entry, color in layers:
            geom = entry.get("geometry")
            if geom is None:
                geom = reference[entry["dataset"]][entry["source_key"]]["geometry"]
            geom = local(geom)
            draw_boundaries(ax, geom, color, "--", 1.5)
            if "source_key" in entry and entry["dataset"] == "globfp_2264":
                x, y = geom.intersection(g).representative_point().coords[0]
                ax.text(x, y, label.split()[0], fontsize=9, color="#28584d",
                        bbox={"facecolor": "white", "alpha": .8, "edgecolor": "none"})
            handles.append(Line2D([], [], color=color, linestyle="--", label=label))
        format_axis(ax, (bounds[0] - pad, bounds[1] - pad, bounds[2] + pad, bounds[3] + pad))
        ax.legend(handles=handles, frameon=False, fontsize=8.5, loc="upper left", bbox_to_anchor=(.01, -.18), ncols=2)
    fig.text(.075, .035, "局部重叠可帮助排查部件差异。两套外部矢量均未给出通过 B2 门槛的整体匹配。",
             fontsize=9.2, color="#41545e")
    fig.savefig(HERE / "叶葆定堂_估高源面叠加.png", dpi=165)
    plt.close(fig)


def study(map_path):
    setup_plot()
    parts, origin, _, _ = read_registry()
    ye = next(p for p in parts if p.part_id == YE)
    g = ye.geometry
    matched_height = next(h for h in ye.heights if h["evidence_id"] == ye.baseline["selected_evidence_id"])
    with Registry() as registry:
        source = registry.source(matched_height["source_record_id"])
    package = ROOT / source["local_path"]
    require(sha256_file(package) == source["sha256"], "GBA input archive changed")
    with ZipFile(package) as archive:
        raw = archive.read(source["archive_member"])
    require(hashlib.sha256(raw).hexdigest() == source["member_sha256"], "GBA geometry member hash mismatch")
    feature = json.loads(raw)["features"][int(source["locator"].split("/")[-1])]
    p = feature["properties"]
    require(p["gba_id"] == "4003088" and p["estimated_height_m"] == matched_height["height_value_m"] == 37.081,
            "original GBA locator does not match")
    shape = source_polygon(feature["geometry"])
    audit = read_json(B2 / "results" / "height_audit.json")
    row = next(r for r in audit["records"] if r["part_id"] == YE)
    variance_rank = sum(r["model_variance"] <= p["model_variance"] for r in audit["records"])
    reference, _ = load_comparisons()
    secondary = {name: [] for name in reference}
    for name, dataset in reference.items():
        for key, item in dataset.items():
            common = g.intersection(item["geometry"]).area
            if common <= 1e-8:
                continue
            iou = common / g.union(item["geometry"]).area
            secondary[name].append({"dataset": name, "source_key": key, "height_m": item["height_m"],
                                    "target_cover": common / g.area, "source_cover": common / item["geometry"].area,
                                    "iou": iou, "meets_geometry_screen": iou >= .5 and common / g.area >= .5
                                    and common / item["geometry"].area >= .5})
        secondary[name].sort(key=lambda r: -r["iou"])
    coverage = {name: g.intersection(unary_union([reference[name][r["source_key"]]["geometry"] for r in values])).area / g.area
                for name, values in secondary.items()}
    heldout = next(f for f in read_json(B2 / "results" / "floor_calibration.json")["out_of_fold"] if f["part_id"] == YE)
    neighbors = [
        {"part_id": part.part_id, "osm_source_id": part.osm_source_id, "name": part.name, "distance_m": g.distance(part.geometry),
         "overlap_m2": g.intersection(part.geometry).area}
        for part in parts if part.part_id != YE and part.geometry is not None and g.distance(part.geometry) <= 50
    ]
    other_gba = [{"key": key, "overlap_m2": g.intersection(record["geometry"]).area}
                 for key, record in load_gba().items() if key != "osm/4003088" and g.intersection(record["geometry"]).area > 1e-8]
    scope = county_map_diagnostic(map_path, parts, g, origin)
    plot_sources(g, {"geometry": shape}, secondary, reference)
    result = {
        "B1_1_binding": ye.baseline, "height_evidence": matched_height,
        "GBA_raw_properties": p, "GBA_source_record": source, "GBA_geometry_check": compare(g, shape),
        "GBA_variance_rank_leq": variance_rank, "GBA_variance_sample_count": len(audit["records"]),
        "B2_grade": row["grade"], "B2_warnings": row["warnings"], "B2_floor_ratio_m": row["floor_ratio_m"],
        "secondary_vectors": secondary, "secondary_vector_union_coverage_ratio": coverage,
        "cnbh": raster_context(g), "registered_neighbors_within_50m": sorted(neighbors, key=lambda n: n["distance_m"]),
        "other_gba_features_positive_overlap": other_gba,
        "footprint": signature(g), "courtyard_area_m2": sum(Polygon(r).area for r in g.interiors),
        "diagnostic_low_alternative_m": heldout["prediction_m"], "alternative_basis": heldout,
        "official_floor_guide": {"url": FLOORS_URL, "observed_sha256": "1bd5398153a074b759eeab1bcd1068e912f71e8f7d6b7e181f56c2285c1f26ea",
                                 "reviewed_pages": [1, 2, 3, 4, 5],
                                 "scope": "课室示意图；二楼及以上的叶葆定堂与三座邻堂分区，四五楼图未描画叶葆定堂区域。"},
        "campus_outline_diagnostic": scope,
        "decision_for_review": "37.081米保留为高值隔离预览。围合源面的整体最大值与394栋单体的适用范围待核。",
    }
    write_json(HERE / "叶葆定堂高度证据.json", result)
    return {"iou_projected": result["GBA_geometry_check"]["iou"], "variance_rank": variance_rank,
            "secondary_hits": {k: len(v) for k, v in secondary.items()},
            "union_coverage_ratio": coverage, "cnbh": result["cnbh"],
            "neighbors": result["registered_neighbors_within_50m"], "courtyard_area_m2": result["courtyard_area_m2"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--overview", type=Path, default=CAMPUS_MAP)
    args = parser.parse_args()
    print(json.dumps(study(args.overview), ensure_ascii=False, indent=2))
