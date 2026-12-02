"""Editable white-model interiors and venue-specific removable furniture."""

import json
import math

from metric_geometry import Face, MeshBuffer, Port
from wenke_architecture import physical_door
from wenke_program import door_width, door_xy


PROGRAM = ('WK-OLD', 'WK-CAD')


def rotate_xy(theta,x,y,z):
    c,s=math.cos(theta),math.sin(theta)
    return lambda a,b,k:(x+c*a-s*b,y+s*a+c*b,z+k)


_SEATS={}


def chair(style):
    if style in _SEATS:
        return _SEATS[style]
    kit=MeshBuffer()
    theater=style=='theater'
    panel=style in ('theater','conference','meeting')
    width=.505 if theater else .442
    height=.452 if panel else .424
    depth=.438 if panel else .418
    back=.955 if theater else 1.018 if style=='meeting' else .87
    if style=='seminar':
        back=.815
    kit.cushion(0,0,height-.017,height+.049,width,depth,.061,'fabric' if panel else 'panelling')
    skin=MeshBuffer()
    skin.cushion(0,0,.015,.095,width*.91,back-height+.04,.052,'fabric' if panel else 'panelling')
    kit.merge(skin,lambda x,y,z:(x,.168+z+.105*y,height+.026+(back-height)/2+y))
    for side in (-1,1):
        u=side*(width/2.-.05)
        legs=[(u,-.177,0),(u,-.145,height-.045),(u,.131,height-.06),(u,.185,back-.068),(u,.231,back-.022)]
        kit.tube(legs,.023 if theater else .018,'post' if panel else 'iron',12)
        kit.tube([(u,.176,0),(u,.151,height-.045)],.026 if theater else .015,'iron',10)
        for p in (-.173,.171):
            kit.circle(u,p,.0,.012,.030,'stone_dark',12)
        if panel:
            arm=MeshBuffer()
            arm.cushion(u,0,height+.226,height+.270,.066,.319,.028,'panelling')
            kit.merge(arm,lambda x,y,z:(x,y+.019,z))
            kit.tube([(u,.107,height+.08),(u,.098,height+.233)],.017,'iron',10)
        if theater:
            kit.box(u-.018,u+.018,-.098,.141,.27,.394,'post')
            kit.circle(u,.147,.345,.395,.028,'stone',10)
    kit.tube([(-width*.41,-.142,.283),(width*.41,-.142,.283)],.013,'iron',10)
    _SEATS[style]=kit
    return kit


def placed_seats(positions, style, z):
    merged=MeshBuffer()
    shape=chair(style)
    for x,y,yaw in positions:
        merged.merge(shape,rotate_xy(yaw,x,y,z))
    return merged


def register_seats(builder,obj,positions,z):
    obj['seat_count']=len(positions)
    obj['seat_points_json']=json.dumps([builder.xyz((x,y,z)) for x,y,_ in positions],separators=(',',':'))


def furniture_table(mesh, x,y,z,w,d, *, roundness=.10, top=.755, modesty=False):
    mesh.cushion(x,y,z+top-.051,z+top,w,d,roundness,'panelling')
    for i in (-1,1):
        for j in (-1,1):
            a,b=x+i*(w/2.-.114),y+j*(d/2.-.104)
            mesh.tube([(a,b,z),(a,b,z+top-.031)],.036 if w>2.0 else .025,'post',12)
    if w>5.1:
        for u in (x-w*.18,x+w*.18):
            mesh.box(u-.067,u+.067,y-d*.42,y+d*.42,z+.016,z+top-.021,'panelling')
    if modesty:
        mesh.box(x-w*.44,x+w*.44,y-d*.30-.021,y-d*.30+.012,z+.19,z+top-.052,'panelling')


