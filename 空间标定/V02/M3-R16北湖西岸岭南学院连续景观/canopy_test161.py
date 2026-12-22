from pathlib import Path
import sys,bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from grow161 import *
import living161 as l
import canopy16 as ca
bpy.ops.wm.open_mainfile(filepath=str(TEMP),load_ui=False,use_scripts=False)
scene=bpy.context.scene;scene.view_layers[0].update()
a=l.apply(scene)
r=ca.review(scene)
print("NEW QA",len(a['trees']),r["passed"],r["issues"][:12],flush=True)
write(OUT/"试树复查.json",r)
