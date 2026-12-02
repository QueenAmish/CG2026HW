"""475 wall details, the arc, vertical circulation, and five museum floors."""

from mathutils import Vector
import math

from metric_geometry import Face, MeshBuffer, Port, basic_rails
from museum_dimensions import (ATRIUM, L1, LEVELS, LIFT, LOWER_FOUNDATION, OUTLINE, PRIMARY, RADIUS, RAW,
                               ROOF, ROOMS, SECONDARY, SHELL_APPROACH, THETA, THETA_HI, THETA_LO, TOWER_TOP,
                               TOWERS, arc, front)


FACADES=("MW-01","MW-03","MW-04","MW-08")
ROOM_SOURCE=("MW-05","MW-14")


def polar_slice(model, start, stop, r0,r1,z0,z1,color, count=None):
    n=count or max(2,math.ceil((stop-start)*max(r0,r1)/.165))
    for j in range(n):
        a=start+(stop-start)*j/n
        b=start+(stop-start)*(j+1)/n
        model.prism([arc(a,r0),arc(a,r1),arc(b,r1),arc(b,r0)],z0,z1,color)


def tiles(face, m,z0,z1, holes, pitch=.175,h_step=.131,depth=-.015):
    rows=math.ceil((z1-z0)/h_step)
    cols=math.ceil(face.length/pitch)
    for col in range(cols):
        s=col*face.length/cols+.0023
        t=(col+1)*face.length/cols-.0024
        mid=(s+t)/2
        cuts=[p for p in holes if p.left-.003<mid<p.right+.003]
        for row in range(rows):
            z=z0+(z1-z0)*row/rows+.0022
            h=z0+(z1-z0)*(row+1)/rows-.0020
            if any(p.bottom-.014<h and p.head+.007>z for p in cuts):
                continue
            mat="brick" if (4*row+col)%13 else "alt"
            face.band(m,s,t,z,h,depth,.002,mat)


def case_window(buffer,face,a,depth):
    w=a.right-a.left
    top=a.head
    bot=a.bottom
    for x in (a.left,a.right):
        face.band(buffer,x-.024,x+.025,bot-.028,top+.032,.033,.091,"frame")
    for z in (bot,top):
        face.band(buffer,a.left+.022,a.right-.022,z-.021,z+.022,.033,.093,"frame")
    face.band(buffer,a.left-.066,a.right+.066,bot-.054,bot+.008,-.088,.261,"stone_light")
    face.band(buffer,a.left-.057,a.right+.057,top+.008,top+.049,-.074,.051,"panelling")
    for i in range(2):
        lo=a.left+.027+i*(w-.053)/2
        hi=a.left+.027+(i+1)*(w-.053)/2
        for j,(low,high) in enumerate(((bot+.028,top-.344),(top-.296,top-.029))):
            face.band(buffer,lo+.010,hi-.013,low,high,.075,.091,"glass_mid" if j==0 else "glass_light")
            face.band(buffer,lo-.004,lo+.012,low,high,.057,.101,"frame")
    face.band(buffer,a.left+.025,a.right-.022,top-.342,top-.294,.053,.109,"frame")
    face.band(buffer,(a.left+a.right)/2-.015,(a.left+a.right)/2+.015,bot,top,.055,.112,"frame")


