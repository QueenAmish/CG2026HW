"""Furniture and equipment from the hotel's actual room and function references."""

import math

from metric_geometry import MeshBuffer


def rotated(x,y,z,angle=0):
    c,s=math.cos(angle),math.sin(angle)
    return lambda a,b,d:(x+a*c-b*s,y+a*s+b*c,z+d)


def placed(target,model,x,y,z,angle=0):
    target.merge(model,rotated(x,y,z,angle))


def upholstered(dining=True):
    q=MeshBuffer()
    w=.48 if dining else .62
    for x in (-w*.36,w*.36):
        for y in (-.185,.185):
            q.tube([(x*1.07,y*1.11,0),(x,y,.43)],.025,"panelling",8)
    q.cushion(0,0,.386,.493,w,.447,.065,"linen" if dining else "fabric")
    for x in (-w*.37,w*.37):
        q.tube([(x,.178,.42),(x,.208,.95)],.027,"panelling",8)
    q.cushion(0,.207,.65,1.045,w*.91,.099,.045,"linen" if dining else "fabric_shadow")
    if not dining:
        for x in (-.295,.295):
            q.cushion(x,-.022,.575,.665,.082,.375,.033,"fabric")
    return q


def dining_round(q,x,y,z,seats=6,r=.78,cover=False):
    q.lathe(x,y,[(z,.385),(z+.05,.438),(z+.09,.40),(z+.68,.17),(z+.72,.22)],"panelling",32)
    q.lathe(x,y,[(z+.727,r-.025),(z+.745,r),(z+.794,r),(z+.801,r-.013)],"linen" if cover else "panelling",50)
    if cover:
        ring=[]
        for height,amplitude,rad in ((.085,.064,r-.053),(.24,.043,r-.027),(.62,.018,r-.016),(.799,.003,r)):
            ring.extend((x+(rad+amplitude*math.cos(14*k*math.tau/72))*math.cos(k*math.tau/72),
                         y+(rad+amplitude*math.cos(14*k*math.tau/72))*math.sin(k*math.tau/72),z+height) for k in range(72))
        q.add(ring,[(n*72+j,n*72+(j+1)%72,(n+1)*72+(j+1)%72,(n+1)*72+j) for n in range(3) for j in range(72)],"linen",True)
    q.circle(x,y,z+.807,z+.825,r*.65,"glass_light",50)
    chair=upholstered()
    for k in range(seats):
        a=k*math.tau/seats
        c,s=math.cos(a),math.sin(a)
        placed(q,chair,x+(r+.31)*c,y+(r+.31)*s,z,a-math.pi/2)
        px,py=x+(r-.14)*c,y+(r-.14)*s
        q.lathe(px,py,[(z+.804,.061),(z+.814,.085),(z+.825,.092)],"ceramic",14)
        q.lathe(px+.075,py+.05,[(z+.812,.015),(z+.838,.028),(z+.868,.031)],"glass_mid",12)


def bed(w):
    q=MeshBuffer()
    for x in (-w*.42,w*.42):
        for y in (-.81,.81):
            q.circle(x,y,0,.184,.048,"panelling",12)
    q.cushion(0,0,.16,.40,w,2.05,.10,"lining")
    q.cushion(0,.038,.40,.615,w+0.02,2.05,.13,"linen")
    q.cushion(0,-.205,.609,.687,w+.045,1.585,.05,"fabric")
    q.cushion(0,-.62,.679,.711,w+.025,.342,.025,"fabric_shadow")
    for dx in ((-.34,.34) if w>1.55 else (0,)):
        q.cushion(dx,.72,.626,.765,min(.58,w*.75),.415,.089,"linen")
    q.cushion(0,1.10,.14,1.19,w+.27,.115,.071,"panelling")
    q.cushion(0,1.033,.44,1.068,w+.02,.08,.039,"fabric_shadow")
    return q


def nightstand():
    q=MeshBuffer()
    q.box(-.27,.27,-.219,.218,.05,.525,"panelling")
    q.box(-.289,.289,-.24,.235,.526,.572,"stone_light")
    for z in (.205,.373):
        q.box(-.242,.241,-.248,-.212,z-.076,z+.076,"lining")
        q.tube([(-.069,-.267,z),(.071,-.267,z)],.013,"metal")
    q.lathe(0,0,[(.572,.108),(.593,.108),(.603,.056),(.814,.023),(.89,.02)],"frame",18)
    q.lathe(0,0,[(.806,.142),(.845,.142),(1.007,.107),(1.024,.100)],"ivory",22,False,False)
    return q


def writing_desk():
    q=MeshBuffer()
    q.cushion(0,0,.724,.778,1.48,.54,.032,"panelling")
    for x in (-.66,.66):
        q.box(x-.027,x+.027,-.225,.235,.054,.73,"metal")
        q.box(x-.04,x+.04,-.27,.27,.018,.052,"frame")
    q.box(-.67,-.15,-.24,.25,.54,.72,"lining")
    q.tube([(-.491,-.247,.613),(-.327,-.247,.613)],.012,"metal")
    q.box(-.186,.075,-.11,.131,.779,.793,"ivory")
    q.box(-.452,-.269,.07,.163,.777,.809,"equipment")
    placed(q,upholstered(False),.2,-.62,0,math.pi)
    return q


def put_curtains(q,r,z,head):
    x0,y0,x1,y1=r
    q.tube([(x0,y0,head),(x0,y1,head)],.027,"metal",10)
    for a,c in ((y0+.07,y0+(y1-y0)*.21),(y1-(y1-y0)*.21,y1-.07)):
        N=30
        lower=[(x0+.054*math.sin(j*math.tau/7),a+(c-a)*j/N,z+.065) for j in range(N+1)]
        higher=[(x0+.040*math.sin(j*math.tau/7),a+(c-a)*j/N,head-.02) for j in range(N+1)]
        q.add(lower+higher,[(k,k+1,k+N+2,k+N+1) for k in range(N)],"linen",True)


