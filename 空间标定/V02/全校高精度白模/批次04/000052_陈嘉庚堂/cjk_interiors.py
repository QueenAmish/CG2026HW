"""Interior circulation, editable rooms and the separate historic furniture arrangement."""
from __future__ import annotations
import math
import bpy

from cjk_dimensions import (HALF_LENGTH,HALF_WIDTH,B1,L1,L2,UPPER,LEVELS,CORE_X,CORE_Y,STAIR_LANES,STUDY)
from metric_geometry import Face,MeshBuffer,Port

REF=('CJK-04','CJK-12','CJK-13')
HISTORIC='1919 附小礼堂家具 · 试显'


def floor_slabs(builder):
    for level,z,bounds in (('B1',B1,(-HALF_LENGTH,-HALF_WIDTH,HALF_LENGTH,HALF_WIDTH)),('L1',L1,(-HALF_LENGTH,-HALF_WIDTH,HALF_LENGTH,HALF_WIDTH)),('L2',L2,UPPER)):
        x0,y0,x1,y1=bounds
        parts=[bounds]
        if level!='B1':
            a,b=CORE_X; c,d=CORE_Y
            parts=[(x0,y0,x1,c),(x0,d,x1,y1),(x0,c,a,d),(b,c,x1,d)]
        m=MeshBuffer()
        for xmin,ymin,xmax,ymax in parts:
            m.box(xmin,xmax,ymin,ymax,z-.232,z,'floor' if level!='B1' else 'floor_alt')
        builder.emit('PLATE-'+level,'实体楼板与楼梯口 '+level,m,'floor',REF,'inferred',level,'support',group=f'{level} 楼板与墙')
    for key,height,bounds in (
        ('B1',L1-.282,(-HALF_LENGTH+.342,-HALF_WIDTH+.342,HALF_LENGTH-.342,HALF_WIDTH-.342)),
        ('L1',22.037,(-HALF_LENGTH+.346,-HALF_WIDTH+.346,HALF_LENGTH-.347,HALF_WIDTH-.345)),
    ):
        x0,y0,x1,y1=bounds
        a,b=CORE_X
        c,d=CORE_Y
        parts=[(x0,y0,x1,c),(x0,d,x1,y1),(x0,c,a,d),(b,c,x1,d)]
        m=MeshBuffer()
        for xmin,ymin,xmax,ymax in parts:
            m.box(xmin,xmax,ymin,ymax,height,height+.048,'plaster')
        for x in (-7.32,-4.99,-1.68,1.64,4.37,7.42):
            target_y=c-.005 if a<x<b else y1
            m.box(x-.089,x+.089,y0,target_y,height-.073,height+.004,'panelling')
            m.box(x-.115,x+.115,y0,target_y,height-.080,height-.064,'lining')
        builder.emit('CEIL-'+key,'实体抹面及内梁 '+key,m,'ceiling',REF,'inferred',key,group=key+' 楼板与墙')
    m=MeshBuffer()
    m.box(UPPER[0]+.25,UPPER[2]-.26,UPPER[1]+.25,UPPER[3]-.26,L2+2.154,L2+2.227,'plaster')
    for y in (-2.78,-.93,.93,2.78):
        m.box(UPPER[0]+.28,UPPER[2]-.27,y-.063,y+.062,L2+2.09,L2+2.170,'panelling')
    builder.emit('CEIL-L2','上层木梁与实际吊顶',m,'ceiling',('CJK-03','CJK-05'),'inferred','L2',group='L2 楼板与墙')


