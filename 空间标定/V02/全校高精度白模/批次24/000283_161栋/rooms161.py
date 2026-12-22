"""Editable furnishings, true doorways and private suites for Building 161."""
from __future__ import annotations

import math
from geom161 import Form, rail, rect_grid
from bathroom161 import make_bathroom

ROOM_SOURCES=("S161-fees","S161-room","S161-fit")


def wall(m,cid,along,cross,z0,z1,cutouts=(),axis="XZ",mat="wall",role="wall",**props):
    form=rect_grid((*along,z0,z1),cutouts,*cross,axis,mat)
    return m.add(cid,role,form,walk="obstacle",**props)


def framed_opening(m,cid,along,depth,z0,z1,level,axis="XZ",gap=0.052,
                   pane=True,state="inferred",sources=("S161-fit",),feature=None):
    a,b=along
    d=(depth[0]+depth[1])/2
    d0,d1=d-.043,d+.043
    f=Form()
    glass=Form()

    def box(form,x0,x1,y0,y1,lo,hi,mat):
        if axis=="YZ":
            form.box(y0,y1,x0,x1,lo,hi,mat)
        else:
            form.box(x0,x1,y0,y1,lo,hi,mat)

    box(f,a,a+gap,d0,d1,z0,z1,"frame")
    box(f,b-gap,b,d0,d1,z0,z1,"frame")
    box(f,a+gap,b-gap,d0,d1,z0,z0+(gap if pane else .012),"frame")
    box(f,a+gap,b-gap,d0,d1,z1-gap,z1,"frame")
    if pane:
        mid=(a+b)/2
        if b-a>.93:
            box(f,mid-gap/2,mid+gap/2,d0,d1,z0+gap,z1-gap,"frame")
            panels=((a+gap,mid-gap/2),(mid+gap/2,b-gap))
        else:
            panels=((a+gap,b-gap),)
        for left,right in panels:
            box(glass,left,right,d-.012,d+.012,z0+gap,z1-gap,"glass")
    m.add(cid,"window" if pane else "door",f,level=level,group="Openings",sources=sources,
          state=state,walk="obstacle",feature=feature)
    if pane:
        m.add(cid+"-PANE","glazing",glass,level=level,group="Openings",sources=sources,
              state=state,walk="obstacle",feature="fixed_glazing")


def open_internal_leaf(m,cid,centre,y,z,width,sign,level,feature="room_open_door",
                       sources=("S161-fit",)):
    a,b=centre-width/2,centre+width/2
    f=Form()
    for x0,x1 in ((a,a+.048),(b-.048,b)):
        f.box(x0,x1,y-.104,y+.104,z,z+2.14,"frame")
    f.box(a+.048,b-.048,y-.093,y+.093,z+2.092,z+2.14,"frame")
    d0,d1=sorted((y+sign*.11,y+sign*(width-.02)))
    f.box(b-.061,b-.021,d0,d1,z+.016,z+2.075,"wood")
    handle_y=y+sign*(width-.16)
    f.cylinder((b-.10,handle_y,z+1.00),(b+.035,handle_y,z+1.00),.017,"metal",8)
    return m.add(cid,"door",f,level=level,group="Openings",
                 walk="obstacle",sources=sources,feature=feature)


def beveled_panel(form,x0,x1,y0,y1,z0,z1,mat,chamfer=.055):
    d=min(chamfer,(x1-x0)*.19,(y1-y0)*.19)
    form.prism(((x0+d,y0),(x1-d,y0),(x1,y0+d),(x1,y1-d),
                (x1-d,y1),(x0+d,y1),(x0,y1-d),(x0,y0+d)),z0,z1,mat)


