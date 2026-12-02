"""Editable 586 façades, cylindrical columns and built-through entry portals."""
import math

import numpy as np
from shapely.geometry import Point,Polygon,box
from shapely.ops import unary_union

from design import A,B,BASE,EVID_ARCH,ROOF,WALL,Z
from kit import Plane,brick_pattern,cube,eased,ell_arch,loft,polygons,prism,revolve,rod,shift

PLANES={
 "east":Plane((0,-B),(1,0),(0,1)),
 "west":Plane((0,B),(1,0),(0,-1)),
 "north":Plane((A,0),(0,1),(-1,0)),
 "south":Plane((-A,0),(0,1),(1,0)),
}
GIANTS=(-13.72,-9.04,-4.28,4.28,9.04,13.72)
# Door location, opening width and two entries: the second is a design candidate.
PORTALS={"east":(0.0,4.81),"west":(-1.7,2.23)}


def make(g,id,label,role,face="east",refs=EVID_ARCH,level="",walk="obstacle",status=None):
    return g.component(id,label,role,level,"Exterior",status or ("photo_estimated" if face=="east" else "inferred"),refs,walk)


def framed_window(add,plane,mid,width,z0,z1,n=4,vertical=2,depth=.227):
    a,b=mid-width/2,mid+width/2
    add("stone_light",plane.block(a-.075,z0-.041,b+.075,z0+.035,-.074,depth+.079))
    for u in (a+.034,b-.035):
        add("joinery",plane.block(u-.028,z0+.007,u+.028,z1-.022,depth-.055,depth+.043))
    for z in (z0+.041,z1-.035):
        add("metal",plane.block(a,z-.032,b,z+.031,depth-.052,depth+.037))
    us=np.linspace(a+.036,b-.036,n+1)
    vs=np.linspace(z0+.057,z1-.043,vertical+1)
    for i,(u,v) in enumerate(zip(us[:-1],us[1:])):
        for j,(za,zb) in enumerate(zip(vs[:-1],vs[1:])):
            mat="glazing" if (i+j*7)%8 else "glass_matte"
            add(mat,plane.block(u+.007,za+.006,v-.007,zb-.008,depth+.030,depth+.048))
    for u in us[1:-1]:
        add("metal",plane.block(u-.017,z0+.041,u+.017,z1-.035,depth-.028,depth+.040))
    for z in vs[1:-1]:
        add("metal",plane.block(a+.028,z-.021,b-.028,z+.022,depth-.030,depth+.033))


def base_scene(g,facade,plane):
    long=facade in {"east","west"}
    span=A if long else B-WALL
    drop=5.30
    close=Z["L2"]-.026
    profile=box(-span,drop,span,close)
    offsets={"east":(-16.89,-13.49,-9.22,-5.53,5.64,9.33,13.61,17.02),
             "west":(-16.67,-11.44,-6.65,2.0,6.45,11.37,16.15),
             "north":(-8.84,-4.47,1.02,6.47,9.23),
             "south":(-8.79,-3.89,1.87,7.29)}
    windows=[]
    for j,at in enumerate(offsets[facade]):
        w=(2.24 if long else 1.97)+(j%4)*.071
        windows.append((at,w,BASE+1.022,BASE+2.718))
    holes=[box(a-w*.5,lo,a+w*.5,top) for a,w,lo,top in windows]
    if facade in PORTALS:
        u,w=PORTALS[facade]
        holes.append(box(u-w/2,BASE-.020,u+w/2,BASE+2.685))
    wall=profile.difference(unary_union(holes))
    add=make(g,f"base-{facade}-bearing",facade+"首层砂岩砖与连续墙基","wall",facade,level="L1")
    add("mortar",plane.extrude(wall,0,WALL))
    brick_pattern(add,plane,wall,BASE-.031,course=.213,length=.352,gap=.011,thickness=.009,mat="brick")
    trim=make(g,f"base-{facade}-windows",facade+"低层真实洞口、窗套与花铁","window",facade,level="L1")
    for j,(u,w,lo,hi) in enumerate(windows):
        framed_window(trim,plane,u,w,lo,hi,3,2,.25)
        if facade=="east":
            for n in range(6):
                q=u-w*.40+.80*w*n/5
                trim("metal",rod([plane.xyz(q,lo+.202,.063),plane.xyz(q,hi-.055,.063)],.013,9),True)
            for n in range(3):
                q=u-w*.30+.30*w*n
                corners=[(q-.050,lo+.280),(q-.050,lo+.895),(q+.15,lo+.895),
                         (q+.15,lo+1.365),(q+.016,lo+1.365),(q+.016,lo+1.055)]
                trim("metal",rod([plane.xyz(x,z,.060) for x,z in corners],.012,9),True)
    add("stone_soft",plane.block(-span,close-.097,span,close+.09,-.046,.072))
    if facade in PORTALS:
        portal(g,facade,plane,*PORTALS[facade])