def cabinet(mesh, x,y,z,l,depth,h,angle=0.0,glass=False,books=False,lower=True):
    transform=rotate_xy(angle,x,y,z)
    buf=MeshBuffer()
    buf.box(0,l,0,depth,.0,.072,'post')
    buf.box(0,l,depth-.047,depth,.062,h,'panelling')
    buf.box(0,l,0,depth,h-.04,h,'panelling')
    cols=max(1,round(l/.78));shelf_bottom=.68 if lower else .13
    for j in range(cols+1):
        s=j*(l-.047)/cols
        buf.box(s,s+.047,0,depth,.044,h,'panelling')
    levels=4 if h>1.90 else 2
    for k in range(levels+1):
        ht=shelf_bottom+k*(h-shelf_bottom-.08)/levels
        buf.box(.041,l-.043,.056,depth-.018,ht-.028,ht,'panelling')
        if books and k<levels:
            for j in range(cols):
                stride=(l-.05)/cols
                bx=.09+j*stride
                for book in range(9):
                    w=.019+.011*((book*7+j*3+k)%5)
                    hm=.139+.018*((book+k*2+j)%6)
                    if bx+w >= (j+1)*stride-.03:
                        break
                    buf.box(bx,bx+w,.13,depth-.033,ht,ht+hm,('fabric','stone_light','panelling','ivory')[((book*3+j+k)%4)])
                    buf.box(bx+.003,bx+w-.002,.125,.132,ht+.023,ht+.041,'stone_dark')
                    bx+=w+.011
    if lower or glass:
        for j in range(cols):
            u=j*l/cols+.056
            v=(j+1)*l/cols-.026
            if lower:
                buf.box(u,v,-.016,.016,.095,shelf_bottom-.047,'panelling')
                buf.tube([(v-.055,-.036,.365),(v-.055,-.036,.481)],.009,'iron',9)
            if glass:
                # Thin geometric glass leaves with frames; presentation mode uses
                # softly recessed low-contrast panels rather than transparencies.
                buf.box(u+.027,v-.022,.042,.058,shelf_bottom+.038,h-.071,'glass_light')
                for s in (u,v-.028):
                    buf.box(s,s+.029,.011,.066,shelf_bottom+.022,h-.051,'post')
                for a in (shelf_bottom+.022,h-.077):
                    buf.box(u,v,.01,.072,a,a+.029,'post')
    mesh.merge(buf,transform)


def screen(mesh,x,y,z,w,h,angle=0.0,freestand=False):
    tf=rotate_xy(angle,x,y,z)
    buf=MeshBuffer()
    buf.box(-w/2-.022,w/2+.022,-.056,.052,-.023,h+.026,'frame')
    buf.box(-w/2,w/2,-.068,-.053,0,h,'glass_mid')
    buf.box(-w/2,w/2,-.070,-.068,.018,.030,'glass_light')
    if freestand:
        for u in (-w*.29,w*.29):
            buf.tube([(u,.10,-z if z<1.5 else -1.17),(u,.10,.34)],.032,'iron',12)
            buf.tube([(u,-.28,-1.145),(u,.43,-1.145)],.035,'iron',12)
    mesh.merge(buf,tf)


def lectern(mesh,x,y,z,turn=0,wide=.66):
    gear=MeshBuffer()
    gear.box(-wide*.45,wide*.45,-.30,.315,.0,.075,'stone_dark')
    for s in (-1,1):
        u=s*.168
        gear.box(u-.034,u+.034,-.194,.194,.069,.96,'post')
    gear.box(-.251,.251,-.20,-.171,.13,.93,'panelling')
    gear.cushion(0,0,.99,1.065,wide,.505,.045,'panelling')
    gear.tube([(.188,.118,1.057),(.188,.118,1.34),(.188,.067,1.412),(.188,.004,1.432)],.014,'iron',9)
    gear.tube([(.188,.005,1.432),(.188,-.069,1.457)],.027,'frame',12)
    gear.box(-.158,.111,-.141,.036,1.063,1.086,'equipment')
    mesh.merge(gear,rotate_xy(turn,x,y,z))


def rectangular_tray(mesh,x0,y0,x1,y1,z):
    for a,b in [((x0,y0),(x1,y0)),((x1,y0),(x1,y1)),((x1,y1),(x0,y1)),((x0,y1),(x0,y0))]:
        mesh.tube([(*a,z),(*b,z)],.032,'joint',10)
        mesh.tube([(*a,z-.038),(*b,z-.038)],.016,'light',10)


def ellipse_tray(mesh,cx,cy,z,rx,ry):
    rim=[(cx+rx*math.cos(n*math.tau/96),cy+ry*math.sin(n*math.tau/96),z) for n in range(97)]
    mesh.tube(rim,.043,'panelling',12)
    mesh.tube([(x,y,z-.046) for x,y,z in rim],.018,'light',10)


def sofa(mesh,x,y,z,w,d,angle=0):
    m=MeshBuffer()
    m.cushion(0,0,.147,.364,w,d,.115,'panelling')
    channels=round(w/.69)
    for i in range(channels):
        x0=-w/2.+(i+.5)*w/channels
        m.cushion(x0,-.02,.322,.498,w/channels-.036,d*.78,.093,'fabric')
        m.cushion(x0,.27,.425,.86,w/channels-.023,.235,.115,'fabric')
    for side in (-1,1):
        x0=side*(w/2.-.089)
        m.cushion(x0,.0,.345,.651,.156,d-.057,.062,'fabric')
        for dy in (-d*.34,d*.34):
            m.box(x0-.035,x0+.035,dy-.047,dy+.047,0,.179,'post')
    mesh.merge(m,rotate_xy(angle,x,y,z))


