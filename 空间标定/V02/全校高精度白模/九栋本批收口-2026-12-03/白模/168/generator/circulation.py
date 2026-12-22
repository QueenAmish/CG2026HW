"""Stair walking surfaces, landings, enclosure edges and east/west lift bays."""
import math
from geom import Assembly
from lift_fitout_168 import CABIN_FLOOR_TOP, STONE_FINISH_M, cabin_fitout


def path(key,k,points,clear=.23,kind="corridor"):
    return {"id":key,"level":f"L{k}","points":list(points),"clearance_m":clear,"kind":kind}


def floor_path(key,k,z,points,clear=.23,kind="corridor"):
    return path(key,k,((x,y,z) for x,y in points),clear,kind)


def stair_stations(bounds):
    x0,y0,x1,y1=bounds
    w=x1-x0
    a=(x0+.085,x0+w*.451)
    b=(x0+w*.549,x1-.085)
    return ((a[0]+a[1])/2,(b[0]+b[1])/2,y0-.54)


def flights(P,g,s,k,idx,z,top):
    x0,y0,x1,y1=s.cores[idx]
    w=x1-x0
    width=((x0+.085,x0+w*.451),(x0+w*.549,x1-.085))
    a,b,approach=stair_stations(s.cores[idx])
    dz=(top-z)/20
    run=.295
    end=y0+10*run
    midway=z+10*dz
    support,rail,nose=Assembly(),Assembly(),Assembly()
    label=f"L{k}_core{idx+1}_solid_stair"
    support.box((x0+.053,end,midway-.231,x1-.053,y1-.055,midway),"precast")
    support.box((x0+.052,end+.03,midway-.44,x1-.049,end+.31,midway-.22),"cream")
    support.box((x0+.05,y1-.328,midway-.398,x1-.051,y1-.051,midway-.22),"cream")
    points=[(a,approach,z)]
    for j,(u,v) in enumerate(width):
        records=[]
        for i in range(10):
            y=y0+run*(i if j==0 else 9-i)
            top_h=z+dz*(j*10+i+1)
            plate=Assembly()
            plate.box((u,y,top_h-.065,v,y+run,top_h),"granite")
            P.emit(label+f"_flight{j+1}_riser{i+1:02}",g,plate,"stair",walk="support",
                    anchor=(i==0),source=s.source+"-DESIGN")
            rail_shoe=y+run*.50
            nose_y=y+.043 if j==0 else y+run-.054
            nose.box((u+.024,nose_y-.012,top_h-.018,v-.025,nose_y+.012,top_h+.001),"gray")
            points.append(((u+v)/2,rail_shoe,top_h))
            records.append((y,top_h))
        records.sort()
        contour=[(records[0][0],records[0][1]-.061)]
        for (_,lh),(ry,rh) in zip(records,records[1:]):
            contour.extend(((ry,lh-.061),(ry,rh-.061)))
        contour.extend(((end,records[-1][1]-.061),(end,records[-1][1]-.228),(y0,records[0][1]-.229)))
        bearer=Assembly()
        bearer.profile(list(reversed(contour)),u+.012,v-.012,"precast","x")
        P.emit(label+f"_bearing_waist{j+1}",g,bearer,"stair_structure",source=s.source+"-DESIGN")
        for x in (u+.13,v-.13):
            prev=None
            for y,h in records:
                d=y+run*.53
                rail.shoe(x,d,h,.087,.092)
                rail.pipe(((x,d,h+.012),(x,d,h+.949)),.020,"metal",8)
                end_pos=(x,d,h+.949)
                if prev:
                    rail.pipe((prev,end_pos),.031,"aluminum",10)
                prev=end_pos
        if j==0:
            points.extend(((a,end+.76,midway),(b,end+.76,midway)))
    guard_y=y1-.073
    rail.beam((x0+.077,guard_y,midway+.932),(x1-.070,guard_y,midway+.932),.050,.061,"metal")
    for n in range(10):
        x=x0+.15+n*(w-.3)/9
        rail.shoe(x,guard_y,midway,.075,.077)
        rail.pipe(((x,guard_y,midway+.01),(x,guard_y,midway+.931)),.019,"aluminum",8)
    P.emit(label+"_mid_landing",g,support,"stair",walk="support",anchor=True,source=s.source+"-DESIGN")
    P.emit(label+"_tread_inserts",g,nose,"tread_edge",source=s.source+"-DESIGN")
    P.emit(label+"_support_mounted_guardrails",g,rail,"railing",walk="obstacle",source=s.source+"-DESIGN")
    points.append((b,approach,top))
    return path(f"L{k}_to_L{k+1}_core{idx+1}",k+1,points,.23,"stairs")


