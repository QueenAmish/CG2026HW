"""Furniture and teaching equipment for each modeled functional room."""

import math

from building_data import ceiling_underside
from model_geom import ROOM_DESIGN, Shape


def beveled_rect(x,y,w,d,corner):
    a,b=w/2,d/2
    return [(x+i,y+j) for i,j in (
        (-a+corner,-b),(a-corner,-b),(a,-b+corner),(a,b-corner),
        (a-corner,b),(-a+corner,b),(-a,b-corner),(-a,-b+corner),
    )]


def chair(swivel=False):
    s=Shape()
    s.prism(beveled_rect(0,.025,.456,.424,.056),.438,.482,"seat")
    if swivel:
        s.rod((0,0,.11),(0,0,.444),.046,"metal",12)
        for i in range(5):
            a=2*math.pi*i/5
            x,y=.246*math.cos(a),.246*math.sin(a)
            s.rod((0,0,.112),(x,y,.068),.022,"metal",8)
            s.rod((x-.024,y,.04),(x+.024,y,.04),.038,"dark",10)
    else:
        for x in (-.171,.171):
            for y in (-.139,.177):
                s.rod((x*1.14,y*1.11,0.0),(x,y,.450),.020,"metal",8)
            s.rod((x,-.143,.241),(x,.182,.241),.012,"metal",8)
    for x in (-.168,.168):
        s.rod((x,-.139,.446),(x,-.193,.847),.020,"metal",9)
    s.prism(beveled_rect(0,-.183,.416,.069,.025),.673,.860,"seat")
    return s


def desk(w,d,h=.747,solid_front=False):
    s=Shape()
    s.prism(beveled_rect(0,0,w,d,.036),h-.035,h,"desk")
    for x in (-(w-.13)/2,(w-.13)/2):
        for y in (-(d-.105)/2,(d-.105)/2):
            s.box(x-.024,x+.024,y-.024,y+.024,0.0,h-.035,"metal")
        s.box(x-.021,x+.021,-d/2+.048,d/2-.048,h-.102,h-.064,"metal")
    if solid_front:
        s.box(-w/2+.09,w/2-.09,d/2-.077,d/2-.053,h-.38,h-.049,"seat")
    else:
        s.box(-w/2+.075,w/2-.075,d/2-.098,d/2-.066,h-.14,h-.071,"metal")
    return s


def monitor(z=.76):
    s=Shape()
    s.prism(beveled_rect(0,0,.245,.19,.025),z,z+.024,"metal")
    s.box(-.035,.035,.024,.078,z+.012,z+.19,"metal")
    s.prism(beveled_rect(0,.052,.451,.056,.016),z+.128,z+.412,"dark")
    s.box(-.205,.205,.018,.025,z+.15,z+.39,"glass")
    s.prism(beveled_rect(0,-.187,.391,.133,.013),z+.004,z+.021,"frame")
    for j in range(5):
        s.box(-.17,.17,-.233+j*.019,-.223+j*.019,z+.021,z+.024,"metal")
    s.prism(beveled_rect(.277,-.155,.064,.101,.020),z+.004,z+.029,"frame")
    return s


def board(w, base=.96):
    s=Shape()
    s.box(-w/2,w/2,-.06,.018,base,base+1.20,"frame")
    s.box(-w/2+.05,w/2-.05,-.073,-.061,base+.056,base+1.144,"board")
    s.box(-w/2-.022,w/2+.022,-.144,.037,base-.047,base-.014,"trim")
    s.box(-.42,-.204,-.124,-.076,base-.014,base+.018,"ceramic")
    s.rod((.15,-.109,base-.006),(.24,-.109,base-.006),.008,"trim",8)
    return s


def screen(w):
    s=Shape()
    s.box(-w/2,w/2,-.044,.016,1.04,2.62,"frame")
    s.box(-w/2+.035,w/2-.035,-.054,-.042,1.079,2.58,"ceramic")
    s.rod((-w/2-.08,-.023,2.63),(w/2+.08,-.023,2.63),.043,"trim",12)
    return s


def cabinet(w,d,h):
    s=Shape().box(-w/2,w/2,-d/2,d/2,.062,h-.032,"seat")
    s.box(-w/2-.018,w/2+.018,-d/2-.017,d/2+.015,h-.031,h,"desk")
    s.box(-w/2+.024,w/2-.024,-d/2+.041,d/2-.044,0,.061,"metal")
    for x in (-w/4,w/4):
        s.box(x-w/4+.007,x+w/4-.007,-d/2-.015,-d/2-.001,.084,h-.042,"desk")
        s.rod((x-.085,-d/2-.042,h*.72),(x+.085,-d/2-.042,h*.72),.013,"frame",8)
    return s