def stair(builder):
    notes=[]
    for lev,start,end,steps in (('B1',B1,L1,7),('L1',L1,L2,8)):
        mid=(start+end)*.5
        dz=(mid-start)/steps
        xa,xb,xc=4.485,7.17,8.135
        dx=(xb-xa)/steps
        body,rail=MeshBuffer(),MeshBuffer()
        tracks=[[ (xa-.13,STAIR_LANES[0],start) ],[]]
        for j,sy in enumerate(STAIR_LANES):
            half=.494
            face_edges=[sy-half+.027,sy+half-.029]
            st0=start if j==0 else mid
            w=dx if j==0 else -dx
            xs=xa if j==0 else xb
            for i in range(steps):
                x_a=xs+i*w
                x_b=x_a+w
                lo,hi=min(x_a,x_b),max(x_a,x_b)
                z=st0+dz*(i+1)
                body.box(lo,hi,sy-half,sy+half,z-.245,z,'lining' if i%2 else 'stone_light')
                nose=x_a-.013 if j==0 else x_a-.011
                body.box(nose,nose+.025,sy-half+.012,sy+half-.011,z-.039,z,'lining')
                for y in face_edges:
                    rail.tube([((x_a+x_b)/2,y,z+.02),((x_a+x_b)/2,y,z+.901)],.019,'iron',10)
                tracks[j].append(((x_a+x_b)*.5,sy,z))
            for y in face_edges:
                line=[(a,y,z+.912) for a,_,z in tracks[j][1:] if j==0] if j==0 else [(a,y,z+.912) for a,_,z in tracks[j]]
                if j==0:
                    line.insert(0,(xa-.095,y,start+.914))
                    line.append((xb+.24,y,mid+.919))
                else:
                    line.insert(0,(xb+.26,y,mid+.916))
                    line.append((xa-.07,y,end+.916))
                rail.tube(line,.038,'post',12)
        body.box(xb-.009,xc,STAIR_LANES[0]-.494,STAIR_LANES[1]+.494,mid-.26,mid,'stone_light')
        for y in (STAIR_LANES[0]-.466,STAIR_LANES[1]+.466):
            rail.tube([(xb-.028,y,mid+.907),(xc-.025,y,mid+.907)],.037,'post',12)
            for j in range(7):
                x=xb+j*(xc-xb)/6.-.018
                rail.tube([(x,y,mid+.021),(x,y,mid+.891)],.017,'iron',8)
        rail.tube([(xc-.029,STAIR_LANES[0]-.473,mid+.916),(xc-.025,STAIR_LANES[1]+.477,mid+.916)],.039,'post',12)
        rid=f'{lev}-STAIR'
        builder.emit('STAIRS-'+lev,'双跑木扶手石踏步 '+lev,body,'stair',REF,'inferred',lev,'support',group=lev+' 楼梯')
        builder.emit('STAIR-RAIL-'+lev,'实栏杆与连续扶手 '+lev,rail,'rail',REF,'inferred',lev,'obstacle',rid,group=lev+' 楼梯')
        path=tracks[0]+[(xb+.397,STAIR_LANES[0],mid),(xb+.397,STAIR_LANES[1],mid)]+tracks[1]+[(xa-.17,STAIR_LANES[1],end)]
        builder.path('FOLDED-'+lev,lev,path,width=.171)
        notes.append({'id':lev,'origin_level':lev,'destination_level':'L1' if lev=='B1' else 'L2',
                      'local_support_route':path,'riser_m':dz,'clear_lanes_m':[STAIR_LANES[0]-.494,STAIR_LANES[1]+.494]})
    guard=MeshBuffer()
    for y in (1.61,3.59):
        if y>3.50:
            continue
        guard.tube([(4.57,y,L2+.905),(7.86,y,L2+.905)],.036,'post',12)
        for i in range(18):
            x=4.58+i*.18
            guard.tube([(x,y,L2+.012),(x,y,L2+.885)],.016,'iron',9)
    builder.emit('TOP-GUARD','二层楼梯开口边护栏',guard,'rail',REF,'inferred','L2','obstacle','L2-STAIR',group='L2 楼梯')
    return notes


