"""Walkable dining programme, editable furniture and the photographed glass door details."""
from math import cos, pi, sin

from envelope_609 import ENTRY_X, L1, L2, PHOTO, UNKNOWN
from metric_geometry import Face, MeshBuffer, Port
from layout_609 import B1, B2


BANQUET = "K609-BANQUET-2026"
HALL = "K609-HALL-2017"
USE = "K609-USE"


def fixture(b, q, key, floor, room, role="furniture", source=USE, state=UNKNOWN, walk="obstacle"):
    return b.emit(key,key,q,role,(source,),state,floor,walk,room)


def separator(builder,key,level,a,b,z,door=None,w=1.36,ornate=False):
    f=Face(a,b)
    p=Port(door-w/2,door+w/2,z,z+2.245) if door is not None else None
    wall=f.wall(z,z+3.66,.14,[p] if p else [])
    builder.emit(key+"-partition",key+" partition",wall,"wall",(USE,),UNKNOWN,level,"obstacle")
    if not p:
        return
    q=MeshBuffer()
    for u in (p.left-.055,p.right-.026):
        f.band(q,u,u+.071,z,p.head+.076,-.051,.18,"panelling" if ornate else "frame")
    f.band(q,p.left-.063,p.right+.062,p.head-.047,p.head+.076,-.052,.177,"panelling" if ornate else "frame")
    if not ornate:
        f.band(q,p.left+.037,p.left+.091,z+.032,p.head-.052,.13,1.136,"panelling")
    f.band(q,p.left+.041,p.left+.100,z+.032,z+2.19,.13,.198,"panelling")
    f.band(q,p.left+.039,p.left+.102,z+.032,z+2.19,1.072,1.139,"panelling")
    f.band(q,p.left+.033,p.left+.094,z+.041,z+.288,.17,1.1,"panelling")
    f.band(q,p.left+.057,p.left+.078,z+.283,z+1.987,.195,1.07,"glass_light")
    f.band(q,p.left+.033,p.left+.094,z+1.962,p.head-.052,.169,1.109,"panelling")
    f.band(q,p.left+.047,p.left+.094,z+1.01,z+1.055,1.01,1.153,"iron")
    if ornate:
        # Keep the central S uninterrupted between its two curled ends.
        spine=[(.585,.740),(.506,.801),(.428,.950),(.381,1.105),(.386,1.243),
               (.450,1.381),(.536,1.490),(.647,1.577),(.775,1.626),(.885,1.594),
               (.946,1.505),(.939,1.418),(.890,1.367),(.824,1.369),(.798,1.411)]
        for depth in (.049,.086):
            q.tube([f.p(p.left+depth,z+h,v) for v,h in spine],.0075,"post",8)
        for station,z0,rx,rz,direction in ((.675,.459,.179,.279,1),(.388,1.747,.159,.174,-1),
                                         (.885,1.826,.117,.102,1),(.364,.587,.118,.136,-1)):
            pts=[]
            for n in range(59):
                step=n/58
                a0=3.17*pi*step*direction
                y=station+rx*(1-step)*cos(a0)
                h=z+z0+rz*(1-step)*sin(a0)
                pts.append((y,h))
            for depth in (.049,.086):
                q.tube([f.p(p.left+depth,h,y) for y,h in pts],.0065,"post",8)
    builder.emit(key+"-door-open-with-glass-and-hardware",key+" door",q,"door",
                 (BANQUET if ornate else USE,),PHOTO if ornate else UNKNOWN,level,"obstacle")


def diner_chair(buf, x,y,z,angle=0.,upholstered=False):
    q=MeshBuffer()
    q.cushion(0,0,z+.42,z+.485,.47,.49,.063,"fabric" if upholstered else "lining")
    for xx in (-.172,.172):
        for yy in (-.177,.177):
            q.tube([(xx*1.08,yy*1.13,z+.014),(xx,yy,z+.444)],.022,"post",8)
    for x0 in (-.163,.163):
        q.tube([(x0,-.16,z+.431),(x0*1.14,-.263,z+.94)],.021,"post",8)
    q.box(-.215,.215,-.264,-.222,z+.635,z+.910,"fabric_shadow" if upholstered else "lining")
    a,b=cos(angle),sin(angle)
    buf.merge(q,lambda u,v,h:(x+u*a-v*b,y+u*b+v*a,h))


