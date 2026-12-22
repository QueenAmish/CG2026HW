"""258-specific teaching furniture, lecture seat rows, language booths and displays."""
import json
import math
from mesh_258 import MeshBuffer

from data_258 import ALUMNI, AUDITORIA, DESIGN, DOC, HALL, HISTORY, VOICE


def box(mesh,x,y,z,w,d,h,material):
    mesh.box(x-w/2,x+w/2,y-d/2,y+d/2,z,z+h,material)


def table(mesh,x,y,z,w,d,h=.77,finish="ivory"):
    box(mesh,x,y,z+h-.055,w,d,.055,finish)
    for i in (-1,1):
        for j in (-1,1):
            box(mesh,x+i*(w/2-.086),y+j*(d/2-.071),z,.047,.048,h-.047,"iron")
        box(mesh,x,y+i*(d/2-.071),z+h-.132,w-.16,.041,.078,"equipment")


def chair(mesh,x,y,z,front=1):
    box(mesh,x,y,z+.436,.424,.405,.043,"fabric")
    for i in (-1,1):
        for j in (-1,1):
            box(mesh,x+i*.161,y+j*.158,z,.029,.032,.444,"iron")
        box(mesh,x+i*.162,y-front*.173,z+.425,.023,.030,.376,"iron")
    box(mesh,x,y-front*.185,z+.651,.421,.046,.161,"fabric_shadow")


def screen(mesh,x,y,z,width=.46):
    box(mesh,x,y,z,width*.48,.181,.024,"frame")
    box(mesh,x,y+.029,z+.024,.052,.049,.149,"iron")
    box(mesh,x,y+.021,z+.152,width,.048,.285,"frame")
    box(mesh,x,y-.01,z+.168,width-.031,.015,.252,"glass_mid")
    box(mesh,x,y-.242,z+.004,.354,.116,.015,"frame")
    box(mesh,x+.246,y-.252,z+.004,.072,.054,.017,"iron")


def lateral_storage(mesh,x,y,z,w=1.22,front=1,archive=False):
    d=.36 if archive else .49
    height=1.95
    box(mesh,x,y,z,w-.08,d-.05,.079,"frame")
    for sign in (-1,1):
        box(mesh,x+sign*(w/2-.03),y,z+.074,.060,d,height-.074,"panelling")
    box(mesh,x,y-front*(d/2-.015),z+.073,w-.096,.035,height-.081,"panelling")
    for i in range(5):
        level=z+.10+i*.449
        box(mesh,x,y,level,w-.095,d-.034,.045,"ivory")
        if archive and i<4:
            for j in range(max(4,int(w/.063)-3)):
                w0=w-.19
                loc=x-w0/2+.033+j*.061
                box(mesh,loc,y+front*.021,level+.045,.043,.173,.18+.029*((j+i*2)%4),
                    "panelling" if i%2 else "stone_light")
    if not archive:
        for k in (-1,1):
            sy=y+front*d/2
            box(mesh,x+k*w*.24,sy,z+.114,w*.48-.019,.028,1.78,"ivory")
            box(mesh,x+k*.075,sy+front*.022,z+.884,.028,.028,.126,"frame")


def teacher_board(mesh,a,b,y,z,front):
    x=(a+b)/2.
    width=min(3.84,b-a-.58)
    if width<.40:
        return
    box(mesh,x,y,z+1.10,width,.075,1.31,"frame")
    box(mesh,x,y+front*.046,z+1.155,width-.114,.016,1.203,"ivory")
    box(mesh,x,y+front*.083,z+1.091,width,.112,.046,"stone")
    box(mesh,x,y+1.01*front,z+2.91,.251,.427,.147,"equipment")


def source_layout(kind):
    return {
        "class35":(5,7,35),"class60":(6,10,60),"class50":(5,10,50),
        "language":(4,8,32),"class32":(4,8,32)
    }[kind]


