"""Occupied floors, two exhibitions, two lecture rooms and stair geometry."""

import math
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
import numpy as np

from model_mesh import cuboid, eased_box, elliptical_arch, loft, prism, tube


INTERIOR = ("YF-HIST21", "YF-ASSIGN26")
MUSEUM1 = ("YF-TOUR1", "YF-MUSEUM24")
MUSEUM2 = ("YF-TOUR2", "YF-MUSEUM24")
LOBBY = ("YF-TOUR0", "YF-LAUNCH")


def mark(h, key, words, location, size, face, sources, level=None):
    # Preserve text in the geometry package. Blender converts it to an editable mesh.
    primary = {"E": (h.frame[:,1], h.frame[:,0]), "W": (-h.frame[:,1], -h.frame[:,0]),
               "S": (h.frame[:,0], -h.frame[:,1]), "N": (-h.frame[:,0], h.frame[:,1])}
    right,normal=primary[face]
    component=key+"/letter"
    h.rows[component] = {"component_id":component, "role":"sign", "source_ids": list(sources),
                         "evidence_state":"documented", "level":level,"walk":None,"room":None,
                         "material":"letter", "text":words,"xyz":h.xyz(*location),"size":size,
                         "right":list(right),"normal":list(normal)}
    return component


def rect(add, material, x0, y0, x1, y1, z0, z1, bevel=0.0):
    geom = eased_box(x0,y0,x1,y1,z0,z1,bevel) if bevel else cuboid(x0,y0,x1,y1,z0,z1)
    return add(material,geom,False)


def partition(h, name, level, axis, off, span, doors=(), *, source=INTERIOR, top=None, swing=1):
    z=h.z[level]
    if top is None:
        top = {"B1":h.z["L1"],"L1":h.z["L2"],"L2":h.z["L3"],"L3":h.z["L4"],"L4":h.z["L1"]+16.9}[level]-.14
    reveal = [box(x-w*.5,z-.002,x+w*.5,z+2.225) for x,w in doors]
    body = box(span[0],z,span[1],top).difference(unary_union(reveal))
    add=h.group("partition."+level+"."+name,"wall",source,level=level,walk="obstacle")
    add("wall_white",prism(body,-.082,.082,axis,off))
    add("skirting",prism(body.intersection(box(span[0],z+.012,span[1],z+.142)),-.094,.094,axis,off))
    door=h.group("casing."+level+"."+name,"door",source,level=level,walk="obstacle")
    for x,w in doors:
        for a,b in ((x-w*.5-.055,x-w*.5),(x+w*.5,x+w*.5+.055)):
            door("wood",prism(box(a,z+.002,b,z+2.225),-.124,.124,axis,off))
        door("wood",prism(box(x-w*.5-.055,z+2.224,x+w*.5+.055,z+2.283),-.124,.124,axis,off))
        # Oak door shown opened against the adjacent partition.
        u=x-w*.5+.03
        if axis=="xz":
            rect(door,"wood",u-.032,off+.08,u+.026,off+w*.84,z+.025,z+2.18,.013)
            door("metal",tube([(u+.026,off+w*.67,z+1.035),(u+.096,off+w*.67,z+1.035)],.015,12),True)
        else:
            low,high=sorted((off+.08*swing,off+w*.84*swing))
            rect(door,"wood",low,u-.032,high,u+.025,z+.025,z+2.18,.013)
            x=off+w*.67*swing
            door("metal",tube([(x,u+.026,z+1.035),(x,u+.098,z+1.035)],.015,12),True)


def seat(add, x,y,z, facing="+X", fixed=False):
    # Seats have actual floor feet, underframe, seat/back pads and separate arm caps.
    rotation={"+X":math.pi/2,"-X":-math.pi/2,"+Y":math.pi,"-Y":0}[facing]
    u,v=math.cos(rotation),math.sin(rotation)
    def piece(mat, a,b,c,d, lo,hi, corner=.026):
        raw=eased_box(a,b,c,d,lo,hi,corner)
        raw["vertices"]=[(x+u*i-v*j,y+v*i+u*j,z+k) for i,j,k in raw["vertices"]]
        return add(mat,raw,False)
    m="upholster" if fixed else "seat"
    piece(m,-.215,-.206,.215,.196,.413,.493,.041)
    piece(m,-.205,.126,.205,.225,.462,.893,.047)
    for s in (-1,1):
        if fixed:
            piece("metal",s*.246-.024,-.069,s*.246+.024,.103,.002,.624)
            piece("wood",s*.249-.039,-.198,s*.249+.039,.194,.616,.666)
            piece("metal",s*.246-.051,-.127,s*.246+.051,.14,.005,.046)
        else:
            for n in (-1,1):
                piece("metal",s*.170-.015,n*.159-.015,s*.170+.015,n*.159+.015,.005,.431)


