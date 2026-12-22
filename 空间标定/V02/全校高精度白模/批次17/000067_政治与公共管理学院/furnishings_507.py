"""Room-specific full-scale fittings for the 507 post-restoration candidate."""

from math import cos, pi, sin, tau
from geometry import Mesh, SRC_PLAN

ASSEMBLY_REFS = ("507-105", "507-IASH-USE")


def chair(x, y, z, angle=0., fabric=True):
    shape=Mesh()
    shape.box(-.222,.222,-.222,.214,.425,.479,"fabric" if fabric else "timber_light")
    shape.box(-.225,.225,-.227,.208,.407,.439,"timber")
    for a in (-.174,.174):
        for v in (-.166,.162):
            shape.beam((a,v,.0005),(a*.93,v*.94,.416),.031,.033,"metal")
        shape.rod((a,-.177,.433),(a,-.220,.879),.016,"metal",8)
    shape.box(-.219,.219,-.250,-.179,.688,.868,"fabric" if fabric else "timber_light")
    return Mesh().combine(shape,lambda p:(x+p[0]*cos(angle)-p[1]*sin(angle),
                                          y+p[0]*sin(angle)+p[1]*cos(angle),z+p[2]))


def table(x,y,z,w,d,h=.743,style="timber_light"):
    sheet=Mesh()
    sheet.box(x-w/2,x+w/2,y-d/2,y+d/2,z+h-.055,z+h,style)
    for a in (x-w/2+.098,x+w/2-.098):
        for v in (y-d/2+.075,y+d/2-.075):
            sheet.box(a-.034,a+.034,v-.034,v+.034,z,z+h-.051,"timber")
    for v in (y-d/2+.077,y+d/2-.077):
        sheet.box(x-w/2+.084,x+w/2-.084,v-.023,v+.024,z+h-.115,z+h-.047,"timber")
    return sheet


def book_storage(x,y,z,w=1.46,deep=.357,height=1.82,books=True):
    cabinet=Mesh()
    left,right=x-w/2,x+w/2
    front,back=y-deep/2,y+deep/2
    cabinet.box(left,right,front+.018,back-.029,z,z+.091,"timber")
    for side in (left,right-.045):
        cabinet.box(side,side+.044,front,back,z+.073,z+height,"timber_light")
    cabinet.box(left+.039,right-.039,back-.030,back,z+.079,z+height,"timber")
    cabinet.box(left,right,front-.017,back+.004,z+height-.047,z+height,"timber_light")
    for step in range(4):
        top=z+.113+step*(height-.22)/4
        cabinet.box(left+.037,right-.037,front+.018,back-.016,top-.034,top,"timber_light")
        if not books:
            cabinet.box(left+.048,right-.049,front+.002,front+.031,top+.021,top+(height-.22)/4-.021,"timber_light")
            cabinet.rod((right-.15,front-.015,top+.17),(right-.15,front+.014,top+.17),.022,"metal",7)
            continue
        xx=left+.082
        j=0
        while xx < right-.15:
            narrow=.050+.009*((j+step)%4)
            tall=.213+.023*((j*3+step)%5)
            cabinet.box(xx,xx+narrow,front+.038+(j%3)*.012,back-.047,top,top+tall,
                        ("paper","brick_light","timber_light","stone","fabric")[(j+2*step)%5])
            cabinet.box(xx+.002,xx+narrow-.002,front+.035+(j%3)*.012,front+.041+(j%3)*.012,
                        top+.024,top+.041,"trim")
            xx+=narrow+.014
            j+=1
    return cabinet


def screen(x,y,z,size=.67):
    device=Mesh()
    device.box(x-size*.49,x+size*.49,y-.027,y+.045,z+.155,z+.155+size*.565,"dark")
    device.box(x-size*.462,x+size*.462,y-.030,y-.024,z+.174,z+.137+size*.565,"glass")
    device.box(x-.045,x+.045,y-.003,y+.075,z+.035,z+.165,"metal")
    device.box(x-size*.21,x+size*.21,y-.10,y+.105,z,z+.033,"metal")
    return device


def laptop(x,y,z):
    device=Mesh()
    device.box(x-.181,x+.181,y-.129,y+.110,z,z+.018,"metal")
    device.box(x-.137,x+.136,y-.098,y+.087,z+.018,z+.025,"dark")
    device.beam((x-.180,y+.109,z+.019),(x-.180,y+.174,z+.232),.023,.028,"metal")
    device.beam((x+.180,y+.109,z+.019),(x+.180,y+.174,z+.232),.023,.028,"metal")
    device.extrude([(x-.176,y+.111,z+.028),(x+.176,y+.111,z+.028),
                    (x+.176,y+.174,z+.240),(x-.176,y+.174,z+.240)],(0,.019,.002),"glass")
    return device


