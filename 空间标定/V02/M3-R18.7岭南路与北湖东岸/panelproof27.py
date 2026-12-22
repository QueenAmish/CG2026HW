import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sector27 import *
sys.path.insert(0,str(SCHOOLS/'共享'))
import check_model,check_link
p=next((SCHOOLS/'批次29').glob('000103*'))
r=check_model.validate(p,False);r['sha']=digest(p/'model.blend');r['scene_hash']=digest(p/'scene.blend')
write(p/'主审指纹.json',{x:r.pop(x)for x in ('sha','scene_hash','regional') if x in r})
write(p/'主审回读.json',r)
write(p/'主审联查.json',check_link.test([p,B29]))
print('pass',r['components'],r['required_views_verified'])
