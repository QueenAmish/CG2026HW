"""Elevator geometry and the roof structures of Building 161."""
from __future__ import annotations

import math
from geom161 import Form
from facade161 import ROOF
from rooms161 import framed_opening,wall


def lift_bank(m,lid,z,top,shafts,roof=False):
    if roof:
        rid="RF-MACHINERY-CORE"
        m.room(rid,lid,"Elevator and roof maintenance","plant",[58.1,72.6,2.5,18.1])
    else:
        rid=lid+"-LIFT-LOBBY"
        m.room(rid,lid,"Elevator hall","lift_lobby",[55.6,74.5,10.65,16.61],
               sources=("S161-fees","S161-fit"))
    pieces=Form()
    for j,(a,b,v0,v1) in enumerate(shafts):
        c=(a+b)/2
        wall(m,f"{lid}-LIFT-{j+1}-ENTRANCE",(a,b),(v0-.12,v0+.12),z,top,
             [] if roof else [(c-.72,c+.72,z,z+2.22)],level=lid,group="Central circulation",
             mat="masonry",feature="elevator_shaft_walls")
        for idx,x in enumerate((a,b)):
            wall(m,f"{lid}-LIFT-{j+1}-SIDE-{idx}",(v0+.12,v1+.01),(x-.125,x+.125),z,top,
                 axis="YZ",level=lid,group="Central circulation",mat="masonry",feature="elevator_shaft_walls")
        wall(m,f"{lid}-LIFT-{j+1}-BACK",(a,b),(v1-.116,v1+.113),z,top,
             level=lid,group="Central circulation",mat="masonry",feature="elevator_shaft_walls")
        if roof:
            pieces.box(c-.81,c+.81,v0+.13,v1-.15,z,z+.42,"masonry")
            pieces.box(c-.69,c+.69,v0+.43,v0+1.57,z+.42,z+1.11,"equipment")
            pieces.cylinder((c-.48,v0+.95,z+1.11),(c+.49,v0+.95,z+1.11),.158,"metal",14)
            continue
        for left,right in ((c-.69,c-.006),(c+.006,c+.69)):
            pieces.box(left,right,v0-.042,v0+.04,z+.006,z+2.166,"metal")
        pieces.box(c-.766,c-.69,v0-.176,v0+.033,z,z+2.255,"frame")
        pieces.box(c+.69,c+.766,v0-.176,v0+.033,z,z+2.255,"frame")
        pieces.box(c-.695,c+.695,v0-.166,v0+.031,z+2.17,z+2.256,"frame")
        pieces.box(c+.93,c+1.04,v0-.153,v0-.095,z+.93,z+1.18,"metal")
        pieces.cylinder((c+.987,v0-.150,z+1.04),(c+.987,v0-.166,z+1.04),.023,"trim",10)
        if lid=="L1":
            pieces.box(a+.165,b-.165,v0+.105,v1-.149,z-.085,z,"floor")
            pieces.box(a+.15,a+.185,v0+.11,v1-.155,z,z+2.30,"metal")
            pieces.box(b-.185,b-.15,v0+.11,v1-.155,z,z+2.30,"metal")
            pieces.box(a+.185,b-.185,v1-.169,v1-.135,z,z+2.30,"metal")
    m.add(f"{lid}-ELEVATORS","equipment",pieces,level=lid,group="Central circulation",
          sources=("S161-fees","S161-fit"),room=rid,walk="obstacle",feature="elevator_equipment")


