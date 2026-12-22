"""Physical fixtures for the documented shop types and inferred apartments."""

from sewing_assembly import sewing_parts
from white_mesh import Geometry


def counter(geo, x, y, w, d, z, height=.93):
    geo.box(x+.05,x+w-.05,y+.045,y+d-.045,z,z+.11)
    geo.chamfer_box(x+.02,x+w-.02,y+.02,y+d-.02,z+.11,z+height-.059,.014)
    geo.chamfer_box(x,x+w,y,y+d,z+height-.059,z+height,.023)
    for i in range(1,3):
        u=x+w*(i-.5)/2
        geo.tube((u-.09,y-.016,z+.66),(u+.09,y-.016,z+.66),.011)


def table(geo,x,y,w,d,z,h=.76):
    for xx in (x+.05,x+w-.05):
        for yy in (y+.05,y+d-.05):
            geo.box(xx-.027,xx+.027,yy-.027,yy+.027,z,z+h-.032)
    geo.chamfer_box(x,x+w,y,y+d,z+h-.032,z+h,.021)


def chair(geo,x,y,z,turn=False):
    for u in (x+.035,x+.415):
        for v in (y+.03,y+.41):
            geo.tube((u,v,z),(u,v,z+.437),.015)
    geo.chamfer_box(x,x+.45,y,y+.45,z+.433,z+.478,.025)
    v=y+.074 if turn else y+.371
    for u in (x+.052,x+.398):
        geo.tube((u,v,z+.455),(u,v,z+.83),.016)
    geo.chamfer_box(x+.045,x+.405,v-.033,v+.033,z+.665,z+.83,.024)


def shelving(geo,x,y,w,d,z,shelves=4,goods=True):
    for xx in (x+.027,x+w-.027):
        for yy in (y+.022,y+d-.022):
            geo.box(xx-.022,xx+.022,yy-.022,yy+.022,z,z+1.93)
    for i in range(shelves):
        h=.21 + 1.66 * i / shelves
        geo.chamfer_box(x,x+w,y,y+d,z+h,z+h+.034,.013)
        if goods:
            for j in range(int(w/.16)):
                a=x+.063+j*.144
                b=y+.055+(.035 if j%2 else 0)
                size=.107+(j%4)*.008
                ht=.16+.022*((i+j)%4)
                if (i+j)%5 == 2:
                    geo.tube((a+size/2,b+.059,z+h+.034),(a+size/2,b+.059,z+h+.034+ht),size*.42,12)
                else:
                    geo.chamfer_box(a,a+size,b,b+.118,z+h+.034,z+h+.034+ht,.009)


def sofa(geo,x,y,z):
    for xx in (x+.07,x+1.66):
        for yy in (y+.07,y+.69):
            geo.tube((xx,yy,z),(xx,yy,z+.13),.032)
    geo.chamfer_box(x,x+1.73,y,y+.78,z+.11,z+.37,.05)
    geo.chamfer_box(x,x+1.73,y+.62,y+.83,z+.32,z+.85,.073)
    for xx in (x+.16,x+.90):
        geo.chamfer_box(xx,xx+.68,y+.023,y+.64,z+.36,z+.52,.065)
    for xx in (x,x+1.55):
        geo.chamfer_box(xx,xx+.18,y+.04,y+.71,z+.33,z+.63,.043)


def asset(builder, room, stem, g, role="furniture", mat="furniture", evidence=None):
    name = room["id"] + "-" + stem
    builder.create(name,g,role,mat,walk="obstacle",room=room["id"],fixture=stem,src=evidence)
    room["fixture_ids"].append(name)