def portal(g,facade,p,center,width):
    east=facade=="east"
    add=make(g,f"{facade}-portal-frames",facade+"主口连接的金属框、压边与开扇","door",facade,level="L1")
    z=BASE
    h=2.65
    d=.193
    a,b=center-width*.5,center+width*.5
    for x in (a+.031,b-.032):
        add("metal",p.block(x-.039,z-.003,x+.038,z+h-.012,d-.053,d+.057))
    add("metal",p.block(a,z+h-.083,b,z+h-.018,d-.052,d+.079))
    add("glazing",p.block(a+.032,z+2.23,b-.038,z+h-.081,d+.019,d+.045))
    add("metal",p.block(a,z+2.184,b,z+2.232,d-.056,d+.049))
    if east:
        for x in np.linspace(a+.027,b-.026,5)[1:-1]:
            add("metal",p.block(x-.016,z+2.213,x+.018,z+h-.019,d-.041,d+.051))
        for side in (-1,1):
            x=center+side*(width*.50-.594)
            framed_window(add,p,x,1.018,z+.045,z+2.196,2,1,.221)
    for side in (-1,1):
        hinge=center+side*(1.17 if east else .997)
        precise=1.13 if east else .976
        x,y,_=p.xyz(hinge,z,.172)
        theta=(math.pi/2 if east else -math.pi/2)+side*.056
        def wing(material,x0,y0,x1,y1,h0,h1):
            add(material,shift(eased(x0,y0,x1,y1,h0,h1,.010),x,y,z,theta))
        for pos in (.026,precise-.026):
            wing("metal",pos-.028,-.039,pos+.028,.038,.029,2.176)
        for hh in (.067,2.146):
            wing("metal",.043,-.039,precise-.043,.039,hh-.037,hh+.036)
        wing("glazing",.054,-.014,precise-.055,.014,.116,2.105)
        for yy in (-.064,.061):
            handle=[(precise-.15,yy+.002,.845),(precise-.15,yy+.025,.884),
                    (precise-.15,yy+.025,1.196),(precise-.15,yy,1.234)]
            add("metal",shift(rod(handle,.018,12),x,y,z,theta),True)