def outer_straights(builder):
    data = list(RAW)
    data[11]=arc(THETA_HI)
    data[16]=arc(THETA_LO)
    for i,(a,b) in enumerate(zip(data,data[1:]+data[:1])):
        if 11<=i<16:
            continue
        wall=Face(b,a)
        if wall.length<.14:
            continue
        plinth=MeshBuffer()
        wall.band(plinth,0,wall.length,LOWER_FOUNDATION,L1+.038,-.029,.31,"stone")
        wall.band(plinth,0,wall.length,L1+.04,L1+.112,-.049,.07,"stone_light")
        builder.emit(f"PLINTH-{i:02d}",f"外墙接脚和连续基座 {i+1}",plinth,"wall_base",FACADES,"photo_estimated",
                     "L1",walk="obstacle",group="外壳接地")
        for j,(label,z) in enumerate(LEVELS.items()):
            top=list(LEVELS.values())[j+1] if j+1<len(LEVELS) else ROOF
            openings=[]
            # Floor bands and repetitive modern two-light windows are visible on the south and east limbs.
            if wall.length>=4.0:
                n=max(1,round((wall.length-.86)/2.68))
                for k in range(n):
                    x=(k+.5)*wall.length/n
                    if i in {0,28,29,30} and j in {0,1} and k%2==0:
                        continue
                    w=min(1.37,wall.length/n*.51)
                    openings.append(Port(x-w/2,x+w/2,z+.818,top-.618))
            skin=wall.wall(z,top,.295,openings)
            skin.colors[:]=["mortar"]*len(skin.faces)
            tiles(wall,skin,z+.028,top-.041,openings,pitch=.228,h_step=.122)
            wall.band(skin,0.,wall.length,z+.008,z+.041,-.043,.037,"stone_light")
            supported=i in {3,5,6,7,20,21,22,24,25,26,27,28,29,30}
            builder.emit(f"WALL-{i:02d}-{label}",f"475 翼墙 {i+1} · {label}",skin,"wall",FACADES,
                         "photo_estimated" if supported else "inferred",label,walk="obstacle",group="地上外壳")
            if not openings:
                continue
            joinery=MeshBuffer()
            eq=MeshBuffer()
            for k,opening in enumerate(openings):
                case_window(joinery,wall,opening,.295)
                if j>0 and i in {6,7,20,21,22} and (j+2*k+i)%4!=0:
                    s=(opening.left+opening.right)/2+.57
                    if s>wall.length-.39:
                        s=(opening.left+opening.right)/2-.5
                    t=opening.bottom-.13
                    wall.band(eq,s-.391,s+.391,t-.419,t,-.401,-.030,"stone_light")
                    wall.band(eq,s-.313,s+.34,t-.388,t-.043,-.409,-.398,"stone_dark")
                    for row in range(6):
                        y=t-.367+row*.048
                        wall.band(eq,s-.299,s+.319,y,y+.014,-.424,-.406,"lining")
                    for u in (-.31,.277):
                        wall.line(eq,[(s+u,t-.404),(s+u,t-.57),(s+u+.06,t-.608)],.026,"frame",d=-.178,n=6)
            builder.emit(f"WINDOWS-{i:02d}-{label}",f"窗框、玻璃与可查窗洞 {i+1} · {label}",joinery,"window",FACADES,
                         "photo_estimated",label,walk="obstacle",group="地上外壳")
            if eq.faces:
                builder.emit(f"WALL-HVAC-{i:02d}-{label}",f"墙外设备及实体托架 {i+1} · {label}",eq,"equipment",("MW-03",),
                             "photo_estimated",label,group="地上外壳")


