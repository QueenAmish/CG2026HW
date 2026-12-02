"""586 office suites and likeness-based lobby/meeting room fit-out."""
import math
from hashlib import sha256
import numpy as np
from shapely.geometry import Point,box

from furniture_common import cabinet,monitor,shelf_wall,table
from kit import cube,eased,ellipse,loft,oval,prism,revolve,rod,shift


def seat(add,x,y,z,angle=0.0,chair_kind="office"):
    modules=[
        ("fabric",eased(-.254,-.222,.254,.235,.434,.511,.034),False),
        ("fabric",loft([ellipse(0,.162,h,r,w,25) for h,r,w in (
            (.485,.17,.042),(.555,.185,.074),(.784,.215,.070),(.893,.211,.059),
            (.946,.183,.037),(.976,.152,.025))]),True),
        ("metal",rod([(0,.019,.255),(0,.029,.444),(0,.165,.716)],.027,14),True),
    ]
    for s in (-1,1):
        p=[(s*.193,.045,.476),(s*.278,.101,.523),(s*.283,.092,.619)]
        modules.extend((("metal",rod(p,.017,12),True),
                        ("joinery",eased(s*.278-.022,-.122,s*.278+.029,.167,.612,.653,.009),False)))
    if chair_kind=="executive":
        modules.append(("fabric",eased(-.174,.168,.173,.216,.950,1.083,.034),False))
    for a in (0.,math.tau/5,math.tau*2/5,math.tau*3/5,math.tau*4/5):
        px,py=.277*math.cos(a),.277*math.sin(a)
        p=[(0,0,.205),(px*.744,py*.744,.102),(px,py,.083)]
        modules.append(("metal",rod(p,.024,13),True))
        modules.append(("joinery",rod([(px-.029,py,.043),(px+.029,py,.043)],.045,14),True))
    for mat,item,smooth in modules:
        add(mat,shift(item,x,y,z,angle),smooth)


def sofa(add,x,y,z,width=1.72,angle=0.0):
    m=[
      ("metal",eased(-width*.47,-.362,width*.47,.348,.089,.437,.034)),
      ("fabric",eased(-width*.43,-.340,width*.43,.309,.415,.521,.058)),
      ("fabric",eased(-width*.44,.218,width*.44,.386,.511,.904,.066)),
    ]
    for k in (-1,1):
        u=k*width*.482
        m.append(("fabric",eased(u-.065,-.382,u+.065,.356,.267,.631,.063)))
        for v in (-.273,.245):
            m.append(("metal",revolve(u*.78,v,[(0,.037),(.119,.035)],14)))
    for f,obj in m:
        add(f,shift(obj,x,y,z,angle))


def sideboard(add,x,y,z,w=1.31):
    cabinet(add,x,y,z,w,.461,1.02)
    for i in range(5):
        h=z+.88+i*.022
        add("metal",cube(x-w*.36,y-.251,x+w*.36,y-.24,h-.004,h+.004))


def workstation(add,x,y,z,length=1.68,face=1,wide=False):
    table(add,x,y,z,length,.711,.779,"wood_light",False)
    cabinet(add,x-length*.325,y+.047,z,.431,.493,.69,"drawers")
    monitor(add,x+.18,y+.036,z+.779,face)
    add("paper",eased(x-.242,y-.221,x+.065,y+.111,z+.780,z+.793,.006))
    seat(add,x+.014,y-face*.784,z,math.pi if face<0 else 0.,"executive" if wide else "office")
    if wide:
        table(add,x+length*.30,y-.602*face,z,.622,1.214,.758,"wood_light",False)
        add("joinery",eased(x+length*.3-.111,y-.78*face-.035,x+length*.3+.116,y-.78*face+.038,
                           z+.759,z+.776,.005))


def printer(add,x,y,z):
    bx=.39
    add("plaster",eased(x-bx,y-.304,x+bx,y+.311,z+.013,z+1.118,.033))
    add("joinery",eased(x-bx+.055,y-.310,x+bx-.027,y+.302,z+1.118,z+1.258,.029))
    add("stone_light",eased(x-bx+.041,y-.305,x+bx-.02,y+.305,z+1.251,z+1.31,.016))
    for i in range(4):
        a=z+.136+i*.141
        add("reveal",eased(x-bx+.035,y-.327,x+bx-.031,y-.304,a,a+.116,.009))
        add("metal",rod([(x-.077,y-.334,a+.073),(x+.081,y-.335,a+.074)],.011,12),True)
    add("joinery",eased(x-.318,y-.342,x+.114,y-.309,z+.872,z+1.041,.014))
    add("screen",eased(x-.263,y-.339,x+.041,y-.328,z+.906,z+.992,.008))
    add("paper",eased(x-.172,y-.041,x+.094,y+.176,z+1.309,z+1.333,.004))