RAW_PARTITIONS={
 'B1':[
    ((-8.65,-1.42),(8.65,-1.42),[(-4.50,1.02),(2.96,1.03),(6.62,1.00)]),
    ((1.35,-5.13),(1.35,-1.42),[]),((4.40,-5.13),(4.40,-1.42),[]),
    ((2.79,-1.42),(2.79,5.13),[(.02,1.22)]),
 ],
 'L1':[
    ((-5.09,-5.13),(-5.09,5.13),[(.0,1.38)]),
    ((-8.65,-1.64),(-5.09,-1.64),[(-6.75,1.04)]),((-8.65,1.64),(-5.09,1.64),[(-6.75,1.04)]),
    ((-5.09,2.12),(3.68,2.12),[(-2.26,1.08),(2.34,.98)]),
    ((4.40,-5.13),(4.40,1.62),[(.0,1.18)]),
    ((4.4,-1.42),(8.64,-1.42),[(6.22,1.06)]),
 ],
 'L2':[
    ((-7.36,1.22),(8.22,1.22),[(-4.96,1.10),(1.54,1.10)]),
    ((-1.29,-3.43),(-1.29,1.22),[]),((3.60,-3.43),(3.60,1.22),[(-.15,1.08)]),
    ((-2.17,1.22),(-2.17,3.433),[(2.52,1.11)]),
 ],
}


def interiors(builder):
    openings=[]
    for level,rows in RAW_PARTITIONS.items():
        z=LEVELS[level]
        end={'B1':L1-.232,'L1':L2-.232,'L2':L2+2.148}[level]
        for j,(a,b,ap) in enumerate(rows):
            face=Face(a,b)
            axis=0 if abs(face.u[0])>.8 else 1
            height=min(2.06,end-z-.095)
            aps=[]
            for i,(coordinate,width) in enumerate(ap):
                s=(coordinate-a[axis])*face.u[axis]
                aps.append(Port(s-width/2,s+width/2,z,z+height))
                m=MeshBuffer()
                for u in (s-width/2+.014,s+width/2-.016):
                    face.band(m,u-.024,u+.026,z+.007,z+height+.011,-.022,.152,'panelling')
                face.band(m,s-width/2-.016,s+width/2+.017,z+height-.052,z+height+.020,-.027,.143,'panelling')
                # Use an open real leaf with shallow rails and hinge geometry.
                spring=face.p(s-width/2+.033,z,.054)
                dir=(face.n[0],face.n[1]);side=face.u
                def mm(u,v,zz):return (spring[0]+u*dir[0]+v*side[0],spring[1]+u*dir[1]+v*side[1],zz)
                m.box(.006,.75,-.020,.017,z+.027,z+height-.046,'post',matrix=mm)
                for hh in (.22,.84,1.41):
                    m.box(.044,.707,-.035,-.019,z+hh,z+hh+.055,'panelling',matrix=mm)
                m.tube([mm(.642,.038,z+1.022),mm(.603,.038,z+1.022)],.014,'iron',8)
                key=f'INT-DOOR-{level}-{j:02d}-{i:02d}'
                builder.emit(key,'室内门洞、门框与开门扇 '+key,m,'door',REF,'inferred',level,'obstacle',group=level+' 楼板与墙')
                openings.append({'id':key,'floor_level':level,'threshold_local':face.p(s,z,.06),'clear_width_m':width-.085})
            m=face.wall(z,end,.12,aps)
            builder.emit(f'INT-WALL-{level}-{j:02d}','内隔墙和门洞 '+level,m,'wall',REF,'inferred',level,'obstacle',group=level+' 楼板与墙')
    return openings


def pos(builder, rid, cid, title, block, x,y,angle=0.,dz=0.,role='furniture',walk='obstacle',source=REF):
    lev=builder.room_index[rid]['level']
    z=LEVELS[lev]+dz
    c,s=math.cos(angle),math.sin(angle)
    m=MeshBuffer()
    m.merge(block,lambda a,b,h:(x+a*c-b*s,y+a*s+b*c,z+h))
    return builder.emit(cid,title,m,role,source,'inferred',lev,walk,rid,group=lev+' 陈设')


def desk(w=1.31,d=.65,height=.75):
    m=MeshBuffer()
    m.cushion(0,0,height-.048,height,w,d,.027,'lining')
    for x in (-w*.434,w*.434):
        for y in (-d*.414,d*.414):
            m.tube([(x,y,0),(x,y,height-.049)],.022,'frame',9)
            m.cushion(x,y,.001,.023,.061,.063,.011,'stone_dark')
    m.box(-w*.433,w*.433,d*.367,d*.449,.49,height-.044,'panelling')
    return m