def curvature_face(builder,site):
    r=RADIUS
    tiles_buf=MeshBuffer()
    panes=MeshBuffer()
    frames=MeshBuffer()
    low=THETA_LO
    high=THETA_HI
    open_w=.263
    tiled_break=L1+3.24
    total=ROOF-tiled_break
    quantity=90
    startup=(THETA-open_w,THETA+open_w)

    # Flat ceramic margins in the aerial view are a part of the arc, not a flat facade behind it.
    def opening_edge(u):
        center_fraction=abs((u-.5)/.187)
        if center_fraction>=1:
            return tiled_break-.018
        return L1+8.24+1.51*math.sqrt(1.-center_fraction*center_fraction)

    for j in range(quantity):
        a=low+(high-low)*j/quantity
        b=low+(high-low)*(j+1)/quantity
        mm=(a+b)/2
        u=(j+.5)/quantity
        if mm < startup[0] or mm > startup[1]:
            # 5 niches with unbroken texture and two visible strip windows at the sides.
            nn=round((tiled_break-L1)/.138)
            for v in range(nn):
                z0=L1+v*(tiled_break-L1)/nn
                z1=L1+(v+1)*(tiled_break-L1)/nn
                key=panes if u<.08 or u>.92 else tiles_buf
                if key is panes:
                    polar_slice(key,a,b,r-.10,r-.041,z0,z1,"glass_mid",2)
                else:
                    polar_slice(key,a,b,r-.25,r-.013,z0,z1,"mortar",2)
                    polar_slice(key,a+.00026,b-.00026,r-.013,r+.008,z0+.0031,z1-.0031,"brick",1)
        rows=math.ceil(total/.131)
        for v in range(rows):
            z0=tiled_break+total*v/rows
            z1=tiled_break+total*(v+1)/rows
            mid=(z0+z1)/2
            show_glass=(mid>ROOF-2.62 or u < .105 or u > .887 or .480<u<.521 or mid < opening_edge(u))
            if show_glass:
                polar_slice(panes,a,b,r-.087,r-.044,z0,z1,"glass_mid" if (1<=j%4<4) else "glass",1)
            else:
                polar_slice(tiles_buf,a,b,r-.28,r-.017,z0,z1,"mortar",1)
                polar_slice(tiles_buf,a+.00031,b-.00031,r-.018,r+.006,z0+.0036,z1-.0031,"brick",1)

    # Horizontal and vertical metal members follow the curtain and the visible arch profile.
    sections=28
    for j in range(sections+1):
        a=low+(high-low)*j/sections
        u=j/sections
        a0,a1=a-.00145,a+.00145
        for from_z,to_z in ((tiled_break,opening_edge(u)),(ROOF-2.632,ROOF+.069)):
            if to_z>from_z+.02:
                polar_slice(frames,a0,a1,r-.071,r+.008,from_z,to_z,"frame",1)
        if u<.103 or u>.895 or .469<u<.526:
            polar_slice(frames,a0,a1,r-.048,r+.012,tiled_break,ROOF+.053,"frame",1)
    for z in [tiled_break+k*.623 for k in range(math.ceil(total/.623))]:
        for j in range(sections):
            u=(j+.5)/sections
            if z>ROOF-2.67 or u<.106 or u>.891 or .475<u<.527 or z<opening_edge(u)+.03:
                a,b=(low+(high-low)*j/sections,low+(high-low)*(j+1)/sections)
                polar_slice(frames,a,b,r-.089,r+.007,z-.014,z+.016,"frame",2)
    # Tall lower entry frame, with open central leaves and gated glazed panels either side.
    gap=.106
    for h in (.646,1.291,1.994):
        for a,b in ((startup[0],THETA-gap),(THETA+gap,startup[1])):
            polar_slice(frames,a,b,r-.280,r-.124,L1+h-.035,L1+h+.028,"frame",11)
    for h in (2.528,2.925):
        polar_slice(frames,startup[0],startup[1],r-.280,r-.124,L1+h-.035,L1+h+.028,"frame",18)
    for pa,pb in ((THETA-open_w,THETA-gap),(THETA+gap,THETA+open_w)):
        polar_slice(panes,pa,pb,r-.238,r-.151,L1+.022,L1+2.96,"glass",14)
    polar_slice(panes,THETA-gap,THETA+gap,r-.241,r-.155,L1+2.39,L1+2.97,"glass_light",12)
    # No bars run across the lower central opening.
    for a in (startup[0],THETA-gap,THETA+gap,startup[1]):
        polar_slice(frames,a-.0028,a+.0028,r-.324,r-.120,L1,L1+3.09,"frame",2)
    for a in (THETA-gap,THETA+gap):
        p=arc(a,r-.195)
        q=arc(a,r-1.29)
        static=Face(p,q)
        static.band(frames,0,static.length,L1+.028,L1+2.384,-.027,.031,"frame")
        for k in range(5):
            s=static.length*k/4
            static.band(frames,s-.014,s+.014,L1+.045,L1+2.39,-.048,-.019,"iron")
    # The previously horizontal entry grilles only span side leaves; they are partly behind the window line.
    for side in (-1,1):
        for j in range(13):
            a=THETA+side*(gap+.011+(open_w-gap-.021)*j/12)
            p=arc(a,r-.119)
            frames.tube([(*p,L1+.055),(*p,L1+2.914)],.016,"iron",n=7)
            if j<12:
                b=a+side*.0119
                q=arc(b,r-.119)
                frames.tube([(*p,L1+1.02),(*q,L1+.912),(*p,L1+.809)],.012,"iron",n=7)
    for key,label,buffer,role in (("ARC-WHITE-TILE","东南弧面·实体白砖墙",tiles_buf,"wall"),
                                  ("ARC-GLAZING","弧形幕墙·实际单片与高窗",panes,"window"),
                                  ("ARC-MULLIONS","弧窗横梃与玻璃门框",frames,"door")):
        builder.emit(key,label,buffer,role,FACADES,"photo_estimated",walk="obstacle",group="弧立面")
    plinth=MeshBuffer()
    polar_slice(plinth,low,high,r-.284,r+.006,LOWER_FOUNDATION,L1-.01,"stone",72)
    builder.emit("ARC-PLINTH","弧立面与室外连续勒脚",plinth,"wall_base",FACADES,"photo_estimated","L1",
                 walk="obstacle",group="外壳接地")

    m=MeshBuffer()
    angle=.311
    polar_slice(m,THETA-angle,THETA+angle,r-.338,r+.969,L1+3.018,L1+3.315,"stone_light",48)
    polar_slice(m,THETA-angle,THETA+angle,r+.946,r+.987,L1+3.258,L1+3.327,"panelling",48)
    for j in range(36):
        a=THETA-angle+2*angle*j/36
        b=THETA-angle+2*angle*(j+1)/36
        polar_slice(m,a+.0005,b-.0005,r+.984,r+.998,L1+3.046,L1+3.25,"brick",1)
    for a in (-.199,0.,.199):
        x,y=arc(THETA+a,r+.217)
        m.lathe(x,y,[(L1+3.008,.124),(L1+3.017,.157),(L1+3.039,.153),(L1+3.060,.109)],"ceramic",22)
    builder.emit("ARC-CANOPY","较小外挑弧雨棚、连续滴水线与灯",m,"porch",("MW-01","MW-03","MW-07","MW-14"),
                 "documented",group="弧立面")

    treads=MeshBuffer()
    elevation=(L1-SHELL_APPROACH)/3
    path=[(*site["approach_centre"],SHELL_APPROACH)]
    for j,(rd,level) in enumerate(((r+1.54,SHELL_APPROACH+elevation),(r+1.13,SHELL_APPROACH+2*elevation),(r+.72,L1))):
        polar_slice(treads,THETA-.308,THETA+.308,r-.237,rd,SHELL_APPROACH-.248,level,"stone_light",48)
        polar_slice(treads,THETA-.308,THETA+.308,rd-.026,rd+.016,level-.066,level-.007,"stone",48)
        path.append((*front(rd-.124),level))
    path.extend([(*front(r+.106),L1),(*front(r-.37),L1),(*front(r-1.02),L1)])
    builder.emit("ENTRY-THREE-ARCS","正门三道弧阶及水平门槛",treads,"stair",("MW-03","MW-07","MW-14"),
                 "photo_estimated","L1",walk="support",group="外部踏步")
    builder.path("outdoor-to-entrance","L1",path,.219)


