"""The two different guardian-lion forms visible outside the west entrance."""

import math

import numpy as np

from shan_common import LIONS, eased_box, move, sphere, tube


def lion(model,tag,place,is_north):
    refs=("SH-WEST",)
    yaw=-math.pi/2+(.13 if is_north else -.025)
    extra={"landmark_id":tag,"pose_state":"photo_estimated","placement_state":"inferred"}
    bodies=model.group(f"site.guardian.{tag}.body","sculpture",refs,state="photo_estimated",level="site",
                       walk="obstacle",extras={**extra,"weld_voxels":.013})
    detail=model.group(f"site.guardian.{tag}.details","sculpture",refs,state="photo_estimated",level="site",extras=extra)
    stone=model.group(f"site.guardian.{tag}.stone_plinth","foundation",refs,state="photo_estimated",
                      level="site",walk="obstacle",extras=extra)

    def put(group,material,item,smooth=True):
        group(material,move(item,place,yaw),smooth)

    dx=.393 if is_north else .373
    dy=.529 if is_north else .472
    for low,hi,lip in ((0,.074,.037),(.064,.258,.005),(.248,.294,.025),(.286,.327,.036),(.327,.368,.026)):
        put(stone,"stone",eased_box(-dx-lip,-dy-lip,dx+lip,dy+lip,low,hi,
                                     .022 if low>.06 else .027),False)
    for side in (-1,1):
        for turn in (0,1,2):
            xx=dx*(.22+.17*turn)*side
            lines=[(0.,-dy-.012,.145),(xx*.55,-dy-.013,.117+.025*turn),(xx,-dy-.016,.151+.032*turn)]
            put(detail,"relief",tube(lines,.012,10))
    for axis in (-1,1):
        for yy in (-.293,.0,.290):
            curls=[(axis*(dx+.005),yy+.085*math.cos(a),.178+.055*math.sin(a)) for a in np.linspace(0,2*math.pi,24)]
            put(detail,"relief",tube(curls,.010,9))

    z0=.362
    scale=1.0 if is_north else .955
    def position(x,y,z):
        return x*scale,y*scale,z0+z*scale

    def oval(x,y,z,rx,ry,rz):
        a,b,c=position(x,y,z)
        put(bodies,"sculpt",sphere(a,b,c,rx*scale,ry*scale,rz*scale,29,13))

    def curve(group,material,coords,radius,sides=11):
        put(group,material,tube([position(x,y,z) for x,y,z in coords],radius*scale,sides))

    oval(0.,.130,.347,.215,.264,.309)
    oval(0.,-.021,.552,.223,.245,.331)
    oval(0.,-.040,.760,.249,.220,.248)
    oval(0.,-.136,.967,.248,.179,.225)
    oval(0.,-.031,1.062,.171,.139,.157)
    oval(0.,.118,.219,.253,.239,.167)
    for side in (-1,1):
        paw_high=(side==1 if is_north else side==-1)
        forward=-.328-(.035 if paw_high else .010)
        leg=.264+(.047 if paw_high else 0.)
        oval(side*.155,.193,.247,.138,.166,.161)
        oval(side*.170,.113,.086,.135,.143,.100)
        oval(side*.145,-.157,.609,.111,.146,.274)
        oval(side*.167,-.240,leg,.096,.108,.238)
        paw_h=.186 if paw_high else .073
        oval(side*.167,forward,paw_h,.114,.128,.081)
        if not paw_high:
            oval(side*.167,forward,.026,.110,.117,.035)
        oval(side*.179,-.046,1.076,.078,.082,.103)
        oval(side*.113,-.286,.956,.101,.071,.071)
        for k in range(4):
            x=side*.168-.065+k*.043
            oval(x,forward-.087,paw_h+.005,.033,.056,.041)
        for k in range(3):
            x=side*.166-.047+k*.047
            curve(detail,"relief",[(x,forward-.121,paw_h+.027),(x,forward-.084,paw_h+.044)],.007,8)
        ring=[]
        for a in np.linspace(0,math.tau,30):
            ring.append((side*.120+.055*math.cos(a),-.299-.009*math.cos(a),1.022+.034*math.sin(a)))
        curve(detail,"sculpt",ring,.016)
        a,b,c=position(side*.120,-.313,1.021)
        put(detail,"sculpt",sphere(a,b,c,.032*scale,.022*scale,.023*scale,20,11))
        a,b,c=position(side*.121,-.332,1.020)
        put(detail,"relief",sphere(a,b,c,.013*scale,.009*scale,.014*scale,17,10))
        curve(detail,"relief",[(side*.192,-.228,1.052),(side*.160,-.287,1.066),
                               (side*.110,-.322,1.076),(side*.064,-.315,1.049)],.021)
        for index,(yy,zz) in enumerate(((-.175,.827),(-.131,.777),(-.062,.746),(.028,.727),(.094,.798),
                                      (-.141,.895),(-.049,.883),(.024,.865),(.113,.892),(.142,.966),(.043,.950))):
            coords=[]
            for t in np.linspace(0,2.52*math.pi,37):
                r=.058*(1.-t/(2.85*math.pi))
                coords.append((side*(.213+.037*math.sin(t*.24)+.007*math.cos(t)),
                               yy+r*math.cos(t),zz+r*math.sin(t)))
            curve(detail,"sculpt" if index%2 else "relief",coords,.015+(index%3)*.002)
        ribs=[(side*.22,-.153,.829),(side*.167,-.214,.755),(side*.137,-.246,.705),(side*.095,-.244,.629)]
        curve(detail,"relief",ribs,.021,12)
        curve(detail,"sculpt",[(side*x,yy-.04,zz-.045) for x,yy,zz in ((.23,-.123,.818),(.17,-.194,.719),
                                (.12,-.195,.631),(.074,-.196,.574))],.018,10)
        for j in range(4):
            curve(detail,"sculpt",[(side*(.18-j*.028),-.201-j*.009,.773-j*.013),
                 (side*(.101-j*.017),-.247-j*.012,.646-j*.032),
                 (side*(.065-j*.009),-.261-j*.008,.578-j*.029)],.011,9)
    for x,yy,h in ((-.147,-.206,1.141),(-.078,-.223,1.165),(0.,-.227,1.188),
                   (.076,-.224,1.169),(.151,-.186,1.144),(-.075,-.105,1.190),(.084,-.109,1.195)):
        crown=[]
        for t in np.linspace(.04,2.45*math.pi,38):
            r=.051*(1.-t/(2.82*math.pi))
            crown.append((x+r*math.cos(t),yy-.025*math.sin(t)+.027*r*math.cos(t),h+r*.63*math.sin(t)))
        curve(detail,"sculpt",crown,.017,11)
    oval(0.,-.336,.973,.067,.065,.052)
    for side in (-1,1):
        a,b,c=position(side*.040,-.382,.963)
        put(detail,"relief",sphere(a,b,c,.019*scale,.012*scale,.014*scale,18,9))
    oval(0.,-.298,.849,.163,.092,.057)
    oval(0.,-.308,.874,.144,.094,.052)
    curve(detail,"shadow",[(-.139,-.323,.90),(-.084,-.369,.885),(.004,-.378,.890),(.079,-.369,.884),(.139,-.322,.902)],
          .013)
    for x in (-.088,-.039,.027,.078):
        curve(detail,"sculpt",[(x,-.373,.908),(x,-.381,.891)],.009,10)
    swing=-1 if is_north else 1
    tail=[(swing*.03,.272,.299),(swing*.16,.288,.342),(swing*.232,.203,.452),
          (swing*.234,.120,.549),(swing*.181,.062,.607),(swing*.143,.107,.577)]
    curve(detail,"sculpt",tail,.033,13)
    ball_x=.164 if is_north else -.167
    ball_y=-.356 if is_north else -.373
    a,b,c=position(ball_x,ball_y,.091)
    put(detail,"sculpt",sphere(a,b,c,.088*scale,.092*scale,.105*scale,26,15))
    for z in (.065,.102,.139):
        band=[(ball_x+.083*math.cos(t),ball_y+.081*math.sin(t),z) for t in np.linspace(.12,1.97*math.pi,37)]
        curve(detail,"relief",band,.0085,9)

    def xy(x,y):
        p=position(x,y,0.)
        return [place[0]+p[0]*math.cos(yaw)-p[1]*math.sin(yaw),
                place[1]+p[0]*math.sin(yaw)+p[1]*math.cos(yaw)]

    same=1 if is_north else -1
    model.guardians.append({"id":tag,"plinth_top_m":place[2]+.368,
        "contacts_local":[{"id":"resting_forepaw","xy_m":xy(-same*.167,-.338),"object":"body.sculpt"},
                           {"id":"under_tail_haunch","xy_m":xy(same*.17,.113),"object":"body.sculpt"},
                           {"id":"carved_ball_base","xy_m":xy(ball_x,ball_y),"object":"details.sculpt"}],
        "ball_and_paw_xy_m":xy(ball_x,ball_y)})


def sculptures(model):
    lion(model,"south",LIONS[0],False)
    lion(model,"north",LIONS[1],True)
