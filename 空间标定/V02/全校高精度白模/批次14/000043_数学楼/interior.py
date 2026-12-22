"""Four continuous teaching floors, open joinery and connected stairs."""

from building_data import (DOOR_TOP, EAVE, LEVELS, PARTITION_HALF,
                           STAIR_COUNT, STAIR_HALF_OPENING, STAIR_TREAD, ceiling_underside)
from envelope import face_transform,solid_wall
from fixtures import ceiling_strip,furnish
from model_geom import ROOM_DESIGN, Shape


def build_interiors(m,p):
    for k,z in enumerate(LEVELS):
        col=m.level(k)
        floor_slab(m,p,col,k,z)
        partition_plan(m,p,col,k,z)
        corridor_fittings(m,p,col,k,z)
    build_stairs(m,p)
    top_shape=Shape().box(p.iw,p.ie,p.isouth,p.inorth,EAVE-.325,EAVE-.166,"interior")
    m.add("336-L4-ceiling","ceiling",top_shape,m.level(3),
          sources=["E04","I01"],level=3,group="ceiling")


def floor_slab(m,p,col,k,z):
    holes=[]
    if k:
        holes=[(sc-STAIR_HALF_OPENING,sc+STAIR_HALF_OPENING,p.step_start,p.step_north) for sc in p.stair_centres]
    mesh=solid_wall(p.iw,p.ie,p.isouth,p.inorth,holes,.185,"floor")
    mesh.vertices=[(x,y,z-dz) for x,dz,y in mesh.vertices]
    name=f"336-L{k+1:02}-slab"
    m.add(name,"floor",mesh,col,sources=["E04","I01"],level=k,walk="support",
          group="floor",name=f"Continuous floor with stair openings · L{k+1}",
          anchor_indices=(0,) if k in {0,3} else ())
    for j,centre in enumerate(p.stair_centres,1):
        if k:
            m.stair_checks.append({
                "id":f"L{k+1}-flight-{j}-slab-hole",
                "kind":"slab_opening","slab_id":name,
                "xyz":m.world(centre,p.step_start+.95,z+.16),"cast_length_m":.40,
            })


def partition_plan(m,p,col,k,z):
    top=ceiling_underside(k)
    south_room_specs,north_room_specs=p.room_program[k]
    for side,line,room_specs in (("south",p.south_line,south_room_specs),
                                 ("north",p.north_line,north_room_specs)):
        rooms=[p.room(k,side,spec) for spec in room_specs]
        holes=[]
        for room in rooms:
            left,right=room["door_local_interval_m"]
            h = (2.63 if room["use"] in {"stairwell","lobby"} else DOOR_TOP)
            holes.append((left,right,z,z+h))
        s=solid_wall(p.iw,p.ie,z,top,holes,PARTITION_HALF*2,"interior")
        s=face_transform(s,"south",line-PARTITION_HALF)
        m.add(f"336-L{k+1}-{side}-corridor-wall","wall",s,col,
              sources=ROOM_DESIGN,level=k,walk="obstacle",group="partition")
        for _,a,_,_,_,_,_ in room_specs[1:]:
            x=p.div[a]
            south,north = ((p.isouth,line-PARTITION_HALF) if side=="south"
                           else (line+PARTITION_HALF,p.inorth))
            s=Shape().box(x-PARTITION_HALF,x+PARTITION_HALF,south,north,z,top,"interior")
            m.add(f"336-L{k+1}-{side}-division-{a:02}","wall",s,col,
                  sources=ROOM_DESIGN,level=k,walk="obstacle",group="partition")
        for room in rooms:
            m.rooms.append(room)
            door_for(m,col,k,z,line,room)
            if room["use"]=="stairwell":
                continue
            furnish(m,p,col,k,z,room)
            left,right=room["door_local_interval_m"]
            x=(left+right)/2
            y=line+(.98 if side=="north" else -.98)
            m.path(f"336-access-{room['id']}",k,[(p.cx,p.cy,z),(x,p.cy,z),(x,y,z)],.29)