def edge_rails(P,g,s,k,z):
    if k==1:
        return
    for idx,(x,y,a,b) in enumerate(s.cores,1):
        m=Assembly()
        for u,v in (((x-.054,y+.11),(x-.054,b+.018)),
                    ((a+.054,y+.11),(a+.054,b+.018)),
                    ((x-.041,b+.06),(a+.041,b+.06))):
            steps=max(2,math.ceil(math.dist(u,v)/.45))
            for j in range(steps+1):
                t=j/steps
                px=u[0]*(1-t)+v[0]*t
                py=u[1]*(1-t)+v[1]*t
                m.shoe(px,py,z,.079,.080)
                m.pipe(((px,py,z+.016),(px,py,z+.981)),.018,"aluminum",8)
            m.pipe(((*u,z+.986),(*v,z+.986)),.029,"metal",10)
        P.emit(f"L{k}_core{idx}_slab_edge_rails",g,m,"railing",walk="obstacle",source=s.source+"-DESIGN")


def lifts(P,g,s,k,z,top,bounds):
    for j,(x,y,a,b) in enumerate(bounds,1):
        name=f"L{k}_{'west' if j==1 else 'east'}_lift"
        shell,frame,cabinet,source=Assembly(),Assembly(),Assembly(),s.source+"-LIFT"
        is_168=s.number=="168"
        sources=(source,"D168-LIFT-040") if is_168 else source
        half=.507 if is_168 else .64
        o=(x+a)/2
        h=min(top,z+2.37)
        shell.box((x-.18,y-.11,z,x,b+.19,top),"cream")
        shell.box((a,y-.11,z,a+.18,b+.19,top),"cream")
        shell.box((x,b,z,a,b+.19,top),"cream")
        for u,v in ((x-.12,o-half),(o+half,a+.12)):
            shell.box((u,y-.18,z,v,y,top),"cream")
        shell.box((o-half-.01,y-.18,h,o+half+.01,y,top),"cream")
        for u in (o-half-.003,o+half-.057):
            frame.box((u,y-.212,z,u+.060,y+.022,h+.04),"aluminum")
        frame.box((o-half-.004,y-.214,h-.061,o+half+.006,y+.021,h+.029),"aluminum")
        leaf=half-.064
        for u,v in ((o-leaf,o-.012),(o+.012,o+leaf)):
            frame.fillet((u,y-.065,z+.024,v,y+.030,h-.07),"aluminum",.015)
        frame.box((o-half+.032,y-.316,z-.029,o+half-.028,y+.11,z),"granite")
        cabinet.fillet((o+half+.153,y-.208,z+.950,o+half+.293,y-.176,z+1.249),"metal",.015)
        cabinet.fillet((o+half+.193,y-.218,z+1.083,o+half+.247,y-.207,z+1.133),"lamp",.010)
        cabinet.fillet((o-.195,y-.216,h+.049,o+.196,y-.174,h+.206),"board",.016)
        P.emit(name+"_concrete_shaft_walls",g,shell,"wall",walk="obstacle",source=sources)
        P.emit(name+"_closed_landing_leaves_jambs_and_sill",g,frame,"door",walk="obstacle",source=sources)
        P.emit(name+"_push_control_and_position_panel",g,cabinet,"equipment",source=sources)
        if k==1:
            car=Assembly()
            ceiling=2.35 if is_168 else 2.26
            car_floor_top = z + CABIN_FLOOR_TOP
            if is_168:
                car.box((x+.215,y+.225,z-.062,a-.214,b-.203,car_floor_top - STONE_FINISH_M),"precast")
            else:
                car.box((x+.215,y+.225,z-.062,a-.214,b-.203,car_floor_top),"granite")
            for u in (x+.215,a-.271):
                car.box((u,y+.227,z+.004,u+.056,b-.214,z+ceiling),"aluminum")
            car.box((x+.213,b-.269,z+.001,a-.215,b-.207,z+ceiling),"aluminum")
            car.box((x+.213,y+.229,z+ceiling-.002,a-.215,b-.209,z+ceiling+.09),"precast")
            if not is_168:
                car.fillet((o-.409,b-.287,z+.822,o+.410,b-.269,z+1.951),"glass",.024)
                car.pipe(((x+.293,b-.454,z+1.03),(x+.294,b-.321,z+1.02),
                          (a-.287,b-.318,z+1.02),(a-.28,b-.452,z+1.03)),.024,"metal",12)
            lamp_drop = .010 if is_168 else .018
            car.fillet((o-.4,y+.543,z+ceiling-lamp_drop,o+.4,y+1.153,z+ceiling+.001),"lamp",.031)
            P.emit(name+"_stationed_cabin_floor_panel_ceiling_and_rail",g,car,"equipment",
                   source=(source,s.source+"-DESIGN","D168-LIFT-040") if is_168 else (source,s.source+"-DESIGN"))
            if is_168:
                cabin_fitout(P, g, name, (x, y, a, b), z)

