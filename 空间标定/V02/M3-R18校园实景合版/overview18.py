import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base18 import *
import aerial172 as a
a.SAMPLE=VIEWS
a.TEMP=D
a.CAM['校园总览']=([5.,-22.,17.],[.17,-1.,1.81],1810.,2280,1830)
a.CAM['英东场地']=([352.,-170.,17.],[.105,.997,1.56],298.,1580,1050)
a.CAM['场区俯视']=([355.,-165.,17.],[0.,-.002,1.],298.,1520,1100)
a.CAM['中轴环路']=([94.,34.,18.],[.27,-1.,1.29],573.,1630,1330)
a.CAM['全校鸟瞰']=([0.,-16.,19.],[.25,-1.,1.69],1890.,1720,1330)
args=sys.argv[sys.argv.index('--')+1:]
a.run(MAST if args[0]=='旧版' else TARGET,args[1],args[0],int(args[2]))