def door_for(m,col,k,z,line,room):
    a,b=room["door_local_interval_m"]
    exteriorwards=1 if room["side"]=="north" else -1
    structural=room["use"] in {"lobby","stairwell"}
    top=z+(2.63 if structural else DOOR_TOP)
    jamb=Shape()
    jamb.box(a,a+.043,line-.142,line+.142,z,top-.048,"trim" if structural else "frame")
    jamb.box(b-.043,b,line-.142,line+.142,z,top-.048,"trim" if structural else "frame")
    jamb.box(a,b,line-.142,line+.142,top-.048,top,"trim" if structural else "frame")
    if not structural:
        x=a+.060
        ey=line+exteriorwards*.11
        far=ey+exteriorwards*(b-a-.14)
        jamb.box(x-.022,x+.022,min(ey,far),max(ey,far),z+.018,top-.065,"desk")
        pull_y=far-exteriorwards*.10
        jamb.rod((x+.018,pull_y,z+1.026),(x+.105,pull_y,z+1.026),.014,"metal",9)
        jamb.rod((x-.018,pull_y,z+1.026),(x-.105,pull_y,z+1.026),.014,"metal",9)
    name=f"336-{room['id']}-door"
    m.add(name,"door",jamb,col,sources=ROOM_DESIGN,level=k,walk="obstacle",group="fitout")
    if not structural:
        base=Shape().box(a+.043,b-.043,line-PARTITION_HALF,line+PARTITION_HALF,z,z+.004,"metal")
        m.add(name+"-sill","threshold",base,col,sources=ROOM_DESIGN,level=k,walk="support",group="fitout")
    else:
        return
    # The published room labels are placed on the historical teaching-period reconstruction.
    key=room["id"]
    num={"L1-west_classroom":"104","L2-seminar":"210"}.get(key)
    if num:
        label=Shape()
        cy=line-exteriorwards*.117
        x=b+.145
        label.box(x,x+.36,cy-.021,cy+.021,z+1.68,z+1.915,"trim")
        # Digits 1, 0, 4 and 2 are cut as simple typographic strokes.
        for i,ch in enumerate(num):
            room_digit(label,ch,x+.035+i*.099,cy-.024 if exteriorwards>0 else cy+.03,z+1.733)
        m.add(name+"-number","sign",label,col,"documented",room["source_ids"],level=k,group="fitout")


def room_digit(s,digit,x,y,z):
    segments = {
        "0":"abcedf","1":"bc","2":"abdeg","4":"bcfg",
    }
    coords = {
        "a":(.014,.064,.123,.130),"b":(.064,.074,.071,.119),"c":(.064,.074,.017,.063),
        "d":(.014,.064,.006,.013),"e":(.004,.014,.017,.063),
        "f":(.004,.014,.071,.119),"g":(.014,.064,.064,.072),
    }
    for seg in segments[digit]:
        a,b,l,h=coords[seg]
        s.box(x+a,x+b,y-.006,y+.001,z+l,z+h,"dark")


def corridor_fittings(m,p,col,k,z):
    fittings=Shape()
    a,b=p.iw+.3,p.ie-.3
    for u in [a+i*(b-a)/12 for i in range(1,12)]:
        ceiling_strip(fittings,u,p.cy,ceiling_underside(k),1.24,.133)
    m.add(f"336-L{k+1}-corridor-light-strips","equipment",fittings,col,level=k,
          sources=ROOM_DESIGN,group="ceiling")
    m.rooms.append({"id":f"L{k+1}-main-corridor","level":f"L{k+1}","name":"通长走廊",
                    "use":"corridor","state":"inferred","source_ids":["I01"],"fixture_ids":[]})


def flight_mesh(x0,x1,start,sign,z0,z1):
    dz=(z1-z0)/STAIR_COUNT
    edge=[(start,z0-.24),(start,z0+dz)]
    for i in range(STAIR_COUNT):
        y=start+sign*(i+1)*STAIR_TREAD
        edge.append((y,z0+(i+1)*dz))
        if i<STAIR_COUNT-1:
            edge.append((y,z0+(i+2)*dz))
    edge.append((start+sign*STAIR_TREAD*STAIR_COUNT,z1-.24))
    count=len(edge)
    v=[(x,y,z) for x in (x0,x1) for y,z in edge]
    f=[tuple(range(count)),tuple(reversed(range(count,count*2)))]
    f.extend([(i,i+count,(i+1)%count+count,(i+1)%count) for i in range(count)])
    if sign<0:
        f=[tuple(reversed(face)) for face in f]
    return Shape().add(v,f,"slab")


def rail_segment(shape,x0,y0,z0,x1,y1,z1):
    shape.rod((x0,y0,z0+.92),(x1,y1,z1+.92),.034,"frame",10)
    shape.rod((x0,y0,z0+.67),(x1,y1,z1+.67),.014,"metal",9)
    distance=((x1-x0)**2+(y1-y0)**2)**.5
    steps=max(1,round(distance/.42))
    for j in range(steps+1):
        f=j/steps
        x=x0+(x1-x0)*f
        y=y0+(y1-y0)*f
        z=z0+(z1-z0)*f
        shape.rod((x,y,z),(x,y,z+.92),.020,"metal",8)


