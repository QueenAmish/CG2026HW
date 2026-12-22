import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from land20 import *
import aerial172 as a
a.SAMPLE=VIEW20
a.TEMP=TMP
a.CAM['校园总览']=([5.,-22.,17.],[.17,-1.,1.81],1810.,2280,1830)
a.run(MASTER20,'校园总览','R182',2)
