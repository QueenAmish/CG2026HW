import math

from geometry_296 import Parts, WallLine, hole, rect, wall_line
from seminar_296 import cabinet_bank, ceiling_parts, console_display, mobile_seminar_table, rounded_seminar_chair


def extents(room):
    p,q=room["polygon_uv_m"][0],room["polygon_uv_m"][2]
    u0,v0,u1,v1=*p,*q
    if v0<=1.02:
        v0=.205
    if v1>=39.1:
        v1=40.045
    if u0<=1.04:
        u0=.235
    if room["id"]=="L1-MEP":
        v0,v1=21.15,26.69
    if room["id"].endswith("08"):
        u1,v0,v1=67.14,8.644,26.88
    return [u0,v0,u1,v1]


def room_edges(rooms):
    bounds={r["id"]:extents(r) for r in rooms}
    for i,a in enumerate(rooms):
        ra=bounds[a["id"]]
        for b in rooms[i+1:]:
            rb=bounds[b["id"]]
            if abs(ra[1]-rb[1])>.13 or abs(ra[3]-rb[3])>.13:
                continue
            left,right = (ra,rb) if ra[0]<rb[0] else (rb,ra)
            gap=right[0]-left[2]
            if -.035<gap<.71:
                division=(left[2]+right[0])*.5
                left[2]=right[0]=division
                if abs(left[1]-right[1])<.14:
                    right[1]=left[1]
                if abs(left[3]-right[3])<.14:
                    right[3]=left[3]
    return bounds


def contains_entry(door,wall):
    if not door:
        return False
    s=wall.axes_s(door)
    at=wall.xyz(s,0,0)[:2]
    return math.dist(at,door)<.054 and .60<s<wall.length-.6


def add_rooms(builder,levels,rooms_by_level):
    outputs=[]
    level_items=list(levels.items())
    doors={}
    for ix,(level,z) in enumerate(level_items):
        rooms=rooms_by_level[level]
        if level=="L6":
            record=pavilion(builder,z,rooms[0])
            outputs.append(record)
            continue
        top=min(level_items[ix+1][1]-.244,32.12)
        group=f"04 {level} 室内"
        bounds=room_edges(rooms)
        partitions=set()
        for room in rooms:
            room_id=room["id"]
            u0,v0,u1,v1=bounds[room_id]
            room_door=room.get("access_uv_m")
            arc=room_id.endswith("-ARC")
            if arc:
                sides=[((u0,17.25),(u0,26.85))]
            else:
                # Classroom ends abut the façade. A return window stays visible from the room.
                sides=list(zip(rect(u0,v0,u1,v1),rect(u0,v0,u1,v1)[1:]+rect(u0,v0,u1,v1)[:1]))
                sides=[(a,b) for a,b in sides if not (a[0]==b[0] and a[0] in (.235,67.14) or a[1]==b[1] and a[1] in (.205,40.045))]
                if room_id.endswith("08"):
                    sides=[(a,b) for a,b in sides if not (a[1]==b[1] and a[1] in (8.644,26.88))]
            for side,(a,b) in enumerate(sides):
                section=WallLine(a,b,.156)
                specs=[]
                if contains_entry(room_door,section):
                    width=1.28 if room["use"] in {"classroom","seminar","lobby"} else 1.08
                    spec=hole(section,room_door,width=width,low=z,high=z+2.22,kind="door")
                    specs.append(spec)
                    candidates=((-section.cross[0],-section.cross[1]),(section.cross[0],section.cross[1]))
                    toward_vec=((u0+u1)*.5-room_door[0],(v0+v1)*.5-room_door[1])
                    normal=max(candidates,key=lambda c:c[0]*toward_vec[0]+c[1]*toward_vec[1])
                    doors[room_id]={"outside":[room_door[0]-normal[0]*.35,room_door[1]-normal[1]*.35,z],
                                  "inside":[room_door[0]+normal[0]*.38,room_door[1]+normal[1]*.38,z],
                                  "center":[*room_door,z],"width_m":width}
                key=tuple(sorted(((round(a[0],3),round(a[1],3)),(round(b[0],3),round(b[1],3)))))
                if key in partitions and not specs:
                    continue
                partitions.add(key)
                if room["use"]=="classroom" and room_id.endswith("08") and side==3:
                    finish="lime"
                else:
                    finish="white"
                wall_line(builder,f"494.{room_id}.Partition{side+1}",group,section,z,top,specs,
                          sources=room["source_ids"],state="inferred",finish=finish,level=level)
            fixed=furniture(builder,room,(u0,v0,u1,v1),z,top,group,level)
            if level=="L5" and room_id!="L5-503":
                plaster=Parts()
                for i in range(3):
                    a=u0+(u1-u0)*i/3
                    b=u0+(u1-u0)*(i+1)/3
                    plaster.box(a+.005,v0-.012,top,b-.005,v1+.012,top+.095,"white")
                for q in (.28,.72):
                    p=u0+(u1-u0)*q
                    plaster.box(p-.088,v0-.026,top+.085,p+.088,v1+.026,top+.27,"concrete")
                builder.mesh(f"494.{room_id}.CeilingAndSupportRails",plaster,group,"ceiling","inferred",room["source_ids"],level=level,room=room_id)
            outputs.append({"id":room_id,"level":level,"name":room["name"],"use":room["use"],"state":room["state"],
                            "source_ids":room["source_ids"],"dimensions_state":"inferred","seat_model":room.get("seat_model"),"fixture_ids":fixed,
                            "room_boundary_v01_xy_m":[list(builder.world((*p,0)))[:2] for p in rect(u0,v0,u1,v1)]})
    return outputs,doors