def build_stairs(m,p):
    for i,(label,centre) in enumerate(zip(("west","east"),p.stair_centres),1):
        low_l,low_r=centre-1.60,centre-.10
        up_l,up_r=centre+.10,centre+1.60
        lower=(low_l+low_r)/2
        upper=(up_l+up_r)/2
        name=f"336-{label}"
        for k,(lo,hi) in enumerate(zip(LEVELS,LEVELS[1:])):
            col=m.level(k)
            mid=(lo+hi)/2
            lower_mesh=flight_mesh(low_l,low_r,p.step_start,1,lo,mid)
            upper_mesh=flight_mesh(up_l,up_r,p.step_finish,-1,mid,hi)
            landing=Shape().box(centre-STAIR_HALF_OPENING,centre+STAIR_HALF_OPENING,
                               p.step_finish,p.step_north,mid-.218,mid,"slab")
            low_id=f"{name}-L{k+1}-lower-flight"
            high_id=f"{name}-L{k+1}-upper-flight"
            land_id=f"{name}-L{k+1}-half-landing"
            for role,key,shape in (("stair",low_id,lower_mesh),("stair",high_id,upper_mesh),
                                   ("landing",land_id,landing)):
                m.add(key,role,shape,col,sources=ROOM_DESIGN,level=k,walk="both",group="stairs")
            s=Shape()
            half_y=(p.step_finish+p.step_north)/2
            points = [(p.cx,p.cy,lo),(lower,p.cy,lo),(lower,p.step_start-.50,lo)]
            low_tread = (mid-lo)/STAIR_COUNT
            high_tread = (hi-mid)/STAIR_COUNT
            for j in range(STAIR_COUNT):
                low_y=p.step_start+(j+.5)*STAIR_TREAD
                high_y=p.step_finish-(j+.5)*STAIR_TREAD
                low_z=lo+(j+1)*low_tread
                high_z=mid+(j+1)*high_tread
                points.append((lower,low_y,low_z))
                for x0,x1,tread_y,tread_z in [(low_l,low_r,low_y,low_z),(up_l,up_r,high_y,high_z)]:
                    t=Shape().box(x0+.038,x1-.038,tread_y-.038,tread_y+.038,tread_z,tread_z+.007,"trim")
                    s.append(t)
                m.stair_checks.extend([
                    {"kind":"tread","id":f"{low_id}-{j+1}","component":low_id,
                     "xyz":m.world(lower,low_y,low_z)},
                    {"kind":"tread","id":f"{high_id}-{j+1}","component":high_id,
                     "xyz":m.world(upper,high_y,high_z)},
                ])
            points.extend([(lower,half_y,mid),(upper,half_y,mid)])
            points.extend((upper,p.step_finish-(j+.5)*STAIR_TREAD,mid+(j+1)*high_tread)
                          for j in range(STAIR_COUNT))
            points.extend([(upper,p.step_start-.44,hi),(upper,p.cy,hi),(p.cx,p.cy,hi)])
            m.path(f"{name}-L{k+1}-to-L{k+2}",k+1,points,.33)
            m.add(f"{name}-L{k+1}-tread-edgings","trim",s,col,sources=ROOM_DESIGN,level=k,group="stairs")
            railing=Shape()
            dy=.12
            for x in (low_l+.035,low_r-.037):
                rail_segment(railing,x,p.step_start+dy,lo+low_tread,x,p.step_finish-dy,mid)
            for x in (up_l+.037,up_r-.035):
                rail_segment(railing,x,p.step_finish-dy,mid+high_tread,x,p.step_start+dy,hi)
            rail_segment(railing,low_l+.036,p.step_finish,mid,low_l+.036,p.step_north-.055,mid)
            rail_segment(railing,up_r-.036,p.step_finish,mid,up_r-.036,p.step_north-.055,mid)
            rail_segment(railing,low_l+.036,p.step_north-.055,mid,up_r-.036,p.step_north-.055,mid)
            m.add(f"{name}-L{k+1}-flight-rails","guardrail",railing,col,sources=ROOM_DESIGN,
                  level=k,walk="obstacle",group="stairs")
        for k,z in enumerate(LEVELS[1:],1):
            col=m.level(k)
            guard=Shape()
            for x in (centre-STAIR_HALF_OPENING-.028,centre+STAIR_HALF_OPENING+.028):
                rail_segment(guard,x,p.step_start+.025,z,x,p.step_north+.02,z)
            rail_segment(guard,centre-STAIR_HALF_OPENING-.028,p.step_north+.024,z,
                         centre+STAIR_HALF_OPENING+.028,p.step_north+.024,z)
            if k==3:
                rail_segment(guard,centre-STAIR_HALF_OPENING-.028,p.step_start-.018,z,centre-.045,p.step_start-.018,z)
            m.add(f"{name}-L{k+1}-floor-edge-rails","guardrail",guard,col,sources=ROOM_DESIGN,
                  level=k,walk="obstacle",group="stairs")