def square_table(q,x,y,z,depth=1.14,width=1.29):
    q.box(x-width/2,x+width/2,y-depth/2,y+depth/2,z+.748,z+.794,"lining")
    q.box(x-width/2+.022,x+width/2-.022,y-depth/2+.016,y+depth/2-.016,z+.704,z+.751,"panelling")
    for sx in (-1,1):
        for sy in (-1,1):
            c=x+(width/2-.083)*sx
            d=y+(depth/2-.086)*sy
            q.box(c-.027,c+.027,d-.027,d+.027,z+.012,z+.747,"iron")
            q.box(c-.035,c+.035,d-.035,d+.035,z,z+.053,"frame")


def booth(q,x,y,z,sign):
    a=min(y,y+sign*.580)
    c=max(y,y+sign*.580)
    q.box(x-.73,x+.73,a+.022,c-.020,z+.016,z+.433,"post")
    q.cushion(x,(a+c)/2,z+.419,z+.486,1.48,.574,.074,"fabric")
    outer=y+sign*.495
    q.cushion(x,outer,z+.462,z+1.05,1.52,.168,.071,"fabric_shadow")
    q.box(x-.735,x+.733,outer-.018,outer+.018,z+.60,z+1.013,"fabric")


def place_setting(q,x,y,z,glass=True):
    q.lathe(x,y,[(z,.081),(z+.013,.096),(z+.025,.094),(z+.032,.065)],"ceramic",22)
    q.circle(x+.096,y+.105,z,z+.025,.034,"stone_light",18)
    q.tube([(x+.118,y-.074,z+.017),(x+.118,y+.068,z+.019)],.010,"frame",7)
    if glass:
        q.lathe(x-.121,y+.138,[(z,.028),(z+.009,.029),(z+.052,.010),(z+.069,.013),
                              (z+.10,.033),(z+.144,.034),(z+.153,.029)],"glass_mid",18)


def banquet_table(q,x,y,z,capacity=8,rot=0.):
    q.lathe(x,y,[(z,.30),(z+.08,.36),(z+.16,.24),(z+.27,.18),(z+.69,.17),
                 (z+.74,.32)],"panelling",32)
    q.lathe(x,y,[(z+.750,1.04),(z+.775,1.09),(z+.800,1.105),(z+.819,1.092)],"linen",54)
    q.lathe(x,y,[(z+.824,.535),(z+.852,.548),(z+.869,.540)],"glass_mid",40)
    for i in range(capacity):
        t=rot+2*pi*i/capacity
        c,s=cos(t),sin(t)
        diner_chair(q,x+1.29*c,y+1.29*s,z,t+pi/2,True)
        place_setting(q,x+.89*c,y+.89*s,z+.819)


def crown_lamps(q,places,z,h=3.38):
    for x,y in places:
        top=z+h
        q.box(x-1.19,x+1.19,y-.78,y+.78,top-.030,top+.04,"lining")
        for k in (-1,1):
            q.box(x-1.23,x+1.23,y+k*.77-.024,y+k*.77+.024,top-.07,top-.017,"panelling")
            q.box(x+k*1.19-.022,x+k*1.19+.024,y-.77,y+.77,top-.071,top-.014,"panelling")
        q.lathe(x,y,[(top-.207,.280),(top-.182,.405),(top-.115,.447),(top-.053,.43)],"ivory",38)
        q.lathe(x,y,[(top-.219,.27),(top-.207,.305),(top-.201,.324)],"light",38)


def buffet_counter(q,x0,x1,y,z):
    q.box(x0,x1,y-.34,y+.36,z+.02,z+.96,"stone_dark")
    q.box(x0-.04,x1+.04,y-.396,y+.416,z+.953,z+1.026,"stone_light")
    for i in range(max(1,int((x1-x0-.25)/.53))):
        a=x0+.22+i*.54
        if a+.40>x1:
            continue
        q.box(a,a+.35,y-.125,y+.175,z+1.017,z+1.057,"iron")
        q.box(a+.014,a+.336,y-.104,y+.155,z+1.055,z+1.093,"stone_dark")
    for x in (x0+.18,x0+(x1-x0)/2,x1-.188):
        q.tube([(x,y-.29,z+1.025),(x,y-.29,z+1.425)],.021,"post",10)
    q.box(x0+.14,x1-.14,y-.295,y-.274,z+1.22,z+1.43,"glass_light")
    q.box(x0+.12,x1-.12,y-.32,y+.05,z+1.421,z+1.458,"frame")


