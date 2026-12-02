"""Purpose-built, untextured exhibit and furniture geometry for the white model."""

import math

import numpy as np

from model_mesh import cuboid, eased_box, ellipse, loft, sphere, tube, turned
from sculpt_sun import sculpt_bust


def placed(builder, room, label, x, y, z, angle=0.0):
    c,s=math.cos(angle),math.sin(angle)
    return builder.sub(room["layer"],room["id"]+" · "+label,room["evidence"],room["id"],
                       lambda u,v,h: (x+c*u-s*v,y+s*u+c*v,z+h))


def cabinet(add,width=2.06,depth=.52,height=2.22,contents="books"):
    w,d=width/2,depth/2
    add("case",eased_box(-w-.03,-d-.03,w+.03,d+.025,.10,.21,.024))
    add("case",cuboid(-w,-d,w,-d+.035,.20,height-.03))
    for x in (-w,-.031,w-.056):
        add("case",eased_box(x,-d,x+.056,d,.20,height,.013))
    for level in (0.22,0.66,1.09,1.52,1.96,height-.075):
        if level <= height-.069:
            add("stone",cuboid(-w,-d,w,d,level,level+.047))
        if level>.22 and level<height-.35:
            for j in range(12 if contents=="books" else 6):
                s=width/(14 if contents=="books" else 6.9)
                x=-w+.085+j*s
                if x<-s*.8< x+s:
                    continue
                h=(.155+.034*((j*7)%5) if contents=="books" else .245)
                add("paper" if j%3 else "trim",eased_box(x,-d+.12,x+s-.027,d-.083,level+.046,level+.046+h,.012))
                if contents!="books":
                    add("sash",tube([(x+.045,d-.067,level+.159),(x+.090,d-.046,level+.159),
                                     (x+s-.075,d-.046,level+.159),(x+s-.052,d-.067,level+.159)],.012,10))


def display_case(add,w=1.82,d=.78,h=.91,documents=True):
    a,b=w/2,d/2
    add("case",eased_box(-a,-b,a,b,.04,h-.055,.034))
    add("stone",eased_box(-a-.050,-b-.037,a+.050,b+.037,h-.086,h-.030,.019))
    add("case",eased_box(-a-.046,-b-.033,a+.046,b+.033,.04,.12,.017))
    for yy in (-b-.023,b+.004):
        for x in (-a*.5,a*.5):
            lo,hi=x-a*.43,x+a*.43
            add("sash",eased_box(lo,yy,hi,yy+.025,.164,h-.145,.012))
            add("trim",eased_box(lo+.026,yy-.010,hi-.025,yy+.034,.195,h-.178,.016))
            add("case",eased_box(lo+.048,yy-.015,hi-.046,yy+.039,.222,h-.203,.016))
            add("stone",tube([(x-.065,yy-.025,h-.246),(x-.042,yy-.057,h-.246),
                              (x+.044,yy-.057,h-.246),(x+.063,yy-.025,h-.246)],.009,12),True)
    for x in (-a,a-.029):
        for y in (-b,b-.029):
            add("sash",cuboid(x,y,x+.029,y+.029,h-.02,h+.36))
    for y in (-b,b-.029):
        add("glass",cuboid(-a+.028,y+.005,a-.029,y+.020,h+.004,h+.358))
        add("sash",cuboid(-a,y,a,y+.029,h+.342,h+.373))
    for x in (-a,a-.028):
        add("glass",cuboid(x+.005,-b+.031,x+.016,b-.03,h+.004,h+.351))
        add("sash",cuboid(x,-b+.029,x+.029,b-.028,h+.344,h+.374))
    add("glass",cuboid(-a+.029,-b+.03,a-.029,b-.03,h+.351,h+.363))
    if documents:
        for i,s in enumerate((-.28,0,.29)):
            open_book(add,w*s,.03,h+.011,.212+.015*i)


