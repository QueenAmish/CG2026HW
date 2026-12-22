from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from grove194 import *
from base19 import openfile
s=openfile(original);h=Surface(s);col=group(s,'R19.4 · 西阶与黑石屋实景树')
rows=grow(s,col,h);s.view_layers[0].update()
auditlog('重点树形',rows)
bpy.data.libraries.write(str(job/'trees194.blend'),{col},compress=True,fake_user=False)
print('forest',len(rows))
