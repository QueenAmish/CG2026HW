import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context1910 import *
import shoot199
from base19 import openfile
def render10(s,stage,keys,width,samples,sig):
    shoot199.stations=views10;shoot199.I9=I10;shoot199.T9=T10
    shoot199.capture(s,stage,width,samples,keys,sig)
if __name__=='__main__':
 stage,w,n,*ks=sys.argv[sys.argv.index('--')+1:]
 path=M9 if stage=='old' else M10
 sig=sha(path)
 if stage=='old':assert sig==s199==check9('交付汇总')['sha']
 render10(openfile(path),'原版' if stage=='old'else'新版',ks,int(w),int(n),sig)
