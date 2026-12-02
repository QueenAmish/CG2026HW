"""Physical rooms, doors, floor boring and walkable stair geometry for every level."""
import math
from collections import defaultdict

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from design import (A, AI, AUD, B, BASE, BI, C, CORES, CORRIDOR_REFS, EAVE,
                    LOFT, LOFT_SIDE, Z, assign_rooms)
from fixtures import bench_row_chair, cabinet, room_props, rolling_cart, rounded_armchair
from kit import Plane, cube, eased, ellipse, loft, oval, polygons, prism, revolve, rod, shift
from roof_shell import center_underside

REFERENCES=("ZS-03","ZS-05","ZS-10","ZS-23","ZS-24")


def add_comp(g,key,name,role,level,sources=REFERENCES,room=None,walk="obstacle",state="inferred",group=None):
    return g.component(key,name,role,level,group or level,state,sources,walk,room)


def plates(g):
    outs={}
    rooms=box(-A+.065,-B+.065,A-.065,B-.065)
    for i,(key,z) in enumerate(Z.items()):
        shape=rooms if i<3 else box(-LOFT,-LOFT_SIDE,LOFT,LOFT_SIDE)
        if i:
            shape=shape.difference(unary_union([o.domain() for o in CORES]))
        element=add_comp(g,"floor-"+key,key+"水平楼板与留空梯井","floor",key,walk="support")
        element("wall",prism(shape,z-(.254 if i else .29),z-.032))
        element("floor" if i<3 else "attic-floor",prism(shape,z-.032,z))
        outs[key]=shape
    return outs


def ceiling_at(level,v):
    if level=="L4":
        return center_underside(v)
    if level=="L3":
        return Z["L4"]-.27
    return Z[f"L{int(level[1])+1}"]-.267


def room_walls(g,layout):
    for level,rooms in layout.items():
        groups=defaultdict(list)
        doors=defaultdict(list)
        z=Z[level]
        for ob in rooms:
            a,b,c,d=ob.bounds
            for side,axis,loc,f0,f1 in (
                ("S","u",b,a,c),("N","u",d,a,c),("W","v",a,b,d),("E","v",c,b,d)):
                exterior=abs(loc)>=(BI-.001 if axis=="u" else AI-.001)
                if level!="L4" and exterior:
                    continue
                groups[(axis,round(loc,4))].append((f0,f1))
                if side==ob.door_side:
                    doors[(axis,round(loc,4))].append(ob)
        # Close the sides of the stairwell at each corridor, leaving access round the flight.
        for core in CORES:
            u0,v0,u1,v1=core.domain().bounds
            groups[("u",v1 if core.direction>0 else v0)].append((u0,u1))
            groups[("v",u1 if core.direction>0 else u0)].append((v0,v1))
        add=add_comp(g,f"partitions-{level}","真门洞、净空与踢脚线 "+level,"wall",level)
        for (axis,loc),intervals in groups.items():
            plane=Plane((0,loc),(1,0),(0,1)) if axis=="u" else Plane((loc,0),(0,1),(1,0))
            cuts=doors.get((axis,loc),[])
            maxz=ceiling_at(level,loc) if axis=="u" else ceiling_at(level,0)
            allwalls=[box(a,z-.011,b,maxz+.035) for a,b in intervals]
            wall=unary_union(allwalls)
            a,_,b,_=wall.bounds
            if axis=="v" and level=="L4":
                vv=np.linspace(a,b,38)
                section=Polygon([(a,z-.012),(b,z-.012)]+[(v,ceiling_at(level,v)+.05) for v in reversed(vv)])
                wall=wall.intersection(section)
            void=unary_union([box(s.door_center-s.door_width/2,z-.027,
                                  s.door_center+s.door_width/2,z+2.235) for s in cuts])
            wall=wall.difference(void)
            add("plaster",plane.extrude(wall,-.074,.074))
            toe=wall.intersection(box(a,z-.008,b,z+.087))
            add("reveal",plane.extrude(toe,-.091,-.071))
            add("reveal",plane.extrude(toe,.071,.091))
            for row in cuts:
                room_door(g,row,level,z)
        light_layout(g,level,rooms)


