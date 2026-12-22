"""Apply existing display grading with the modeled corridor entry position."""

import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/name) for name in ("批八构件基准","124-125宿舍")]
import prepare_site
from single_frame import SinglePlatePlan


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building",type=Path)
    args=parser.parse_args()
    prepare_site.YardPlan=SinglePlatePlan
    prepare_site.prepare(args.building.resolve())