def desk(add,x,y,z,w=1.70,d=.69,*,technology=False, caster=False):
    rect(add,"wood",x-w/2,y-d/2,x+w/2,y+d/2,z+.708,z+.760,.025)
    for a in (-1,1):
        for b in (-1,1):
            u=x+a*(w/2-.086);v=y+b*(d/2-.060)
            rect(add,"metal",u-.025,v-.025,u+.025,v+.025,z+.006,z+.713,.010)
            if caster:
                add("metal",tube([(u-.022,v,z+.032),(u+.022,v,z+.032)],.032,12),True)
    rect(add,"metal",x-w/2+.085,y+d/2-.126,x+w/2-.085,y+d/2-.104,z+.205,z+.664,.007)
    if technology:
        rect(add,"metal",x-.105,y+.115,x+.105,y+.286,z+.759,z+.782,.015)
        rect(add,"metal",x-.031,y+.197,x+.031,y+.237,z+.776,z+1.02,.012)
        rect(add,"electronics",x-.257,y+.207,x+.257,y+.256,z+.916,z+1.222,.016)
        rect(add,"electronics",x-.34,y-.224,x-.04,y-.121,z+.762,z+.785,.008)


def bookcase(add,x,y,z,width=.9,rows=5):
    depth=.38; top=z+2.10
    rect(add,"wood",x,y,x+width,y+.052,z,top,.014)
    for u in (x,x+width-.036):
        rect(add,"wood",u,y,u+.036,y+depth,z,top,.011)
    for i in range(rows+1):
        zz=z+.082+i*(1.99/rows)
        rect(add,"wood",x+.036,y+.053,x+width-.036,y+depth,zz,zz+.025,.008)
        if i<rows:
            u=x+.059
            for j in range(10):
                v=u+.039+((j*17+i*27)%11)*.0035
                if v>x+width-.059: break
                b=.207+((j*19+i*21)%12)*.010
                rect(add,("paper","book","artefact")[j%3],u,y+.079,v,y+.301,zz+.026,zz+.028+b,.004)
                u=v+.013


def table_room(h, key, level, title, bounds, use="office", capacity=None, known=False):
    x0,y0,x1,y1=bounds; z=h.z[level]
    x,y=(x0+x1)/2,(y0+y1)/2
    add=h.group("fittings."+level+"."+key,"furniture",INTERIOR,level=level,walk="obstacle",room=key)
    equipment=h.group("equipment."+level+"."+key,"equipment",INTERIOR,level=level,walk="obstacle",room=key)
    if use in ("seminar","training"):
        w=min(x1-x0-1.50,6.16); depth=min(1.42,y1-y0-1.52)
        rect(add,"wood",x-w/2,y-depth/2,x+w/2,y+depth/2,z+.711,z+.767,.042)
        for u in np.linspace(x-w*.36,x+w*.36,4):
            rect(add,"metal",u-.085,y-.05,u+.085,y+.05,z+.003,z+.713,.014)
            rect(add,"metal",u-.17,y-.27,u+.17,y+.27,z+.003,z+.036,.012)
        qty=(capacity or 16)//2-1
        for cx in np.linspace(x-.43*w,x+.43*w,qty):
            for s,face in [(-1,"+Y"),(1,"-Y")]:
                seat(add,cx,y+s*(depth/2+.45),z,face)
        seat(add,x-w/2-.42,y,z,"+X")
        seat(add,x+w/2+.42,y,z,"-X")
        rect(equipment,"electronics",x-.8,y1-.15,x+.8,y1-.10,z+1.15,z+2.18,.016)
        for i in range(2):
            rect(equipment,"paper",x+i*.25-.35,y-.38,x+i*.25-.12,y-.13,z+.767,z+.785,.009)
    elif use in ("archive","museum_support"):
        for rx in (x0+.25,x1-1.13):
            for yy in (y0+.27,y0+1.20):
                cabinet=h.group("case."+key+"."+str(rx)+"."+str(yy),"equipment",INTERIOR,level=level,walk="obstacle",room=key)
                bookcase(cabinet,rx,yy,z,.88,4)
        desk(add,x,y1-.75,z,w=min(2.,x1-x0-1.6))
    elif use=="restroom":
        for cx in np.linspace(x0+.45,x1-.45,max(2,int((x1-x0)/1.1))):
            rect(add,"fixture_white",cx-.23,y0+.13,cx+.24,y0+.55,z+.73,z+.83,.060)
            rect(add,"glass",cx-.24,y0+.03,cx+.25,y0+.055,z+1.10,z+1.93,.012)
            equipment("metal",tube([(cx,y0+.18,z+.83),(cx,y0+.18,z+1.0),(cx,y0+.30,z+1.0)],.024,14),True)
        for cx in (x0+.65,x1-.65):
            rect(add,"fixture_white",cx-.19,y1-.68,cx+.19,y1-.14,z+.03,z+.397,.071)
            rect(add,"fixture_white",cx-.205,y1-.71,cx+.205,y1-.12,z+.397,z+.47,.060)
            rect(add,"wall_white",cx-.48,y1-1.09,cx-.43,y1,z+.125,z+1.95)
    else:
        desk(add,x,y0+.79,z,w=min(2.14,x1-x0-1.34),technology=use!="storage")
        seat(add,x,y0+1.48,z,"-Y")
        for i in range(max(1,int((x1-x0-1.8)/1.06))):
            bookcase(equipment,x0+.19+i*1.01,y1-.56,z, .96,4)
        if y1-y0>4.4:
            desk(add,x1-1.51,y-.23,z,w=1.54,technology=True)
            seat(add,x1-1.51,y+.57,z,"-Y")
    for u in np.linspace(x0+.55,x1-.55,max(2,int((x1-x0)/2.8))):
        rect(equipment,"light",u-.47,y-.09,u+.47,y+.09,z+2.68,z+2.73,.014)
    found=[key2 for key2,row in h.rows.items() if row["room"]==key]
    h.room(key,level,title,use,"documented" if known else "inferred",found)