def toilet(x,y,z):
    sanitary=Mesh()
    sanitary.box(x-.159,x+.159,y+.098,y+.338,z,z+.144,"trim")
    sanitary.box(x-.177,x+.177,y+.124,y+.341,z+.232,z+.738,"trim")
    rings=[(.06,.096,.095),(.238,.154,.206),(.385,.198,.255),(.457,.211,.269),
           (.462,.164,.218),(.326,.108,.140)]
    pts=[(x+rx*cos(tau*j/13),y+ry*sin(tau*j/13),z+h) for h,rx,ry in rings for j in range(13)]
    faces=[tuple(range(12,-1,-1)),tuple(range(65,78))]
    faces.extend((i*13+j,i*13+(j+1)%13,(i+1)*13+(j+1)%13,(i+1)*13+j)
                 for i in range(len(rings)-1) for j in range(13))
    sanitary.add(pts,faces,"trim")
    return sanitary


def basin(x,y,z):
    shape=Mesh()
    shape.box(x-.155,x+.155,y-.173,y+.169,z,z+.618,"trim")
    shape.box(x-.339,x+.339,y-.272,y+.264,z+.635,z+.812,"stone")
    shape.box(x-.280,x+.280,y-.227,y+.193,z+.808,z+.825,"paper")
    shape.box(x-.201,x+.201,y-.169,y+.165,z+.825,z+.834,"stone_dark")
    shape.rod((x,y+.185,z+.821),(x,y+.185,z+1.045),.019,"metal",9)
    shape.rod((x,y+.185,z+1.045),(x,y+.072,z+1.045),.017,"metal",9)
    return shape


def board(x,y,z,width=1.73):
    notes=Mesh()
    notes.box(x-width/2,x+width/2,y-.028,y+.029,z+1.04,z+2.04,"metal")
    notes.box(x-width/2+.048,x+width/2-.048,y-.040,y-.025,z+1.09,z+1.99,"paper")
    notes.box(x-width/2+.047,x+width/2-.047,y-.101,y-.025,z+1.02,z+1.059,"timber")
    for side in (-1,1):
        notes.box(x+side*(width/2-.12)-.030,x+side*(width/2-.12)+.030,y-.008,y+.043,z+.035,z+1.14,"metal")
    return notes


