"""Six connected floor plates, true door cutouts, the meeting room and the lobby."""
import math
from collections import defaultdict

import numpy as np
from shapely.geometry import Point,Polygon,box
from shapely.ops import unary_union

from design import A,AI,B,BASE,BI,C,CORES,EVID_IN,FOYER_LIMIT,Z
from fixtures import conference214,fit_room,lobby
from kit import Plane,cube,eased,ellipse,loft,polygons,prism,revolve,rod,shift

BUST_ANCHOR=(0.0,-4.16)
BUST_TOP=BASE+1.07
ATTIC_OPENING=box(-8.8,-1.02,10.4,1.01)


def comp(g,key,name,role,level,refs=EVID_IN,room=None,walk="obstacle",state="inferred",group=None):
    return g.component(key,name,role,level,group or level,state,refs,walk,room)


def floors(g):
    area={}
    template=box(-A+.058,-B+.058,A-.058,B-.056)
    holes=unary_union([x.hole() for x in CORES])
    for i,(k,z) in enumerate(Z.items()):
        shape_=template if i==0 else template.difference(holes)
        add=comp(g,"floor-"+k,k+"闭合框架楼板、梯井与完成面","floor",k,walk="support")
        add("stone",prism(shape_,z-.252,z-.032))
        add("floor",prism(shape_,z-.032,z))
        area[k]=shape_.area
    return area


def room_wall_scene(g,program):
    for layer,spaces in program.items():
        z=Z[layer]
        head=z+(3.02 if layer=="L1" else 2.823)
        groups=defaultdict(list)
        opening=defaultdict(list)
        for room in spaces:
            a,b,c,d=room.bounds
            faces=(("S","x",b,a,c),("N","x",d,a,c),("W","y",a,b,d),("E","y",c,b,d))
            for name,ax,h,x0,x1 in faces:
                if abs(h)>=(BI-.001 if ax=="x" else AI-.001):
                    continue
                key=(ax,round(h,5))
                groups[key].append((x0,x1))
                for side,c,w in room.doors:
                    if side==name:
                        opening[key].append((room,side,c,w))
        for core in CORES:
            a,b,c,d=core.hole().bounds
            groups[("x",d if core.direction>0 else b)].append((a,c))
            groups[("y",c if core.direction>0 else a)].append((b,d))

        walls=comp(g,"partitions-"+layer,"独立房墙真实门口与踢脚 "+layer,"wall",layer)
        glass=comp(g,"internal-glazed-panels-"+layer,"办公室可透的真隔扇与玻璃窗 "+layer,"window",layer,
                   ("WZ-08","WZ-09") if layer=="L1" else ("WZ-10","WZ-11","WZ-15"))
        for (ax,loc),ranges in groups.items():
            plane=Plane((0,loc),(1,0),(0,1)) if ax=="x" else Plane((loc,0),(0,1),(1,0))
            exterior=unary_union([box(a,z-.019,b,head+.017) for a,b in ranges])
            a,_,b,_=exterior.bounds
            ds=opening[(ax,loc)]
            door_slots=unary_union([box(q-w/2,z-.029,q+w/2,z+2.224) for _,_,q,w in ds])
            pl=exterior.difference(door_slots)
            vision=[]
            if layer=="L1" and ax=="x" and abs(abs(loc)-C)<.002:
                throat=unary_union([box(q-w/2-.11,z+.71,q+w/2+.11,z+2.39) for _,_,q,w in ds])
                usable=exterior.intersection(box(a+.035,z+.733,b-.041,z+2.357)).difference(throat)
                for p in polygons(usable):
                    lo,zh0,hi,zh1=p.bounds
                    if hi-lo>1.25:
                        v=box(lo+.14,zh0,hi-.14,zh1)
                        vision.append(v)
            if vision:
                for area in vision:
                    v1,z0,v2,z1=area.bounds
                    glass("glazing",plane.extrude(area,-.019,.017))
                    for v in np.linspace(v1,v2,round((v2-v1)/.55)+1):
                        glass("metal",plane.block(v-.019,z0,v+.018,z1,-.033,.043))
                    for h in (z0,z0+.174,z1-.032):
                        glass("metal",plane.block(v1,h-.026,v2,h+.026,-.051,.059))
                pl=pl.difference(unary_union(vision))
            walls("plaster",plane.extrude(pl,-.071,.071))
            toe=pl.intersection(box(a,z-.008,b,z+.069))
            walls("reveal",plane.extrude(toe,-.092,-.068))
            walls("reveal",plane.extrude(toe,.068,.092))
            for room,side,center,w in ds:
                key=(side,center,w)
                draw_door(g,room,key,room.doors.index(key))


