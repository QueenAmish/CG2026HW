"""Room partitions and separately editable dining and service equipment."""

import math


def bench(g,x0,x1,y0,y1,z,height=.90,material="metal"):
    g.box(x0,x1,y0,y1,z+height-.066,z+height,material)
    for x in (x0+.06,x1-.06):
        for y in (y0+.06,y1-.06):
            g.columns(x,y,z,z+height-.054,.034,material,10)
    g.box(x0+.06,x1-.06,y0+.04,y1-.04,z+.25,z+.28,material)


def chair(g,x,y,z,angle,kind):
    fresh=type(g)()
    for a in (-.172,.172):
        for c in (-.166,.165):
            fresh.tube((a*1.10,c*1.10,z),(a,c,z+.434),.016,"metal" if kind=="terrace" else "wood",8)
    fresh.box(-.206,.206,-.205,.195,z+.419,z+.471,"seat")
    for a in (-.174,.174):
        fresh.tube((a,.158,z+.42),(a,.225,z+.833),.019,"metal" if kind=="terrace" else "wood",10)
    if kind=="terrace":
        for k in range(5):
            a=(k-2)*.08
            fresh.box(a-.026,a+.026,.181,.220,z+.548,z+.799,"seat")
        fresh.box(-.215,.215,.183,.226,z+.789,z+.837,"seat")
        for a in (-.215,.215):
            fresh.tube((a,-.155,z+.612),(a,.17,z+.65),.015,"metal",8)
            fresh.tube((a,-.154,z+.465),(a,-.155,z+.612),.014,"metal",8)
    else:
        fresh.box(-.204,.204,.180,.234,z+.681,z+.822,"wood")
    fresh.rotate_shift(angle,x,y)
    off=len(g.vertices)
    g.vertices.extend(fresh.vertices)
    g.faces.extend(tuple(i+off for i in face) for face in fresh.faces)
    g.surfaces.extend(fresh.surfaces)


