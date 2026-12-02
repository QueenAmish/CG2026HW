"""Building shell, stairs, roof, partitions and usable doorway meshes for 583."""

import math

import numpy as np
from shapely import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from design import (
    A101, A101_SHAPE, A_EDGES, A_FLOORS, A_MAIN, A_REF, AUDIT_CONFLICT_B, B_CORR, B_MAIN,
    B_REF, B_ROUND, B_SKY, CORES, C_MAIN, C_REF, C_ROUND, C_SKY, COURT_A5, ENTRY_LOW,
    ENTRY_STEPS, ROOF, ROUND_ROOFS, R, SITE_REF, SPACES, Z, HALL_CEILING, entry_arc, entry_surface,
    floor_shape, plate_band, stage_depth, stair_boundary
)
from kit import Plane, cube, eased, ellipse, loft, polygons, prism, revolve, rod, shift


def level_refs(key):
    return {"A":A_REF, "B":B_REF, "C":C_REF}[key[0]]


def shell_segments(polygon):
    for poly in polygons(polygon):
        ring=list(orient(poly,sign=1).exterior.coords)
        for start,end in zip(ring[:-1],ring[1:]):
            ux,vy=np.subtract(end,start)
            length=math.hypot(ux,vy)
            if length>.07:
                u=(ux/length,vy/length)
                yield start,end,length,Plane(start,u,(-u[1],u[0]))


def local_door(width,floor_z,center,door_height=2.27):
    return box(center-width*.5,floor_z-.028,center+width*.5,floor_z+door_height)


def assemble_door(add,plane,mid,width,z,depth=.23,height=2.28,open_leaf=True,double=False):
    whole=width*.5
    add("joinery",plane.block(mid-whole-.048,z,mid-whole+.026,z+height+.04,.034,depth+.017))
    add("joinery",plane.block(mid+whole-.026,z,mid+whole+.046,z+height+.04,.034,depth+.017))
    add("joinery",plane.block(mid-whole-.045,z+height-.041,mid+whole+.045,z+height+.047,.035,depth+.017))
    add("stone",plane.block(mid-whole+.022,z-.026,mid+whole-.022,z+.003,-.092,depth+.13))
    if open_leaf:
        multiplier=-1 if double else 1
        starts=[(mid-whole+.02,1)] if not double else [(mid-whole+.02,1),(mid+whole-.021,-1)]
        for hinge,sign in starts:
            span=(width-.08)/(2 if double else 1)
            t=.071
            ob=box(hinge-.025,z+.027,hinge+.025,z+height-.054)
            add("joinery",plane.extrude(ob,t,t+span))
            add("metal",rod([plane.xyz(hinge+sign*.049,z+1.03,t+span-.073),
                             plane.xyz(hinge+sign*.049,z+1.14,t+span-.072)],.016,10),True)
    else:
        add("wood_light",plane.block(mid-whole+.035,z+.025,mid+whole-.035,z+height-.055,.078,.125))


def glazing_bay(add,plane,a,b,mail,zlower,zupper,depth=.34,divisions=2):
    add("glass_matte",plane.block(a+.052,zlower+.052,b-.052,zupper-.042,depth*.71,depth*.71+.029))
    add("joinery",plane.block(a-.029,zlower-.028,a+.051,zupper+.029,.09,depth+.032))
    add("joinery",plane.block(b-.051,zlower-.028,b+.029,zupper+.029,.09,depth+.032))
    for z in (zlower,zupper):
        add("metal",plane.block(a,z-.027,b,z+.027,.086,depth+.039))
    for x in np.linspace(a,b,divisions+1)[1:-1]:
        add("metal",plane.block(x-.025,zlower,x+.025,zupper,.091,depth+.038))
    if zupper-zlower>1.25:
        q=zlower+.72*(zupper-zlower)
        add("metal",plane.block(a,q-.024,b,q+.024,.086,depth+.04))
    if mail:
        add("stone_light",plane.block(a-.080,zlower-.084,b+.080,zlower-.026,-.147,depth+.075))


def window_sequence(length,roomwidth):
    margin=.40
    # One permanent vertical mullion/skin joint remains per structural bay.
    n=max(1,round((length-2*margin)/roomwidth))
    if n==1 and length<1.70:
        return []
    lane=np.linspace(margin,length-margin,n+1)
    return [(float(a),float(b)) for a,b in zip(lane[:-1],lane[1:])]