def reflect_from_north(mesh,y0,y1):
    mesh.vertices=[(x,y0+y1-y,z) for x,y,z in mesh.vertices]
    mesh.faces=[tuple(reversed(f)) for f in mesh.faces]


def row_facilities(builder,key,kind,rect,z,level,near):
    x0,x1,y0,y1=rect
    rows,cols,count=source_layout(kind)
    length=x1-x0
    cx=(x0+x1)/2.
    for j in range(rows):
        mesh=MeshBuffer()
        stations=[]
        y=y0+2.45+j*min(1.19,(y1-y0-4.30)/max(1,rows-1))
        for i in range(cols):
            aisle=.405 if i<cols/2 else .860
            x=x0+.45+i*(length-2.35)/max(1,cols-1)+aisle
            w=min(.535 if cols>7 else .590,max(.398,(length-2.35)/(cols-1)-.057))
            table(mesh,x,y,z,w,.555,.765,"ivory")
            chair(mesh,x,y+.452,z,front=-1)
            positions_y=y0+y1-(y+.452) if near=="N" else y+.452
            stations.append((x,positions_y,z+.479))
            if kind=="language":
                box(mesh,x,y+.004,z+.754,w-.047,.046,.455,"panelling")
                screen(mesh,x,y,z+.765,.332)
                mesh.tube([(x+.218,y+.084,z+.955),(x+.205,y+.075,z+1.123),
                           (x+.155,y+.079,z+1.154),(x+.112,y+.086,z+1.108),
                           (x+.112,y+.086,z+1.023)],.014,"iron",n=10)
                box(mesh,x+.224,y+.085,z+.926,.052,.075,.078,"frame")
        if near=="N":
            reflect_from_north(mesh,y0,y1)
        item=builder.emit(f"{key}-desk-row-{j+1}",f"{count} seat plan, physical row {j+1}",
                          mesh,"furniture",(VOICE,DESIGN) if kind=="language" else (AUDITORIA,DESIGN),
                          "inferred",level,"obstacle",key)
        item["physical_seats"]=cols
        item["seat_centers_json"]=json.dumps(stations)
    front=MeshBuffer()
    teacher_board(front,x0,x1,y0+.23,z,1)
    table(front,cx,y0+1.12,z,min(1.70,length*.62),.72,.86)
    if near=="N":
        reflect_from_north(front,y0,y1)
    builder.emit(key+"-lectern-and-board",key+" stand, board and ceiling projector",front,"equipment",
                 (DESIGN,),"inferred",level,"obstacle",key)


