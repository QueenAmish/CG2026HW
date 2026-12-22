from math import pi, cos, sin

from geometry_415 import Mesh, level_slab


def wall_y(b, u, sign):
    p=b.plan["candidate_wall_uv_m"]
    hits=[]
    for a,c in zip(p,p[1:]+p[:1]):
        if a[0] != c[0] and min(a[0],c[0]) - 1e-7 <= u <= max(a[0],c[0]) + 1e-7:
            hits.append(a[1]+(c[1]-a[1])*(u-a[0])/(c[0]-a[0]))
    return (max(hits) if sign>0 else min(hits)) if hits else sign*9.5


def inner_wall(u0,u1,v0,v1,z,top,openings,along_u):
    unit=Mesh()
    if along_u:
        def tf(s,h,d):
            return s,(v0+v1)/2+d,h
        a,b = u0,u1
        thickness=v1-v0
    else:
        def tf(s,h,d):
            return (u0+u1)/2+d,s,h
        a,b=v0,v1
        thickness=u1-u0
    current=a
    for center,width,height in sorted(openings):
        lo,hi=center-width/2,center+width/2
        unit.block_in_plane(current,lo,-thickness/2,thickness/2,z,top,tf)
        unit.block_in_plane(lo,hi,-thickness/2,thickness/2,z+height,top,tf)
        current=hi
    unit.block_in_plane(current,b,-thickness/2,thickness/2,z,top,tf)
    return unit


def inner_door(obj,x,y,z,direction,width=.99,height=2.16):
    ford=y+direction*.012
    border=.052
    for dx in [-width/2,width/2]:
        obj.box(x+dx-border,x+dx+border,y-.13,y+.13,z,z+height+.05)
    obj.box(x-width/2-.03,x+width/2+.03,y-.12,y+.12,z+height-.048,z+height+.048)
    hinge=x-width/2+.052
    panel=[ford,ford+.82*direction]
    obj.box(hinge-.026,hinge+.024,min(panel),max(panel),z+.03,z+height-.075)
    obj.between((hinge-.045,ford+.74*direction,z+1.03),(hinge+.10,ford+.74*direction,z+1.03),.021,8)


def rounded_rect(width,depth,radius,y=0):
    result=[]
    for (xc,yc), angle in [
        ((width/2-radius,depth/2-radius+y),0),
        ((-width/2+radius,depth/2-radius+y),pi/2),
        ((-width/2+radius,-depth/2+radius+y),pi),
        ((width/2-radius,-depth/2+radius+y),3*pi/2),
    ]:
        for i in range(4):
            t=angle+i*pi/6
            result.append((xc+radius*cos(t),yc+radius*sin(t)))
    return result


def chair(mesh,x,y,z,angle=0,seat=.47,wide=.50,back=.52,fixed=False):
    m=Mesh()
    m.prism(rounded_rect(wide,.424,.056),.443,.49+seat*.024)
    rings=[
        (.49,wide*.78,.058,.180),
        (.60,wide*.98,.087,.187),
        (.49+back*.81,wide*.96,.094,.207),
        (.49+back,wide*.82,.072,.227),
    ]
    vs=[(a,b,ht) for ht,w,d,y0 in rings for a,b in rounded_rect(w,d,.029,y0)]
    n=len(vs)//len(rings)
    faces=[tuple(reversed(range(n))),tuple(range(len(vs)-n,len(vs)))]
    for j in range(len(rings)-1):
        for i in range(n):
            q=(i+1)%n
            faces.append((j*n+i,j*n+q,(j+1)*n+q,(j+1)*n+i))
    m.geometry(vs,faces)
    for r in (-1,1):
        if fixed:
            xx=r*wide*.435
            m.box(xx-.042,xx+.042,-.170,.204,.003,.044)
            m.between((xx,.120,.036),(xx,.135,.515),.026,10)
            m.between((xx,.135,.469),(xx,.223,.656),.024,10)
            m.between((xx,.146,.035),(xx,-.033,.450),.021,9)
            m.box(xx-.030,xx+.030,-.137,.223,.639,.694)
            for yy in (-.125,.168):
                m.ellipse(xx,yy,.044,.022,.022,.014,12)
        else:
            for t in (-1,1):
                m.between((r*wide*.36,t*.154,.455),(r*wide*.43,t*.185,.009),.024,9)
    m.transform(lambda a,b,c:(x+a*cos(angle)-b*sin(angle),y+a*sin(angle)+b*cos(angle),z+c))
    mesh.geometry(m.vertices,m.faces)


