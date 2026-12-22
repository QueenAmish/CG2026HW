import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sector27 import *
sys.path.insert(0,str(SCHOOLS/'共享'))
import check_model,check_link
p=next((SCHOOLS/'批次30').glob('000275*'))
h='58ea3ae5b6ea302d9d0c760d36b6981bc2e5b269c0c546aab6a9e7a0688ae399'
assert digest(p/'scene.blend')==h
assert digest(p/'site_handoff.geojson')=='bbd5a20d1e34d23a638a57fda16b2c878a6f8265c1f38525ba91ba034efb2221'
r=check_model.validate(p,False)
r.update(sha=digest(p/'model.blend'),scene_hash=h)
write(p/'主审指纹.json',{x:r.pop(x)for x in ('sha','scene_hash','regional') if x in r})
write(p/'主审回读.json',r)
pair=check_link.test([p,next((SCHOOLS/'批次30').glob('000133*'))])
write(p/'主审联查.json',pair)
s=op(p/'scene.blend')
db=[o for c in ('R172_Out_000275','R172_In_000275')for o in bpy.data.collections[c].all_objects]
assert len(db)==r['components']==427 and r['passed'] and pair['passed']
print('tied',len(db),flush=True)
for o in db:
 if 'light'in o.name.lower() or any(('light'in m.name.lower() or 'lamp'in m.name.lower())for m in o.data.materials):
    v=xyz(o);print(o.name,np.round(v.min(0),2),np.round(v.max(0),2),[m.name for m in o.data.materials if 'light'in m.name.lower() or 'lamp'in m.name.lower()],flush=True)
write(TEMP/'retail-ready.json',r)