def side_inventory(builder,key,kind,rect,z,level,near=None):
    x0,x1,y0,y1=rect
    cx,cy=(x0+x1)/2,(y0+y1)/2
    span,dep=x1-x0,y1-y0
    end_y=y0+.52 if near=="S" else y1-.52
    far=1 if near=="S" else -1
    m=MeshBuffer()
    if kind in {"office","meeting"}:
        w=min(3.65,span*.64) if kind=="meeting" else min(1.58,span*.57)
        table(m,cx,cy,z,w,1.05 if kind=="meeting" else .72,.79)
        if kind=="meeting":
            for i in range(4):
                x=cx+((i-1.5)*.23*w)
                chair(m,x,cy-.76,z,front=1)
                chair(m,x,cy+.76,z,front=-1)
        else:
            screen(m,cx,cy,.79+z)
            chair(m,cx,cy-.68,z,front=1)
            chair(m,cx+.35,cy+.72,z,front=-1)
        lateral_storage(m,cx,end_y,z,min(span-.58,2.10),front=far)
    elif kind in {"library","lounge","reading"}:
        for y in (y0+(1.42 if near=="N" else .82),cy+.98):
            lateral_storage(m,cx,y,z,min(span*.77,3.72),front=-1,archive=True)
        table(m,cx,cy-.42,z,min(2.3,span-.65),.83)
        for i in (-1,1):
            chair(m,cx+i*.54,cy-.991,z,1)
        if kind=="lounge":
            box(m,cx,cy+1.62,z+.11,min(span*.75,3.02),.655,.373,"fabric")
            box(m,cx,cy+1.89,z+.408,min(span*.75,3.02),.146,.384,"fabric_shadow")
    elif kind=="alumni":
        seat_centers=[]
        for j in range(3):
            y=y0+2.35+j*(dep-4.20)/3.
            for i in range(2):
                x=x0+span*(.26+.48*i)
                table(m,x,y,z,span*.298,1.07,.78,"ivory")
                for sign in (-1,1):
                    for slot in (-1,0,1):
                        px=x+slot*min(.70,span*.077)
                        py=y+sign*.766
                        chair(m,px,py,z,-sign)
                        seat_centers.append((px,py,z+.479))
        teacher_board(m,x0,x1,y0+.26,z,1)
        lateral_storage(m,x0+.98,cy,z,1.31,archive=True)
        extra=MeshBuffer()
        for a in (y0+.45,y0+4.01,y0+8.40):
            for j in range(15):
                q=a+j*.086
                box(extra,x0+.277+(j%2)*.031,q,z+.308,.076,.090,2.936,"fabric_shadow")
        for j in range(48):
            q=y0+.079+j*(dep-.158)/47.
            box(extra,cx,q,z+3.658,span-.48,.083,.092,"panelling")
        for sign in (-1,1):
            box(extra,cx+sign*span*.267,cy,z+3.622,.091,dep-.88,.034,"light")
        builder.emit(key+"-green-curtains-and-slat-ceiling","Window curtains and suspended timber slats",
            extra,"facade_trim",(ALUMNI,), "photo_estimated",level,None)
    elif kind=="history":
        room_history(builder,key,rect,z,level)
        return
    elif kind=="wash":
        for j in range(2):
            y=cy+(j-.5)*min(1.35,dep*.31)
            for i in (-1,1):
                x=cx+.61*i
                m.lathe(x,y,[(z,.135),(z+.105,.141),(z+.34,.199),
                             (z+.406,.194),(z+.438,.169)],"ceramic",20)
                box(m,x,y+.231,z+.374,.352,.171,.228,"ceramic")
            box(m,cx,y,z+.026,.048,.80,1.76,"lining")
        box(m,cx,y0+.94,z,1.44,.542,.779,"panelling")
        box(m,cx,y0+.94,z+.766,1.49,.57,.043,"stone_light")
        for x in (cx-.412,cx+.414):
            m.lathe(x,y0+.94,[(z+.797,.194),(z+.824,.197),(z+.853,.174)],"ceramic",24,top=False)
            m.tube([(x,y0+.745,z+.808),(x,y0+.745,z+1.037),(x,y0+.842,z+1.038)],.020,"iron",n=8)
    elif kind in {"stores","services"}:
        lateral_storage(m,cx,cy,z,min(span*.62,2.21),archive=kind=="stores")
        lateral_storage(m,cx,end_y,z,min(span*.66,2.35),front=far)
        if kind=="services":
            box(m,cx,cy+1.03,z,.64,.63,1.51,"equipment")
            for i in range(9):
                box(m,cx,cy+.71,z+.902+i*.048,.392,.016,.012,"frame")
    elif kind=="multi":
        for j in range(4):
            for i in range(7):
                x=x0+1.16+i*(span-2.32)/6
                y=y0+2.19+j*(dep-4.0)/4
                chair(m,x,y,z,-1)
        teacher_board(m,x0,x1,y0+.27,z,1)
        table(m,cx,y0+1.18,z,min(2.83,.53*span),.73,.79)
        if near=="N":
            reflect_from_north(m,y0,y1)
    if m.faces:
        ev=(ALUMNI,DESIGN) if kind=="alumni" else (DESIGN,)
        ob=builder.emit(key+"-fixtures",key+" functional furnishings",m,"furniture",ev,
                        "inferred",level,"obstacle",key)
        if kind=="alumni":
            ob["physical_seats"]=36
            ob["seat_centers_json"]=json.dumps(seat_centers)


