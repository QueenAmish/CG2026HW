"""Build the selected dorm from standalone preprocessed inputs in the batch."""

import sys
from pathlib import Path

FOLDER=Path(__file__).resolve().parent
sys.path.insert(0,str(FOLDER.parent/"分片共享"/"116-117宿舍"))

from build_dorm import build

if __name__=="__main__":
    build(FOLDER)

