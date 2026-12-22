"""162 栋宿舍两翼、341 实拍布置、四向构造及楼层走廊。"""
from dataclasses import dataclass
import math

from circulation162 import W,E,C
from geo162 import (AERIAL,CORRIDOR,DRAFT,LIFT_CENTERS,LIFT_STARTS,PLAN,ROOM,ROOF,SPEC,U0,U1,V0,V1,
                    MeshParts,aperture_frame,outlets,strip_open,swing_door)

@dataclass(frozen=True)
class Bay:
    side: str
    span: str
    start: float
    end: float
    kind: str

def bays_for(side):
    fac=SPEC["north_facade" if side=="N" else "south_facade"]
    out=[]
    for group,(a,A,count) in enumerate(fac["west_bay_groups"]+fac["east_bay_groups"]):
        name=("WO","WI","EI","EO")[group]
        width=(A-a)/count
        for i in range(count):
            kind="stair" if side=="S" and name=="EI" and i<2 else "room"
            out.append(Bay(side,f"{name}{i+1:02}",a+i*width,a+(i+1)*width,kind))
    for index,(a,A) in enumerate(fac["service_bays_u_m"]):
        out.append(Bay(side,("WEST","EAST")[index],a,A,"stair" if side=="N" else "service"))
    return sorted(out,key=lambda r:r.start)

NORTH=bays_for("N")
SOUTH=bays_for("S")
REFERENCE_ROOM="L3-S-EI04"
MENTOR_ROOM="L4-N-EI03"

class Suite:
    def __init__(self,side,a,A):
        self.a=a
        self.A=A
        self.center=(a+A)/2
        self.sign=1 if side=="N" else -1
        self.v=CORRIDOR[1] if side=="N" else CORRIDOR[0]
        self.depth=abs((V1 if side=="N" else V0)-self.v)
        self.balcony=self.depth-2.03

    def t(self,dist):
        return self.v+self.sign*dist

    def box(self,m,x,t,z,X,T,Z,mat):
        y,Y=sorted((self.t(t),self.t(T)))
        m.box(x,y,z,X,Y,Z,mat)

    def bounds(self,t,T):
        return sorted((self.t(t),self.t(T)))

    def rod(self,m,x,t,z,X,T,Z,diam,mat,sides=10):
        m.cylinder((x,self.t(t),z),(X,self.t(T),Z),diam/2,mat,sides)

def bed_group(m,s,x,t,z,inward):
    """One supplied timber loft bed, desk, cabinet, ladder, chair and bedding."""
    x1=x+inward*.91
    a,A=sorted((x,x1))
    T=t+2.02
    for u in (a+.04,A-.04):
        for v in (t+.042,T-.042):
            s.box(m,u-.036,v-.037,z,u+.036,v+.037,z+2.17,"wood_dark")
    s.box(m,a+.03,t+.045,z+1.65,A-.032,T-.043,z+1.762,"wood")
    s.box(m,a+.054,t+.094,z+1.76,A-.056,T-.092,z+1.892,"linen")
    s.box(m,a+.09,t+.17,z+1.89,A-.088,t+.56,z+1.962,"linen")
    for t0,T0 in ((t+.065,t+.12),(T-.12,T-.065)):
        s.box(m,a+.05,t0,z+1.73,A-.05,T0,z+2.025,"wood_dark")
    q=x1
    s.box(m,q-.032,t+.12,z+2.023,q+.032,t+1.53,z+2.085,"wood_dark")
    for k in range(5):
        pos=t+.17+.27*k
        s.box(m,q-.025,pos,z+1.781,q+.025,pos+.045,z+2.024,"wood_dark")
    s.box(m,q-.037,t+1.52,z,q+.037,t+1.59,z+2.07,"wood_dark")
    s.box(m,q-.037,T-.09,z,q+.037,T-.024,z+2.08,"wood_dark")
    for j in range(5):
        h=z+.34+.29*j
        s.box(m,q-.052,t+1.55,h,q+.052,T-.04,h+.047,"wood")
    shelf_x=sorted((x+inward*.065,x+inward*.44))
    desk_x=sorted((x+inward*.067,x+inward*.70))
    for ht in (.774,1.13,1.45):
        e=desk_x if ht<.8 else shelf_x
        s.box(m,e[0],t+.21,z+ht,e[1],t+1.34,z+ht+.039,"wood")
    for v0 in (t+.20,t+1.29):
        s.box(m,desk_x[0],v0,z+.12,desk_x[1],v0+.04,z+1.60,"wood")
    c0,c1=sorted((x+inward*.08,x+inward*.64))
    s.box(m,c0,t+1.37,z+.06,c1,t+1.83,z+1.58,"wood")
    xface=x+inward*.65
    s.box(m,xface-.013,t+1.39,z+.14,xface+.013,t+1.81,z+1.55,"wood_dark")
    s.rod(m,xface+inward*.03,t+1.47,z+.79,xface+inward*.03,t+1.47,z+.98,.022,"hardware")
    chair_x=x+inward*1.04
    chair_t=t+.82
    s.box(m,chair_x-.22,chair_t-.20,z+.431,chair_x+.22,chair_t+.20,z+.485,"wood")
    for u in (chair_x-.177,chair_x+.177):
        for v in (chair_t-.164,chair_t+.164):
            s.box(m,u-.025,v-.025,z,u+.025,v+.025,z+.44,"wood_dark")
    back=chair_x+inward*.186
    s.box(m,back-.024,chair_t-.196,z+.47,back+.023,chair_t+.196,z+.82,"wood")
    lamp_x=x+inward*.36
    s.rod(m,lamp_x,t+.37,z+.816,lamp_x,t+.37,z+1.08,.019,"hardware")
    s.box(m,lamp_x-.12,t+.32,z+1.075,lamp_x+.095,t+.47,z+1.115,"lamp")