def roof_and_floors(builder,site):
    for label,z in LEVELS.items():
        plate=MeshBuffer()
        for p in site["floor_faces"][label]:
            plate.prism(p,z-.224,z,"ivory" if label=="L1" else "floor")
        builder.emit("PLATE-"+label,"完成楼板与井边收口 "+label,plate,"floor",("MW-03","MW-05","MW-08"),
                     "photo_estimated",label,walk="support",group="分层结构")
    slab=MeshBuffer()
    for p in site["floor_faces"]["roof"]:
        slab.prism(p,ROOF-.316,ROOF,"roof")
    builder.emit("MAIN-ROOF","分翼平屋顶实体面",slab,"roof",("MW-03","MW-05"),"photo_estimated",group="屋面")
    edge=MeshBuffer()
    for a,b in zip(OUTLINE,OUTLINE[1:]+OUTLINE[:1]):
        f=Face(b,a)
        f.band(edge,0.,f.length,ROOF-.16,ROOF+.696,-.041,.211,"ivory")
        f.band(edge,-.013,f.length+.012,ROOF+.657,ROOF+.724,-.067,.242,"stone_light")
    for j in range(15):
        x=-22.9+j*.89
        edge.box(x-.308,x+.305,-.90,-.43,ROOF+.012,ROOF+.795,"lining")
        edge.box(x-.252,x+.253,-.947,-.903,ROOF+.096,ROOF+.681,"frame")
        for k in range(7):
            z=ROOF+.13+.074*k
            edge.box(x-.248,x+.248,-.960,-.945,z,z+.018,"panelling")
    for j in range(7):
        y=8.08+j*1.42
        edge.box(11.78,12.26,y-.38,y+.39,ROOF+.012,ROOF+.747,"lining")
        edge.box(11.73,11.78,y-.329,y+.33,ROOF+.093,ROOF+.68,"post")
    pipe=[(-22.3,-8.76,ROOF+.099),(-3.21,-8.79,ROOF+.099),(.52,-7.01,ROOF+.099),
          (6.812,-3.86,ROOF+.099),(8.78,7.4,ROOF+.101),(8.86,21.56,ROOF+.102)]
    edge.tube(pipe,.041,"post",n=14)
    for x,y in ((-17.,-8.79),(-6.3,-8.77),(7.8,4.56),(8.86,19.2)):
        edge.cushion(x,y,ROOF-.009,ROOF+.058,.20,.21,.032,"stone")
    builder.emit("ROOF-PARAPET","女儿墙、排水线及可编辑屋面设备",edge,"roof_detail",("MW-03","MW-05"),
                 "photo_estimated",group="屋面")

    for key,(x0,y0,x1,y1),side in TOWERS:
        m=MeshBuffer()
        cap=TOWER_TOP-(.28 if "tip" in key else 0.)

        def transform(x,y,z):
            d=max(0.,min(1.,(z-(ROOF-1.23))/(cap-(ROOF-1.23))))
            if side:
                return (x-.51*d*max(0.,(x-x0)/(x1-x0)),y,z)
            return (x,y+.66*d*max(0.,(y1-y)/(y1-y0)),z)

        pod=site["roof_pods"][key]
        for tri in pod["triangles"]:
            m.prism(tri,ROOF-.052,cap,"mortar",matrix=transform)
            m.prism(tri,cap-.021,cap+.063,"stone_light",matrix=transform)
        ring=pod["ring"]
        cal=MeshBuffer()
        for a,b in zip(ring,ring[1:]+ring[:1]):
            face=Face(a,b)
            tiles(face,cal,ROOF+.012,cap-.017,[],pitch=.203,h_step=.139)
            face.band(cal,-.009,face.length+.011,cap-.015,cap+.05,-.034,.013,"stone_light")
        m.merge(cal,transform)
        # Metal framed maintenance leaf is recessed in the outline of the high block.
        mid=(y0+y1)/2
        if side:
            m.box(x0-.057,x0+.008,mid-.455,mid+.453,ROOF+.023,min(ROOF+1.73,cap-.08),"frame")
            for yy in (mid-.427,mid+.429):
                m.box(x0-.076,x0-.042,yy-.017,yy+.018,ROOF+.041,min(ROOF+1.69,cap-.12),"lining")
        else:
            mid=(x0+x1)/2
            m.box(mid-.409,mid+.405,y1-.005,y1+.045,ROOF+.12,min(ROOF+1.66,cap-.10),"frame")
        builder.emit("ROOF-POD-"+key,"高出平屋面的斜肩或端部屋面房 "+key,m,"roof_detail",("MW-01","MW-03","MW-05"),
                     "photo_estimated",group="屋面")