def basin(add,x,y,z):
    cabinet(add,x,y,z,1.14,.502,.835)
    add("stone_light",loft([ellipse(x,y,v,r,s,26) for v,r,s in
                            ((z+.825,.191,.145),(z+.857,.211,.166),(z+.900,.201,.147),(z+.915,.175,.127),
                             (z+.903,.157,.106),(z+.856,.137,.078))]),True)
    add("metal",rod([(x+.073,y+.149,z+.849),(x+.073,y+.149,z+1.075),
                     (x+.071,y+.090,z+1.120),(x+.067,y+.043,z+1.084)],.015,14),True)


def fit_room(add,s,z):
    a,b,c,d=s.bounds
    x,y=(a+c)*.5,(b+d)*.5
    kind=s.use
    front=s.doors[0][0]
    face=1 if front=="S" else -1
    far=d-.73 if face>0 else b+.73
    span=c-a
    if kind in {"office","admin","service","security"}:
        width=min(2.38,span-.25)
        if kind=="service":
            far=y+.94*face
        workstation(add,x,far,z,width,face,kind=="admin" and span>3.35)
        if kind in {"admin","security","office"} and span>3.35:
            seat(add,x+.77,y+.15*face,z,0. if face<0 else math.pi)
        if d-b>5.2:
            w=min(1.22,span-.22)
            u=min(x,a+.79)
            sideboard(add,u,b+.38 if face<0 else d-.38,z,w)
            if kind=="service":
                table(add,x,y-1.37*face,z,min(1.5,span-.21),.55,.81,"stone_light")
                add("paper",eased(x-.12,y-1.37*face-.11,x+.13,y-1.37*face+.101,z+.811,z+.824,.004))
        if kind=="admin" and span>3.9:
            printer(add,c-.55,far-.81*face,z)
    elif kind in {"records","work"}:
        if span>3.6:
            shelf_wall(add,a+.14,min(c-.16,a+4.16),far,z,-face,s.id)
        else:
            sideboard(add,x,far,z,min(span-.28,1.52))
        if kind=="work":
            printer(add,c-.58,y+.29*face,z)
            table(add,x,y-.45*face,z,min(1.58,span-.22),.625,.799)
        else:
            cabinet(add,c-.67,y+.3*face,z,1.05,.57,1.53)
    elif kind=="meeting":
        w=min(2.63,span-.79)
        table(add,x,y+.48*face,z,w,.98,.777)
        for u in np.linspace(x-w*.27,x+w*.27,3 if w>2.2 else 2):
            for side in (-1,1):
                seat(add,u,y+(side*.79+.48*face),z,math.pi if side>0 else 0.0)
        sideboard(add,x,far,z,min(1.66,span-.22))
    elif kind=="lounge":
        sofa(add,x,far+.08*face,z,min(1.87,span-.34),0. if face>0 else math.pi)
        table(add,x,y+.89*face,z,1.10,.568,.49)
        sofa(add,x,y-.26*face,z,1.53,math.pi if face>0 else 0.)
        sideboard(add,a+.62,far-.63*face,z,1.0)
    elif kind=="restroom":
        v=d-1.30 if face>0 else b+1.36
        for j,u in enumerate(np.linspace(a+.66,c-.67,max(2,round(span/1.2)))):
            add("stone_light",loft([ellipse(u,v,z+h,r,rr,24) for h,r,rr in (
                (.012,.105,.147),(.108,.136,.177),(.379,.194,.243),(.433,.183,.21))]),True)
            add("stone_light",eased(u-.170,v+.20,u+.17,v+.38,z+.341,z+.77,.028))
            if j:
                add("painted",eased(u-.67,v-.61,u-.615,v+.66,z+.07,z+1.96,.009))
        basin(add,c-.69,y-.71*face,z)
    else:
        raise ValueError(kind)


