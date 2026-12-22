"""Build the 180 dorm from its own campus, evidence, and graded-site inputs."""
from pathlib import Path
import sys

folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder.parent/"分片共享"/"宿舍共用"))

from dorm_builder import build

build(folder)