def square_door(mesh,f,port,z,open_side=1):
    l,r=port.left,port.right
    for s in (l+.013,r-.015):
        f.band(mesh,s-.027,s+.028,z+.014,port.head+.039,-.033,.203,"frame")
    f.band(mesh,l-.019,r+.025,port.head-.039,port.head+.042,-.033,.195,"frame")
    if open_side==0:
        f.band(mesh,l+.030,r-.031,z+.024,port.head-.041,.012,.082,"glass_mid")
        f.band(mesh,(l+r)/2-.013,(l+r)/2+.013,z+.035,port.head-.038,-.014,.092,"frame")
        return
    pos=l+.05
    for d in (.105,.112):
        mesh.tube([f.p(pos,z+.036,d),f.p(pos,port.head-.058,d)],.018,"frame",n=8)
    width=r-l-.146
    end=width*.92
    for hh in (.084,1.12,port.head-z-.074):
        mesh.tube([f.p(pos,z+hh,.096),f.p(pos,z+hh,.097+end)],.024,"frame",n=8)
    leaf=Face(f.p(pos,z,.097)[:2],f.p(pos,z,end+.097)[:2])
    leaf.band(mesh,0,leaf.length,z+.073,port.head-.073,-.024,.025,"panelling")
    leaf.band(mesh,leaf.length-.063,leaf.length-.015,z+.112,port.head-.096,-.037,.048,"frame")
    leaf.line(mesh,[(leaf.length-.129,z+.968),(leaf.length-.131,z+1.083)],.018,"iron",d=-.055,n=10)