def east_glass(h, level, barriers, index):
    z=h.z[level]
    add=h.group("atrium.corridor."+index,"handrail",LOBBY,level=level,state="photo_estimated",walk="obstacle")
    for a,b in barriers:
        ax,ay=a;bx,by=b
        if a==b:continue
        add("wood",tube([(*a,z+1.035),(*b,z+1.035)],.043,14),True)
        add("metal",tube([(*a,z+.114),(*b,z+.114)],.021,10),True)
        for f in np.linspace(0,1,max(2,math.ceil(math.dist(a,b)/1.25)+1)):
            x=ax*(1-f)+bx*f;y=ay*(1-f)+by*f
            add("metal",tube([(x,y,z+.055),(x,y,z+1.02)],.019,12),True)
        if abs(ax-bx)<.001:
            rect(add,"glass",ax-.015,min(ay,by),ax+.015,max(ay,by),z+.14,z+.989)
        else:
            rect(add,"glass",min(ax,bx),ay-.015,max(ax,bx),ay+.015,z+.14,z+.989)


def straight_stairs(h, name, x_hi, x_lo, width, y, bottom, upper, lower_level, higher_level, sources, *, upper_at_left=True):
    lo,hi=h.z[bottom],h.z[upper]
    count=round((hi-lo)/.17)
    dx=(x_hi-x_lo)/count
    run=h.group("stair."+name,"stair",sources,level=lower_level,walk="support")
    edge=h.group("rail."+name,"handrail",sources,level=lower_level,walk="obstacle")
    walk=[]
    start,finish=(x_hi,x_lo) if upper_at_left else (x_lo,x_hi)
    waist=Polygon([(start,lo-.192),(finish,hi-.272),(finish,hi-.106),(start,lo+.025)])
    run("concrete",prism(waist,-width/2+.035,width/2-.035,"xz",y))
    for j in range(count):
        a=x_hi-(j+1)*dx if upper_at_left else x_lo+j*dx
        zz=lo+(hi-lo)*(j+1)/count
        rect(run,"limestone",a,y-width/2,a+dx,y+width/2,zz-.39,zz)
        walk.append((a+dx/2,y,zz))
        if j%2==0:
            for v in (y-width/2+.085,y+width/2-.085):
                post=[(a+dx*.56,v,zz+offset) for offset in (.025,.218,.462,.668,.951)]
                edge("wood",loft([[(x+rad*math.cos(t),py+rad*math.sin(t),pz)
                                 for t in np.linspace(0,math.tau,12,endpoint=False)]
                                 for (x,py,pz),rad in zip(post,(.038,.020,.033,.025,.027))]),True)
    for v in (y-width/2+.085,y+width/2-.085):
        rail=[(a,v,b+.99) for a,_,b in walk]
        edge("wood",tube(rail,.062,16),True)
    h.path(name,higher_level,walk)
    return walk