def chair(style='modern'):
    m=MeshBuffer()
    modern=style=='modern'
    width=.432
    for x in (-.159,.159):
        m.tube([(x*1.14,-.211,0),(x,-.189,.424),(x,.178,.441),(x*1.14,.205,.003)],.022,'post' if modern else 'panelling',10)
        m.tube([(x,.178,.404),(x,.230,.793)],.019,'frame',10)
        m.tube([(x,-.190,.198),(x,.202,.21)],.014,'post',8)
    m.cushion(0,-.004,.418,.467,width,.425,.046,'stone' if modern else 'lining')
    if modern:
        m.cushion(0,.211,.578,.808,.389,.073,.037,'lining')
    else:
        m.box(-.177,.178,.196,.225,.752,.799,'panelling')
        for j in range(4):
            x=-.115+j*.077
            m.box(x-.017,x+.017,.181,.223,.479,.772,'panelling')
    return m


def cabinet(w=1.14,d=.38,h=1.74,books=True):
    m=MeshBuffer()
    for x in (-w*.485,w*.485):m.box(x-.016,x+.016,-d*.5,d*.50,.018,h,'lining')
    m.box(-w*.465,w*.465,d*.466,d*.485,.031,h,'panelling')
    for i in range(6):
        z=.06+i*(h-.065)/5
        m.box(-w*.47,w*.47,-d*.514,d*.495,z-.018,z+.018,'lining')
        if i==5: continue
        if books:
            for j in range(10):
                rw=w*.079+(i*9+j*23)%5*.004
                x=-w*.432+j*w*.087
                h0=.125+(i*17+j*7)%11*.011
                m.box(x,x+rw,-d*.451+(j%3)*.015,d*.239,z+.021,z+.021+h0,('stone','stone_dark','alt','panelling')[(i+j)%4])
                m.box(x+.008,x+rw-.006,-d*.455+(j%3)*.015,-d*.450+(j%3)*.015,z+.06,z+.079,'lining')
        else:
            for j in range(3):
                px=(j-1)*w*.29
                m.cushion(px,-.008,z+.018,z+.167,w*.246,d*.747,.017,'stone_dark' if j%2 else 'post')
                m.box(px-w*.082,px+w*.081,-d*.38,-d*.355,z+.098,z+.115,'ivory')
    return m


def workstation(w=1.54):
    m=desk(w,.71)
    base=.751
    m.cushion(.18,.154,base,base+.026,.357,.234,.018,'post')
    m.box(.14,.221,.137,.189,base+.022,base+.239,'frame')
    m.box(-.116,.479,.124,.176,base+.183,base+.532,'frame')
    m.box(-.096,.458,.116,.126,base+.203,base+.515,'glass_mid')
    m.cushion(0.,-.144,base+.004,base+.024,.49,.163,.010,'frame')
    for j in range(4):
        for k in range(12):
            x=-.214+k*.037
            y=-.202+j*.035
            m.box(x-.014,x+.012,y-.013,y+.012,base+.023,base+.028,'stone')
    m.cushion(.38,-.11,base+.004,base+.021,.074,.118,.027,'frame')
    m.box(-.590,-.340,.053,.321,.037,.552,'post')
    for j in range(8):
        m.box(-.580,-.449,.045,.055,.103+j*.027,.109+j*.027,'stone_dark')
    return m


def probe_bench(kind):
    m=desk(1.84,.82,.851)
    # Scale and arrangement are inferred. Cylinders, boot ribs and staged boxes are editable display geometry.
    for x in (-.47,.09,.513):
        m.cushion(x,-.038,.852,.907,.255,.353,.02,'lining')
        for j in range(5):
            y=-.141+j*.081
            m.tube([(x-.084,y,.904),(x+.094,y,.904)],.016,'post',9)
    for i,(x,y,ww,ll) in enumerate(((-.50,.10,.036,.335),(.038,.111,.065,.245),(.52,.123,.048,.251))):
        h=.957 if kind==0 else .949
        m.tube([(x-ll*.5,y,h),(x+ll*.5,y,h)],ww,'stone_dark',18)
        m.tube([(x-.105,y,h),(x-.088,y,h)],ww*1.16,'lining',14)
        m.tube([(x+.080,y,h),(x+.111,y,h)],ww*1.14,'ridge',14)
        m.tube([(x+ll*.5,y,h),(x+ll*.50+.054,y-.020,h-.015),(x+ll*.5+.085,y-.088,h-.041)],.009,'frame',9)
        for v in (-1,1):m.box(x+v*.070-.026,x+v*.070+.024,y-.043,y+.045,.906,h-.018,'post')
    return m