def shelves(w, d=.39, h=1.96, style="books"):
    s=Shape()
    for x in (-w/2,w/2-.023):
        s.box(x,x+.023,-d/2,d/2,.033,h,"metal" if style!="books" else "desk")
    s.box(-w/2+.023,w/2-.023,d/2-.02,d/2,.065,h-.018,"seat")
    s.box(-w/2+.023,w/2-.023,-d/2+.042,d/2-.038,0,.078,"metal")
    for row in range(5):
        z=.08+row*(h-.09)/4
        s.box(-w/2+.023,w/2-.023,-d/2,d/2,z,z+.022,"metal" if style!="books" else "desk")
        if row==4:
            continue
        if style=="books":
            xv=-w/2+.068
            for i in range(30):
                b=.048+.019*((i+row*7)%5)
                if xv+b>w/2-.049:
                    break
                tall=.17+.019*((i*11+row)%8)
                front=-d/2+.025+.011*(i%4)
                s.box(xv,xv+b,front,d/2-.036,z+.022,z+.022+tall,
                      ("seat","trim","floor","desk")[(i+row)%4])
                xv+=b+.014
        else:
            for k in (-.26,.26):
                c=k*w
                box_w=w*.32
                s.box(c-box_w/2,c+box_w/2,-d/2+.03,d/2-.035,z+.022,z+.235,"seat")
                s.box(c-box_w/2-.012,c+box_w/2+.012,-d/2+.019,d/2-.028,z+.223,z+.244,"trim")
                s.box(c-.056,c+.056,-d/2+.027,-d/2+.033,z+.13,z+.166,"frame")
    return s


def add_room(m,col,k,room,key,role,shape,walk=True):
    identifier=f"336-{room['id']}-{key}"
    m.add(identifier,role,shape,col,sources=ROOM_DESIGN,level=k,room=room["id"],
          walk="obstacle" if walk else None,group="fixture",name=f"{room['id']} · {key.replace('-',' ').title()}")
    room["fixture_ids"].append(identifier)

def ceiling_strip(shape,x,y,z,w=1.42,d=.142):
    """Linear light with a backplate keyed to the saved ceiling underside."""
    shape.box(x-w/2,x+w/2,y-d/2,y+d/2,z-.094,z-.018,"metal")
    shape.prism(beveled_rect(x,y,w-.072,d-.016,.017),z-.122,z-.094,"ceramic")
    for sx in (-1,1):
        px=x+sx*w*.33
        shape.box(px-.074,px+.074,y-d/2-.012,y+d/2+.012,z-.028,z+.003,"frame")


