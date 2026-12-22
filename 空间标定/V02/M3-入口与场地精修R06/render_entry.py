"""Render comparable saved views of both new entries and the complete campus."""

import argparse
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT/"共用")]
from blender_entry import BLEND, read, sha, write
import render_axis as prior


prior.BLEND = BLEND
prior.common.BLEND = BLEND


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=ROOT)
    cli.add_argument("--scope", choices=("look", "all"), default="all")
    args = cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    root = args.root.resolve()
    viewer = prior.Views(root)
    index = read(root/"R06场景装配索引.json")
    viewer.index = index["render_spatial_index"]
    viewer.overrides = index["local_exterior_overrides"]
    viewer.assets = {k: v for k, v in viewer.assets.items() if k[-6:] not in viewer.overrides}
    if args.scope=="all":
        viewer.ortho()
        viewer.oblique()
    for row in read(root/"入口机位.json"):
        viewer.image("R06_"+row["key"],row["camera"],(1360,880),row["bounds"],False,False,False,True)
    write(viewer.vision / f"R06预览_{args.scope}.json", {
        "blend_sha256":sha(root/BLEND), "images":viewer.rendered
    })


if __name__ == "__main__":
    main()
