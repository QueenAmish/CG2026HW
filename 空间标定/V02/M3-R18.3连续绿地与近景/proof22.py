import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from detail22 import *
import runpy
from contactread22 import run as field
ns=runpy.run_path(str(OUT/'独立复核.py'))
for arg in sys.argv[sys.argv.index('--')+1:]:
 i=int(arg);r=ns['run'](i)
 if not i:field(bpy.context.scene)
 write(OUT/('复核/重开/%d.json'%i),r)