def wardrobe(q,x,y,z,angle=0):
    a=MeshBuffer()
    a.box(-.18,.48,-.68,.67,.04,2.065,"panelling")
    for y0,y1 in ((-.641,-.016),(.017,.641)):
        a.box(.48,.51,y0,y1,.19,1.92,"lining")
        a.tube([(.523,(y0+y1)/2,.85),(.523,(y0+y1)/2,1.17)],.015,"metal")
    a.box(-.2,.54,-.694,.694,2.065,2.12,"panelling")
    placed(q,a,x,y,z,angle)


def bathroom(q,x,y,z,angle):
    a=MeshBuffer()
    a.box(-.76,-.31,-.42,.48,.062,.79,"panelling")
    a.box(-.799,-.259,-.448,.508,.79,.86,"stone_light")
    a.box(-.782,-.755,-.42,.476,1.04,1.82,"glass_mid")
    a.lathe(-.537,.017,[(.855,.185),(.888,.223),(.915,.223),(.928,.197),(.893,.164),(.866,.118)],"ceramic",28,False,False)
    a.tube([(-.68,.140,.861),(-.68,.140,1.057),(-.622,.132,1.09),(-.564,.09,1.072)],.018,"metal")
    a.lathe(.302,-.244,[(.023,.122),(.083,.155),(.274,.202),(.37,.237),(.427,.246),(.448,.233),(.432,.196),(.368,.142)],"ceramic",30,False,False)
    a.box(.077,.54,-.579,-.399,.33,.787,"ceramic")
    a.box(-.13,.79,.641,1.49,.04,.099,"ceramic")
    a.box(-.131,-.109,.641,1.49,.099,2.026,"glass_light")
    a.tube([(-.102,.658,.112),(-.102,.658,2.023)],.025,"metal")
    a.tube([(.724,1.36,.84),(.724,1.36,1.875),(.561,1.36,1.875)],.024,"metal")
    a.circle(.538,1.36,1.848,1.878,.11,"metal",22)
    for v0 in (.717,.96,1.19,1.42):
        a.box(.46,.72,v0,v0+.013,.103,.106,"stone")
    placed(q,a,x,y,z,angle)


def hotel_room(q,x,y,z,rect,east,twin=False,suite=False,kid=False):
    x0,y0,x1,y1=rect
    back=(y1-.36)
    bed_x=x
    if twin:
        for off in (-.72,.72):
            placed(q,bed(1.16),bed_x+off,back-1.16,z)
    else:
        placed(q,bed(1.83),bed_x,back-1.16,z)
    placed(q,nightstand(),x+(1.55 if twin else 1.26),back-.29,z)
    if not twin:
        placed(q,nightstand(),x-1.25,back-.29,z)
    outer=x1-.48 if east else x0+.48
    inner=x0+.64 if east else x1-.64
    put_curtains(q,(outer,y0+.15,x1,y1-.13),z,z+2.79)
    wc=1 if east else -1
    wardrobe(q,inner,y0+.80,z,0 if east else math.pi)
    bathroom(q,inner+wc*.49,y0+.74,z,0 if east else math.pi)
    placed(q,writing_desk(),outer-wc*1.63,y0+.56,z,math.pi)
    if suite or kid:
        q.cushion(outer-wc*.76,y-.20,z+.12,z+.46,.71,1.23,.10,"fabric")
        q.cushion(outer-wc*.43,y-.20,z+.42,z+.84,.115,1.18,.045,"fabric_shadow")
        q.lathe(outer-wc*1.21,y+.95,[(z+.016,.24),(z+.05,.26),(z+.42,.07),(z+.456,.283),(z+.477,.285)],"panelling",24)
    if kid:
        for a,c in (((outer-wc*.55,y0+.65,z+.08),(outer-wc*1.04,y0+.83,z+1.25)),
                    ((outer-wc*1.49,y0+.65,z+.08),(outer-wc*1.04,y0+.83,z+1.25))):
            q.tube([a,c],.024,"panelling")
        q.cushion(outer-wc*1.07,y0+.85,z+.025,z+.102,.92,.76,.066,"fabric")


def meeting_chair():
    return upholstered()


def reception_desk(q,x,y,z,length,width):
    q.cushion(x,y,z+.07,z+1.08,width,length,.21,"panelling")
    q.cushion(x,y,z+1.07,z+1.153,width+.13,length+.064,.12,"stone_light")
    for j in range(1,max(2,round(length/2.3))):
        y0=y-length*.43+2.02*j
        q.box(x+.02,x+.10,y0-.212,y0+.212,z+1.217,z+1.524,"equipment")
        q.box(x-.15,x+.15,y0-.16,y0+.16,z+1.15,z+1.183,"frame")
        q.tube([(x,y0,z+1.184),(x+.055,y0,z+1.254)],.027,"metal")


def bar_island(q,x,y,z,l):
    q.cushion(x,y,z+.045,z+.90,1.10,l,.16,"panelling")
    q.cushion(x,y,z+.898,z+.962,1.24,l+.10,.12,"stone")
    for j in range(max(2,round(l/.63))):
        yy=y-l*.41+j*.62
        if yy>y+l*.39:
            break
        q.circle(x,yy,z+.963,z+1.0,.247,"ceramic",26)
        q.lathe(x,yy,[(z+1,.24),(z+1.06,.226),(z+1.14,.161),(z+1.185,.06),(z+1.198,.023)],"metal",30)
        q.tube([(x,yy-.04,z+1.203),(x,yy+.04,z+1.203)],.014,"frame")

