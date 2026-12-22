"""验证各批材质库与白模母件的文件指纹，保留跨批登记。"""

import argparse
from hashlib import file_digest
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
OUTPUT = HERE / "材质库"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


def evaluate(code, row):
    material_file = OUTPUT / f"{code}.blend"
    white_source = Path(row["white_source"])
    if not material_file.is_file() or not white_source.is_file():
        return None
    consistent = (row["library_sha256"] == digest(material_file) and
                  row["white_source_sha256"] == digest(white_source) and
                  row["geometry_before"] == row["geometry_after"] == row["geometry_reopened"] and
                  row["slots_after"] == row["slots_reopened"] and row["white_pieces_reopened"]["passed"])
    if not row["passed"] or not consistent or row["exterior_slots"] < 1 or row["interior_slots"] < 1:
        return None
    result = {key: row[key] for key in (
        "groups", "library_sha256", "source_sha256", "white_source_sha256", "fabric_config_sha256",
        "exterior_slots", "interior_slots", "exterior_surfaces", "interior_surfaces", "white_pieces_reopened",
    )}
    for name in ("r162_migration_reopened", "visibility_reopened", "loose_texture_dependencies",
                 "packed_texture_count", "external_libraries", "local_white_revision", "local_white_original_sha256"):
        if name in row:
            result[name] = row[name]
    result.update(file=f"建筑/材质库/{code}.blend", record=f"建筑/材质库/回读/{code}.json")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", type=Path, help="本批进程回读，按 Requested 留存实际处理范围")
    parser.add_argument("--portable", action="store_true", help="要求逐栋无外链和松散贴图的独立回读")
    args = parser.parse_args()
    codes = {row["part_id"][-6:] for row in read(HERE / "逐栋资料与母件.json")["parts"]}
    gate = read(STAGE / "预审" / "分区放行.json")
    eligible = {str(code)[-6:] for code in gate.get("eligible_parts", ())}
    if eligible - codes:
        raise ValueError(f"放行清单超出既有白模范围 {sorted(eligible-codes)}")
    requested = {str(code)[-6:] for code in read(args.batch)["Requested"]} if args.batch else eligible
    if requested - eligible:
        raise ValueError(f"本批清单出现尚未放行的栋号 {sorted(requested-eligible)}")
    saved = {}
    invalid = []
    for path in sorted((OUTPUT / "回读").glob("*.json")):
        code = path.stem
        if code not in codes:
            continue
        result = evaluate(code, read(path))
        if result:
            saved[code] = result
        else:
            invalid.append(code)
    waiting = sorted(codes - eligible)
    absent = sorted(requested - saved.keys())
    unexpected = sorted(saved.keys() - eligible)
    portable = {code for code, row in saved.items() if row.get("external_libraries") == 0 and
                row.get("loose_texture_dependencies") == [] and "packed_texture_count" in row}
    unverified = sorted(requested - portable)
    summary = {
        "passed": not any([absent, invalid, unexpected, args.portable and unverified]),
        "total_existing_white_models": len(codes), "released_count": len(eligible), "materialized_count": len(saved),
        "requested_batch": sorted(requested), "other_released_pending": sorted((eligible - requested) - saved.keys()),
        "waiting_for_preflight": waiting, "missing_released_libraries": absent,
        "invalid_receipts": invalid, "unexpected_unreleased_libraries": unexpected,
        "portable_count": len(portable), "portability_pending": unverified,
        "r162_migrated_libraries": sorted(code for code, row in saved.items() if row.get("r162_migration_reopened")),
        "exterior_slots": sum(row["exterior_slots"] for row in saved.values()),
        "interior_slots": sum(row["interior_slots"] for row in saved.values()),
        "libraries": saved,
    }
    OUTPUT.mkdir(exist_ok=True)
    output = OUTPUT / "完整索引.json"
    output.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"已放行 {len(eligible)} 栋，独立保存回读有效 {len(saved)} 栋，待放行 {len(waiting)} 栋。")
    if not summary["passed"]:
        raise ValueError(f"核对 {output} 中缺少或异常的衍生库")


if __name__ == "__main__":
    main()