def render_wing_shell(reg,lvl,plan,roof,windows):
    def remember(plane,a,b,z1,z2,depth):
        windows[lvl].append((plane.xyz(a,z1,depth),plane.xyz(b,z1,depth),z1,z2,plane.d))
    zone=lvl[0]
    f=int(lvl[1:])
    z=Z[lvl]
    zp=Z.get(f"{zone}{f+1}",roof)
    group=lvl
    refs=level_refs(lvl)
    walls=reg.component(f"{lvl}-skin",f"{lvl} 实体开窗外墙","wall",lvl,group,"inferred",refs,"obstacle")
    glass=reg.component(f"{lvl}-glazing",f"{lvl} 深窗洞、窗框及石窗台","window",lvl,group,"photo_estimated",refs,"obstacle")
    relief=reg.component(f"{lvl}-elevational-trim",f"{lvl} 实体表面分格和收口","trim",lvl,group,"inferred",refs)
    for start,end,le,pl in shell_segments(plan):
        if le<.50:
            continue
        at=(np.array(start)+end)*.5
        east=np.isclose(start[0],14.74,atol=.04) and np.isclose(end[0],14.74,atol=.04)
        depth=.32 if zone!="A" else .34
        facade_north=start[0]>end[0]
        short_edge=abs(pl.u[1])>.74
        if zone=="A" and f==1 and max(start[1],end[1])<-20.25 and abs(pl.u[0])>.94:
            vals=sorted([(24.879-start[0])/pl.u[0],(25.47-start[0])/pl.u[0]])
            left=max(vals[0],0.)
            right=min(vals[1],le)
            if right-left>.035:
                walls("wall",pl.block(left,z-.19,right,zp,0.,depth))
            continue
        if zone=="A" and abs(pl.u[1])>.92 and at[0]>24.:
            ndoor=f==1
            hole_data=[]
            for a,b in window_sequence(le,3.12):
                center=(a+b)*.5
                y = pl.xyz(center,z)[1]
                low, high=z+(.18 if ndoor else .57),zp-.46
                if ndoor and abs(y)<6.0:
                    w=min(2.14,b-a-.32)
                    # Open a genuine bank of double front doors.
                    hole=local_door(w,z,center,2.47)
                    hole_data.append(hole)
                    assemble_door(glass,pl,center,w,z,.32,height=2.47,open_leaf=True,double=True)
                else:
                    s,e=a+.16,b-.16
                    if e-s>.24:
                        hole_data.append(box(s,low,e,high))
                        glazing_bay(glass,pl,s,e,True,low,high,depth,3)
                        remember(pl,s,e,low,high,depth)
            form=box(0.,z-.19,le,zp).difference(unary_union(hole_data))
            walls("wall",pl.extrude(form,.0,depth))
            lower_band=form.intersection(box(0,z+.024,le,z+.147))
            relief("stone",pl.extrude(lower_band,-.055,.014))
            if f==1:
                mid=(0.-start[1])/pl.u[1]
                relief("wall",pl.block(mid-3.75,zp-.460,mid+3.75,zp+.077,-.115,-.018))
                relief("stone_light",pl.block(mid-3.78,zp-.477,mid+3.78,zp-.45,-.143,-.045))
            relief("stone_light",pl.block(.005,zp-.259,le-.005,zp-.072,-.098,.018))
            for q in np.arange(z+.22,zp-.25,.127):
                sb=LineString([(0.,q),(le,q)]).intersection(form)
                for part in sb.geoms if hasattr(sb,"geoms") else (sb,):
                    if part.length>.10:
                        a=min(p[0] for p in part.coords)
                        b=max(p[0] for p in part.coords)
                        relief("mortar",pl.block(a+.012,q-.003,b-.012,q+.003,-.009,.001))
            continue
        holes=[]
        is_a_west=zone=="A" and abs(pl.u[1])>.9 and at[0]<15.05
        if is_a_west and f==1:
            y0,y1=sorted([start[1],end[1]])
            hall_start=min(y0,max(y0,-34.30))
            hall_end=min(y1,-14.735)
            if hall_end-hall_start>.07:
                e=sorted([(hall_start-start[1])/pl.u[1],(hall_end-start[1])/pl.u[1]])
                holes.append(box(e[0],z-.205,e[1],HALL_CEILING+.028))
            for p,q in [(-15.10,-4.55),(-1.75,1.5),(5.39,18.95)]:
                lo=max(y0,p)
                hi=min(y1,q)
                if hi-lo<.37:
                    continue
                along=sorted([(lo-start[1])/pl.u[1],(hi-start[1])/pl.u[1]])
                holes.append(box(along[0],z-.21,along[1],z+2.48))
        elif zone in "BC" and east:
            if zone=="B" and f<=2:
                t=sorted([(-34.39-start[1])/pl.u[1],(-14.71-start[1])/pl.u[1]])
                low=max(0.,t[0])
                high=min(le,t[1])
                if high-low>.06:
                    holes.append(box(low,z-.19,high,HALL_CEILING+.028))
            if f==1:
                target=-13.16 if zone=="B" else 13.48
                c=(target-start[1])/pl.u[1]
                if .60<c<le-.60:
                    height=Z["A1"]+2.44-z if zone=="B" else 2.56
                    holes.append(local_door(2.65 if zone=="B" else 2.42,z,c,height))
                    # The finished path transitions through the opening, using the outer facade edge.
            else:
                zlow,zhigh=z+1.0,zp-.61
                if zone=="B" and f==2:
                    zlow=max(zlow,HALL_CEILING+.10)
                for a,b in window_sequence(le,4.59):
                    if b-a>2.5:
                        holes.append(box(a+.79,zlow,b-.79,zhigh))
                        glazing_bay(glass,pl,a+.79,b-.79,True,zlow,zhigh,depth,3)
        else:
            exit_positions=[]
            if f==1 and zone=="B" and not short_edge and -11.75<at[1]<-11.50:
                axis=(-13.0 if pl.u[0]>0 else 13.65)
                low,high=sorted([start[0],end[0]])
                if low<13.65<high:
                    at_open=(13.65-start[0])/pl.u[0]
                    holes.append(box(max(0.,at_open-1.17), Z["A1"]-.04,
                                     min(le,at_open+1.12), zp-.04))
                    exit_positions.append(at_open)
            if f==1 and zone=="B" and at[1]<-34.0 and not short_edge:
                x0,x1=sorted([start[0],end[0]])
                if x0<-1.05<x1:
                    exit_positions.append((-1.05-start[0])/pl.u[0])
            if f==1 and zone=="C" and short_edge and at[0]<-38.0 and min(start[1],end[1])<24.5<max(start[1],end[1]):
                exit_positions.append((24.5-start[1])/pl.u[1])
            for center in exit_positions:
                if center>1.06 and le-center>1.06:
                    holes.append(local_door(1.94,z,center,2.40))
                    assemble_door(glass,pl,center,1.94,z,depth,2.4,True,True)
            pitch=(3.21 if zone=="B" else 3.69) if not short_edge else 2.72
            for j,(a,b) in enumerate(window_sequence(le,pitch)):
                if any(a-.14<k<b+.14 for k in exit_positions):
                    continue
                if le<2.0 or b-a<1.3:
                    continue
                lower=z+(.86 if zone!="A" else 1.03)+(.12 if short_edge else .0)
                upper=zp-(.68 if short_edge else .57)
                if upper-lower<.48:
                    continue
                inner=.19 if zone=="C" and f<4 and not short_edge else .36
                s,e=a+inner,b-inner
                if e-s<.42:
                    continue
                holes.append(box(s,lower,e,upper))
                glazing_bay(glass,pl,s,e,True,lower,upper,depth,2 if short_edge else 3)
                remember(pl,s,e,lower,upper,depth)
                if zone!="A" and (j+f)%4==0 and le>7 and f>1:
                    a2=min(b-.29,max(s+.27,e-.49))
                    relief("trim",pl.block(a2-.26,lower-.50,a2+.29,lower-.16,-.24,-.02))
                    for k in range(7):
                        relief("metal",pl.block(a2-.22,lower-.457+k*.038,a2+.25,lower-.446+k*.038,-.249,-.232))
                if zone=="C" and (j%3==1) and not short_edge:
                    relief("stone",pl.block(a-.075,z+.023,a+.06,zp-.046,-.10,.014))
        form=box(0.,z-.18,le,zp).difference(unary_union(holes))
        walls("wall" if zone=="A" else ("plaster" if short_edge else "brick"),pl.extrude(form,.0,depth))
        if le>1.0:
            relief("stone",pl.extrude(form.intersection(box(.005,z+.035,le-.005,z+.17)),-.072,.02))
            upper_trim=form.intersection(box(.005,zp-.343,le-.005,zp-.179))
            relief("stone_light",pl.extrude(upper_trim,-.085,.015))
            if zone in "BC":
                for i in range(1,max(2,round(le/2.98))):
                    t=le*i/max(2,round(le/2.98))
                    if any(hole.bounds[0]-.12<t<hole.bounds[2]+.12 for hole in holes):
                        continue
                    relief("mortar",pl.block(t-.006,z+.176,t+.006,zp-.346,-.011,.005))