def conference214(add,s,z):
    a,b,c,d=s.bounds
    x=(a+c)*.5
    lo=b+1.42
    hi=d-2.23
    W=1.08
    def desk(d0,d1,center):
        add("wood",eased(center-.41,d0,center+.41,d1,z+.735,z+.815,.017))
        add("wood_light",eased(center-.392,d0+.021,center+.392,d1-.034,z+.815,z+.852,.009))
        for y in (d0+.077,d1-.074):
            add("wood",eased(center-.349,y-.037,center+.345,y+.042,z+.047,z+.735,.013))
        add("wood",eased(center-.371,d0+.054,center-.304,d1-.061,z+.11,z+.734,.008))
        for i,y in enumerate(np.linspace(d0+.44,d1-.41,5)):
            for n in range(3):
                add("paper",eased(center-.14+.093*n,y-.15,center-.062+.093*n,y+.150,z+.852,z+.861+n*.002,.005))
            pen=rod([(center+.093,y-.06,z+.870),(center+.093,y+.068,z+.879)],.010,9)
            add("joinery",pen,True)
            if i%3==1:
                add("glazing",revolve(center+.13,y-.179,[(z+.852,.034),(z+.983,.035),(z+.995,.030)],16),True)
    for k in (-1,1):
        desk(lo+.34,hi,x+k*W)
        for v in np.linspace(lo+.71,hi-.27,6):
            seat(add,x+k*1.792,v,z,-k*math.pi*.5)
    add("wood",eased(x-1.495,lo-.398,x+1.494,lo+.348,z+.732,z+.825,.043))
    add("wood_light",eased(x-1.479,lo-.382,x+1.479,lo+.331,z+.825,z+.850,.026))
    add("wood",eased(x-1.36,lo+.266,x+1.36,lo+.348,z+.051,z+.744,.013))
    for d0 in (-.797,0,.797):
        seat(add,x+d0,lo-1.006,z,math.pi,"executive")
    add("bronze",revolve(x,lo+1.38,[(z,.13),(z+.117,.134),(z+.42,.181),(z+.445,.176)],30),True)
    # Movable screen and an actual equipment standard with wheels.
    X=x+1.32
    y=hi+.71
    for side in (-1,1):
        add("metal",rod([(X+side*.503,y,z+.067),(X+side*.37,y,z+1.41)],.026,13),True)
        add("metal",rod([(X+side*.51,y-.35,z+.083),(X+side*.51,y+.237,z+.083)],.022,13),True)
        for v in (y-.281,y+.211):
            add("joinery",rod([(X+side*.507-.025,v,z+.044),(X+side*.507+.026,v,z+.044)],.043,16),True)
    add("equipment",eased(X-1.03,y-.061,X+1.03,y+.054,z+.91,z+2.125,.017))
    add("screen",eased(X-.986,y-.066,X+.987,y-.057,z+.960,z+2.078,.014))
    for q in (x-1.745,x+1.71):
        add("stone_light",eased(q-.245,b+.074,q+.244,b+.333,z+.005,z+1.969,.019))
        for j in range(6):
            v=z+1.402+j*.063
            add("reveal",cube(q-.21,b+.333,q+.21,b+.349,v-.011,v+.006))
    # Trophy frames on one side with a solid brochure rack underneath.
    for ix in range(3):
        q=x-1.73+ix*.77
        add("wood",eased(q-.29,b+.061,q+.29,b+.095,z+1.787,z+2.12,.012))
        add("paper",eased(q-.258,b+.092,q+.258,b+.102,z+1.814,z+2.091,.004))
    for v in (lo+.31,lo+1.27,lo+2.21):
        u=c-.089
        add("reveal",eased(u-.038,v-.354,u+.010,v+.354,z+.982,z+2.271,.014))
        add("paper",eased(u-.047,v-.316,u-.035,v+.319,z+1.023,z+2.225,.004))
        add("wood_light",eased(u-.056,v-.245,u-.043,v+.244,z+2.01,z+2.115,.006))
        for j in range(7):
            add("stone",cube(u-.056,v-.239,u-.050,v+.217,z+1.17+j*.083,z+1.183+j*.083))
    add("metal",rod([(a+.256,hi-.27,z+.068),(a+.274,hi-.11,z+1.31)],.021,10),True)
    add("metal",rod([(a+.658,hi-.27,z+.068),(a+.651,hi-.11,z+1.31)],.021,10),True)
    for j,h in enumerate((.243,.56,.89)):
        add("wood",eased(a+.256,hi-.38,a+.66,hi-.101,z+h,z+h+.063,.012))
        for k in range(2):
            u=a+.30+k*.175
            add("paper",eased(u,hi-.371,u+.144,hi-.291,z+h+.054,z+h+.29,.004))


def lobby(add,z):
    # The video fixes a long modelled history wall and translucent offices. Easy to rearrange when surveyed.
    for j in range(6):
        x=2.39+.268*j
        y=-7.5
        add("wood",eased(x-.104,y-.346,x+.105,y+.348,z+.13,z+2.49,.008))
    for j in range(12):
        row,n=divmod(j,6)
        x=-4.43+.19*(j%3)
        y=-10.24+.79*n
        top=z+.88+.65*row
        add("wood",eased(x-.048,y-.305,x+.058,y+.305,top,top+.465,.012))
        add("paper",eased(x+.058,y-.268,x+.076,y+.271,top+.048,top+.422,.006))
        add("reveal",eased(x+.075,y-.195,x+.093,y+.149,top+.114,top+.335,.008))
    for j in range(3):
        y=-9.83+1.24*j
        sofa(add,4.09,y,z,1.08,math.pi/2)
    workstation(add,-3.53,-3.34,z,1.9,face=-1)
    stand=eased(3.12,-3.52,3.94,-2.9,z,z+.99,.033)
    add("stone_light",stand)
    add("glazing",eased(3.19,-3.478,3.86,-3.421,z+1.05,z+1.64,.016))
    for y in (-4.8,-9.24):
       add("stone_soft",revolve(-4.18,y,[(z,.253),(z+.09,.267),(z+.52,.306),(z+.56,.286)],26),True)
