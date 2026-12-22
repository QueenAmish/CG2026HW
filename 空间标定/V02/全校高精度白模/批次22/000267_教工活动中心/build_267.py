"""Build 610 on its frozen campus envelope and localized display grade."""
import gzip
import json
from math import ceil,cos,pi,sin
from pathlib import Path
import sys

import bpy

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from decks_267 import plates,surface_tree,section_height
from metric_geometry import Builder,Face,MeshBuffer,Port,basic_rails,materials
from plan_267 import CAP,ENTRY,FLOORS,HALL,ROOMS,SHAFT,STAIR,TRANSFORM,label,world


def emit(b,key,name,q,role,source="610-PROGRAM",state="inferred",n=None,walk=None):
    return b.emit("610-"+key,name,q,role,(source,),state,label(n) if n else "",walk)


def cabinet_opening(q,face,port,depth=.23):
    a,c,lo,hi=port.left,port.right,port.bottom,port.head
    for s,t in [(a-.035,a+.063),(c-.063,c+.035)]:
        face.band(q,s,t,lo,hi+.055,-.037,depth+.043,"frame")
        face.band(q,s-.014,t+.014,lo+.035,hi+.070,-.059,-.038,"lining")
    face.band(q,a,c,hi-.035,hi+.056,-.048,depth+.03,"frame")


def window(q,face,p,depth=.29,count=3):
    a,c,lo,hi=p.left,p.right,p.bottom,p.head
    for s,t,z,u in [(a-.055,c+.055,lo-.05,lo+.055),(a-.034,c+.034,hi-.05,hi+.026),
                    (a-.037,a+.061,lo,hi),(c-.061,c+.037,lo,hi)]:
        face.band(q,s,t,z,u,.101,depth+.021,"frame")
    face.band(q,a-.10,c+.10,lo-.075,lo-.023,-.13,.229,"stone_light")
    face.band(q,a-.072,c+.072,lo-.097,lo-.080,-.101,.057,"stone_dark")
    zg=hi-.44 if hi-lo>1.22 else hi-.29
    face.band(q,a+.05,c-.05,zg-.024,zg+.026,.116,.213,"frame")
    delta=(c-a)/count
    for i in range(count):
        left=a+i*delta+.041
        right=a+(i+1)*delta-.04
        if i:
            face.band(q,left-.073,left-.012,lo+.049,hi-.032,.104,.222,"frame")
        for z,u in [(lo+.07,zg-.029),(zg+.037,hi-.065)]:
            face.band(q,left,right,z,u,.155,.170,"glass_light" if i%2 else "glass_mid")
        if hi-lo>1.27 and i%2==0:
            s=right-.126
            face.line(q,[(s,lo+.51),(s,lo+.64)],.016,"metal",d=.118,n=9)


def front_port(face,z):
    station=(ENTRY-face.center[1])/face.u[1]
    return Port(station-1.30,station+1.30,z,z+2.67)


def public_door(q,face,p):
    a,c,z,t=p.left,p.right,p.bottom,p.head
    cabinet_opening(q,face,p,.34)
    face.band(q,a,c,z+2.16,z+2.24,.031,.22,"frame")
    for i in range(6):
        s=a+.07+(c-a-.14)*i/6
        d=a+.07+(c-a-.14)*(i+1)/6
        face.band(q,s,d-.026,z+2.24,t-.047,.148,.171,"glass_light")
        face.band(q,d-.026,d+.017,z+2.21,t-.044,.099,.193,"frame")
    for hand,s in [(1,a+.093),(-1,c-.093)]:
        def m(x,y,w):
            return face.p(s+hand*(x*.245+y*.97),w,.218+x*.970-y*.245)
        for x,d,w,t in [(0,.067,.10,2.130),(1.10,1.167,.10,2.130),(.07,1.10,.102,.18),(.07,1.10,2.07,2.135)]:
            q.box(x,d,-.024,.026,z+w,z+t,"frame",matrix=m)
        q.box(.069,1.102,-.008,.009,z+.175,z+2.074,"glass_light",matrix=m)
        q.tube([m(1.03,-.061,z+1.05),m(1.03,-.061,z+1.26)],.026,"metal",12)