def power_strip(mesh,x,y,z,theta=0.0):
    m=MeshBuffer()
    m.box(-.148,.148,-.044,.044,0,.039,'equipment')
    for u in (-.09,0,.09):
        for v in (-.009,.014):
            m.circle(u,v,.039,.045,.009,'joint',8)
    mesh.merge(m,rotate_xy(theta,x,y,z))


def monitor(mesh,x,y,z,theta=0):
    mesh.circle(x,y,z,z+.014,.099,'post',16)
    mesh.tube([(x,y,z+.007),(x,y,z+.172)],.021,'post',10)
    screen(mesh,x,y,z+.155,.465,.265,theta)


def borrowed_outer_openings(face, level_windows, low, high):
    for opening in level_windows:
        n=opening['n']
        if n[0]*face.n[0]+n[1]*face.n[1]<.96:
            continue
        a,b=opening['a'],opening['b']
        va=(a[0]-face.center[0],a[1]-face.center[1])
        vb=(b[0]-face.center[0],b[1]-face.center[1])
        d=va[0]*face.n[0]+va[1]*face.n[1]
        if not -1.94<d<-.16:
            continue
        lo,hi=sorted((va[0]*face.u[0]+va[1]*face.u[1],vb[0]*face.u[0]+vb[1]*face.u[1]))
        lo=max(.23,lo+.038); hi=min(face.length-.23,hi-.038)
        if hi-lo>.64 and b[2]-a[2]>.71 and a[2]>low+.42 and b[2]<high-.19:
            yield Port(lo,hi,a[2],b[2]),d


def room_shell(builder, room, level,z,top, windows):
    x0,y0,x1,y1=room['bounds']
    center=door_xy(room)
    s=door_width(room)
    walls=MeshBuffer(); trims=MeshBuffer(); lining=MeshBuffer()
    for a,b,side in [((x0,y0),(x1,y0),'south'),((x1,y0),(x1,y1),'east'),
                     ((x1,y1),(x0,y1),'north'),((x0,y1),(x0,y0),'west')]:
        f=Face(a,b)
        width=f.length
        apertures=[]
        if side==room['door']:
            mid=math.dist(center,a)
            op=Port(mid-s/2.,mid+s/2.,z,z+2.45 if room['type'].startswith('hall') else z+2.38)
            apertures.append(op)
            physical_door(f,op,trims)
        if room['type']=='hall225' and side=='east':
            p=Port(1.31,2.75,z,z+2.45)
            physical_door(f,p,trims)
            apertures.append(p)
        if side!=room['door'] and room['type'] not in ('hall225','service'):
            for p, depth in borrowed_outer_openings(f,windows,z,top):
                if any(p.left<a.right+.10 and p.right>a.left-.10 for a in apertures):
                    continue
                apertures.append(p)
                for aa in (p.left,p.right-.04):
                    f.band(trims,aa,aa+.04,p.bottom,p.head,depth+.267,.125,'stone_light')
                f.band(trims,p.left,p.right,p.bottom-.041,p.bottom,depth+.269,.177,'stone_light')
                f.band(trims,p.left,p.right,p.head-.006,p.head+.028,depth+.269,.113,'lining')
        apertures.sort(key=lambda a:a.left)
        walls.merge(f.wall(z-.011,top,.12,apertures),lambda x,y,z:(x,y,z))
        segments=[]
        previous=.023
        for p in apertures:
            segments.append((previous,p.left-.023))
            previous=p.right+.023
        segments.append((previous,width-.021))
        for a0,b0 in segments:
            if b0-a0<.047:
                continue
            f.band(lining,a0,b0,z+.013,z+.129,.119,.155,'stone_light')
        if room['type'] in ('room307','room401','room501','hall225','hall624','hall811') and side in ('north','east','west'):
            cuts=max(1,round(width/.61))
            for i in range(cuts):
                a0=i*width/cuts+.021
                b0=(i+1)*width/cuts-.014
                if any(not (b0<u.left or a0>u.right) for u in apertures):
                    continue
                f.band(lining,a0,b0,z+.137,z+.83,.119,.139,'panelling')
    sources=room['sources'] or PROGRAM
    builder.emit('WK-R-'+room['id']+'-walls',room['name']+' · 门洞、隔墙',walls,'partition',sources,room['evidence_state'],level,'obstacle')
    builder.emit('WK-R-'+room['id']+'-doors',room['name']+' · 敞开门、门框',trims,'opening',sources,room['evidence_state'],level,'obstacle')
    builder.emit('WK-R-'+room['id']+'-linings',room['name']+' · 墙裙与墙面分缝',lining,'interior_detail',sources,room['evidence_state'],level)
    ceiling=MeshBuffer()
    cz=top-.06
    ceiling.box(x0+.12,x1-.12,y0+.12,y1-.12,cz,cz+.07,'plaster')
    if room['type']=='hall225':
        ellipse_tray(ceiling,(x0+x1)*.5,y0+2.17,cz-.054,(x1-x0)*.423,1.50)
    elif room['type'] in ('room307','room310','room401','room501','hall624','hall811'):
        rectangular_tray(ceiling,x0+.45,y0+.44,x1-.45,y1-.44,cz-.022)
    count=max(2,round((x1-x0)/2.3));row=max(2,round((y1-y0)/2.2))
    for i in range(count):
        tx=x0+(i+.5)*(x1-x0)/count
        for j in range(row):
            ty=y0+(j+.5)*(y1-y0)/row
            if room['type']=='hall225':
                ceiling.circle(tx,ty,cz-.048,cz+.009,.082,'light',20)
            else:
                ceiling.box(tx-.39,tx+.39,ty-.106,ty+.106,cz-.054,cz+.006,'light')
    for u in (x0+.86,x1-.92):
        ceiling.box(u-.178,u+.178,y1-.53,y1-.25,cz-.047,cz+.003,'equipment')
        for i in range(6):
            ceiling.box(u-.142+i*.049,u-.132+i*.049,y1-.48,y1-.29,cz-.053,cz-.045,'joint')
    builder.emit('WK-R-'+room['id']+'-ceiling',room['name']+' · 内置灯槽、灯具和回风格栅',ceiling,'ceiling',sources,room['evidence_state'],level)
    return cz