def pleated_drapes(buf, x0,x1, y, lower,upper):
    # Lamp and drapery seen in the 2026 banquet room photo.
    n=max(16,round((x1-x0)/.039))
    points=[]
    for k in range(4):
        for i in range(n+1):
            t=i/n
            x=x0+(x1-x0)*t
            fold=cos(i*(2*pi/5))
            hi=(lower,lower+.056,upper-.045,upper)[k]
            points.append((x,y+fold*((.055,.059,.045,.033)[k]),hi))
    faces=[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i)
           for j in range(3) for i in range(n)]
    buf.add(points,faces,"fabric_shadow",True)
    for x in (x0-.022,x1+.023):
        buf.tube([(x,y-.049,lower),(x,y-.050,upper)],.011,"panelling",8)
    buf.box(x0-.038,x1+.038,y-.06,y+.058,upper+.007,upper+.092,"lining")


def service_kitchen(q,z):
    for m,x in enumerate((31.6,36.5,40.7)):
        y=25.9
        q.box(x-1.68,x+1.69,y-.53,y+.58,z+.091,z+.92,"equipment")
        q.box(x-1.73,x+1.735,y-.59,y+.59,z+.92,z+.986,"ceramic")
        hot=m!=1
        if hot:
            for i in range(4):
                a=x-1.29+i*.82
                q.lathe(a,y,[(z+.988,.14),(z+1.004,.20),(z+1.03,.21),
                                   (z+1.043,.12)],"iron",20)
                q.tube([(a,y-.551,z+.58),(a,y-.592,z+.58)],.029,"frame",10)
            q.box(x-1.81,x+1.8,y-.64,y+.65,z+2.039,z+2.198,"equipment")
            q.box(x-1.70,x+1.7,y-.55,y+.60,z+2.186,z+2.382,"stone")
            q.box(x-.37,x+.39,y-.29,y+.39,z+2.372,z+3.39,"iron")
        else:
            for a in (x-.71,x+.70):
                q.box(a-.48,a+.43,y-.406,y+.398,z+.985,z+1.004,"iron")
                q.tube([(a,y+.285,z+1.005),(a,y+.285,z+1.264),
                        (a,y+.112,z+1.264),(a,y+.002,z+1.178)],.024,"iron",12)
    for x in (32.35,34.07):
        y=18.64
        q.box(x-.54,x+.54,y-.34,y+.34,z+.009,z+1.97,"equipment")
        for k in (0,1):
            h=z+.15+0.845*k
            q.box(x-.467,x+.473,y-.37,y-.329,h,h+.74,"iron")
            q.box(x-.37,x+.29,y-.382,y-.35,h+.64,h+.67,"frame")
            q.tube([(x+.40,y-.403,h+.223),(x+.40,y-.403,h+.522)],.021,"lining",10)
    square_table(q,34.4,21.5,z,1.14,3.03)
    square_table(q,39.65,21.45,z,1.14,3.28)


def cabinets(q, x,y,z,size=1.48,rows=5):
    for col in (-1,1):
        u=x+col*(size-.053)/2
        q.box(u-.021,u+.021,y-.36,y+.35,z+.018,z+1.93,"frame")
        q.box(u-.04,u+.04,y-.385,y+.378,z,z+.058,"iron")
    for j in range(rows):
        h=z+.31+j*.34
        q.box(x-size/2,x+size/2,y-.346,y+.34,h,h+.035,"stone")
        for i in range(3):
            a=x-.48+i*.45
            q.box(a,a+.36,y-.26,y+.236,h+.035,h+.23,"lining")
            q.box(a-.007,a+.36,y-.267,y-.251,h+.19,h+.219,"joint")


def toilet_fit(q,x,y,z):
    q.cushion(x,y,z+.004,z+.32,.38,.58,.14,"ceramic")
    q.lathe(x,y-.065,[(z+.303,.206),(z+.377,.242),(z+.412,.197)],"ceramic",24)
    q.box(x-.188,x+.188,y+.148,y+.379,z+.429,z+.784,"ceramic")
    q.box(x-.179,x+.178,y+.139,y+.377,z+.784,z+.824,"lining")


