import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from avenue192 import *
s=openfile(buf/'轴线白审.blend');west(s);h=Surface(s);avenue(s,h)
note('done',len(s.objects))