def shower_kit(m,s,a,A,z):
    s.box(m,a+.08,1.56,z+.024,A-.09,2.10,z+.069,"tile")
    s.box(m,a+.10,2.045,z+.074,A-.12,2.095,z+2.34,"tile")
    mid=(a+A)/2
    s.rod(m,mid,2.00,z+.97,mid,2.00,z+2.04,.024,"hardware")
    s.rod(m,mid,2.00,z+2.02,mid,1.81,z+2.02,.024,"hardware")
    s.rod(m,mid,1.81,z+2.01,mid,1.81,z+2.06,.14,"hardware",12)
    for u in (mid-.09,mid+.09):
        s.rod(m,u,1.98,z+1.07,u,1.92,z+1.07,.066,"hardware")
    s.box(m,a+.105,1.73,z+.071,a+.24,1.87,z+.081,"rail")

def wash_kit(m,s,a,A,z):
    stain=(a+A)/2
    s.box(m,a+.08,1.59,z+.06,A-.12,2.13,z+.72,"linen")
    s.box(m,a+.04,1.59,z+.72,A-.08,2.13,z+.79,"tile")
    # Basin has a finite ceramic rim and lowered inner drain plane.
    s.box(m,stain-.27,1.59,z+.788,stain-.225,2.04,z+.834,"linen")
    s.box(m,stain+.235,1.59,z+.788,stain+.273,2.04,z+.834,"linen")
    s.box(m,stain-.23,1.59,z+.788,stain+.235,1.64,z+.834,"linen")
    s.box(m,stain-.23,1.99,z+.788,stain+.235,2.04,z+.834,"linen")
    s.rod(m,stain,1.963,z+.792,stain,1.963,z+.964,.034,"hardware")
    s.rod(m,stain,1.963,z+.964,stain,1.798,z+.964,.025,"hardware")
    s.box(m,stain-.27,2.075,z+1.06,stain+.27,2.10,z+1.93,"glazing_high")
    toilet_x=stain+.11
    s.rod(m,toilet_x,.59,z+.016,toilet_x,.59,z+.20,.22,"linen",12)
    rings=[(.132,.20,.168),(.200,.282,.404),(.191,.271,.442),(.145,.208,.442),(.091,.147,.259)]
    verts=[(toilet_x+rx*math.cos(j*math.tau/20),s.t(.661+ry*math.sin(j*math.tau/20)),z+h)
           for rx,ry,h in rings for j in range(20)]
    faces=[(layer*20+j, layer*20+(j+1)%20,
            (layer+1)*20+(j+1)%20,(layer+1)*20+j)
           for layer in range(len(rings)-1) for j in range(20)]
    faces.extend([tuple(range(19,-1,-1)),tuple(range(80,100))])
    if s.sign<0:
        faces=[tuple(reversed(f)) for f in faces]
    m.add(verts,faces,"linen")
    s.box(m,toilet_x-.175,.265,z+.37,toilet_x+.175,.43,z+.78,"linen")