def define(builder):
    rooms = (
        ("L1-ENTRY",L1,"首层前台与等候","reception",(29.13,-4.86,56.87,4.66),USE),
        ("L1-WEST",L1,"西翼大众就餐厅","dining",(.27,.24,28.71,13.73),HALL),
        ("L1-SERVE",L1,"主厅明档与散座","dining",(29.21,4.67,48.56,17.45),USE),
        ("L1-KITCHEN",L1,"热厨、洗切备料","kitchen",(29.21,17.90,45.38,28.44),USE),
        ("L1-WC",L1,"首层盥洗","sanitary",(49.07,22.02,52.57,28.44),USE),
        ("L1-DRY",L1,"首层物品整理与存放","storage",(52.88,21.96,56.77,28.44),USE),
        ("L2-LAKE",L2,"湖畔弧窗包间","dining",(.32,.23,13.14,13.72),BANQUET),
        ("L2-WEST",L2,"西翼团聚用餐厅","dining",(13.58,.25,28.68,13.66),BANQUET),
        ("L2-SOUTH",L2,"二层茶叙厅","dining",(29.22,-4.75,49.03,4.66),USE),
        ("L2-STAFF",L2,"二层茶具与备餐间","equipment",(49.41,-4.75,56.82,4.66),USE),
        ("L2-NW",L2,"北侧聚餐包间","dining",(29.22,20.34,42.09,28.49),BANQUET),
        ("L2-NE",L2,"东侧宴席包间","dining",(42.41,20.34,56.72,28.49),BANQUET),
    )
    for key,level,name,use,rect,source in rooms:
        builder.room(key,level,name,use,rect,"documented_use_approximate_location" if source in {HALL,BANQUET} else UNKNOWN)
    for level,z in ((L1,B1),(L2,B2)):
        separator(builder,level+"-west-wing-join",level,(28.98,0.22),(28.98,13.76),z,6.40,2.46)
    separator(builder,"L1-kitchen-front",L1,(29.20,17.74),(45.54,17.74),B1,13.84,1.51)
    separator(builder,"L1-kitchen-side",L1,(45.57,17.76),(45.57,28.52),B1)
    separator(builder,"L1-wash-lobby",L1,(48.89,21.87),(56.79,21.87),B1,1.91,1.18)
    # Make the store also accessible from the staff cross hall.
    separator(builder,"L1-dry-partition",L1,(52.68,22.01),(52.68,28.52),B1,1.77,1.13)
    separator(builder,"L2-lake-room-colonial-glass-door",L2,(13.33,.228),(13.33,13.72),B2,6.285,1.27,True)
    separator(builder,"L2-south-tea",L2,(29.18,4.80),(56.81,4.80),B2,11.73,1.47,False)
    separator(builder,"L2-tea-store",L2,(49.22,-4.78),(49.22,4.64),B2,6.15,1.33)
    separator(builder,"L2-north-banquets",L2,(29.18,20.20),(42.20,20.20),B2,6.07,1.37,True)
    separator(builder,"L2-north-private",L2,(42.20,20.20),(56.77,20.20),B2,5.75,1.46,True)
    separator(builder,"L2-north-wall-cross",L2,(42.23,20.33),(42.23,28.60),B2)