def hall225(builder, room, z, ceiling):
    x0,y0,x1,y1=room['bounds'];rid=room['id']; sources=room['sources']
    stage=MeshBuffer();front=MeshBuffer();equip=MeshBuffer()
    stage.box(x0+.56,x1-.535,y0+.26,y0+2.78,z,z+.153,'floor')
    stage.box(x0+.54,x1-.51,y0+2.72,y0+2.82,z+.02,z+.158,'stone_light')
    screen(equip,(x0+x1)*.5,y0+.27,z+1.03,(x1-x0)*.73,1.92,math.pi)
    lectern(equip,x0+1.46,y0+1.27,z+.153,math.pi,.79)
    for u in (x0+.71,x1-.73):
        equip.box(u-.203,u+.203,y0+.20,y0+.63,z+.167,z+1.07,'equipment')
        for k in range(17):
            equip.box(u-.168,u+.168,y0+.185,y0+.201,z+.28+k*.036,z+.287+k*.036,'joint')
    cols=[1.15,1.79,2.43,3.07,4.96,5.60,6.24,6.88,7.52,9.40,10.04,10.68,11.32]
    for i,x in enumerate(((cols[0]+cols[3])/2.,(cols[4]+cols[8])/2.,(cols[9]+cols[-1])/2.)):
        furniture_table(front,x0+x,y0+3.235,z,2.59 if i!=1 else 3.12,.54,modesty=True)
    positions=[(x0+col,y0+3.79+r*.826,0) for r in range(13) for col in cols]
    seats=placed_seats(positions,'theater',z)
    stages=[('stage',stage,'stage','support'),('desk',front,'furniture','obstacle'),('media',equip,'equipment','obstacle'),('seats-169',seats,'seat_block','obstacle')]
    for tag,mesh,role,walk in stages:
        ob=builder.emit('WK-FIX-'+rid+'-'+tag,room['name']+' · '+tag,mesh,role,sources,room['evidence_state'],'L2',walk,rid)
        if role=='seat_block':
            register_seats(builder,ob,positions,z)
    x=door_xy(room)[0]
    builder.path('HALL-225-MAIN-AISLE','L2',[(x,y1-.73,z),(x,y0+3.24,z)],.237)
    return len(positions)