def room_door(g,space,level,z):
    x,v,normal=space.door_anchor()
    u=space.door_center
    w=space.door_width
    add=add_comp(g,"door-"+space.key,space.name+"门套、闭合硬件与敞开门扇","door",level,
                 space.sources,room=space.key,state="inferred")
    angle=math.atan2(normal[1],normal[0])-math.pi/2
    def part(mat,item,smooth=False):
        add(mat,shift(item,x,v,z,angle),smooth)
    for m in (-w/2,w/2):
        part("reveal",eased(m-.035,-.094,m+.035,.097,-.009,2.226,.011))
    part("reveal",eased(-w/2-.038,-.092,w/2+.038,.088,2.197,2.26,.011))
    part("plaque_id",eased(w/2+.106,-.108,w/2+.291,-.079,1.548,1.672,.005))
    count=2 if w>1.67 else 1
    def wing(mat,item,smooth=False):
        vertices,faces=item
        if space.use=="auditorium":
            vertices=[(u,-y,h) for u,y,h in vertices]
            faces=[f[::-1] for f in faces]
        part(mat,(vertices,faces),smooth)

    for k in range(count):
        side=-1 if k else 1
        a=side*(w*.5-.058)
        length=(w-.095)/count
        toward=.109
        local=shift(eased(-.028,.014,.028,length,.021,2.166,.012),a,toward)
        wing("wood_light",local)
        finish="joinery" if space.use=="auditorium" else "wood"
        for f in (-1,1):
            yy=.043 if f>0 else -.043
            zz=1.01
            wing("metal",rod([(a+yy,toward+length-.173,zz-.078),
                             (a+yy,toward+length-.158,zz+.045)],.012,13),True)
            wing(finish,eased(a+yy-.006,toward+.17,a+yy+.006,toward+length-.11,.089,2.076,.004))


def ceiling_mesh(v_bounds,u_bounds):
    a,b=v_bounds
    x,y=u_bounds
    vv=np.linspace(a,b,32)
    top=[(u,v,ceiling_at("L4",v)) for v in vv for u in (x,y)]
    n=len(top)
    low=[(u,v,z-.065) for u,v,z in top]
    upper=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(vv)-1)]
    edge=[0,1]+list(range(3,n,2))+list(range(n-2,0,-2))
    wrap=[(j,i,n+i,n+j) for i,j in zip(edge,edge[1:]+edge[:1])]
    return top+low,upper+[tuple(n+i for i in r[::-1]) for r in upper]+wrap


def light_layout(g,level,rooms):
    z=Z[level]
    add=add_comp(g,f"ceiling-{level}","实体吊顶、灯罩及线路盒 "+level,"ceiling",level)
    light=add_comp(g,f"luminaires-{level}","各室平板灯和走廊灯组合","fixture",level)
    if level=="L4":
        panes=ceiling_mesh((-LOFT_SIDE,LOFT_SIDE),(-LOFT,LOFT))
        add("wall",panes)
    for space in rooms:
        if space.use=="auditorium":
            continue
        a,b,c,d=space.bounds
        width=c-a
        n=max(1,round(width/3.7))
        count=1 if d-b<5.0 or level=="L4" else 2
        for u in np.linspace(a+.55+width/(n*4),c-.55-width/(n*4),n):
            for v in np.linspace(b+(d-b)*.38,b+(d-b)*.64,count):
                halfx=.451 if level!="L4" else .60
                halfv=.235
                def span(v):
                    return ceiling_at(level,v)-(.066 if level=="L4" else .14)
                bbox=[(u-halfx,v-halfv),(u+halfx,v-halfv),(u+halfx,v+halfv),(u-halfx,v+halfv)]
                l0=[(x,y,span(y)-.030) for x,y in bbox]
                l1=[(x,y,span(y)+.039) for x,y in bbox]
                light("metal",loft([l0,l1]))
                shrink=[(u+(x-u)*.92,v+(y-v)*.86) for x,y in bbox]
                light("fixture_light",loft([[(x,y,span(y)+h) for x,y in shrink] for h in (-.045,-.020)]))
        if level!="L4":
            w=box(a+.054,b+.052,c-.054,d-.054)
            top=ceiling_at(level,0)-.035
            add("plaster",prism(w,top-.074,top))
    for u in np.linspace((-LOFT if level=="L4" else -AI)+1.2,(LOFT if level=="L4" else AI)-1.3,12):
        at=ceiling_at(level,0)-.15
        light("fixture_light",eased(u-.42,-.110,u+.42,.110,at,at+.049,.012))
    if level=="L4":
        beam=add_comp(g,"attic-structural-knees","斜顶实拍显出的支木梁与斜撑","structure",level,
                      ("ZS-03","ZS-24"),state="photo_estimated")
        for u in (-12.82,-6.84,-.82,5.18,11.96):
            for s in (-1,1):
                def rib(v,z):
                    return [(u-.147,v-.063,z-.203),(u+.147,v-.063,z-.203),
                            (u+.147,v+.065,z+.018),(u-.147,v+.065,z+.018)]
                beam("plaster",loft([rib(s*m,ceiling_at(level,m)) for m in (2.65,3.10,3.74,4.47,5.36)]))