def balcony_kit(m,s,z):
    a,A=s.a,s.A
    t=s.balcony
    s.box(m,A-.99,t+.24,z,A-.15,t+.89,z+.74,"wood")
    s.box(m,A-1.015,t+.24,z+.74,A-.11,t+.89,z+.82,"linen")
    for lo,hi in ((A-.97,A-.915),(A-.21,A-.15)):
        s.box(m,lo,t+.27,z+.815,hi,t+.87,z+.915,"linen")
    s.box(m,A-.915,t+.27,z+.815,A-.21,t+.31,z+.915,"linen")
    s.box(m,A-.915,t+.825,z+.815,A-.21,t+.87,z+.915,"linen")
    s.rod(m,A-.40,t+.32,z+.82,A-.40,t+.32,z+1.03,.035,"hardware")
    s.rod(m,A-.40,t+.32,z+1.03,A-.40,t+.53,z+1.03,.028,"hardware")
    s.rod(m,A-.20,t+.16,z+.05,A-.20,t+.16,z+2.90,.066,"equipment")
    s.box(m,a+.16,t+.34,z+1.91,a+.94,t+.69,z+2.45,"equipment")
    for i in range(6):
        s.box(m,a+.218+i*.105,t+.695,z+2.01,a+.242+i*.105,t+.713,z+2.33,"hardware")
    for dx in (.24,.79):
        s.box(m,a+dx,t+.29,z+1.86,a+dx+.052,t+.84,z+1.91,"rail")
    s.rod(m,a+.26,t+.98,z+2.60,A-.26,t+.98,z+2.60,.031,"hardware")
    for x in (a+.37,A-.36):
        s.rod(m,x,t+.98,z+2.60,x,t+.98,z+3.0,.020,"hardware")
    s.box(m,a+.15,s.depth-.52,z+.004,a+.32,s.depth-.35,z+.015,"hardware")

def shell_bay(b,bay,level,z,Z):
    sign=1 if bay.side=="N" else -1
    plane=V1 if bay.side=="N" else V0
    a,A=bay.start,bay.end
    skin=MeshParts()
    glass=MeshParts()
    details=MeshParts()
    cross=sorted((plane-.36*sign,plane))
    if bay.kind=="service" or bay.span in ("WEST","EAST"):
        mid=(a+A)/2
        strip_open(skin,"u",(a,A),cross,z,Z,[(mid-.47,mid+.47,z+.86,z+2.43)],"cladding")
        aperture_frame(glass,"u",mid-.47,mid+.47,*sorted((plane-.26*sign,plane-.13*sign)),
                       z+.86,z+2.43,2,frame="frame",shade="glazing_high")
        details.box(mid-.59,min(plane,plane+.12*sign),z+.815,mid+.59,
                    max(plane,plane+.12*sign),z+.86,"stone")
        prefix=f"{level}-{bay.side}-{bay.span}"
        b.new(prefix+"-FACADE",skin,"wall",level,evidence="photo_estimated",
              sources=(AERIAL,DRAFT) if sign>0 else ("D162-ESRI",DRAFT),walk="obstacle")
        b.new(prefix+"-WINDOW",glass,"window",level,evidence="photo_estimated",
              sources=(AERIAL,DRAFT) if sign>0 else ("D162-ESRI",DRAFT),walk="obstacle")
        b.new(prefix+"-SILL",details,"trim",level,sources=(AERIAL,DRAFT))
        return
    open_z=z+.10
    head=z+2.63
    left=a+(.48 if bay.side=="N" else .56)
    right=A-(.50 if bay.side=="N" else .54)
    strip_open(skin,"u",(a,A),cross,z,Z,[(left,right,open_z,head)],"cladding")
    # Solid return across the depth of the recess, ending in the actual balcony partition.
    back=plane-sign*1.73
    for xa,xb in ((a+.03,a+.12),(A-.11,A-.03)):
        skin.box(xa,min(back,*cross),z,xb,max(back,*cross),Z,"cladding")
    rail_y=plane-sign*.18
    for end in (left+.026,right-.026):
        details.cylinder((end,rail_y,z+.12),(end,rail_y,z+1.15),.034,"rail")
    for h,d in ((1.11,.043),(.20,.027),(.94,.029)):
        details.cylinder((left+.03,rail_y,z+h),(right-.03,rail_y,z+h),d,"rail",10)
    bars=max(3,math.ceil((right-left)/.152))
    for j in range(1,bars):
        u=left+(right-left)*j/bars
        details.cylinder((u,rail_y,z+.21),(u,rail_y,z+1.105),.014,"rail",8)
    prefix=f"{level}-{bay.side}-{bay.span}"
    b.new(prefix+"-FACADE",skin,"wall",level,evidence="photo_estimated",
          sources=(AERIAL,ROOM) if sign>0 else ("D162-ESRI",ROOM),walk="obstacle")
    b.new(prefix+"-BALCONY-RAIL",details,"rail",level,evidence="photo_estimated",sources=(ROOM,AERIAL),
          walk="obstacle")