def smaller_hall(builder, room, level,z,ceiling):
    x0,y0,x1,y1=room['bounds'];rid=room['id'];sources=room['sources']
    stage=MeshBuffer();equip=MeshBuffer()
    w=y1-y0
    sx=x1-2.88
    stage.box(sx,x1-.16,y0+.16,y1-.13,z,z+.138,'panelling')
    screen(equip,x1-.17,(y0+y1)*.5,z+1.09,w*.66,1.63,-math.pi/2)
    lectern(equip,sx+.95,y0+.94,z+.138,-math.pi/2,.63)
    for u in (y0+.44,y1-.43):
        equip.box(x1-.49,x1-.17,u-.17,u+.17,z+.143,z+1.00,'equipment')
    px=x0+(x1-x0)*.59
    py=(y0+y1)*.5
    equip.tube([(px,py,ceiling-.015),(px,py,ceiling-.284)],.025,'iron',11)
    equip.box(px-.15,px+.14,py-.23,py+.23,ceiling-.36,ceiling-.25,'equipment')
    equip.tube([(px+.14,py,ceiling-.306),(px+.24,py,ceiling-.306)],.038,'frame',12)
    positions=[(x0+1.55+i*1.04,y0+offset,math.pi/2.) for i in range(14) for offset in (.66,1.29,1.91,2.56)]
    count=len(positions)
    seats=placed_seats(positions,'theater' if room['type']=='hall811' else 'seminar',z)
    for key, m, role, walk in [('stage',stage,'stage','support'),('projector',equip,'equipment','obstacle'),('seats',seats,'seat_block','obstacle')]:
        o=builder.emit('WK-FIX-'+rid+'-'+key,room['name']+' · '+key,m,role,sources,room['evidence_state'],level,walk,rid)
        if role=='seat_block':
            register_seats(builder,o,positions,z)
    x,y=door_xy(room)
    builder.path('HALL-'+rid+'-SIDE-AISLE',level,[(x,y-.76,z),(x,y-1.43,z),(sx-.63,y-1.43,z)],.205)
    return count


def central_conference(builder, room, level, z, ceiling):
    x0,y0,x1,y1=room['bounds'];rid=room['id'];style=room['type']; src=room['sources'] or PROGRAM
    w=x1-x0;d=y1-y0;cx=x0+w*.54;cy=(y0+y1)*.50
    table,equipment,books,soft=MeshBuffer(),MeshBuffer(),MeshBuffer(),MeshBuffer()
    table_width=w*.59 if style not in ('room310','room307') else min(9.66,w*.65)
    if room['door'] in ('east','west'):
        table_width=w*.42
        cx=x0+w*(.40 if room['door']=='east' else .60)
    table_depth=min(1.54,d*.302)
    furniture_table(table,cx,cy,z,table_width,table_depth,roundness=.155,top=.756)
    for x in (cx-table_width*.335,cx,cx+table_width*.335):
        power_strip(equipment,x,cy-.162,z+.757,math.pi/2.)
    for x in (cx-table_width*.18,cx+table_width*.17):
        equipment.box(x-.173,x+.173,cy-.213,cy-.023,z+.756,z+.788,'equipment')
        equipment.box(x-.160,x+.160,cy-.21,cy-.026,z+.788,z+.793,'ivory')
    n=10 if style=='room310' else 9 if style=='room307' else min(8,int(table_width/.72))
    cc=[cx-table_width/2+(i+.5)*table_width/n for i in range(n)]
    seats=[(u,cy+d0*(table_depth/2+.39),0 if d0>0 else math.pi) for d0 in (-1,1) for u in cc]
    if room['door']!='east':
        seats.append((cx+table_width*.5+.39,cy,-math.pi/2.))
    if room['door']!='west':
        seats.append((cx-table_width*.5-.39,cy,math.pi/2.))
    if style=='room307':
        cabinet(books,x0+.38,y1-.49,z,w*.65,.40,2.25,glass=True,books=True)
        cabinet(books,x0+.54,y0+1.46,z,d*.53,.41,2.13,math.pi/2,glass=True,books=True)
        screen(equipment,x1-.24,cy+.51,z+1.16,1.63,.91,-math.pi/2)
        cabinet(books,x1-.52,y1-.42,z,1.29,.32,1.02,math.pi,books=False)
        for k in range(10):
            seats.append((x0+1.14+k*(w-2.42)/10,y1-.78,0))
    elif style=='room310':
        cabinet(books,x1-.56,y1-.22,z,d-.44,.40,2.48,-math.pi/2,books=True)
        cabinet(books,x1-4.31,y1-.49,z,4.02,.40,2.42,books=True)
        cabinet(books,x1-.28,y0+.48,z,3.36,.39,2.42,math.pi,books=True)
        screen(equipment,x1-1.06,cy,z+1.08,1.89,1.06,-math.pi/2)
        rectangular_tray(equipment,x1-5.06,y0+.58,x1-.43,y1-.49,ceiling-.098)
        for k in range(13):
            if k<7:
                px=x0+.91+k*1.14; py=y1-.76; yaw=0
            else:
                px=x0+2.52+(k-7)*1.06; py=y0+.49; yaw=math.pi
            seats.append((px,py,yaw))
    else:
        door=room['door']
        tv_x=x0+.23 if door=='east' else x1-.26
        screen(equipment,tv_x,cy,z+1.12,1.55,.87,math.pi/2. if door=='east' else -math.pi/2.)
        shelf=min(w-.54,2.80)
        if door=='north':
            cabinet(books,x0+.28+shelf,y0+.54,z,shelf,.39,1.36,math.pi,books=True)
        else:
            cabinet(books,x0+.28,y1-.53,z,shelf,.39,1.36,books=True)
        for u in (y0+.77,y1-.74):
            equipment.box(x1-.34,x1-.08,u-.10,u+.10,z+2.22,z+2.47,'equipment')
        if style=='room401':
            for i in range(9):
                x=x0+.33+i*(w-.64)/9
                equipment.box(x,x+.014,y1-.15,y1-.12,z+.84,ceiling-.07,'stone_dark')
    if style in ('room307','room310'):
        for a,b in [(x0+.35,y0+.40),(x1-.34,y1-.34)]:
            equipment.box(a-.116,a+.116,b-.093,b+.093,ceiling-.338,ceiling-.138,'equipment')
            for i in range(9):
                equipment.box(a-.096,a+.096,b-.097,b-.089,ceiling-.308+i*.015,ceiling-.304+i*.015,'joint')
    m=placed_seats(seats,'meeting' if style=='room401' else 'conference',z)
    for key,buf,role in [('table',table,'furniture'),('shelves',books,'furniture'),('av',equipment,'equipment'),('seats',m,'seat_block')]:
        obj=builder.emit('WK-FIX-'+rid+'-'+key,room['name']+' · '+key,buf,role,src,room['evidence_state'],level,'obstacle',rid)
        if role=='seat_block':
            register_seats(builder,obj,seats,z)
    return len(seats)