def open_book(add,x,y,z,size):
    add("case",eased_box(x-size,y-size*.73,x+size,y+size*.73,z,z+.020,.008))
    for side in (-1,1):
        outline=[(x+side*u,y,z+h) for u,h in ((.013,.027),(.25*size,.046),(.53*size,.054),(size*.93,.041))]
        # Turned pages retain a curved spine and physical outer edge.
        top=[(u,y-size*.66,h) for u,y,h in outline]
        back=[(u,y+size*.66,h+.006) for u,y,h in outline]
        vertices=top+back
        faces=[(j,j+1,j+5,j+4) if side==1 else (j+4,j+5,j+1,j) for j in range(3)]
        add("paper",{"vertices":vertices,"faces":faces})
        for k in range(5):
            y1=y+size*(-.45+k*.16)
            add("trim",tube([(x+side*.073,y1,z+.056),(x+side*size*.83,y1,z+.052)],.0024,6))


def framed(add,w=.99,h=.90):
    add("sash",eased_box(-w/2,-.039,w/2,.038,0,h,.018))
    add("case",eased_box(-w/2+.037,-.053,w/2-.037,-.029,.037,h-.037,.012))
    add("paper",eased_box(-w/2+.068,-.060,w/2-.068,-.043,.067,h-.067,.007))
    add("trim",eased_box(-w*.36,-.068,-w*.04,-.055,h*.31,h*.72,.007))
    add("wall",eased_box(w*.04,-.069,w*.36,-.055,h*.52,h*.82,.007))
    for j in range(7):
        x1=w*(.36 if j<4 else .30)
        add("trim",cuboid(w*.041,-.068,x1,-.052,h*(.17+.041*j),h*(.186+.041*j)))


def chair(add):
    for x in (-.196,.196):
        add("sash",tube([(x,-.21,.035),(x*.92,-.16,.438),(x*.92,.16,.438),(x,.22,.035)],.018,16),True)
        add("trim",tube([(x,.142,.419),(x,.164,.70),(x,.155,.85)],.015,14),True)
    add("case",eased_box(-.218,-.224,.218,.221,.397,.455,.039))
    add("case",eased_box(-.20,.138,.20,.213,.644,.872,.034))


def table(add,w=1.46,d=.77,h=.77):
    add("stone",eased_box(-w/2,-d/2,w/2,d/2,h-.049,h,.022))
    for x in (-w/2+.12,w/2-.12):
        for y in (-d/2+.085,d/2-.085):
            add("case",eased_box(x-.032,y-.034,x+.032,y+.034,.028,h-.041,.009))
    add("sash",cuboid(-w/2+.12,-d/2+.065,w/2-.114,-d/2+.096,h-.134,h-.046))


def bench(add,w=1.80,depth=.53):
    add("case",eased_box(-w/2,-depth/2,w/2,depth/2,.405,.492,.034))
    for x in (-w/2+.22,w/2-.22):
        add("stone",eased_box(x-.064,-depth/2+.07,x+.064,depth/2-.07,.035,.412,.016))
    for y in (-.15,0,.15):
        add("trim",eased_box(-w/2+.056,y-.014,w/2-.056,y+.014,.487,.498,.006))


def podium(add,w=1.9,d=1.14,h=.94):
    add("stone",eased_box(-w/2,-d/2,w/2,d/2,0,h,.038))
    add("trim",eased_box(-w/2-.035,-d/2-.023,w/2+.035,d/2+.023,h-.038,h+.028,.018))
    add("case",eased_box(-w/2+.025,-d/2+.018,w/2-.025,d/2-.018,.02,.104,.017))


def sun_bust(add):
    podium(add,1.12,.73,.94)
    add("case",eased_box(-.43,-.34,.43,-.317,.23,.77,.018))
    add("stone",eased_box(-.47,-.36,.47,.36,.93,1.015,.019))
    sculpt_bust(add)


def orbit_exhibit(add):
    podium(add,2.20,1.42,.69)
    add("sash",turned(0,0,[(.69,.235),(.72,.235),(.78,.152),(1.08,.073),(1.13,.102)],28),True)
    add("sculpture",sphere(0,0,1.53,.41,.41,.41,64,32),True)
    for j,rad in enumerate((.67,.84,.99)):
        phi=.17+j*1.04
        ring=[(rad*math.cos(a)*math.cos(phi)-rad*math.sin(a)*math.sin(phi)*.46,
               rad*math.cos(a)*math.sin(phi)+rad*math.sin(a)*math.cos(phi)*.46,1.53+rad*.86*math.sin(a))
              for a in np.linspace(0,math.tau,130)]
        add("trim",tube(ring,.016,14),True)
        x,y,z=ring[21+j*25]
        add("sash",sphere(x,y,z,.053,.053,.053,20,12),True)


