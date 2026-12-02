"""A pair of photo-constrained guardians at the north steps."""

import math

import numpy as np

from lingnan_core import NORTH, cuboid, eased_box, rectangle, sphere, tube, turned


def guardian(h, side, x, y, z):
    scale=1.08 if side=="east" else 1.0
    pedestal=h.group("guardian."+side+".pedestal","foundation",NORTH,state="photo_estimated",walk="obstacle")
    body=h.group("guardian."+side+".body","sculpture",NORTH,state="photo_estimated",walk="obstacle")
    relief=h.group("guardian."+side+".relief","sculpture",NORTH,state="photo_estimated")
    for zz,hh,ax,ay in ((0,.08,.48,.55),(.08,.31,.432,.50),(.31,.37,.466,.53),(.37,.44,.49,.55)):
        rectangle(pedestal,"limestone",(x-ax,y-ay,x+ax,y+ay),z+zz,z+hh,.017)
    for s in (-1,1):
        for i in range(4):
            center=x-.27+.176*i
            v=[(center+r*.083*math.cos(t),y+s*.508,z+.20+r*.065*math.sin(t))
               for t,r in zip(np.linspace(0,2.50*math.pi,45),np.linspace(1.0,.25,45),strict=True)]
            relief("relief",tube(v,.0085,10),True)
    t0=z+.432
    front_bias=.020 if side=="east" else -.015
    def at(u,v,k):
        return x+scale*u,y+scale*v,t0+scale*k
    def blob(u,v,k,a,b,c):
        body("sculpture",sphere(*at(u,v,k),a*scale,b*scale,c*scale,30,21),True)
    def line(mat,coords,r):
        relief(mat,tube([at(*p) for p in coords],r*scale,12),True)
    blob(0,-.139,.330,.251,.299,.291)
    blob(0,.008,.585,.266,.245,.318)
    blob(front_bias,.105,.815,.246,.229,.229)
    blob(front_bias,.021,.945,.193,.184,.189)
    for s in (-1,1):
        blob(s*.175,-.135,.124,.134,.204,.14)
        blob(s*.150,.107,.363,.095,.135,.284)
        blob(s*.159,.220,.091,.125,.142,.096)
        for j in range(4):
            blob(s*.153-.072+j*.047,.317,.068,.032,.047,.049)
        blob(s*.151,.163,.804,.085,.119,.087)
        blob(s*.159,.036,.997,.066,.063,.077)
        coords=[(s*.114+.061*math.cos(a),.304+.014*math.sin(a),.904+.034*math.sin(a))
                for a in np.linspace(0,math.tau,44)]
        line("relief",coords,.014)
        line("relief",[(s*.178,.285,.955),(s*.137,.329,.960),(s*.084,.331,.954),(s*.058,.299,.924)],.019)
        for j,v in enumerate((-.128,-.063,.008,.081,.155)):
            for k,z1 in enumerate((.70,.785,.863,.944,1.012)):
                if k>=3 and abs(v)>.092:
                    continue
                arc=[]
                for r,a in zip(np.linspace(.061,.019,36),np.linspace(.1,2.39*math.pi,36),strict=True):
                    arc.append((s*(.202+.027*math.cos(.7*a)+.008*(j%2)),v+r*math.cos(a),z1+r*math.sin(a)))
                line("relief",arc,.0107+(j%2)*.0019)
        for j in range(5):
            line("relief",[(s*.11,.286,.703-j*.028),(s*.172,.246,.664-j*.035),(s*.119,.205,.568-j*.029)],.0084)
    blob(front_bias,.322,.853,.083,.070,.054)
    blob(front_bias,.292,.741,.157,.121,.042)
    line("plinth",[(-.143,.319,.806),(-.067,.362,.771),(0,.371,.764),(.067,.364,.774),(.143,.321,.804)],.019)
    for u in (-.090,-.041,.039,.090):
        line("limestone",[(u,.365,.801),(u,.366,.769)],.009)
    turn=-1 if side=="east" else 1
    line("sculpture",[(0,-.301,.334),(turn*.154,-.365,.347),(turn*.266,-.291,.46),
                     (turn*.250,-.209,.622),(turn*.186,-.158,.661)],.032)
    for u,v in ((-.177,.268),(.162,.265),(.139,-.113)):
        h.anchors(pedestal("limestone",cuboid(x+u-.029,y+v-.029,x+u+.030,y+v+.030,z+.424,z+.441)),
                  (len(h.rows["guardian."+side+".pedestal/limestone"]["vertices"])-1,))


def forecourt_details(h, ground):
    for name,x in (("east",3.98),("west",-3.98)):
        y=18.91
        guardian(h,name,x,y,ground(x,y)-.008)
    lamp=h.group("site.lanterns_north","equipment",NORTH,state="photo_estimated",walk="obstacle")
    for x in (-6.50,6.50):
        y=16.94
        z=ground(x,y)
        lamp("plinth",turned(x,y,[(z,.16),(z+.095,.17),(z+.117,.121),(z+.57,.095),
                                   (z+.66,.070),(z+2.34,.049),(z+2.47,.075)],26))
        for a in np.linspace(0,math.tau,4,endpoint=False):
            u,v=.30*math.cos(a),.30*math.sin(a)
            lamp("metal",tube([(x,y,z+2.31),(x+u*.68,y+v*.68,z+2.37),(x+u,y+v,z+2.49)],.024,12),True)
            lamp("light",sphere(x+u,y+v,z+2.56,.116,.116,.121,23,14),True)
