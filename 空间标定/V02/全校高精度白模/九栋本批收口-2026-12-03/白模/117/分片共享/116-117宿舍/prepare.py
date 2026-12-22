"""Prepare a display terrain from the campus source and the chosen door axis."""

from argparse import ArgumentParser
import gzip
import json
from pathlib import Path

import prepare_site
from frame116 import Dorm116Plan
from yard_layout import YardPlan


def plan(options, footprint):
    return (YardPlan if options["tag"]=="D117" else Dorm116Plan)(footprint)


def prepare(folder):
    options=prepare_site.read(folder/"design.json")
    inputs=prepare_site.read(folder/"campus_input.json")
    frame=plan(options,inputs["frozen_plan"])
    prepare_site.YardPlan=type(frame)
    prepare_site.prepare(folder)
    dest=folder/"site_display.json.gz"
    data=json.loads(gzip.decompress(dest.read_bytes()))
    surface=prepare_site.Surface(data["site"]["vertices"],data["site"]["faces"])
    gate=frame.door(options)
    if options["tag"]=="D117":
        end=options["ramp_end_m"]
        x,y=frame.xy(*gate.station(end))
        edges=[]
        for side in (-1,1):
            u,v=gate.uv(gate.lateral+side*options["entry_half_width_m"],end)
            edges.append(surface.z(*frame.xy(u,v)))
        data["entry"]["ramp_profile"]={"end_m":end,"center_z_m":surface.z(x,y),"edge_z_m":edges}
        data["contacts"].append({"id":"北入口坡末","xyz":[x,y,surface.z(x,y)]})
    else:
        x,y=frame.xy(frame.length+.38,frame.depth*.27)
        row=next(row for row in data["contacts"] if row["id"]=="东端坡脚")
        row["xyz"]=[x,y,surface.z(x,y)]
    payload=json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode("utf-8")
    dest.write_bytes(gzip.compress(payload,mtime=0))


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("building",type=Path)
    prepare(parser.parse_args().building.resolve())

