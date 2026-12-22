"""351 dorm furniture, sanitation and commercial equipment in actual meter sizes."""

from math import cos, pi, sin

import basis351 as b
from mesh351 import Parts


def chamfer_box(parts, x0,x1,y0,y1,z0,z1,r,key):
    ring = [(x0+r,y0),(x1-r,y0),(x1,y0+r),(x1,y1-r),(x1-r,y1),
            (x0+r,y1),(x0,y1-r),(x0,y0+r)]
    return parts.prism([(*pt,z0) for pt in ring], [(*pt,z1) for pt in ring], key)


def chair(parts, x, y, z, facing=1):
    chamfer_box(parts,x-.219,x+.219,y-.198,y+.218,z+.431,z+.486,.065,"fabric")
    for dx,dy in ((-.15,-.153),(.15,-.153),(-.15,.16),(.15,.16)):
        parts.bar((x+dx*1.12,y+dy*1.06,z+.020),(x+dx,y+dy,z+.445),.026,.028,"aluminum")
        parts.cylinder(x+dx*1.12,y+dy*1.06,z,z+.025,.019,"rubber",8)
    back = y-.185*facing
    for dx in (-.157,.157):
        parts.bar((x+dx,back,z+.44),(x+dx,back-.041*facing,z+.845),.022,.027,"aluminum")
    chamfer_box(parts,x-.196,x+.196,back-.066,back+.016,z+.701,z+.863,.029,"fabric")


def bed(parts,x,y,z,linen="linen"):
    w,d=.965,2.035
    for dx,dy in ((.07,.08),(w-.07,.08),(.07,d-.08),(w-.07,d-.08)):
        parts.box(x+dx-.033,x+dx+.033,y+dy-.030,y+dy+.030,z,z+.457,"wood")
    parts.box(x-.005,x+w+.005,y,y+.073,z+.308,z+.946,"woodlight")
    parts.box(x-.003,x+w+.003,y+d-.075,y+d,z+.285,z+.594,"woodlight")
    for s in (x+.013,x+w-.074):
        parts.box(s,s+.061,y+.072,y+d-.074,z+.311,z+.473,"wood")
    parts.box(x+.056,x+w-.056,y+.074,y+d-.073,z+.388,z+.470,"wood")
    chamfer_box(parts,x+.044,x+w-.044,y+.083,y+d-.085,z+.467,z+.617,.056,linen)
    chamfer_box(parts,x+.087,x+w-.09,y+.195,y+.582,z+.616,z+.756,.068,"white")
    chamfer_box(parts,x+.049,x+w-.050,y+.756,y+d-.091,z+.615,z+.659,.065,"fabric")
    parts.box(x+.062,x+w-.057,y+d-.289,y+d-.253,z+.653,z+.675,"linen")


def desk(parts,x0,x1,y0,y1,z, facing=1):
    chamfer_box(parts,x0,x1,y0,y1,z+.72,z+.753,.019,"woodlight")
    for x in (x0+.088,x1-.088):
        for y in (y0+.069,y1-.069):
            parts.box(x-.021,x+.021,y-.021,y+.021,z,z+.723,"aluminum")
    rear = y1-.11 if facing==1 else y0+.11
    face = rear-.018*facing
    parts.box(x0+.091,x1-.091,rear-.026,rear+.026,z+.48,z+.554,"wood")
    parts.box(x0+.041,x1-.041,face-.042,face+.047,z+.992,z+1.027,"woodlight")
    for x in (x0+.041,x1-.079):
        parts.box(x,x+.035,face-.061,face+.06,z+.743,z+1.028,"woodlight")
    for i,key in enumerate(("fabric","orange","white","blue","card")):
        x=x0+.12+i*.067
        parts.box(x,x+.053,face-.032,face+.047,z+1.028,z+1.18+(i % 3)*.034,key)
    x=x1-.38
    parts.box(x-.059,x+.08,face-.16,face-.05,z+.755,z+.78,"dark")
    parts.box(x-.026,x+.034,face-.113,face-.083,z+.781,z+.995,"aluminum")
    parts.box(x-.158,x+.163,face-.115,face-.083,z+.875,z+1.12,"dark")
    parts.box(x-.14,x+.145,face-.120,face-.114,z+.899,z+1.104,"glass")