def internal_zones(builder):
    closed={
        "L1-FOSSILS":"south","L1-LOCKER":"north","L1-WASH":"south",
        "L2-WORKSHOP":"east","L2-STUDY":"north","L2-ADMIN":"south","L2-PREP":"east","L2-WASH":"west",
        "L3-AQUATICS":"south","L3-GALLERY-SUPPORT":"east","L3-WASH":"north",
        "L4-MEMORIAL":"east","L4-INSECTS":"north","L4-DRY-PREP":"south","L4-WORK":"north","L4-MEET":"east","L4-WASH":"east",
        "L5-ARCHIVE":"east","L5-ADMIN":"north","L5-SURVEY":"south","L5-WORK":"north","L5-EQUIPMENT":"east","L5-WASH":"east",
    }
    for rid,lev,name,use,limits,state in ROOMS:
        builder.room(rid,lev,name,use,limits,state)
        if rid not in closed:
            continue
        x,y,u,v=limits
        walls=[("south",(x,y),(u,y)),("east",(u,y),(u,v)),("north",(u,v),(x,v)),("west",(x,v),(x,y))]
        z=LEVELS[lev]
        ceiling=z+2.979
        structure=MeshBuffer()
        leaf=MeshBuffer()
        for orient,a,b in walls:
            f=Face(a,b)
            door_ports=[]
            if orient==closed[rid]:
                c=f.length*.49
                w=min(1.49,f.length*.59)
                door_ports=[Port(c-w/2,c+w/2,z-.018,z+2.184)]
            w=f.wall(z,ceiling,.141,door_ports)
            w.colors[:]=["plaster"]*len(w.faces)
            structure.merge(w,lambda X,Y,Z:(X,Y,Z))
            if door_ports:
                p=door_ports[0]
                square_door(leaf,f,p,z)
            for lo,hi in ((0.,door_ports[0].left),(door_ports[0].right,f.length)) if door_ports else [(0.,f.length)]:
                f.band(structure,lo,hi,z+.009,z+.098,-.022,.011,"stone_dark")
                f.band(structure,lo,hi,z+.013,z+.097,.139,.169,"stone_dark")
            f.band(structure,0.,f.length,ceiling-.048,ceiling-.009,-.025,.025,"ivory")
        builder.emit(f"W-{rid}",name+"·围护和敞口",structure,"wall",ROOM_SOURCE,"photo_estimated" if state!="inferred" else "inferred",
                     lev,walk="obstacle",group="室内"+lev)
        builder.emit(f"D-{rid}",name+"·门扇及框",leaf,"door",ROOM_SOURCE,"photo_estimated" if state!="inferred" else "inferred",
                     lev,walk="obstacle",group="室内"+lev)

    atrium=MeshBuffer()
    z=LEVELS["L2"]
    for a,b in zip(ATRIUM,ATRIUM[1:]+ATRIUM[:1]):
        f=Face(a,b)
        f.band(atrium,0.,f.length,z-.19,z+.18,-.131,.02,"plaster")
        basic_rails(atrium,a,b,z,.99,.164)
    r=6.74
    for j in range(9):
        ang=-1.353+1.217*j/8
        a=arc(ang-.050,r)
        b=arc(ang+.050,r)
        f=Face(a,b)
        f.band(atrium,0,f.length,z+.131,z+1.958,-.026,.091,"panelling")
        f.band(atrium,.049,f.length-.049,z+.711,z+1.719,-.061,-.025,"ivory")
        for k in range(7):
            hh=z+1.01+k*.075
            f.band(atrium,.093,f.length-.092,hh,hh+.009,-.067,-.06,"lining")
    builder.emit("ATRIUM-RAIL-INTERPRETATION","通高厅护栏和二层内弧展板",atrium,"rail",("MW-01","MW-05","MW-14"),
                 "photo_estimated","L2",walk="obstacle",group="室内L2")
    lift=MeshBuffer()
    x0,y0,x1,y1=LIFT
    for k,(lev,z) in enumerate(LEVELS.items()):
        end=list(LEVELS.values())[k+1] if k<4 else ROOF
        lift.box(x0-.125,x0,y0,y1,z,end,"plaster")
        lift.box(x1,x1+.12,y0,y1,z,end,"plaster")
        lift.box(x0,x1,y1-.02,y1+.117,z,end,"plaster")
        front_wall=Face((x1,y0),(x0,y0))
        cut=Port(.23,front_wall.length-.22,z+.015,z+2.205)
        m=front_wall.wall(z,end,.152,[cut])
        m.colors[:]=["plaster"]*len(m.faces)
        lift.merge(m,lambda x,y,z:(x,y,z))
        square_door(lift,front_wall,cut,z,0)
        front_wall.band(lift,.079,.173,z+.96,z+1.128,-.054,-.015,"post")
        front_wall.band(lift,.551,1.52,z+2.283,z+2.392,-.045,-.007,"frame")
    builder.emit("FIVE-STOP-LIFT","五层共用电梯井道与五道金属层门",lift,"equipment",("MW-05","MW-14"),
                 "photo_estimated",walk="obstacle",group="楼梯电梯")


