"""Actual saved library spot checks. Keep changes in isolated RAM, only still images for evaluation."""
from pathlib import Path
import sys,bpy,math,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
import inspect_area17 as probe,sky17
from director17 import cam
from metrics17 import mem
def base():
    pass
def run_east():
    sys.path.insert(0,str(ROOT/'道路/园东湖东岸'))
    import east_lake17
    s,row=probe.stage('E07',0)
    import surface171
    effect=surface171.apply(s)
    east_lake17.apply(s)
    s.camera.data.lens=29.
    s.render.resolution_x=808;s.render.resolution_y=505;s.cycles.samples=10
    s.render.threads=8
    s.render.filepath=str(STATIC/'E07_地表修正试验.png')
    print('ready',mem(),str(effect['usage']),flush=True)
    bpy.ops.render.render(write_still=True)
    print('done',mem(),flush=True)
if __name__=='__main__':run_east()