def optional_member(out, ident, parts, builder, group, role, state, src, level, room, blocking=True):
    obj=builder.mesh(ident,parts,group,role,state,src,level=level,room=room,walk="obstacle" if blocking else None)
    if obj:
        out.append(ident)


def teaching_desk(parts,x,y,w,z,mobile):
    parts.box(x-.25,y-w*.50,z+.695,x+.255,y+w*.50,z+.735,"wood" if mobile else "tile")
    parts.box(x-.216,y-w*.46,z+.365,x-.173,y+w*.46,z+.697,"wood" if mobile else "white")
    for a in (-.145,.148):
        for side in (-1,1):
            vy=y+side*(w*.5-.073)
            parts.box(x+a-.019,vy-.022,z+.024,x+a+.019,vy+.022,z+.698,"metal")
            if mobile:
                parts.tube((x+a-.023,vy,z+.044),(x+a+.023,vy,z+.044),.035,"dark",10)
    parts.box(x-.166,y-w*.45,z+.155,x-.131,y+w*.45,z+.184,"metal")


def student_chair(parts,x,y,z,mobile=False):
    parts.box(x-.224,y-.207,z+.43,x+.211,y+.207,z+.475,"seat")
    parts.box(x+.18,y-.200,z+.509,x+.219,y+.200,z+.824,"seat")
    for dx in (-.174,.164):
        for dy in (-.15,.15):
            parts.beam((x+dx*1.10,y+dy*1.10,z+.022),(x+dx,y+dy,z+.442),.026,.026,"metal")
            if mobile:
                parts.tube((x+dx-.018,y+dy*1.10,z+.038),(x+dx+.016,y+dy*1.10,z+.038),.028,"dark",8)
    for side in (-1,1):
        parts.beam((x+.16,y+side*.153,z+.435),(x+.205,y+side*.153,z+.727),.029,.030,"metal")


def screen(parts,normal,fixed,center,width,height,bottom,projection=False):
    if normal=="u":
        x=fixed
        lo,hi=center-width*.5,center+width*.5
        parts.box(x-.043,lo-.031,bottom-.038,x+.043,hi+.031,bottom+height+.033,"dark")
        parts.box(x-.048,lo,bottom,x+.048,hi,bottom+height,"white" if projection else "av")
    else:
        y=fixed
        lo,hi=center-width*.5,center+width*.5
        parts.box(lo-.032,y-.043,bottom-.038,hi+.032,y+.043,bottom+height+.033,"dark")
        parts.box(lo,y-.048,bottom,hi,y+.048,bottom+height,"white" if projection else "av")