def stair_profile(start,end,z0,z1,n):
    head=[(start,z0-.24)]
    approaches=[]
    for i in range(n):
        a=start+(end-start)*i/n
        b=start+(end-start)*(i+1)/n
        z=z0+(z1-z0)*(i+1)/n
        r=.012*math.copysign(1,end-start)
        head.extend(((a,z-.025),(a+r,z),(b,z)))
        approaches.append(((a+b)/2,z))
    head.append((end,z1-.243))
    return Polygon(head),approaches


def stairs(g):
    routes={}
    for core in CORES:
        xx,yy=core.map(0.,0.)
        axis=core.direction
        frame=Plane((xx,yy),(axis,0),(0,axis))
        for layer,next_layer in zip(Z,list(Z)[1:]):
            z0,z1=Z[layer],Z[next_layer]
            levels=z1-z0
            n=math.ceil(levels/(2*.177))
            mid=(z0+z1)*.5
            ctrs=(.78,2.775)
            turn=4.16
            support=add_comp(g,f"{core.key}-two-flights-{layer}","实体双跑和楼梯平台 "+layer,"stair",layer,
                             ("ZS-01","ZS-24"),walk="support",group="Stairs")
            rail=add_comp(g,f"{core.key}-handrail-{layer}","梯口实栏杆、竖件和扶手 "+layer,"railing",layer,
                          ("ZS-01","ZS-24"),group="Stairs")
            p,a=stair_profile(0.,turn,z0,mid,n)
            r,b=stair_profile(turn,0.,mid,z1,n)
            for polygon,at in ((p,ctrs[0]),(r,ctrs[1])):
                support("stone_soft",frame.extrude(polygon,at-.702,at+.702))
            support("stone_light",prism(core.domain(turn,5.81,.075,3.55),mid-.25,mid))
            rises=[]
            for edge,sequence in ((ctrs[0]+.672,a),(ctrs[1]-.672,b)):
                bar=[]
                for h,(m,z) in enumerate(sequence):
                    zz=z+.916
                    x,y=core.map(m,edge)
                    bar.append((x,y,zz))
                    if h%2==0:
                        rail("metal",rod([(x,y,z+.011),(x,y,zz)],.013,12),True)
                rail("wood_light",rod(bar,.029,13),True)
            for v in (.13,3.49):
                x,y=core.map(5.46,v)
                rail("metal",rod([(x,y,mid),(x,y,mid+.914)],.022,14),True)
            u0,v0=core.map(5.44,.13)
            u1,v1=core.map(5.44,3.49)
            rail("wood_light",rod([(u0,v0,mid+.915),(u1,v1,mid+.915)],.027,13),True)
            def point(q,p,z):
                return (*core.map(q,p),z)
            routes[(core.key,next_layer)]=[
                point(-.85,ctrs[0],z0),point(-.20,ctrs[0],z0),*[point(q,ctrs[0],z) for q,z in a],
                point(4.76,ctrs[0],mid),point(4.76,ctrs[1],mid),
                *[point(q,ctrs[1],z) for q,z in b],point(-.24,ctrs[1],z1),point(-.85,ctrs[1],z1)]
    return routes