def build_floors(reg):
    windows={lvl:[] for lvl in Z}
    for key,z in Z.items():
        q=reg.component(f"{key}-slab",f"{key} 分区楼板","floor",key,key,"inferred",level_refs(key),"both")
        q("floor",prism(floor_shape(key),z-.252,z))
        if key[0]=="A":
            render_wing_shell(reg,key,A_MAIN,ROOF["A"],windows)
        elif key[0]=="B":
            render_wing_shell(reg,key,B_MAIN,ROOF["B"],windows)
        else:
            render_wing_shell(reg,key,C_MAIN,ROOF["C"],windows)

    # The A101 floor is enclosed, with a live stepped bowl under the A/B interface.
    parts=reg.component("A101-tiered-floor","A101 实体座区阶地和舞台","floor","A1","A1","inferred",("FS-23","FS-24"),"both","A1-101")
    points=sorted(set([A101[1],A101[3]]+[-16.7-i*1.17 for i in range(11)]))
    for a,b in zip(points[:-1],points[1:]):
        z=stage_depth((a+b)*.5)
        parts("floor",cube(A101[0]+.064,a,A101[2]-.063,b,z-.292,z))
    z=stage_depth(-31.)
    parts("wood",eased(A101[0]+.58,-34.00,A101[2]-.53,-30.71,z,z+.32,.056))
    c=reg.component("A101-stage-steps","A101 台口两段实踏步","stair","A1","A1","inferred",("FS-23",),"both","A1-101")
    for x in [6.10,A101[2]-1.65]:
        for k in range(3):
            a=-30.71+.27*k
            c("wood_light",cube(x-.57,a,x+.57,a+.27,stage_depth(-31.2)-.21,z+.08*(3-k)))

    pad=reg.component("A101-acoustic-ceiling","讲堂连贯厚板与槽形悬吊顶","ceiling","A1","A1","photo_estimated",("FS-23",),"obstacle","A1-101")
    h=HALL_CEILING
    pad("plaster",prism(A101_SHAPE,h-.017,h+.23))
    for y in (-30.1,-26.9,-23.5,-20.4,-17.1):
        pad("stone_light",eased(5.31,y-.046,24.55,y+.615,h-.255,h-.071,.044))
        for x in np.arange(6.3,24.0,1.58):
            pad("fixture_light",revolve(x,y+.26,[(h-.267,.052),(h-.251,.074),(h-.237,.074)],16),True)
    pad("wall",eased(5.0,-34.1,5.42,-14.86,h-.65,h-.03,.04))
    pad("wall",eased(24.43,-34.1,24.84,-14.86,h-.65,h-.03,.04))
    # Rebuild the low eastern indoor junction independently of the original outline.
    join=reg.component("A5-core-roof","旧图示局部 A5 试显连接体","roof","A4","Roof A","inferred",("FS-04",))
    join("roof_shell",prism(COURT_A5.buffer(.21,join_style=2),28.68,29.10))
    for x in [11.57,16.05]:
        join("stone",cube(x,-5.8,x+.22,5.53,25.55,28.70))
    for y in [-5.8,5.27]:
        join("stone",cube(11.6,y,16.23,y+.22,25.55,28.7))
    for x,y in [(14.22,-.82),(12.3,3.45)]:
        join("equipment",cube(x-.54,y-.56,x+.54,y+.56,29.10,29.41))
    return windows