def exhibition_case(x,y,z,l,w,style):
    m=MeshBuffer()
    box(m,x,y,z+.017,l-.055,w-.08,.072,"frame")
    box(m,x,y,z+.082,l,w,.778,"equipment")
    box(m,x,y,z+.855,l+.029,w+.028,.061,"stone")
    for i in (-1,1):
        for j in (-1,1):
            box(m,x+i*(l/2-.041),y+j*(w/2-.038),z+.905,.026,.027,.317,"frame")
        box(m,x+i*(l/2-.022),y,z+.907,.013,w-.055,.31,"glass_light")
        box(m,x,y+i*(w/2-.024),z+.906,l-.041,.013,.31,"glass_light")
    box(m,x,y,z+1.218,l+.025,w+.023,.024,"glass_light")
    for k in range(3):
        sx=x+(k-1)*l*.263
        box(m,sx,y+.009,z+.914,.262,.202,.058,"ivory")
        for j in range(4):
            box(m,sx,y-.043+.046*j,z+.972,.201,.012,.008,"stone")
    return m


def room_history(builder,key,rect,z,level):
    x0,x1,y0,y1=rect
    span=x1-x0
    dep=y1-y0
    # The 2026 inauguration report lists fifteen actual display cabinets.
    for j in range(3):
        for i in range(5):
            x=x0+1.56+(i+.5)*(span-3.02)/5
            y=y0+1.70+(j+.5)*(dep-3.4)/3
            item=exhibition_case(x,y,z,min(1.91,(span-4.)/5),1.04,i%2)
            ob=builder.emit(f"{key}-showcase-{j*5+i+1:02d}","Lifted document tray, enclosure and archive base",
                         item,"exhibit",(HISTORY,),"photo_estimated",level,"obstacle",key)
            ob["case_number"]=j*5+i+1
    wall=MeshBuffer()
    for j in range(32):
        q=j%16
        if j<16:
            partition=(span-3.55)/16.
            x=x0+.61+(q+.5)*partition+(2.34 if q>=8 else 0.)
            y=y0+.208
        else:
            partition=(span-1.10)/16.
            x=x0+.55+(q+.5)*partition
            y=y1-.208
        box(wall,x,y,z+1.35,partition-.11,.057,1.31,"ivory")
        for k in range(5):
            box(wall,x,y+.038*(1 if j<16 else -1),z+1.48+.08*k,
                partition-.31,.023,.014,"stone")
    builder.emit(key+"-archive-panels","32 distinct solid exhibition panels",
                 wall,"exhibit",(HISTORY,),"inferred",level,"obstacle",key)
    ceiling=MeshBuffer()
    for j in range(math.ceil(dep/.155)):
        y=y0+j*.155
        box(ceiling,(x0+x1)/2,y,z+3.149,span-.42,.079,.096,"panelling")
    for x in (x0+3.14,x1-3.14):
        ceiling.tube([(x,y0+.37,z+3.11),(x,y1-.40,z+3.11)],.033,"frame",n=10)
        for y in (y0+1.36,(y1+y0)/2,y1-1.20):
            ceiling.tube([(x,y,z+3.12),(x+.079,y+.11,z+2.87)],.031,"light",n=11)
    builder.emit(key+"-wood-slat-and-spotlights","Slat ceiling and display track lights",
                 ceiling,"light_fixture",(HISTORY,),"photo_estimated",level)