def satellite_exhibit(add):
    podium(add,2.48,1.15,.84)
    add("stone",turned(0,0,[(.86,.16),(.91,.16),(.93,.088),(1.28,.065),(1.32,.092)],28),True)
    add("case",eased_box(-.34,-.245,.34,.245,1.28,1.88,.044))
    for y in (-.229,.224):
        add("trim",eased_box(-.249,y-.034,.251,y+.034,1.31,1.84,.018))
    for x in (-.275,.275):
        add("sash",tube([(x,-.234,1.52),(x,-.343,1.52)],.074,24),True)
        add("stone",tube([(x,-.335,1.52),(x,-.371,1.52)],.044,26),True)
    add("trim",tube([(0,0,1.87),(0,0,2.1),(.13,0,2.145)],.015,20),True)
    for direction in (-1,1):
        x0,x1=sorted((direction*.382,direction*1.135))
        add("sash",tube([(direction*.32,0,1.64),(direction*.45,0,1.64)],.053,16))
        add("case",eased_box(x0,-.25,x1,.25,1.614,1.650,.010))
        for i in range(7):
            for j in range(4):
                x=x0+.026+i*(x1-x0-.046)/7
                y=-.235+j*.117
                add("trim",eased_box(x,y,x+(x1-x0-.046)/7-.009,y+.104,1.648,1.659,.004))


def ship_exhibit(add):
    podium(add,3.18,1.29,.67)
    hull=[]
    for i in range(41):
        u=i/40
        x=-1.46+2.86*u
        b=.318*(.25+.75*math.sin(math.pi*u)**.60)*(1-.16*u)
        z=1.12+.13*abs(2*u-1)**2
        cross=[(x,b*math.cos(a),z+.23*math.sin(a)) for a in np.linspace(math.pi,math.tau,29)]
        hull.append(cross[::-1])
    add("sculpture",loft(hull),True)
    for z,w,d,x in ((1.20,1.28,.50,-.24),(1.35,.98,.44,-.24),(1.49,.63,.37,-.14),(1.61,.41,.30,-.11)):
        add("stone",eased_box(x-w/2,-d/2,x+w/2,d/2,z-.05,z+.13,.021))
        for t in np.linspace(x-w*.36,x+w*.37,5):
            add("sash",cuboid(t-.028,-d/2-.009,t+.028,-d/2+.010,z+.027,z+.081))
    for x in (-.25,.70):
        add("sash",tube([(x,0,1.44),(x,0,1.94 if x<0 else 1.59)],.022,16),True)
        add("trim",tube([(x,-.158,1.65),(x,.158,1.65)],.015,14),True)
    for s in (-1,1):
        add("sash",tube([(r[0][0],s*(max(v[1] for v in r)-.008),r[-1][2]+.057) for r in hull],.011,12),True)
        for r in hull[2:-1:4]:
            y=s*(max(v[1] for v in r)-.009)
            add("trim",tube([(r[0][0],y,r[0][2]+.014),(r[0][0],y,r[0][2]+.057)],.008,10))


def subsea_exhibit(add):
    podium(add,2.48,1.37,.73)
    add("sculpture",sphere(0,0,1.24,.53,.32,.32,38,17),True)
    for y in (-.31,.31):
        add("sash",tube([(-.73,y,.94),(-.71,y,1.59),(.70,y,1.59),(.75,y,.94),(-.73,y,.94)],.043,16),True)
        add("case",tube([(-.59,y,1.40),(.58,y,1.40)],.123,26),True)
        add("trim",turned(.45,y,[(.88,.042),(.95,.060),(1.03,.059),(1.06,.048)],20),True)
    add("sash",tube([(.40,-.29,1.10),(.81,-.29,.94),(1.03,-.29,1.105)],.035,17),True)
    for s in (-.09,.09):
        add("trim",tube([(1.02,-.29,1.092),(1.14,-.29+s,1.135),(1.167,-.29+s*.50,1.172)],.023,14),True)