def long_bands(b,level,z,side):
    sign=1 if side=="N" else -1
    plane=V1 if sign>0 else V0
    data=SPEC["north_facade" if sign>0 else "south_facade"]
    for group,(a,A,count) in enumerate(data["west_bay_groups"]+data["east_bay_groups"],1):
        pieces=MeshParts()
        start,end=a+.07,A-.07
        y,Y=sorted((plane-.45*sign,plane+.45*sign))
        pieces.box(start,y,z-.092,end,Y,z+.052,"stone")
        e0,e1=sorted((plane+.28*sign,plane+.48*sign))
        pieces.box(start+.07,e0,z-.122,end-.07,e1,z-.091,"reveal")
        name=f"{level}-{side}-GROUP{group}-LEDGE"
        b.new(name,pieces,"trim",level,evidence="photo_estimated",
              sources=(AERIAL,DRAFT) if sign>0 else ("D162-ESRI",DRAFT))
        b.facade_features.append({"component_id":name,"face":side,"feature":"阳台组连续挑板与底部滴水",
                                  "level":level,"states":["photo_estimated"]})

def masonry_detail(b,side,level,z,bounds,plane):
    sign=1 if side=="N" else -1
    left,right,low,high=bounds
    parts=MeshParts()
    for row in range(int((high-low)/.082)):
        off=(row%2)*.13
        for col in range(-1,int((right-left)/.262)+1):
            a=max(left,left+.262*col+off)
            A=min(right,left+.262*col+off+.252)
            v,Y=sorted((plane+sign*.003,plane+sign*.018))
            if A-a>.024:
                parts.box(a,v,z+low+row*.082+.007,A,Y,z+low+row*.082+.078,"cladding")
    if parts.faces:
        b.new(f"{level}-{side}-BRICK-RETURN",parts,"detail",level,evidence="photo_estimated",
              sources=(ROOM,AERIAL))

