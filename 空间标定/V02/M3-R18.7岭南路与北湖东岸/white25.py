import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sector25 import *
sys.path.insert(0,str(SCHOOLS/'共享'))
import check_model,check_link
for k,p in H.items():
 result=check_model.validate(p,False)
 write(REPORT/(k+'独立白模.json'),result)
rec=check_link.test(list(H.values()));write(REPORT/'同坐标联查.json',rec);print('tested',len(rec['parts']),flush=True)
