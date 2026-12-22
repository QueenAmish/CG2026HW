"""259 entrance, hotel rooms, kitchen and dining fixtures."""
from __future__ import annotations

import math

from zijing_geometry import SOURCES


def add_room(build, key, name, use, center, source=None):
    matching = [
        ob["component_id"] for ob in build.mesh.objects.values()
        if ob.get("room_id") == key and ob.get("role") in {"furniture", "equipment"}
    ]
    build.rooms.append({
        "id": key, "level": f"L{build.level}", "name": name, "use": use,
        "state": "inferred", "source_ids": source or ["ZJ-DESIGN-INTERIOR"],
        "center_xyz": list(build.xyz(center)),
        "fixture_ids": matching,
    })


class Furnish:
    def __init__(self, build, key, source=None):
        self.build=build
        self.mesh=build.mesh
        self.key=key
        self.source=source
        self.z=build.base

    def box(self,name,rect,low,high,paint="wood",role="furniture",bevel=.015,walk=None):
        a,b,c,d=rect
        return self.mesh.box(
            self.key+"-"+name,a,c,b,d,self.z+low,self.z+high,paint,role,
            room=self.key,source=self.source,bevel=bevel,walk=walk,
        )

    def disc(self,name,x,y,low,high,r,paint="trim",role="furniture",walk=None):
        return self.mesh.disc(self.key+"-"+name,x,y,self.z+low,self.z+high,r,paint,role,
                              room=self.key,source=self.source,walk=walk)

    def ellipsoid(self,name,point,dims,paint="plaster",role="furniture"):
        x,y,h=point
        return self.mesh.ellipse(self.key+"-"+name,(x,y,self.z+h),dims,paint,role,
                                 room=self.key,source=self.source)

    def chord(self,name,a,b,width,height,paint,role="furniture",walk=None):
        x,y,z=a
        xx,yy,zz=b
        return self.mesh.beam(self.key+"-"+name,(x,y,self.z+z),(xx,yy,self.z+zz),width,height,
                              paint,role,room=self.key,source=self.source,walk=walk)

    def table(self,name,x,y,r,chair_count=8,setting=True):
        self.disc(f"{name}-pedestal",x,y,0,.73,.16,"wood")
        self.disc(f"{name}-foot",x,y,.015,.09,r*.49,"wood")
        self.disc(f"{name}-top",x,y,.70,.76,r,"cloth",walk="obstacle")
        if setting:
            self.disc(f"{name}-turntable",x,y,.765,.805,r*.52,"trim")
        for i in range(chair_count):
            a=2*math.pi*i/chair_count
            dx,dy=math.cos(a),math.sin(a)
            cx,cy=x+(r+.25)*dx,y+(r+.25)*dy
            self.chair(f"{name}-chair-{i+1}",cx,cy,-dx,-dy)
            if setting:
                self.disc(f"{name}-plate-{i+1}",x+(r-.18)*dx,y+(r-.18)*dy,.761,.786,.100,"linen")
                gx=x+(r-.26)*dx-.13*dy
                gy=y+(r-.26)*dy+.13*dx
                self.disc(f"{name}-cup-{i+1}",gx,gy,.761,.84,.030,"trim")

    def chair(self,name,x,y,dx,dy,seat=.47,cloth=True):
        height=seat
        l=(x-.22*dx,y-.22*dy,height)
        r=(x+.22*dx,y+.22*dy,height)
        mat="cloth" if cloth else "wood"
        self.chord(name+"-seat",l,r,.44,.075,mat)
        for i,j in ((1,1),(1,-1),(-1,1),(-1,-1)):
            xx=x+i*.168*dx-j*.156*dy
            yy=y+i*.168*dy+j*.156*dx
            self.disc(name+f"-leg-{i}-{j}",xx,yy,0,height-.035,.024,"wood")
        point=(x-.195*dx,y-.195*dy)
        self.chord(name+"-back",(point[0],point[1],height+.04),(point[0]-.032*dx,point[1]-.032*dy,1.02),
                   .425,.052,mat)
        if cloth:
            self.chord(name+"-back-crest",(point[0]+.15*dy,point[1]-.15*dx,.97),
                       (point[0]-.15*dy,point[1]+.15*dx,.97),.040,.052,"cloth")

    def sofa(self,name,rect,back="north"):
        a,b,c,d=rect
        self.box(name+"-plinth",(a+.06,b+.08,c-.06,d-.08),0,.24,"wood")
        self.box(name+"-upholstery",rect,.18,.41,"cloth",bevel=.050)
        where=(a,b,c,b+.16) if back=="south" else (a,d-.16,c,d)
        self.box(name+"-back",where,.35,.91,"cloth",bevel=.065)
        self.box(name+"-arm-a",(a,b,a+.14,d),.38,.65,"cloth",bevel=.050)
        self.box(name+"-arm-b",(c-.14,b,c,d),.38,.65,"cloth",bevel=.050)
        for i in range(3):
            x0=a+.15+(c-a-.30)/3*i
            x1=x0+(c-a-.30)/3-.018
            self.box(name+f"-cushion-{i}",(x0,b+.15,x1,d-.17),.395,.465,"linen",bevel=.038)

    def locker(self,name,x0,x1,y0,y1,height=1.9):
        self.box(name+"-case",(x0,y0,x1,y1),0,height,"wood")
        mid=(x0+x1)*.5
        for i,(a,b) in enumerate(((x0+.035,mid-.014),(mid+.014,x1-.035))):
            self.box(name+f"-panel-{i}",(a,y0-.02,b,y0+.015),.07,height-.045,"cloth",bevel=.006)
            self.box(name+f"-knob-{i}",(b-.070,y0-.047,b-.037,y0-.016),height*.50,height*.50+.11,"metal",bevel=.005)

    def worktop(self,name,rect,appliance=False):
        a,b,c,d=rect
        metal="appliance" if appliance else "wood"
        for i,(x,y) in enumerate(((a+.065,b+.055),(c-.065,b+.055),(a+.065,d-.055),(c-.065,d-.055))):
            self.disc(f"{name}-leg-{i}",x,y,0,.86,.031,metal)
        self.box(name+"-undershelf",(a+.032,b+.038,c-.032,d-.038),.19,.24,metal)
        self.box(name+"-worktop",rect,.83,.90,metal,walk="obstacle")
        if appliance:
            self.box(name+"-splash",(a,d-.05,c,d),.90,1.08,metal)

    def sink(self,name,x,y,r=.28):
        self.box(name+"-vanity-case",(x-r-.045,y-r-.04,x+r+.045,y+r+.06),0,.795,"wood","equipment",bevel=.025)
        self.box(name+"-counter",(x-r-.09,y-r-.10,x+r+.09,y+r+.10),.76,.88,"trim","equipment")
        for i,(a,b,c,d) in enumerate([
            (x-r,y-r,x+r,y-r+.034),(x-r,y+r-.034,x+r,y+r),
            (x-r,y-r+.034,x-r+.034,y+r-.034),(x+r-.034,y-r+.034,x+r,y+r-.034),
        ]):
            self.box(name+f"-rim-{i}",(a,b,c,d),.88,.920,"metal","equipment",bevel=.006)
        self.ellipsoid(name+"-bowl",(x,y,.861),(2*r-.08,2*r-.08,.12),"appliance","equipment")
        self.disc(name+"-mixer",x,y+r-.075,.884,1.095,.023,"metal","equipment")
        self.chord(name+"-spout",(x,y+r-.073,1.075),(x,y+r-.21,1.075),.038,.037,"metal","equipment")

    def toilet(self,name,x,y):
        self.ellipsoid(name+"-base",(x,y,.18),(.39,.53,.36),"trim","equipment")
        self.ellipsoid(name+"-bowl",(x,y-.035,.36),(.43,.59,.19),"trim","equipment")
        self.ellipsoid(name+"-seat",(x,y-.070,.454),(.37,.46,.040),"stone","equipment")
        self.box(name+"-tank",(x-.185,y+.15,x+.185,y+.305),.29,.70,"trim","equipment",bevel=.047)

    def shelf(self,name,x0,x1,y0,y1):
        for i,(x,y) in enumerate(((x0+.04,y0+.04),(x1-.04,y0+.04),(x0+.04,y1-.04),(x1-.04,y1-.04))):
            self.disc(f"{name}-post-{i}",x,y,0,1.78,.028,"metal","equipment")
        for i,h in enumerate((.19,.57,1.0,1.45,1.77)):
            self.box(f"{name}-shelf-{i}",(x0,y0,x1,y1),h,h+.035,"appliance","equipment")
            if i<4:
                for n in range(3):
                    x=x0+.06+n*(x1-x0-.04)/3
                    self.box(f"{name}-bin-{i}-{n}",(x,y0+.08,min(x+.22,x1-.055),y0+.34),h+.04,h+.20,
                             "cloth","equipment",bevel=.014)


