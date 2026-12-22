from pathlib import Path
import sys,bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe19 import *
from context196 import *
from outside196 import replace,lamprail
from module195 import columns,surface
from math import sin,cos,pi
def main():
 s=openfile(target196)
 moved=replace(s.objects['E+00 N-01 · 接地与绿地'],temp196/'bench.npz',temp196/'westdeck.npz')
 note('regraded',moved)
 # Double returning ceramic curls visible in the 304 elevation. Attach to the six existing vent frames.
 P=columns(s,89,'CC-89-2');P.start('304 · 花砖内侧釉线','window',walk='')
 for x in (-.952,.524):
    for k in range(3):
        z=21.61+1.208+.343*k
        for j in range(4):
            a=j*pi*.5
            path=[]
            for t in np.linspace(-pi*.615,pi*.615,13):
                dx=.085+.065*cos(t);dy=.061*sin(t)
                path.append((x+dx*cos(a)-dy*sin(a),5.955,z+dx*sin(a)+dy*cos(a)))
            lamprail(P,path,.0125,8)
        for e in (-1,1):
            P.box(x+.111*e,5.971,z,.032,.039,.032,'indigo',pi*.25)
 obj=P.end();obj.data.materials[0]=next((m for m in bpy.data.materials if '蓝釉花砖'in m.name),surface('indigo'))
 # Keep the line of the photographed light fixture attached at its back plate.
 P.start('门旁八面小壁灯','equipment',walk='')
 P.box(1.153,6.02,24.085,.081,.104,.169,'dh')
 P.rod((1.153,6.01,24.092),(1.153,6.152,24.092),.024,'dh')
 P.rod((1.153,6.136,23.908),(1.153,6.136,24.124),.061,'insideglass',.103,n=8)
 for i in range(8):
    t=i*pi/4
    P.rod((1.153+.061*cos(t),6.136+.061*sin(t),23.906),(1.153+.104*cos(t),6.136+.104*sin(t),24.138),.006,'dh',n=6)
 P.rod((1.153,6.136,24.119),(1.153,6.136,24.209),.116,'green',.028,8)
 P.rod((1.153,6.136,23.871),(1.153,6.136,23.911),.034,'green',.079,8)
 P.end()
 s.view_layers[0].update()
 save(temp196/'corrected.blend')
 note('updated',sha(temp196/'corrected.blend'))
if __name__=='__main__':main()
