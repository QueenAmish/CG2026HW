"""Prepare only the 205 verified annex and its support from the stamped 2025 plan."""
import argparse
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE/"reference")]
from alignment import RegisteredPlan, read, ring
from registration import SiteFrame
import prepare_site


def prepare(folder):
    source=read(folder/"verified_annex_2025.json")
    campus=read(folder/"campus_input.json")
    opts=read(folder/"design.json")
    assert opts["tag"]=="D205"
    plan=RegisteredPlan(campus["frozen_plan"])
    center=source["diagram_center_fraction_west_to_east"]*plan.length
    width=source["external_width_m"]
    left,right=center-width/2,center+width/2
    s=opts["middle_north_wall_m"]
    start=s+source["diagram_to_recessed_north_wall_m"]
    annex_depth=source["stamped_link_depth_m"]+source["stamped_shaft_depth_m"]
    tip=start+annex_depth
    neck=source["clear_link_width_m"]/2+.083
    shell=[tuple(p) for p in opts["shell_outline_uv"]]
    ground=list(shell)
    i=next(i for i,p in enumerate(shell) if p[0]>right and p[1]==s)
    ground[i+1:i+1]=[(center+neck,s),(center+neck,start),(right,start),(right,tip),
                     (left,tip),(left,start),(center-neck,start),(center-neck,s)]
    opts.update(ground_outline_uv=ground,addition_plan_uv=ring(left,start,right,tip),
                gallery_actual_connection_m=start-s,
                elevator_shaft_depth_m=source["stamped_shaft_depth_m"],
                elevator_documented_gfa_m2=source["verified_gfa_m2"],
                floor_z_override_m=source["previous_display_floor_z_m"],
                verified_elevator_layout=source)
    (folder/"design.json").write_text(json.dumps(opts,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    prepare_site.YardPlan=lambda frozen: SiteFrame(frozen, opts)
    prepare_site.prepare(folder)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate",type=Path)
    prepare(p.parse_args().candidate.resolve())