def draw_door(g,room,rule,index):
    z=Z[room.level]
    x,y,n=room.point(rule)
    _,q,w=rule
    angle=math.atan2(n[1],n[0])-math.pi/2
    add=comp(g,"door-"+room.id+("-alt" if index else ""),room.title+"门框、真开扇和硬件","door",
             room.level,room.references,room.id)
    def part(t,m,smooth=False,ox=x,oy=y,theta=angle):
        add(t,shift(m,ox,oy,z,theta),smooth)
    for left in (-w/2,w/2):
        part("reveal",eased(left-.040,-.085,left+.040,.087,-.012,2.237,.011))
    part("reveal",eased(-w/2-.043,-.084,w/2+.043,.085,2.190,2.242,.010))
    part("plaque_id",eased(w*.5+.109,-.104,w*.5+.272,-.076,1.527,1.641,.006))
    h=w*.5-.069
    if room.use in {"conference","admin","service"}:
        side=Plane((h,.006),(0,1),(1,0))
        # Welded-cut sash, retaining an actual hole underneath the glazing.
        window=box(.342,1.278,w-.204,1.988)
        skin=box(.10,.018,w-.041,2.144).difference(window)
        part("wood_light",side.extrude(skin,-.029,.029))
        frame=window.difference(window.buffer(-.034))
        part("joinery",side.extrude(frame,-.041,.037))
        part("glazing",side.extrude(window.buffer(-.031),-.008,.009))
    else:
        m=shift(eased(-.029,.101,.031,w-.041,.018,2.143,.013),h,.006)
        part("wood_light",m)
    for off in (-.047,.054):
        part("metal",rod([(h+off,w-.151,.940),(h+off,w-.194,.976),(h+off,w-.189,1.083)],.013,12),True)


