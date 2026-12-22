import sys,runpy,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context197 import *
def again(name):
    # Give the existing review harness dedicated output paths, keep R19.6 evidence read-only.
    import context196 as cfg
    oldread=cfg.readback
    srcqa=cfg.qa196
    cfg.target196=target197;cfg.root196=root197;cfg.temp196=tmp197;cfg.qa196=qa197
    cfg.readback=lambda name:load197(name)if name=='全部相机'else read(srcqa/(name+'.json'))
    cfg.journal=log197
    if name=='validate196':shutil.copyfile(temp196/'plantcuts.json',tmp197/'plantcuts.json')
    runpy.run_path(str(D/(name+'.py')),run_name='__main__')