def core_and_ends(b,level,z,Z):
    walls=MeshParts()
    frames=MeshParts()
    fins=MeshParts()
    core=SPEC["core_u_m"]
    v=SPEC["north_facade"]["center_recess_v_m"]
    x,X=SPEC["north_facade"]["central_screen_u_m"]
    strip_open(walls,"u",core,(v-.37,v),z,Z,[(x,X,z+.43,z+2.77)],"cladding")
    for u in core:
        walls.box(u-.15,v-.08,z,u+.15,V1-.025,Z,"cladding")
    aperture_frame(frames,"u",x,X,v-.23,v-.14,z+.43,z+2.77,9,frame="frame",shade="glass")
    times=SPEC["north_facade"]["central_screen_fins"]
    for i in range(times):
        u=x+(X-x)*i/(times-1)
        fins.box(u-.066,v-.13,z+.10,u+.066,v+.24,Z-.035,"reveal")
        fins.box(u-.081,v+.195,z+.33,u+.081,v+.375,z+.47,"stone")
    fins.box(x-.04,v-.14,z+.37,X+.04,v+.215,z+.459,"stone")
    fins.box(x-.125,v-.025,z+2.77,X+.125,v+.21,z+2.86,"stone")
    south=SPEC["south_facade"]["blank_core_v_m"]
    # South spine remains mostly blind, with two narrower localized return slots.
    openings=[(-5.81,-4.87,z+1.31,z+2.54),(4.92,5.88,z+1.31,z+2.54)]
    strip_open(walls,"u",core,(south,south+.37),z,Z,openings,"cladding")
    for a,A,low,high in openings:
        aperture_frame(frames,"u",a,A,south+.11,south+.24,low,high,1,frame="frame",shade="glazing_high")
    for u in core:
        walls.box(u-.14,V0+.015,z,u+.14,south+.13,Z,"cladding")
    for side,plane in (("WEST",U0),("EAST",U1)):
        foot=1 if side=="WEST" else -1
        cross=sorted((plane,plane+foot*.38))
        mid=.60 if side=="WEST" else .27
        strip_open(walls,"v",(V0+.025,V1-.025),cross,z,Z,[(mid-.44,mid+.44,z+1.07,z+2.55)],"cladding")
        aperture_frame(frames,"v",mid-.44,mid+.44,*sorted((plane+foot*.13,plane+foot*.26)),
                       z+1.07,z+2.55,2,frame="frame",shade="glazing_high")
        for y in (mid-1.54,mid+1.63):
            fades=sorted((plane-foot*.043,plane+foot*.009))
            fins.box(fades[0],y-.058,z+.013,fades[1],y+.058,Z-.001,"reveal")
        protrusion=sorted((plane-foot*.15,plane+foot*.012))
        fins.box(protrusion[0],mid-.65,z+1.01,protrusion[1],mid+.65,z+1.07,"stone")
    b.new(level+"-CORE-END-SHELL",walls,"wall",level,evidence="photo_estimated",sources=(AERIAL,"D162-AERIAL-2021",DRAFT),
          walk="obstacle")
    b.new(level+"-CORE-END-WINDOWS",frames,"window",level,sources=(AERIAL,DRAFT),walk="obstacle")
    b.new(level+"-NORTH-CENTRE-FINS-END-REVEALS",fins,"trim",level,evidence="photo_estimated",
          sources=(AERIAL,DRAFT))
    b.facade_features.append({"component_id":level+"-NORTH-CENTRE-FINS-END-REVEALS",
                              "face":"N/W/E","feature":"分层中央格栅雨板与短侧面竖浅槽","level":level})