def living(builder,room,bounds,z,kind):
    x0,y0,x1,y1=bounds
    if kind == "bath":
        vanity, sanitary = Geometry(), Geometry()
        counter(vanity,x0+.16,y0+.46,.65,1.44,z,.89)
        vanity.chamfer_box(x0+.16,x0+.82,y0+.51,y0+1.85,z+.892,z+.951,.055)
        vanity.box(x0+.07,x0+.121,y0+.57,y0+1.80,z+1.05,z+1.74)
        vanity.tube((x0+.43,y0+1.67,z+.94),(x0+.43,y0+1.67,z+1.10),.018)
        vanity.tube((x0+.43,y0+1.67,z+1.10),(x0+.56,y0+1.68,z+1.10),.018)
        cx,cy=x1-.69,y0+1.16
        sanitary.tube((cx,cy,z),(cx,cy,z+.33),.17,18,.209)
        sanitary.tube((cx,cy,z+.33),(cx,cy,z+.425),.209,20,.194)
        sanitary.chamfer_box(cx-.22,cx+.22,cy+.155,cy+.47,z+.33,z+.83,.033)
        sanitary.tube((cx,cy+.36,z+.82),(cx,cy+.36,z+.845),.028,10)
        asset(builder,room,"vanity",vanity,mat="ceramic")
        asset(builder,room,"toilet",sanitary,mat="ceramic")
    elif kind in {"store", "entry"}:
        if kind == "store":
            rack=Geometry()
            shelving(rack,x0+.19,y0+.37,.39,1.59,z,goods=False)
            asset(builder,room,"service-shelves",rack)
        else:
            bench=Geometry()
            table(bench,x0+.12,y0+.85,.31,1.37,z,.46)
            asset(builder,room,"bench",bench)
    else:
        bed, desk, wardrobe, seat = Geometry(), Geometry(), Geometry(), Geometry()
        bx,by=x0+.18,y0+.62
        for xx in (bx+.068,bx+1.21):
            for yy in (by+.071,by+1.91):
                bed.box(xx-.038,xx+.038,yy-.043,yy+.043,z,z+.311)
        bed.chamfer_box(bx,bx+1.29,by,by+2.03,z+.279,z+.402,.024)
        bed.chamfer_box(bx+.032,bx+1.252,by+.036,by+1.988,z+.402,z+.559,.062)
        bed.chamfer_box(bx+.16,bx+1.13,by+1.51,by+1.90,z+.56,z+.673,.098)
        bed.chamfer_box(bx,bx+1.29,by+1.98,by+2.047,z+.15,z+.91,.018)
        wardrobe.box(bx+.10,bx+1.23,by+2.38,by+2.985,z,z+.11)
        wardrobe.chamfer_box(bx+.066,bx+1.27,by+2.36,by+3.01,z+.11,z+2.05,.021)
        for a in (bx+.55,bx+.78):
            wardrobe.tube((a,by+2.337,z+1.02),(a,by+2.337,z+1.24),.013)
        table(desk,x1-1.88,y0+.27,1.66,.62,z)
        desk.box(x1-.69,x1-.26,y0+.31,y0+.83,z+.48,z+.70)
        desk.tube((x1-.62,y0+.28,z+.60),(x1-.34,y0+.28,z+.60),.013)
        chair(seat,x1-1.08,y0+.99,z)
        asset(builder,room,"bed",bed,mat="bed")
        asset(builder,room,"desk",desk)
        asset(builder,room,"wardrobe",wardrobe)
        asset(builder,room,"chair",seat)
        sitting=Geometry()
        sofa(sitting,x0+.155,y1-1.065,z)
        asset(builder,room,"living-room-seat",sitting)
        cabinet=Geometry()
        counter(cabinet,x1-1.39,y1-1.83,1.20,.46,z,.77)
        for j in range(3):
            left=x1-1.26+j*.21
            cabinet.chamfer_box(left,left+.153,y1-1.63,y1-1.47,z+.77,z+.823+j*.017,.009)
        asset(builder,room,"living-storage",cabinet)


def lock_workbench(geo,x,y,z):
    table(geo,x,y,1.27,.55,z,.81)
    geo.chamfer_box(x+.54,x+.91,y+.15,y+.43,z+.81,z+.941,.022)
    for a in (x+.48,x+.92):
        geo.box(a,a+.061,y+.165,y+.454,z+.91,z+1.007)
    geo.tube((x+.73,y+.38,z+.887),(x+.73,y+.55,z+.887),.020)
    geo.tube((x+.628,y+.55,z+.888),(x+.83,y+.55,z+.888),.016)
    for i in range(7):
        a=x+.12+i*.149
        geo.tube((a,y+.14,z+1.19),(a,y+.18,z+1.19),.035,9)
        geo.box(a-.011,a+.011,y+.102,y+.125,z+1.088,z+1.18)
    geo.box(x+.03,x+1.22,y+.082,y+.097,z+1.06,z+1.27)
    for a in (x+.075,x+1.18):
        geo.box(a-.021,a+.021,y+.058,y+.101,z+.807,z+1.09)