def fit(builder):
    q=MeshBuffer()
    for x in (2.8,6.4,10.0,13.6,17.2,20.8,24.4):
        booth(q,x,1.33,B1,-1)
        booth(q,x,12.56,B1,1)
        for y in (2.53,11.31):
            square_table(q,x,y,B1,1.18,1.43)
            diner_chair(q,x,y+(.89 if y<5 else -.89),B1,pi if y<5 else 0)
        square_table(q,x,9.08,B1,1.17,1.46)
        for a in (-.40,.40):
            diner_chair(q,x+a,8.27,B1,0)
    for x in (4.5,10.2,15.9,21.6,26.3):
        q.box(x-.59,x+.59,8.0,8.31,B1+.013,B1+.79,"panelling")
        q.box(x-.636,x+.636,7.95,8.35,B1+.769,B1+.832,"stone_light")
    fixture(builder,q,"ground-west-booths-and-loose-chair-dining",L1,"L1-WEST",source=HALL,state=PHOTO)
    q=MeshBuffer()
    crown_lamps(q,[(x,6.27) for x in (4.9,11.05,17.2,23.35)],B1,3.50)
    for y in (.73,12.97):
        q.box(1.15,28.08,y-.057,y+.057,B1+3.273,B1+3.378,"lining")
        for x in (2.05,5.50,8.95,12.4,15.85,19.3,22.75,26.2):
            q.circle(x,y+.3,B1+3.349,B1+3.369,.088,"light",19)
    fixture(builder,q,"ground-west-ceiling-coves-and-crown-lamps",L1,"L1-WEST","lighting",HALL,PHOTO,"ignore")
    q=MeshBuffer()
    buffet_counter(q,33.12,39.40,-1.19,B1)
    for x in (33.35,36.49):
        q.cushion(x,2.96,B1+.08,B1+.50,2.23,.68,.10,"fabric")
        q.cushion(x,3.24,B1+.47,B1+.938,2.37,.213,.085,"fabric_shadow")
    q.box(48.16,48.74,.62,1.71,B1+.011,B1+1.32,"panelling")
    q.box(48.117,48.17,.66,1.67,B1+.49,B1+1.22,"ivory")
    fixture(builder,q,"lobby-host-Counter-benches-menu-plaque",L1,"L1-ENTRY")
    q=MeshBuffer()
    buffet_counter(q,30.27,41.09,15.34,B1)
    buffet_counter(q,44.65,46.11,15.34,B1)
    for x in (31.34,34.36,37.38,40.4):
        square_table(q,x,11.48,B1,1.40,1.42)
        diner_chair(q,x,10.51,B1,0)
        diner_chair(q,x,12.42,B1,pi)
    fixture(builder,q,"main-hall-glass-serve-counter-and-tables",L1,"L1-SERVE")
    q=MeshBuffer()
    service_kitchen(q,B1)
    fixture(builder,q,"kitchen-twin-hot-work-lines-sinks-steamers",L1,"L1-KITCHEN","equipment")
    q=MeshBuffer()
    toilet_fit(q,51.57,26.82,B1)
    q.box(49.54,50.7,26.18,26.71,B1+.025,B1+.837,"ivory")
    q.lathe(50.16,26.44,[(B1+.81,.198),(B1+.924,.229),(B1+.951,.223)],"ceramic",22)
    q.tube([(50.13,26.66,B1+.937),(50.13,26.66,B1+1.09),(50.13,26.44,B1+1.08)],.024,"iron",10)
    fixture(builder,q,"washroom-basin-and-toilet",L1,"L1-WC","equipment")
    q=MeshBuffer()
    cabinets(q,54.1,25.55,B1,1.68)
    cabinets(q,55.90,25.55,B1,1.44)
    fixture(builder,q,"dry-store-hinged-open-catering-racks",L1,"L1-DRY","equipment")
    q=MeshBuffer()
    banquet_table(q,4.43,9.65,B2,8,.28)
    banquet_table(q,9.94,9.65,B2,8,.66)
    q.lathe(8.129,10.29,[(B2,.232),(B2+.06,.24),(B2+.10,.19),
                        (B2+3.457,.19),(B2+3.502,.208)],"panelling",34)
    q.lathe(8.13,10.29,[(B2+1.17,.192),(B2+1.185,.195)],"stone_light",34)
    fixture(builder,q,"arc-banquet-tables-round-column-and-silver-ring",L2,"L2-LAKE",source=BANQUET,state=PHOTO)
    q=MeshBuffer()
    top=B2+3.468
    q.box(.31,13.15,.24,12.87,top+.005,top+.063,"lining")
    for x,y in ((2.9,3.21),(3.2,10.02),(9.79,3.21),(9.83,9.97)):
        q.box(x-.049,x+.048,y-.046,y+.045,top+.061,B2+3.631,"iron")
    pleated_drapes(q,.40,1.09,12.72,B2+.548,B2+3.391)
    pleated_drapes(q,11.52,12.15,12.77,B2+.548,B2+3.391)
    q.box(5.17,6.75,10.51,11.27,top-.047,top+.023,"lining")
    q.box(5.27,6.65,10.604,11.18,top-.052,top-.043,"frame")
    for j in range(12):
        y=10.625+j*.043
        q.box(5.28,6.64,y,y+.022,top-.061,top-.039,"stone_light")
    for x,y in ((3.2,8.05),(4.6,12.05),(9.1,8.6),(10.6,11.75)):
        q.circle(x,y,top-.041,top-.004,.093,"stone",22)
        q.circle(x,y,top-.044,top-.031,.071,"light",22)
    fixture(builder,q,"arc-banquet-drapery-cassette-and-supply-grille",L2,"L2-LAKE","lighting",
            BANQUET,PHOTO,"ignore")
    q=MeshBuffer()
    for x in (16.45,21.31,25.89):
        banquet_table(q,x,10.08,B2,8,x*.04)
    for x in (17.9,24.7):
        banquet_table(q,x,2.79,B2,8,.25)
    fixture(builder,q,"west-banquet-round-tables-place-settings-and-chairs",L2,"L2-WEST",source=BANQUET,state=PHOTO)
    q=MeshBuffer()
    crown_lamps(q,[(x,9.44) for x in (16.45,21.31,25.89)],B2,3.60)
    fixture(builder,q,"lake-banquet-coved-lights-and-trim",L2,"L2-LAKE","lighting",BANQUET,PHOTO,"ignore")
    for key,positions in (("L2-SOUTH",[(33.4,1.42),(43.72,-.87)]),
                          ("L2-NW",[(33.46,24.02),(39.10,24.04)]),
                          ("L2-NE",[(46.52,24.19),(53.7,24.2)])):
        q=MeshBuffer()
        for x,y in positions:
            banquet_table(q,x,y,B2,8,.33)
        fixture(builder,q,key+"-round-dining-furniture-crockery",L2,key)
    q=MeshBuffer()
    cabinets(q,54.42,-2.9,B2,2.06)
    square_table(q,52.27,-1.32,B2,.98,2.65)
    buffet_counter(q,52.89,55.57,.81,B2)
    fixture(builder,q,"upper-tea-staging-plate-cabinet-prep-and-trolley",L2,"L2-STAFF","equipment")


