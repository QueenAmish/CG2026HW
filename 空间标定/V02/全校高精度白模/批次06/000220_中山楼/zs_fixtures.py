"""Editable components for functional rooms and the documented student service centre."""

from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Polygon

from zs_common import add_box, ellipse, loft, prism, sphere, tube, turned


def B(put,material,x0,y0,x1,y1,z0,z1,r=.020):
    add_box(put,material,x0,y0,x1,y1,z0,z1,r)


def office_chair(put, visitor=False):
    put("seat_pad",loft([ellipse(0.,0.,.426,.249,.231,22),ellipse(0.,.008,.477,.256,.240,22),
                         ellipse(0.,.008,.511,.229,.223,22)]))
    back=[ellipse(0.,.173,.514,.178,.043,22),ellipse(0.,.197,.607,.239,.053,22),
          ellipse(0.,.234,.853,.250,.059,22),ellipse(0.,.24,.969,.191,.044,22)]
    put("seat_shell",loft(back))
    put("seat_pad",loft([ellipse(0.,.160,.616,.217,.034,22),
                        ellipse(0.,.193,.85,.222,.035,22),ellipse(0.,.208,.931,.165,.027,22)]))
    if visitor:
        for x in (-.203,.203):
            put("metal",tube([(x,-.203,.403),(x,-.222,.043),(x,-.208,.021),(x,.216,.019),(x,.232,.055),(x,.205,.430)],.018,10))
    else:
        put("seat_metal",turned(0,0,((.105,.061),(.315,.044),(.441,.048)),20))
        for a in np.linspace(.314,math.tau+.314,6)[:-1]:
            c,s=math.cos(a),math.sin(a)
            put("metal",tube([(0.,0.,.147),(.19*c,.19*s,.097),(.294*c,.294*s,.063)],.024,9))
            put("seat_metal",sphere(.301*c,.301*s,.038,.039,.034,.036,12,8))
        for x in (-.258,.258):
            put("seat_metal",tube([(x,.054,.455),(x,.107,.651),(x,-.110,.655)],.022,9))
            B(put,"seat_pad",x-.032,-.155,x+.032,.121,.638,.678,.019)


def monitor(put,x,y,datum,w=.48):
    B(put,"metal",x-.13,y-.086,x+.13,y+.111,datum+.009,datum+.027)
    B(put,"metal",x-.028,y+.022,x+.028,y+.081,datum+.022,datum+.192)
    B(put,"equipment",x-w/2.,y-.016,x+w/2.,y+.037,datum+.119,datum+.414,.013)
    B(put,"glass",x-w/2.+.015,y-.022,x+w/2.-.015,y-.014,datum+.139,datum+.387,.009)
    B(put,"metal",x-.164,y-.279,x+.157,y-.170,datum+.002,datum+.027,.010)
    for j in range(4):
        for i in range(11):
            B(put,"trim",x-.147+i*.027,y-.266+j*.021,x-.128+i*.027,y-.250+j*.021,datum+.026,datum+.032,.003)
    put("trim",sphere(x+.225,y-.218,datum+.023,.037,.055,.022,14,8))


def workstation(put, kind="office", width=1.67):
    a=width*.5
    B(put,"desk",-a,-.388,a,.388,.726,.791,.027)
    for x in (-a+.09,a-.09):
        for y in (-.282,.282):
            B(put,"metal",x-.024,y-.027,x+.024,y+.027,.021,.734,.009)
            B(put,"seat_metal",x-.040,y-.043,x+.040,y+.043,.002,.029,.006)
        B(put,"trim",x-.030,-.279,x+.029,.286,.675,.717,.008)
    B(put,"lining",-a+.035,.273,a-.035,.343,.437,.724,.015)
    B(put,"wall",a-.45,-.338,a-.073,.329,.056,.723)
    for z in (.244,.392,.584):
        B(put,"fine",a-.442,-.365,a-.088,-.322,z-.075,z+.043,.010)
        put("metal",tube([(a-.329,-.380,z),(a-.187,-.380,z)],.011,8))
    monitor(put,-.21,.125,.792,.515)
    if kind in {"media","research"}:
        monitor(put,.40,.129,.792,.465)
        B(put,"equipment",.274,.241,.565,.337,.796,.874,.014)
    else:
        B(put,"fine",.315,-.028,.576,.174,.792,.812,.008)
        B(put,"metal",.341,.157,.554,.177,.803,.820,.004)
        put("porcelain",turned(.577,.218,((.791,.043),(.878,.042),(.899,.046)),20))
    B(put,"seat_metal",-a+.025,.259,-a+.262,.341,.794,.818,.008)


