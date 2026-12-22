"""Build 135 with its own photographed furniture style and terrain approach."""

from pathlib import Path
import sys

folder=Path(__file__).resolve().parent
shared=folder.parent/"分片共享"
sys.path[:0]=[str(shared/"北片宿舍"),str(shared/"批八构件基准")]
from build_north import build

build(folder)
