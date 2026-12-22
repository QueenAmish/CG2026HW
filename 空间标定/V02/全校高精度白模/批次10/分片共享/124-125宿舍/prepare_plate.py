"""Apply the checked TIN grading functions to the frozen four-corner outlines."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"批八构件基准"))
import prepare_site
from plate_layout import PlatePlan


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building",type=Path)
    args=parser.parse_args()
    # Supply the rectangular plan implementation to the imported grading
    # program in this subprocess. The read-only module file is never edited.
    prepare_site.YardPlan=PlatePlan
    prepare_site.prepare(args.building.resolve())