def auditorium(builder,key,rect,z,level,total,rows,style):
    x0,x1,y0,y1=rect
    length,width=x1-x0,y1-y0
    seats_per_row=18 if total==268 else 12
    z0s=[z+.108*j for j in range(rows)]
    finish=MeshBuffer()
    zstage=z+.435
    finish.box(x1-3.0,x1-.31,y0+.71,y1-.70,z,zstage,"panelling")
    finish.box(x1-3.06,x1-.26,y0+.69,y1-.655,zstage-.032,zstage,"lining")
    # Real platform treads in one clear end aisle.
    for i in range(3):
        finish.box(x1-3.92+i*.291,x1-3.591+i*.291,y0+.76,y0+1.64,z,z+(i+1)*.145,"stone")
    ymid=(y0+y1)/2.
    box(finish,x1-.62,ymid,z+.185,.151,width-.67,2.995,"panelling")
    box(finish,x1-.713,ymid,z+1.09,.061,6.81,2.19,"frame")
    box(finish,x1-.749,ymid,z+1.133,.017,6.67,2.07,"ivory")
    box(finish,x1-1.91,y0+2.21,zstage,.65,1.14,1.01,"panelling")
    box(finish,x1-1.91,y0+2.21,zstage+1.003,.771,1.261,.069,"ivory")
    for i in (-1,1):
        box(finish,x1-.784,ymid+i*4.49,z+2.43,.398,.29,.501,"frame")
    for j in range(34):
        y=y0+.43+j*(width-.86)/33
        if abs(y-ymid)>3.50:
            box(finish,x1-.716,y,z+.41,.046,.033,2.61,"lining")
    lights=MeshBuffer()
    ceil_z=z+(3.85 if style=="101" else 3.086)
    if style=="101":
        # The actual hall has a line of broad recessed ceiling trays, not exposed joists.
        slots=((-.41,-.075),(.075,.41))
        for lo,hi in slots:
            aa,bb=ymid+width*lo,ymid+width*hi
            for j in range(4):
                a=x0+.72+j*(length-1.30)/4.
                b=x0+.72+(j+1)*(length-1.30)/4.
                lights.box(a+.20,b-.23,aa,bb,ceil_z+.037,ceil_z+.093,"plaster")
                for edge in (aa,bb):
                    lights.box(a+.12,b-.137,edge-.08,edge+.082,
                               ceil_z-.041,ceil_z+.062,"ivory")
                    lights.box(a+.24,b-.237,edge-.022,edge+.036,
                               ceil_z-.050,ceil_z-.034,"light")
                for edge in (a+.118,b-.135):
                    lights.box(edge-.065,edge+.11,aa,bb,ceil_z-.047,ceil_z+.063,"ivory")
        for j in range(4):
            x=x0+.66+j*(length-1.28)/4.
            box(lights,x,ymid,ceil_z-.193,.38,width-.72,.183,"lining")
        for i in (-1,0,1):
            y=ymid+i*width*.452
            box(lights,(x0+x1)/2.,y,ceil_z-.192,length-1.21,.56,.235,"lining")
            for j in range(14):
                x=x0+.94+j*(length-1.89)/13.
                lights.circle(x,y,ceil_z-.193,ceil_z-.177,.064,"light",21)
            for j in (0,1,2,3):
                x=x0+1.57+j*(length-3.4)/3.
                box(lights,x,y,ceil_z-.195,.58,.171,.026,"frame")
                for k in range(9):
                    box(lights,x-.237+k*.059,y,ceil_z-.205,.012,.141,.011,"iron")
    else:
        for j in range(8):
            x=x0+1.63+j*(length-3.12)/7.
            box(lights,x,ymid,ceil_z+.051,.146,width-.55,.142,"lining")
            for i in (-1,1):
                box(lights,x,ymid+i*(width*.270),ceil_z,.848,1.568,.05,"light")
                d=width*.407*i
                lights.circle(x,ymid+d,ceil_z+.046,ceil_z+.088,.083,"light",17)
    builder.emit(key+"-coffer-and-luminaires","Stepped hall ceiling pans, coffer lines and lights",
                 lights,"light_fixture",(HALL,AUDITORIA),"photo_estimated",level)
    clad=MeshBuffer()
    for i in (-1,1):
        side=ymid+i*(width/2-.177)
        if i>0:
            for k in range(21):
                x=x0+.69+k*(length-1.40)/20.
                box(clad,x,side,z+.32,.69,.086,min(3.03,ceil_z-z-.48),"panelling")
    builder.emit(key+"-acoustic-wall","Inner hall window shade and separated acoustic boards",
                 clad,"wall_detail",(HALL,AUDITORIA),"photo_estimated",level,"obstacle")
    builder.emit(key+"-stage","Actual stage, steps, screen, sound and lectern",finish,
                 "equipment",(HALL,AUDITORIA) if style=="101" else (AUDITORIA,DESIGN),
                 "photo_estimated" if style=="101" else "inferred",level,"obstacle",key)
    slope=MeshBuffer()
    start=x1-4.83
    p=(length-6.08)/rows
    lanes=[(5,8,5),(4,4,4)][seats_per_row==12]
    actual_count=0
    for j in range(rows):
        x=start-j*p
        hi=z0s[j]
        if j:
            slope.box(x-p*.98,x+.025,y0+.06,y1-.06,z-.221,hi,"stone_light")
        left=total-actual_count
        actual=min(seats_per_row,left)
        if actual<=0:
            continue
        m=MeshBuffer()
        stations=[]
        for i in range(actual):
            # Seat grouping follows the visible clear side and intermediate aisles.
            a=.72+(width-3.4)*(i+.5)/seats_per_row
            if i>=lanes[0]:
                a+=.79
            if i>=lanes[0]+lanes[1]:
                a+=.83
            y=y0+a
            stations.append([x-p*.48,y,hi+.498])
            box(m,x-p*.47,y,hi+.443,.39,.447,.055,"fabric")
            for sx in (-1,1):
                base=y+sx*.19
                box(m,x-p*.56,base,hi,.051,.042,.624,"frame")
                box(m,x-p*.67,base,hi+.613,.255,.05,.037,"stone_light")
            box(m,x-p*.658,y,hi+.641,.064,.432,.312,"lining")
            if style!="101":
                box(m,x-p*.142,y,hi+.733,.26,.459,.046,"ivory")
                box(m,x-p*.022,y,hi+.529,.061,.456,.221,"lining")
        if style=="101":
            b=0
            for count in lanes:
                bank=stations[b:b+count]
                b+=count
                if not bank:
                    continue
                first,last=bank[0][1]-.238,bank[-1][1]+.238
                middle=(first+last)*.5
                span=last-first
                box(m,x-p*.142,middle,hi+.729,.31,span,.045,"ivory")
                box(m,x-p*.021,middle,hi+.558,.053,span-.023,.177,"lining")
                box(m,x-p*.277,middle,hi+.740,.022,span,.019,"stone_light")
                supports=[first+.105,last-.105]
                supports.extend(row[1] for row in bank[2:-1:3])
                for y in supports:
                    box(m,x-p*.062,y,hi,.076,.048,.676,"frame")
                    box(m,x-p*.072,y,hi,.134,.070,.025,"frame")
        item=builder.emit(f"{key}-seat-row-{j+1:02d}",f"Tiered row {j+1} with {actual} physical places",m,
                          "furniture",(AUDITORIA,HALL) if style=="101" else (AUDITORIA,DESIGN),
                          "photo_estimated" if style=="101" else "inferred",level,"obstacle",key)
        item["physical_seats"]=actual
        item["seat_centers_json"]=json.dumps(stations)
        actual_count+=actual
    builder.emit(key+"-tiered-floor","Full physical tiered floor with open side aisles",slope,
                 "floor",(AUDITORIA,HALL) if style=="101" else (AUDITORIA,DESIGN),"photo_estimated",
                 level,"support")
    if actual_count!=total:
        raise ValueError((key,total,actual_count))


def furnish(builder,key,kind,rect,z,level,near):
    if kind in {"class35","class60","class50","language","class32"}:
        row_facilities(builder,key,kind,rect,z,level,near)
    elif kind in {"hall101","hall315"}:
        large=kind=="hall101"
        auditorium(builder,key,rect,z,level,268 if large else 138,15 if large else 12,
                   "101" if large else "315")
    else:
        side_inventory(builder,key,kind,rect,z,level,near)