def assemble_tailoring_station(builder,room,bounds,z,basis):
    x0,y0,x1,_=bounds
    source=[*basis,builder.tag+"-SEWING-REFERENCE"]
    for name,geometry,mat,mount,fixture,smooth in sewing_parts(x0+.21,y0+.55,z):
        component=room["id"]+"-"+name
        obj=builder.create(component,geometry,"furniture" if name=="sewing-table" else "equipment",mat,
                           walk="obstacle",room=room["id"],fixture=name if fixture else None,src=source)
        if mount=="sewing-table":
            obj["bearing_component_id"]=room["id"]+"-"+mount
        if not fixture:
            obj["sewing_subassembly"]=name
        if smooth:
            for face in obj.data.polygons:
                face.use_smooth=(len(face.vertices)==4)
        room["fixture_ids"].append(component)
    seat,cutting=Geometry(),Geometry()
    chair(seat,x0+.66,y0+1.24,z,True)
    table(cutting,x1-1.29,y0+1.74,1.04,.74,z,.90)
    cutting.tube((x1-1.14,y0+2.09,z+.953),(x1-.39,y0+2.09,z+.953),.053,18)
    cutting.chamfer_box(x1-1.14,x1-.38,y0+2.158,y0+2.285,z+.90,z+.934,.018)
    asset(builder,room,"sewing-seat",seat)
    asset(builder,room,"cutting-table",cutting)