def west_stairs(h):
    for low,high in zip(("L1","L2","L3"),("L2","L3","L4")):
        z0=h.z[low]; z1=h.z[high]; m=(z0+z1)*.5
        stairs=h.group("west_stair."+low,"stair",INTERIOR,level=low,walk="support")
        edge=h.group("west_handrail."+low,"handrail",INTERIOR,level=low,walk="obstacle")
        land0,land1=-27.06,-25.53
        a0,a1=-25.53,-21.15
        y1,y2,y3=-8.57,-6.64,-4.63
        rect(stairs,"concrete",land0,y1,land1,y3,m-.21,m)
        rect(stairs,"concrete",a1,y1,-19.83,y3,z0-.21,z0)
        rect(stairs,"concrete",a1,y1,-19.83,y3,z1-.21,z1)
        n=round((m-z0)/.182)
        dx=(a1-a0)/n
        points=[(-20.56,-7.68,z0),(-21.03,-7.68,z0)]
        for j in range(n):
            x=a1-(j+1)*dx;zz=z0+(m-z0)*(j+1)/n
            rect(stairs,"limestone",x,y1,x+dx,y2,zz-.33,zz)
            points.append((x+dx/2,-7.68,zz))
        points.extend([(-25.91,-7.68,m),(-25.91,-5.58,m)])
        for j in range(n):
            x=a0+j*dx;zz=m+(z1-m)*(j+1)/n
            rect(stairs,"limestone",x,y2,x+dx,y3,zz-.32,zz)
            points.append((x+dx/2,-5.58,zz))
        points.extend([(-20.62,-5.58,z1),(-20.12,-4.32,z1),(-19.44,-2.22,z1)])
        for segment,ys in ((points[2:2+n],(y1+.07,y2-.09)),(points[4+n:4+n+n],(y2+.09,y3-.07))):
            for y in ys:
                trace=[(x,y,z+.985) for x,_,z in segment]
                edge("metal",tube(trace,.042,14),True)
                for x,_,zz in segment[::4]:
                    edge("metal",tube([(x,y,zz+.035),(x,y,zz+.985)],.021,12),True)
        h.path("west_"+low+"_"+high,high,points)


def slices(h):
    plan=h.plan
    basement_port=box(20.54,8.96,27.58,10.84)
    lobby_void=box(28.30,-10.58,36.22,8.38)
    west_void=box(-27.10,-8.60,-21.14,-4.60)
    for lev,z in h.z.items():
        plot = h.basement if lev=="B1" else plan
        holes = []
        if lev.startswith("L") and lev!="L1":
            holes.append(west_void)
        if lev=="L1":holes.append(basement_port)
        if lev=="L2":holes.append(lobby_void)
        floor=h.group("floor."+lev,"floor",("YF-PLAN18","YF-TOUR0"),level=lev,walk="support")
        floor("tile" if lev in ("L1","L2") else "floor",prism(plot.difference(unary_union(holes)),z-.18,z))
        if lev in ("B1","L3","L4"):
            roof=h.group("ceiling."+lev,"ceiling",INTERIOR,level=lev)
            deck=plot.difference(west_void.buffer(.15)) if lev in ("L3","L4") else plot.difference(basement_port)
            roof("wall_white",prism(deck.buffer(-.45),z+2.88,z+3.01))
        if lev=="B1":
            add=h.group("basement.enclosure","wall",("YF-PROC19",),level="B1",walk="obstacle")
            add("concrete",prism(plot.difference(plot.buffer(-.27)),z-.18,h.z["L1"]-.19))
    return basement_port


def west_rooms(h):
    unit = {
        "L1":[(-19.80,-13.35,"101","办公室","office"),(-13.35,-6.96,"103","展务与办公室","museum_support"),
              (-6.96,-.50,"105","档案资料室","archive"),(-.50,5.40,"106","观众服务","office")],
        "L2":[(-24.90,-16.80,"201","研讨室 201","seminar"),(-16.80,-8.55,"202","研讨室 202","seminar"),
              (-8.55,-.40,"231","研讨室 231","seminar"),(-.40,7.95,"232","研讨室 232","seminar"),
              (7.95,14.4,"238","会务库","storage")],
        "L3":[(-24.90,-16.85,"303","教师工作室","office"),(-16.85,-8.55,"313","近代史资料室","archive"),
              (-8.55,-.40,"333","研讨室 333","seminar"),(-.40,7.95,"341","学术办公室","office"),
              (7.95,16.0,"345","资料阅览室","archive"),(16.0,25.55,"349","教师研究室","office"),
              (25.55,35.75,"350","会议与数据整理","seminar")],
        "L4":[(-24.90,-17.44,"431","研讨室 431","seminar"),
              (5.90,14.35,"437","研讨室 437","seminar"),(14.35,22.97,"441","系务会议","seminar"),
              (22.97,29.10,"447","史学项目资料","archive"),(29.10,35.75,"457","公共设备","museum_support")],
    }
    south = {
        "L1":[(-18.80,-11.1,"112","展务准备","museum_support"),(-11.1,-3.9,"114","文献修护","museum_support")],
        "L2":[],
        "L3":[(-18.80,-11.1,"312","人文项目办公室","office"),(-11.1,-3.3,"315","研修工位","office"),
              (-3.3,4.5,"317","纸本资料库","archive"),(4.5,12.2,"321","教师工作室","office"),
              (12.2,19.75,"323","近代史研究","office"),(19.75,27.65,"327","专题阅览","archive"),
              (27.65,35.75,"329","公共卫浴","restroom")],
        "L4":[(-18.80,-11.1,"402","学术办公室","office"),(-11.1,-3.3,"404","办公资料","archive"),
              (-3.3,4.5,"407","研修工位","office"),(4.5,12.2,"409","历史系办公室","office"),
              (12.2,19.75,"415","口述史整理","office"),(19.75,27.65,"422","藏书阅览","archive"),
              (27.65,35.75,"425","公共卫浴","restroom")],
    }
    for lev in ("L1","L2","L3","L4"):
        for label, pin, yy, extent in (("N",unit,1.77,(1.93,12.04)),("S",south,-2.71,(-14.66,-2.89))):
            cells=pin[lev]
            for a,b,k,caption,use in cells:
                mid=(a+b)/2
                partition(h,k+".door",lev,"xz",yy,(a,b),((mid,1.10),))
                partition(h,k+".edge",lev,"yz",a,extent)
                partition(h,k+".end",lev,"yz",b,extent)
                table_room(h,k,lev,caption,(a+.14,extent[0]+.16,b-.14,extent[1]-.16),use,
                           20 if use=="seminar" else None,
                           k in {"201","202","231","232","333","431","437"})
        h.room(lev+"-COR",lev,"历史系主走廊","circulation")
        h.room(lev+"-STAIR",lev,"西侧层间楼梯","stair")
        h.path("study_aisle_"+lev,lev,[(x,-.69,h.z[lev]) for x in
                                      ((-20.75,-19.50,-15,-10,-5,0,3.0) if lev in ("L1","L2") else (-20.75,-19.50,-12,0,12,22,32.0))])


