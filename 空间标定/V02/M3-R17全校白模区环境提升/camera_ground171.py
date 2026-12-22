"""Check the additional views physically against rendered supports at the same horizontal position."""
from pathlib import Path
import sys,bpy,math,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from studies171 import available
from director17 import sensors
from seat17 import grid_for,ground
from mathutils import Vector
import continuous171,eyes171
WALK=VER/'机位脚下与活跃视角.json'
def check():
    site=continuous171.BASE
    assert digest(site)==read(VER/'两湖与校道合并复验.json')['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(site),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    grid=grid_for(s);dg=bpy.context.evaluated_depsgraph_get()
    poses=eyes171.field(sensors());q=available();poses.update(q)
    rows={}
    for key,v in poses.items():
        x,y,z=v['eye']
        hit=ground([x,y],grid,dg)
        level=hit['z_m']if hit else None
        h=z-level if level is not None else None
        mark='待核' if h is None else '实面以下或视角过低'if h<.26 else '近处'if h<1.085 else'正常步行'if h<2.25 else '高视点'
        rows[key]=dict(label=v['name'],eye=v['eye'],terrain=hit,below_camera_m=h,category=mark)
        if h is None or h<.84:print(key,mark,h,v['name'],flush=True)
    # Side angle alternatives, all referenced to the west bank or the actual bridge treads.
    opts=[]
    for y in np.arange(-410.,-315.,1.):
        for x in np.arange(-530.,-442.,1.):
            at=ground([x,y],grid,dg)
            if not at:continue
            opts.append([x,y,at['z_m'],at['material'],at['feature_id']])
    write(WALK,dict(source=digest(site),records=rows))
    write(PLAN/'西湖可站点.json',opts);print(len(rows),len(opts),flush=True)
if __name__=='__main__':check()