def facade(b,ring):
    counts={0:2,2:1,3:2,4:3,5:2,6:2,7:2,8:1,10:2,11:3,12:4,13:3,14:4,15:3}
    for i,(a,c) in enumerate(zip(ring,ring[1:]+ring[:1])):
        face=Face(a,c)
        octagonal=i in (3,4,5,6,7)
        for n,z in FLOORS.items():
            cap=FLOORS.get(n+1,CAP)
            ports=[]
            detail=MeshBuffer()
            east_entry=i==11 and n==1
            if east_entry:
                p=front_port(face,z)
                ports=[p,Port(.44,2.48,z+.93,z+2.35),Port(4.0,5.40,z+.93,z+2.35),
                       Port(face.length-3.28,face.length-.62,z+1.02,z+2.41)]
                public_door(detail,face,p)
            elif i in counts:
                qty=counts[i]
                step=face.length/qty
                variation= .78 if i in (0,2,14) else .66 if octagonal else .61
                for j in range(qty):
                    s=step*(j+.5)
                    w=min(2.94,step*variation)
                    lo=z+(1.15 if i in (0,2,8) else .87 if n==1 else .80)
                    if i in (0,14,15) and n>1:
                        lo+=.13
                    ports.append(Port(s-w*.5,s+w*.5,lo,z+(2.54 if octagonal else 2.43)))
            for p in ports:
                if p.bottom>z+.01:
                    window(detail,face,p,count=2 if p.right-p.left<1.85 else 3)
            q=face.wall(z,cap,.32,ports)
            emit(b,f"wall-{i:02d}-{n}",f"610 envelope wall and real apertures {i+1} · {n}",q,"wall","610-PLAN","inferred",n,"obstacle")
            if detail.faces:
                emit(b,f"windows-{i:02d}-{n}",f"610 deep reveals and framed glazing {i+1} · {n}",detail,"door" if east_entry else "window",
                     "610-PROGRAM","inferred",n,"obstacle")
            q=MeshBuffer()
            for low,high,d0,d1,mat in [(z+.028,z+.105,-.032,.019,"stone"),
                                      (cap-.23,cap-.109,-.062,.025,"stone_light"),
                                      (cap-.109,cap-.075,-.091,.025,"joint")]:
                for s,t in ([(0,ports[0].left),(ports[0].right,face.length)] if east_entry and low<z+.2 else [(0,face.length)]):
                    face.band(q,s,t,low,high,d0,d1,mat)
            if octagonal or i in (10,11,15):
                for d in [.115,face.length-.115]:
                    face.band(q,d-.07,d+.07,z+.107,cap-.233,-.061,.027,"stone")
            for s in ([face.length*.5] if octagonal and len(ports)==2 else []):
                face.band(q,s-.13,s+.13,z+.105,cap-.243,-.051,.017,"brick")
            emit(b,f"belt-and-corner-{i:02d}-{n}",f"610 sill band and integrated wall corner {i+1} · {n}",q,"facade_detail","610-PROGRAM","inferred",n)


def partition(b,key,start,end,n,at=None,door_width=1.07):
    z=FLOORS[n]
    cap=FLOORS.get(n+1,CAP)-.22
    face=Face(start,end)
    openings=[]
    if at is not None:
        mid=(at[0]-start[0])*face.u[0]+(at[1]-start[1])*face.u[1]
        openings=[Port(mid-door_width/2,mid+door_width/2,z,z+2.15)]
    wall=face.wall(z,cap,.136,openings)
    emit(b,f"part-{n}-{key}",f"610 {key} internal wall",wall,"wall","610-PROGRAM",n=n,walk="obstacle")
    if not openings:
        return
    p=openings[0]
    door=MeshBuffer()
    cabinet_opening(door,face,p,.136)
    # Leaf opens out of the doorway and is wide enough to read in close perspective.
    def basis(x,y,h):
        return face.p(p.left+.075+x*.053+y,h,.108+x*.998)
    door.box(0,door_width-.15,-.029,.028,z+.017,z+2.092,"panelling",matrix=basis)
    for a,c,lo,hi in [(0,.057,.066,2.047),(door_width-.22,door_width-.157,.067,2.047),
                      (.062,door_width-.221,.07,.161),(.062,door_width-.22,1.984,2.051)]:
        door.box(a,c,-.034,.032,z+lo,z+hi,"lining",matrix=basis)
    for side in (-1,1):
        s=door_width-.278
        door.tube([basis(s,side*.034,z+1.019),basis(s,side*.071,z+1.019),basis(s-.10,side*.071,z+1.019)],.015,"metal",12)
    emit(b,f"door-{n}-{key}",f"610 {key} frame and open leaf",door,"door","610-PROGRAM",n=n,walk="obstacle")


