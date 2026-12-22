import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from settings import *
import shoot
shoot.ROOT=ROOT
shoot.FINAL=FINAL
for key,file in (("--trial","草地试样.blend"),("--reference","原样.blend")):
    if key in sys.argv:
        sys.argv.remove(key)
        shoot.FINAL=ROOT/"工作"/file
shoot.main()