def classroom(builder,room,level,z,ceiling):
    r=room['id'];x0,y0,x1,y1=room['bounds'];dx=x1-x0;dy=y1-y0
    cols=12 if room['type']=='classroom60' else min(9,max(4,round(dx/.94)))
    rows=5 if room['type']=='classroom60' else min(4,max(2,round((dy-1.35)/1.01)))
    tables,equip=MeshBuffer(),MeshBuffer()
    seats=[]
    north=room['door']=='north'
    into=lambda offset:y1-offset if north else y0+offset
    for i in range(cols):
        x=x0+1.10+i*(dx-2.10)/(cols-1.)
        if room['type']=='classroom60' and i>=cols//2:
            x+=.23
        for j in range(rows):
            y=1.15+j*(dy-2.00)/max(1,rows-1)
            if j==0 and abs(x-door_xy(room)[0])<.72:
                x+=.39
            furniture_table(tables,x,into(y+.27),z,min(.73,(dx-1.98)/cols-.04),.395,roundness=.022,top=.735)
            seats.append((x,into(y-.108),0 if north else math.pi))
    screen(equip,(x0+x1)*.5,into(dy-.18),z+1.03,min(3.77,dx*.58),1.32,math.pi if north else 0)
    lectern(equip,x1-1.08,into(dy-.72),z,math.pi if north else 0,.721)
    x=(x0+x1)*.5;y=y0+dy*.61
    equip.tube([(x,y,ceiling-.016),(x,y,ceiling-.298)],.017,'iron',9)
    equip.box(x-.118,x+.118,y-.179,y+.179,ceiling-.437,ceiling-.296,'equipment')
    src=room['sources'] or PROGRAM
    for tag,buf,role in [('desks',tables,'furniture'),('seats',placed_seats(seats,'seminar',z),'seat_block'),('screen',equip,'equipment')]:
        o=builder.emit('WK-FIX-'+r+'-'+tag,room['name']+' · '+tag,buf,role,src,room['evidence_state'],level,'obstacle',r)
        if role=='seat_block':
            register_seats(builder,o,seats,z)
    return len(seats)


