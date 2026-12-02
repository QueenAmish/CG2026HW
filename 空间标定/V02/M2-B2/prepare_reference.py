"""Make a small comparison extract from previously cached V7 and 2264 assets."""

import argparse
import gzip
import hashlib
import json
import math
import tempfile
from pathlib import Path

import pyogrio
from shapely.geometry import mapping

from registry_input import HERE, REFERENCE_CLIP, canonical_json, read_json, require, sha256_file

CACHE = Path(tempfile.gettempdir()) / "sysu-m2-height-sources-v02"
GLOBFP_FILE = "2264_112.5_22.5_113.75_23.75_guangdongCN.zip"
GLOBFP_MD5 = "00f97cf17bb6f4276a9ade92d9df0e6c"


def extract(cache, output):
    cache = Path(cache)
    output = Path(output)
    cmab_path = cache / "cmab_v7_campus.json"
    globfp_path = cache / GLOBFP_FILE
    policy = read_json(HERE / "height_policy.json")
    with globfp_path.open("rb") as stream:
        require(hashlib.file_digest(stream, "md5").hexdigest() == GLOBFP_MD5, "既有 2264 瓦片 MD5 不符")
    cmab = [
        {"key": str(feature["properties"]["merged_id"]), "height_m": feature["properties"]["Height"],
         "source_member": tile["source_member"], "geometry": feature["geometry"]}
        for tile in read_json(cmab_path) for feature in tile["features"]
    ]
    info = pyogrio.read_info(f"/vsizip/{globfp_path.as_posix()}")
    require(info["crs"] == "EPSG:4326", "2264 切片 CRS 不符")
    df = pyogrio.read_dataframe(f"/vsizip/{globfp_path.as_posix()}", bbox=tuple(policy["study_bounds_crs84"]), fid_as_index=True)
    globfp = [
        {"key": f"2264/fid/{fid}", "height_m": float(row.Height) if math.isfinite(row.Height) else None,
         "published_id": int(row.id), "geometry": mapping(row.geometry)}
        for fid, row in df.iterrows()
    ]
    require((len(cmab), len(globfp)) == (687, 2178), "与前轮校园裁切行数不一致")
    payload = {
        "crs": "OGC:CRS84",
        "bounds": policy["study_bounds_crs84"],
        "records": {"cmab_v7": cmab, "globfp_2264": globfp},
        "provenance": {
            "cmab_v7": {
                "url": "https://doi.org/10.6084/m9.figshare.27992417.v7",
                "license": "CC BY 4.0",
                "cached_input_sha256": sha256_file(cmab_path),
                "producer": "Zhang, Zhao and Long",
                "reference_epoch": None,
            },
            "globfp_2264": {
                "url": "https://figshare.com/articles/dataset/3D-GloBFP_the_first_global_three-dimensional_building_footprint_dataset_PART_grid_ID_2000-2299_/28904453",
                "license": "CC BY 4.0",
                "producer": "Che et al.",
                "verified_original_md5": GLOBFP_MD5,
                "reference_epoch": 2020,
            },
        },
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as stream:
        stream.write(gzip.compress(canonical_json(payload).encode("utf-8"), mtime=0))
    return {"rows": [len(cmab), len(globfp)], "sha256": sha256_file(output), "path": str(output)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--output", type=Path, default=REFERENCE_CLIP)
    args = parser.parse_args()
    print(json.dumps(extract(args.cache, args.output), ensure_ascii=False))
