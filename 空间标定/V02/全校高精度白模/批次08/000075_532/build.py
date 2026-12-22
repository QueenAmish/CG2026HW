from pathlib import Path
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "分片共享" / "西北混合共用"))
from mixed import build

build(root)
