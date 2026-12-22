import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from land20 import *
s=op(OUT19/file_for('000220'))
a=read(SHAPES/'000220.json.gz')['parts']['R17_Out_000220']
rows=[]
for key,role,name,start,n,j,qty,room in a:
 if 'portal.stone_' not in key:continue
 o=s.objects[name];t=xyz(o)[start:start+n]
 print(key,t.min(0),t.max(0),len(t))
 np.save(TMP/'ionic.npy',t)
