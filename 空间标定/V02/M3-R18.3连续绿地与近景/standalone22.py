import inspect
from detail22 import *
def emit():
 s=(BASE21/'verifyseat22.py').read_text('utf8')
 s=s[s.index('from mathutils'):s.index("if __name__")]
 header="""# Blender 5.2. Read-only check of the final campus and all 32 ground-floor pilaster shoes.
import bpy, json, gzip
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
NOTES=ROOT/'复核/近景'
def write(p,obj):
    print(p.name, obj['n'], obj['low'], obj['high'])
"""
 s=header+inspect.getsource(xyz)+inspect.getsource(cid)+inspect.getsource(read)+s+"""
if __name__=='__main__':
 bpy.ops.wm.open_mainfile(filepath=str(next(ROOT.glob('*R18.4.blend'))),use_scripts=False,load_ui=False)
 s=bpy.context.scene;s.view_layers[0].update();verify(s)
"""
 compile(s,'415','exec')
 (OUT/'415柱脚复核.py').write_text(s,'utf8')
if __name__=='__main__':emit()