def roof(m,z,length,width,shafts):
    cfg=m.design["roof"]
    rid="RF-DECK"
    m.room(rid,"RF","Roof equipment and maintenance deck","plant",[0,length,0,width],sources=ROOF)
    parapet,guard=Form(),Form()
    parapet.box(-.117,length+.114,-.112,.205,z,z+.412,"trim")
    parapet.box(-.117,length+.114,width-.207,width+.114,z,z+.412,"trim")
    parapet.box(-.112,.209,.205,width-.207,z,z+.412,"trim")
    parapet.box(length-.208,length+.112,.205,width-.207,z,z+.412,"trim")
    for a,b in [((.10,.095),(length-.15,.095)),((.10,width-.10),(length-.15,width-.10)),
                ((.10,.095),(.10,width-.10)),((length-.15,.095),(length-.15,width-.10))]:
        count=math.ceil(math.dist(a,b)/2.03)
        for i in range(count):
            t0,t1=i/count,(i+1)/count
            def pt(t,h):
                return (a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,z+h)
            guard.beam(pt(t0,.977),pt(t1,.977),.039,.039,"equipment")
            guard.beam(pt(t0,.474),pt(t1,.474),.026,.025,"metal")
            guard.beam(pt(t0,.402),pt(t0,.997),.036,.036,"equipment")
            for q in (.245,.50,.755):
                t=t0+q/count
                guard.beam(pt(t,.427),pt(t,.967),.014,.014,"metal")
    m.add("RF-PERIMETER-PARAPET","roof",parapet,level="RF",group="Roof perimeter",
          sources=ROOF,state="photo_estimated",walk="obstacle",feature="roof_cap")
    m.add("RF-PERIMETER-RAIL","railing",guard,level="RF",group="Roof perimeter",
          sources=ROOF,state="photo_estimated",walk="obstacle",feature="roof_visible_guard")

    for key,spec,y0,y1,top in (
        ("WEST",cfg["west_headhouse_x"],11.40,18.74,z+2.54),
        ("EAST",cfg["east_headhouse_x"],11.40,18.74,z+2.61),
        ("CENTRAL",cfg["central_overrun_x"],2.5,18.1,z+3.10)):
        a,b=spec
        door_y=7.15 if key=="CENTRAL" else 14.36
        r=f"RF-{key}-HEADHOUSE"
        m.room(r,"RF",f"{key.title()} roof access","plant",[a,b,y0,y1],sources=ROOF)
        for face,v in (("N",y1),("S",y0)):
            p0,p1=a+1.15,min(b-1.15,a+3.0)
            cut=[(p0,p1,z+1.47,z+2.13)] if face=="N" else []
            wall(m,r+"-"+face,(a,b),(v-.107,v+.107),z,top-.12,cut,mat="brick",level="RF",
                 group="Roof structures",sources=ROOF,state="photo_estimated",feature="roof_headhouse_walls")
            if cut:
                framed_opening(m,r+"-LOUVER",(p0,p1),(v-.067,v+.067),z+1.47,z+2.13,"RF",
                               sources=ROOF,feature="roof_service_windows")
        for face,u in (("W",a),("E",b)):
            d=(door_y-.64,door_y+.64,z,z+2.10)
            cuts=[d] if face=="W" else []
            wall(m,r+"-"+face,(y0+.11,y1-.11),(u-.127,u+.127),z,top-.12,cuts,
                 axis="YZ",mat="brick",level="RF",group="Roof structures",sources=ROOF,
                 state="photo_estimated",feature="roof_headhouse_walls")
            if cuts:
                framed_opening(m,r+"-DOOR",d[:2],(u-.064,u+.07),d[2],d[3],"RF",axis="YZ",
                               pane=False,sources=ROOF,feature="roof_access_openings")
                m.aperture(r+"-DOOR",r+"-W",(u-.35,door_y,z),(u+.35,door_y,z),z+.57,z+1.67)
        m.box(r+"-ROOF","roof",a-.096,b+.096,y0-.109,y1+.106,top-.144,top,"trim",
              level="RF",group="Roof structures",sources=ROOF,state="photo_estimated",
              feature="roof_headhouse_roof")
        units=Form()
        ux=a+1.22 if key=="CENTRAL" else a+.59
        v=y1-.71
        units.box(ux,ux+.81,v-.32,v+.318,z,z+.08,"masonry")
        units.box(ux+.058,ux+.752,v-.266,v+.273,z+.08,z+.876,"equipment")
        units.cylinder((ux+.48,v+.07,z+.876),(ux+.48,v+.07,z+1.69),.084,"metal",12)
        m.add(r+"-PANEL","equipment",units,level="RF",group="Roof structures",room=r,
              feature="roof_service_support")
    lift_bank(m,"RF",z,z+2.88,shafts,roof=True)
    for wing,tx0,tx1,n in (("WEST",9.2,55.02,11),("EAST",75.0,112.4,9)):
        machines,frames,pipes,collectors=Form(),Form(),Form(),Form()
        v=12.20
        for i in range(n):
            x=tx0+(tx1-tx0)*i/n
            if 14.2<x<24.30 or 95.80<x<107.00:
                continue
            machines.box(x-.609,x+.609,v-.53,v+.617,z,z+.123,"masonry")
            for xx in (x-.42,x+.42):
                for yy in (v-.389,v+.499):
                    frames.beam((xx,yy,z+.12),(xx,yy,z+.746),.043,.046,"metal")
                frames.beam((xx,v-.49,z+.746),(xx,v+.68,z+.746),.048,.046,"metal")
            base=z+.746
            hood=[(x+.59*math.cos(math.pi-k*math.pi/12),
                   base+.463*math.sin(math.pi-k*math.pi/12)) for k in range(13)]
            machines.prism(hood,v-.52,v+.61,"equipment",axis="Y")
            machines.box(x-.56,x+.56,v-.53,v+.622,base-.031,base+.026,"trim")
            pipes.cylinder((x+.44,v+.64,z+.64),(x+.44,v+.98,z+.64),.027,"metal",10)
            pipes.cylinder((x+.44,v+.96,z+.64),(x+.44,v+.96,z+.45),.027,"metal",10)
        pipe_spans=((9.24,13.9),(24.18,54.98)) if wing=="WEST" else ((75.2,95.88),(106.83,112.41))
        for x0,x1 in pipe_spans:
            pipes.cylinder((x0,v+.96,z+.449),(x1,v+.96,z+.449),.044,"metal",12)
        for i in range(11):
            x=tx0+1.2+(tx1-tx0-3.4)*i/10
            for j in (0,1):
                y=3.46+j*1.21
                for q in (-.77,.77):
                    xx=x+q
                    collectors.beam((xx,y,z),(xx,y,z+.36),.048,.04,"metal")
                    collectors.beam((xx,y+.94,z),(xx,y+.94,z+.72),.045,.041,"metal")
                    collectors.beam((xx,y,z+.360),(xx,y+.94,z+.722),.041,.043,"metal")
                collectors.beam((x,y,z+.366),(x,y+.94,z+.726),1.61,.05,"collector")
                collectors.beam((x-.79,y,z+.393),(x+.79,y,z+.393),.039,.041,"trim")
        for name,form,feature in (("HEAT-PUMP-MODULES",machines,"roof_heat_water_rows"),
                                  ("PLANT-FIXING-FRAME",frames,"roof_heat_water_rows"),
                                  ("HEADER-PIPE",pipes,"roof_heat_water_rows"),
                                  ("TILTED-COLLECTORS",collectors,"roof_tilted_collectors")):
            m.add("RF-"+wing+"-"+name,"equipment",form,level="RF",group="Roof plant",room=rid,
                  sources=ROOF,state="photo_estimated",feature=feature)
    terminals=Form()
    for x in (2.3,4.7,7.1,26.0,29.7,91.3,109.2,113.7,117.3,119.3):
        for yy in (8.82,10.32):
            terminals.box(x-.369,x+.369,yy-.307,yy+.307,z,z+.111,"masonry")
            terminals.cylinder((x,yy,z+.111),(x,yy,z+.512),.204,"metal",14)
            terminals.cylinder((x,yy,z+.509),(x,yy,z+.589),.291,"equipment",14)
    for x in (61.2,67.45):
        top=z+3.10
        terminals.box(x-.82,x+.82,16.52,17.61,top,top+.238,"masonry")
        terminals.box(x-.684,x+.685,16.63,17.49,top+.235,top+.72,"equipment")
    m.add("RF-EXHAUST-AND-OVERRUN","equipment",terminals,level="RF",group="Roof plant",room=rid,
          sources=ROOF,state="photo_estimated",feature="roof_terminal_caps")

