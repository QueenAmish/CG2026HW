"""The documented public rooms. Photo-led object geometry and explicit seat counts."""
from __future__ import annotations

import math
from mathutils import Vector

from hdq_dimensions import HALL, SEATS, LEVELS, L1, ROOFS
from hdq_rooms import placed, desk, chair, cabinet, display_board, portal_component
from metric_geometry import Face, MeshBuffer, Port

HALL_REFS=('HDQ-09','HDQ-11','HDQ-12','HDQ-13')
MEETING_DOCS=('HDQ-09','HDQ-10','HDQ-18')


def theater_chair():
    m=MeshBuffer()
    for s in (-1.,1.):
        x=s*.205
        m.cushion(x,0,.004,.035,.101,.235,.014,'frame')
        m.box(x-.032,x+.032,-.191,.175,.024,.340,'post')
        m.tube([(x,-.098,.324),(x,.146,.346),(x,.165,.604)],.022,'iron',12)
        m.cushion(x,-.023,.582,.635,.076,.479,.035,'panelling')
        m.tube([(x,.148,.392),(x,.216,.620),(x,.264,.869)],.032,'frame',13)
        m.tube([(x-.029,.08,.131),(x+.029,.08,.131)],.022,'stone_dark',10)
    m.cushion(0,-.031,.414,.495,.412,.447,.063,'glass')
    m.cushion(0,.229,.531,.919,.438,.111,.051,'panelling')
    m.cushion(0,.221,.792,.947,.442,.152,.047,'ivory')
    # The separately shaped ivory covers roll over the backs in the hall photos.
    for side in (-1,1):
        x=side*.161
        m.tube([(x,.160,.899),(x,.173,.927),(x,.235,.950),(x,.296,.902),(x,.299,.815)],.010,'lining',10)
    for side in (-1,1):
        x=side*.166
        m.cushion(x,-.105,.037,.052,.058,.060,.009,'iron')
        m.cushion(x,.066,.039,.052,.059,.061,.009,'iron')
    return m


def lectern_with_emblem():
    m=MeshBuffer()
    m.cushion(0,0,.014,.065,.801,.522,.058,'lining')
    z1=1.112
    top=[(-.422,-.238,z1),(.419,-.239,z1),(.412,.241,z1),(-.412,.241,z1)]
    base=[(-.303,-.175,.065),(.306,-.177,.065),(.284,.190,.065),(-.281,.189,.065)]
    m.add(base+top,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],'panelling')
    m.cushion(0,-.004,z1-.002,z1+.066,.902,.659,.041,'post')
    m.box(-.424,.426,-.352,-.289,z1+.060,z1+.111,'lining')
    normal=.239
    m.tube([(0,-.210,.744),(0,-.233,.744)],.156,'stone_dark',64)
    for r in (.148,.124,.087):
        points=[(r*math.cos(t),-normal,.744+r*math.sin(t)) for t in (j*math.tau/68 for j in range(69))]
        m.tube(points,.008 if r>.1 else .006,'stone_light',10)
    for s in (-1,1):
        m.tube([(s*.014,-normal-.009,.696),(s*.046,-normal-.011,.768),(s*.069,-normal-.009,.792)],.009,'ivory',10)
    m.tube([(0.,-normal-.010,.677),(0.,-normal-.010,.793)],.011,'ivory',10)
    m.tube([(-.18,.144,z1+.060),(-.108,.126,z1+.214),(-.075,.024,z1+.248)],.012,'frame',12)
    m.tube([(-.075,.026,z1+.249),(-.051,-.012,z1+.249)],.021,'frame',13)
    return m