def stairs(builder):
    for name,rect,spin in (("PUBLIC",PRIMARY,False),("SERVICE",SECONDARY,True)):
        x0,y0,x1,y1=rect
        treads=MeshBuffer()
        rails=MeshBuffer()
        length=x1-x0 if spin else y1-y0
        width=y1-y0 if spin else x1-x0
        span=width*.418
        lane1=width*.261
        lane2=width*.742
        clear=length-.811
        depth=min(.338,(clear-.635)/10)
        middle_s=.098+10*depth

        def locate(s,t,z):
            return (x1-s,y0+t,z) if spin else (x0+t,y0+s,z)

        extent=list(LEVELS.items())
        for (lev,z),(upper,high) in zip(extent,extent[1:]):
            up=(high-z)/20
            half=z+up*10
            path=[locate(-.402,lane1,z),locate(-.091,lane1,z)]
            for i in range(10):
                s0=.021+i*depth
                s1=s0+depth
                z1=z+(i+1)*up
                treads.box(s0-.006,s1+.009,lane1-span/2,lane1+span/2,z1-up-.027,z1,"stone_light",matrix=locate)
                treads.tube([locate(s0-.004,lane1-span/2+.004,z1-.013),locate(s0-.004,lane1+span/2-.004,z1-.013)],
                            .013,"stone_dark",n=8)
                path.append(locate((s0+s1)/2,lane1,z1))
            treads.box(.018+10*depth,length-.027,lane1-span/2,lane2+span/2,half-.206,half,"stone",matrix=locate)
            path.extend([locate(middle_s+.217,lane1,half),locate(middle_s+.217,lane2,half)])
            for i in range(10):
                s0=.022+(9-i)*depth
                s1=s0+depth
                z1=half+(i+1)*up
                treads.box(s0-.01,s1+.009,lane2-span/2,lane2+span/2,z1-up-.032,z1,"stone_light",matrix=locate)
                treads.tube([locate(s1+.005,lane2-span/2+.004,z1-.013),locate(s1+.005,lane2+span/2-.004,z1-.013)],
                            .013,"stone_dark",n=8)
                path.append(locate((s0+s1)/2,lane2,z1))
            treads.box(-.139,.042,lane2-span/2,lane2+span/2,high-.189,high,"stone_light",matrix=locate)
            path.extend([locate(-.016,lane2,high),locate(-.49,lane2,high)])
            builder.path(f"{name.lower()}-{lev}-to-{upper}",upper,path,.184)
            for lane,z0,reverse in ((lane1,z,False),(lane2,high,True)):
                t1=lane+(.495*span if not reverse else -.495*span)
                t2=lane+(-.502*span if not reverse else .501*span)
                for t in (t1,t2):
                    intervals=[]
                    for i in range(12):
                        s=.01+depth*10*i/11
                        upz=z0+(-1 if reverse else 1)*s/depth*up
                        p=locate(s,t,upz)
                        q=locate(s,t,upz+.922)
                        rails.tube([p,q],.018,"iron",n=9)
                        intervals.append(q)
                    rails.tube(intervals,.033,"frame",n=11)
                start=locate(.035,t1,z0)
                foot=locate(.035,t1,z0+.916)
                rails.tube([start,foot],.029,"iron",n=11)
            for t in (lane1-span/2,lane2+span/2):
                p=locate(length-.16,t,half)
                q=locate(length-.15,t,half+.902)
                rails.tube([p,q],.024,"iron",n=9)
            p=locate(length-.14,lane1-span/2,half+.907)
            q=locate(length-.14,lane2+span/2,half+.907)
            rails.tube([p,q],.034,"frame",n=10)
        builder.emit("STAIRS-"+name,"可走双跑楼梯、梯梁与层间回转平台 "+name,treads,"stair",("MW-05","MW-14"),
                     "photo_estimated" if name=="PUBLIC" else "inferred",walk="support",group="楼梯电梯")
        builder.emit("RAILS-"+name,"有支承的楼梯扶手与梯脚 "+name,rails,"rail",("MW-05","MW-14"),
                     "photo_estimated" if name=="PUBLIC" else "inferred",walk="obstacle",group="楼梯电梯")


