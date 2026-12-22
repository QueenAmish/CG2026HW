import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sector25 import *
from walk25 import test
import runpy
if __name__=='__main__':
 i=int(sys.argv[-1])
 checker=runpy.run_path(str(OUT/'独立复核.py'))
 result=checker['run'](i)
 test(bpy.context.scene,i)
 write(OUT/'复核/重开'/f'{i}.json',result)
 print('accepted',i,result['revision'],flush=True)
