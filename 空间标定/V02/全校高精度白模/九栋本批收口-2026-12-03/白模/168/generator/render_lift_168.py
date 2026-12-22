"""Render both 168 lift cabs and a control close-up from saved models."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import Review


def views(root, out):
    review = Review(root, out, None)
    review.workbench.studio_light = "studio.sl"
    z = review.s.floor
    for side, center in (("west", 21.33), ("east", 48.65)):
        review.picture("cabin_" + side, (center - .73, 13.48, z + 1.61),
                       (center + .17, 14.62, z + 1.05), "PERSP", 15.5,
                       dim=(1240, 1000), indoor=True)
    review.picture("cabin_west_control", (20.58, 13.74, z + 1.46),
                   (22.13, 13.93, z + 1.22), "PERSP", 37,
                   dim=(1240, 1000), indoor=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("building", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
    views(a.building.resolve(), a.output.resolve())