def room_fixtures(builder,room):
    x0,y0,x1,y1=room["bounds"]
    cx,cy,z=(x0+x1)/2,(y0+y1)/2,room["z"]
    mode=room["mode"]
    # Use the wall away from the corridor for deep displays and keep the entrance landing clear.
    outer=y0 if room["section"]=="south" else y1
    direction=1 if room["section"]=="south" else -1
    facing=0 if direction==1 else math.pi

    def asset(label,x,y,dz=0,angle=0):
        return placed(builder,room,label,x,y,z+dz,angle)

    def edge(offset):
        return outer+direction*offset

    if mode in {"foyer","stair","side_foyer","corridor"}:
        return
    special={"orbits":orbit_exhibit,"satellite":satellite_exhibit,"ship":ship_exhibit,"subsea":subsea_exhibit}
    if mode in special:
        special[mode](asset("实物比例陈列几何",cx,edge(2.34)))
        display_case(asset("辅助图文展柜",x0+1.11,edge(.94),angle=-math.pi/2),1.09,.59,.77)
    elif mode in {"intro","documents","objects"}:
        qty=2 if x1-x0>6.4 else 1
        for i in range(qty):
            a=cx+(i-(qty-1)/2)*2.13
            display_case(asset("分件馆藏展柜",a,edge(1.95),angle=facing),1.62,.79,.91,documents=mode!="objects")
            if mode=="objects":
                sculpt=asset("器物及独立托座",a,edge(1.95),.924)
                sculpt("stone",turned(0,0,[(0,.099),(.045,.103),(.062,.081),(.193,.136),(.246,.104),(.278,.073),(.318,.114)],36),True)
        if mode=="intro":
            f=asset("中岛展架及分面题牌",x1-1.58,edge(2.94),angle=-math.pi/2)
            podium(f,1.21,.83,.91)
            f("case",eased_box(-.61,.06,.61,.35,.89,2.42,.033))
            for turn in (-math.pi/2,math.pi/2):
                g=asset("中岛面板、折角与底框",x1-1.58+math.sin(turn)*.38,edge(2.94),1.20,turn)
                framed(g,.94,.96)
            for k in range(3):
                framed(asset("窗侧展板序列与装裱细部",x1-.143,cy+(k-1)*1.00,1.16,-math.pi/2),.89,.92)
    elif mode in {"reading","workshop","digitize","office","collection","storage","service"}:
        for n in range(2):
            x=cx+(n-.5)*2.13
            cabinet(asset("陈列书架或器材立柜",x,edge(.42),angle=facing),1.82,.46,2.20,
                    "books" if mode in {"reading","office","storage"} else "boxes")
        if mode in {"reading","workshop","digitize","office","collection"}:
            add=asset("工作台及抽屉",cx,edge(2.25),angle=facing)
            table(add,2.15,.91)
            for x in (-.53,.53):
                open_book(add,x,0,.78,.227)
                chair(asset("工作椅和座椅构架",cx+x,edge(3.00),angle=facing))
            if mode=="digitize":
                add("sash",eased_box(-.92,-.38,-.36,-.21,.78,1.23,.018))
                add("trim",eased_box(-.89,-.22,-.39,-.191,.82,1.20,.014))
        else:
            cabinet(asset("成列保管单元",x0+.55,cy+.41,angle=-math.pi/2),1.72,.55,2.00,"boxes")
            table(asset("整理与点交台",cx+.90,edge(2.62)),1.64,.66)
    else:
        for row in range(2):
            for j in range(3 if x1-x0>6.2 else 2):
                x=cx+(j-.5*(2 if x1-x0>6.2 else 1))*.89
                chair(asset("观众座席",x,edge(2.17+row*.91),angle=(math.pi if direction==1 else 0)))
        if mode=="lounge":
            bench(asset("长凳与扶座",x0+1.36,edge(.51)))
            table(asset("停留区小桌",cx,edge(1.13)),.79,.58,.52)
        else:
            screen=asset("展映边框、讲桌及器材架",cx,edge(.29),.92,(math.pi if direction==1 else 0))
            screen("case",eased_box(-1.40,-.055,1.40,.061,0,1.21,.022))
            screen("paper",eased_box(-1.309,-.076,1.309,-.050,.078,1.13,.009))
            table(asset("投影讲台",x0+1.00,edge(1.16)),.73,.57,.90)

    # Interior-facing fixture at a side wall leaves the fenestration and the entry available.
    for k in range(2):
        framed(asset("有实体边框的文献图板",x0+.142,cy+(k-.5)*1.11,1.24,math.pi/2),.91,.84)