def auditorium(builder,assets):
    x0,y0,x1,y1=HALL
    stage=SEATS['stage_top_Z_m']
    rows=SEATS['seat_rows']
    floor=MeshBuffer()
    td=MeshBuffer()
    levels=[]
    for i,strip in enumerate(assets['hall_seating_support']):
        previous,stop=strip['start_u'],strip['end_u']
        z=strip['top_display_z_m']
        for triangle in strip['faces']:
            floor.prism(triangle,z-.199,z,'floor' if i%2 else 'floor_alt')
        if i:
            for y in (-11.025,-7.264):
                td.box(previous-.013,previous+.051,y-.504,y+.502,z-.023,z+.001,'lining')
        levels.append((previous,stop,z))
    builder.emit('HALL-DECK','101 实体阶席层板和后排同高平台',floor,'floor',HALL_REFS,'photo_estimated','L1','support',group='101 坐席与台口')
    builder.emit('HALL-DECK-NOSES','各级座坡前缘止滑收口',td,'site_detail',HALL_REFS,'inferred','L1',group='101 坐席与台口')
    platform=MeshBuffer()
    front=-15.30
    edge=[(-19.56,y0+.051),(-15.75,y0+.058),(front,y0+.73),(front,y1-.68),(-15.68,y1-.047),(-19.56,y1-.061)]
    platform.prism(edge,15.79,stage,'lining')
    for j in range(2):
        z=15.8+(j+1)*(stage-15.8)/3
        u=front+.376-(j+.0)*.190
        for y in (-14.311,-4.591):
            platform.box(u-.181,u+.016,y-.573,y+.573,15.789,z,'stone_light')
    builder.emit('HALL-STAGE','木饰台口、舞台实际坡前与两小梯',platform,'floor',HALL_REFS,'photo_estimated','L1','support',group='101 坐席与台口')
    speaker=lectern_with_emblem()
    placed(builder,'101','101-LECTERN','实拍斜缘演讲台与圆章',speaker,-16.46,-13.24,math.pi/2,base=stage,
           role='equipment',source=HALL_REFS,state='photo_estimated')
    title_back=MeshBuffer()
    frame_x=-17.676
    cy=-9.17
    top=21.123
    title_back.box(frame_x-.117,frame_x-.036,cy-2.875,cy+2.878,17.197,top,'frame')
    title_back.box(frame_x-.03,frame_x+.007,cy-2.792,cy+2.792,17.304,top-.081,'ivory')
    title_back.box(frame_x-.133,frame_x+.038,cy-2.95,cy+2.96,top-.041,top+.089,'post')
    title_back.box(frame_x-.052,frame_x+.022,cy-2.797,cy+2.799,17.221,17.302,'stone_dark')
    for zz in (17.429,20.785):
        for yy in (cy-2.54,cy+2.54):
            title_back.box(-17.811,-17.666,yy-.056,yy+.057,zz-.059,zz+.055,'post')
    for j in range(17):
        y=y0+.224+j*.734
        if y>y1-.224:continue
        title_back.box(frame_x-.200,frame_x-.163,y-.025,y+.023,stage+.166,22.015,'lining')
    builder.emit('101-SCREEN-STAGE','后台卷屏、金属框和竖向木饰缝',title_back,'equipment',HALL_REFS,'photo_estimated','L1',
                 'obstacle','101',group='101 坐席与台口')

    walls=[
        (Face((x0,y0),(x1,y0)),[],'S'),
        (Face((x1,y1),(x0,y1)),[],'N'),
        (Face((x1,y0),(x1,y1)),[(-10.97,1.41,L1),(-7.21,1.43,L1)],'E'),
        (Face((-17.97,y1),(-17.97,y0)),[(-14.33,.965,stage),(-3.68,1.01,stage)],'W'),
    ]
    doors=[]
    for face,arr,side in walls:
        holes=[]
        for j,(y,width,foot) in enumerate(arr):
            at=(y-face.center[1])*face.u[1]
            port=Port(at-width/2,at+width/2,foot,foot+2.164)
            holes.append(port)
            key='HALL-DOOR-'+side+str(j+1)
            portal_component(builder,face,port,'L1',key)
            doors.append({'id':key,'threshold_xyz':face.p(at,foot,.014),'width_m':width})
        body=face.wall(15.79,22.185,.17,holes)
        if side=='W':
            for k in range(18):
                a=face.length*k/18+.008
                b=face.length*(k+1)/18-.009
                for bottom,top in ((stage+.017,18.362),(18.373,21.375)):
                    if not any(a<door.right+.02 and b>door.left-.02 and bottom<door.head+.02 for door in holes):
                        face.band(body,a,b,bottom,top,.171,.204,'panelling' if k%4!=1 else 'lining')
            face.band(body,1.055,face.length-1.046,21.411,21.668,.178,.275,'post')
            face.band(body,1.055,face.length-1.046,21.339,21.411,.182,.225,'lining')
        if side in ('S','N'):

            for i in range(17):
                ulo=face.length*(i+.025)/17
                uhi=face.length*(i+.969)/17
                x,_,_=face.p((ulo+uhi)*.5,0,0)
                z=next((r[2] for r in levels if r[0]-1.e-6<=x<=r[1]+1.e-6),15.8)
                face.band(body,ulo,uhi,z+.04,17.968,.003,.039,'panelling')
                face.band(body,ulo,uhi,17.946,18.007,.012,.057,'lining')
                for z in (18.081,18.884,19.707):
                    face.band(body,ulo+.009,uhi-.002,z,z+.74,.006,.046,'stone' if i%2 else 'plaster')
                for k in range(6):
                    v=ulo+.09+(uhi-ulo-.18)*k/5
                    face.band(body,v-.008,v+.008,20.534,21.717,.012,.061,'panelling')
        builder.emit('HALL-BOUND-'+side,'实际墙、侧板与台边小门 '+side,body,'wall',HALL_REFS,'photo_estimated','L1',
                     'obstacle',group='101 坐席与台口')

    ceiling=MeshBuffer()
    panels=6
    reach=y1-y0-.28
    def arch(x,y):
        t=(y-(y0+y1)*.5)/(reach*.5)
        return 21.04+.867*math.sqrt(max(0.,1.-t*t))+.035*math.sin((x+19.65)*.37)
    for i in range(panels):
        ylo=y0+.146+i*reach/panels+.026
        yhi=y0+.146+(i+1)*reach/panels-.027
        order=18
        pts=[(x,y,arch(x,y)) for j in range(order+1)
                for x in [-19.14+(x1+19.04)*j/order]
                for k in range(8) for y in [ylo+(yhi-ylo)*k/7]]
        rings=[(q*8+r,q*8+r+1,(q+1)*8+r+1,(q+1)*8+r) for q in range(order) for r in range(7)]
        ceiling.add(pts,rings,'plaster',True)
        ceiling.add([(x,y,z+.088) for x,y,z in pts],[tuple(reversed(f)) for f in rings],'stone_light',True)
        rr=ylo-.017
        ceiling.tube([(x,rr,arch(x,rr)+.020) for x in (-18.93,-15.62,-12.31,-9.,-5.69,-2.38,.93,4.27)],.030,'panelling',12)
        for x in (-16.85,-12.99,-9.14,-5.32,-1.46,2.21):
            y=(ylo+yhi)*.5
            z=arch(x,y)
            ceiling.lathe(x,y,[(z-.045,.102),(z-.015,.115),(z+.020,.105)],'frame',16)
            ceiling.circle(x,y,z-.046,z-.023,.085,'light',20)
    # Real lighting bridge and suspended projector.
    beamx=-13.775
    ceiling.box(beamx-.139,beamx+.136,y0+1.22,y1-1.29,21.230,21.411,'frame')
    for j in range(8):
        y=y0+1.52+(y1-y0-3.07)*j/7
        ceiling.box(beamx-.206,beamx+.207,y-.214,y+.223,21.204,21.257,'light')
        ceiling.tube([(beamx,y,21.416),(beamx,y,arch(beamx,y)+.06)],.016,'iron',9)
    y=(y0+y1)*.5
    ceiling.tube([(beamx+4.35,y,21.842),(beamx+4.35,y,20.937)],.042,'iron',14)
    ceiling.cushion(beamx+4.35,y,20.757,20.946,.516,.431,.050,'lining')
    ceiling.tube([(beamx+4.06,y,20.84),(beamx+3.994,y,20.84)],.074,'frame',20)
    ceiling.tube([(beamx+3.994,y,20.84),(beamx+3.973,y,20.84)],.050,'glass_mid',16)
    builder.emit('101-ARCH-TECH','空间弧吊顶、分片灯带与真实吊投影',ceiling,'ceiling',HALL_REFS,'photo_estimated','L1',group='101 坐席与台口')

    seats=[]
    chair=theater_chair()
    for j,row in enumerate(rows):
        x,z=row['u_m'],row['floor_z_m']
        for bank,positions in row['bank_seats_v_m'].items():
            for i,y in enumerate(positions,1):
                key=f'101-SEAT-{j+1:02d}-{bank}-{i:02d}'
                obj=placed(builder,'101',key,'讲学厅带罩座椅  '+key,chair,x,y,-math.pi/2,
                           base=z,source=HALL_REFS,state='photo_estimated')
                obj['seat_index']=len(seats)+1
                obj['seat_bank']=bank
                obj['seat_plan_from_photo_capacity']=True
                seats.append({'id':key,'center_local':[x,y,z],'row':j+1,'bank':bank})
    if len(seats)!=250:
        raise ValueError('101 actual chairs must match the published capacity count')

    for i,(x,y,z) in enumerate(((-16.45,-4.82,stage),(-18.80,-4.15,stage),(-18.80,-13.77,stage))):
        m=cabinet(.713,.361,1.068,True)
        placed(builder,'101','101-SIDECAB-'+str(i+1),'舞台侧音箱、周转和备用设备',m,x,y,math.pi/2,base=z,
               role='equipment',source=HALL_REFS,state='inferred')
    return {'seats':seats,'side_doors':doors,'level_strips':levels,'stage_z':stage,'stage_span':edge,'prescribed_gap_m':SEATS['aisles_between_banks_m']}


