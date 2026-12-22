"""Build the independently registered 133 dorm model from batch inputs."""

from pathlib import Path
import sys

sys.dont_write_bytecode = True
folder = Path(__file__).resolve().parent
sys.path.insert(0, str(folder.parent / "分片共享" / "133-134宿舍"))
from build_133 import build

build(folder)