def inscribed_windows(room, weft, origin, inward, width, ceiling, windows):
    if room.number=="101" or room.use in {"technical","restroom","storage"}:
        return []
    entries=[]
    d=np.asarray(inward)
    axis=np.asarray(weft)
    for begin,end,z0,z1,inner in windows:
        if float(d@inner)<.96:
            continue
        m=(np.asarray(begin[:2])+end[:2])*.5-np.asarray(origin)
        depth=-(m@d)
        if not .025<depth<1.77:
            continue
        x0,x1=sorted(((np.asarray(begin[:2])-origin)@axis,(np.asarray(end[:2])-origin)@axis))
        left=max(.22,x0+.061)
        right=min(width-.23,x1-.061)
        high=min(ceiling-.245,z1-.064)
        if right-left>.53 and high-z0>.55:
            entries.append((left,right,z0+.103,high,float(depth)))
    return entries


def thin_partitions(reg,windows):
    for lvl,rooms in SPACES.items():
        for room in rooms:
            z=room.z
            height=(HALL_CEILING-stage_depth(-22.) if room.number=="101" else min(3.50,Z.get(f"{lvl[0]}{int(lvl[1:])+1}",ROOF[lvl[0]])-z-.20))
            zz=HALL_CEILING if room.number=="101" else z+height
            a,b,c,d=room.bounds
            add=reg.component(f"{room.id}-partition",f"{room.label} · 墙体门框","wall",lvl,lvl,"inferred",room.reference,"obstacle",room.id)
            treat=reg.component(f"{room.id}-door",f"{room.label} · 实门及门槛","door",lvl,lvl,"inferred",room.reference,"both",room.id)
            u,v,_,_,width=room.portal()
            edges=[
                ("S",(a,b),(1.,0.),(0.,1.),c-a,u-a),
                ("E",(c,b),(0.,1.),(-1.,0.),d-b,v-b),
                ("N",(c,d),(-1.,0.),(0.,-1.),c-a,c-u),
                ("W",(a,d),(0.,-1.),(1.,0.),d-b,d-v)
            ]
            for side,pt,direction,interior,length,center in edges:
                plane=Plane(pt,direction,interior)
                low=stage_depth(-33.)-.281 if room.number=="101" else z-.02
                is_door=side==room.door[0]
                width_open=width
                inside=box(0.,low,length,zz)
                if is_door:
                    inside=inside.difference(local_door(width_open,z,center))
                holes=inscribed_windows(room,direction,pt,interior,length,zz,windows[lvl])
                if holes:
                    inside=inside.difference(unary_union([box(q[0],q[2],q[1],q[3]) for q in holes]))
                thickness=.22 if room.number=="101" else .153
                for l,r,lo,hi,reach in holes:
                    add("stone_light",plane.block(l-.035,lo-.039,l+.029,hi,-reach+.027,thickness+.036))
                    add("stone_light",plane.block(r-.029,lo-.039,r+.037,hi,-reach+.02,thickness+.036))
                    add("stone_light",plane.block(l-.028,lo-.07,r+.028,lo,-reach+.02,thickness+.09))
                    add("plaster",plane.block(l-.013,hi,r+.013,hi+.056,-reach+.02,thickness+.035))
                add("plaster",plane.extrude(inside,0,thickness))
                zband=z+.082
                for l,r in [(0.,length)] if not is_door else [(0.,center-width*.5),(center+width*.5,length)]:
                    if r-l>.06:
                        add("stone",plane.block(l+.006,zband-.082,r-.006,zband,thickness,thickness+.023))
                if is_door:
                    assemble_door(treat,plane,center,width_open,z,thickness,open_leaf=True,double=width_open>1.45)
                    add("metal",plane.block(center-width*.5-.185,z+1.528,center-width*.5-.032,z+1.654,-.022,.009))
            if room.number=="101":
                continue
            # A proper suspended landing plenum remains above both teaching rooms and laboratories.
            ceiling=reg.component(f"{room.id}-ceiling",f"{room.label} · 灯具与吊顶","ceiling",lvl,lvl,"photo_estimated" if room.number in {"106","401","501","502","503"} else "inferred",room.reference,"obstacle",room.id)
            false_z=zz-.35
            if room.use=="wet" or room.number=="106":
                for j,yv in enumerate(np.linspace(b+.85,d-.64,max(2,round((d-b)/1.31)))):
                    ln=(c-a)*(.74 if j%2 else .81)
                    x=(a+c)*.50
                    ceiling("metal",rod([(x-ln*.53,yv,false_z+.13),(x+ln*.53,yv,false_z+.13)],.064,12),True)
                    for xx in (x-ln*.4,x,x+ln*.4):
                        ceiling("metal",rod([(xx,yv,false_z+.13),(xx,yv,zz+.015)],.017,9),True)
                    ceiling("fixture_light",eased(x-ln*.5,yv+.12,x+ln*.5,yv+.188,false_z-.11,false_z-.035,.014))
            else:
                ceiling("plaster",cube(a+.15,b+.15,c-.15,d-.15,false_z+.006,false_z+.08))
                for xv in np.linspace(a+.68,c-.68,max(2,round((c-a)/1.83))):
                    ceiling("stone",cube(xv-.009,b+.15,xv+.009,d-.15,false_z-.010,false_z+.006))
                for yv in np.linspace(b+.83,d-.83,max(2,round((d-b)/1.65))):
                    ceiling("stone",cube(a+.15,yv-.009,c-.15,yv+.009,false_z-.01,false_z+.006))
                    for xv in np.linspace(a+.72,c-.72,max(2,round((c-a)/3.1))):
                        ceiling("fixture_light",eased(xv-.24,yv-.14,xv+.24,yv+.14,false_z-.042,false_z+.012,.008))