def display_case(add,x,y,z,length=2.1,axis="x", incline=True, books=True):
    # Convert a glass sweep, document trays and supports together.
    def to_world(mesh):
        if axis=="x":
            mesh["vertices"]=[(x+a,y+b,z+c) for a,b,c in mesh["vertices"]]
        else:
            mesh["vertices"]=[(x-b,y+a,z+c) for a,b,c in mesh["vertices"]]
        return mesh
    def part(m,a,b,c,d,e,f,fillet=.016):
        return add(m,to_world(eased_box(a,b,c,d,e,f,fillet)))
    part("wood",-length/2,-.41,length/2,.41,.033,.80,.035)
    part("limestone",-length/2+.052,-.38,length/2-.052,.36,.799,.838)
    hi = 1.205 if incline else 1.08
    slab=[(-length/2,-.42,.973),(length/2,-.42,.973),(length/2,.42,hi),(-length/2,.42,hi)]
    add("glass",to_world(loft([[(a,b,c-.014) for a,b,c in slab],slab])))
    for u in (-length/2,length/2):
        add("metal",to_world(tube([(u,-.423,.838),(u,-.423,.972),(u,.421,hi),(u,.421,.838)],.013,12)),True)
        pane=[(u,-.409,.838),(u,.419,.838),(u,.419,hi-.008),(u,-.409,.967)]
        add("glass",to_world(loft([[tuple(r) for r in pane],[(a+.013,b,c) for a,b,c in pane]])))
    for yy,high in ((-.411,.966),(.411,hi-.008)):
        part("glass",-length/2+.014,yy-.005,length/2-.014,yy+.005,.838,high,.003)
        add("metal",to_world(tube([(-length/2,yy,high),(length/2,yy,high)],.011,12)),True)
    if books:
        for j,u in enumerate(np.linspace(-length*.385,length*.385,max(3,int(length/.335)))):
            part("book",u-.112,-.13,u+.112,.178,.838,.867,.011)
            part("paper",u-.103,-.118,u+.104,.166,.866,.875,.007)
            for row in range(4):
                vy=-.075+row*.042
                part("ink",u-.08,vy,u+.073,vy+.004,.875,.878,.002)
    else:
        for j,u in enumerate(np.linspace(-length*.35,length*.35,5)):
            pts=[(u+i*0,y0,z0) for i,(y0,z0) in enumerate([(-.04,.846),(-.035,.881),(.042,1.02)])]
            add("artefact",to_world(tube(pts,.023+j*.004,14)),True)