def lectern():
    m=MeshBuffer()
    m.cushion(0,0,.006,.053,.53,.422,.023,'lining')
    m.cushion(0,.031,.051,1.038,.422,.355,.036,'panelling')
    m.box(-.263,.263,-.208,.182,1.031,1.080,'lining')
    m.box(-.244,.243,-.208,-.187,1.082,1.122,'post')
    m.tube([(-.18,.124,1.08),(-.18,.126,1.199),(-.13,.048,1.247)],.009,'frame',12)
    m.tube([(-.13,.047,1.244),(-.098,.010,1.244)],.018,'frame',9)
    return m


def furniture(builder):
    for level,row in STUDY['room_static_study'].items():
        for rid,name,rect,text in row['names']:
            if rid in builder.room_index: continue
            purpose='stair' if 'STAIR' in rid else 'circulation' if rid=='L1-OPEN' else 'equipment_research' if level=='B1' else 'committee_room' if rid=='L1-HALL' else 'office'
            builder.room(rid,level,name,purpose,rect)
    # Keep paths and real door openings clear by grouping furniture against long wall runs.
    for i,(x,y) in enumerate(((-6.58,3.84),(-4.20,3.84),(-1.82,3.72))):
        pos(builder,'B1-LAB',f'B1-TANK-BENCH-{i+1}','研究台架和传感器白模',probe_bench(i%2),x,y,0.,role='equipment')
    pos(builder,'B1-LAB','B1-LAB-DESK','实验记录工作位',workstation(),-7.9,1.96,math.pi/2,role='equipment')
    pos(builder,'B1-LAB','B1-LAB-CHAIR','记录椅',chair(),-7.25,2.,-math.pi/2)
    for i,x in enumerate((-7.62,-5.76,-1.4,.32)):
        pos(builder,'B1-STORE',f'B1-BOX-SHELF-{i+1}','器材周转箱储架',cabinet(1.32,.48,1.77,False),x,-4.57)
    pos(builder,'B1-RECORD','B1-FILING','室内资料柜',cabinet(1.72,.44,1.77),2.73,-4.59)
    pos(builder,'B1-RECORD','B1-RECORD-DESK','资料整理案板',desk(1.14),3.50,-3.26,-math.pi/2)
    pos(builder,'B1-SERVICE','B1-SERVICE-BOXES','设备收纳与维护箱',cabinet(2.17,.55,1.81,False),6.74,-4.52)
    pos(builder,'B1-SERVICE','B1-POWER','编号走线与通用电器柜',cabinet(.64,.43,1.77,False),7.70,-3.0,-math.pi/2,role='equipment')
    # West lobby and two side rooms.
    pos(builder,'L1-FOYER','FOYER-BOARD','附小与近岸海洋用途解释板',cabinet(.84,.32,1.53),-7.76,1.26,math.pi,role='equipment')
    pos(builder,'L1-FOYER','FOYER-SEAT','弧门厅等候座',chair(),-7.84,-1.14,math.pi)
    for i,x in enumerate((-7.65,-6.31)):
        pos(builder,'L1-ARCHIVE',f'WALL-LIBRARY-{i+1}','书籍、目录册、真正横隔格书架',cabinet(1.19,.43,1.89),x,4.65)
    pos(builder,'L1-ARCHIVE','READING-TABLE','档案阅览桌与桌面书册',desk(1.44,.81),-7.55,3.01,math.pi/2)
    pos(builder,'L1-ARCHIVE','READING-CHAIR-A','阅览靠背座',chair(),-6.95,3.29,math.pi/2)
    pos(builder,'L1-ARCHIVE','READING-CHAIR-B','阅览靠背座',chair(),-6.98,2.79,math.pi/2)
    pos(builder,'L1-COLLAB','COORDINATION-STATION','接待工作位与座位',workstation(),-7.95,-3.49,math.pi/2)
    pos(builder,'L1-COLLAB','COORDINATION-CHAIR','接待位座椅',chair(),-7.28,-3.54,-math.pi/2)
    pos(builder,'L1-COLLAB','COORDINATION-CAB','外借文档与目录柜',cabinet(1.64,.48,1.82),-6.52,-4.71,math.pi)
    v=-2.76
    pos(builder,'L1-HALL','HALL-LECTERN','可移动讲台、弧面话筒与底板',lectern(),3.08,v,math.pi/2,role='equipment')
    screen=MeshBuffer()
    screen.box(-.841,.841,.112,.153,.835,1.902,'frame')
    screen.box(-.813,.813,.104,.116,.861,1.876,'stone_light')
    for i in range(4):
        xy=[(-.68+.071*j,.101,1.16+i*.106+.031*math.sin(j*.54+i*.60)) for j in range(19)]
        screen.tube(xy,.0059,'stone_dark',7)
        screen.box(.532,.652,.097,.103,1.155+i*.109,1.167+i*.109,'stone_dark')
    screen.box(-.643,.645,.098,.104,1.737,1.751,'frame')
    screen.box(-.643,.280,.098,.103,1.699,1.712,'stone')
    screen.tube([(-.689,.148,.163),(-.689,.148,.845)],.021,'frame',10)
    screen.tube([(.689,.148,.163),(.689,.148,.845)],.021,'frame',10)
    for x in (-.69,.69):screen.tube([(x,-.169,.029),(x,.313,.029)],.027,'iron',9)
    pos(builder,'L1-HALL','HALL-SCREEN','海洋议题陈列板和可移支架',screen,3.60,-3.64,-math.pi/2,role='equipment')
    for i,x in enumerate((-3.62,-2.61,-1.60,-.59,.42,1.43)):
        for j,y in enumerate((-2.37,-1.81,-1.25,.82,1.32)):
            pos(builder,'L1-HALL',f'HALL-SEAT-{i+1:02d}-{j+1:02d}','当代研讨椅',chair(),x,y,math.pi/2)
    pos(builder,'L1-OPEN','OPEN-LIBRARY','珍贵档案的解释性书架',cabinet(1.62,.39,1.58),.14,4.71)
    pos(builder,'L1-OPEN','OPEN-WALL-DESK','北侧展示资料桌',desk(1.70,.69),2.73,4.42)
    pos(builder,'L1-SERVICE','L1-UTILITY-CAB','后勤和资料设备柜',cabinet(1.66,.47,1.86,False),6.54,-4.60)
    pos(builder,'L1-SERVICE','L1-UTILITY-TABLE','维护工作面',probe_bench(1),7.78,-3.35,-math.pi/2,role='equipment')
    for i,(x,y) in enumerate(((-6.78,-2.02),(-4.81,-2.06),(-2.87,-2.03))):
        pos(builder,'L2-WEST',f'WORK-DR-{i+1}','显示器键盘、桌架及记录位',workstation(1.49),x,y,math.pi)
        pos(builder,'L2-WEST',f'WORK-CH-{i+1}','研究办公椅',chair(),x,y+.68,0.)
    pos(builder,'L2-WEST','L2-BOOKS','剖面推算和手册书架',cabinet(1.53,.39,1.49),-5.07,-3.20,math.pi)
    for i,x in enumerate((-.37,1.70)):
        pos(builder,'L2-DATA',f'L2-DATA-WS-{i+1}','数据模拟工作台',workstation(),x,-2.26,math.pi,role='equipment')
        pos(builder,'L2-DATA',f'L2-DATA-CHAIR-{i+1}','数据室办公椅',chair(),x,-1.60)
    pos(builder,'L2-DATA','L2-DATA-BOARD','海岸断面展板与自立边框',screen,2.98,-1.93,-math.pi/2,role='equipment')
    pos(builder,'L2-MEETING','DISCUSSION-TABLE','小组讨论会议桌',desk(2.20,.79),-4.82,2.057)
    for i,x in enumerate((-5.65,-5.10,-4.55,-4.0)):
        pos(builder,'L2-MEETING',f'DISCUSS-{i+1}','讨论座椅',chair(),x,2.88,math.pi)
    pos(builder,'L2-MEETING','DISCUSS-END','文献架和白板支承',cabinet(.85,.34,1.62),-6.94,2.67,math.pi/2)
    pos(builder,'L2-STORE','L2-STORE-SHELF','上层器材储柜',cabinet(1.79,.47,1.77,False),5.28,-2.988,math.pi)
    pos(builder,'L2-STORE','L2-STORE-WORKTABLE','打印桌和图纸抽屉',desk(1.71,.72),7.23,-1.89,-math.pi/2)
    printer=MeshBuffer()
    printer.cushion(.0,0,.751,.93,.515,.487,.031,'post')
    printer.box(-.236,.232,-.205,-.085,.912,.954,'lining')
    printer.box(-.219,.224,-.167,-.147,.813,.849,'frame')
    printer.box(-.202,.199,-.181,-.161,.798,.813,'ivory')
    pos(builder,'L2-STORE','L2-PRINTER','文印设备与可见纸槽',printer,7.23,-1.77,-math.pi/2,role='equipment')

    # Keep practical overhead lighting on the modeled ceilings without image textures.
    for level,xs,yvals in (('B1',(-6,-2,2,6),(-2.92,.0,3.05)),('L1',(-6.,-2.,2.,6.),(-3.20,0.,3.17)),('L2',(-5.7,-2.2,1.4,5.58),(-2.36,.0,2.6))):
        z=LEVELS[level]+{'B1':2.163,'L1':2.515,'L2':2.093}[level]
        m=MeshBuffer()
        for x in xs:
            for y in yvals:
                if x>4.7 and y>1.55:continue
                m.box(x-.493,x+.493,y-.033,y+.034,z-.027,z,'frame')
                m.tube([(x-.447,y,z-.036),(x+.445,y,z-.036)],.019,'light',10)
        builder.emit('LIGHTING-'+level,'室内实体灯具 '+level,m,'equipment',REF,'inferred',level,group=level+' 陈设')