def desk(mesh,x,y,z,length,depth,h=.75):
    mesh.box(x-length/2,x+length/2,y-depth/2,y+depth/2,z+h-.052,z+h)
    for k in (-1,1):
        for j in (-1,1):
            xx=x+k*(length/2-.10)
            yy=y+j*(depth/2-.072)
            mesh.box(xx-.028,xx+.028,yy-.026,yy+.026,z+.013,z+h-.025)
    mesh.box(x-length/2+.07,x+length/2-.07,y+depth/2-.08,y+depth/2-.050,z+h-.2,z+h-.045)


def casework(m,x,y,z,length,depth,h,shelves=False):
    for s in [-1,1]:
        edge=x+s*(length/2-.031)
        m.box(edge-.031,edge+.031,y-depth/2,y+depth/2,z+.047,z+h)
    m.box(x-length/2,x+length/2,y-depth/2,y+depth/2,z+.039,z+.102)
    m.box(x-length/2,x+length/2,y-depth/2,y+depth/2,z+h-.047,z+h)
    if shelves:
        m.box(x-length/2,x+length/2,y+depth/2-.045,y+depth/2,z+.06,z+h-.03)
        for i in range(1,5):
            ht=z+.07+(h-.10)*i/5
            m.box(x-length/2,x+length/2,y-depth/2,y+depth/2,ht,ht+.037)
    else:
        for i in range(max(1,round(length/.54))):
            n=max(1,round(length/.54))
            a=x-length/2+(i+.02)*length/n
            c=x-length/2+(i+.96)*length/n
            m.box(a,c,y-depth/2-.035,y-depth/2+.006,z+.345,z+h-.045)
            for dz in [.48,max(.73,h*.76)]:
                m.between((c-.22,y-depth/2-.06,z+dz),(c-.07,y-depth/2-.06,z+dz),.012,7)


def screen(m,x,y,z,length,high=1.05):
    m.box(x-length/2,x+length/2,y-.033,y+.033,z,z+high)
    m.between((x-length/2,y,z+high+.04),(x+length/2,y,z+high+.04),.052,10)
    m.between((x-length/2,y,z-.004),(x+length/2,y,z-.004),.028,8)


