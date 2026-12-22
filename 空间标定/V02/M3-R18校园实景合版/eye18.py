import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base18 import *
import eyelevel172 as eye
from compose18 import VANTAGE
eye.EXTRA.update({k:(*v,130.)for k,v in VANTAGE.items()})
eye.EXTRA.update({
 '图书馆南步道':([145.8,64.25,22.98],[163.4,61.,24.04],29.,64.),
 '西球场':([-303.,-26.,162.],[-255.,-201.,13.],31.,259.),
 '英东田径场':([366.9,-83.,180.],[357.1,-178.25,15.2],33.9,265.),
 '英东全景':([369.2,-61.5,141.5],[356,-187.6,15.38],28.,299.),
 '英东场内':([386.7,-141.8,21.25],[351.6,-236.,19.3],33.,153.),
 '松涛园':([387.65,389.78,14.78],[402.,367.65,16.65],30.,72.),
 '中轴':([105.31,143.58,19.84],[128.,142.,21.7],32.,85.),
 '图书馆':([81.9,135.5,20.3],[129.,144.,28.5],32.,100.),
 '林下':([365.95,253.,19.2],[384.,247.,19.28],30.,70.)})
eye.FIELD=VIEWS
args=sys.argv[sys.argv.index('--')+1:];tag=args[0]
eye.MASTER=MAST if tag=='R172' else TARGET
for k in args[3:]:
 if k.startswith('-'):continue
 eye.take(k,int(args[1]),int(args[2]),tag)