def room_band(build,key,a,b,face,kind="twin"):
    """Room envelopes follow the local facade axes and mirrored bathroom access."""
    base=build.base
    side=1 if face=="south" else -1
    facade=0.0 if face=="south" else 11.78
    hall_dist=5.24 if side==1 else 4.67
    wall=facade+side*hall_dist
    room_src=SOURCES["rooms"]
    depth=lambda d: facade+side*d
    furnished=Furnish(build,key,room_src)
    def rect(u0,d0,u1,d1):
        y0,y1=sorted((depth(d0),depth(d1)))
        return u0,y0,u1,y1
    def pt(x,d,z=base):
        return (x,depth(d),z)

    door_center=a+.94
    build.inner_wall(key+"-door-wall","u",a,b,wall,[(door_center-.42,door_center+.42,2.11)])
    build.mesh.swing_door(key+"-entry","u",door_center-.42,door_center+.42,wall,base,direction=-side,
                          source=room_src,room=key)
    bath_x=b-1.63
    bath_low=hall_dist-2.08
    bath_break=depth(bath_low)
    bath_door=depth(bath_low+.53)
    d0,d1=sorted((depth(bath_low),depth(hall_dist-.06)))
    build.inner_wall(key+"-bath-end","u",bath_x+.055,b-.06,bath_break)
    build.inner_wall(key+"-bath-open","v",d0,d1,bath_x,[(bath_door-.355,bath_door+.355,2.04)])
    bath_key=key+"-WC"
    build.mesh.swing_door(bath_key+"-door","v",bath_door-.355,bath_door+.355,bath_x,base,height=2.04,
                          direction=1,hinge="left" if side==1 else "right",source=room_src,room=bath_key)
    bath=Furnish(build,bath_key,room_src)
    bath.sink("vanity",b-.68,depth(hall_dist-.40),.225)
    bath.toilet("toilet",b-.55,depth(bath_low+1.02))
    bath.box("shower-tray",rect(b-.93,bath_low+.105,b-.15,bath_low+.68),.018,.089,"trim","equipment")
    bath.box("shower-fixed-screen",rect(b-.955,bath_low+.10,b-.93,bath_low+.52),.083,1.86,
             "glass","equipment",bevel=.006)
    bath.disc("shower-valve",b-.21,depth(bath_low+.28),.95,1.01,.039,"metal","equipment")
    bath.chord("shower-feed",(b-.18,depth(bath_low+.24),.96),(b-.18,depth(bath_low+.24),2.0),
               .028,.028,"metal","equipment")
    bath.chord("shower-arm",(b-.18,depth(bath_low+.24),1.993),(b-.38,depth(bath_low+.24),1.993),
               .028,.028,"metal","equipment")
    bath.disc("shower-rose",b-.38,depth(bath_low+.24),1.97,2.011,.102,"metal","equipment")
    bath.box("mirror",rect(b-.99,hall_dist-.083,b-.36,hall_dist-.044),1.22,1.92,"glass","equipment")
    add_room(build,bath_key,"客房卫浴","bathroom",pt(b-.65,bath_low+1.04),room_src)

    low,high=(.54,2.58) if side==1 else (.54,2.50)
    if kind=="king":
        width=1.73
        centers=[(a+b)*.5+.08]
    else:
        width=1.12
        centers=[a+1.03,b-1.03]
    for i,c in enumerate(centers):
        bat=rect(c-width/2,low,c+width/2,high)
        furnished.box(f"bed-{i+1}-base",bat,.035,.35,"wood",bevel=.040)
        furnished.box(f"bed-{i+1}-mattress",bat,.344,.59,"linen",bevel=.062)
        furnished.box(f"bed-{i+1}-head",rect(c-width/2-.05,low-.105,c+width/2+.05,low+.035),
                      .10,1.04,"wood",bevel=.030)
        furnished.box(f"bed-{i+1}-duvet",rect(c-width/2+.006,low+.33,c+width/2-.006,high-.021),
                      .568,.655,"trim",bevel=.045)
        for j in range(2 if kind=="king" else 1):
            cx=c+(.38*(j*2-1) if kind=="king" else 0)
            furnished.ellipsoid(f"bed-{i+1}-pillow-{j}",pt(cx,low+.276,.654),(.63,.36,.145),"linen")
        furnished.box(f"bed-{i+1}-runner",rect(c-width/2+.024,high-.42,c+width/2-.024,high-.13),
                      .654,.675,"cloth",bevel=.008)
    bedside=(a+b)*.5 if kind!="king" else a+.65
    furnished.box("nightstand",rect(bedside-.21,low+.03,bedside+.21,low+.49),0,.48,"wood")
    furnished.disc("lamp-base",bedside,depth(low+.24),.48,.51,.093,"metal")
    furnished.disc("lamp-stand",bedside,depth(low+.24),.51,.78,.018,"metal")
    furnished.mesh.tube(f"{key}-lamp-shade",pt(bedside,low+.24,.71),pt(bedside,low+.24,.905),
                        .14,"light","furniture",radius_top=.095,room=key,source=room_src)
    desk_x=a+.12
    furnished.box("writing-desk",rect(desk_x,hall_dist-1.33,desk_x+.45,hall_dist-.32),.73,.79,"wood",bevel=.018)
    for i,d0 in enumerate((hall_dist-1.30,hall_dist-.40)):
        furnished.box(f"writing-desk-side-{i}",rect(desk_x+.04,d0,desk_x+.41,d0+.065),.015,.74,"wood")
    furnished.box("writing-desk-drawer",rect(desk_x+.045,hall_dist-1.29,desk_x+.45,hall_dist-.91),.59,.735,"wood")
    furnished.chair("writing-chair",a+.48,depth(hall_dist-.68),-1,0,seat=.44,cloth=False)
    furnished.box("wardrobe",rect(a+1.27,hall_dist-.59,a+2.04,hall_dist-.15),.01,1.87,"wood")
    furnished.box("wardrobe-seam",rect(a+1.64,hall_dist-.614,a+1.666,hall_dist-.59),.14,1.77,"stone")
    tv_x=a+.42 if kind=="king" else a+.27
    furnished.box("screen",rect(tv_x,hall_dist-1.075,tv_x+.055,hall_dist-.58),1.12,1.46,"dark","equipment")
    furnished.box("screen-wall-bracket",rect(a+.04,hall_dist-.91,tv_x+.016,hall_dist-.80),
                  1.235,1.335,"metal","equipment",bevel=.009)
    ceiling=build.top-base
    furnished.disc("ceiling-light",a+(b-a)*.50,depth(2.65),ceiling-.13,ceiling-.08,.27,"light","equipment")
    add_room(build,key, "大床客房" if kind=="king" else "标准双床客房","lodging",
             pt((a+b)*.5,2.2),room_src)
    door_end=pt(door_center,hall_dist-.43)
    free_depth=hall_dist-.95
    point_inner=pt(door_center,free_depth)
    pivot=pt(bath_x-.31,free_depth)
    bed_access=a+.82 if kind=="king" else (a+b)*.5
    narrow=side==1 and b-a<3.95 and kind!="king"
    foot_depth=2.88 if narrow else free_depth
    room_approach=[(door_center,6.18,base),door_end,point_inner]
    if narrow:
        room_approach.append(pt(door_center,foot_depth))
    room_approach.extend([pt(bed_access,foot_depth),pt(bed_access,1.65)])
    build.path(key+"-room-entry",room_approach,.20)
    build.path(bath_key+"-entry",[point_inner,pivot,(bath_x-.31,bath_door,base),
                                  (bath_x+.25,bath_door,base)],.155)