def row_furnishings(b,level,rid,use,x0,x1,vnear,vfar,z,source):
    sign=1 if vfar>vnear else -1
    cx=(x0+x1)/2
    mid=(vnear+vfar)/2
    depth=abs(vfar-vnear)
    length=x1-x0
    f=Mesh()
    eq=Mesh()
    ceiling=Mesh()
    wait=use in ("waiting","reception")
    office=use in ("office","shared_office","counter_office","staff_room","av_preparation")
    if office:
        for x in (x0+1.09,x1-1.08) if length>5 or use=="shared_office" else (cx+.75,):
            y=vfar-sign*.95
            desk(f,x,y,z,1.39,.69)
            chair(f,x,y-sign*.63,z,pi if sign>0 else 0)
            eq.box(x-.19,x+.17,y-.125,y+.05,z+.746,z+.79)
            eq.box(x-.24,x+.22,y-.018,y+.02,z+.801,z+1.105)
            eq.box(x-.08,x+.075,y+.045,y+.072,z+.776,z+.85)
        if use in ("counter_office","staff_room","reception"):
            desk(f,cx-sign*1.22,mid,z,min(1.75,length*.31),.65)
            chair(f,cx-sign*1.22,mid+sign*.60,z,0)
        if length>5.7 and depth>4.75:
            casework(f,cx,vfar-sign*.36,z,min(length*.4,2.75),.49,1.54)
    elif use in ("meeting","small_meeting","seminar"):
        d=min(1.16,max(.68,depth*.27))
        length_table=min(5.0,max(1.82,length-2.59))
        desk(f,cx,mid,z,length_table,d)
        seats=max(2,min(6,int(length_table/.75)))
        for index in range(seats):
            xx=cx-length_table/2+(index+.5)*length_table/seats
            chair(f,xx,mid-d*.5-.38,z,pi)
            chair(f,xx,mid+d*.5+.38,z,0)
        if length>5.5:
            chair(f,cx+length_table/2+.42,mid,z,-pi/2)
            chair(f,cx-length_table/2-.42,mid,z,pi/2)
        if rid=="L4-417":
            panel=Mesh()
            screen(panel,0.0,0.0,z+1.26,min(3.17,depth*.59),1.37)
            panel.transform(lambda a,d,h:(x0+.15+d,mid+a,h))
            eq.geometry(panel.vertices,panel.faces)
        else:
            screen(eq,cx,vfar-sign*.07,z+1.28,min(2.98,length*.49),1.47)
        if rid=="L4-417":
            step=min((x1-x0-.8)/6,.67)
            for i in range(5):
                chair(f,x0+.65+step*i,vfar-sign*.40,z,pi if sign<0 else 0)
            xx=x1-.55
            eq.box(xx-.37,xx+.34,vfar-sign*.46-.16,vfar-sign*.46+.16,z+.025,z+1.94)
            for i in range(6):
                yy=vfar-sign*.464-.177
                eq.box(xx-.24,xx+.235,yy,yy+.021,z+1.45+.052*i,z+1.472+.052*i)
    elif use in ("archive","reading","equipment_store","furniture_store","small_gallery"):
        shown=1.18 if use=="small_gallery" else 1.88
        height=shown if depth>3.3 else min(shown,1.42)
        for x in (x0+(x1-x0)*.23,x1-(x1-x0)*.22):
            ln=min(2.05,max(.76,length*.30))
            casework(f,x,vfar-sign*.34,z,ln,.49,height,shelves=True)
            for i in range(11):
                xx=x-ln*.42+i*ln*.078
                low=z+.095+((height-.1)/5)*(i%4)
                eq.box(xx,xx+(.044+.014*(i%3)),vfar-sign*.38-.081,
                       vfar-sign*.38+.068,low,low+.15+.045*(i%3))
        if use in ("reading","small_gallery") and depth>3.65:
            if use=="reading":
                desk(f,cx,mid,z,min(2.5,length*.53),.77)
                chair(f,cx-.64,mid-.78,z,pi)
                chair(f,cx+.64,mid+.78,z,0)
            else:
                f.box(cx-.90,cx+.90,mid-.32,mid+.32,z+.03,z+.82)
                eq.box(cx-.87,cx+.87,mid-.29,mid+.29,z+.82,z+1.025)
    elif use=="washroom":
        for index in range(max(2,min(4,int(length/1.02)))):
            xx=x0+.69+index*1.11
            yy=vfar-sign*.74
            f.ellipse(xx,yy,z,.23,.32,.39,18)
            f.ellipse(xx,yy+sign*.085,z+.384,.224,.275,.063,18)
            f.box(xx-.195,xx+.195,yy+sign*.22-.07,yy+sign*.22+.07,z+.37,z+.77)
            if xx+.44 < x1-.14:
                yy0,yy1=sorted((vfar-sign*1.41,vfar))
                eq.box(xx+.48,xx+.53,yy0,yy1,z+.11,z+1.94)
        vv=vnear+sign*.60
        f.box(x1-.89,x1-.17,vv-.28,vv+.28,z+.77,z+.84)
        f.ellipse(x1-.52,vv,z+.84,.22,.24,.092,26)
        f.between((x1-.52,vv+sign*.15,z+.918),(x1-.52,vv+sign*.15,z+1.06),.025,10)
        eq.box(x1-.07,x1-.043,vv-.31,vv+.31,z+1.06,z+1.54)
    elif use=="pantry":
        xx=x1-min(1.2,length*.23)
        casework(f,xx,vfar-sign*.39,z,min(2.13,length*.38),.64,.88)
        f.ellipse(xx,vfar-sign*.36,z+.88,.31,.23,.07,20)
        eq.between((xx+.09,vfar-sign*.26,z+.95),(xx+.09,vfar-sign*.26,z+1.20),.027,10)
        eq.box(x0+.20,x0+.755,vfar-sign*.42-.29,vfar-sign*.42+.29,z+.02,z+1.63)
        if length>7.0:
            desk(f,cx,mid,z,1.48,.69)
            chair(f,cx,mid-sign*.62,z,pi)
    else:
        if wait:
            for i in range(max(2,min(6,int(length/.71)-2))):
                xx=x0+.48+(i+.31)*.64
                chair(f,xx,vfar-sign*.63,z,0 if sign>0 else pi)
            if use=="reception":
                desk(f,cx+.43,mid,z,min(1.65,length*.36),.56)
            eq.box(x1-.66,x1-.25,vfar-sign*.18-.12,vfar-sign*.18+.12,z+.02,z+1.04)
        else:
            casework(f,cx,vfar-sign*.35,z,min(2.0,length*.62),.55,1.67)
    for xx in [x0+length*.29,x0+length*.71]:
        zz=b.plan["levels"][int(level[1])-1]["floor_z_m"]+2.79
        ceiling.box(xx-.35,xx+.35,mid-.20,mid+.20,zz-.043,zz+.03)
    if rid=="L4-417":
        ceiling.box(x0+.03,x1-.03,vnear+.081,vfar+.055,z+2.815,z+2.91)
        for xx in [x0+.43+i*.61 for i in range(int((x1-x0-.5)/.61))]:
            ceiling.box(xx-.012,xx+.012,vnear+.081,vfar+.05,z+2.801,z+2.821)
        for yy in [vnear+.39+i*.61 for i in range(int((vfar-vnear-.3)/.61))]:
            ceiling.box(x0+.03,x1-.03,yy-.011,yy+.011,z+2.801,z+2.819)
    ids=[]
    for suffix,mesh,mat,role,walk,tag in [
        ("FURNITURE",f,"Wood","furniture","obstacle","furniture"),
        ("EQUIPMENT",eq,"Hardware","equipment","obstacle","furniture"),
        ("LIGHTS",ceiling,"Ceiling","lighting",None,"room_ceiling"),
    ]:
        if mesh.faces:
            cid=f"{rid}.{suffix}"
            if role!="lighting":
                ids.append(cid)
            b.solid(cid,mesh,mat,level,role,source,room=rid,walk=walk,tag=tag,
                    state="photo_estimated" if rid=="L4-417" and role!="lighting" else "inferred")
    return ids