def storage(put,width=1.33,height=1.92,open_file=False):
    a=width*.5
    B(put,"lining",-a,-.227,a,.236,.032,.099,.015)
    for x in (-a+.029,a-.029):
        B(put,"desk",x-.028,-.239,x+.028,.248,.079,height,.013)
    B(put,"lining",-a,.183,a,.248,.092,height,.010)
    dividers=np.linspace(.12,height-.02,5)
    for z in dividers:
        B(put,"lining",-a,-.237,a,.246,float(z)-.018,float(z)+.020,.011)
    for j in range(4):
        lo,hi=dividers[j]+.026,dividers[j+1]-.025
        if open_file and j:
            for k in range(int((width-.16)/.080)):
                x=-a+.080+k*.08
                top=lo+(.228,.277,.253,.302)[(k+2*j)%4]
                B(put,("seat_pad","seat_shell","fine")[k%3],x,-.164,x+.060,.113,lo,min(top,hi),.009)
                B(put,"ceiling",x+.010,-.174,x+.046,-.162,lo+.116,min(top-.026,hi-.01),.003)
        else:
            B(put,"fine",-a+.049,-.276,a-.051,-.223,lo,hi,.013)
            for x in (-.25,.05):
                B(put,"metal",x,-.292,x+.15,-.267,(lo+hi)/2.-.013,(lo+hi)/2.+.014,.009)


def service_terminal(put, print_unit=False):
    w=.343 if print_unit else .286
    B(put,"stone",-w-.035,-.276,w+.034,.245,.020,.103,.031)
    body=[ellipse(0,.037,z,w*1.27,r,24) for z,r in ((.08,.253),(.152,.254),(1.06,.266),(1.453,.243),(1.586,.207))]
    if print_unit:
        B(put,"trim",-w,-.25,w,.225,.10,1.288,.062)
        B(put,"equipment",-w+.078,-.273,w-.078,-.240,.575,1.177,.021)
        for z in (.658,.843,1.05):
            B(put,"shadow",-w+.124,-.284,w-.132,-.266,z-.015,z+.020,.006)
            B(put,"glass",-w+.14,-.278,w-.159,-.268,z+.036,z+.081,.005)
        B(put,"fine",-w+.030,-.229,w-.030,.184,1.212,1.423,.037)
    else:
        put("trim",loft(body))
    B(put,"metal",-.236,-.229,.237,-.183,1.118,1.500,.026)
    B(put,"glass",-.218,-.238,.219,-.224,1.140,1.472,.020)
    B(put,"desk",-.272,-.329,.274,-.188,1.022,1.091,.021)
    B(put,"shadow",-.12,-.340,.119,-.321,1.045,1.061,.006)
    B(put,"ceiling",-.174,-.32,.178,-.210,1.089,1.104,.013)
    for i in range(5):
        B(put,"metal",w-.028,-.141+i*.043,w+.005,-.116+i*.043,.267,.56,.003)


def service_pod(put, wide=False):
    rx=1.12 if wide else .66
    ry=.598 if wide else .588
    # Each ring gives the two moulded wall skins and the rounded wool-like edge.
    frames=[]
    for t in np.linspace(.231,math.pi-.231,39):
        s,c=math.sin(t),math.cos(t)
        h=1.21+.53*s
        section=((.021,.052),(.058,.108),(.073,.392),(.073,h-.101),(.042,h-.015),(-.008,h),
                 (-.070,h-.045),(-.088,h-.126),(-.071,.154),(-.061,.071))
        frames.append([(c*(rx+d),.15+s*(ry+d),z) for d,z in section])
    put("seat_shell",loft(frames))
    B(put,"metal",-rx+.133,-.331,rx-.137,.481,.032,.103,.045)
    put("upholstery",loft([ellipse(0.,.007,.18,rx-.118,.465,28),ellipse(0.,.01,.38,rx-.107,.454,28),
                           ellipse(0.,.008,.445,rx-.121,.431,28)]))
    cushions=2 if wide else 1
    step=(2.*rx-.275)/cushions
    for i in range(cushions):
        x=-rx+.135+step*(i+.5)
        B(put,"seat_pad",x-step*.45,-.424,x+step*.45,.264,.448,.518,.061)
        B(put,"lining",x-step*.449,.230,x+step*.449,.410,.498,1.035 if wide else .973,.076)
        B(put,"seat_pad",x-step*.429,.267,x+step*.429,.512,1.000 if wide else .938,1.079 if wide else 1.018,.04)
    for x in (-rx+.16,rx-.16):
        B(put,"porcelain",x-.072,-.306,x+.072,.394,.490,.695,.045)