def furnish(building,level,z,room):
    room_id=room["id"]
    refs=ASSEMBLY_REFS if room_id=="L1-105" else SRC_PLAN
    lo,hi=room["u_m"]
    mid=(lo+hi)*.5
    span=hi-lo
    use=room["use"]
    def add(tag,geometry,role="furniture"):
        component=f"507-{room_id}-{tag}"
        building.add(component,geometry,role,refs,group=level,level=level,room=room_id,walk="obstacle")
        return component

    if room_id=="L1-105":
        for j,x in enumerate((25.85,27.68,29.51),1):
            add(f"JOINABLE-TABLE-{j:02}",table(x,6.14,z,1.81,1.12))
        add("MODERATOR-TABLE",table(30.67,6.14,z,.51,1.71))
        chair_centers=[]
        for col in range(8):
            x=25.10+col*.727
            chair_centers.extend([(x,5.065,0),(x,7.23,pi)])
        for row in range(2):
            for col in range(4):
                chair_centers.append((25.88+col*.865,8.39+row*.79,pi))
        for j,(x,y,direction) in enumerate(chair_centers,1):
            add(f"SEAT-{j:02}",chair(x,y,z,direction))
        frame=Mesh().box(31.78,31.815,5.40,7.80,z+1.27,z+2.63,"dark")
        frame.box(31.762,31.782,5.46,7.74,z+1.32,z+2.57,"glass")
        frame.box(31.77,31.846,6.41,6.70,z+2.66,z+2.74,"metal")
        frame.rod((31.787,6.55,z+2.699),(31.736,6.55,z+2.699),.027,"dark")
        add("DISPLAY-AND-CONFERENCE-CAMERA",frame,"equipment")
        for i,x in enumerate((25.68,27.51,29.31),1):
            v=6.11
            mic=Mesh().box(x-.09,x+.09,v-.06,v+.06,z+.743,z+.776,"metal")
            mic.rod((x,v,z+.769),(x,v+.017,z+.983),.012,"dark",8)
            mic.rod((x,v+.017,z+.983),(x,v-.034,z+.998),.022,"dark",8)
            add(f"CONFERENCE-MIC-{i}",mic,"equipment")
        add("MOVABLE-MEDIA-CABINET",book_storage(25.15,4.92,z,.92,.33,1.04,False),"equipment")
        return

    if use=="sanitary":
        part=Mesh()
        for x in (lo+.31,mid,hi-.32):
            part.box(x-.034,x+.034,7.18,9.56,z+.045,z+1.936,"timber_light")
        for x in (lo+.58,mid+.36):
            part.box(x,x+.75,7.18,7.24,z+.112,z+1.89,"trim")
            part.rod((x+.63,7.142,z+.998),(x+.63,7.198,z+.998),.017,"metal",8)
        add("TWO-CUBICLE-SCREENS",part,"equipment")
        add("WC-LEFT",toilet((lo+.32+mid)*.5,8.72,z),"equipment")
        add("WC-RIGHT",toilet((mid+hi-.32)*.5,8.72,z),"equipment")
        add("WASH-STATION",basin(hi-.75,5.65,z),"equipment")
        return

    if use in {"seminar","assembly"}:
        add("DISCUSSION-TABLE",table(mid,7.0,z,min(3.48,span-1.51),1.28))
        chairs=3 if span>5.6 else 2
        for index in range(chairs):
            x=mid+(index-(chairs-1)/2)*.66
            for side,angle in ((-1,0),(1,pi)):
                add(f"DISCUSSION-SEAT-{index+1}-{'S' if side<0 else 'N'}",chair(x,7.0+.97*side,z,angle))
        add("MOBILE-WRITING-BOARD",board(hi-1.02,8.94,z,min(1.58,span-1.80)),"equipment")
        add("TOP-DISPLAY",screen(mid+.35,7.22,z+.743,.58),"equipment")
        return

    if use=="waiting_reading":
        lounge=Mesh()
        for x in (lo+.42,hi-.86):
            lounge.box(x,x+.5,7.10,8.48,z,z+.111,"timber")
            lounge.box(x,x+.53,7.08,8.52,z+.111,z+.443,"timber_light")
            lounge.box(x-.011,x+.552,7.09,8.509,z+.414,z+.503,"fabric")
        add("WAITING-BENCHES",lounge)
        add("READING-LOW-SHELF",book_storage(mid,9.62,z,1.73,.354,1.02))
        add("SIDE-TABLE",table(mid,7.73,z,.93,.60,.56))
        return

    if use in {"reading","archive"}:
        add("TABLE-AND-ENGINEERING-DESK",table(mid,6.83,z,min(2.9,span-1.16),1.12))
        for j,x in enumerate((mid-.51,mid+.50),1):
            add(f"WORK-SEAT-{j}",chair(x,5.88,z))
        add("REFERENCE-SHELVING",book_storage(mid,9.54,z,min(span-.74,2.46),.40,1.88))
        scanner=Mesh().box(mid-.27,mid+.347,6.59,7.02,z+.744,z+.853,"metal")
        scanner.box(mid-.238,mid+.315,6.63,6.99,z+.854,z+.871,"paper")
        add("DOCUMENT-SCANNER",scanner,"equipment")
        if span>5.0:
            add("SECOND-REFERENCE-SHELF",book_storage(hi-.87,8.02,z,1.35,.36,1.44))
        return

    if use=="service":
        counter=book_storage(hi-1.04,8.30,z,1.88,.50,.96,False)
        counter.box(hi-1.99,hi-.102,8.03,8.59,z+.952,z+1.015,"stone")
        add("SUPPORT-COUNTER",counter,"equipment")
        add("UTILITY-BASIN",basin(lo+.64,8.21,z),"equipment")
        add("STORAGE",book_storage(mid,9.57,z,min(span-.94,1.73),.35,1.63,False))
        return

    units=2 if span>5.1 else 1
    for index in range(units):
        x=mid+(index-(units-1)/2)*1.85
        y=7.24+.18*index
        add(f"WORK-DESK-{index+1}",table(x,y,z,1.53,.74))
        add(f"WORK-CHAIR-{index+1}",chair(x,y+.711,z,pi))
        if index%2:
            add(f"LAPTOP-{index+1}",laptop(x+.247,y-.07,z+.743),"equipment")
        else:
            add(f"DESK-DISPLAY-{index+1}",screen(x+.215,y-.04,z+.743),"equipment")
        add(f"VISITOR-CHAIR-{index+1}",chair(x-.14,y-.691,z))
    add("OFFICE-BOOKCASE",book_storage(mid,9.61,z,min(span-.96,2.08),.36,1.80,use=="office"))