def stage_fixtures(build,key,x0,x1,y0,y1):
    f=Furnish(build,key,SOURCES["dining"])
    z=build.base
    f.box("portable-stage",(x0,y0,x1,y1),0,.24,"wood","equipment",bevel=.025)
    f.box("stage-nosing",(x0-.04,y0-.08,x1+.04,y0+.015),.165,.244,"trim","equipment")
    f.box("stage-step",((x0+x1)/2-.7,y0-.37,(x0+x1)/2+.7,y0+.01),0,.12,"stone","equipment")
    f.box("presentation-wall",(x0+.1,y1-.26,x1-.1,y1-.09),.24,2.5,"stone","equipment")
    f.box("presentation-screen",(x0+1.05,y1-.30,x1-1.05,y1-.265),.85,2.27,"linen","equipment")
    for i,x in enumerate([x0+.35,x1-.35]):
        f.box(f"speaker-{i}",(x-.15,y1-.62,x+.15,y1-.30),.36,1.10,"dark","equipment")
        f.disc(f"speaker-post-{i}",x,y1-.47,.24,.40,.035,"metal","equipment")
    f.box("presenter-base",(x0+.60,y0+.52,x0+1.12,y0+.95),.24,1.28,"wood","equipment")
    f.box("presenter-top",(x0+.56,y0+.49,x0+1.16,y0+.99),1.24,1.31,"trim","equipment")


