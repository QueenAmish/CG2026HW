from pathlib import Path
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "分片共享" / "第二教学楼"))
from rebuild_389 import generate

generate(root)