def upper_ribbons(g,name,plane):
    long=name in {"east","west"}
    span=A if long else B-WALL
    outline=box(-span,Z["L2"]-.029,span,ROOF+.048)
    if name=="east":
        sets=[(-16.35,2.62),(-11.38,3.99),(-6.65,4.04),(0.,8.04),(6.65,4.04),(11.38,3.99),(16.83,2.60)]
    elif name=="west":
        sets=[(-16.47,3.17),(-11.86,3.50),(-7.08,3.76),(-1.84,3.81),(3.66,3.63),
              (8.28,3.64),(13.22,3.75),(17.36,1.72)]
    elif name=="north":
        sets=[(-8.91,2.43),(-4.43,2.43),(-.163,3.51),(4.23,2.57),(8.29,2.53)]
    else:
        sets=[(-8.67,2.53),(-4.00,3.21),(1.02,2.64),(5.42,2.65),(9.43,1.72)]
    special=ell_arch(0.,4.06,Z["L5"]+.31,Z["L6"]+.19,2.57,56)
    slots=[]
    for i,level in enumerate(("L2","L3","L4","L5","L6")):
        z=Z[level]
        for j,(x,width) in enumerate(sets):
            if name=="east" and j==3 and level in {"L5","L6"}:
                continue
            if name=="east" and level=="L6":
                for q in np.linspace(x-width*.36,x+width*.36,3):
                    slots.append((q,.412,z+.72,z+2.68,1,2))
            else:
                low=z+(.78 if not long else .824)
                high=z+(2.37 if level!="L6" else 2.29)
                if not long and i==0 and j in {0,4}:
                    low+=.16
                slots.append((x,width,low,high,max(2,round(width/.76)),2))
    holes=[box(x-w/2,lo,x+w/2,hi) for x,w,lo,hi,n,j in slots]
    if name=="east":
        holes.append(special)
    add=make(g,f"{name}-upper-façade",name+"独立墙板和窗洞群","wall",name)
    body=outline.difference(unary_union(holes))
    add("brick_light" if name!="east" else "plaster",plane.extrude(body,0,WALL))
    glass=make(g,f"{name}-upper-glazing",name+"各楼真实窗框及窗面分缝","window",name)
    for x,w,lo,hi,n,j in slots:
        framed_window(glass,plane,x,w,lo,hi,n,j,.230)
    belts=make(g,f"{name}-strips-and-sills",name+"横腰、窗头小排水口和边带砖","trim",name)
    listx=([-span,span] if name!="east" else [-14.2,14.20])
    for level in ("L2","L3","L4","L5","L6"):
        z=Z[level]
        for h in (.115,.412,2.64):
            if name=="east" and level in {"L5","L6"}:
                for side in (-1,1):
                    a,b=sorted((side*(4.26 if level=="L5" else 4.39),side*14.22))
                    belts("stone_soft",plane.block(a,z+h,b,z+h+.044,-.051,-.011))
            else:
                belts("stone_soft",plane.block(listx[0]+.034,z+h,listx[1]-.034,z+h+.044,-.046,-.011))
    if name=="east":
        for low in ([Z["L2"]+.27,Z["L3"]+.29,Z["L4"]+.28,Z["L5"]+.19]):
            for row in range(7):
                z=low+row*.059
                xrange=((-14.15,-4.19),(4.18,14.18)) if low>=Z["L5"] else ((-14.17,14.17),)
                for l,r in xrange:
                    belts("wall",plane.block(l,z,r,z+.017,-.064,-.021))
        for a,b in ((-A,-14.30),(14.30,A)):
            fields=box(a,Z["L2"]+.068,b,ROOF-.81).intersection(body)
            brick_pattern(belts,plane,fields,BASE,course=.130,length=.275,gap=.008,thickness=.008,mat="brick_light")
        grand_front(g,plane,special)


def grand_front(g,plane,window):
    add=make(g,"east-colonnade","六根通层石巨柱、柱座鼓和承檐","column")
    start=Z["L2"]+.040
    step=g.component("east-column-spreading-ledge","东向六柱共同承台、外挑压顶及闭合回边","stonework","L2","Exterior",
                     "photo_estimated",("WZ-04","WZ-05"),"obstacle")
    z=Z["L2"]
    profile=Polygon(((.194,z-.288),(-.216,z-.289),(-.493,z-.198),(-.792,z-.128),
                     (-.826,z-.063),(-.826,z+.019),(-.771,z+.050),(.194,z+.050)))
    vertices,faces=prism(profile,-14.33,14.33)
    xyz=[plane.xyz(u,zh,d) for d,zh,u in vertices]
    step("stone",(xyz,faces if plane.inv else [f[::-1] for f in faces]))
    step("stone_light",plane.block(-14.335,z-.082,14.335,z-.059,-.838,-.811))
    top=Z["L6"]-.084
    for x in GIANTS:
        xx,yy,_=plane.xyz(x,start,-.286)
        add("stone",revolve(xx,yy,[(start,.463),(start+.083,.461),(start+.122,.441),(start+.21,.421)],40),True)
        add("stone_soft",revolve(xx,yy,[(start+.213,.420),(start+.413,.415),
                       (start+1.28,.404),(Z["L5"],.369),(top-.38,.359),(top-.29,.370)],48),True)
        add("stone_light",revolve(xx,yy,[(top-.30,.370),(top-.251,.415),(top-.179,.441),
                                         (top-.088,.44),(top-.062,.419)],40),True)
        add("stone",plane.block(x-.474,top-.091,x+.472,top-.018,-.788,.064))
    for sign in (-1,1):
        a,b=sorted((sign*4.225,sign*14.30))
        add("stone",plane.block(a,top-.019,b,top+.64,-.732,.087))
        add("stone_light",plane.block(a,top+.614,b,top+.730,-.771,.08))
    arch=make(g,"east-central-arch","中央巨石半圆券、开口及放射窗","window",refs=("WZ-04","WZ-08"))
    z=Z["L6"]+.19
    ring=ell_arch(0.,4.455,Z["L5"]+.308,z,2.899,56).difference(window)
    arch("stone",plane.extrude(ring,-.345,.106))
    edge=ell_arch(0.,4.155,Z["L5"]+.305,z,2.650,56).difference(window)
    arch("stone_light",plane.extrude(edge,-.411,-.301))
    for u in np.linspace(-4.05,4.05,13):
        for low,high in ((Z["L5"]+.326,Z["L6"]+.112),(Z["L6"]+.131,z+3.05)):
            pg=box(u+.008,low,u+.666,high).intersection(window)
            arch("glazing",plane.extrude(pg,.259,.286))
        mask=box(u-.015,Z["L5"]+.325,u+.015,z).intersection(window)
        arch("metal",plane.extrude(mask,.205,.259))
    for h in (Z["L5"]+.43,Z["L6"]+.127,z):
        arch("metal",plane.block(-4.033,h-.021,4.035,h+.022,.178,.262))
    neutral=(0.,z+.022)
    for th in np.linspace(.105,math.pi-.105,9):
        o=(4.06*math.cos(th),z+2.57*math.sin(th))
        arch("metal",rod([plane.xyz(*neutral,.187),plane.xyz(*o,.187)],.023,12),True)
    ring=make(g,"east-lingnan-emblem","拱窗中央圆岭院徽和横向水线","sign",refs=("WZ-04","WZ-08"),walk=None)
    cap_z=z-.168
    circle=Point(0,cap_z).buffer(.695,quad_segs=32).difference(Point(0,cap_z).buffer(.616,quad_segs=32))
    ring("bronze",plane.extrude(circle,-.163,-.087))
    hills=[(-.552,cap_z-.045),(-.332,cap_z+.125),(-.111,cap_z+.247),
           (.092,cap_z+.213),(.292,cap_z+.138),(.533,cap_z-.031)]
    ring("bronze",rod([plane.xyz(x,a,-.128) for x,a in hills],.058,12),True)
    for rng in (((-.533,cap_z-.10),(.54,cap_z-.104)),((-.44,cap_z-.34),(.441,cap_z-.34))):
        ring("bronze",rod([plane.xyz(x,a,-.124) for x,a in rng],.044,12),True)
    for x in (-.64,.64):
        ring("metal",plane.block(x-.031,cap_z-.042,x+.031,cap_z+.042,-.092,.218))