def screen_diag(parts,normal,fixed,center,diagonal_inches,bottom,projection=False):
    height=diagonal_inches*.0254*9/math.hypot(16,9)
    screen(parts,normal,fixed,center,height*16/9,height,bottom,projection)


def projector(parts,x,y,z,ztop,axis="u"):
    parts.box(x-.185,y-.161,z-.065,x+.185,y+.161,z+.07,"lime")
    if axis=="u":
        parts.tube((x-.168,y+.070,z),(x-.217,y+.070,z),.038,"dark",12)
    else:
        parts.tube((x+.066,y-.158,z),(x+.066,y-.208,z),.038,"dark",12)
    parts.tube((x,y,z+.069),(x,y,ztop),.025,"rail",10)


def camera_unit(parts,u,v,z):
    parts.box(u-.10,v-.085,z-.087,u+.10,v+.085,z+.07,"metal")
    parts.tube((u,v-.092,z-.016),(u,v-.16,z-.016),.049,"dark",12)
    parts.tube((u,v,z+.068),(u,v,z+.19),.024,"metal",8)


def materials_room(builder, level, r):
    if r["id"] in {"L2-204","L4-403","L5-503"}:
        return ("documented",r["source_ids"])
    return ("inferred",r["source_ids"])


def furniture(builder,room,bounds,z,top,group,level):
    u0,v0,u1,v1=bounds
    u=(u0+u1)*.5; v=(v0+v1)*.5
    out=[]
    shell="494.Int."+room["id"]
    room_id=room["id"]
    use=room["use"]
    state,sources=materials_room(builder,level,room)
    seminar=use=="seminar"

    def issue(suffix,parts,role,blocking=True,truth=state):
        optional_member(out,shell+suffix,parts,builder,group,role,truth,sources,level,room_id,blocking)

    if seminar:
        plaster,lights,grilles,probes,finished_ceiling=ceiling_parts(bounds,top,room_id=="L5-503")
        ceiling_id=f"494.{room_id}.CeilingAndSupportRails"
        builder.mesh(ceiling_id,plaster,group,"ceiling","photo_estimated",sources,level=level,room=room_id)
        issue(".Lighting",lights,"lighting",False,"photo_estimated")
        issue(".VentilationGrilles",grilles,"equipment",False,"photo_estimated")
        checks=builder.geometry_qa.setdefault("seminar_features",{}).setdefault(room_id,{})
        checks.update({"ceiling_id":ceiling_id,"lighting_id":shell+".Lighting","air_id":shell+".VentilationGrilles",
            "field":builder.world(probes["field"]),"border":builder.world(probes["border"]),"edge_slot":builder.world(probes["edge_slot"]),
            "transverse_light_slots":[builder.world(p) for p in probes["transverse_light_slots"]],
            "air_channels":[builder.world(p) for p in probes["air_channels"]],"chair_openings":[],
            "aisle":[builder.world((x,v,z)) for x in (u0+1.58,u1-.57)]})
    else:
        lights=Parts()
        n=max(1,min(4,round((u1-u0)/4)))
        lines=3 if v1-v0>=8 else 2
        for i in range(n):
            x=u0+(u1-u0)*(i+.5)/n
            for j in range(lines):
                y=v0+(v1-v0)*(j+.52)/lines
                size=min(1.86,(u1-u0)/max(2,n*1.4))
                light_z=top-(.22 if use=="classroom" else .11)
                lights.box(x-size*.5,y-.064,light_z-.059,x+size*.5,y+.064,light_z,"lamp")
                for u1x in (x-size*.32,x+size*.32):
                    lights.tube((u1x,y,light_z-.008),(u1x,y,top),.011,"metal",8)
        issue(".Lighting",lights,"lighting",False)
    if use in {"classroom","seminar"}:
        info=room["seat_model"]
        places=info["count"] if info else 48
        flip=room_id.endswith("08")
        s=-1 if flip else 1
        front=u1-.22 if flip else u0+.18
        rear=u0+.14 if flip else u1-.17
        sign=lambda n: front+s*n
        per_row=8 if seminar else max(6,min(12,2*int((v1-v0-2.75)/1.18)))
        nrows=math.ceil(places/per_row)
        front_clear=1.97 if u1-u0>=10 else 1.46
        if room_id in {"L1-101","L1-102"}:
            front_clear=2.45
        lateral=min(.55,(v1-v0-2.7)/per_row)
        row_span=max(.75,min(1.29,(u1-u0-front_clear-1.04)/max(1,nrows)))
        target=v
        for i in range(nrows):
            seats=Parts()
            tables=Parts()
            total=min(per_row,places-i*per_row)
            x=sign(front_clear+i*row_span)
            for side,num in ((-1,total//2),(1,total-total//2)):
                if num==0:
                    continue
                y=target+side*(.56+lateral*num*.5)
                if seminar:
                    for j in range(0,num,2):
                        ty=target+side*(.56+lateral*(j+min(2,num-j)*.5))
                        mobile_seminar_table(tables,x,ty,lateral*min(2,num-j)-.018,z)
                else:
                    teaching_desk(tables,x,y,lateral*num-.013,z,False)
                for j in range(num):
                    ty=target+side*(.56+lateral*(j+.5))
                    if seminar:
                        centre=x+s*.43
                        rounded_seminar_chair(seats,centre,ty,z+.002)
                        if i in (0,3) and j==0:
                            checks["chair_openings"].append({"row_id":shell+f".ChairRow{i+1:02d}",
                                "front":builder.world((centre+.108,ty+.020,z+.605)),"back":builder.world((centre+.260,ty+.020,z+.605))})
                    else:
                        student_chair(seats,x+s*.43,ty,z+.002)
            item_state="photo_estimated" if seminar else state
            issue(f".DeskRow{i+1:02d}",tables,"furniture",True,item_state)
            issue(f".ChairRow{i+1:02d}",seats,"furniture",True,item_state)
        marker=Parts()
        if seminar:
            prom=(sign(.82),v-.65)
        else:
            prom=(sign(.83),v0+1.25)
        x,y=prom
        marker.box(x-.35,y-.4,z+.025,x+.35,y+.4,z+.96,"wood")
        marker.box(x-.4,y-.45,z+.956,x+.40,y+.45,z+1.007,"wood")
        marker.box(x-.30,y-.30,z+.985,x+.28,y+.31,z+1.043,"av")
        issue(".TeacherStation",marker,"furniture")
        audiovisual=Parts()
        if seminar:
            cabinet,positions,stand=cabinet_bank(bounds,room["access_uv_m"][0],z)
            issue(".SideTerminalCabinet",cabinet,"furniture",True,"photo_estimated")
            for number,pos in enumerate(positions,1):
                panel=Parts()
                console_display(panel,pos,v1-.208,stand)
                issue(f".SideTouch55.{number}",panel,"equipment",True,"documented")
        if room_id=="L4-403":
            screen_diag(audiovisual,"u",sign(.12),v,98,z+1.09)
            screen_diag(audiovisual,"u",rear,v,86,z+.94)
            for number,f in enumerate((.183,.500,.817),1):
                x=u0+(u1-u0)*f
                side=Parts()
                screen_diag(side,"v",v0+.535,x,80,z+1.38,True)
                side.box(x-.93,v0+.468,z+2.39,x+.93,v0+.613,z+2.456,"seminar_trim")
                for dx in (-.68,.68):
                    side.tube((x+dx,v0+.54,z+2.45),(x+dx,v0+.54,finished_ceiling+.014),.024,"seminar_trim",10)
                issue(f".SideProjection80.{number}",side,"equipment",False,"documented")
                projector(audiovisual,x,v0+3.66,finished_ceiling-.34,finished_ceiling+.012,"v")
            camera_unit(audiovisual,sign(.34),v1-.67,finished_ceiling-.184)
            camera_unit(audiovisual,rear-.24,v0+.95,finished_ceiling-.184)
        elif room_id=="L5-503":
            screen(audiovisual,"u",sign(.12),v,6.0,2.0,z+.56,True)
            for dy in (-1.44,1.44):
                projector(audiovisual,sign(3.46),v+dy,finished_ceiling-.288,finished_ceiling+.012)
            for number,dv in enumerate((-1.52,1.52),1):
                panel=Parts()
                screen_diag(panel,"u",rear,v+dv,80,z+1.03)
                issue(f".RearTouch80.{number}",panel,"equipment",False,"documented")
            camera_unit(audiovisual,sign(.366),v1-.61,finished_ceiling-.184)
            camera_unit(audiovisual,rear-.21,v0+.92,finished_ceiling-.184)
        else:
            for side in (-1,1):
                screen(audiovisual,"u",sign(.095),v+side*1.06,2.02,1.11,z+.96)
                bcenter=v+side*min(2.7,(v1-v0)*.34)
                sx=sign(.235)
                audiovisual.box(sx-.091,bcenter-.153,z+1.78,sx+.091,bcenter+.153,z+2.16,"dark")
            frame_w=min(2.7,(v1-v0)*.41)
            screen(audiovisual,"u",sign(.173),v,frame_w,1.50,z+1.10,True)
            projector(audiovisual,sign(min(3.84,(u1-u0)*.43)),v,top-.49,top-.006)
            if room_id=="L2-204":
                for y in (v0+.62,v1-.62):
                    x=u0+.62
                    audiovisual.box(x-.041,y-.133,z+2.30,x+.041,y+.133,z+2.416,"dark")
                curtain=Parts()
                y=v1-.159
                for j in range(3):
                    x=u0+(j+.5)*(u1-u0)/3
                    curtain.beam((x-.80,y,top-.23),(x+.80,y,top-.23),.036,.033,"metal")
                    for a in range(8):
                        xx=x+.56+a*.041
                        curtain.box(xx,y-.023,z+.49,xx+.052,y+.016,top-.26,"rail")
                issue(".CurtainsAndTrack",curtain,"equipment",False)
        issue(".TeachingAV",audiovisual,"equipment",False)
        if not seminar:
            air=Parts()
            side_vent=v1-.559
            count=max(1,min(3,round((u1-u0)/4)))
            for k in range(count):
                x=u0+(k+.55)*(u1-u0)/count
                air.box(x-.66,side_vent-.13,top-.20,x+.66,side_vent+.13,top-.05,"concrete")
                for j in range(6):
                    xx=x-.55+j*.19
                    air.box(xx,side_vent-.113,top-.215,xx+.081,side_vent+.111,top-.195,"metal")
            issue(".VentilationGrilles",air,"equipment",False)
        if seminar:
            racks=Parts()
            x=u1-.66; y=v1-.68
            racks.box(x-.37,y-.29,z+.027,x+.37,y+.29,z+.865,"concrete")
            for j in range(6):
                zz=z+.25+j*.087
                racks.box(x-.375,y-.247,zz,x-.354,y+.249,zz+.035,"dark")
            issue(".CaptureAndResponseCabinet",racks,"equipment")
        return out

    furniture=Parts()
    plumbing=Parts()
    if use=="wc":
        for i in range(4):
            x=u0+1.0+i*min(1.49,(u1-u0-1.3)/4)
            y=v0+.79
            plumbing.tube((x,y,z+.014),(x,y,z+.37),.18,"white",14,.19)
            plumbing.tube((x,y-.08,z+.335),(x,y-.08,z+.43),.212,"white",16,.186)
            plumbing.tube((x,y-.09,z+.429),(x,y-.09,z+.438),.151,"metal",16)
            plumbing.box(x-.17,y-.31,z+.32,x+.16,y-.08,z+.835,"white")
            x1=x+.475
            furniture.box(x1-.032,v0+.28,z+.06,x1+.032,v0+1.85,z+2.11,"concrete")
            furniture.box(x-.41,v0+1.76,z+.091,x+.03,v0+1.82,z+2.078,"rail")
        for xx in (u0+.71,u0+1.76,u0+2.81):
            yy=v1-.84
            plumbing.box(xx-.34,yy-.26,z+.797,xx+.34,yy+.26,z+.855,"lime")
            plumbing.tube((xx,yy+.06,z+.855),(xx,yy+.06,z+.931),.16,"white",16,.145)
            plumbing.tube((xx,yy-.108,z+.855),(xx,yy-.108,z+1.025),.026,"metal",10)
            plumbing.box(xx-.30,yy-.235,z+1.15,xx+.30,yy-.201,z+1.79,"glass")
        issue(".PlumbingAndMirrors",plumbing,"equipment")
        issue(".CubiclePanelsAndDoors",furniture,"furniture")
        return out

    if use in {"office","utility","service"}:
        for j in range(2):
            arc=room_id.endswith("-ARC")
            x=u0+min(3.1 if arc else 1.95,u1-u0-1.2)
            y=v0+(v1-v0)*(.29+.34*j)
            if use=="utility":
                furniture.box(x-.47,y-.39,z+.03,x+.47,y+.39,z+1.84,"concrete")
                furniture.box(x-.49,y-.32,z+.38,x-.47,y+.33,z+.43,"dark")
            else:
                teaching_desk(furniture,x,y,1.2,z,False)
                student_chair(furniture,x+.54,y,z)
                offset=u0+(2.04 if arc else 0.)
                furniture.box(offset+.17,y-.45,z+.02,offset+.55,y+.44,z+1.64,"wood")
                for a in (.35,.71,1.15):
                    furniture.box(offset+.15,y-.435,z+a,offset+.178,y+.43,z+a+.019,"rail")
    elif use=="lobby":
        for k in range(2):
            x=min(u1-.66,u0+2.0+k*2.5)
            y=v0+.77
            furniture.box(x-1.02,y-.238,z+.45,x+1.03,y+.235,z+.52,"wood")
            furniture.box(x-.99,y-.233,z+.50,x+.99,y-.17,z+.88,"wood")
            for tx in (x-.80,x+.80):
                furniture.box(tx-.048,y-.18,z+.012,tx+.048,y+.17,z+.47,"metal")
            x=u1-.64
            y=v0+2.75+k*2.60
            furniture.box(x-.25,y-.58,z+.01,x+.25,y+.58,z+.37,"concrete")
            furniture.box(x-.041,y-.46,z+.37,x+.044,y+.46,z+1.48,"lime")
    issue(".RoomFixtures",furniture,"furniture")
    return out


def pavilion(builder,z,room):
    ground=Parts()
    for u,v in ((11.87,15.91),(11.87,21.91)):
        ground.box(u-.23,v-.80,z+.426,u+.23,v+.80,z+.482,"wood")
        for a in (-.53,.53):
            ground.box(u-.13,v+a-.043,z+.015,u+.13,v+a+.043,z+.43,"metal")
    ground.box(.56,14.65,z+.014,1.21,15.57,z+.91,"concrete")
    ground.box(.66,14.78,z+.91,1.10,15.46,z+1.0,"metal")
    light=Parts()
    for y in (15.2,21.8):
        light.box(7.2,y-.069,34.45,9.65,y+.069,34.508,"lamp")
        light.beam((-.54,y,34.684),(12.76,y,34.684),.11,.135,"concrete")
        for x in (7.5,9.28):
            light.tube((x,y,34.504),(x,y,34.65),.020,"metal",9)
    a="494.Int.L6.AccessiblePavilionFacilities"; b="494.Int.L6.Lighting"
    builder.mesh(a,ground,"04 L6 室内","furniture","inferred",room["source_ids"],walk="obstacle",level="L6",room=room["id"])
    builder.mesh(b,light,"04 L6 室内","lighting","inferred",room["source_ids"],level="L6",room=room["id"])
    return {"id":room["id"],"level":"L6","name":room["name"],"use":"roof_pavilion","state":"inferred","source_ids":room["source_ids"],"fixture_ids":[a,b]}