def gallery(h, level, code, bounds, online, chapters, upper=False):
    x0,y0,x1,y1=bounds;z=h.z[level]
    ym=(y0+y1)*.5
    if upper:
        entry_y=ym
    else:
        entry_y=-5.9
    partition(h,code+".west",level,"yz",x0,(y0,y1),((-.64,1.34),) if not upper else (),source=online)
    partition(h,code+".east",level,"yz",x1,(y0,y1),((entry_y,2.14),),source=online,swing=-1)
    partition(h,code+".north",level,"xz",y1,(x0,x1),source=online)
    partition(h,code+".south",level,"xz",y0,(x0,x1),source=online)
    wall=h.group("gallery.trim."+code,"trim",online,state="photo_estimated",level=level)
    ceiling=h.group("gallery.slats."+code,"ceiling",online,state="photo_estimated",level=level)
    for cx in np.arange(x0+.11,x1-.05,.29):
        rect(ceiling,"metal",cx,y0+.12,cx+.047,y1-.12,z+2.84,z+2.913)
        if round((cx-x0)/.29)%7==0:
            rect(ceiling,"light",cx+.059,y0+.64,cx+.120,y1-.66,z+2.817,z+2.848)
    panel_x=np.linspace(x0+3.56,x1-3.55,3)
    for i,x in enumerate(panel_x):
        a,b=(y0+.10,(y1+y0)/2+.89) if i%2==0 else ((y0+y1)/2-.89,y1-.13)
        rect(wall,"wall_white",x-.084,a,x+.084,b,z,z+2.84)
        rect(wall,"wood",x-.103,a,x+.103,b,z+.03,z+.152)
        rect(wall,"wood",x-.116,a,x+.116,b,z+2.59,z+2.727)
    cx_prev=[x0, *panel_x, x1]
    for i,(a,b) in enumerate(zip(cx_prev,cx_prev[1:])):
        cid=code+"-"+str(i+1)
        add=h.group("cases."+cid,"equipment",online,state="photo_estimated",level=level,room=cid,walk="obstacle")
        xp=(a+b)*.5
        for j,yy in enumerate((y0+.67,y1-.70)):
            display_case(add,xp,yy,z,min(3.45,b-a-.43),incline=(i+j)%3!=0,books=i!=2)
            text_len=min(1.54,b-a-.82)
            for k,u in enumerate((xp-.99,xp+.96)):
                rect(add,"frame",u-text_len*.42,yy+( -.465 if j==0 else .415),u+text_len*.42,
                     yy+( -.411 if j==0 else .472),z+1.31,z+2.23,.015)
                rect(add,"paper",u-text_len*.388,yy+(-.407 if j==0 else .396),u+text_len*.388,
                     yy+(-.362 if j==0 else .414),z+1.36,z+2.186,.008)
                if (j+i)%2==0 and k==0:
                    mark(h,cid+".title."+str(j)+str(k), chapters[i],
                         (u, yy+(-.344 if j==0 else .37),z+1.92),.186, "N" if j==0 else "S",online,level)
        if i==2:
            xp=xp+.21; yy=y0+1.78
            rect(add,"wood",xp-.68,yy-.31,xp+.68,yy+.31,z+.016,z+.93,.052)
            rect(add,"glass",xp-.68,yy-.31,xp+.68,yy+.31,z+1.53,z+1.543,.009)
            for xx in [xp-.68,xp+.676]:
                rect(add,"glass",xx,yy-.31,xx+.012,yy+.31,z+.935,z+1.536)
            # A scaled campus portico and pitched roof in a supported display.
            for v in np.linspace(xp-.52,xp+.52,6):
                add("artefact",tube([(v,yy-.15,z+.96),(v,yy-.15,z+1.26)],.028,12),True)
            rect(add,"artefact",xp-.55,yy-.18,xp+.55,yy+.18,z+.944,z+.983,.011)
            verts=[[(xp-.57,yy-.226,z+1.263),(xp+.57,yy-.226,z+1.263),(xp+.57,yy+.23,z+1.263),(xp-.57,yy+.23,z+1.263)],
                   [(xp-.53,yy-.019,z+1.432),(xp+.53,yy-.019,z+1.432),(xp+.53,yy+.054,z+1.432),(xp-.53,yy+.054,z+1.432)]]
            add("tiles",loft(verts))
        else:
            yy=(ym-.43) if i%2==0 else (y0+1.35)
            rect(add,"electronics",xp-.62,yy-.065,xp+.62,yy+.015,z+1.33,z+2.10,.039)
            rect(add,"screen",xp-.575,yy-.082,xp+.575,yy-.066,z+1.37,z+2.062,.016)
        found=[k for k,row in h.rows.items() if row["room"]==cid]
        h.room(cid,level,chapters[i],"exhibit","documented",found)
    turn_y=(y0+y1)*.5
    route=[(x1+1.21,entry_y,z),(x1+.32,entry_y,z),(x1-2.22,entry_y,z)]
    if abs(entry_y-(y0+2.75))>.2:route.append((x1-2.26,y0+2.75,z))
    for i,cx in enumerate(panel_x[::-1]):
        yy=y0+2.75 if i%2==0 else y1-2.37
        if abs(route[-1][1]-yy)>.05:route.append((route[-1][0]-.12,yy,z))
        route += [(cx+.26,yy,z),(cx-.44,yy,z)]
    route += [(x0+.8,y0+2.75,z)]
    h.path("public_exhibition_"+level,level,route,.234)