def banquet(build):
    key="L1-BANQUET"
    f=Furnish(build,key,SOURCES["dining"])
    for row,y in enumerate((18.96,22.84,26.88,30.19)):
        for c,x in enumerate((33.25,37.97)):
            f.table(f"round-{row+1}-{c+1}",x,y,.83,8)
    stage_fixtures(build,key,31.80,39.70,32.00,34.63)
    f.box("meal-service-console",(31.13,25.12,31.65,27.85),.13,.94,"wood")
    for n,x in enumerate((31.48,39.80)):
        for i,y in enumerate((19.8,24.35,28.99)):
            f.box(f"hall-column-base-{n}-{i}",(x-.22,y-.26,x+.22,y+.26),0,.21,"stone","finish")
            f.box(f"hall-column-shaft-{n}-{i}",(x-.15,y-.19,x+.15,y+.19),.20,3.43,"plaster","finish",bevel=.023)
            f.box(f"hall-column-top-{n}-{i}",(x-.20,y-.23,x+.20,y+.23),3.36,3.575,"trim","finish")
    for i,x in enumerate((31.5,39.79)):
        f.box(f"light-cove-{i}",(x-.25,17.42,x+.25,34.89),3.39,3.53,"trim","finish")
        near=x+(.28 if i==0 else -.28)
        f.box(f"light-wash-{i}",(near-.07,17.42,near+.07,34.89),3.49,3.52,"light","finish")
    wall_fins={31.018:(18.65,21.89,25.15,28.57,32.02),
               40.144:(18.47,20.12,21.65,24.51,26.10,28.02,31.02,32.53)}
    for x,positions in wall_fins.items():
        for i,y in enumerate(positions):
            f.box(f"vertical-screen-{x}-{i}",(x-.058,y-.040,x+.058,y+.040),.98,3.05,"wood","finish")
    for i,y in enumerate((19.54,24.32,29.12)):
        f.box(f"ceiling-tray-{i}",(33.72,y-1.22,37.65,y+1.22),3.52,3.62,"stone","finish")
        f.box(f"ceiling-tray-inner-{i}",(33.94,y-1.00,37.43,y+1.00),3.49,3.529,"light","finish")
        f.disc(f"chandelier-post-{i}",35.67,y,3.11,3.53,.032,"metal","equipment")
        f.disc(f"chandelier-ring-{i}",35.67,y,2.94,3.11,.32,"wood","equipment")
        for n in range(7):
            a=2*math.pi*n/7
            f.ellipsoid(f"chandelier-lamp-{i}-{n}",(35.67+.23*math.cos(a),y+.23*math.sin(a),2.94),
                        (.105,.105,.18),"linen","equipment")
    add_room(build,key,"一层宴会厅","assembly",(35.7,26.2,build.base),SOURCES["dining"])