def program(b,n,furniture):
    z=FLOORS[n]
    path=lambda name,ps,width=.16:b.path(f"L{n} {name}",label(n),[(x,y,z) for x,y in ps],width)
    hall_end=27.3 if n<3 else 19.99
    path("east passage to octagonal lobby and north stairs",[(hall_end,HALL),(9.45,HALL),(9.45,17.88),(8.52,20.39),(.38,21.20),(.38,25.69),(.38,29.62),(.38,31.9)])
    partition(b,"octagonal main east wall",(8.31,5.50),(8.35,19.72),n,(8.33,12.22),1.77)
    partition(b,"octagonal main south return",(-5.52,5.55),(8.31,5.55),n)
    partition(b,"octagonal main north return",(8.35,19.72),(-.56,19.72),n)
    partition(b,"lakeside activity east wall",(8.31,.006),(8.31,5.55),n,(8.31,3.9),1.08)
    partition(b,"stair west store",(-.53,25.55),(-.53,32.16),n,(-.53,28.8),1.01)
    partition(b,"stair store southern wall",(-3.47,25.55),(-.53,25.55),n)
    partition(b,"north washroom threshold",(8.77,32.16),(-3.50,32.16),n,(.40,32.16),1.20)
    if n<3:
        partition(b,"east reception north threshold",(29.26,10.93),(17.55,10.93),n,(24.0,10.93),1.43)
        partition(b,"east reception return",(17.55,10.93),(17.55,15.29),n)
        partition(b,"east south wing door",(19.48,7.90),(29.26,7.90),n,(23.84,7.90),1.32)
        partition(b,"east south wing west return",(19.52,5.52),(19.52,7.90),n)
        path("north room",[(24.,9.36),(24.,12.01)])
        path("south room",[(23.84,9.36),(23.84,7.22)])
    else:
        partition(b,"303 west partition",(20.55,15.29),(20.55,2.11),n,(20.55,9.36),1.37)
        partition(b,"teaching prep threshold",(14.51,10.92),(20.55,10.92),n,(17.90,10.92),1.21)
        partition(b,"teaching prep return",(14.51,10.92),(14.51,16.72),n)
        path("303 keyboard studio",[(19.96,9.36),(21.86,9.36)])
        path("teaching prep",[(17.9,9.36),(17.9,11.61)])
    path("octagonal main room through built jamb",[(9.45,12.22),(8.12,12.22),(7.36,12.22)])
    path("lake activity room",[(9.45,9.36),(9.45,3.90),(7.42,3.90)])
    path("stair store",[(.38,28.80),(-.68,28.80)])
    path("north washroom",[(.39,30.8),(.39,33.05)])
    for k,name,use,ext,rect,door,source in ROOMS[n]:
        key=f"610-L{n}-{k}"
        confident=source in {"610-HIST-LEASE","610-L2-TRAINING","610-301","610-303"}
        b.room(key,label(n),name,use,ext,"documented_use_approximate_location" if confident else "inferred")
        furniture(b,n,key,use,(*rect,z))
    q=MeshBuffer()
    for x,y in [(.45,22.25),(.45,31.6),(9.61,12.92),(12.22,9.42),(18.83,9.45),(24.7,9.45)]:
        if n==3 and x>20.55:
            continue
        q.tube([(x,y,z+2.92),(x,y,z+3.23)],.016,"metal",12)
        q.box(x-.51,x+.51,y-.074,y+.074,z+2.86,z+2.945,"light")
    for x,y in [(0.0,7.92),(4.76,7.92),(0.0,12.48),(4.76,12.48),(0.0,16.72),(4.76,16.72),
                (3.91,3.03),(23.82,5.28),(26.52,5.28),(23.82,12.91),(26.52,12.91),(3.38,34.10)]:
        upper = FLOORS.get(n+1,CAP)-.221
        q.box(x-.655,x+.655,y-.091,y+.091,upper-.103,upper-.062,"equipment")
        q.box(x-.633,x+.633,y-.065,y+.065,upper-.114,upper-.091,"light")
        for t in (-.493,.493):
            q.tube([(x+t,y,upper-.062),(x+t,y,upper-.002)],.013,"metal",9)
    emit(b,f"lights-{n}",f"610 room and corridor lighting level {n}",q,"lighting","610-PROGRAM",n=n)


