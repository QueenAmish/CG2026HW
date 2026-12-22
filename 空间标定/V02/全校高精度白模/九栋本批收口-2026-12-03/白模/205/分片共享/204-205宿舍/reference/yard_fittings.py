"""Six-person room fittings, including the published 138 furniture sizes."""

import math
from white_mesh import Geometry, frame_opening


def furniture(variant):
    doc=variant=="138-procurement"
    length,width,height,sill=(2.05,1.,2.25,1.80) if doc else (2.03,.964,2.185,1.738)
    bed,desk,cabinet,chair=Geometry(),Geometry(),Geometry(),Geometry()
    for x in (.027,width-.027):
        for y in (.027,length-.027):
            bed.tube((x,y,0),(x,y,.021),.027,12)
            bed.tube((x,y,.018),(x,y,height),.022,12)
    for x in (.029,width-.029):
        bed.box(x-.027,x+.027,.018,length-.018,sill,sill+.045)
    for y in (.024,length-.024):
        bed.box(.014,width-.014,y-.021,y+.021,sill,sill+.045)
        bed.tube((.031,y,height-.020),(width-.032,y,height-.020),.019,12)
        bed.tube((.031,y,height-.210),(width-.032,y,height-.210),.013)
    bed.chamfer_box(.039,width-.039,.048,length-.048,sill+.045,sill+.096,.016)
    bed.chamfer_box(.067,width-.067,.076,length-.076,sill+.096,sill+.215,.041)
    bed.chamfer_box(.137,width-.137,length-.434,length-.170,sill+.213,sill+.273,.034)
    for y in (.695,length-.053):
        bed.tube((width-.029,y,sill+.044),(width-.029,y,height-.015),.015)
    for z in (height-.019,height-.19):
        bed.tube((width-.029,.694,z),(width-.029,length-.027,z),.018)
    for y in (.18,.621):
        bed.tube((width-.025,y,0),(width-.025,y,sill+.122),.0195)
    for i in range(1,7):
        z=sill*i/7.
        bed.tube((width-.025,.18,z),(width-.025,.621,z),.017)
    # The 1.98 m desk run nests below the 2.05 m documented 138 bed.
    back,width0=.093,.600
    if doc:
        start=.034
        wardrobe_len,work_len=.800,1.180
    else:
        start=.043
        wardrobe_len,work_len=.602,1.273
    join=start+wardrobe_len
    end=join+work_len
    top=.760 if doc else .739
    cabinet_top=1.795 if doc else 1.676
    cabinet.chamfer_box(back,back+width0,start,join,0,cabinet_top,.016)
    for k in range(2):
        a=start+.027+k*(wardrobe_len-.054)/2
        b=start+.027+(k+1)*(wardrobe_len-.054)/2-.009
        cabinet.chamfer_box(back+width0-.005,back+width0+.014,a,b,.081,cabinet_top-.045,.008)
        cabinet.tube((back+width0+.026,b-.065,.819),(back+width0+.026,b-.065,1.001),.011)
    desk.chamfer_box(back,back+width0,join,end,top-.028,top,.014)
    for y in (join,end-.023):
        desk.box(back,back+width0,y,y+.023,0,top-.026)
    for y in (join,end-.027):
        desk.box(back,back+.30,y,y+.027,top,cabinet_top)
    for z in (top+.38,top+.70,cabinet_top-.026):
        desk.box(back,back+.30,join,end,z,z+.026)
    for i in range(4):
        y=join+.101+i*.053
        desk.box(back+.033,back+.207,y,y+.039,top+.409,top+.592+(i%3)*.031)
    desk.chamfer_box(back+.263,back+width0-.035,end-.34,end-.036,top-.173,top-.035,.010)
    desk.tube((back+width0-.024,end-.284,top-.104),(back+width0-.024,end-.103,top-.104),.008)
    seat_w=.450 if doc else .421
    seat_h=.800 if doc else .821
    c=width+.098
    cy=(join+end)/2.
    chair.chamfer_box(c-seat_w/2,c+seat_w/2,cy-seat_w/2,cy+seat_w/2,.425,.469,.038)
    for x in (c-seat_w*.40,c+seat_w*.40):
        for y in (cy-seat_w*.40,cy+seat_w*.40):
            chair.tube((x,y,0),(x,y,.431),.018)
    for y in (cy-seat_w*.4,cy+seat_w*.4):
        chair.tube((c+seat_w*.41,y,.426),(c+seat_w*.41,y,seat_h-.023),.019)
    chair.chamfer_box(c+seat_w*.37,c+seat_w/2,cy-seat_w/2,cy+seat_w/2,seat_h-.170,seat_h,.032)
    return ((bed,"bed","bed"),(desk,"desk","furniture"),
            (cabinet,"wardrobe","furniture"),(chair,"chair","furniture"))


