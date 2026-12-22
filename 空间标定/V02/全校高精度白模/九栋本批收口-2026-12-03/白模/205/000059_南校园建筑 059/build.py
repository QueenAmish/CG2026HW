from pathlib import Path
import sys

root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'分片共享'/'204-205宿舍'))
from build_new import save

save(root)