def teaching_room(m,p,col,k,z,room,computers=False):
    x0,x1,y0,y1=room["bounds_local_m"]
    xc,yc=(x0+x1)/2,(y0+y1)/2
    seats,desks,tech=Shape(),Shape(),Shape()
    seat=chair(swivel=computers)
    if computers:
        bench=desk(1.35,.69,solid_front=True)
        ys=[yc-2.76,yc-.99,yc+.99,yc+2.76]
    else:
        bench=desk(1.33,.48,solid_front=True)
        ys=[yc-2.78,yc-1.26,yc+1.26,yc+2.78]
    first,finish=x0+2.85,x1-1.55
    nx=max(2,1+int((finish-first)/1.50))
    columns=[first+(finish-first)*j/(nx-1) for j in range(nx)]
    reversed_layout=abs(x0-p.iw)<1.e-5
    door_a,door_b=room["door_local_interval_m"]
    places=0
    for x in columns:
        placed_x=x0+x1-x if reversed_layout else x
        left,right=((placed_x-.96,placed_x+.34) if reversed_layout else
                    (placed_x-.34,placed_x+.96))
        for y in ys:
            near_door=y+.68>y1-1.46 if room["side"]=="south" else y-.68<y0+1.46
            if near_door and left<door_b+.13 and right>door_a-.13:
                continue
            desks.append(bench,(x,y,z),math.pi/2)
            places+=2
            for shift in (-.32,.32):
                seats.append(seat,(x+.62,y+shift,z),math.pi/2)
                if computers:
                    tech.append(monitor(.748),(x,y+shift,z),math.pi/2)
    top=shelves(.98,h=1.52) if computers else cabinet(.98,.37,1.15)
    service=Shape().append(top,(x0+.55,y1-.68,z),math.pi/2)
    lecturer=Shape().append(desk(1.26,.63,.79,True),(x0+1.20,yc+.86,z),-math.pi/2)
    lecturer.append(chair(),(x0+.62,yc+.86,z),-math.pi/2)
    boards=Shape().append(board(3.05),(x0+.085,yc,z),math.pi/2)
    screen_w=1.46 if computers else 1.62
    boards.append(screen(screen_w),(x0+.115,yc-2.56,z),math.pi/2)
    proj=Shape().box(x0+2.6,x0+2.93,yc-2.60,yc-2.38,z+2.733,z+2.87,"trim")
    proj.rod((x0+2.76,yc-2.48,z+2.866),(x0+2.76,yc-2.48,ceiling_underside(k)+.003),.036,"metal")
    proj.rod((x0+2.565,yc-2.49,z+2.805),(x0+2.60,yc-2.49,z+2.805),.044,"frame",12)
    if reversed_layout:
        for shape in (desks,seats,tech,service,lecturer,boards,proj):
            shape.vertices=[(x0+x1-x,y,vz) for x,y,vz in shape.vertices]
            shape.faces=[tuple(reversed(face)) for face in shape.faces]
    add_room(m,col,k,room,"student-tables","furniture",desks)
    add_room(m,col,k,room,"student-chairs","furniture",seats)
    add_room(m,col,k,room,"teaching-station","furniture",lecturer)
    add_room(m,col,k,room,"course-cabinet","furniture",service)
    add_room(m,col,k,room,"boards-and-screen","equipment",boards)
    add_room(m,col,k,room,"ceiling-projector","equipment",proj,False)
    lights=Shape()
    for x in (x0+(x1-x0)*.29,xc,x0+(x1-x0)*.71):
        for y in (yc-1.74,yc+1.74):
            ceiling_strip(lights,x,y,ceiling_underside(k))
    add_room(m,col,k,room,"ceiling-strip-lights","equipment",lights,False)
    if computers:
        add_room(m,col,k,room,"computers-and-keyboards","equipment",tech)
    room["designed_places"]=places


def meeting_room(m,col,k,z,room):
    x0,x1,y0,y1=room["bounds_local_m"]
    xc,yc=(x0+x1)/2,(y0+y1)/2
    length=min(6.82,x1-x0-3.20)
    table=Shape().prism(beveled_rect(xc,yc,length,1.47,.29),z+.724,z+.777,"desk")
    table.prism(beveled_rect(xc,yc,length-.07,1.40,.27),z+.698,z+.723,"seat")
    for x in (xc-length*.28,xc+length*.28):
        table.box(x-.14,x+.14,yc-.625,yc+.625,z+.028,z+.701,"metal")
        table.box(x-.28,x+.28,yc-.61,yc+.61,z,z+.067,"dark")
    table.box(xc-.38,xc+.38,yc-.19,yc+.19,z+.78,z+.795,"frame")
    chairs,acc=Shape(),Shape()
    side_places=max(3,int(length/.79))
    seat=chair()
    for i in range(side_places):
        x=xc-length/2+.38+(length-.76)*i/(side_places-1)
        chairs.append(seat,(x,yc-1.06,z))
        chairs.append(seat,(x,yc+1.06,z),math.pi)
        if i%2==0:
            acc.box(x-.065,x+.067,yc-.61,yc-.49,z+.777,z+.814,"metal")
            acc.box(x-.054,x+.054,yc+.49,yc+.62,z+.777,z+.807,"trim")
    chairs.append(seat,(xc-length/2-.46,yc,z),-math.pi/2)
    chairs.append(seat,(xc+length/2+.46,yc,z),math.pi/2)
    b=Shape().append(screen(2.76),(x0+.095,yc-.55,z),math.pi/2)
    b.append(board(1.36),(x0+.085,yc+1.95,z),math.pi/2)
    b.box(x0+2.00,x0+2.30,yc-.52,yc-.26,z+2.75,z+2.88,"trim")
    b.rod((x0+2.15,yc-.39,z+2.88),(x0+2.15,yc-.39,ceiling_underside(k)+.003),.025,"metal")
    cred=Shape().append(cabinet(1.73,.50,.96),(x1-.43,yc+1.63,z),-math.pi/2)
    add_room(m,col,k,room,"conference-table","furniture",table)
    add_room(m,col,k,room,"ring-of-conference-chairs","furniture",chairs)
    add_room(m,col,k,room,"audiovisual-and-board","equipment",b)
    add_room(m,col,k,room,"table-terminals","equipment",acc)
    add_room(m,col,k,room,"side-storage","furniture",cred)
    lights=Shape()
    for x in (xc-length*.28,xc+length*.28):
        ceiling_strip(lights,x,yc,ceiling_underside(k),1.66,.155)
    add_room(m,col,k,room,"ceiling-strip-lights","equipment",lights,False)
    room["designed_places"]=2*side_places+2