def arc_desk(put):
    # Standing on the concave side of the curved counter leaves space for staff and terminals.
    def section(outer,inner):
        ts=np.linspace(-.622,.622,56)
        return Polygon([(outer*math.sin(t),3.70-outer*math.cos(t)) for t in ts]+
                       [(inner*math.sin(t),3.70-inner*math.cos(t)) for t in ts[::-1]])
    put("stone",prism(section(3.78,3.16),.022,.099))
    put("wall",prism(section(3.83,3.463),.09,1.055))
    put("trim",prism(section(3.906,3.409),1.043,1.11))
    put("desk",prism(section(3.509,3.085),.767,.821))
    put("shadow",prism(section(3.835,3.802),.824,.852))
    for t in np.linspace(-.584,.584,11):
        x=3.845*math.sin(t);y=3.7-3.845*math.cos(t)
        put("trim",tube([(x,y,.125),(x,y,.822)],.009,8))
    for x in (-1.37,0,1.37):
        y=.35 if not x else .52
        monitor(put,x,y,.822,.482)
        B(put,"stone",x+.24,y-.17,x+.50,y+.017,.822,.845,.007)


def display_board(put,w=3.00):
    B(put,"stone",-w/2.-.242,-.083,w/2.+.243,.193,.009,.104,.037)
    for x in (-w/2.-.086,w/2.+.086):
        B(put,"lining",x-.063,-.017,x+.066,.147,.088,2.63,.019)
    B(put,"desk",-w/2.-.145,.055,w/2.+.147,.150,.08,2.641,.019)
    B(put,"wall",-w/2.-.141,-.021,w/2.+.141,.15,.654,2.606,.047)
    B(put,"equipment",-w/2.,-.091,w/2.,.064,.851,2.379,.027)
    B(put,"glass",-w/2.+.034,-.111,w/2.-.034,-.088,.890,2.328,.014)
    B(put,"trim",-w/2.+.19,-.127,w/2.-.19,-.108,2.125,2.220,.011)
    for j in range(3):
        for i in range(5):
            x=-w*.408+i*w*.161
            z=1.068+j*.288
            B(put,("screen","trim")[(j+i)%2],x,-.126,x+w*.133,-.110,z,z+.203,.010)
    B(put,"metal",-w*.06,-.137,w*.06,-.103,.866,.904,.009)


def conference(put,length=4.6,w=1.47):
    l=length*.5
    B(put,"desk",-l,-w*.50,l,w*.5,.732,.806,.075)
    for c in (-l*.72,l*.72):
        B(put,"metal",c-.32,-w*.34,c+.32,w*.34,.012,.088,.036)
        B(put,"lining",c-.218,-w*.282,c+.218,w*.282,.075,.735,.034)
    B(put,"stone",-l*.83,-.085,l*.83,.086,.805,.828,.024)
    for x in np.linspace(-l*.72,l*.72,max(3,int(length/1.28))):
        for side in (-1,1):
            y=side*.272
            B(put,"fine",x-.149,y-.091,x+.154,y+.084,.806,.826,.009)
            B(put,"equipment",x+.169,y-.043,x+.278,y+.045,.808,.845,.011)
            put("metal",tube([(x+.221,y,.845),(x+.219,y,1.018),(x+.173,y+side*.052,1.1),
                             (x+.114,y+side*.081,1.124)],.013,8))


def lavatory(put, stall=False):
    if stall:
        B(put,"porcelain",-.219,.206,.219,.373,.201,.784,.072)
        stations=[]
        for z,rx,ry in ((.04,.152,.178),(.22,.179,.233),(.375,.232,.297),(.414,.235,.296)):
            stations.append(ellipse(0,-.015,z,rx,ry,24))
        put("porcelain",loft(stations[:-1]))
        sections=[]
        for a in np.linspace(0,math.tau,37):
            c,s=math.cos(a),math.sin(a)
            sections.append([(rrx*c,-.015+rry*s,z) for rrx,rry,z in ((.228,.298,.370),(.235,.298,.407),(.207,.269,.430),
                            (.158,.217,.410),(.167,.219,.384),(.187,.232,.361))])
        put("fine",loft(sections))
        put("metal",turned(0,.286,((.785,.031),(.800,.028)),12))
        B(put,"metal",-.389,-.285,-.315,-.067,.499,.573,.013)
    else:
        B(put,"stone",-.384,-.310,.384,.291,.782,.861,.037)
        for x in (-.321,.321):
            B(put,"trim",x-.042,-.249,x+.044,.267,.081,.791,.025)
        sections=[]
        for a in np.linspace(0,math.tau,37):
            c,s=math.cos(a),math.sin(a)
            sections.append([(rx*c,ry*s,z) for rx,ry,z in ((.262,.203,.863),(.244,.173,.884),(.196,.142,.866),
                              (.154,.107,.808),(.040,.028,.753),(.024,.023,.757),(.237,.179,.821))])
        put("porcelain",loft(sections))
        put("metal",tube([(0,.209,.854),(0,.209,1.01),(0,.189,1.073),(0.,.079,1.065)],.019,12))
        B(put,"porcelain",.229,.123,.309,.218,.861,.994,.014)
        B(put,"glass",-.299,.285,.301,.304,1.021,1.894,.016)