def placement(templates, builder, room, left,right,z, variant):
    ids=[]
    for side,anchor in ((1,left+.184),(-1,right-.184)):
        for i in range(3):
            slot=i+1+(3 if side<0 else 0)
            y=.418+i*2.137
            for item,kind,col in templates:
                mesh=Geometry()
                mesh.add_mirrored(item,lambda p:(anchor+side*p[0],y+p[1],z+p[2]),side<0)
                key=f"{room}-{kind}-{slot}"
                exact=variant=="138-procurement"
                ob=builder.create(key,mesh,"furniture",col,room=room,fixture=kind,bed_slot=slot,
                                  walk="obstacle",state="documented" if exact else "photo_estimated",
                                  src=[builder.tag+"-FIT",builder.tag+("-FURN" if exact else "-ROOM")])
                if exact:
                    ob["dimension_reference"]="2025 LG-ZHC-02 / LG-YZ-01"
                ids.append(key)
    return ids


def room_services(builder,key,x0,x1,z,ceil):
    x=(x0+x1)/2
    fan=Geometry()
    y=3.73
    fan.tube((x,y,ceil-.504),(x,y,ceil),.020)
    fan.tube((x,y,ceil-.032),(x,y,ceil),.062,14)
    fan.tube((x,y,ceil-.526),(x,y,ceil-.453),.122,18)
    for i in range(3):
        a=i*math.tau/3
        fan.prism([(x+u*math.cos(a)-v*math.sin(a),y+u*math.sin(a)+v*math.cos(a))
                   for u,v in ((.08,-.052),(.51,-.08),(.58,.012),(.51,.091),(.08,.051))],
                  ceil-.498,ceil-.480)
    fan.box(x-.61,x+.61,2.34,2.448,ceil-.056,ceil)
    fan.box(x-.60,x+.60,5.16,5.27,ceil-.056,ceil)
    condenser=Geometry()
    condenser.chamfer_box(x1-.90,x1-.15,.22,.43,ceil-.373,ceil-.094,.023)
    for j in range(6):
        z1=ceil-.342+j*.024
        condenser.box(x1-.863,x1-.184,.431,.44,z1,z1+.011)
    condenser.box(x1-.366,x1-.330,.212,.228,ceil-.490,ceil-.345)
    keys=[]
    for obj,k in ((fan,"ceiling_fan_and_lights"),(condenser,"room_ac_unit")):
        ident=key+"-"+k
        builder.create(ident,obj,"equipment","ceramic",room=key,fixture=k,
                       state="documented",src=[builder.tag+"-FIT"])
        keys.append(ident)
    return keys


def free_room(builder,key,l,r,z,c,use):
    obj=Geometry()
    if use=="reception":
        obj.chamfer_box(l+.30,l+1.32,c-3.8,c-1.7,z,z+1.08,.028)
        obj.chamfer_box(l+.28,l+1.48,c-3.84,c-1.67,z+1.055,z+1.11,.018)
        obj.box(l+.49,l+.87,c-2.84,c-2.55,z+1.111,z+1.166)
        obj.chamfer_box(l+.63,l+.72,c-3.023,c-2.416,z+1.166,z+1.518,.026)
        for y in (c-3.7,c-2.92,c-2.14):
            obj.chamfer_box(r-.75,r-.15,y,y+.66,z+.407,z+.464,.037)
            obj.chamfer_box(r-.22,r-.14,y,y+.66,z+.448,z+.825,.020)
            for xx in (r-.67,r-.22):
                for yy in (y+.059,y+.592):
                    obj.tube((xx,yy,z),(xx,yy,z+.418),.019)
        k="desk_and_waiting_seats"
    else:
        for y in (1.16,2.58,4.0):
            obj.chamfer_box(l+.28,l+1.095,y,y+1.19,z,z+(1.91 if use=="storage" else .855),.018)
            if use=="laundry":
                obj.tube((l+.699,y+.56,z+.854),(l+.699,y+.56,z+.888),.260,16)
                obj.box(l+.735,l+1.018,y+.879,y+1.118,z+.857,z+.904)
        obj.chamfer_box(r-.74,r-.19,1.02,3.66,z,z+1.61,.018)
        if use=="laundry":
            obj.tube((r-.23,2.35,z+1.61),(r-.23,2.35,z+1.799),.019)
        else:
            for row in range(4):
                obj.box(r-.76,r-.715,1.053,3.626,z+.402*row+.135,z+.402*row+.152)
        k="washers_and_storage" if use=="laundry" else "supply_lockers"
    ident=key+"-"+k
    builder.create(ident,obj,"furniture","furniture",room=key,fixture=k,walk="obstacle")
    return [ident]