def retail(builder,room,bounds,z,kind):
    x0,y0,x1,y1=bounds
    w=x1-x0
    occupation=[builder.tag+"-SHOP2024",builder.tag+"-DESIGN"]
    if kind=="boutique_stationery":
        basis=[room["usage_source_id"],builder.tag+"-DESIGN"]
        gifts,cards,register=Geometry(),Geometry(),Geometry()
        x=x1-.55
        y=y1-3.59
        shelving(gifts,x,y,.40,1.65,z,4,False)
        for i in range(4):
            low=z+.244+1.66*i/4
            for j in range(5):
                a=x+.064
                b=y+.09+j*.31
                high=low+.155+.032*((j+i)%3)
                gifts.chamfer_box(a,a+.24,b,b+.218,low,high,.014)
                gifts.chamfer_box(a-.007,a+.247,b-.009,b+.225,high-.026,high+.012,.013)
                gifts.box(a+.105,a+.134,b-.017,b+.234,high+.012,high+.017)
                gifts.box(a-.009,a+.249,b+.089,b+.118,high+.012,high+.017)
        a=x0+.20
        b=y1-3.04
        table(cards,a,b,.48,1.45,z,.81)
        for row in range(3):
            yy=b+.072+row*.459
            cards.chamfer_box(a+.039,a+.426,yy,yy+.392,z+.81,z+.868,.015)
            cards.box(a+.042,a+.102,yy+.012,yy+.372,z+.865,z+.946)
            for j in range(3):
                v=yy+.038+j*.124
                cards.chamfer_box(a+.096,a+.143,v,v+.101,z+.868,z+1.068-.025*(j%2),.005)
                cards.box(a+.190,a+.399,v+.004,v+.106,z+.868,z+.908-.006*j)
        counter(register,x0+.26,y0+.47,min(1.47,w-.36),.67,z,.939)
        u=x0+.15
        register.chamfer_box(u+.29,u+.64,y0+.707,y0+.917,z+.939,z+.977,.019)
        register.box(u+.361,u+.448,y0+.765,y0+.85,z+.977,z+1.167)
        register.chamfer_box(u+.254,u+.646,y0+.742,y0+.779,z+1.125,z+1.373,.018)
        asset(builder,room,"gift-display-rack",gifts,evidence=basis)
        asset(builder,room,"card-and-stationery-display",cards,evidence=basis)
        asset(builder,room,"boutique-checkout",register,evidence=basis)
    elif kind=="tailor":
        assemble_tailoring_station(builder,room,bounds,z,occupation)
    elif kind=="locks":
        bench,other=Geometry(),Geometry()
        lock_workbench(bench,x0+.21,y0+.55,z)
        chair(bench,x0+.66,y0+1.22,z,True)
        shelving(other,x1-.63,y0+1.73,.43,1.67,z,4,False)
        asset(builder,room,"key-workbench",bench,evidence=occupation)
        asset(builder,room,"supplies",other)
    elif kind in {"stationery","market"}:
        register, shelving_left, shelving_right = Geometry(), Geometry(), Geometry()
        counter(register,x0+.23,y1-2.48,min(2.14,w*.40),.78,z)
        u=x0+.60
        register.chamfer_box(u,u+.38,y1-2.28,y1-2.025,z+.93,z+1.04,.025)
        register.box(u+.021,u+.36,y1-2.251,y1-2.214,z+1.04,z+1.337)
        for j in range(1+(1 if kind=="market" else 0)):
            y=y0+(1.32 if kind=="market" else .45)+j*2.20
            shelving(shelving_left,x0+.25,y,min(3.05,w*.30),.64,z,4)
            shelving(shelving_right,x1-min(3.42,w*.32),y,min(3.02,w*.28),.63,z,4)
        asset(builder,room,"checkout-register",register,evidence=occupation)
        asset(builder,room,"merchandise-west",shelving_left)
        asset(builder,room,"merchandise-east",shelving_right)
        if kind=="market":
            refrigerator=Geometry()
            for j in range(3):
                x=x0+.31+j*.99
                refrigerator.chamfer_box(x,x+.96,y0+.130,y0+.70,z,z+1.98,.029)
                refrigerator.box(x+.093,x+.876,y0+.704,y0+.742,z+.36,z+1.862)
                refrigerator.tube((x+.84,y0+.781,z+.96),(x+.84,y0+.781,z+1.19),.014)
            asset(builder,room,"cold-cabinets",refrigerator,mat="ceramic")
            produce=Geometry()
            aisle=(x0+x1)*.50
            for x in (aisle-3.05,aisle+1.14):
                table(produce,x,y0+3.99,1.85,.97,z,.74)
                for i in range(3):
                    u=x+.063+i*.598
                    produce.chamfer_box(u,u+.552,y0+4.05,y0+4.88,z+.74,z+.822,.028)
                    for j in range(4):
                        a=u+.094+j*.123
                        for k in range(2):
                            v=y0+4.27+k*.27
                            produce.tube((a,v,z+.816),(a,v,z+.866),.060,12,.048)
            asset(builder,room,"produce-islands",produce)
    elif kind in {"salon","barber"}:
        salon, sink, waiting=Geometry(),Geometry(),Geometry()
        for j in range(min(6,max(1,round(w/3.9)))):
            x=x0+.32+j*1.39
            counter(salon,x,y0+.44,1.09,.42,z,.87)
            salon.chamfer_box(x+.055,x+1.035,y0+.405,y0+.441,z+1.05,z+1.79,.055)
            cx,cy=x+.56,y0+1.39
            salon.tube((cx,cy,z),(cx,cy,z+.10),.28,18)
            salon.tube((cx,cy,z+.10),(cx,cy,z+.47),.074,14)
            salon.chamfer_box(cx-.248,cx+.248,cy-.235,cy+.278,z+.468,z+.555,.037)
            salon.chamfer_box(cx-.232,cx+.232,cy+.191,cy+.277,z+.53,z+1.022,.049)
            for side in (cx-.275,cx+.275):
                salon.tube((side,cy+.09,z+.54),(side,cy+.09,z+.714),.032)
                salon.chamfer_box(side-.035,side+.035,cy-.11,cy+.26,z+.68,z+.735,.019)
        w_s=x1-.93
        sink.chamfer_box(w_s,w_s+.70,y0+2.50,y0+3.04,z,z+.73,.033)
        sink.chamfer_box(w_s-.04,w_s+.74,y0+2.44,y0+3.10,z+.73,z+.89,.064)
        sink.tube((w_s+.55,y0+2.559,z+.89),(w_s+.55,y0+2.559,z+1.011),.018)
        chair(sink,w_s+.103,y0+3.21,z,True)
        if kind=="salon":
            sofa(waiting,x1-2.13,y1-1.83,z)
            if w > 10:
                sofa(waiting,x1-4.13,y1-1.83,z)
                table(waiting,x1-3.14,y1-2.51,.79,.43,z,.52)
                counter(waiting,x1-4.12,y0+.40,1.47,.56,z,.94)
            asset(builder,room,"waiting-seats",waiting)
        asset(builder,room,"mirror-and-styling-chairs",salon,evidence=occupation)
        asset(builder,room,"wash-station",sink,mat="ceramic")