def lecture(h, level, code, bounds):
    x0,y0,x1,y1=bounds; z=h.z[level]
    main = code=="233"; ref=("YF-HALL233" if main else "YF-HALL433","YF-ASSIGN26")
    ent=-8.65 if main else (y0+y1)/2
    partition(h,"lecture_"+code+".north",level,"xz",y1,(x0,x1),((x0+1.5,1.34),),source=ref)
    south_entrance=() if main else ((x0+2.24,1.27),(x1-1.40,1.38))
    partition(h,"lecture_"+code+".south",level,"xz",y0,(x0,x1),south_entrance,source=ref)
    partition(h,"lecture_"+code+".west",level,"yz",x0,(y0,y1),((ent,1.40),) if main else (),source=ref)
    partition(h,"lecture_"+code+".east",level,"yz",x1,(y0,y1),source=ref)
    e=h.group("lecture."+code+".stage", "equipment",ref,state="photo_estimated",level=level,walk="obstacle",room=code)
    ce=h.group("lecture."+code+".ceiling", "equipment",ref,state="photo_estimated",level=level,room=code)
    if main:
        yp = [ent+s*(.83+j*.718) for s in (-1,1) for j in range(5)]
        for i,x in enumerate(np.linspace(x0+1.82,x1-5.05,19)):
            for j,y in enumerate(yp):
                one=h.group(f"lecture.233.seat.row{i+1:02}.place{j+1:02}", "furniture", ref,
                            state="photo_estimated",level=level,walk="obstacle",room=code)
                seat(one,x,y,z,"+X", fixed=True)
        rect(e,"wood",x1-3.55,y0+.45,x1-.48,y1-.45,z+.005,z+.365,.048)
        rect(e,"limestone",x1-3.89,y0+.51,x1-3.53,y0+1.70,z+.002,z+.181,.022)
        rect(e,"limestone",x1-3.89,y1-1.70,x1-3.53,y1-.51,z+.002,z+.181,.022)
        rect(e,"electronics",x1-.72,ent-2.75,x1-.45,ent+2.75,z+1.03,z+3.15,.037)
        rect(e,"screen",x1-.758,ent-2.64,x1-.702,ent+2.64,z+1.115,z+3.058,.018)
        for sg in (-1,1):
            mid=ent+sg*3.44
            for j in range(12):
                y=mid+sg*.096*j
                e("wood",tube([(x1-.925,y,z+.39),(x1-.925,y,z+3.35)],.067,14),True)
            rect(e,"electronics",x1-3.18,ent+sg*2.22-.23,x1-2.75,ent+sg*2.22+.23,z+.366,z+.608,.030)
        r=x1-2.17
        rect(e,"wood",r-.29, y1-1.39,r+.29,y1-.71,z+.37,z+1.44,.061)
        rect(e,"limestone",r-.36,y1-1.46,r+.37,y1-.67,z+1.428,z+1.48,.031)
        e("metal",tube([(r,y1-.87,z+1.48),(r-.068,y1-.87,z+1.68),(r-.205,y1-.87,z+1.74)],.014,12),True)
        path=[(x,ent,z) for x in np.linspace(x0-.35,x1-4.3,19)]
        h.path("lecture_233_main_aisle",level,path,.23)
    else:
        layout=[]
        tables=h.group("lecture.433.mobile_desks","furniture",ref,state="photo_estimated",level=level,walk="obstacle",room=code)
        for line, facing in ((ent-3.0,"+Y"),(ent+3.0,"-Y")):
            for x in np.linspace(x0+4.4,x0+12.2,6):
                desk(tables,x,line,z,w=1.43,d=.58,caster=True)
                ys=line+(-.57 if facing=="+Y" else .57)
                layout.extend([(x-.35,ys,facing),(x+.35,ys,facing)])
        for y in np.linspace(ent-1.43,ent+1.43,3):
            desk(tables,x0+2.82,y,z,w=.57,d=1.38,caster=True)
        for x in np.linspace(x0+13.67,x1-2.12,5):
            for s in (-1,1):
                layout.extend([(x,ent+s*(.69+j*.66),"-X") for j in range(4)])
        layout.extend([(x1-2.12,ent+s*3.33,"-X") for s in (-1,1)])
        layout.extend([(x1-1.15,ent+s*offset,"-X") for s in (-1,1) for offset in (1.28,1.96)])
        for i,(x,y,facing) in enumerate(layout,1):
            one=h.group(f"lecture.433.seat.place{i:02}", "furniture", ref,
                        state="photo_estimated",level=level,walk="obstacle",room=code)
            seat(one,x,y,z,facing)
        h.path("lecture_433_from_south_circulation",level,[(x1-1.40,y,z) for y in (-.55,.8,1.65,1.96,2.81,3.46,4.11)],
               .235)
        rect(e,"screen",x0+.27,ent-2.63,x0+.305,ent+2.63,z+1.22,z+3.18,.020)
        rect(e,"wood",x0+.98,y0+.81,x0+1.71,y0+2.40,z,z+1.20,.052)
        rect(ce,"electronics",(x0+x1)*.5-.155,ent-.25,(x0+x1)*.5+.155,ent+.25,z+2.65,z+2.794,.022)
    for i,y in enumerate(np.linspace(y0+.48,y1-.48,7 if main else 5)):
        rect(ce,"wall_white",x0+.1,y-.40,x1-.10,y+.37,z+3.23,z+3.31,.06)
        for x in np.linspace(x0+.65,x1-.77,12 if main else 8):
            rect(ce,"light",x-.19,y-.046,x+.19,y+.046,z+(3.195 if main else 2.87),z+3.212,.014)
    fixtures=[i for i,row in h.rows.items() if row["room"]==code]
    h.room(code,level,"讲学厅 "+code,"auditorium","documented",fixtures)