def history(builder):
    column=bpy.data.collections.new(HISTORIC)
    builder.scene.collection.children.link(column)
    column.hide_render=True
    column.hide_viewport=True
    model_chair=chair('wood')
    h=LEVELS['L1']
    for row in range(6):
        x=-3.66+row*.91
        for j,y in enumerate([-.48+s*(.816+k*.485) for s in (-1,1) for k in range(4)]):
            shape=MeshBuffer()
            shape.merge(model_chair,lambda a,b,z:(x-b,y+a,h+z))
            key=f'HISTORIC-CHAIR-{row+1:02d}-{j+1:02d}'
            mesh=bpy.data.meshes.new(key)
            mesh.from_pydata([builder.xyz(q) for q in shape.vertices],[],shape.faces)
            mesh.materials.append(builder.materials['panelling'])
            for polygon in mesh.polygons:polygon.use_smooth=True
            ob=bpy.data.objects.new(key,mesh);column.objects.link(ob)
            ob['object_status']='inferred_historical_furnishing_preview'
    dais=MeshBuffer()
    dais.box(2.54,3.91,-2.998,1.807,h,h+.180,'lining')
    dais.box(2.32,2.56,-1.32,.13,h,h+.089,'lining')
    dais.merge(lectern(),lambda u,v,z:(3.38-v,-1.98+u,h+.18+z))
    mesh=bpy.data.meshes.new('HISTORIC-DAIS')
    mesh.from_pydata([builder.xyz(v) for v in dais.vertices],[],dais.faces)
    mesh.materials.append(builder.materials['panelling'])
    ob=bpy.data.objects.new('HISTORIC-DAIS',mesh);column.objects.link(ob)
    ob['object_status']='inferred_historical_furnishing_preview'
    column['preview_only']=True
    column['seat_count_preview']=48
    column['record_refs']='CJK-03 · CJK-12'
    return column.name