def circulation(builder):
    trunk=[(ENTRY_X,-4.68),(ENTRY_X,-2.84),(ENTRY_X,1.37),(ENTRY_X,6.64)]
    def path(key,lv,z,xy):
        builder.path(key,lv,[(*p,z) for p in xy],.198)
    path("L1-west-dining-central-corridor",L1,B1,
         trunk+[(38.37,6.61),(30.3,6.64),(28.61,6.64),(24.9,6.52),(10.4,6.45),(2.1,6.45)])
    path("L1-front-desk-and-serve-approach",L1,B1,
         [(ENTRY_X,.55),(ENTRY_X,6.62),(42.68,9.13),(42.45,13.32),(43.04,16.75)])
    path("L1-kitchen-service-door-to-prep",L1,B1,
         [(43.04,16.75),(43.02,18.38),(43.19,20.15),(43.18,23.59),(42.94,24.82)])
    path("L1-wash-and-stock-cross-hall",L1,B1,
         [(43.32,6.64),(47.43,7.42),(47.43,11.0),(47.43,18.70),(47.74,20.67),
          (50.80,20.67),(50.80,22.44),(50.81,23.79),(53.23,23.79),(54.20,23.81)])
    path("L2-west-banquet-and-lake-arc",L2,B2,
         [(51.2,8.56),(46.89,7.30),(39.47,7.0),(29.32,6.64),(28.60,6.64),(13.65,6.52),
          (12.73,6.52),(8.08,6.48),(2.46,6.49)])
    path("L2-tea-lounge-and-service",L2,B2,
         [(46.88,7.32),(40.91,6.20),(40.89,4.11),(39.98,2.65),(39.98,.63),
          (46.97,1.31),(48.6,1.36),(50.02,1.36),(51.50,1.36)])
    path("L2-north-paired-banquet-access",L2,B2,
         [(46.68,7.28),(46.66,16.37),(46.70,18.95),(48.0,18.95),(48.02,21.07),(48.02,21.41)])
    path("L2-northwest-banquet-door",L2,B2,
         [(46.70,18.95),(42.70,18.92),(35.26,18.90),(35.26,20.79),(35.22,21.54)])