def lecture_hall(b,z):
    data=b.plan["lecture_proposal"]
    rid="L1-124"
    rec=("S415-HALL-USE","S415-HALL-VIS","S415-HALL-STAGE")
    x0,x1,y0,y1=data["extent_uv_m"]
    seats,desks,stage,rake,lattice,boards,tech,lamp= [Mesh() for _ in range(8)]
    stage.box(x0+.23,10.47,y0+.36,y1-.74,z,z+.166)
    stage.box(10.45,10.77,y0+.67,y0+1.91,z,z+.085)
    for i in range(data["rows"]):
        a=11.10+i*data["row_tread_m"]
        c=a+data["row_tread_m"]
        zz=z+(i+1)*data["row_rise_m"]
        rake.box(a,c,y0+.05,y1-.017,z,zz)
        for y_first in (-5.81,-1.62):
            for j in range(6):
                chair(seats,a+.484,y_first+.515*j,zz,-pi/2,wide=.466,back=.56,fixed=True)
        if i==0:
            for yl,yh in [(-6.10,-2.61),(-1.78,1.45)]:
                desks.box(a+.016,a+.086,yl,yh,zz+.220,zz+.734)
                desks.box(a+.001,a+.253,yl,yh,zz+.703,zz+.75)
                for k in range(5):
                    pk=yl+(k+.4)*(yh-yl)/5
                    desks.box(a+.013,a+.078,pk-.025,pk+.025,zz+.004,zz+.49)
    tail=11.10+12*data["row_tread_m"]
    rake.box(tail,23.03,y0+.05,y1-.015,z,z+1.32)
    for i in range(8):
        low=23.03+i*.279
        high=low+.279
        rake.box(low,high,.68,y1-.012,z,z+(8-i)*.165)
    for v in (-6.57,2.53):
        for i in range(11):
            a=11.08+i*.998
            zz=z+.13+i*.12
            lattice.between((a,v,zz),(a,v,zz+.89),.023,8)
        lattice.between((11.08,v,z+1.02),(22.06,v,z+2.34),.035,10)
    lectern=Mesh()
    lectern.frustum(9.34,1.14,z+.17,z+1.26,.44,.35,.466,.388)
    lectern.box(8.86,9.82,.72,1.54,z+1.243,z+1.31)
    lectern.between((9.49,1.34,z+1.30),(9.59,1.14,z+1.51),.025,9)
    boards.box(7.04,7.106,y0+1.20,y1-1.17,z+1.02,z+3.21)
    boards.between((7.08,y0+1.11,z+3.23),(7.08,y1-1.09,z+3.23),.064,11)
    for j in range(90):
        y=y0+.15+(y1-y0-.31)*(j+.5)/90
        lattice.box(x0+.188,x0+.248,y-.024,y+.024,z+.23,z+2.71)
    for x in [7.4+i*.084 for i in range(216)]:
        for y in (y0+.071,y1-.092):
            if y>0 and (9.31<x<10.75 or 25.00<x<26.34):
                continue
            lattice.box(x-.019,x+.019,y-.022,y+.022,z+.22,z+1.78)
    lamp.box(x0+.21,x1-.087,y0+.052,y1-.03,z+3.678,z+3.781)
    for y in [y0+.30+i*.427 for i in range(22)]:
        lamp.box(x0+.31,23.2,y-.046,y+.046,z+3.58,z+3.673)
    for y in (-3.56,1.43):
        for x in (9.49,14.75,19.84):
            tech.box(x-.66,x+.66,y-.085,y+.085,z+3.46,z+3.53)
    tech.box(16.08,16.45,-2.56,-2.27,z+3.09,z+3.26)
    tech.between((16.265,-2.415,z+3.23),(16.265,-2.415,z+3.58),.024,8)
    for y in (y0+.26,y1-.26):
        tech.box(8.72,9.06,y-.125,y+.125,z+2.56,z+2.96)
    ids=[]
    for suffix,v,m,r,walk,t in [
        ("STAGE",stage,"Floor","stage","support","furniture"),
        ("TIERED_TREADS",rake,"Floor","stair","support","furniture"),
        ("FIXED_SEATING",seats,"Fabric","furniture","obstacle","furniture"),
        ("FIRST_ROW_WRITING",desks,"Wood","furniture","obstacle","furniture"),
        ("LECTERN",lectern,"Hardware","equipment","obstacle","furniture"),
        ("AV_SCREEN",boards,"Screen","equipment",None,"furniture"),
        ("ABSORPTION_AND_RAILS",lattice,"Wood","furniture","obstacle","furniture"),
        ("CEILING_FINS",lamp,"Ceiling","lighting",None,"hall_ceiling"),
        ("AV_LAMPS_PROJECTION",tech,"Hardware","equipment",None,"hall_ceiling"),
    ]:
        cid=rid+"."+suffix
        b.solid(cid,v,m,"L1",r,rec,room=rid,tag=t,walk=walk,state="photo_estimated")
        ids.append(cid)
    b.stats["lecture_capacity_model"] = data["rows"] * sum(data["seats_per_row"])
    b.stats["lecture_capacity_state"] = "inferred"
    return ids


