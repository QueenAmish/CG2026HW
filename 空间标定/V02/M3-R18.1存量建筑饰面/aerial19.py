import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scope19 import *
import aerial172 as a
a.SAMPLE=VIEW
a.TEMP=DATA
a.CAM['校园总览']=([5.,-22.,17.],[.17,-1.,1.81],1810.,2280,1830)
a.run(CAMPUS,'校园总览','饰面',2)
