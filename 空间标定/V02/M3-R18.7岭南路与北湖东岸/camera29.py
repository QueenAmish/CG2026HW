import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from seat29 import *
import cam27 as c
tag,key=sys.argv[-2:];path=MASTER if tag=='原位'else FINAL
c.e.MAIN8=path;c.e.e.EXTRA.update(cams)
c.e.PRE=FRAMES/tag;c.e.PRE.mkdir(exist_ok=True)
c.e.shooting(key,'总图',884,8)