def stairs(b,n):
    x0,x1,y0,y1=STAIR
    _,right,ymin,ymax=SHAFT
    z0,z1=FLOORS[n],FLOORS[n+1]
    half=.702
    q,rails=MeshBuffer(),MeshBuffer()
    split=(z0+z1)*.5
    count=10
    stride=(x1-x0)/count
    route=[(.40,y0,z0)]
    for level,source,sink,lo,hi,y in [(n,x0,x1,z0,split,y0),(n+1,x1,x0,split,z1,y1)]:
        for j in range(count):
            a=source+(sink-source)*j/count
            c=a+(sink-source)/count
            z=lo+(hi-lo)*(j+1)/count
            q.box(min(a,c),max(a,c),y-half,y+half,z-.223,z,"stone_light")
            edge=a if sink>source else a-.025
            q.box(min(edge,edge+.024),max(edge,edge+.024),y-half,y+half,z-.040,z-.006,"stone_dark")
            route.append(((a+c)*.5,y,z))
        # Continuous sloped waist slab is keyed into both floor and landing.
        # The vertical planes of the treads sit on the waist slab.
        low,high = lo-.077,hi-.097
        ramp=[(source,low),(sink,high),(sink,high-.22),(source,low-.22)]
        q.prism(ramp,y-half+.025,y+half-.025, "stone", matrix=lambda x,h,d:(x,d,h), flip=True)
        for side in (y-half+.024,y+half-.024):
            for j in range(15):
                t=j/14
                x=source+(sink-source)*t
                z=lo+(hi-lo)*t
                rails.tube([(x,side,z+.11),(x,side,z+.985)],.018,"iron",10)
            rails.tube([(source,side,lo+.985),(sink,side,hi+.985)],.035,"frame",12)
        if level==n:
            entry=(x1+right-.08)*.5
            q.box(x1,8.75,y0-half,y1+half,split-.221,split,"stone_light")
            route.extend([(entry,y0,split),(entry,y1,split)])
    q.box(x1,right-.062,y0-half,y1+half,split-.227,split-.203,"stone")
    bridge=(x0-.22,x0+.016)
    q.box(*bridge,y0-half,y0+half,z0-.195,z0,"stone")
    q.box(*bridge,y1-half,y1+half,z1-.195,z1,"stone")
    basic_rails(rails,(8.34,y0-half),(8.34,y1+half),split,.99,.15)
    basic_rails(rails,(x1+.05,y0+half),(x1+.05,y1-half),split,.99,.15)
    route.append((.39,y1,z1))
    emit(b,f"stairs-{n}-{n+1}",f"610 paired runs and intermediate landing {n}–{n+1}",q,"stair","610-PROGRAM",n=n,walk="support")
    emit(b,f"run-rails-{n}",f"610 internal return stair guards {n}",rails,"railing","610-PROGRAM",n=n,walk="obstacle")
    b.path(f"L{n+1} full stair from L{n}",label(n+1),route,.20)



