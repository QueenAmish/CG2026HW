from pathlib import Path
import sys

root = Path(__file__).resolve().parent
shared = root.parent / "分片共享"
sys.path[:0] = [str(shared / name) for name in ("118-119宿舍", "批八构件基准", "124-125宿舍", "既验独卫参考")]
from build_118 import build

build(root)