def lobby(h):
    z=h.z["L1"]
    for j,y in enumerate((-5.55,2.92)):
        pillar=h.group("lobby.pillar."+str(j), "column", LOBBY, state="photo_estimated", walk="obstacle")
        rect(pillar,"limestone",28.02,y-.51,29.16,y+.51,z+.06,z+7.19,.024)
        for k,r in enumerate((.066,.14,.22,.076)):
            rect(pillar,"plinth_dark",28.02-r,y-.51-r,29.16+r,y+.51+r,z+.13*k,z+.13*(k+1),.012)
    lamp=h.group("lobby.ceiling","equipment",LOBBY)
    for y in (-9.25,-7.13,-3.35,1.0,5.22,7.35):
        rect(lamp,"wood",29,y-.052,35.81,y+.052,z+7.42,z+7.49,.021)
        rect(lamp,"light",29.25,y-.013,35.55,y+.013,z+7.389,z+7.43,.009)
    for tag,y in (("north",5.85),("south",-8.48)):
        route=straight_stairs(h,"east_"+tag,35.04,28.31,2.02,y,"L1","L2","L1","L2",LOBBY)
        h.path("east_landing_"+tag,"L2",[(27.95,y,h.z["L2"]),(27.03,y,h.z["L2"]),
                                        (27.03,y*.75,h.z["L2"]),(27.03,-1.11,h.z["L2"])])
    east_glass(h,"L2",[
        ((28.27,-6.96),(28.27,4.78)),((28.31,7.02),(35.8,7.02)),
        ((28.31,-9.65),(35.8,-9.65))],"east_hall")
    fixtures=h.group("lobby.helpdesk","furniture",LOBBY,state="photo_estimated",level="L1",walk="obstacle",room="L1-LOBBY")
    desk(fixtures,26.93,5.1,z,w=1.66,technology=True)
    seat(fixtures,26.81,5.86,z,"-Y")
    for y in (-7.70,4.21):
        display_case(fixtures,26.5,y,z,1.27,axis="y",incline=False)
    sign=h.group("lobby.monument_header","trim",LOBBY,state="photo_estimated",level="L1")
    rect(sign,"wood",28.34,-4.83,28.65,2.37,z+4.98,z+6.062,.059)
    mark(h,"sign_foyer","孙 中 山 纪 念 馆",(28.688,-1.23,z+5.47),.55,"E",LOBBY,"L1")
    h.room("L1-LOBBY","L1","孙中山纪念馆东门厅","memorial","documented",())
    h.room("L2-E-BAL","L2","东馆二层玻璃廊","circulation","documented")


def basement(h):
    zz=h.z["B1"]
    for i,(a,b,name,use) in enumerate([(20.15,25.55,"库藏整理","archive"),(25.55,30.60,"设备备品","museum_support"),
                                       (30.60,35.52,"展陈预备","museum_support")]):
        key="B1-"+str(i+1)
        partition(h,key+".lat","B1","xz",-.29,(a,b),(((a+b)/2,1.20),),source=("YF-PROC19",))
        if i:
            partition(h,key+".end","B1","yz",a,(-10.71,-.29),source=("YF-PROC19",))
        table_room(h,key,"B1",name,(a+.18,-10.48,b-.15,-.62),use)
    y=9.90
    straight_stairs(h,"planned_service",27.54,20.56,1.76,y,"B1","L1","B1","B1",("YF-PROC19",),
                    upper_at_left=False)
    h.path("service_storage","B1",[(20.38,y,zz),(20.52,8.15,zz),(21.31,2.1,zz),
                                          (25,2.1,zz),(29,2.1,zz),(33,2.1,zz),(35.4,2.1,zz)])
    h.room("B1-COR","B1","候选地下服务通道","circulation")


def make_interior(h):
    slices(h)
    west_stairs(h)
    west_rooms(h)
    basement(h)
    lobby(h)
    gallery(h,"L1","G1",(5.58,-13.68,25.35,7.24),MUSEUM1,
            ["渊源深厚","亲自擘画","定名中山","薪火相传"])
    gallery(h,"L2","G2",(11.22,-11.22,26.42,5.13),MUSEUM2,
            ["伟人初心","有志竟成","捍卫共和","与时俱进"],upper=True)
    lecture(h,"L2","233",(-18.75,-14.55,8.61,-2.65))
    lecture(h,"L4","433",(-17.44,1.77,5.90,12.08))