def roof(b,packet):
    q=MeshBuffer()
    for name,top in [("roof_wings",24.85),("roof_octagon",25.34)]:
        plates(q,packet[name],top,CAP-.025,"roof")
    emit(b,"differentiated-flat-decks","610 roof decks: octagonal main room and the two lower wings",q,"roof","610-AERIAL","photo_estimated")
    ring=packet["perimeter"]
    q=MeshBuffer()
    for i,(a,c) in enumerate(zip(ring,ring[1:]+ring[:1])):
        face=Face(a,c)
        top=25.34 if i in (3,4,5,6,7) else 24.85
        face.band(q,0,face.length,top-.18,top+.49,-.038,.204,"plaster")
        face.band(q,0,face.length,top+.49,top+.562,-.110,.263,"stone_light")
        face.band(q,.02,face.length-.02,top-.13,top-.075,-.088,-.019,"stone_dark")
        if i in (0,2,11,12,15):
            s=face.length*(.74 if i%2 else .25)
            q.tube([face.p(s,top+.03,.111),face.p(s,top+.03,-.16),face.p(s,top-.13,-.21),
                    face.p(s,FLOORS[1]+.15,-.11)],.052,"metal",16)
            for z in (FLOORS[1]+.59,FLOORS[2]+.59,FLOORS[3]+.59,top-.52):
                face.band(q,s-.067,s+.067,z,z+.039,-.164,-.053,"equipment")
    emit(b,"coping-and-drains","610 turning parapets, coping ledges and separate apron drains",q,"roof_detail","610-AERIAL","inferred")
    q=MeshBuffer()
    q.box(1.89,5.27,8.24,13.12,25.24,26.29,"plaster")
    q.box(1.74,5.44,8.11,13.29,26.28,26.47,"stone_light")
    q.box(2.23,4.97,8.75,12.73,26.47,26.55,"roof")
    for j in range(7):
        x=2.24+j*.392
        q.box(x,x+.274,8.206,8.22,25.76,26.078,"joint")
    for x,y in [(5.77,10.7),(3.28,14.2)]:
        q.lathe(x,y,[(25.33,.256),(25.40,.258),(25.47,.13),(25.84,.125),(25.94,.203),(26.04,.186)],"metal",24)
    emit(b,"top-cap","610 main roof screen and service caps",q,"roof_equipment","610-AERIAL","photo_estimated")
    q=MeshBuffer()
    for a,c in [((.64,35.77),(7.55,35.77)),((7.57,35.12),(7.57,35.77)),((20.5,15.01),(27.52,15.01))]:
        basic_rails(q,a,c,24.85,.89,.182)
    emit(b,"north-east-roof-guard","610 inferred north and east guard returns",q,"roof_detail","610-ORTHO")


def positive_triangle_mean(a,c,d):
    vals=sorted([a,c,d])
    bottom,middle,top=vals
    mean=(bottom+middle+top)/3
    if top<=0:
        return 0.
    if bottom>=0:
        return mean
    if middle<=0:
        return top**3/(3*(top-bottom)*(top-middle))
    return mean+(-bottom)**3/(3*(top-bottom)*(middle-bottom))