def two_flight(reg,level,hi,core):
    low=Z[level]
    rise=hi-low
    shape=core.bounds
    half=math.ceil(rise/(2*.183))
    tread=(core.run-1.28)/half
    mid=rise*.5
    p0,p1,p2,p3=.10,core.width*.5-.08,core.width*.5+.08,core.width-.10
    h=.12
    up=reg.component(f"{level}-up-stairs",f"{level} 双跑实体梯段和中间休息台","stair",level,level,"inferred",level_refs(level),"both")
    rail=reg.component(f"{level}-up-handrails",f"{level} 楼梯栏杆和净空防护","rail",level,level,"inferred",level_refs(level),"obstacle")
    samples=[]
    for k in range(half):
        a=k*tread
        b=(k+1)*tread
        z=low+mid*(k+1)/half
        up("stone_light",cube(*shape(a,b,p0,p1),z-.51,z))
        samples.append([*core.xy((a+b)*.5,(p0+p1)*.5),z])
    turn=core.run-1.28
    up("stone",cube(*shape(turn,core.run+.065,.03,core.width-.03),low+mid-.27,low+mid))
    t=turn+.78
    samples.extend([[*core.xy(t,(p0+p1)*.5),low+mid],[*core.xy(t,(p2+p3)*.5),low+mid]])
    for k in range(half):
        b=turn-k*tread
        a=turn-(k+1)*tread
        z=low+mid+mid*(k+1)/half
        up("stone_light",cube(*shape(a,b,p2,p3),z-.51,z))
        samples.append([*core.xy((a+b)*.5,(p2+p3)*.5),z])
    for side,ascending in [(p0,True),(p3,False)]:
        nodes=[]
        for k in range(half+1):
            q=k*tread
            z=low+(q/(turn))*mid if ascending else hi-(q/turn)*mid
            if k%3==0 or k==half:
                point=core.xy(q,side)
                rail("metal",rod([(*point,z+.036),(*point,z+1.0)],.021,10),True)
            nodes.append((*core.xy(q,side),z+1.0))
        rail("metal",rod([nodes[0],nodes[-1]],.028,12),True)
        for h_off in [.43,.72]:
            p=(*nodes[0][:2],nodes[0][2]-h_off)
            q=(*nodes[-1][:2],nodes[-1][2]-h_off)
            rail("metal",rod([p,q],.013,10),True)
    # Spine between flights leaves clear lanes and presents a closed side stringer.
    mid_v=(p1+p2)*.5
    rail("metal",rod([(*core.xy(.04,mid_v),low+1.08),(*core.xy(turn+.05,mid_v),low+mid+1.08)],.028,12),True)
    rail("metal",rod([(*core.xy(.04,mid_v),hi+1.08),(*core.xy(turn+.05,mid_v),low+mid+1.08)],.028,12),True)
    for k in range(5):
        x=.12+(turn-.12)*k/4
        z=low+mid*x/turn
        rail("metal",rod([(*core.xy(x,mid_v),z),(*core.xy(x,mid_v),hi+.95-mid*x/turn)],.018,8),True)
    return [
        [*core.xy(-.38,(p0+p1)*.5),low],
        *samples,
        [*core.xy(-.4,(p2+p3)*.5),hi],
    ]