def lights(g,program):
    for k,spaces in program.items():
        z=Z[k]
        head=z+(2.90 if k=="L1" else 2.737)
        add=comp(g,"ceiling-"+k,"实际吊顶及办公通道灯槽 "+k,"ceiling",k)
        lights=comp(g,"lights-"+k,"办公室矩形平板灯与格栅灯","fixture",k,walk=None)
        slab=box(-AI-.032,-BI-.029,AI+.035,BI+.035).difference(unary_union([c.hole() for c in CORES]))
        void=[]
        if k=="L1":
            for x in (-3.07,0,3.07):
                for y in (-10.20,-8.13,-6.06,-3.98):
                    part=box(x-1.12,y-.804,x+1.12,y+.804)
                    void.append(part)
                    add("stone_light",prism(part.difference(part.buffer(-.104)),head+.08,head+.147))
                    lights("fixture_light",prism(part.buffer(-.13),head+.151,head+.184))
        if k=="L2":
            room=next(i for i in spaces if i.number=="214")
            a,b,c,d=room.bounds
            x,y=(a+c)/2,(b+d)/2
            opening=Polygon(ellipse(x,y,0,1.61,2.92,86))  # XY ring
            opening=Polygon([(u,v) for u,v,*_ in opening.exterior.coords])
            void.append(opening)
            add("stone_light",prism(opening.difference(opening.buffer(-.096)),head+.102,head+.189))
            lights("fixture_light",prism(opening.buffer(-.111),head+.184,head+.206))
            rim=opening.buffer(-.161)
            lights("fixture_light",rod([(u,v,head+.118) for u,v in rim.exterior.coords],.028,10),True)
            for s in (-1,1):
                for v in (b+.86,b+2.56,d-2.25,d-.827):
                    lights("fixture_light",revolve(x+s*2.04,v,[(head-.021,.085),(head+.013,.083)],23),True)
        if k=="L6":
            void.append(ATTIC_OPENING)
            add("stone_soft",prism(ATTIC_OPENING.buffer(.10,join_style=2).difference(ATTIC_OPENING),head-.083,head+.272))
        add("wall",prism(slab.difference(unary_union(void)),head+.004,head+.065))
        for r in spaces:
            if r.use=="conference":
                continue
            a,b,c,d=r.bounds
            x=(a+c)/2
            for y in np.linspace(b+(d-b)*.31,b+(d-b)*.67,2):
                lights("metal",eased(x-.49,y-.214,x+.49,y+.215,head-.068,head+.021,.012))
                lights("fixture_light",eased(x-.441,y-.171,x+.441,y+.172,head-.083,head-.065,.008))
        for x in np.linspace(-AI+.71,AI-.71,15):
            if k=="L6" and ATTIC_OPENING.bounds[0]<x<ATTIC_OPENING.bounds[2]:
                continue
            lights("fixture_light",eased(x-.513,-.211,x+.513,.212,head-.089,head-.052,.008))


def stairs(g):
    paths={}
    def flight(start,end,lo,hi,n):
        a=[(start,lo-.227)]
        q=[]
        dy=(end-start)/n
        for j in range(n):
            x=start+dy*j
            p=x+dy
            z=lo+(hi-lo)*(j+1)/n
            a.extend(((x,z-.023),(x+.014*math.copysign(1,dy),z),(p,z)))
            q.append(((x+p)/2,z))
        a.append((end,hi-.228))
        return Polygon(a),q
    for c in CORES:
        xx,yy=c.xy(0,0)
        p=Plane((xx,yy),(c.direction,0),(0,c.direction))
        turn=4.143
        sect=(.780,2.743)
        for floor,upper in zip(Z,list(Z)[1:]):
            lo,hi=Z[floor],Z[upper]
            mid=(lo+hi)/2
            n=math.ceil((hi-lo)/2/.174)
            actual=comp(g,f"{c.tag}-actual-flights-{floor}","整块踏步支承与双跑休息平台","stair",floor,
                        ("WZ-01","WZ-08","WZ-02"),walk="support",group="Stairs")
            rail=comp(g,f"{c.tag}-rail-{floor}","楼梯安全扶手及夹边栏杆","railing",floor,group="Stairs")
            p1,steps1=flight(0.,turn,lo,mid,n)
            p2,steps2=flight(turn,0.,mid,hi,n)
            for seq,center in ((p1,sect[0]),(p2,sect[1])):
                actual("stone_soft",p.extrude(seq,center-.711,center+.711))
            actual("stone",prism(c.hole(turn,5.81,.05,3.50),mid-.224,mid))
            for row,side in ((steps1,sect[0]+.680),(steps2,sect[1]-.680)):
                trace=[]
                for i,(u,h) in enumerate(row):
                    x,y=c.xy(u,side)
                    t=h+.899
                    trace.append((x,y,t))
                    if i%2==0:
                        rail("metal",rod([(x,y,h+.033),(x,y,t)],.017,12),True)
                rail("wood_light",rod(trace,.028,14),True)
            bx,by=c.xy(5.48,.097)
            vx,vy=c.xy(5.48,3.458)
            rail("metal",rod([(bx,by,mid+.923),(vx,vy,mid+.923)],.033,14),True)
            for x0,y0 in ((bx,by),(vx,vy)):
                rail("metal",rod([(x0,y0,mid+.014),(x0,y0,mid+.924)],.022,14),True)
            def pos(x,y,z):
                return (*c.xy(x,y),z)
            paths[(c.tag,upper)]=[pos(-.86,sect[0],lo),pos(-.21,sect[0],lo),
                *[pos(x,sect[0],z) for x,z in steps1],pos(4.75,sect[0],mid),pos(4.75,sect[1],mid),
                *[pos(x,sect[1],z) for x,z in steps2],pos(-.23,sect[1],hi),pos(-.86,sect[1],hi)]
    return paths