def furnished_workroom(builder, room, level, z, ceiling):
    x0,y0,x1,y1=room['bounds'];rid=room['id'];use=room['type'];dx=x1-x0;dy=y1-y0
    a,b=(x0+x1)*.5,(y0+y1)*.5
    south=room['door']=='south';north=room['door']=='north'
    first=MeshBuffer(); second=MeshBuffer(); seats=[]
    if use in ('reception','room501'):
        w=2.61 if dx>5.2 else 1.95
        east=room['door']=='east'
        if north:
            sofa(first,x1-w*.5-.36,y0+.63,z,w,.785,math.pi)
        else:
            sofa(first,x1-w*.5-.36,y1-.63,z,w,.785)
        xside=x0+.63 if east else x1-.63
        sofa(first,xside,y0+dy*.52,z,2.19 if dy>4.6 else 1.42,.75,math.pi/2. if east else -math.pi/2.)
        u=x0+1.38 if east else x1-min(dx*.49,2.13)
        first.lathe(u,b,z_profiles(z,[(-.003,.26),(.076,.251),(.48,.155),(.51,.54),(.552,.59)]),'panelling',48)
        first.lathe(u,b,z_profiles(z,[(.551,.62),(.593,.625),(.614,.599)]),'stone_light',48)
        for i in range(4):
            second.box(u-.064+i*.071,u-.01+i*.071,b-.13,b+.021,z+.613,z+.637,'ivory')
        bank=min(dx*.36,4.65)
        if north:
            cabinet(second,x0+.24+bank,y0+.53,z,bank,.395,1.39,math.pi,books=True)
        else:
            cabinet(second,x0+.21,y1-.52,z,bank,.395,1.39,books=True)
        if use=='room501':
            community_x=x0+dx*.48
            furniture_table(first,community_x,b+.28,z,2.34,1.04,roundness=.21,top=.739)
            seats.extend([(community_x+u,b+yaw,0 if yaw>0 else math.pi) for u in (-.72,0.,.72) for yaw in (-.64,1.04)])
            for x in (community_x-.57,community_x+.48):
                second.box(x-.23,x+.23,b+.30,b+.58,z+.741,z+.779,'ivory')
                second.box(x-.19,x+.18,b+.287,b+.303,z+.744,z+.772,'panelling')
            cabinet(second,x0+.72,y1-.56,z,2.47,.421,1.028,books=False)
            # Tea counter, loose cups, and freestanding lamp in the staff room.
            for i in range(5):
                u=x0+2.43+i*.123
                second.lathe(u,y1-.43,z_profiles(z,[(1.027,.033),(1.096,.045),(1.111,.042),(1.112,.035)]),'ceramic',20)
            lamp_x=x1-1.04
            lamp_y=y1-1.36
            second.lathe(lamp_x,lamp_y,z_profiles(z,[(0.,.23),(.032,.235),(.063,.193),(.069,.038)]),'post',28)
            second.tube([(lamp_x,lamp_y,z+.031),(lamp_x,lamp_y,z+1.44)],.022,'iron',12)
            second.lathe(lamp_x,lamp_y,z_profiles(z,[(1.305,.25),(1.38,.224),(1.59,.163),(1.63,.159)]),'fabric',32)
            for i in range(7):
                q=x0+.3+i*(dx-.7)/7
                second.box(q,q+.014,y1-.150,y1-.128,z+.73,ceiling-.056,'joint')
            for n in range(4):
                u=x0+1.08+n*1.23
                second.box(u,u+.86,y1-.163,y1-.127,z+1.38,z+1.98,'post')
                second.box(u+.035,u+.825,y1-.172,y1-.161,z+1.418,z+1.945,'ivory')
    elif use in ('archive','reading','resources'):
        length=min(dx-.65,5.77)
        yy=y0+.23 if north else y1-.54
        cabinet(first,x0+.26,yy,z,length,.37,2.06,books=use!='resources')
        if use=='archive' and dx>4.1:
            cabinet(first,x1-.52,y1-.21,z,dy*.63,.37,1.82,-math.pi/2.,books=True)
        offset=min(dx*.35,1.90)
        a0=x0+offset if room['door']=='east' else x1-offset
        furniture_table(second,a0,b,z,min(dx*.48,2.10),.78)
        seats=[(a0-.43,b-.73,math.pi),(a0+.43,b-.73,math.pi)]
        if use=='resources':
            for k in range(4):
                xx=a0-.64+k*.34
                second.box(xx,xx+.235,b-.27,b+.241,z+.753,z+.897,'equipment')
                second.box(xx+.021,xx+.214,b-.273,b-.268,z+.808,z+.86,'joint')
        else:
            for k in range(3):
                xx=a0-.52+k*.41
                second.box(xx,xx+.236,b-.092,b+.135,z+.754,z+.78,'panelling')
    elif use=='service':
        ss=x1-.61
        first.box(ss-.37,ss+.45,b-1.04,b+1.04,z+.82,z+.878,'stone_light')
        for cy in (b-.64,b+.52):
            first.lathe(ss,cy,z_profiles(z,[(.846,.181),(.879,.206),(.913,.184),(.926,.162)]),'ceramic',32)
            first.tube([(ss-.14,cy,z+.887),(ss-.14,cy,z+1.151),(ss+.04,cy,z+1.159)],.018,'iron',10)
            first.box(x1-.139,x1-.115,cy-.35,cy+.35,z+1.11,z+1.82,'glass_light')
        for u in (y0+.55,y1-.52):
            second.box(x0+.18,x0+.59,u-.27,u+.27,z+.00,z+.36,'ceramic')
            second.cushion(x0+.41,u,z+.301,z+.434,.51,.41,.105,'ceramic')
            second.box(x0+.13,x0+.29,u-.24,u+.24,z+.38,z+.768,'ceramic')
    else:
        columns=min(4,max(2,round(dx/3.25))) if use=='analysis' else min(3,max(1,round(dx/3.35)))
        len0=min(1.55,(dx-1.36)/columns-.16)
        strip=y0+.80 if north else y1-.83
        front=1 if north else -1
        for j in range(columns):
            x=x0+1.01+(j+.5)*(dx-1.35)/columns
            furniture_table(first,x,strip,z,len0,.68,modesty=True)
            monitor(second,x-.21,strip-front*.065,z+.753,0 if north else math.pi)
            second.box(x-.115,x+.115,strip+front*.19-.057,strip+front*.19+.057,z+.752,z+.778,'equipment')
            second.box(x+.24,x+.43,strip-.17,strip+.185,z+.061,z+.524,'equipment')
            seats.append((x,strip+front*.662,0 if south else math.pi))
        cabinet(second,x1-.49,y0+.28,z,dy*.33,.39,1.84,math.pi/2,books=True)
        if use=='analysis':
            furniture_table(first,a,b-.12 if north else b+.26,z,min(dx*.47,3.15),.82)
            seats.extend([(a-.74,b-.89,math.pi),(a+.74,b-.89,math.pi)])
    src=room['sources'] or PROGRAM
    for k,buf in [('primary',first),('equipment',second)]:
        if buf.faces:
            builder.emit('WK-FIX-'+rid+'-'+k,room['name']+' · '+k,buf,'furniture',src,room['evidence_state'],level,'obstacle',rid)
    if seats:
        builder.emit('WK-FIX-'+rid+'-seats',room['name']+' · 可编辑椅脚和靠背',placed_seats(seats,'seminar',z),'seat_block',src,room['evidence_state'],level,'obstacle',rid)
    return len(seats)