def build_bedroom(b,level,bay,z,Z):
    a,A=bay.start,bay.end
    s=Suite(bay.side,a,A)
    center=s.center
    rid=f"{level}-{bay.side}-{bay.span}"
    is_ref=rid==REFERENCE_ROOM
    is_mentor=rid==MENTOR_ROOM
    caption="四人寝室"
    if is_ref:
        caption="四人寝室 · 341实拍布置参照"
    if is_mentor:
        caption="425师生交流室（落位推定）"
    name_sources=(ROOM,"D162-ROOM-CATALOG",DRAFT)
    b.room(rid,level,caption,"study" if is_mentor else "dormitory",
           [a,*s.bounds(0,s.balcony)[:1],A,*s.bounds(0,s.balcony)[1:]],
           state="photo_estimated" if is_ref else "inferred",sources=name_sources,
           original_room_ref="341" if is_ref else ("425" if is_mentor else None))
    for suffix,typ in (("SHOWER","淋浴室"),("WASH","盥洗及厕间"),("BALC","阳台与晾洗")):
        if suffix=="SHOWER":
            A0,A1=a,center-.53
        elif suffix=="WASH":
            A0,A1=center+.53,A
        else:
            A0,A1=a,A
        y,Y=s.bounds(.15,2.20) if suffix!="BALC" else s.bounds(s.balcony,s.depth)
        b.room(rid+"-"+suffix,level,typ,"washroom" if suffix!="BALC" else "balcony",
               [A0,y,A1,Y],sources=name_sources,state="photo_estimated" if is_ref else "inferred")
    walls=MeshParts()
    trim=MeshParts()
    doors=MeshParts()
    for x0,x1 in ((a,a+.082),(A-.082,A)):
        s.box(walls,x0,.10,z,x1,s.depth-.34,Z,"paint")
        s.box(trim,x0-.009,.20,z+.02,x1+.009,s.balcony-.04,z+.102,"joint")
    doorw=.98
    front=s.bounds(0,.175)
    strip_open(walls,"u",(a+.082,A-.082),front,z,Z,
               [(center-doorw/2,center+doorw/2,z,z+2.15)],"paint")
    swing_door(doors,"u",center-doorw/2,center+doorw/2,s.t(.092),z,z+2.15,s.sign)
    for x in (center-.55,center+.55):
        aa,bb=s.bounds(.17,2.23)
        o1,o2=s.bounds(.747,1.655)
        strip_open(walls,"v",(aa,bb),(x-.055,x+.055),z,Z,[(o1,o2,z,z+2.12)],"tile")
        swing_door(doors,"v",o1,o2,x,z,z+2.12,-1 if x<center else 1)
    s.box(walls,a+.082,2.19,z,center-.495,2.30,Z,"paint")
    s.box(walls,center+.495,2.19,z,A-.082,2.30,Z,"paint")
    balk=s.bounds(s.balcony-.16,s.balcony+.06)
    left,right=a+.38,A-.39
    strip_open(walls,"u",(a+.085,A-.085),balk,z,Z,[(left,right,z+.018,z+2.38)],"cladding")
    y0,y1=s.bounds(s.balcony-.108,s.balcony+.010)
    aperture_frame(doors,"u",left,right,y0,y1,z+.02,z+2.38,1,False,"frame")
    for i,plane in enumerate((s.balcony-.089,s.balcony-.014)):
        yy,YY=s.bounds(plane-.015,plane+.015)
        a1=left+(right-left)*(.50 if i==0 else .56)
        b1=right-.055 if i==0 else right-.09
        aperture_frame(doors,"u",a1,b1,yy-.013,YY+.013,z+.052,z+2.318,1,True,"frame","glass")
    # Two narrow tracks separate the sliding leaves without masking the open lane.
    for depth in (s.balcony-.10,s.balcony-.018):
        s.box(doors,left,depth-.018,z+.018,right,depth+.022,z+.034,"hardware")
    build_state="photo_estimated" if is_ref else "inferred"
    b.new(rid+"-PARTITIONS",walls,"wall",level,evidence=build_state,sources=name_sources,
          walk="obstacle",room=rid)
    b.new(rid+"-DOOR-FRAMES",doors,"door",level,evidence=build_state,sources=name_sources,
          walk="obstacle",room=rid)
    hall_kit=MeshParts()
    for x in (center,center-.65,center+.65):
        s.box(hall_kit,x-.13,3.15,z+2.833,x+.13,6.74,z+2.885,"lamp")
    s.box(hall_kit,center+.26,s.balcony-.49,z+2.33,center+1.19,s.balcony-.26,z+2.60,"equipment")
    s.box(hall_kit,center+.29,s.balcony-.515,z+2.37,center+1.16,s.balcony-.491,z+2.425,"hardware")
    outlets(hall_kit,a+.44,s.t(3.18),z+.30,s.sign)
    b.new(rid+"-ROOM-DEVICES",hall_kit,"equipment",level,sources=(ROOM,DRAFT),room=rid)
    if not is_mentor:
        for i,(leftside,distance) in enumerate(((True,2.53),(True,4.83),(False,2.53),(False,4.83)),1):
            kit=MeshParts()
            x=a+.105 if leftside else A-.105
            bed_group(kit,s,x,distance,z,1 if leftside else -1)
            b.new(rid+f"-LOFT-{i}",kit,"furniture",level,evidence=build_state,
                  sources=(ROOM,"D162-ROOM-2026",DRAFT),walk="obstacle",room=rid)
    else:
        kit=MeshParts()
        s.box(kit,a+.32,4.03,z+.711,a+1.34,6.44,z+.771,"wood")
        s.box(kit,a+.39,4.11,z,a+1.27,6.36,z+.711,"wood_dark")
        for i in range(4):
            t=3.65+i*.85
            s.box(kit,A-.85,t,z+.436,A-.37,t+.43,z+.48,"wood")
            for x in (A-.79,A-.43):
                for y in (t+.07,t+.36):
                    s.box(kit,x-.022,y-.022,z,x+.022,y+.022,z+.46,"frame")
            s.box(kit,A-.45,t,z+.48,A-.39,t+.43,z+.92,"wood")
        b.new(rid+"-STUDY-FURNITURE",kit,"furniture",level,sources=("D162-ROOM-CATALOG",DRAFT),
              walk="obstacle",room=rid)
    rigs=(("SHOWER",shower_kit,a+.103,center-.61),("WASH",wash_kit,center+.61,A-.104))
    for suffix,func,x,X in rigs:
        fixture=MeshParts()
        func(fixture,s,x,X,z)
        b.new(rid+"-"+suffix+"-FITTINGS",fixture,"equipment",level,evidence=build_state,
              sources=(ROOM,DRAFT),walk="obstacle",room=rid+"-"+suffix)
    balcony=MeshParts()
    balcony_kit(balcony,s,z)
    b.new(rid+"-BALC-FITTINGS",balcony,"equipment",level,evidence=build_state,
          sources=(ROOM,DRAFT),walk="obstacle",room=rid+"-BALC")
    end=(center,s.t(4.12),z)
    hall=(center,(CORRIDOR[0]+CORRIDOR[1])/2,z)
    b.path(rid+"-ACCESS",level,[hall,(center,s.t(.34),z),end],.185,kind="suite_access",room_id=rid)
    b.path(rid+"-SHOWER-ACCESS",level,[(center,s.t(1.17),z),(center-.82,s.t(1.17),z)],.13,
           kind="ancillary_room_access",room_id=rid+"-SHOWER")
    b.path(rid+"-WASH-ACCESS",level,[(center,s.t(1.20),z),(center+.81,s.t(1.20),z)],.13,
           kind="ancillary_room_access",room_id=rid+"-WASH")
    clear_x=(left+(right-left)*.33)
    b.path(rid+"-BALCONY-ACCESS",level,[end,(center,s.t(s.balcony-.44),z),
           (clear_x,s.t(s.balcony-.44),z),(clear_x,s.t(s.balcony+.57),z)],.15,
           kind="balcony_access",room_id=rid+"-BALC")
    if is_ref:
        b.metrics["reference_suite"]={"room_id":rid,"center_u":center,"bay_start":a,
                                     "bay_end":A,"direction":bay.side,"inner_v":s.v,
                                     "balcony_wall_v":s.t(s.balcony),"reference":"D162-ROOM-2021"}