def dining_set(b,Geometry,key,room,location,style="standard",chairs=4):
    x,y,z=location
    g=Geometry()
    if style in ("terrace","round","meeting"):
        radius={"terrace":.54,"round":.64,"meeting":.83}[style]
        g.columns(x,y,z+.711,z+.766,radius,"wood",36)
        g.columns(x,y,z+.062,z+.715,.048,"metal")
        g.columns(x,y,z,z+.071,.118,"metal",16,.086)
        for angle in (0,math.pi/2,math.pi,math.pi*1.5):
            px=x+radius*.8*math.cos(angle)
            py=y+radius*.8*math.sin(angle)
            g.tube((x,y,z+.075),(px,py,z+.038),.022,"metal",10)
            g.columns(px,py,z,z+.036,.034,"metal",10,.024)
        for index in range(chairs):
            a=math.tau*index/chairs
            r=radius+.28
            chair(g,x+r*math.cos(a),y+r*math.sin(a),z,a-math.pi/2,style)
        if style=="meeting":
            g.columns(x,y,z+.769,z+.778,.29,"ceramic",24)
            g.columns(x,y,z+.778,z+.812,.238,"trim",24)
    else:
        large=chairs>4
        w,h=(.97,.40) if large else (.64,.388)
        g.box(x-w,x+w,y-h,y+h,z+.709,z+.763,"wood")
        for a in (-w+.08,w-.08):
            for c in (-h+.058,h-.058):
                g.columns(x+a,y+c,z,z+.717,.027,"metal",10)
        for dr,a in ((-1,0.),(1,math.pi)):
            for step in range(chairs//2):
                offset=(step-(chairs//2-1)/2)*(.59 if large else .62)
                chair(g,x+offset,y+dr*(h+.26),z,a,style)
    site=room=="PATIO"
    opts={"state":"photo_estimated","sources":("347-ZWC-2019-PHOTO","347-XB","347-DESIGN")} if site else {}
    b.mesh(key,g,"furniture","site" if site else room[:2],
           "" if site else room[:2],walk="obstacle",room="" if site else room,bevel=.008,**opts)
    b.register_seats(room,chairs)


def front_counter(g,x0,x1,y0,y1,z,type_):
    g.box(x0+.07,x1-.07,y0+.07,y1-.07,z,z+.09,"metal")
    g.box(x0,x1,y0,y1,z+.09,z+.90,"wood" if type_=="coffee" else "tile")
    g.box(x0-.03,x1+.03,y0-.04,y1+.04,z+.895,z+.96,"trim")
    for j in range(1,max(2,int((x1-x0)/.45))):
        xx=x0+j*(x1-x0)/max(2,int((x1-x0)/.45))
        g.box(xx-.009,xx+.009,y0-.024,y0,z+.13,z+.877,"wood" if type_=="coffee" else "metal")


def cash_reader(g,x,y,z):
    g.box(x-.13,x+.13,y-.12,y+.125,z,z+.085,"metal")
    g.box(x-.085,x+.085,y-.082,y+.056,z+.085,z+.146,"frame")
    g.box(x-.07,x+.07,y-.074,y+.046,z+.146,z+.155,"glass")
    g.box(x-.14,x+.14,y-.177,y-.043,z+.155,z+.163,"trim")


def dishes(g,x,y,z):
    for i in range(6):
        g.columns(x,y,z+.014*i,z+.014*i+.015,.114,"ceramic",20)
    for add in (-.135,.135):
        g.columns(x+add,y+.142,z,z+.08,.041,"ceramic",12,.053)


def show_case(g,x0,x1,y0,y1,z):
    for x in (x0,x1):
        for y in (y0,y1):
            g.columns(x,y,z,z+.45,.019,"metal",12)
    g.box(x0,x1,y0,y1,z+.424,z+.441,"clear")
    g.box(x0,x1,y0-.007,y0+.007,z+.034,z+.429,"glass")
    for frac in (.22,.39):
        g.box(x0+.024,x1-.024,y0+.013,y1-.013,z+frac-.008,z+frac,"clear")
        for i in range(5):
            x=x0+(x1-x0)*(i+1)/6
            g.columns(x,(y0+y1)/2,z+frac,z+frac+.033,.059,"wood",10,.045)


def coffee_counter(b,Geometry,room,x0,x1,y,z):
    g=Geometry()
    front_counter(g,x0,x1,y,y+.82,z,"coffee")
    show_case(g,x0+.26,x0+2.45,y+.04,y+.67,z+.96)
    cash_reader(g,x1-.57,y+.44,z+.96)
    x,y0=x1-2.10,y+.484
    g.box(x-.39,x+.36,y0-.221,y0+.231,z+.96,z+1.11,"metal")
    g.box(x-.38,x+.38,y0-.15,y0+.212,z+1.11,z+1.54,"metal")
    g.box(x-.32,x+.33,y0-.213,y0-.148,z+1.34,z+1.48,"frame")
    for offset in (-.22,.22):
        g.columns(x+offset,y0-.211,z+1.23,z+1.36,.075,"metal")
        g.tube((x+offset,y0-.211,z+1.246),(x+offset,y0-.376,z+1.246),.019,"frame",8)
        g.columns(x+offset,y0-.206,z+1.109,z+1.225,.049,"ceramic",12,.061)
    for i in range(5):
        dishes(g,x0+2.73+.25*i,y+.43,z+.96)
    b.mesh(f"{room}-PASTRY-ESPRESSO",g,"equipment",room[:2],room[:2],room=room,
           walk="obstacle",bevel=.008,sources=("347-ZWC-2019","347-CAFE-2017","347-DESIGN"))


def cafe_display(b,Geometry,z):
    g=Geometry()
    x0,y0=-19.82,8.59
    bay=.58
    width=bay*9
    for row in range(5):
        for col in range(9):
            x=x0+col*bay
            h=z+.078+row*.52
            if row<3 and col in (1,2,3,6,7,8):
                continue
            for xx in (x,x+bay-.028):
                g.box(xx,xx+.028,y0,y0+.222,h,h+.52,"frame")
            for hh in (h,h+.493):
                g.box(x,x+bay,y0,y0+.222,hh,hh+.027,"frame")
            g.box(x+.035,x+bay-.035,y0+.006,y0+.033,h+.035,h+.48,"recess")
            for r in range(3):
                for c in range(4):
                    center_x=x+.096+(c+.1*(r%2))*.129
                    center_z=h+.092+r*.127
                    g.tube((center_x,y0+.059,center_z),(center_x,y0+.177,center_z),.058,
                           ("trim","wood","leaf")[(row+col)%3],10,top_radius=.037)
    g.box(x0-.018,x0+width+.018,y0-.023,y0+.25,z,z+.075,"wood")
    for k in range(5):
        x=-18.84+k*1.21
        g.box(x,x+1.16,13.11,13.17,z+1.98,z+2.49,"sign")
        for j in range(6):
            g.box(x+.091,x+.64-(j%2)*.18,13.095,13.109,z+2.39-j*.050,z+2.403-j*.050,"trim")
        g.columns(x+.90,13.096,z+2.16,z+2.18,.074,"wood",12)
    g.box(-20.0,-14.6,8.52,8.68,z+2.69,z+2.777,"metal")
    for i in range(6):
        g.box(-19.87,-14.72,8.525+.020*i,8.538+.020*i,z+2.672,z+2.690,"frame")
    b.mesh("L1-CAFE-PRODUCE-DISPLAY",g,"equipment","L1","L1",room="L1-CAFE",walk="obstacle",
           bevel=.005,sources=("347-CAFE-2020-PHOTO","347-DESIGN"),state="photo_estimated")

def serve_counter(b,Geometry,room,x0,x1,y,z):
    g=Geometry()
    front_counter(g,x0,x1,y,y+.84,z,"canteen")
    for index in range(int((x1-x0-.42)/.43)):
        x=x0+.23+.43*index
        g.box(x,x+.35,y+.16,y+.59,z+.960,z+.977,"frame")
        for offset in (0,.34):
            g.box(x+offset,x+offset+.017,y+.159,y+.59,z+.977,z+1.014,"metal")
        for yy in (y+.160,y+.576):
            g.box(x,x+.35,yy,yy+.014,z+.977,z+1.014,"metal")
        g.columns(x+.176,y+.376,z+.977,z+1.03,.105,"ceramic",12,.084)
    for x in (x0+.10,(x0+x1)/2,x1-.10):
        g.columns(x,y+.13,z+.962,z+1.48,.022,"metal",10)
    g.box(x0+.08,x1-.08,y+.126,y+.155,z+1.225,z+1.48,"glass")
    g.box(x0+.07,x1-.07,y+.13,y+.43,z+1.48,z+1.508,"clear")
    cash_reader(g,x1-.43,y+.42,z+.964)
    b.mesh(f"{room}-SERVICE-LINE",g,"equipment",room[:2],room[:2],room=room,
           walk="obstacle",bevel=.008,sources=("347-ZWC-2019","347-TW-2018","347-DESIGN"))


def shelf(g,x0,x1,y0,y1,z):
    for x in (x0+.03,x1-.03):
        for y in (y0+.05,y1-.05):
            g.columns(x,y,z,z+1.94,.025,"metal",8)
    for m,h in enumerate((.15,.52,.89,1.26,1.63)):
        g.box(x0,x1,y0,y1,z+h,z+h+.043,"metal")
        for i in range(3):
            size=(y1-y0)*(.48 if i%2 else .62)
            xx=x0+(i+.5)*(x1-x0)/3
            yy=(y0+y1)/2
            g.box(xx-.15,xx+.15,yy-size/2,yy+size/2,z+h+.043,z+h+.233,"wood" if m<3 else "trim")
            g.box(xx-.156,xx+.156,yy-size/2-.006,yy+size/2+.006,z+h+.207,z+h+.238,"trim")


def sink(g,x0,x1,y0,y1,z,bowls=2):
    # Flat rims and empty recesses are separate solids.
    for x in (x0+.06,x1-.06):
        for y in (y0+.06,y1-.06):
            g.columns(x,y,z,z+.86,.032,"metal",8)
    g.box(x0+.07,x1-.07,y0+.05,y1-.05,z+.22,z+.256,"metal")
    g.box(x0,x1,y0,y0+.112,z+.858,z+.900,"metal")
    g.box(x0,x1,y1-.103,y1,z+.858,z+.900,"metal")
    cursor=x0
    for index in range(bowls):
        span=(x1-x0)*.76/bowls
        sx=x0+(x1-x0)*.08+span*index
        xx=sx+span*.5
        end=sx+span*.73
        g.box(cursor,sx,y0+.112,y1-.103,z+.858,z+.900,"metal")
        for left,right in ((sx,sx+.025),(end-.025,end)):
            g.box(left,right,y0+.112,y1-.103,z+.677,z+.902,"metal")
        g.box(sx+.025,end-.025,y0+.112,y0+.139,z+.677,z+.900,"metal")
        g.box(sx+.025,end-.025,y1-.13,y1-.103,z+.677,z+.900,"metal")
        g.box(sx+.025,end-.025,y0+.139,y1-.130,z+.665,z+.684,"metal")
        g.columns((sx+end)*.5,(y0+y1)*.5,z+.681,z+.688,.043,"frame",16)
        cursor=end
        g.tube((xx,y1-.06,z+.90),(xx,y1-.06,z+1.20),.016,"metal",10)
        g.tube((xx,y1-.06,z+1.20),(xx,y1-.24,z+1.20),.017,"metal",10)
        g.tube((xx,y1-.24,z+1.20),(xx,y1-.24,z+1.136),.018,"metal",10)
    g.box(cursor,x1,y0+.112,y1-.103,z+.858,z+.900,"metal")


def cold_case(g,x0,x1,y0,y1,z):
    for x in (x0+.05,x1-.05):
        for y in (y0+.04,y1-.04):
            g.columns(x,y,z,z+.085,.036,"metal",8)
    g.box(x0,x1,y0,y1,z+.08,z+2.01,"metal")
    w=(x1-x0)/2
    for j in range(2):
        x=x0+j*w
        g.box(x+.027,x+w-.026,y0-.038,y0,z+.30,z+1.887,"trim")
        g.tube((x+w-.103,y0-.076,z+.92),(x+w-.103,y0-.076,z+1.30),.020,"metal",10)
    for z0 in (z+.12,z+.165,z+.210,z+.255):
        g.box(x0+.09,x1-.09,y0-.017,y0,z0,z0+.018,"frame")


def stove(g,x0,x1,y0,y1,z):
    g.box(x0+.06,x1-.06,y0+.047,y1-.06,z,z+.079,"metal")
    g.box(x0,x1,y0,y1,z+.08,z+.856,"metal")
    g.box(x0-.029,x1+.029,y0-.028,y1+.027,z+.847,z+.895,"trim")
    per=(x1-x0)/4
    for i in range(4):
        x=x0+per*(i+.5)
        y=y0+(y1-y0)*.49
        g.columns(x,y,z+.895,z+.926,.255,"frame",20)
        g.columns(x,y,z+.925,z+.941,.172,"metal",20)
        g.box(x-per*.42,x+per*.42,y0-.019,y0,z+.246,z+.669,"trim")
        g.tube((x-per*.26,y0-.032,z+.591),(x+per*.26,y0-.032,z+.591),.019,"frame",10)
        g.tube((x,y0-.027,z+.775),(x,y0-.004,z+.775),.042,"frame",12)
    flat=[(x0-.19,y0-.18,z+1.929),(x1+.19,y0-.18,z+1.929),
          (x1+.19,y1+.09,z+1.929),(x0-.19,y1+.09,z+1.929)]
    top=[(x0+.11,y0+.13,z+2.37),(x1-.11,y0+.13,z+2.37),
         (x1-.11,y1-.08,z+2.37),(x0+.11,y1-.08,z+2.37)]
    g.add(flat+top,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                    (2,3,7,6),(3,0,4,7)],"metal")
    g.box((x0+x1)/2-.27,(x0+x1)/2+.27,y0+.40,y1-.23,z+2.36,z+2.88,"metal")
    for i in range(10):
        x=x0+(x1-x0)*i/10
        g.box(x,x+.040,y0-.09,y1-.04,z+1.917,z+1.93,"frame")


def toilet(g,x,y,z):
    g.box(x-.18,x+.18,y+.19,y+.40,z+.32,z+.762,"ceramic")
    g.columns(x,y,z,z+.096,.167,"ceramic",24,.20)
    g.columns(x,y,z+.07,z+.249,.144,"ceramic",24,.138)
    profiles=[(.139,.146,.214),(.209,.237,.404),(.168,.189,.401),(.085,.093,.256)]
    loops=[[(x+rx*math.cos(math.tau*i/30),y+ry*math.sin(math.tau*i/30),z+h)
            for i in range(30)] for rx,ry,h in profiles]
    faces=[(r*30+i,r*30+(i+1)%30,(r+1)*30+(i+1)%30,(r+1)*30+i)
           for r in range(3) for i in range(30)]
    faces.extend((tuple(reversed(range(30))),tuple(range(90,120))))
    g.add([v for loop in loops for v in loop],faces,"ceramic")
    for i in range(24):
        a=math.tau*i/24
        c=math.tau*(i+1)/24
        g.tube((x+.19*math.cos(a),y+.225*math.sin(a),z+.413),
               (x+.19*math.cos(c),y+.225*math.sin(c),z+.413),.022,"trim",8)


def rooms_definitions(W,E,COURT,N):
    common = {"WC":(7.75,E-.32,10.86,13.31),
              "STAIR":(-4.065,.305,15.18,19.96),"LOBBY":(-7.12,7.72,11.0,14.61)}
    l1 = {
        "CAFE":("一层咖啡与面包屋","cafe","documented",("347-ZWC-2019","347-CAFE-2017"),
                (W+.315,-7.25,COURT+.315,14.25),"LOBBY"),
        "DIN":("一层西翼餐厅","dining","documented",("347-MEAL-2017","347-TW-2018"),
               (W+.315,-7.25,14.42,21.265),"LOBBY"),
        "QUICK":("一层快餐与散座","dining","inferred",("347-TERRACE-2020","347-CAFE-2017","347-DESIGN"),
                 (.315,E-.315,.315,10.68),"LOBBY"),
        "PREP":("冷备与面点加工","kitchen","inferred",("347-DESIGN",),(.305,5.58,14.78,19.24),"LOBBY"),
        "STORE":("干货与餐具储藏","storage","inferred",("347-DESIGN",),(.305,5.58,19.41,N-.32),"PREP"),
        "WASH":("一层餐具洗消","wash","inferred",("347-DESIGN",),(5.74,E-.315,14.78,19.24),"LOBBY"),
        "COLD":("冷藏与收货周转","storage","inferred",("347-DESIGN",),(5.74,E-.315,19.41,N-.32),"WASH")
    }
    l2 = {
        "DIN":("二层西翼教工就餐区","dining","documented",("347-GH-2012","347-INC-2021","347-ZWC-2019"),
               (W+.315,-7.25,COURT+.315,21.265),"LOBBY"),
        "SERVE":("二层自选窗口与东翼餐厅","dining","documented",("347-GH-2012","347-TW-2018","347-ZWC-2019"),
                 (.315,E-.315,.315,14.62),"LOBBY"),
        "HOT":("热厨和备餐出餐线","kitchen","inferred",("347-DESIGN",),(.305,7.32,14.78,N-.315),"SERVE"),
        "DISH":("二层洗碗及餐具回收","wash","inferred",("347-DESIGN",),(7.49,E-.315,14.78,20.35),"SERVE"),
        "DRY":("调味与周转储藏","storage","inferred",("347-DESIGN",),(7.49,E-.315,20.52,N-.315),"HOT")
    }
    l3 = {
        "DIN":("三层西翼就餐区","dining","documented",("347-MEAL-2017","347-ZWC-2021-PLAN"),
               (W+.315,-7.25,COURT+.315,21.265),"LOBBY"),
        "MULTI":("三层东翼就餐和小型会务","dining","inferred",("347-MEAL-2017","347-ZWC-2019","347-DESIGN"),
                 (.315,E-.315,.315,10.68),"LOBBY"),
        "PANTRY":("三层茶点与备餐间","pantry","inferred",("347-ZWC-2019","347-DESIGN"),
                  (.305,7.32,14.78,N-.315),"LOBBY"),
        "SUPPLY":("三层活动座椅和布草储藏","storage","inferred",("347-DESIGN",),
                  (7.49,E-.315,14.78,N-.315),"LOBBY")
    }
    for group in (l1,l2,l3):
        group["LOBBY"]=("横向走廊和楼梯前厅","circulation","inferred",("347-DESIGN",),common["LOBBY"],"STAIR")
        group["STAIR"]=("347 栋独立楼梯间","stair","inferred",("347-DESIGN",),common["STAIR"],"LOBBY")
    for group in (l1,l3):
        group["WC"]=("公共卫生间","restroom","inferred",("347-DESIGN",),common["WC"],"LOBBY")
    return {"L1":l1,"L2":l2,"L3":l3}


def add_rooms(b,Geometry,wall,levels,W,E,COURT,N):
    definitions=rooms_definitions(W,E,COURT,N)
    paths=[]

    def plan(x0,x1,y0,y1):
        return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]

    def div(level,key,axis,depth,t0,t1,doors=(),hatches=()):
        z=levels[level]
        roof={"L1":levels["L2"]-.23,"L2":levels["L3"]-.23,"L3":27.10}[level]
        openings=[(p,width,z,z+2.16,"double" if width>1.75 else "single",f"D{i}")
                  for i,(p,width) in enumerate(doors,1)]
        openings.extend((p,width,z+1.01,z+2.18,"hatch",f"H{i}")
                        for i,(p,width) in enumerate(hatches,1))
        return wall(b,f"{level}-PARTITION-{key}",axis,depth,depth+.15,t0,t1,z,roof+.004,
                    openings,"plaster",level,group=level)

    def fixture(room,code,g,role="equipment"):
        b.mesh(f"{room}-{code}",g,role,room[:2],room[:2],room=room,walk="obstacle",bevel=.006)

    def table_grid(room,xs,ys,style="standard",count=4):
        for i,cx in enumerate(xs,1):
            for j,cy in enumerate(ys,1):
                dining_set(b,Geometry,f"{room}-TABLE-{i:02d}-{j:02d}",room,(cx,cy,levels[room[:2]]),
                           style=style,chairs=count)

    for level,rooms in definitions.items():
        for label,(name,use,state,sources,bounds,access) in rooms.items():
            b.room(f"{level}-{label}",name,use,state,sources,f"{level}-{access}",plan(*bounds))
        # East/west public routes remain joined in every story.
        div(level,"WEST-DIN","y",-7.26,COURT+.315,21.266,
            ((11.10,1.45),(16.18,1.55)) if level=="L1" else ((12.09,1.92),(17.08,1.49)))
        div(level,"REAR-SERVICE","x",14.63,.30,E-.315,((2.62,1.36),(9.35,1.33)),
            ((5.12,2.66),) if level=="L2" else ())
        service_x=5.58 if level=="L1" else 7.32
        inner_doors=((16.70,1.25),) if level=="L1" else ((16.72,1.21),(22.15,1.16))
        div(level,"SERVICE-SPLIT","y",service_x,14.78,N-.315,inner_doors)
        if level in {"L1","L3"}:
            div(level,"EAST-DIN","x",10.69,.315,E-.315,((2.6,1.95),))
            div(level,"WC-HALL","y",7.6,10.84,13.31,((11.99,1.25),))
            div(level,"WC-REAR","x",13.31,7.60,E-.315)
        else:
            div(level,"STAFF-EAST","y",.16,COURT+.32,13.94,((12.1,1.90),))
    div("L1","WEST-CAFE","x",14.25,W+.315,-7.26,((-15.02,1.28),))
    div("L1","BACK-DRY","x",19.24,.305,5.58,((2.62,1.21),))
    div("L1","BACK-COLD","x",19.24,5.735,E-.315,((9.35,1.31),))
    div("L2","BACK-DRY","x",20.35,7.48,E-.315,((9.35,1.24),))

    table_grid("L1-CAFE",(-18.20,-15.0,-11.6),(10.10,),style="round")
    coffee_counter(b,Geometry,"L1-CAFE",-19.4,-9.24,12.05,levels["L1"])
    cafe_display(b,Geometry,levels["L1"])
    table_grid("L1-DIN",(-18.48,-15.32,-12.19,-9.85),(16.02,19.25))
    table_grid("L1-QUICK",(2.46,5.14,7.84,10.02),(2.14,7.34))
    g=Geometry()
    z=levels["L1"]
    front_counter(g,4.55,10.95,4.50,5.30,z,"canteen")
    show_case(g,4.80,6.57,4.56,5.15,z+.96)
    cash_reader(g,10.53,4.95,z+.96)
    cold_case(g,9.31,10.95,8.96,10.38,z)
    fixture("L1-QUICK","PICKUP-COUNTER",g)

    for level,folder,xc in (("L1","PREP",3.92),("L2","HOT",4.52),("L3","PANTRY",4.35)):
        z=levels[level]
        g=Geometry()
        if level=="L2":
            stove(g,1.05,6.93,22.78,23.57,z)
            bench(g,3.81,5.20,18.20,20.49,z)
            sink(g,.56,2.19,20.84,21.54,z)
            cold_case(g,5.78,7.04,18.15,19.28,z)
        else:
            sink(g,.47,2.29,17.55,18.62,z)
            bench(g,xc,xc+1.21,16.88,18.23,z)
            cold_case(g,.48,1.99,15.47,16.51,z)
            if level=="L3":
                shelf(g,.51,2.11,22.60,23.76,z)
                front_counter(g,3.45,6.72,22.99,23.74,z,"coffee")
                dishes(g,4.12,23.32,z+.96)
        fixture(f"{level}-{folder}","COMMERCIAL-FIXTURES",g)

    for room, x0,x1,y0,y1 in (
            ("L1-STORE",.50,1.57,20.44,23.73),("L1-COLD",6.02,7.07,20.38,23.64),
            ("L2-DRY",7.71,8.88,21.02,23.67),("L3-SUPPLY",7.68,8.85,17.68,23.68)):
        z=levels[room[:2]]
        g=Geometry()
        shelf(g,x0,x1,y0,y0+.73,z)
        shelf(g,x0,x1,y1-.77,y1,z)
        if room=="L1-COLD":
            cold_case(g,9.98,11.37,y1-1.39,y1,z)
        elif room=="L3-SUPPLY":
            for index in range(3):
                chair(g,10.45,22.39+.13*index,z+.125*index,math.pi,"standard")
        else:
            bench(g,x0+.05,x1+.42,y1-1.71,y1-1.08,z)
        fixture(room,"RACKS-AND-STORAGE",g)

    for level,room,x0,x1 in (("L1","WASH",6.14,8.24),("L2","DISH",7.80,9.03)):
        z=levels[level]
        g=Geometry()
        sink(g,x0,x1,17.9,18.69,z)
        bench(g,10.20,11.42,16.88,17.61,z)
        cold_case(g,10.15,11.41,18.27,19.19,z)
        dishes(g,10.76,17.17,z+.90)
        fixture(f"{level}-{room}","WASH-SINKS-AND-RACK",g)

    table_grid("L2-DIN",(-18.36,-15.55,-12.64,-9.95),(10.33,14.08,17.48,19.93))
    table_grid("L2-SERVE",(2.56,5.30,8.0,10.00),(2.4,5.29,8.19))
    serve_counter(b,Geometry,"L2-SERVE",4.39,11.32,10.44,levels["L2"])
    table_grid("L3-DIN",(-18.35,-15.52,-12.63,-9.89),(10.37,13.95,17.43,19.93))
    table_grid("L3-MULTI",(2.25,5.89,9.5),(2.76,5.85,8.59),style="meeting",count=6)
    g=Geometry()
    z=levels["L3"]
    front_counter(g,7.97,11.21,.68,1.24,z,"coffee")
    cash_reader(g,8.68,1.04,z+.96)
    g.box(9.10,10.63,.40,.52,z+1.24,z+2.18,"frame")
    g.box(9.16,10.57,.516,.544,z+1.31,z+2.11,"glass")
    fixture("L3-MULTI","AV-AND-TEA-WALL",g)

    for level in ("L1","L3"):
        z=levels[level]
        g=Geometry()
        sink(g,9.48,11.38,11.07,11.65,z)
        for i,x in enumerate((8.65,9.76,10.87),1):
            toilet(g,x,12.84,z)
            if i in (1,2):
                xp=x+.55
                g.box(xp-.036,xp+.036,12.37,13.29,z+.12,z+1.96,"vinyl")
                g.columns(xp,12.42,z,z+.15,.018,"metal")
        fixture(f"{level}-WC","PLUMBING-AND-STALLS",g)

    # Ceiling-mounted lighting sits below the visible floor or attic deck and leaves walk headroom clear.
    for index,(level,z) in enumerate(levels.items()):
        g=Geometry()
        support_z=list(levels.values())[index+1]-.23 if index<2 else 27.10
        for x,y in ((-18.3,10.4),(-13.8,10.4),(-9.5,10.4),(-17.4,17.8),(-12.75,17.8),(-5.31,12.14),
                    (2.46,4.33),(6.0,4.30),(9.55,4.30),(3.5,13.16),(8.18,13.05),(2.72,19.1),(9.48,18.0)):
            g.columns(x,y,z+2.46,support_z+.01,.013,"metal",10)
            g.columns(x,y,z+2.38,z+2.46,.19,"trim",16,.09)
            g.columns(x,y,z+2.365,z+2.382,.166,"light",16)
        b.mesh(f"{level}-CEILING-LIGHT-FITTINGS",g,"lighting",level,level)

    for level in levels:
        if level=="L1":
            base=(-4.65,12.55)
            paths.extend([
                ("L1_cafe_from_lobby",level,[base,(-5.48,11.1),(-7.68,11.1),(-8.49,11.10)]),
                ("L1_west_dining_from_lobby",level,[base,(-5.55,15.2),(-5.55,16.18),(-7.70,16.18),(-8.07,16.18)]),
                ("L1_quick_from_lobby",level,[base,(2.6,12.55),(2.6,10.08),(2.6,9.0)]),
                ("L1_prep_store_from_lobby",level,[base,(2.62,12.55),(2.62,15.40),(2.62,20.39),(2.62,21.21)]),
                ("L1_wash_cold_from_lobby",level,[base,(6.16,13.52),(7.14,14.03),
                  (9.35,14.04),(9.35,20.88)]),
                ("L1_public_WC",level,[base,(6.96,11.99),(8.23,11.99),(8.76,11.99)]),
            ])
        elif level=="L2":
            base=(-2.9,13.63)
            paths.extend([
                ("L2_teacher_dining_from_landing",level,[base,(-5.25,12.09),(-7.75,12.09),(-8.30,12.09)]),
                ("L2_self_service_from_landing",level,[base,(-1.88,12.10),(.49,12.10),(2.45,12.10),(3.64,12.10)]),
                ("L2_hot_kitchen_from_service",level,[base,(-1.88,12.10),(.49,12.10),(2.62,12.10),
                  (2.62,15.19),(2.62,16.77)]),
                ("L2_dish_dry_from_hot_kitchen",level,[(2.62,16.77),(6.54,16.72),(7.90,16.72),
                  (9.35,16.72),(9.39,19.26),(9.35,21.18)]),
            ])
        else:
            base=(-2.9,13.53)
            paths.extend([
                ("L3_west_dining_from_landing",level,[base,(-4.8,12.09),(-7.86,12.09),(-8.3,12.09)]),
                ("L3_east_dining_from_landing",level,[base,(2.60,12.54),(2.60,9.92)]),
                ("L3_pantry_from_landing",level,[base,(2.62,13.22),(2.62,16.89)]),
                ("L3_supply_from_landing",level,[base,(6.15,13.51),(7.15,14.04),
                   (9.35,14.04),(9.35,16.33)]),
                ("L3_public_WC",level,[base,(6.96,11.99),(8.19,11.99),(8.75,11.99)]),
            ])
    return paths