def decor(g,program):
    x,y=BUST_ANCHOR
    add=comp(g,"wu-stone-pedestal","伍沾德像实体座体、肩台与名牌落面","furniture","L1",
             ("WZ-08","WZ-21"),"L1-FOYER",state="photo_estimated")
    add("stone_light",eased(x-.477,y-.29,x+.477,y+.29,BASE+.034,BUST_TOP-.065,.020))
    add("stone_soft",eased(x-.508,y-.322,x+.508,y+.321,BASE,BASE+.060,.021))
    add("stone_light",eased(x-.438,y-.270,x+.438,y+.269,BUST_TOP-.068,BUST_TOP,.014))
    lobby_fit=comp(g,"lobby-fixtures","首层展框、问询和等候家具","furniture","L1",
                  ("WZ-08","WZ-09"),"L1-FOYER",state="photo_estimated")
    lobby(lobby_fit,BASE)
    g.room("L1-FOYER","L1","一楼大厅与伍沾德纪念像","exhibition","documented",("wu-stone-pedestal","lobby-fixtures"))
    for key,spaces in program.items():
        for s in spaces:
            label="fit-"+s.id
            room=comp(g,label,s.title+"实际家具设备组","equipment" if s.use in {"work","conference"} else "furniture",
                      key,s.references,s.id,state="photo_estimated" if s.use=="conference" else "inferred")
            (conference214 if s.use=="conference" else fit_room)(room,s,Z[key])
            g.room(s.id,key,s.title,s.use,s.state,(label,))
        g.room(key+"-CIRC",key,"走廊和楼梯核","circulation","inferred")


def trails(g,program,stair_routes,entryE,entryW):
    out=[]
    def lo(id,key,p,width=.187):
        out.append({"id":id,"level":key,"points":[g.out(*r) for r in p],"clearance_m":width})
    lo("main-east-road-and-lobby","L1",[*entryE,(0,-8.39,BASE),(0,-6.24,BASE),(1.48,-6.24,BASE),
                                      (1.48,-2.31,BASE),(1.48,0,BASE)])
    lo("rear-west-service-and-hall","L1",[*entryW,(-1.7,8.38,BASE),(-1.7,4.49,BASE),(-1.7,0,BASE)],.17)
    for (name,layer),points in stair_routes.items():
        a,b=points[0],points[-1]
        lo(name+"-switchback-"+layer,layer,[(a[0],0,a[2]),*points,(b[0],0,b[2])],.161)
    for key,spaces in program.items():
        z=Z[key]
        lo("common-floor-"+key,key,[(u,0,z) for u in np.linspace(-AI+.52,AI-.52,20)])
        for space in spaces:
            for index,rule in enumerate(space.doors):
                x,y,(dx,dy)=space.point(rule)
                lo("route-"+space.id+("-alt" if index else ""),key,
                   [(x+t*dx,y+t*dy,z) for t in (-.54,-.11,.17,.54)],.145)
    z=Z["L2"]
    lo("214-open-seat-aisle","L2",[(-17.42,-1.27,z),(-17.42,-2.36,z),
                                  (-16.52,-2.36,z),(-16.52,-3.11,z),(-16.52,-5.25,z),(-16.52,-7.94,z)],.15)
    return out