def hall_307(g,space,z):
    label=space.key
    refs=space.sources
    seats=add_comp(g,"seats-307","307逐座带开孔底壳、转轴、填充和一体靠背","furniture","L3",refs,label,
                   state="photo_estimated")
    platform=add_comp(g,"tiers-307","307封闭梯座、侧面踏步和舞台","floor","L3",refs,label,walk="support")
    light_bank=add_comp(g,"stage-307","307卷幕、细杆麦克风、讲台、侧帘与吸声格","equipment","L3",refs,label,
                        state="photo_estimated")
    lo=11.51
    rows=8
    step=.823
    depths=[]
    for i in range(rows):
        a=lo+i*step
        b=a+step
        x=(a+b)*.5
        level=z+(rows-1-i)*.132
        depths.append((x,level))
        if level>z+.003:
            platform("attic-floor",prism(box(a,-5.68,b,5.68),z-.015,level))
        for side in (-1,1):
            for j in range(6):
                v=side*(.93+.625*j)
                bench_row_chair(seats,x,v,level,math.pi/2)
    stage_height=z+.207
    platform("wood_light",prism(box(18.51,-5.89,20.59,5.89),z-.007,stage_height))
    for v in (-4.85,4.85):
        platform("wood_light",prism(box(18.12,v-.53,18.51,v+.53),z-.006,z+.105))
    # Slightly recessed vertical acoustic panels and ceiling header.
    end=20.45
    for v in np.linspace(-6.20,6.20,21):
        light_bank("fabric",eased(end-.126,v-.29,end-.029,v+.29,z+.29,z+3.30,.027))
        pts=[(end-.137,v+.04*math.sin(i/10*math.pi),z+.335+i*2.95/13) for i in range(14)]
        light_bank("pale_bronze",rod(pts,.011,9),True)
    light_bank("wood",eased(end-.204,-7.83,end+.098,7.83,z+3.05,z+3.47,.019))
    screen_width=3.41
    low=z+.99
    hi=low+1.91
    light_bank("paper",eased(end-.411,-screen_width/2,end-.384,screen_width/2,low,hi,.007))
    for h,r in ((low-.019,.027),(hi+.016,.043)):
        light_bank("metal",rod([(end-.428,-screen_width/2-.10,h),(end-.428,screen_width/2+.10,h)],r,18),True)
    front=19.36
    left=2.78
    light_bank("wood",loft([ellipse(front,left,z1,w,v,24) for z1,w,v in (
        (stage_height,.244,.318),(stage_height+.082,.222,.29),(stage_height+.811,.210,.24),
        (stage_height+1.04,.257,.275),(stage_height+1.079,.276,.329))]),True)
    light_bank("metal",rod([(front+.084,left+.116,stage_height+1.035),(front+.13,left+.116,stage_height+1.23),
                            (front+.010,left+.121,stage_height+1.298)],.011,12),True)
    light_bank("equipment",oval(front+.008,left+.121,stage_height+1.292,.044,.018,.019,18,10),True)
    for side in (-1,1):
        v=side*7.28
        light_bank("metal",rod([(11.06,v,z+3.32),(19.85,v,z+3.32)],.029,12),True)
        for i,x in enumerate(np.arange(11.10,20.0,.147)):
            d=.067*math.cos(i*math.pi/2)
            rings=[[(x-.097,v+d-.051,h),(x+.097,v+d-.051,h),(x+.097,v+d+.05,h),(x-.097,v+d+.05,h)]
                   for h in (z+.10+.055*(i%2),z+3.316)]
            light_bank("fabric",loft(rings))
    ctrl=add_comp(g,"av-307","会场侧后可编辑的 AV 柜、椅和提示牌","fixture","L3",refs,label)
    cabinet(ctrl,11.12,-7.27,z,1.02,.51,.93,"drawers")
    rolling_cart(ctrl,19.99,6.64,z)
    ceiling=add_comp(g,"ceiling-307","307室封闭吊顶板","ceiling","L3",refs,label)
    ceiling("plaster",prism(box(10.553,-BI,AI,BI),z+3.421,z+3.509))
    lamp=add_comp(g,"lighting-307","报告厅三列实物发光板","fixture","L3",refs,label)
    for u in np.linspace(11.26,19.67,7):
        for v in (-4.12,0.,4.16):
            lamp("fixture_light",eased(u-.39,v-.37,u+.39,v+.37,z+3.315,z+3.376,.019))
    g.room(label,"L3",space.name,space.use,space.state,("seats-307","stage-307","av-307"))
    return depths


