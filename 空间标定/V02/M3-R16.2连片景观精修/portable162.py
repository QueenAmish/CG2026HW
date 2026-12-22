"""Read-only reopened-archive proof. Run inside Blender 5.2."""
from pathlib import Path
import bpy,sys,math,os,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
def imports():
    import compose162,architecture162,surfaces162,props162
    import lamina162,earth162,herb162,bark162,depth162,weather162,fourth162,third162,lamps162,porch162
    import motion162,edgework162,junction162,vascular162,micro162,fifth162,tissue162,inhabited162
    import cinema162,held162,seal162,edge_seal162,songyuan162,slope162,reflect162,movie162,film_ee162
    import render162,proof162,routeproof162
    print("Modules available",flush=True)
def verify(path):
    imports()
    from routeproof162 import pose
    from proof162 import lighttest
    import junction162,songyuan162
    import gate162
    rec=read(CHECK/'完整母版.json')
    assert digest(path)==rec['sha']
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    s=bpy.context.scene;_,motion=pose(s)
    assert len(s.objects)==rec['objects'] and not bpy.data.libraries
    names=[o.name for o in s.objects if o.type=='CAMERA']
    assert all(any(n.startswith(c+'_') for n in names) for c in ['F01','J03','Q04','N06','45','B12','H10','J15','M162'])
    missing=[a.name for a in bpy.data.images if a.users and a.source=='FILE' and a.type=='IMAGE' and not a.packed_file]
    assert not missing
    camera=s.camera.name;states=lighttest(s)
    stable=gate162.stable(s);assert stable==read(CHECK/'白模跟随预审.json')['stable']
    q=dict(sha256=rec['sha'],active_camera=camera,world=s.world.name,objects=len(s.objects),images=sum(bool(i.packed_file) for i in bpy.data.images),
           external_files=missing,cameras=len(names),motion=motion,light_groups=states,ground_signature=stable["geometry_and_pose"],
           edging=songyuan162.release(s),curved_pit=junction162.review(s),passed=True)
    print('R162_ARCHIVE_RECORD',json.dumps(q,default=lambda v:v.tolist(),ensure_ascii=True),flush=True)
if __name__=="__main__":
    if '--modules' in sys.argv:imports()
    else:verify(OUT)