def chair(form,x,y,z,turn=0):
    if turn:
        fn=lambda a,b,c,d:pivot_y(x,y,a,b,c,d)
    else:
        fn=lambda a,b,c,d:(x+a,x+b,y+c,y+d)
    for a,b in ((-.218,-.178),(.178,.218)):
        for c,d in ((-.225,-.185),(.185,.225)):
            form.box(*fn(a,b,c,d),z,z+.455,"wood")
    form.box(*fn(-.229,.229,-.221,.211),z+.425,z+.472,"wood")
    form.box(*fn(-.216,.216,-.218,-.171),z+.61,z+.832,"wood")
    for q0,q1 in ((-.202,-.167),(.167,.202)):
        form.box(*fn(q0,q1,-.217,-.173),z+.44,z+.83,"wood")


def pivot_y(x,y,a,b,c,d):
    return x+a,x+b,y-d,y-c


def suite(m,lid,z,top,x0,x1,side,number,accessible=False):
    rid=f"{lid}-{side}-{number}"
    sign=1 if side=="N" else -1
    hall=10.65 if side=="N" else 8.50
    d_glass=6.95
    outside=8.50
    d_door=0.
    x_door=x1-.89
    clear=1.13 if accessible else .98
    z_balcony=z
    role_state="documented" if lid in {"L4","L5","L6","L7","L8"} else "inferred"
    v=lambda d:hall+sign*d
    bounds_y=lambda a,b:tuple(sorted((v(a),v(b))))
    area=[x0,x1,*bounds_y(0,d_glass)]
    room_sources=("S161-fees","S161-levels","S161-fit") if role_state=="documented" else ROOM_SOURCES
    m.room(rid,lid,"Accessible dormitory suite" if accessible else "Single doctoral dormitory",
           "dormitory",area,role_state,room_sources)
    bath=rid+"-BATH"
    balk=rid+"-BALCONY"
    dw=2.02 if accessible else 1.76
    bath_walldepth=2.45
    m.room(bath,lid,"Private bathroom","bathroom",[x0+.13,x0+dw,*bounds_y(.1,bath_walldepth)],
           sources=("S161-fees","S161-fit"))
    m.room(balk,lid,"Private service balcony","balcony",[x0,x1,*bounds_y(d_glass,outside)],
           sources=("S161-fees","S161-room","S161-fit"))
    hall_cid=rid+"-HALL-WALL"
    wall(m,hall_cid,(x0,x1),bounds_y(-.102,.102),z,top,[(x_door-clear/2,x_door+clear/2,z,z+2.14)],
         level=lid,group="Room partitions",sources=("S161-fees","S161-fit"))
    open_internal_leaf(m,rid+"-ENTRY",x_door,hall,z,clear,sign,lid,sources=("S161-fit",))
    m.aperture(rid+"-ENTRY",hall_cid,(x_door,hall-.24,z),(x_door,hall+.24,z),z+.5,z+1.62)
    m.route(rid+"-ENTRY",lid,[(x_door,v(-.55),z),(x_door,v(-.12),z),
                             (x_door,v(.25),z),(x_door,v(.53),z)],.23)

    plumb=Form()
    plumb.box(x0+.104,x0+.143,*bounds_y(.08,bath_walldepth+.056),z,top,"wall")
    plumb.box(x0+.143,x0+dw+.055,*bounds_y(bath_walldepth-.04,bath_walldepth+.062),z,top,"wall")
    m.add(rid+"-BATH-CHASE","wall",plumb,level=lid,group="Room partitions",walk="obstacle")
    b_d=1.36
    b_w=1.0 if accessible else .83
    bcid=rid+"-BATH-OPEN-WALL"
    d0,d1=bounds_y(b_d-b_w/2,b_d+b_w/2)
    wall(m,bcid,bounds_y(.102,bath_walldepth-.047),(x0+dw-.045,x0+dw+.055),z,top,
         [(d0,d1,z,z+2.08)],axis="YZ",level=lid,group="Room partitions")
    ff=Form()
    xb=x0+dw
    for ya,yb in ((d0,d0+.039),(d1-.039,d1)):
        ff.box(xb-.059,xb+.068,ya,yb,z,z+2.08,"frame")
    ff.box(xb-.06,xb+.068,d0+.039,d1-.039,z+2.035,z+2.08,"frame")
    ff.box(xb+.13,xb+.20,d1+.026,d1+.820,z+.012,z+2.03,"wood")
    ff.box(xb+.115,xb+.205,d1+.710,d1+.743,z+.95,z+.985,"metal")
    m.add(rid+"-BATH-POCKET-DOOR","door",ff,level=lid,group="Openings",walk="obstacle",
          feature="room_open_door")
    m.route(rid+"-BATH-ACCESS",lid,[(xb+.24,v(b_d),z),(xb+.045,v(b_d),z),(xb-.22,v(b_d),z)],.18)
    m.aperture(rid+"-BATH-APERTURE",bcid,(xb-.23,v(b_d),z),(xb+.22,v(b_d),z),z+.48,z+1.59)

    window_centre=(x0+x1)/2
    panel_w=min(x1-x0-.50,3.15)
    ea,eb=window_centre-panel_w/2,window_centre+panel_w/2
    vy=v(d_glass)
    doorwall=rid+"-BALCONY-WALL"
    wall(m,doorwall,(x0,x1),(vy-.12,vy+.12),z,top,
         [(ea,eb,z,z+2.42)],mat="brick",level=lid,group="Facade walls",sources=ROOM_SOURCES,
         feature="balcony_reveal")
    framed_opening(m,rid+"-SLIDER-FRAME",(ea,eb),(vy-.072,vy+.072),z,z+2.42,lid,
                   pane=False,sources=ROOM_SOURCES,feature="balcony_sliding_frame")
    fixed=Form()
    glass=Form()
    mid=(ea+eb)/2
    for off in (-.031,.033):
        y=vy+off
        p0,p1=mid-.024,eb-.054
        fixed.box(p0,p0+.05,y-.018,y+.018,z+.047,z+2.364,"frame")
        fixed.box(p1-.038,p1,y-.018,y+.018,z+.047,z+2.364,"frame")
        fixed.box(p0+.05,p1-.038,y-.018,y+.018,z+.046,z+.096,"frame")
        fixed.box(p0+.05,p1-.038,y-.018,y+.018,z+2.316,z+2.366,"frame")
        glass.box(p0+.05,p1-.038,y-.006,y+.006,z+.096,z+2.316,"glass")
    m.add(rid+"-SLIDING-LEAVES","door",fixed,level=lid,group="Openings",walk="obstacle",
          sources=ROOM_SOURCES,feature="balcony_sliding_frame")
    m.add(rid+"-SLIDING-PANES","glazing",glass,level=lid,group="Openings",
          walk="obstacle",sources=ROOM_SOURCES,feature="fixed_glazing")
    curtain=Form()
    hanger=v(d_glass-.144)
    curtain.cylinder((ea-.048,hanger,z+2.54),(eb+.068,hanger,z+2.54),.018,"metal",10)
    for l,r in ((ea-.097,ea+.114),(eb-.132,eb+.102)):
        strip=[(l+(r-l)*i/15,hanger+math.sin(i*math.tau/4)*.035) for i in range(16)]
        thickness_path=strip+[(x,y+.011) for x,y in reversed(strip)]
        curtain.prism(thickness_path,z+.122,z+2.533,"fabric")
        curtain.box(l-.023,l+.055,min(vy,hanger),max(vy,hanger),z+2.52,z+2.56,"metal")
    m.add(rid+"-CURTAIN-TRACK","furniture",curtain,level=lid,group="Beds and furnishings",room=rid,
          sources=ROOM_SOURCES,feature="balcony_sliding_curtains")
    ox=(ea+mid)/2
    m.route(rid+"-BALCONY-ACCESS",lid,[(ox,v(d_glass-.26),z),(ox,vy,z),
                                      (ox,v(d_glass+.38),z_balcony)],.20)
    m.aperture(rid+"-BALCONY-APERTURE",doorwall,(ox,vy-.26,z),(ox,vy+.26,z),z+.52,z+1.64)

    f=Form()
    left=x0+.245
    right=left+(1.35 if accessible else 1.04)
    lo,hi=bounds_y(2.84,5.05)
    for xx in (left+.07,right-.12):
        for yy in (lo+.095,hi-.155):
            f.box(xx,xx+.06,yy,yy+.06,z,z+.31,"wood")
    f.box(left,right,lo,hi,z+.252,z+.379,"wood")
    for dy,dz0,dz1 in ((.09,.38,.63),(.073,.642,.885),(.062,.893,1.125)):
        hy0,hy1=bounds_y(5.05-dy,5.05)
        beveled_panel(f,left-.02,right+.02,hy0,hy1,z+dz0,z+dz1,"wood",.021)
    beveled_panel(f,left+.02,right-.02,lo+.03,hi-.041,z+.378,z+.56,"fabric")
    beveled_panel(f,left+.12,right-.11,*bounds_y(4.53,4.89),z+.554,z+.662,"porcelain",.085)
    beveled_panel(f,left+.028,right-.021,*bounds_y(2.875,4.39),z+.552,z+.581,"fabric",.036)
    m.add(rid+"-BED","furniture",f,level=lid,group="Beds and furnishings",room=rid,
          sources=ROOM_SOURCES,feature="low_bed",state="photo_estimated" if accessible else "inferred",
          walk="obstacle")

    f=Form()
    da,db=x1-1.61,x1-.18
    ya,yb=bounds_y(4.97,5.54)
    f.box(da,db,ya,yb,z+.718,z+.765,"wood")
    for a0,a1 in ((da,da+.041),(db-.043,db)):
        f.box(a0,a1,ya+.034,yb-.028,z,z+.726,"wood")
    f.box(da+.042,da+.511,ya+.033,yb-.056,z+.478,z+.708,"wood")
    f.box(da+.12,da+.40,yb-.054,yb-.031,z+.627,z+.657,"metal")
    f.box(da+.22,da+.74,*bounds_y(5.13,5.46),z+.765,z+.80,"equipment")
    f.box(db-.34,db-.14,*bounds_y(5.09,5.39),z+.766,z+.811,"porcelain")
    chair(f,(da+db)/2+.11,v(4.48),z,turn=side=="S")
    m.add(rid+"-DESK-CHAIR","furniture",f,level=lid,group="Beds and furnishings",room=rid,
          sources=("S161-fees","S161-fit"),feature="writing_desk",walk="obstacle")

    f=Form()
    xw0,xw1=x1-.72,x1-.14
    wy0,wy1=bounds_y(1.05,2.18)
    f.box(xw0,xw1,wy0,wy1,z,z+.09,"wood")
    f.box(xw0+.028,xw1,wy0,wy1,z+.09,z+2.16,"wood")
    ym=(wy0+wy1)/2
    for a,b in ((wy0+.012,ym-.006),(ym+.006,wy1-.012)):
        f.box(xw0,xw0+.028,a,b,z+.092,z+2.13,"wood")
        f.cylinder((xw0-.026,(a+b)/2,z+1.04),(xw0-.026,(a+b)/2,z+1.20),.015,"metal",8)
    m.add(rid+"-WARDROBE","furniture",f,level=lid,group="Beds and furnishings",room=rid,
          sources=ROOM_SOURCES,feature="wardrobe",walk="obstacle")

    f=Form()
    xac=right-.33
    yac=v(6.78)
    f.box(xac-.52,xac+.52,yac-.11,yac+.12,top-.60,top-.29,"equipment")
    f.box(xac-.45,xac+.45,yac-.122,yac+.126,top-.549,top-.506,"frame")
    for p in ("left","right"):
        xx=xac-.38 if p=="left" else xac+.38
        f.box(xx-.06,xx+.06,*bounds_y(6.79,6.95),top-.58,top-.31,"metal")
    fc=(window_centre,v(3.9))
    f.cylinder((*fc,top),(*fc,top-.34),.031,"metal",10)
    f.cylinder((*fc,top-.365),(*fc,top-.32),.13,"equipment",10)
    for i in range(3):
        p=math.tau*i/3
        f.beam((fc[0]+.12*math.cos(p),fc[1]+.12*math.sin(p),top-.355),
               (fc[0]+.59*math.cos(p+.12),fc[1]+.59*math.sin(p+.12),top-.358),.124,.018,"equipment")
    m.add(rid+"-ROOM-SERVICES","equipment",f,level=lid,group="Services",room=rid,
          sources=("S161-fees","S161-fit"),feature="room_air_conditioning")

    make_bathroom(m,lid,bath,x0,z,hall,sign,dw,accessible)

    f=Form()
    guard_y=v(outside-.11)
    f.box(x0+.085,x1-.085,guard_y-.105,guard_y+.105,z_balcony,z_balcony+.145,"brick_detail")
    rail(f,[(x0+.13,guard_y,z_balcony+.145),(x1-.13,guard_y,z_balcony+.145)],z_balcony,
         bar_spacing=.15,leg_height=.94)
    m.add(balk+"-GUARD","fixture",f,level=lid,group="Balcony construction",room=balk,
          walk="obstacle",sources=ROOM_SOURCES,feature="balcony_vertical_rails")
    f=Form()
    c0,c1=x1-.80,x1-.197
    by0,by1=bounds_y(7.40,7.87)
    f.box(c0,c1,by0,by1,z_balcony,z_balcony+.745,"wood")
    f.box(c0-.016,c1+.018,by0-.025,by1+.025,z_balcony+.745,z_balcony+.81,"porcelain")
    f.ring(((c0+c1)/2,(by0+by1)/2,z_balcony+.819),(0,0,1),.166,.129,.044,"porcelain",16)
    f.cylinder((c1-.079,v(7.62),z_balcony+.809),(c1-.079,v(7.62),z_balcony+1.033),.013,"metal",10)
    m.add(balk+"-SERVICE-SINK","fixture",f,level=lid,group="Plumbing",room=balk,
          walk="obstacle",sources=("S161-fees","S161-fit"),feature="balcony_washstand")
    f=Form()
    acx=x0+.47
    acy=v(7.64)
    for xx in (acx-.23,acx+.23):
        f.beam((xx,vy,top-.78),(xx,acy+.15*sign,top-.78),.04,.06,"metal")
        f.beam((xx,vy,top-1.11),(xx,acy+.12*sign,top-.78),.038,.042,"metal")
    f.box(acx-.33,acx+.33,acy-.16,acy+.16,top-.75,top-.299,"equipment")
    p_y=acy+.165*sign
    f.ring((acx,p_y,top-.526),(0,sign,0),.162,.142,.018,"metal",15)
    for i in range(4):
        a=math.tau*i/4
        f.beam((acx,p_y,top-.526),(acx+.127*math.cos(a),p_y,top-.526+.127*math.sin(a)),
               .036,.015,"metal")
    m.add(balk+"-CONDENSER","equipment",f,level=lid,group="Services",room=balk,
          sources=("S161-fees","S161-fit"),feature="bracket_air_conditioning")


