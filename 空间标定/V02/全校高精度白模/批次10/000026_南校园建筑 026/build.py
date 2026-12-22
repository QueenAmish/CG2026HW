from pathlib import Path
import sys

root=Path(__file__).resolve().parent
shared=root.parent/"分片共享"
sys.path[:0]=[str(shared/"124-125宿舍"),str(shared/"批八构件基准")]
from build_gallery import build

build(root)
