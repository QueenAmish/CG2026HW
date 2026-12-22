"""Cross-check the saved shops against independently transcribed public letting records."""

import argparse
import json
import runpy
import sys
from pathlib import Path


# School letting results 188 and 616, and school notice 963 at zwc.sysu.edu.cn.
SOURCE_ROOMS = {
    "000075": {
        "L1-001-005": ("market", 128.14, {"checkout-register", "cold-cabinets", "produce-islands"}),
        "L1-006-012": ("salon", 171.20, {"mirror-and-styling-chairs", "wash-station"}),
    },
    "000076": {
        "L1-001": ("barber", 26.00, {"mirror-and-styling-chairs", "wash-station"}),
        "L1-002": ("boutique_stationery", 20.52, {"gift-display-rack", "card-and-stationery-display", "boutique-checkout"}),
        "L1-003-007": ("salon", 109.37, {"mirror-and-styling-chairs", "wash-station"}),
        "L1-009": ("locks", 27.74, {"key-workbench", "supplies"}),
        "L1-010": ("tailor", 28.88, {"sewing-machine", "cutting-table"}),
        "L1-011-012": ("stationery", 45.26, {"merchandise-west", "merchandise-east"}),
    },
}


def check(folder):
    reference = Path(__file__).resolve().parent / "分片共享/西北混合共用/audit_saved.py"
    audit_saved = runpy.run_path(str(reference))["audit"]
    report = audit_saved(folder)
    expected = SOURCE_ROOMS[report["part_id"].rsplit("-", 1)[-1]]
    actual = {item["room_id"]: item for item in report["verified_shops"]}
    if actual.keys() != expected.keys():
        raise ValueError(f"公告铺面对应缺失或新增 {actual.keys() ^ expected.keys()}")
    for key, (use, area, fittings) in expected.items():
        saved = actual[key]
        if (saved["use"], saved["recorded_letting_area_m2"]) != (use, area):
            raise ValueError(f"铺号的用途或公告面积不符 {key}")
        if saved["route_samples"] < 3 or not fittings.issubset(saved["fixture_kinds"]):
            raise ValueError(f"铺号的实际通行或设施缺失 {key}")
    if "L1-002" in expected:
        document = json.loads((folder / "model.json").read_text(encoding="utf-8"))
        planned = next(room for room in document["rooms"] if room["id"] == "L1-002")
        if (planned["usage_status"], planned["notice_issued_date"], planned["usage_source_id"]) != (
            "proposed_letting", "2026-11-20", "W533-SHOP2026"
        ):
            raise ValueError("533 栋 002 房须保留最新公告的拟招租口径")
    initial = json.loads((folder / "陈设及商铺通行专项复核.json").read_text(encoding="utf-8"))
    if initial != report:
        raise ValueError("主审重开后的复核与自检有差异")
    return {"passed": True, "published_shops_verified": len(actual), **report}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    result = check(args.building.resolve())
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    print(result["part_id"], "checked shops", result["published_shops_verified"])