def floor_stairs(reg):
    routes={}
    for wing,stair in CORES.items():
        n=int(max(x[1:] for x in Z if x[0]==wing))
        for i in range(1,n):
            key=f"{wing}{i}"
            routes[key]=two_flight(reg,key,Z[f"{wing}{i+1}"],stair)
    return routes


def guard(add, points, z, face="."):
    if len(points)<2:
        return
    for a,b in zip(points[:-1],points[1:]):
        span=math.dist(a,b)
        if span<.08:
            continue
        add("metal",rod([(*a,z+1.065),(*b,z+1.065)],.033,14),True)
        n=max(2,round(span/1.28)+1)
        nx,ny=(np.array(b)-a)/span
        normal=(-ny,nx)
        frame=Plane(a,(nx,ny),normal)
        for f in np.linspace(0.,span,n):
            x,y=frame.xyz(f,0.)[:2]
            add("metal",rod([(x,y,z+.028),(x,y,z+1.065)],.021,9),True)
        for l,r in zip(np.linspace(0,span,n)[:-1],np.linspace(0,span,n)[1:]):
            add("glazing",frame.block(l+.045,z+.14,r-.045,z+.99,-.008,.008))


def atrium_details(reg):
    for key,z in Z.items():
        wing=key[0]
        f=int(key[1:])
        if wing=="B" and f>1:
            shell=reg.component(f"{key}-atrium-guard",f"{key} 天井玻璃栏与横桥收口","rail",key,key,"photo_estimated",("FS-07","FS-21"),"obstacle")
            last=4.51 if key=="B2" else 9.3
            slots=([-21.97,-9.02,-6.65,last] if f%2==0 else [-21.97,-17.05,-14.78,last])
            for i in [0,2]:
                a,b=slots[i:i+2]
                for y in [-25.35,-21.83]:
                    guard(shell,[(a,y),(b,y)],z)
            for x in slots:
                guard(shell,[(x,-25.35),(x,-21.83)],z)
            for x in [-21.8,-14.7,-6.6,last-.18]:
                shell("metal",eased(x-.13,-25.73,x+.13,-25.43,z+.011,Z.get(f"B{f+1}",ROOF["B"])+.04,.017))
        if wing=="C" and f>=5:
            frame=reg.component(f"{key}-lightwell-guard",f"{key} 高区采光廊护栏","rail",key,key,"inferred",C_REF,"obstacle")
            for a,b in [(-25.,-4.83),(-2.28,9.5)]:
                for y in (22.,26.03):
                    guard(frame,[(a,y),(b,y)],z)
                for x in (a,b):guard(frame,[(x,22.),(x,26.03)],z)
        if key=="A2":
            row=reg.component("A2-entry-gallery-rail","A2 入口挑空护栏","rail",key,key,"inferred",A_REF,"obstacle")
            guard(row,[(25.10,-4.62),(20.1,-4.62),(20.1,4.75),(25.11,4.75)],z)