def site(b,packet):
    p=packet["site"]
    floor=FLOORS[1]
    q=MeshBuffer()
    q.add(p["vertices"],p["faces"],"site",True)
    emit(b,"site","610 bounded existing-plane grade transition",q,"site","610-GRADE",walk="support")
    tree=surface_tree(p["vertices"],p["faces"])
    with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf8") as f:
        reference=json.load(f)
    raw_tree=surface_tree(reference["vertices"],reference["faces"])

    def frozen(x,y):
        return section_height(raw_tree,*world(x,y,0)[:2])

    def ground(x,y):
        z=section_height(tree,x,y)
        return frozen(x,y) if z is None else z

    ring=packet["perimeter"]
    east=Face(ring[11],ring[12])
    door=front_port(east,floor)
    feeds=[]
    q=MeshBuffer()
    for i,(a,c) in enumerate(zip(ring,ring[1:]+ring[:1])):
        face=Face(a,c)
        count=ceil(face.length/.52)
        for j in range(count):
            v=face.length*j/count
            w=face.length*(j+1)/count
            x1,y1,_=face.p(v,0,-.066)
            x2,y2,_=face.p(w,0,-.066)
            z1=min(floor-.060,ground(x1,y1)-.061)
            z2=min(floor-.060,ground(x2,y2)-.061)
            face.prism(q,[(v,z1),(w,z2),(w,floor+.017),(v,floor+.017)],-.072,.127,"stone")
        xx,yy,_=face.p(face.length*.49,0,-.17)
        feeds.append((xx,yy,ground(xx,yy)))
    emit(b,"formed-plinth","610 separate contact plinth across the lake octagon and lower wings",q,"foundation","610-GRADE",walk="obstacle")

    sx,_,_=east.p((door.left+door.right)*.5,floor)
    support_start=32.22
    landing_end=sx+1.37
    slabs=[landing_end,landing_end+.32,landing_end+.64,landing_end+.97]
    foot=ground(slabs[-1]+.04,ENTRY)+.012
    if not .02<=floor-foot<.55:
        raise ValueError("roadside approach cannot meet the chosen entrance")
    q=MeshBuffer()
    q.box(sx-.12,landing_end,ENTRY-1.61,ENTRY+1.61,foot-.18,floor,"stone_light")
    step_centers=[]
    for i,(a,c) in enumerate(zip(slabs,slabs[1:]),1):
        upper=floor-(floor-foot)*i/4
        width=1.62+.055*i
        q.box(a,c,ENTRY-width,ENTRY+width,foot-.21,upper,"stone_light")
        q.box(c-.037,c,ENTRY-width,ENTRY+width,upper-.032,upper-.004,"stone_dark")
        step_centers.append(((a+c)*.5,ENTRY,upper))
    emit(b,"east-treads","610 east entrance landing and individually supported treads",q,"stair","610-GRADE",n=1,walk="support")

    walkway=MeshBuffer()
    outside=slabs[-1]+.003
    count=32
    for i in range(count):
        l=outside+(34.48-outside)*i/count
        r=outside+(34.48-outside)*(i+1)/count
        coords=[(l,ENTRY-1.80),(r,ENTRY-1.80),(r,ENTRY+1.80),(l,ENTRY+1.80)]
        walkway.add([(x,y,ground(x,y)+.012) for x,y in coords],[(0,1,2,3)],"walk")
    emit(b,"path-to-road","610 east service path continuation",walkway,"site_path","610-PLAN",n=1,walk="support")

    canopy=MeshBuffer()
    roof=FLOORS[1]+3.04
    canopy.box(sx-.16,landing_end+.20,ENTRY-1.70,ENTRY+1.70,roof,roof+.144,"stone_light")
    canopy.box(sx-.15,landing_end+.232,ENTRY-1.73,ENTRY+1.73,roof-.088,roof-.030,"lining")
    for y in (ENTRY-1.48,ENTRY+1.48):
        x=landing_end-.18
        canopy.lathe(x,y,[(floor,.113),(floor+.022,.114),(floor+.083,.071),(roof-.105,.065),(roof-.069,.091),(roof,.089)],"metal",24)
        feeds.append((x,y,floor))
    for i in range(3):
        y=ENTRY+(i-1)*.92
        canopy.circle(landing_end-.475,y,roof-.095,roof-.063,.052,"light",20)
    emit(b,"entry-canopy","610 reversible entrance canopy preview with physically seated posts",canopy,"canopy","610-PROGRAM",n=1,walk="obstacle")

    path=[(x,ENTRY,ground(x,ENTRY)+.012) for x in (34.38,33.62,support_start,outside+.017)]
    path.extend(reversed(step_centers))
    path.extend([(landing_end-.18,ENTRY,floor),(sx+.17,ENTRY,floor),(sx-.49,ENTRY,floor),(27.24,ENTRY,floor)])
    b.path("L1 east access from road to lobby",label(1),path,.23)
    feeds.extend([path[0],path[-2],*step_centers])
    changes=[v[2]-r for v,r in zip(p["vertices"],p["reference"])]
    cut=fill=0.
    for inds in p["faces"]:
        a,c,d=[p["vertices"][i] for i in inds]
        area=abs((c[0]-a[0])*(d[1]-a[1])-(c[1]-a[1])*(d[0]-a[0]))*.5
        local=[changes[i] for i in inds]
        fill+=area*positive_triangle_mean(*local)
        cut+=area*positive_triangle_mean(*[-v for v in local])
    raw_section=[(x,ENTRY,frozen(x,ENTRY),ground(x,ENTRY)) for x in [sx+.20+i*.19 for i in range(27)]]
    metrics={"cut_m3":cut,"fill_m3":fill,"max_cut_m":-min(changes),"max_fill_m":max(changes),
             "frozen_terrain_status":"display TIN only","ground_geometry_status":"inferred"}
    return [{"id":f"610-contact-{i+1:02d}","xyz":b.xyz(xyz)} for i,xyz in enumerate(feeds)],raw_section,metrics