def reception(build):
    f=Furnish(build,"L1-LOBBY",SOURCES["lobby"])
    f.box("desk",(2.04,.59,5.06,1.46),0,1.02,"wood",walk="obstacle")
    f.box("desk-top",(2.02,.53,5.10,1.53),.96,1.08,"trim",bevel=.025)
    for i,x in enumerate((2.54,3.37,4.20)):
        f.box(f"desk-stone-panel-{i}",(x-.32,1.457,x+.31,1.50),.22,.86,"stone",bevel=.016)
        f.box(f"check-in-screen-{i}",(x-.17,.72,x+.17,.78),1.12,1.40,"dark","equipment")
        f.box(f"check-in-base-{i}",(x-.10,.69,x+.10,.94),1.07,1.12,"metal","equipment")
    f.sofa("waiting-sofa",(1.10,9.33,4.22,10.22))
    f.sofa("second-sofa",(4.42,9.34,6.53,10.22))
    f.box("coffee-table",(2.04,8.38,3.54,8.97),.10,.53,"wood",bevel=.045)
    f.box("coffee-table-glass",(1.99,8.34,3.58,9.01),.51,.55,"glass",bevel=.015)
    f.ellipsoid("flower-vase",(2.85,8.65,.69),(.23,.23,.28),"stone")
    f.box("wall-feature",(1.18,10.71,4.54,10.77),1.29,2.36,"stone","finish")
    f.box("wall-feature-panel",(1.28,10.669,4.44,10.724),1.38,2.27,"linen","finish")
    f.disc("ceiling-boss",4.07,5.81,3.36,3.59,.43,"trim","equipment")
    f.disc("ceiling-fixture",4.07,5.81,3.19,3.42,.25,"light","equipment")
    for x in (1.5,6.75):
        for y in (3.0,5.8,8.6):
            f.box(f"perimeter-trim-{x}-{y}",(x-.22,y-.99,x+.22,y+.99),3.49,3.66,"trim","finish")
    add_room(build,"L1-LOBBY","接待门厅和候座","lobby",(4.3,6.4,build.base),SOURCES["lobby"])