def lift_doors(reg):
    for i in range(1,10):
        key=f"C{i}"; z=Z[key]; hi=Z.get(f"C{i+1}",ROOF["C"])
        a=reg.component(f"{key}-lift-outer","C 双梯大堂与井道实体套间","wall",key,key,"inferred",("FS-13","FS-19"),"obstacle")
        w=reg.component(f"{key}-lift-controls","双电梯门、门套及召唤按钮模型","equipment",key,key,"documented",("FS-19",),"obstacle",f"{key}-LIFT")
        p=Plane((9.91,24.05),(1.,0.),(0.,1.))
        cut=box(0,z-.17,4.68,hi-.19)
        for mid in [1.32,3.44]:
            cut=cut.difference(local_door(1.56,z,mid,2.26))
            assemble_door(w,p,mid,1.56,z,.19,2.26,False)
            w("metal",p.block(mid+.82,z+.87,mid+.91,z+1.23,-.053,.01))
            w("fixture_light",p.block(mid+.844,z+.993,mid+.893,z+1.041,-.066,-.049))
        a("plaster",p.extrude(cut,0,.23))
        a("wall",cube(9.96,24.0,10.86,28.17,z-.18,hi-.16))
        a("wall",cube(14.35,24.0,14.64,28.17,z-.18,hi-.16))
        a("wall",cube(10.64,27.91,14.45,28.17,z-.18,hi-.16))
        a("wall",cube(12.35,24.,12.60,28.17,z-.18,hi-.16))
        reg.room(f"{key}-LIFT",key,"C 双电梯厅","circulation","documented",[f"{key}-lift-controls"])