def support_bay(b,level,side,a,A,z,Z,name,kind,door_x=None):
    p=Suite(side,a,A)
    x=(a+A)/2 if door_x is None else door_x
    r=f"{level}-{side}-{name}"
    b.room(r,level,{"stair":"梯间前室","service":"生活区设备间","study":"共享学习前室"}[kind],
           "stairwell" if kind=="stair" else kind,[a,*p.bounds(0,p.depth)[:1],A,*p.bounds(0,p.depth)[1:]],
           sources=(PLAN,DRAFT))
    parts=MeshParts()
    doors=MeshParts()
    for u,U in ((a,a+.093),(A-.095,A)):
        p.box(parts,u,.13,z,U,p.depth-.33,Z,"paint")
    strip_open(parts,"u",(a+.093,A-.095),p.bounds(0,.165),z,Z,
               [(x-.71,x+.71,z,z+2.19)],"paint")
    swing_door(doors,"u",x-.71,x+.71,p.t(.08),z,z+2.19,p.sign,leaf=False)
    kit=MeshParts()
    p.box(kit,A-.80,p.depth-1.42,z,A-.21,p.depth-.47,z+1.97,"equipment")
    p.box(kit,A-.78,p.depth-1.44,z+.89,A-.23,p.depth-1.415,z+1.28,"screen")
    p.box(kit,a+.18,p.depth-2.0,z,a+.36,p.depth-1.64,z+1.12,"hardware")
    b.new(r+"-WALLS",parts,"wall",level,sources=(PLAN,DRAFT),walk="obstacle",room=r)
    b.new(r+"-DOOR",doors,"door",level,sources=(PLAN,DRAFT),walk="obstacle",room=r)
    b.new(r+"-SERVICES",kit,"equipment",level,sources=(DRAFT,),walk="obstacle",room=r)
    b.path(r+"-ACCESS",level,[(x,(CORRIDOR[0]+CORRIDOR[1])/2,z),
               (x,p.t(.64),z)],.18,kind="service_access",room_id=r)
    if kind=="stair":
        stair={"WEST":W,"EAST":E,"STAIR_CORE":C}[name]
        ex,ey,ez=stair.entrance(z)
        b.path(r+"-LANDING",level,[(x,p.t(.7),z),(ex,p.t(.7),z),(ex,ey,ez)],.16,kind="stair_access")
    return r