def z_profiles(z, values):
    return [(z+v,r) for v,r in values]


def rooms_and_paths(builder, data, windows):
    seat_metadata={}
    for k,level in enumerate(data['slabs']):
        row=data['slabs'][level]
        z=row['elevation_m']; prior= list(data['slabs'])
        upper=data['slabs'][prior[k+1]]['elevation_m'] if k+1<len(prior) else data['roofs_design_z_m']['A8_plate_z_m']
        for room in data['rooms'][level]:
            rid=room['id']
            builder.room(rid,level,room['name'],room['type'],room['bounds'],room['evidence_state'])
            top=min(upper-.23,z+3.28 if room['type'].startswith('hall') else z+2.98)
            ceil=room_shell(builder,room,level,z,top,windows[level])
            style=room['type']
            if style=='hall225':
                count=hall225(builder,room,z,ceil)
            elif style in ('hall624','hall811'):
                count=smaller_hall(builder,room,level,z,ceil)
            elif style in ('room307','room310','room401','discussion','seminar','study'):
                count=central_conference(builder,room,level,z,ceil)
            elif style in ('classroom','classroom60'):
                count=classroom(builder,room,level,z,ceil)
            else:
                count=furnished_workroom(builder,room,level,z,ceil)
            if rid in ('223','225','307','310','624','811'):
                seat_metadata[rid]={'mesh_seats':count,'capacity_status':'published_2026' if rid in ('223','225','307','310') else 'reasonable_display_seating'}
            x,y=door_xy(room);dist=.796 if room['type'].startswith('hall') else .62
            dx,dy={'south':(0,dist),'north':(0,-dist),'east':(-dist,0),'west':(dist,0)}[room['door']]
            p=[(x0,y0,z) for x0,y0 in room['entrance_route']]
            p.append((x+dx,y+dy,z))
            builder.path('WALK-'+rid,level,p,.155)
    return seat_metadata
