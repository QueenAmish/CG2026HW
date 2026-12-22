import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sector25 import *
import cam25
import runpy
from mathutils import Vector
api=runpy.run_path(str(OUT/'校园巡览.py'))
who=int(sys.argv[-2]);air=int(sys.argv[-1])!=0
r=api['ROADS'][who];tag='低空' if air else '步行'
fraction={2:.702,3:.34,7:.527,9:.58,10:.41,11:.269,12:.74,13:.586,14:.66,15:.843,16:.34,17:.75}.get(who,.33)
p,d=api['pose'](r,(len(r['pts'])-1)*.5*fraction,fly=air,above=43.)
if air:d.z-=.245;d.normalize()
title='%02d_%s_%s'%(who,r['title'],tag)
cam25.e.EXTRA[title]=(list(p),list(p+24*d),30.5 if air else 29,186. if air else 147.)
cam25.PRE=VIEW/'路线抽查';cam25.PRE.mkdir(exist_ok=True)
cam25.shooting(title,'R187',800,6)
