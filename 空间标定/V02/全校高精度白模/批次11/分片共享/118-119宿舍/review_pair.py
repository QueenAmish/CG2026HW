"""Run the campus's saved-mesh seam audit for only the 118–119 slice."""

import argparse
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE=Path(__file__).resolve().parent
COMMON=HERE.parents[2]/"共享"
sys.path.insert(0,str(COMMON))
from review_slice import read, slice_terrain, write


def review(blender):
    config=HERE/"slice_review.json"
    group="118-119"
    command=[str(blender),"--background","--factory-startup","--disable-autoexec","--threads","2",
             "--python-exit-code","1","--python",str(COMMON/"review_slice.py"),"--"]
    with TemporaryDirectory(prefix="campus-b11-south-slice-") as directory:
        sites,terrain=Path(directory)/"sites.json",Path(directory)/"terrain.json"
        subprocess.run([*command,"sites",str(config),group,str(sites)],check=True)
        write(terrain,slice_terrain(read(config)[group],read(sites),HERE))
        subprocess.run([*command,"render",str(config),group,str(terrain)],check=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender",type=Path,default=Path("C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"))
    review(parser.parse_args().blender)
