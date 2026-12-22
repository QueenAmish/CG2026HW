"""Repeat the R19.6 façade cameras against the two saved clinic models."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import render124 as r
from build124 import D, PYN, W


REVIEWS={
    "match_nw26":((3.7354,31.6580,21.08),(11.51,10.141,25.83),24.0,True,None),
    "match_west":((-17.2,12.3,20.95),(1.46,5.97,24.65),28.0,True,None),
    "match_south":((66.90,-13.8,20.91),(47.6,0.,23.51),28.0,True,None),
    "match_east":((80.7,-8.9,21.06),(W-1.4,12.1,23.42),24.0,True,None),
    "northwest_definitions":((-2.7,24.8,22.8),(4.34,D,24.25),24.0,True,None),
    "east_balcony_detail":((W+6.9,4.9,24.92),(W+.67,9.48,23.56),33.0,True,None),
    "west_fret_detail":((-6.4,10.6,24.56),(-.48,7.42,23.64),34.0,True,None),
    "south_door_detail":((61.1,-8.75,20.91),(52.48,-.08,21.00),28.0,True,None),
    "north_diamond_detail":((15.21,15.1,27.39),(14.6,10.81,26.65),42.0,True,None),
    "porch_roof_detail":((14.44,17.7,28.),(21.58,PYN+.22,25.81),28.0,True,None),
}
PAIR_NAMES=("match_nw26","match_west","match_south","match_east")
PRIOR=ROOT.parents[1]/"批次31"/ROOT.name/"model.blend"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names",nargs="*",metavar="VIEW")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    r.VIEWS.update(REVIEWS)
    for name in PAIR_NAMES:
        r.VIEWS[name+"_before"]=r.VIEWS[name]
    names=args.names or r.VIEWS
    if set(names)-r.VIEWS.keys():
        parser.error(f"Unknown views: {set(names)-r.VIEWS.keys()}")
    path=ROOT/"visual"/"cameras.json"
    prev=json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    for name in names:
        source=PRIOR if name.endswith("_before") else None
        result=r.picture(name,source)
        result["basis"]="batch31_saved" if source else "batch32_saved"
        if name.startswith("match_nw26"):
            result["evidence_camera_xy"]="Wikimedia 277-NW26 EXIF; yaw/pitch aligned to the north entrance"
        prev[name]=result
    prev["model_sha256"]=hashlib.sha256((ROOT/"model.blend").read_bytes()).hexdigest()
    if PRIOR.is_file():
        prev["baseline_sha256"]=hashlib.sha256(PRIOR.read_bytes()).hexdigest()
    path.write_text(json.dumps(prev,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
