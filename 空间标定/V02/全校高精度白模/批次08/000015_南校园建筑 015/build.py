"""Rebuild building 138 from its own courtyard, site, fit-out, and evidence inputs."""

from pathlib import Path
import sys

folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder.parent/"分片共享"/"园东宿舍共用"))
from build_yard import build

build(folder)