def open_bowl(mesh,center,rim,radii,depth,shape,rotation=0.):
    """Build a hollow basin with an actual rim, interior and recessed bottom."""
    x,y=center
    a,b=rim
    c,d=radii
    top,bottom=depth
    rings=[[],[],[]]
    n=32
    for i in range(n):
        t=rotation+math.tau*i/n
        xx,yy=math.cos(t),math.sin(t)
        scale=max(abs(xx),abs(yy)) if shape=="rectangle" else 1.
        rings[0].append((x+a*xx/scale,y+b*yy/scale,top))
        rings[1].append((x+c*xx,y+d*yy,top-.006))
        rings[2].append((x+c*.55*xx,y+d*.55*yy,bottom))
    faces=[]
    for k in range(2):
        faces.extend((k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for i in range(n))
    faces.append(tuple(range(n*2,n*3)))
    mesh.push([p for ring in rings for p in ring],faces)


def public_wet(builder, key, x0,x1,y0,y1,z,ceiling, is_shower):
    """Build a public room with multiple actual stalls and a continuous aisle."""
    if x1-x0<3.05:
        raise ValueError("公用卫浴的通行及隔间容不下")
    partitions,basins,enamel,cubicles=Geometry(),Geometry(),Geometry(),Geometry()
    doorway=(x0+1.05,x0+2.16,z,z+2.24)
    partitions.box(x0,x0+.144,y0,y1,z,ceiling)
    partitions.box(x1-.144,x1,y0,y1,z,ceiling)
    builder.wall_bands(partitions,x0+.144,x1-.144,y0,y0+.163,z,ceiling,[doorway])
    frame_opening(partitions,doorway,y0+.042,.081,open_floor=True)
    cut_x=x1-1.03
    mid_x=(x0+.73+cut_x)/2.
    paths=[]
    pitch=(y1-y0-1.63)/4.
    first=y0+1.28
    for i in range(4):
        ya=first+i*pitch
        yb=ya+pitch
        ym=ya+pitch*.5
        partitions.box(cut_x,x1-.144,ya,ya+.045,z+.071,z+2.05)
        partitions.box(cut_x,cut_x+.058,ya,ya+.148,z+.03,z+2.066)
        partitions.box(cut_x,cut_x+.058,yb-.153,yb,z+.03,z+2.066)
        # Door panels stay against the cubicle side wall.
        cubicles.chamfer_box(cut_x+.06,cut_x+.704,yb-.102,yb-.069,z+.084,z+2.007,.004)
        if is_shower:
            xx=x1-.303
            enamel.tube((xx,ym,z+1.04),(xx,ym,z+2.087),.012)
            enamel.tube((xx,ym,z+2.087),(xx-.185,ym,z+2.087),.015)
            enamel.tube((xx-.185,ym,z+2.054),(xx-.185,ym,z+2.087),.055,16)
            enamel.chamfer_box(xx-.13,xx+.03,ym-.079,ym+.081,z,z+.012,.009)
        else:
            xx=x1-.365
            enamel.chamfer_box(xx-.227,xx+.160,ym-.171,ym+.171,z,z+.377,.041)
            open_bowl(enamel,(xx-.106,ym),(.295,.208),(.224,.149),(z+.443,z+.377),"ellipse")
            enamel.chamfer_box(xx+.049,xx+.220,ym-.21,ym+.21,z+.396,z+.779,.039)
            enamel.tube((xx+.142,ym,z+.779),(xx+.142,ym,z+.803),.027,12)
        basins.chamfer_box(x0+.175,x0+.691,ym-.374,ym+.374,z,z+.806,.042)
        open_bowl(basins,(x0+.436,ym),(.291,.396),(.210,.306),(z+.918,z+.806),"rectangle",math.pi/32.)
        for a,c in ((x0+.145,x0+.166),(x0+.705,x0+.727)):
            basins.box(a,c,ym-.396,ym+.396,z+.805,z+.913)
        for a,c in ((ym-.396,ym-.365),(ym+.365,ym+.396)):
            basins.box(x0+.165,x0+.707,a,c,z+.806,z+.915)
        basins.tube((x0+.304,ym,z+.916),(x0+.304,ym,z+1.107),.013)
        basins.tube((x0+.304,ym,z+1.107),(x0+.471,ym,z+1.107),.014)
        basins.box(x0+.157,x0+.174,ym-.385,ym+.385,z+1.114,z+1.702)
        turn=min(cut_x+.142,x1-.78)
        paths.append([(x0+1.605,y0+.84,z),(mid_x,y0+.91,z),(mid_x,ym,z),(turn,ym,z)])
    partitions.box(cut_x,x1-.144,first+4*pitch,first+4*pitch+.04,z+.071,z+2.050)
    ids=[]
    for geom,k,role,col in [(partitions,"privacy_partitions","wall","interior"),(cubicles,"cubicle_doors","door","metal"),
                            (basins,"wash_basin_bank","equipment","ceramic"),
                            (enamel,"shower_bank" if is_shower else "toilet_bank","equipment","ceramic")]:
        cid=key+"-"+k
        builder.create(cid,geom,role,col,room=key,fixture=k,walk="obstacle",src=[builder.tag+"-FIT",builder.tag+"-DESIGN"])
        ids.append(cid)
    return ids,doorway,paths