def meeting_103(builder):
    row_centers=(8.977,10.125,11.273,12.355)
    x_centers=(-3.085,-2.405,-1.725,-1.045,-.365,2.570,3.250,3.930,4.610,5.290)
    conf=chair(.49)
    refs=MEETING_DOCS
    positions=[]
    for i,y in enumerate(row_centers,1):
        for half,x in enumerate((-1.725,3.930)):
            m=desk(3.32,.432,.752)
            placed(builder,'103',f'103-TABLE-{i}-{half+1}','会议用三段桌组',m,x,y+.426,0.,source=refs)
        for j,x in enumerate(x_centers,1):
            key=f'103-CHAIR-{i}-{j:02d}'
            ob=placed(builder,'103',key,'会议室独立座椅 '+key,conf,x,y,math.pi,source=refs)
            ob['seat_index']=(i-1)*10+j
            positions.append({'id':key,'center_local':[x,y,L1]})
    placed(builder,'103','103-PANEL','会议屏架及介绍板',display_board(),.859,13.498,0.,source=refs,role='equipment')
    placed(builder,'103','103-CABINET','储藏与桌面文具柜',cabinet(.913,.439,1.74,True),6.61,12.63,-math.pi/2,source=refs)
    placed(builder,'103','103-LECTERN','小型会务发言台',lectern_with_emblem(),6.04,13.097,0.,source=refs,role='equipment')
    return positions