def main():
    from fitout_267 import fitout
    campus=json.loads((ROOT/"campus_input.json").read_text(encoding="utf8"))
    with gzip.open(ROOT/"construction_267.json.gz","rt",encoding="utf8") as f:
        packet=json.load(f)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name="610 | 教工活动中心楼"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    scene.world=bpy.data.worlds.new("Neutral project sky")
    scene.world.color=(.79,.81,.80)
    b=Builder(scene,campus,{"transformation":TRANSFORM},materials("610"))
    for n,z in FLOORS.items():
        q=MeshBuffer()
        plates(q,packet["slabs"]["L1" if n==1 else "upper"],z,z-.221,"floor")
        emit(b,f"deck-{n}",f"610 structural floor L{n}",q,"floor","610-PLAN",n=n,walk="both")
        b.control(f"610-deck-{n}",n-1)
        b.records["levels"].append({"id":label(n),"floor_z_m":z,"state":"inferred","level_count_evidence":"610-303"})
        if n>1:
            q=MeshBuffer()
            l,r,y0,y1=SHAFT
            for a,c in [((l,y0+.04),(r,y0+.04)),((r-.043,y0+.04),(r-.043,y1-.065)),
                        ((l,y1-.045),(r,y1-.045)),((l-.02,y0+.04),(l-.02,25.69-.79)),
                        ((l-.02,25.69+.79),(l-.02,29.62-.79)),((l-.02,29.62+.79),(l-.02,y1-.045))]:
                basic_rails(q,a,c,z,1.02,.142)
            if n==max(FLOORS):
                basic_rails(q,(l-.02,25.69-.79),(l-.02,25.69+.79),z,1.02,.142)
            emit(b,f"guards-{n}",f"610 upper floor stairwell side guards L{n}",q,"railing","610-PROGRAM",n=n,walk="obstacle")
    facade(b,packet["perimeter"])
    for n in FLOORS:
        program(b,n,fitout)
        if n<max(FLOORS):
            stairs(b,n)
    contacts,section,metrics=site(b,packet)
    roof(b,packet)
    b.control("610-belt-and-corner-04-2",2)
    b.control("610-entry-canopy",2)
    scene["part_id"]=campus["part_id"]
    scene["geometry_revision"]=campus["geometry_revision"]
    scene["crs"]=campus["coordinates"]["crs"]
    scene["vertical_datum"]=campus["coordinates"]["vertical_datum"]
    from render_267 import configure
    configure(scene)
    model={k:campus[k] for k in ("part_id","entity_id","geometry_revision","coordinates","true_height_m","true_base_H_m")}
    model.update(b.records,scene=scene.name,collection="Campus_Model",display_name="610 栋教工活动中心",
        campus_building_number="610",display_revision="STAFF610-R01",model_transform=TRANSFORM,
        site_contacts=contacts,site_section=section,contact_grade=metrics,
        frozen_outline=campus["frozen_plan"],outline_area_m2=packet["outline_area_m2"],
        display_h0_m=campus["coordinates"]["h0_display_m"],display_height_status="inferred",display_approval=None)
    (ROOT/"model.json").write_text(json.dumps(model,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)


if __name__=="__main__":
    main()