def office_room(m,col,k,z,room):
    x0,x1,y0,y1=room["bounds_local_m"]
    yc=(y0+y1)/2
    desks,seats,tech,storage=Shape(),Shape(),Shape(),Shape()
    work=desk(1.39,.70,solid_front=True)
    ctrls=monitor(.748)
    for x,y,a in [(x0+1.55,yc-1.67,0),(x0+1.62,yc+1.53,math.pi),
                  (x1-1.7,yc-.79,math.pi/2)]:
        desks.append(work,(x,y,z),a)
        seats.append(chair(True),(x+.60*math.sin(a),y-.60*math.cos(a),z),a)
        seats.append(chair(),(x-.80*math.sin(a),y+.80*math.cos(a),z),a+math.pi)
        tech.append(ctrls,(x,y,z),a)
    storage.append(cabinet(1.78,.46,1.32),(x1-.32,yc+1.71,z),-math.pi/2)
    storage.append(cabinet(1.41,.38,1.91),(x0+.28,yc+2.08,z),math.pi/2)
    add_room(m,col,k,room,"office-workstations","furniture",desks)
    add_room(m,col,k,room,"office-and-visitor-chairs","furniture",seats)
    add_room(m,col,k,room,"office-computers","equipment",tech)
    add_room(m,col,k,room,"office-cabinets","furniture",storage)


def study_room(m,col,k,z,room,books=False):
    x0,x1,y0,y1=room["bounds_local_m"]
    xc,yc=(x0+x1)/2,(y0+y1)/2
    tables,seats,storage=Shape(),Shape(),Shape()
    ys=[yc-1.65,yc+1.48]
    xs=[xc-1.70,xc+1.63] if not books else [xc+.90,xc+2.62]
    for x in xs:
        for y in ys:
            tables.append(desk(1.54,.84,solid_front=False),(x,y,z),math.pi/2 if books else 0)
            for shift in (-.375,.375):
                if books:
                    seats.append(chair(),(x+.675,y+shift,z),math.pi/2)
                    seats.append(chair(),(x-.675,y+shift,z),-math.pi/2)
                else:
                    seats.append(chair(),(x+shift,y-.675,z))
                    seats.append(chair(),(x+shift,y+.675,z),math.pi)
    if books:
        for y in (yc-2.41,yc-.87,yc+.76,yc+2.30):
            storage.append(shelves(1.74,h=2.02),(x0+1.32,y,z))
    else:
        storage.append(shelves(1.50,h=1.78),(x0+.32,yc+1.6,z),math.pi/2)
        storage.append(cabinet(1.47,.37,1.12),(x1-.31,yc+.48,z),-math.pi/2)
    add_room(m,col,k,room,"reading-and-study-tables","furniture",tables)
    add_room(m,col,k,room,"reading-chairs","furniture",seats)
    add_room(m,col,k,room,"book-stacks" if books else "resource-storage","furniture",storage)


def storage_room(m,col,k,z,room):
    x0,x1,y0,y1=room["bounds_local_m"]
    xc,yc=(x0+x1)/2,(y0+y1)/2
    cabinets, cart=Shape(),Shape()
    for x,y,a in [(x0+.36,yc-1.65,math.pi/2),(x0+.36,yc+.76,math.pi/2),
                  (x1-.36,yc-.82,-math.pi/2),(x1-.36,yc+1.57,-math.pi/2)]:
        cabinets.append(shelves(1.75,.42,1.94,"cases"),(x,y,z),a)
    cart.box(xc-.42,xc+.42,yc-.26,yc+.26,z+.24,z+.31,"metal")
    cart.box(xc-.42,xc+.42,yc-.26,yc+.26,z+.71,z+.78,"metal")
    for x in (xc-.35,xc+.35):
        for y in (yc-.21,yc+.21):
            cart.rod((x,y,z+.092),(x,y,z+.733),.024,"metal")
            cart.rod((x-.044,y,z+.058),(x+.044,y,z+.058),.053,"dark")
    add_room(m,col,k,room,"equipment-shelving-and-cases","furniture",cabinets)
    add_room(m,col,k,room,"equipment-cart","equipment",cart)


def ceramic_toilet():
    s=Shape()
    s.ring_profile(0,-.04,[(.065,0),(.13,0),(.145,.15),(.214,.32),
                               (.214,.396),(.183,.412),(.151,.389),(.112,.292),(.062,.289)],
                   "ceramic",24,1.24)
    s.prism(beveled_rect(0,.227,.373,.203,.045),.295,.724,"ceramic")
    s.rod((-.126,.148,.64),(-.126,.092,.64),.018,"metal")
    return s