def stair_waist(unit,x0,x1,y0,y1,h0,h1):
    y0+=.016
    y1-=.016
    verts=[(x0,y0,h0-.176),(x1,y0,h1-.176),(x1,y1,h1-.176),(x0,y1,h0-.176),
           (x0,y0,h0),(x1,y0,h1),(x1,y1,h1),(x0,y1,h0)]
    unit.geometry(verts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])


def staircases(b,z_list):
    src=("S415-STAIR","S415-HZ","S415-BUILDING-USES")
    b.stair_points={}
    for side,base,reflect in [("west",0,1),("east",94.64,-1)]:
        def map_point(x,y,z):
            return base+reflect*x,y,z
        for idx,(low,high) in enumerate(zip(z_list,z_list[1:])):
            z_step=(high-low)/24
            level=f"L{idx+1}"
            next_l=f"L{idx+2}"
            unit,rails=Mesh(),Mesh()

            floor_start=5.69
            lower_count=14 if side=="east" and idx==0 else 12
            upper_count=24-lower_count
            lower_pitch=3.42/lower_count
            upper_pitch=3.42/upper_count
            aisle_half=.49 if side=="east" and idx==0 else .135
            inner_rail=aisle_half+.095
            last=floor_start-3.42
            points=[(6.305,-1.32,low),(floor_start+.13,-1.32,low)]
            for i in range(lower_count):
                stop=floor_start-i*lower_pitch
                go=stop-lower_pitch
                z=low+(i+1)*z_step
                unit.box(go,stop,-2.73,-aisle_half,z-.224,z)
                points.append(((stop+go)/2,-1.32,z))
                if i%3==0:
                    rails.between(((stop+go)/2,-2.62,z),((stop+go)/2,-2.62,z+.95),.03,9)
                    rails.between(((stop+go)/2,-inner_rail,z),((stop+go)/2,-inner_rail,z+.95),.03,9)
            mid=low+lower_count*z_step
            stair_waist(unit,last,floor_start,-2.73,-aisle_half,mid-.113,low-.035)
            unit.box(.56,last,-2.75,2.75,mid-.24,mid)
            unit.box(.422,.61,-2.759,2.759,mid-.296,mid-.024)
            points.extend([(last-.40,-1.32,mid),(last-.40,1.30,mid)])
            for i in range(upper_count):
                go=last+i*upper_pitch
                stop=go+upper_pitch
                z=mid+(i+1)*z_step
                unit.box(go,stop,aisle_half,2.73,z-.224,z)
                points.append(((stop+go)/2,1.30,z))
                if i%3==0:
                    rails.between(((stop+go)/2,2.62,z),((stop+go)/2,2.62,z+.95),.03,9)
                    rails.between(((stop+go)/2,inner_rail,z),((stop+go)/2,inner_rail,z+.95),.03,9)
            stair_waist(unit,last,floor_start,aisle_half,2.73,mid-.046,high-.125)
            points.extend([(6.28,1.3,high),(6.30,0,high)])
            for y in (-2.62,-inner_rail):
                rails.between((floor_start-.035,y,low+z_step+.95),(last-.06,y,mid+.95),.036,11)
            for y in (2.62,inner_rail):
                rails.between((last+.035,y,mid+z_step+.95),(floor_start-.056,y,high+.95),.036,11)
            rails.between((.68,-2.63,mid+.95),(.68,2.63,mid+.95),.034,11)
            for y in (-2.62,-1.2,1.2,2.62):
                rails.between((.68,y,mid),(.68,y,mid+.95),.034,9)
            for part,name,material,role,w,tag in [
                (unit,"STAIR_SOLID","Stone","stair","support","stair"),
                (rails,"HANDRAILS","Sash","guard","obstacle","stair"),
            ]:
                b.solid(f"{side.upper()}.{level}_{next_l}.{name}",part.transform(map_point),material,level,
                        role,src,walk=w,tag=tag)
            b.stair_points[side,idx]=[map_point(*p) for p in points]
        for idx,z in enumerate(z_list):
            group=f"L{idx+1}"
            top=z_list[idx+1]-.23 if idx<3 else 31.45
            edges=Mesh()
            for v in [-2.87,2.87]:
                edges.box(.48,5.74,v-.075,v+.075,z,top)
            b.solid(f"{side.upper()}.{group}.STAIR_ENCLOSURE",edges.transform(map_point),"Inside",
                    group,"wall",src,walk="obstacle",tag="partition")
            b.rooms.append({"id":f"{group}-{side.upper()}_STAIR","level":group,"name":("西" if side=="west" else "东")+"楼梯",
                            "use":"stair","state":"inferred","fixture_ids":[]})