def corridors(b,level,z,Z):
    rid=level+"-MAIN-CORRIDOR"
    b.room(rid,level,"东西纵廊与中部电梯前室","circulation",[U0,CORRIDOR[0],U1,CORRIDOR[1]],
           sources=(ROOM,PLAN,DRAFT))
    part=MeshParts()
    tv=(CORRIDOR[0]+CORRIDOR[1])/2
    for i in range(25):
        u=-52.7+i*4.34
        part.box(u-.18,tv-.23,Z-.195,u+.18,tv+.23,Z-.153,"lamp")
    b.new(level+"-CORRIDOR-LAMPS",part,"equipment",level,room=rid,sources=(ROOM,DRAFT))
    b.path(level+"-END-TO-END",level,[(U0+.76,tv,z),(U1-.76,tv,z)],.24,kind="long_corridor")
    lift=MeshParts()
    for si,xx in enumerate(LIFT_CENTERS):
        for a in LIFT_STARTS:
            x0=xx-.96
            x1=xx+.96
            lift.box(x0,a,z,x1,a+.125,z+2.57,"concrete")
            lift.box(x0,a+1.88,z,x1,a+2.01,z+2.57,"concrete")
            center=xx+(.96 if si==0 else -.96)
            lift.box(center-.061,a+.24,z+.045,center+.061,a+1.77,z+2.128,"frame")
            lift.box(center-.068,a+.986,z+.075,center+.068,a+1.002,z+2.114,"rail")
            lift.box(center-.082,a+1.79,z+.99,center+.082,a+1.861,z+1.36,"screen")
    b.new(level+"-SIX-LIFT-BANK",lift,"equipment",level,sources=(PLAN,DRAFT),room=rid,walk="obstacle")
    b.path(level+"-LIFT-APPROACH",level,[(0,tv,z),(0,-6.65,z)],.20,kind="elevator_approach")
    central=MeshParts()
    p=Suite("N",-6.67,6.67)
    # Occupied study recess provides a set-back lit end to the screened north core.
    rid2=level+"-N-CORE-LOUNGE"
    b.room(rid2,level,"中部采光休息区","study",[-6.67,1.93,6.67,10.73],sources=(AERIAL,DRAFT))
    for x in (-2.93,2.93):
        p.box(central,x-.75,4.96,z+.72,x+.75,5.54,z+.776,"wood")
        p.box(central,x-.64,5.01,z,x+.64,5.50,z+.72,"wood_dark")
        p.box(central,x-.97,5.89,z+.37,x+.97,6.43,z+.545,"linen")
        p.box(central,x-.98,6.34,z+.53,x+.98,6.49,z+.86,"linen")
        p.box(central,x-.89,5.99,z,x+.89,6.38,z+.37,"wood_dark")
    b.new(level+"-N-CORE-LOUNGE-FURNITURE",central,"furniture",level,sources=(AERIAL,DRAFT),
          room=rid2,walk="obstacle")
    b.path(level+"-N-CORE-LOUNGE-ACCESS",level,[(0,tv,z),(0,8.72,z)],.20,kind="room_access",room_id=rid2)

def upper(b,level,z,upper_z):
    Z=upper_z-.22
    corridors(b,level,z,Z)
    main_s=[]
    for side,stations in (("N",NORTH),("S",SOUTH)):
        long_bands(b,level,z,side)
        for bay in stations:
            shell_bay(b,bay,level,z,Z)
            if bay.kind=="room":
                build_bedroom(b,level,bay,z,Z)
            elif side=="S" and bay.kind=="stair":
                main_s.append(bay)
            elif bay.kind=="stair":
                dx=(bay.start+bay.end)/2 if bay.span=="WEST" else bay.start+.82
                support_bay(b,level,side,bay.start,bay.end,z,Z,bay.span,"stair",dx)
            else:
                support_bay(b,level,side,bay.start,bay.end,z,Z,bay.span,"service")
        if level=="L3":
            brick_plane=V1 if side=="N" else V0
            masonry_detail(b,side,level,z,(U0+.17,U0+.42,.2,2.68),brick_plane)
    support_bay(b,level,"S",main_s[0].start,main_s[-1].end,z,Z,"STAIR_CORE","stair",7.62)
    core_and_ends(b,level,z,Z)