def site_surfaces(builder,site):
    floor=MeshBuffer()
    floor.vertices=site["site_vertices"]
    floor.faces=site["site_faces"]
    floor.colors=site["site_colors"]
    floor.smooths=[True]*len(floor.faces)
    builder.emit("COURTYARD-DISPLAY","有限近场·连续面、院地和道路接点",floor,"site",("MW-03","MW-08","V01/校园显示地形"),
                 "photo_estimated",walk="support",group="场地显示")
    for k,t in (("east_route","east-connection"),("garden_route","yuan-nan-connection")):
        builder.path(t,"L1",site[k],.234)
    spec=site["ramp_points"]
    platform=MeshBuffer()
    rails=MeshBuffer()
    for i,(a,b) in enumerate(zip(spec,spec[1:])):
        vec=Vector((b[0]-a[0],b[1]-a[1])).normalized()
        nx,ny=-vec.y,vec.x
        q=[(a[0]+d*nx,a[1]+d*ny,a[2]) for d in (-.731,.731)]
        q.extend((b[0]+d*nx,b[1]+d*ny,b[2]) for d in (.731,-.731))
        base=[(x,y,z-.167) for x,y,z in q]
        platform.add([*base,*q],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],"stone_light")
        for s in (-.680,.680):
            left=(a[0]+s*nx,a[1]+s*ny,a[2])
            right=(b[0]+s*nx,b[1]+s*ny,b[2])
            rails.tube([(*left[:2],left[2]+.867),(*right[:2],right[2]+.867)],.027,"iron",n=11)
            n=max(1,math.ceil(math.dist(a,b)/1.33))
            for j in range(n+1):
                q0=tuple(l+(r-l)*j/n for l,r in zip(left,right))
                rails.tube([q0,(*q0[:2],q0[2]+.872)],.027,"iron",n=10)
    builder.emit("ENTRY-RAMP","东侧门阶外的随坡通行带",platform,"site_detail",("MW-03","MW-08"),"photo_estimated","L1",
                 walk="support",group="外部踏步")
    builder.emit("ENTRY-RAMP-RAIL","东侧坡带栏杆",rails,"rail",("MW-03",),"photo_estimated","L1",walk="obstacle",
                 group="外部踏步")
    route=[]
    for a,b in zip(spec,spec[1:]):
        n=max(2,math.ceil(math.dist(a,b)/.42))
        route.extend([tuple(l+(r-l)*j/n for l,r in zip(a,b)) for j in range(n)])
    route.append(tuple(spec[-1]))
    builder.path("ramp-physical-walk","L1",route,.17)
