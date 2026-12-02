"""Document the source tags, dimensions and neighbors of unresolved structures."""

import gzip
import json
import math
from pathlib import Path

from registry_input import DEFAULT_DATABASE, HERE, ROOT, read_registry, write_json

TARGETS = ("way/301319465", "way/301319479", "way/301319525", "way/1554041547")


def review():
    parts, _, _, _ = read_registry(DEFAULT_DATABASE)
    by_source = {p.osm_source_id: p for p in parts}
    with gzip.open(ROOT / "资料" / "南校园_OSM快照_2026-11-30.json.gz", "rt", encoding="utf-8") as stream:
        raw = {f"{r['type']}/{r['id']}": r for r in json.load(stream)["elements"]}
    records = []
    for key in TARGETS:
        selected = by_source[key]
        g = selected.geometry
        c = list(g.minimum_rotated_rectangle.exterior.coords)
        sides = [math.dist(a, b) for a, b in zip(c[:-1], c[1:], strict=True)]
        neighbors = []
        for p in parts:
            if p.part_id == selected.part_id or p.geometry is None:
                continue
            distance = g.distance(p.geometry)
            if distance <= 80:
                neighbors.append({"osm_source_id": p.osm_source_id, "name": p.name, "area_m2": p.geometry.area,
                                  "distance_m": distance, "use_kind": p.use_kind,
                                  "osm_tags": raw[p.osm_source_id]["tags"] if p.osm_source_id in raw else {},
                                  "gba_reference_m": p.baseline["baseline_estimated_height_m"] if p.baseline else None})
        neighbors.sort(key=lambda p: (p["distance_m"], p["osm_source_id"] or ""))
        similar = [p for p in neighbors if g.area / 3 <= p["area_m2"] <= g.area * 3]
        records.append({"osm_source_id": key, "area_m2": g.area, "minimum_rectangle_sides_m": [max(sides), min(sides)],
                        "osm_tags": raw[key]["tags"], "source_edit_date": raw[key].get("timestamp"),
                        "nearby_count_80m": len(neighbors), "nearby_similar_area_count": len(similar),
                        "similar_area_neighbors": similar[:10], "nearest_mapped_parts": neighbors[:5]})
    return {
        "comparison_rule": "EPSG:32649 目标面至各部件边界距离不超过 80 米。相近面积为目标的 1/3 至 3 倍。",
        "track_context_source": "https://inc.sysu.edu.cn/cat/156",
        "track_context": "校方列出 220 栋关联英东体育场看台下方空地，无法逐一对应南缘三条现状源面。",
        "interpretation": "尺寸和相邻关系支持分开审查。缺实测与现状立面，体育场构件身份及 398 号实际用途保持待核。",
        "records": records,
    }


if __name__ == "__main__":
    context = review()
    write_json(HERE / "results" / "unknown_geometry_context.json", context)
    for record in context["records"]:
        print(record["osm_source_id"], record["minimum_rectangle_sides_m"], record["osm_tags"],
              record["nearby_similar_area_count"])