def porticos(g):
    add=make(g,"east-rain-portico","东门两柱雨篷屋面、侧梁及石字额底壳","canopy",refs=("WZ-04","WZ-05","WZ-08"))
    canopy_low=BASE+3.03
    canopy_hi=canopy_low+.743
    add("stone",eased(-5.1,-17.28,5.1,-B+.057,canopy_low,canopy_hi,.022))
    add("stone_soft",eased(-4.94,-17.124,4.94,-B+.14,canopy_low-.027,canopy_low+.043,.014))
    for x in (-4.638,4.638):
        yc=-16.507
        # The side posts rest on the solid outer stone rail rather than the low sidewalk.
        add("stone_light",eased(x-.61,yc-.57,x+.60,yc+.417,7.10,BASE+.054,.041))
        add("stone",revolve(x,yc,[(BASE+.045,.453),(BASE+.096,.453),(BASE+.137,.421),
                                   (BASE+.227,.393),(BASE+1.54,.383),(canopy_low-.064,.361),
                                   (canopy_low+.034,.364)],42),True)
        add("stone_light",revolve(x,yc,[(BASE+.020,.449),(BASE+.047,.453),(BASE+.076,.450)],45),True)
    paves=make(g,"entry-canopy-downlights","真实雨篷底面固定射灯","fixture",refs=("WZ-05",),level="L1",walk=None)
    for x in (-3.45,-1.72,0.,1.72,3.45):
        for y in (-16.0,-14.24):
            ZZ=canopy_low-.039
            paves("metal",revolve(x,y,[(ZZ-.009,.056),(ZZ+.035,.061)],22),True)
            paves("fixture_light",revolve(x,y,[(ZZ-.014,.043),(ZZ-.009,.047)],22),True)
    BACK=make(g,"west-service-recess-canopy","西向工作通道辅助檐雨棚","canopy","west",refs=("WZ-01","WZ-07"))
    BACK("stone",eased(-3.39,B-.058,-.013,13.97,BASE+2.81,BASE+3.03,.031))
    BACK("metal",rod([(-3.18,13.51,BASE+2.78),(-3.18,B+.11,BASE+2.34)],.032,15),True)
    BACK("metal",rod([(-.21,13.51,BASE+2.78),(-.21,B+.11,BASE+2.34)],.032,15),True)


def shell(g):
    for face,plane in PLANES.items():
        base_scene(g,face,plane)
        upper_ribbons(g,face,plane)
    porticos(g)