def support_room(build,key,name,use,box,kind):
    a,b,c,d=box
    f=Furnish(build,key,["ZJ-DESIGN-INTERIOR","ZJ-RESTAURANT-L1"] if kind in {"kitchen","prep","wash"} else None)
    if kind=="kitchen":
        f.worktop("island",(a+1.12,b+1.62,c-1.17,b+2.59),True)
        f.worktop("cookline",(a+.38,d-1.05,c-.45,d-.21),True)
        for i in range(5):
            x=a+.92+(c-a-1.65)*i/4
            f.disc(f"hob-{i}",x,d-.67,.91,.976,.157,"dark","equipment")
        f.box("extractor-cowl",(a+.39,d-1.16,c-.44,d-.22),2.01,2.40,"appliance","equipment")
        f.box("extractor-riser",(a+1.42,d-.88,a+2.28,d-.43),2.36,3.12,"metal","equipment")
        for i,x in enumerate((a+.81,a+1.75)):
            f.sink(f"prep-sink-{i}",x,b+.55,.23)
    elif kind=="prep":
        f.worktop("preparation",(a+.10,d-1.05,c-.27,d-.28),True)
        f.worktop("assembly",(a+1.27,b+1.61,c-1.2,b+2.36),True)
        f.sink("wash-produce",a+.75,d-1.52,.25)
        f.shelf("smallwares",c-.72,c-.18,b+.22,b+1.85)
    elif kind=="wash":
        f.worktop("sorting",(a+.24,d-1.08,c-.33,d-.33),True)
        for i,x in enumerate((a+.67,a+1.45,a+2.23)):
            f.sink(f"wash-{i}",x,d-1.50,.27)
        f.box("dishwasher",(c-1.31,d-1.19,c-.22,d-.29),.045,1.19,"appliance","equipment")
        f.shelf("plate-drain",a+.20,a+.85,b+2.13,b+3.73)
    elif kind=="public_wc":
        f.toilet("wc-a",c-.67,d-.80)
        f.sink("wc-basin",a+.67,d-.70,.22)
        f.box("partial-partition",(c-1.27,d-1.38,c-1.17,d-.24),0,2.0,"stone","finish")
    elif kind=="meeting":
        cy=(b+d)/2
        f.worktop("meeting-table",(a+1.28,cy-.55,c-1.30,cy+.56))
        for i in range(5):
            xx=a+1.65+(c-a-3.30)*i/4
            f.chair(f"meeting-chair-N-{i}",xx,cy+.83,0,-1,cloth=False)
            f.chair(f"meeting-chair-S-{i}",xx,cy-.82,0,1,cloth=False)
        f.box("meeting-screen",(a+.175,cy-1.09,a+.26,cy+1.10),1.15,2.52,"dark","equipment")
    elif kind=="private_dining":
        x,y=(a+c)*.5,(b+d)*.5
        radius=min(.85,(d-b-1.67)*.49,(c-a-1.2)*.48)
        f.table("round-table",x,y,radius,6)
        if c-a>3.5:
            f.box("sideboard",(a+.23,d-.56,a+1.51,d-.23),.02,.87,"wood")
    elif kind=="office":
        f.worktop("reception-admin",(a+.51,d-1.07,c-.48,d-.22))
        f.chair("admin-chair",a+.90,d-1.23,0,1,cloth=False)
        f.box("small-screen",(a+.82,d-.78,a+1.23,d-.69),.89,1.30,"dark","equipment")
    else:
        if kind=="store" and d-b<3.0:
            f.shelf("tall-store",a+.13,c-.13,b+.17,b+.71)
        else:
            f.shelf("tall-store",a+.13,c-.13,d-.70,d-.15)
        if c-a>3.2 and d-b>3.2:
            f.shelf("lower-store",c-.82,c-.17,b+.18,b+1.58)
        if kind=="linen":
            f.box("linen-trolley",(a+.33,d-1.52,a+.93,d-.77),.11,.90,"cloth","equipment")
    add_room(build,key,name,use,((a+c)*.5,(b+d)*.5,build.base),f.source)