def furnishings(g,layout):
    for level,spaces in layout.items():
        for space in spaces:
            if space.use=="auditorium":
                depths=hall_307(g,space,Z[level])
                continue
            tag="fit-"+space.key
            add=add_comp(g,tag,space.name+"陈设","equipment" if space.use in {
                "nano","beam","optical","vacuum","compute","furnace","magnet","xray","electronics","analysis"} else "furniture",
                         level,space.sources,room=space.key,
                         state="photo_estimated" if space.state=="documented" else "inferred")
            room_props(add,space,Z[level])
            g.room(space.key,level,space.name,space.use,space.state,(tag,))
    foy=add_comp(g,"main-entry-visitor","实体前厅标识台、灯架与两张访客椅","furniture","L1",
                 ("ZS-11","ZS-10"),"L1-FOYER",state="photo_estimated")
    cabinet(foy,1.32,5.25,BASE,.71,.59,1.06)
    foy("painted",eased(1.04,5.334,1.56,5.38,BASE+1.048,BASE+1.859,.021))
    foy("paper",eased(1.062,5.318,1.54,5.335,BASE+1.137,BASE+1.825,.012))
    for v in (4.24,5.08):
        rounded_armchair(foy,-1.435,v,BASE,-math.pi*.5)
    for k in range(6):
        angle=k*math.tau/6
        x,v=.255*math.cos(angle),5.79+.255*math.sin(angle)
        foy("metal",rod([(0,5.79,BASE+3.486),(x,v,BASE+3.106)],.018,12),True)
        foy("fixture_light",oval(x,v,BASE+3.106,.081,.081,.078,20,13),True)
    g.room("L1-FOYER","L1","北门接待厅","service","photo_estimated",("main-entry-visitor",))
    for key in Z:
        g.room(f"{key}-CIRC",key,"主通路和梯前区","circulation","inferred")
    return depths


def paths(g,layout,flights,north,south,depths):
    result=[]
    def route(id,level,pts,clearance=.20):
        result.append({"id":id,"level":level,"points":[g.out(*p) for p in pts],"clearance_m":clearance})
    route("north-road-portal-foyer","L1",north+[(0,6.52,BASE),(0,4.22,BASE),(0.,1.18,BASE),(0.,0.,BASE)])
    route("south-auxiliary-landing","L1",south+[(0,-6.8,BASE),(0,-4.5,BASE),(0.,0.,BASE)],.18)
    for (side,level),positions in flights.items():
        a,b=positions[0],positions[-1]
        enter=[(a[0],0,a[2])]
        exit_=[(b[0],0,b[2])]
        if side=="east" and level=="L3":
            exit_=[(9.22,b[1],b[2]),(9.22,0,b[2])]
        if side=="east" and level=="L4":
            enter=[(9.22,0,a[2]),(9.22,a[1],a[2])]
        route(f"{side}-switchback-to-{level}",level,[*enter,*positions,*exit_],.17)
    for level,rows in layout.items():
        z=Z[level]
        b=LOFT-.44 if level=="L4" else 9.2 if level=="L3" else AI-.4
        a=-(LOFT-.44 if level=="L4" else AI-.4)
        route("aisle-"+level,level,[(u,0.,z) for u in np.linspace(a,b,14)])
        for item in rows:
            x,y,(dx,dy)=item.door_anchor()
            if item.use=="auditorium":
                continue
            locs=[(x+u*dx,y+u*dy,z) for u in (-.56,-.14,.16,.56)]
            route("door-"+item.key,level,locs,.151 if item.door_width<1.22 else .195)
    z=Z["L3"]
    route("307-stage-side-and-rear-aisle","L3",
          [(9.38,0.,z),(10.32,0.,z),(10.61,0.,z),(11.04,0.,z),(11.04,6.25,z),
           (12.85,6.25,z),(15.3,6.25,z),(18.04,6.25,z)],.18)
    route("307-row-run","L3",[(x,0,z0) for x,z0 in depths[::-1]],.19)
    return result



