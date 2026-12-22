"""Build 132 with its independently recorded plan-verified elevator attachment."""
from pathlib import Path
import sys
folder=Path(__file__).resolve().parent
shared=folder.parent/"分片共享"
sys.dont_write_bytecode=True
sys.path[:0]=[str(shared/"131-132宿舍"),str(shared/"批八构件基准")]
from build_stage import build
build(folder)
