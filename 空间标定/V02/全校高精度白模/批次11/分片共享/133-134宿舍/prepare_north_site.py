"""Generate 133's local display ground from the exact archived terrain triangles."""

import argparse
from pathlib import Path

from north_plan import Courtyard133
import prepare_site as shared


def prepare(folder):
    options = shared.read(folder / "design.json")
    if options["tag"] == "D134":
        from site_134 import prepare_134
        return prepare_134(folder, shared.read(folder / "campus_input.json"), options)
    spec = options["elevator_attachment"]
    shared.YardPlan = lambda outline: Courtyard133(outline, options).footing_plan(spec)
    shared.prepare(folder)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building", type=Path)
    prepare(parser.parse_args().building.resolve())