def commons(m,lid,z,top,rid,x0,x1,y0,y1,side,kind,hall_door=True):
    use={
        "study":("Study room","study"),
        "laundry":("Laundry and utility room","laundry"),
        "equipment":("Electrical service room","plant"),
        "janitor":("Housekeeping supply room","storage"),
        "bike":("Cycle and parcel room","storage"),
        "lounge":("Common room","assembly"),
        "desk":("Residence service desk","reception"),
    }
    name,typ=use[kind]
    m.room(rid,lid,name,typ,[x0,x1,y0,y1])
    y_face=y0 if side=="N" else y1
    sgn=1 if side=="N" else -1
    centre=(x0+x1)/2
    span=min(1.10,x1-x0-.30)
    if hall_door:
        wall(m,rid+"-HALL-WALL",(x0,x1),(y_face-.096,y_face+.096),z,top,
             [(centre-span/2,centre+span/2,z,z+2.14)],level=lid,group="Room partitions")
        open_internal_leaf(m,rid+"-STAFF-DOOR",centre,y_face,z,span,sgn,lid)
        m.route(rid+"-ENTRY",lid,[(centre,y_face-.37*sgn,z),(centre,y_face,z),
                                 (centre,y_face+.31*sgn,z)],.22)
        m.aperture(rid+"-ENTRY",rid+"-HALL-WALL",(centre,y_face-.28,z),
                   (centre,y_face+.28,z),z+.6,z+1.53)
    f=Form()
    depth=y1-y0
    end=y_face+sgn*(depth-1.05)
    w=min(x1-x0,10)
    if kind in {"study","lounge","desk"}:
        desk_n=1 if kind=="desk" else min(3,max(1,math.floor(w/3.3)))
        for j in range(desk_n):
            x=centre + (j-(desk_n-1)/2)*2.12
            left,right=x-.68,x+.68
            f.box(left,right,end-.32,end+.32,z+.713,z+.763,"wood")
            for xx in (left+.035,right-.085):
                for yy in (end-.29,end+.219):
                    f.box(xx,xx+.038,yy,yy+.038,z,z+.713,"wood")
            chair(f,x,end-.69*sgn,z,turn=side=="S")
            f.box(x-.18,x+.22,end-.125,end+.19,z+.763,z+.786,"equipment")
            if kind!="desk":
                chair(f,x,end+.67*sgn,z,turn=side=="N")
        if kind=="lounge":
            cs=x0+.43
            f.box(cs,cs+.86,end-.66,end+.58,z,z+.40,"wood")
            f.box(cs,cs+.88,end-.661,end+.57,z+.40,z+.478,"fabric")
            f.box(cs,cs+.14,end-.67,end+.57,z+.476,z+.91,"fabric")
    else:
        n=max(1,min(4,math.floor(w/1.22)))
        for j in range(n):
            cx=centre+(j-(n-1)/2)*1.06
            if kind=="laundry":
                f.box(cx-.382,cx+.382,end-.34,end+.34,z,z+.92,"equipment")
                f.ring((cx,end-.352*sgn,z+.49),(0,-sgn,0),.276,.198,.036,"metal")
                f.cylinder((cx,end-.349*sgn,z+.489),(cx,end-.375*sgn,z+.489),.198,"glass",16)
                f.box(cx-.293,cx+.21,end-.357,end-.309,z+.805,z+.876,"frame")
            elif kind=="bike":
                for dx in (-.385,.380):
                    f.beam((cx+dx,end-.37,z),(cx+dx,end-.37,z+.76),.035,.035,"metal")
                    f.beam((cx+dx,end+.38,z),(cx+dx,end+.38,z+.76),.035,.035,"metal")
                    f.beam((cx+dx,end-.37,z+.754),(cx+dx,end+.38,z+.754),.035,.035,"metal")
                f.beam((cx-.38,end-.10,z+.37),(cx+.38,end-.10,z+.37),.037,.037,"metal")
            else:
                f.box(cx-.39,cx+.39,end-.27,end+.27,z,z+.07,"trim")
                f.box(cx-.40,cx+.40,end-.29,end+.29,z+.07,z+1.78,"equipment")
                if kind=="equipment":
                    f.box(cx-.30,cx+.28,end-.296,end-.277,z+1.14,z+1.53,"frame")
                    f.cylinder((cx+.22,end,z+1.78),(cx+.22,end,top-.1),.036,"metal",10)
                else:
                    for k in (.42,.80,1.18,1.55):
                        f.box(cx-.36,cx+.31,end-.333,end-.279,z+k,z+k+.036,"trim")
    m.add(rid+"-FIXTURE","equipment" if kind in {"laundry","equipment","bike","janitor"} else "furniture",
          f,level=lid,group="Common area furnishings",room=rid,walk="obstacle",
          feature=f"common_{kind}")