def add_building_interior(b,levels):
    envelope=b.plan["candidate_wall_uv_m"]
    for i,z in enumerate(levels):
        level=f"L{i+1}"
        holes=[] if i==0 else [(.46,5.69,-2.75,2.75),(88.95,94.19,-2.75,2.75)]
        slab=level_slab(envelope,holes,z,.236)
        b.solid(f"SLAB.{level}",slab,"Floor",level,"floor",("S415-HZ","S415-BUILDING-USES"),
                walk="support",tag="slab")
        if i==2:
            b.checkpoint(f"SLAB.{level}",slab.vertices[0])
    staircases(b,levels)
    b.room_gates=[]
    known={"L1-124","L2-211","L3-306","L3-311","L3-313","L3-314","L4-417","L4-420","L4-MID"}
    for index,(level,info) in enumerate(b.plan["all_floor_program"].items()):
        z=levels[index]
        ceiling=levels[index+1]-.236 if index<3 else 31.49
        rec=tuple(info["program_source_ids"])
        for sign,key in [(1,"north"),(-1,"south")]:
            front=info[key][:]
            for side_start,side_end,suffix,name,use in [
                (.65,front[0][0],"W-AUX","西端等候" if sign>0 else "西端设备", "waiting" if sign>0 else "equipment_store"),
                (front[-1][1],94.11,"E-AUX","东端等候" if sign<0 else "东端文书", "waiting" if sign<0 else "archive"),
            ]:
                front.append((side_start,side_end,f"{level}-{'N' if sign>0 else 'S'}-{suffix}",name,use))
            done=set()
            for x0,x1,rid,name,use in front:
                is_end = "-AUX" in rid
                if is_end:
                    vnear=sign*3.27
                    if rid.endswith("W-AUX") and level=="L1" and sign==1:
                        # The return from the shifted ground-floor west corridor uses the north end vestibule.
                        vnear=5.24
                elif level=="L1" and x1<=42.01:
                    vnear=5.24 if sign>0 else 2.68
                else:
                    vnear=sign*1.65
                a=x0+.07
                c=x1-.075
                front_w=1.18 if use in ("waiting","counter_office","meeting","lecture_hall") else .995
                door_u=(x0+x1)/2
                door_list=[(door_u,front_w,2.20)]
                if rid=="L1-124":
                    door_list=[(10.02,1.36,2.27),(25.66,1.15,2.27)]
                if is_end:
                    door_u=x1-.66 if rid.endswith("W-AUX") else x0+.87
                    door_list=[(door_u,1.12,2.22)]
                wall=inner_wall(a,c,vnear-.079,vnear+.079,z,ceiling,door_list,True)
                doors=Mesh()
                for xx,ww,hh in door_list:
                    inner_door(doors,xx,vnear,z,sign,ww,hh)
                if rid!="L1-124":
                    for xx in (x0,x1):
                        witness=(round(xx,3),sign)
                        if witness in done or xx<.9 or xx>93.9:
                            continue
                        done.add(witness)
                        outer=wall_y(b,xx,sign)-sign*.45
                        w=inner_wall(xx-.076,xx+.076,*sorted((vnear,outer)),z,ceiling,[],False)
                        wall.geometry(w.vertices,w.faces)
                else:
                    y0=b.plan["lecture_proposal"]["extent_uv_m"][2]
                    wall.box(x0-.076,x0+.076,y0-.08,vnear,z,ceiling)
                    back_wall=inner_wall(x1-.08,x1+.069,y0-.08,vnear,z,ceiling,
                                         [(-4.83,1.16,2.18),(.24,1.15,2.18)],False)
                    wall.geometry(back_wall.vertices,back_wall.faces)
                    end_frames=Mesh()
                    for yy in (-4.83,.24):
                        inner_door(end_frames,yy,0,z,1,1.16,2.18)
                    end_frames.transform(lambda u,v,ht:(x1+v,u,ht))
                    doors.geometry(end_frames.vertices,end_frames.faces)
                    wall.box(x0,x1,y0-.104,y0+.043,z,ceiling)
                b.solid(rid+".PARTITIONS",wall,"Inside",level,"wall",rec,walk="obstacle",tag="partition")
                b.solid(rid+".DOORSET",doors,"Sash",level,"door",rec,walk="obstacle",tag="partition")
                option0 = wall_y(b,a+.2,sign)
                option1 = wall_y(b,c-.2,sign)
                vfar = (min(option0,option1,sign*8.64) if sign>0 else max(option0,option1,sign*8.64))-sign*.64
                furn = lecture_hall(b,z) if rid=="L1-124" else row_furnishings(
                    b,level,rid,use,a+.07,c-.08,vnear,vfar,z,rec)
                for d_i,(xx,ww,hh) in enumerate(door_list,1):
                    b.room_gates.append({
                        "id":f"{rid}.door{d_i:02}","level":level,"room":rid,
                        "xy_uv_m":[xx,vnear],"width_m":ww,"height_m":hh,"inward_sign":sign,
                    })
                b.rooms.append({"id":rid,"level":level,"name":name,"use":use,
                                "state":"documented" if rid in known else "inferred",
                                "layout_state":"inferred","fixture_ids":furn})
        if level=="L1":
            rec=("S415-NORTH","S415-HALL-USE")
            desk_model=Mesh()
            desk(desk_model,50.10,5.22,z,1.87,.78)
            chair(desk_model,50.15,5.94,z)
            for x in (44.10,50.74):
                desk_model.box(x-.51,x+.51,-6.14,-5.45,z+.025,z+.89)
            b.solid("L1-LOBBY.FRONT_DESK",desk_model,"Wood","L1","furniture",rec,room="L1-LOBBY",
                    walk="obstacle",tag="furniture")
            b.rooms.append({"id":"L1-LOBBY","level":"L1","name":"南北门厅","use":"reception","state":"inferred",
                            "fixture_ids":["L1-LOBBY.FRONT_DESK"]})
