"""Local renderer availability and throughput without altering the current model."""
from pathlib import Path
import sys,bpy,time,platform,os
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
def main():
    pref=bpy.context.preferences.addons['cycles'].preferences
    pref.refresh_devices();dev=[(q.name,q.type,q.use) for q in pref.devices]
    print(dev,platform.processor(),os.cpu_count(),flush=True)
    print('Available',bpy.app.version_string,flush=True)
    scene=bpy.context.scene
    scene.render.engine='CYCLES'
    scene.render.resolution_percentage=100
    scene.render.resolution_x=800;scene.render.resolution_y=450
    scene.cycles.samples=3;scene.cycles.use_denoising=False
    scene.render.filepath=str(WORK/"硬件探针.png")
    dt=time.time()
    bpy.ops.render.render(write_still=True)
    report={"blender":bpy.app.version_string,"cycles_device":dev,"cpu":platform.processor(),"threads":os.cpu_count(),"probe_s":time.time()-dt}
    write(CHECK/"设备能力.json",report)
if __name__=="__main__":main()