def cabinet(parts,x0,x1,y0,y1,z,h=1.93,front="front"):
    parts.box(x0,x1,y0,y1,z+.061,z+h,"woodlight")
    wide=x1-x0 if front=="front" else y1-y0
    for i in range(2):
        a=x0+i*wide/2+.013
        c=x0+(i+1)*wide/2-.013
        if front == "front":
            parts.box(a,c,y0-.023,y0-.002,z+.10,z+h-.028,"wood")
            parts.tube([(a+.071,y0-.045,z+.86),(a+.071,y0-.045,z+1.007)],.012,"metal",8)
        else:
            parts.box(x1+.001,x1+.020,a-x0+y0,c-x0+y0,z+.1,z+h-.028,"wood")
            parts.tube([(x1+.043,a-x0+y0+.073,z+.87),(x1+.043,a-x0+y0+.073,z+1.02)],.012,"metal",8)
    for x in (x0+.07,x1-.07):
        for y in (y0+.065,y1-.065):
            parts.box(x-.036,x+.036,y-.036,y+.036,z,z+.073,"wood")


def oval_ring(parts, x,y,z0,z1,outer,inner,key,n=20):
    verts = []
    for height,(a,c) in ((z0,outer),(z1,outer),(z1,inner),(z0,inner)):
        verts.extend((x+a*cos(2*pi*i/n), y+c*sin(2*pi*i/n), height) for i in range(n))
    faces = []
    for layer in range(4):
        k, f = layer*n, ((layer+1) % 4)*n
        faces.extend((k+i,k+(i+1)%n,f+(i+1)%n,f+i) for i in range(n))
    return parts.add(verts,faces,key)


def sanitary(parts,x,y,z,span):
    # Bowl, drain, trap and taps occupy separate real volumes.
    xx=x+.69
    yy=y+.53
    chamfer_box(parts,xx-.17,xx+.17,yy-.21,yy+.21,z,z+.30,.041,"white")
    chamfer_box(parts,xx-.215,xx+.215,yy-.24,yy+.217,z+.287,z+.342,.085,"white")
    oval_ring(parts,xx,yy,z+.334,z+.429,(.217,.280),(.144,.198),"white")
    oval_ring(parts,xx,yy,z+.421,z+.463,(.223,.286),(.151,.201),"white")
    parts.box(xx-.182,xx+.182,yy+.20,yy+.365,z+.31,z+.699,"white")
    parts.cylinder(xx+.077,yy+.281,z+.699,z+.723,.034,"metal",12)

    xx=x+span-.32
    yy=y+.91
    parts.box(xx-.24,xx+.23,yy-.172,yy+.191,z+.572,z+.775,"woodlight")
    oval_ring(parts,xx,yy,z+.778,z+.87,(.242,.18),(.181,.122),"white",18)
    parts.cylinder(xx,yy,z+.774,z+.788,.083,"white",14)
    parts.tube([(xx+.175,yy,z+.853),(xx+.175,yy,z+1.016),(xx+.131,yy,z+1.066),
                (xx+.041,yy,z+1.067),(xx+.008,yy,z+1.029)],.018,"metal",12)
    parts.box(xx+.24,xx+.261,yy-.22,yy+.22,z+1.06,z+1.69,"glass")

    xx = x+span-.35
    yy = y+1.70
    parts.box(x+.44,x+span+.005,yy-.238,yy+.238,z+.013,z+.058,"white")
    parts.cylinder(xx,yy+.04,z+.055,z+.077,.064,"metal",14)
    parts.tube([(x+span-.041,yy,z+1.07),(x+span-.22,yy,z+1.145),(x+span-.252,yy,z+1.36),
                (x+span-.041,yy,z+1.511),(x+span-.038,yy,z+2.02),
                (x+span-.144,yy,z+2.106),(x+span-.235,yy,z+2.089)],.017,"metal",10)
    parts.tube([(x+span-.231,yy,z+2.086),(x+span-.258,yy,z+2.054)],.051,"metal",10)
    parts.bar((x+.44,yy-.246,z+.105),(x+.44,yy-.246,z+1.80),.022,.030,"aluminum")
    parts.box(x+.44,x+span-.021,yy-.270,yy-.251,z+.073,z+1.73,"glass")