def washroom(m,col,k,z,room):
    x0,x1,y0,y1=room["bounds_local_m"]
    partitions, toilets, basins, fit = Shape(),Shape(),Shape(),Shape()
    unit, start = 1.21,x0+.66
    head = y1-1.90
    for i in range(4):
        x=start+i*unit
        partitions.box(x-.026,x+.026,head,y1-.12,z+.09,z+1.915,"seat")
        for yy in (head+.05,y1-.16):
            partitions.box(x-.03,x+.03,yy-.02,yy+.02,z,z+1.92,"frame")
        if i<3:
            partitions.box(x+.06,x+.099,head,head+.817,z+.10,z+1.86,"desk")
            toilets.append(ceramic_toilet(),(x+unit/2,y1-.59,z))
            fit.rod((x+.23,y1-.82,z+.715),(x+.39,y1-.82,z+.715),.019,"metal")
    for y in ((y0+y1)/2+.14,(y0+y1)/2+1.2):
        x=x1-.43
        basins.ring_profile(x,y,[(.063,z+.69),(.172,z+.725),(.25,z+.851),(.24,z+.891),
                                      (.198,z+.884),(.155,z+.79),(.07,z+.758)],
                            "ceramic",24,1.12)
        basins.rod((x+.19,y,z+.849),(x+.19,y,z+.991),.021,"metal",12)
        basins.rod((x+.19,y,z+.991),(x+.071,y,z+.991),.016,"metal",12)
        basins.rod((x,y,z+.18),(x,y,z+.695),.037,"metal",12)
        fit.box(x1-.117,x1-.086,y-.32,y+.32,z+1.16,z+1.85,"frame")
        fit.box(x1-.123,x1-.115,y-.285,y+.285,z+1.201,z+1.819,"glass")
    if x1-x0>6:
        fit.box(x1-.48,x1-.15,y0+.53,y0+.90,z,z+.54,"metal")
    add_room(m,col,k,room,"washroom-cubicles","furniture",partitions)
    add_room(m,col,k,room,"ceramic-sanitary-fixtures","equipment",toilets)
    add_room(m,col,k,room,"washbasins-and-fittings","equipment",basins)
    add_room(m,col,k,room,"mirrors-and-washroom-fittings","equipment",fit)


def lobby(m,col,k,z,room):
    x0,x1,y0,y1=room["bounds_local_m"]
    xc,yc=(x0+x1)/2,(y0+y1)/2
    s=Shape()
    for x in (x0+.62,x1-.62):
        s.box(x-.245,x+.245,yc-1.08,yc+1.08,z+.431,z+.486,"desk")
        for y in (yc-.9,yc+.9):
            s.box(x-.22,x+.22,y-.07,y+.07,z,z+.432,"metal")
        if x<xc:
            for y in (yc-.89,yc+.89):
                s.rod((x-.192,y,z+.465),(x-.205,y,z+.808),.024,"metal")
            s.box(x-.25,x-.18,yc-1.08,yc+1.08,z+.59,z+.865,"desk")
        else:
            for y in (yc-.89,yc+.89):
                s.rod((x+.192,y,z+.465),(x+.205,y,z+.808),.024,"metal")
            s.box(x+.18,x+.25,yc-1.08,yc+1.08,z+.59,z+.865,"desk")
    notice=Shape().append(board(1.84),(x1-.095,yc+1.61,z),-math.pi/2)
    notice.append(cabinet(1.22,.35,.92),(x0+.38,yc+1.94,z),math.pi/2)
    add_room(m,col,k,room,"waiting-benches","furniture",s)
    add_room(m,col,k,room,"teaching-noticeboard","equipment",notice)


def furnish(m,p,col,k,z,room):
    kind=room["use"]
    if kind in {"classroom","lab"}:
        teaching_room(m,p,col,k,z,room,computers=kind=="lab")
    elif kind=="meeting":
        meeting_room(m,col,k,z,room)
    elif kind=="office":
        office_room(m,col,k,z,room)
    elif kind in {"study","library"}:
        study_room(m,col,k,z,room,books=kind=="library")
    elif kind=="storage":
        storage_room(m,col,k,z,room)
    elif kind=="washroom":
        washroom(m,col,k,z,room)
    elif kind=="lobby":
        lobby(m,col,k,z,room)
    else:
        raise ValueError(f"No physical furniture set for {kind}")

