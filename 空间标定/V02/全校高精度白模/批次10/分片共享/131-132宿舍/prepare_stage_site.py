"""Use the sealed terrain pipeline with the source-specific attachment or doorway."""

import argparse
import json
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(here.parent/"批八构件基准"))

import prepare_site as foundation
from courtyard_variant import CourtyardFrame,lift_registered_frame


def main(folder):
    options=json.loads((folder/"design.json").read_text(encoding="utf-8"))
    spec=options.get("elevator_attachment")
    # Inject the display plan only within this isolated Python run.
    foundation.YardPlan=(lambda shape:lift_registered_frame(shape,spec)) if spec else CourtyardFrame
    foundation.prepare(folder)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    main(parser.parse_args().folder.resolve())