def dorm_finish(building, level, bay, room, bath_room):
    z = b.LEVELS[level]
    top = b.next_level(level)
    w = bay.x1-bay.x0
    depth = abs(bay.balcony_line-bay.corridor_wall)
    sign = bay.outside

    def fit(parts, key, caption, use, rid=room, outside=False):
        parts.transformed(lambda x,y,h:(bay.x0+x,bay.corridor_wall+sign*y,h))
        if sign < 0:
            parts.faces = [tuple(reversed(face)) for face in parts.faces]
        return building.mesh(f"{rid}/{key}", caption, use, parts, room=rid, level=level, interior=not outside,
                             state="inferred", sources=("DORM-351","DESIGN-351"), walk="obstacle")

    beds = Parts()
    bed(beds,.192,2.39,z)
    bed(beds,w-1.16,2.39,z,"white")
    fit(beds,"beds","双人住室 · 两床、床头与寝具","furniture")

    desks = Parts()
    if depth > 6.30:
        a = depth-.73
        for x in (.22, w-1.61):
            desk(desks,x,x+1.39,a,a+.56,z)
            chair(desks,x+.58,a-.40,z)
    else:
        desk(desks,.17,1.30,1.34,1.90,z, facing=-1)
        chair(desks,.63,2.14,z,facing=-1)
        desk(desks,.18,1.37,depth-.64,depth-.093,z)
        chair(desks,1.50,depth-.704,z)
    fit(desks,"desks","靠背椅、组合书台、电脑和书籍","furniture")

    wardrobes = Parts()
    cabinet(wardrobes,.157,.657,.16,1.19,z,front="right")
    if depth > 6.30:
        cabinet(wardrobes,w-1.49,w-.16,depth-1.84,depth-1.29,z,h=1.65)
    fit(wardrobes,"wardrobes","衣柜及入户储物", "furniture")

    bath = Parts()
    sanitary(bath,w-1.64,.14,z,1.47)
    fit(bath,"sanitary","带水件、排水、淋浴隔断与洁具的独卫","equipment",bath_room)

    cooling = Parts()
    cooling.box(.21,1.02,depth-.165,depth-.037,z+2.31,z+2.60,"white")
    for j in range(6):
        xx=.242+j*.117
        cooling.box(xx,xx+.083,depth-.183,depth-.156,z+2.354,z+2.386,"dark")
    fx,fy=w*.5, min(3.58,depth-.95)
    ceiling=top-.237
    cooling.cylinder(fx,fy,ceiling-.073,ceiling+.004,.095,"white",14)
    cooling.cylinder(fx,fy,ceiling-.26,ceiling-.064,.027,"aluminum",12)
    cooling.cylinder(fx,fy,ceiling-.322,ceiling-.247,.118,"white",14)
    for i in range(3):
        a=2*pi*i/3
        blade = Parts().box(.082,.627,-.048,.046,ceiling-.302,ceiling-.274,"white")
        cooling.join(blade.transformed(lambda x,y,h:(fx+cos(a)*x-sin(a)*y,fy+sin(a)*x+cos(a)*y,h)))
    cooling.box(w-.246,w-.197,1.06,1.24,z+1.078,z+1.205,"white")
    fit(cooling,"installed","风扇、冷气内机及网络面板","equipment")

    condenser=Parts()
    x=w-.79
    y=depth+.36
    condenser.box(x-.21,x+.20,y-.117,y+.117,z+.172,z+.575,"ivory")
    for dx in (-.16,.16):
        condenser.box(x+dx-.025,x+dx+.025,y-.14,y+.17,z+.071,z+.181,"metal")
        condenser.box(x+dx-.051,x+dx+.051,y-.09,y+.09,z,z+.084,"concrete")
    for i in range(7):
        h=z+.194+i*.05
        condenser.box(x-.18,x+.174,y+.118,y+.133,h,h+.014,"dark")
    condenser.tube([(x+.2,y-.11,z+.387),(x+.28,y-.14,z+.387),(x+.284,y-.19,z+.351),
                    (x+.284,depth-.031,z+.35)],.016,"white",10)
    fit(condenser,"condenser","阳台空调机、实托和短管","equipment", outside=True)


PACKAGES=("card","white","fabric","red","blue","orange","woodlight","green")


def rack(parts,x,y,z,width,depth,levels=4,product=True):
    h=1.87
    for xx in (x+.023,x+width-.023):
        for yy in (y+.020,y+depth-.020):
            parts.box(xx-.021,xx+.021,yy-.018,yy+.018,z,z+h,"aluminum")
    parts.box(x+.023,x+width-.023,y+depth*.488,y+depth*.515,z+.107,z+h-.041,"white")
    for j in range(levels):
        base=z+.163+j*.407
        parts.box(x+.028,x+width-.028,y+.023,y+depth-.021,base-.044,base,"white")
        parts.box(x+.032,x+width-.032,y+.008,y+.029,base-.035,base+.016,"dark")
        if product:
            for i in range(max(2,int(width/.22))):
                xx=x+.11+i*width/max(2,int(width/.22))
                high=.122+(i % 3)*.044
                color=PACKAGES[(i+j*2)%len(PACKAGES)]
                for yy in (y+.062,y+depth*.572):
                    parts.box(xx,xx+.126,yy,yy+.109,base,base+high,color)
                    parts.box(xx+.013,xx+.11,yy-.003,yy,base+.042,base+.083,"linen")
    parts.box(x+.036,x+width-.036,y+.027,y+depth-.027,z+h-.058,z+h-.016,"white")