def activity(put,bike=False):
    if bike:
        for y in (-.634,.568):
            put("metal",tube([(-.327,y,.086),(.328,y,.086)],.044,16))
            for x in (-.286,.285):
                B(put,"equipment",x-.048,y-.052,x+.048,y+.051,.004,.055,.011)
        put("metal",tube([(0.,-.575,.106),(0.,-.197,.473),(0.,.29,.386),(0.,.55,.112)],.048,20))
        put("equipment",sphere(0.,.105,.321,.211,.295,.236,30,18))
        put("metal",tube([(0.,-.193,.402),(0.,-.391,1.056)],.035,12))
        B(put,"seat_pad",-.148,-.56,.148,-.238,1.034,1.115,.060)
        put("metal",tube([(0.,.294,.421),(0.,.559,1.191),(-.23,.628,1.235),(-.305,.71,1.30)],.027,12))
        put("metal",tube([(0.,.559,1.191),(.231,.628,1.235),(.303,.709,1.299)],.027,12))
        B(put,"screen",-.117,.54,.117,.685,1.203,1.285,.020)
        for side in (-1.,1.):
            B(put,"equipment",side*.19-.093,.032,side*.19+.091,.245,.240+side*.13,.285+side*.13,.017)
    else:
        B(put,"equipment",-.39,-1.085,.39,1.047,.024,.215,.056)
        B(put,"shadow",-.309,-.949,.309,.614,.190,.235,.049)
        for x in (-.335,.335):
            put("metal",tube([(x,.624,.154),(x,.810,.784),(x,.943,1.029),(x,.638,1.085)],.032,13))
        B(put,"lining",-.357,.710,.357,1.001,1.007,1.192,.033)
        B(put,"glass",-.239,.736,.238,.904,1.169,1.208,.019)


def seats(hall):
    for tag,is_visitor in (("swivel",False),("visitor",True)):
        out=[]
        office_chair(lambda m,g:out.append((m,g)),is_visitor)
        hall.instances_group(tag,out)


def dressed_sofa(put,w=2.23):
    a=w/2.
    for x in (-a+.14,a-.14):
        for y in (-.29,.297):
            put("metal",turned(x,y,((.005,.044),(.125,.035)),14))
    B(put,"upholstery",-a,-.398,a,.396,.105,.459,.074)
    for x in (-a+.076,a-.075):
        B(put,"lining",x-.079,-.378,x+.079,.403,.290,.697,.069)
    for x in (-a*.444,a*.444):
        B(put,"seat_pad",x-a*.401,-.361,x+a*.397,.243,.443,.526,.055)
        B(put,"upholstery",x-a*.412,.218,x+a*.409,.420,.427,1.006,.076)
    B(put,"lining",-a+.138,.353,a-.136,.462,.295,.954,.057)


def low_table(put,long=False):
    d=.74 if long else .50
    put("desk",loft([ellipse(0,0,.431,d,.334,26),ellipse(0,0,.486,d,.334,26)]))
    for x in (-d*.76,d*.76):
        for y in (-.17,.17):
            put("metal",tube([(x*1.03,y,.016),(x,y,.441)],.019,10))
    for j in range(3):
        B(put,"fine",-.30+j*.127,-.155+j*.085,-.082+j*.127,-.043+j*.083,.489,.501+j*.009,.008)


def dressed_lamp(put):
    top=.07
    B(put,"stone",-1.11,-.073,1.11,.073,0.,top,.016)
    B(put,"lamp",-1.03,-.054,1.03,.055,-.013,.020,.014)
    for x in (-.81,.81):
        put("metal",tube([(x,0.,top),(x,0.,.198)],.009,8))
