from pathlib import Path
import sys

root = Path(__file__).resolve().parent
shared = root.parent / '分片共享'
sys.path[:0] = [str(shared / folder) for folder in ('122-120宿舍', '124-125宿舍', '批八构件基准')]
from courtyard_120 import build

build(root)