def pallet(parts,x,y,z,width=1.0,depth=.86,stack=4):
    for off in (.07,width*.50,width-.07):
        parts.box(x+off-.055,x+off+.055,y,y+depth,z,z+.09,"wood")
    for j in range(5):
        yy=y+depth*(j+.055)/5
        parts.box(x,x+width,yy,yy+depth*.126,z+.089,z+.139,"woodlight")
    for j in range(stack):
        xx=x+.11+(j%2)*.22
        yy=y+.14+(j//2)*.34
        parts.box(xx,xx+.195,yy,yy+.233,z+.138,z+.395,"card")
        parts.box(xx+.064,xx+.091,yy+.005,yy+.228,z+.394,z+.401,"white")


def checkouts(parts,x,y,z):
    chamfer_box(parts,x,x+2.39,y,y+.72,z+.048,z+.938,.096,"green")
    chamfer_box(parts,x-.026,x+2.41,y-.023,y+.749,z+.936,z+.998,.091,"metal")
    parts.box(x+.20,x+1.47,y+.106,y+.614,z+.995,z+1.021,"rubber")
    parts.box(x+1.59,x+2.18,y+.16,y+.53,z+.995,z+1.036,"glass")
    parts.box(x+1.95,x+2.156,y+.452,y+.622,z+1.035,z+1.082,"dark")
    parts.bar((x+2.054,y+.535,z+1.082),(x+2.12,y+.553,z+1.407),.035,.061,"aluminum")
    parts.box(x+1.936,x+2.28,y+.474,y+.525,z+1.32,z+1.54,"dark")
    parts.box(x+1.949,x+2.264,y+.465,y+.479,z+1.344,z+1.513,"glass")


def cold_case(parts,x,y,z):
    parts.box(x,x+2.64,y,y+.91,z,z+.558,"white")
    parts.box(x+.031,x+2.608,y+.898,y+.935,z+.151,z+.512,"dark")
    parts.box(x,x+2.64,y,y+.107,z+.55,z+1.925,"aluminum")
    for i in range(4):
        xx=x+i*.658
        parts.box(xx,xx+.035,y+.884,y+.92,z+.552,z+1.893,"metal")
        parts.box(xx+.037,xx+.646,y+.897,y+.913,z+.567,z+1.885,"glass")
        parts.box(xx+.551,xx+.571,y+.913,y+.958,z+1.016,z+1.272,"metal")
        for h in (.724,1.061,1.433):
            parts.box(xx+.035,xx+.649,y+.131,y+.815,z+h-.012,z+h+.015,"white")
            for j in range(3):
                px=xx+.114+j*.141
                parts.cylinder(px,y+.51,z+h+.013,z+h+.161,.045,PACKAGES[(i+j)%len(PACKAGES)],9)
    parts.box(x,x+2.64,y,y+.94,z+1.89,z+2.01,"white")


def counter(parts,x0,x1,y0,y1,z,finish="woodlight"):
    parts.box(x0,x1,y0,y1,z+.06,z+.979,finish)
    chamfer_box(parts,x0-.036,x1+.036,y0-.034,y1+.034,z+.978,z+1.047,.026,"stone")
    for x in (x0+.11,x1-.11):
        for y in (y0+.084,y1-.084):
            parts.box(x-.048,x+.048,y-.048,y+.048,z,z+.067,"dark")


def vending(parts,x,y,z):
    chamfer_box(parts,x,x+.89,y,y+.59,z,z+1.78,.032,"white")
    parts.box(x+.079,x+.584,y-.014,y+.003,z+.682,z+1.61,"glass")
    parts.box(x+.635,x+.792,y-.017,y+.005,z+1.05,z+1.388,"dark")
    for i in range(5):
        h=z+.753+i*.16
        parts.box(x+.092,x+.572,y+.018,y+.357,h,h+.027,"aluminum")
        for j in range(4):
            xx=x+.146+j*.108
            parts.cylinder(xx,y+.188,h+.028,h+.125,.032,PACKAGES[(j+i)%len(PACKAGES)],8)


def tabletop(parts,x,y,z,w=1.62,d=.70):
    chamfer_box(parts,x,x+w,y,y+d,z+.716,z+.752,.034,"woodlight")
    for xx in (x+.069,x+w-.069):
        for yy in (y+.066,y+d-.066):
            parts.box(xx-.025,xx+.025,yy-.023,yy+.023,z,z+.721,"aluminum")
