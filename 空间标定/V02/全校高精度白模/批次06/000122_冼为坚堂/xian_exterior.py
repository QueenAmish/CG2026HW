"""Visible coffer, stone fascia, four wall elevations and roof of 260."""

import math

import numpy as np
from shapely.affinity import affine_transform
from shapely.geometry import LineString, Point, Polygon, box, shape
from shapely.ops import unary_union

from xian_base import (
    E, ENTRY, ENTRY_STONE, FLOORS, FORM, HERE, KNEE, N, PHOTOS, PLAN, ROOF, S, SW, W,
    across, flat_skin, load, prism, rectangle, tube,
)

JOINTS=((W,SW,KNEE,SW),(KNEE,SW,KNEE,S),(KNEE,S,E,S),(E,S,E,N),(E,N,W,N),(W,N,W,SW))
DOOR_L,DOOR_R=ENTRY-2.842,ENTRY+2.842
SCREEN_LEFT,SCREEN_RIGHT=ENTRY+3.16,-8.60
STEPS_BACK=-11.69
RAIN_FRONT=-11.61
RAIN_RIGHT=-7.91
RAIN_LEFT=-21.65


def entry_canopy_outline():
    r=1.16
    center=(RAIN_LEFT+r,RAIN_FRONT+r)
    rounded=[(center[0]+r*math.cos(q),center[1]+r*math.sin(q)) for q in np.linspace(math.pi,1.5*math.pi,18)]
    return Polygon([(RAIN_LEFT,S+.155),*rounded,(RAIN_RIGHT,RAIN_FRONT),(RAIN_RIGHT,S+.155)])


def window_frame(add,window,axis,wall,out,controls):
    a,b,c,d=window.bounds
    frame=window.difference(box(a+.048,b+.048,c-.048,d-.048))
    flat_skin(add,frame,-.047,.064,axis,wall,out,"limestone")
    flat_skin(add,box(a+.051,b+.054,c-.052,d-.051),-.114,-.090,axis,wall,out,"curtain_soft")
    for x in np.linspace(a+.061,c-.059,controls+1):
        flat_skin(add,box(x-.017,b+.043,x+.017,d-.045),-.085,-.043,axis,wall,out,"mullion")
    for z in [b+.061]+([b+(d-b)*.57] if d-b>2.03 else []):
        flat_skin(add,box(a+.041,z-.020,c-.040,z+.020),-.083,-.046,axis,wall,out,"mullion")
    flat_skin(add,box(a-.113,b-.138,c+.112,b-.074),-.199,.139,axis,wall,out,"stone")


def windows_along(a,b,lower,upper,index,wide,count):
    pitch=(b-a)/count
    centers=np.linspace(a+pitch*.5,b-pitch*.5,count)
    return [box(x-min(1.84,pitch*wide),lower,x+min(1.84,pitch*wide),upper) for x in centers]


def ventilation_panel():
    z=FLOORS["L1"]
    a,b=SCREEN_LEFT,SCREEN_RIGHT
    masks=[
        (.10,.21,.41,.20,.25),(.37,.20,.43,.33),(.22,.39,.20,.10,.25),
        (.15,.37,.49,.19),(.36,.17,.19,.41),(.40,.18,.18,.24),
        (.18,.46,.15,.25),(.20,.16,.44,.24),(.35,.16,.26,.31),
    ]
    apertures=[]
    for i,row in enumerate(masks):
        lo=z+.10+.290*i
        left=a+.105+(.075 if i in (1,3,6,8) else 0)
        scale=(b-left-.095-.116*(len(row)-1))/sum(row)
        for j,w in enumerate(row):
            h=.102+(.026*((j+i)%2))
            apertures.append(box(left,lo+.075,left+w*scale,lo+.075+h))
            left+=w*scale+.116
    return box(a,z+.035,b,z+2.765),apertures


def side(h,tag,axis,face,out,a,b,style):
    levels=list(FLOORS.items())
    for index,(level,z) in enumerate(levels):
        top=[*FLOORS.values(),ROOF][index+1]
        views=[]
        if tag=="south":
            for aperture in windows_along(a,b,z+.82,min(z+2.42,top-.339),index,.35,11):
                if aperture.bounds[0]<=RAIN_RIGHT+.27 and index==0:
                    continue
                views.append(aperture)
        elif tag=="south_return":
            if index!=2:
                views.append(box(a+.58,z+.43,b-.87,min(z+2.68,top-.29)))
            else:
                views=windows_along(a,b,z+.91,z+2.19,index,.31,2)
        elif tag=="east":
            views=windows_along(a,b,z+(.88 if index else 1.23),min(z+2.31,top-.32),index,.28,3)
        elif tag=="north":
            radii=.33 if index else .28
            views=windows_along(a,b,z+(.90 if index!=1 else 1.055),min(z+2.29,top-.35),index,radii,13)
        elif tag=="west":
            views=windows_along(a,b,z+.86,min(z+2.28,top-.40),index,.31,5)
        elif tag=="inside_knee":
            views=windows_along(a,b,z+.76,min(z+2.48,top-.35),index,.33,2)
        zlow=z-(.10 if index else .03)
        outer=box(a,zlow,b,top+.012)
        cut=list(views)
        if tag=="south" and index==0:
            cut.append(box(DOOR_L,zlow-.11,DOOR_R,z+2.83))
            panel,aper=ventilation_panel()
            cut.append(panel)
        wall=outer.difference(unary_union(cut))
        origin=PHOTOS+FORM if tag.startswith("south") else FORM
        state="photo_estimated" if tag.startswith("south") or tag=="inside_knee" else "inferred"
        collector=h.group(f"facade.{tag}.{level}","wall",origin,state=state,level=level,walk="obstacle")
        # Flanking masonry courses remain in the same actual shell as its apertures.
        flat_skin(collector,wall,-.264,.0,axis,face,out,"masonry")
        bonded=h.group(f"facade.{tag}.{level}.trim","trim",origin,state=state,level=level)
        for aperture in views:
            window_frame(bonded,aperture,axis,face,out,4 if aperture.bounds[2]-aperture.bounds[0]>2.08 else 2)
        spread=5.25 if tag in ("south","north") else 4.04
        accents=[]
        for j,x in enumerate(np.arange(a+.14,b-.15,spread)):
            if j%3==2 or (style=="end" and j%2):
                accents.append(box(x,zlow,x+min(1.03,b-x),top+.015))
        if accents:
            bands=wall.intersection(unary_union(accents))
            if bands.area>1e-9:
                flat_skin(bonded,bands,-.007,.024,axis,face,out,"warm_stone")
        belt=wall.intersection(box(a,z-.015,b,z+.112))
        if belt.area>1e-6:
            flat_skin(bonded,belt,-.012,.071,axis,face,out,"wall_band")
        if tag=="south" and index==0:
            add=h.group("facade.south.open_breeze_block","wall",PHOTOS,state="photo_estimated",walk="obstacle")
            flat_skin(add,panel.difference(unary_union(aper)),-.239,.028,"xz",S,-1,"limestone")


def exterior(h):
    cases=[
        ("south","xz",S,-1,KNEE,E,"long"),
        ("south_return","xz",SW,-1,W,KNEE,"end"),
        ("inside_knee","yz",KNEE,1,SW,S,"end"),
        ("north","xz",N,1,W,E,"long"),
        ("east","yz",E,1,S,N,"end"),
        ("west","yz",W,-1,SW,N,"end"),
    ]
    for tag,ax,center,out,a,b,style in cases:
        side(h,tag,ax,center,out,a,b,style)
    roofs(h)
    entrance(h)


def roofs(h):
    roof=h.group("roof.main","roof",FORM,state="photo_estimated")
    upper=PLAN.buffer(.135,join_style=2)
    flat_skin(roof,upper,ROOF-.214,ROOF+.028,material="roof_deck")
    rim=upper.buffer(.088,join_style=2).difference(upper.buffer(-.199,join_style=2))
    flat_skin(roof,rim,ROOF+.028,ROOF+.383,material="masonry")
    flat_skin(roof,rim.buffer(.042).difference(upper.buffer(-.241,join_style=2)),ROOF+.362,ROOF+.454,material="limestone")
    pent=h.group("roof.west_stair_penthouse","roof",FORM+PHOTOS,state="photo_estimated")
    rectangle(pent,"masonry",(-28.47,-4.91,-22.89,3.24),ROOF+.024,ROOF+.731,.018)
    rectangle(pent,"roof_deck",(-28.54,-5.02,-22.77,3.36),ROOF+.711,ROOF+.855,.014)
    pane=box(-27.1,ROOF+.235,-25.1,ROOF+.589)
    flat_skin(pent,pane,-.02,.012,"xz",3.253,1,"mullion")
    for x in np.linspace(-27.0,-25.24,11):
        flat_skin(pent,box(x-.024,ROOF+.264,x+.022,ROOF+.565),.01,.031,"xz",3.26,1,"metal")
    service=h.group("roof.rain_and_maintenance","equipment",FORM,state="inferred")
    for x,y in ((-14.7,4.7),(2.8,4.78),(15.95,4.58),(27.,4.56)):
        rectangle(service,"metal",(x-.35,y-.29,x+.36,y+.29),ROOF+.021,ROOF+.267,.021)
        for dx in np.arange(-.25,.26,.080):
            rectangle(service,"mullion",(x+dx-.018,y-.239,x+dx+.019,y+.236),ROOF+.259,ROOF+.279,.005)
    for x in np.arange(-20,27,2.60):
        rectangle(service,"stone",(x,-5.53,x+2.56,-5.38),ROOF+.019,ROOF+.075,.007)
    h.roof_spec={"main_flat_roof_display_z_m":ROOF+.028,"main_parapet_display_z_m":ROOF+.454,
                 "partial_stair_cover_display_z_m":ROOF+.855,"true_building_height_m":None}


def entrance(h):
    base=FLOORS["L1"]
    zlow,zhigh=base+3.153,base+4.158
    top=h.group("facade.south.entry_rounded_marquee","canopy",PHOTOS,state="photo_estimated")
    canopy=entry_canopy_outline()
    flat_skin(top,canopy,zlow-.125,zlow,material="plaster")
    flat_skin(top,canopy,zlow,zhigh,material="masonry")
    flat_skin(top,canopy.buffer(.024).difference(canopy.buffer(-.118)),zhigh-.043,zhigh+.039,material="stone")
    # Broad vertical panel seams follow the curve onto the straight stone fascia.
    joints=h.group("facade.south.entry.marquee_joints","trim",PHOTOS,state="photo_estimated")
    for x in np.linspace(RAIN_LEFT+1.405,RAIN_RIGHT-.127,18):
        if ENTRY-1.93 < x < ENTRY+1.87:
            continue
        rectangle(joints,"marquee_joint",(x-.010,RAIN_FRONT-.005,x+.009,RAIN_FRONT+.009),zlow+.049,zhigh-.047)
    for q in np.linspace(math.pi+.13,1.5*math.pi-.12,6):
        x=RAIN_LEFT+1.16+(1.16+.005)*math.cos(q)
        y=RAIN_FRONT+1.16+(1.16+.005)*math.sin(q)
        across(joints,"marquee_joint",(x,y,zlow+.066),(x,y,zhigh-.082),.009,8)
    for x in np.linspace(RAIN_LEFT+1.16,RAIN_RIGHT-1.18,8):
        for y in (-10.47,-7.98):
            flat_skin(joints,Point(x,y).buffer(.086,quad_segs=14),zlow-.168,zlow-.120,material="light")

    pier=h.group("facade.south.return_wall_under_marquee","wall",PHOTOS,state="photo_estimated",walk="obstacle")
    rectangle(pier,"masonry",(RAIN_RIGHT-.619,RAIN_FRONT+.013,RAIN_RIGHT+.011,S+.18),base-.233,zlow+.043)
    steps=h.group("facade.south.marquee_return_finish","trim",PHOTOS,state="photo_estimated")
    for y in np.arange(RAIN_FRONT+.09,S-.22,.43):
        for zp in range(7):
            height=base+.135+.428*zp
            rectangle(steps,"marquee_joint",(RAIN_RIGHT-.626,y,RAIN_RIGHT-.618,y+.414),height,height+.013)
    for side,xx in ((-1,ENTRY-4.175),(1,RAIN_RIGHT-.69)):
        notices=h.group(f"facade.south.nameplates.{side}","sign",PHOTOS,state="photo_estimated")
        if side<0:
            for j,b in enumerate((.60,.59,.61)):
                u=xx+j*.659
                rectangle(notices,"metal",(u-.291,S-.079,u+.292,S-.026),base+1.35,base+1.67,.016)
            rectangle(notices,"limestone",(xx+1.66,S-.053,xx+1.97,S-.024),base+1.26,base+2.39,.009)
            rectangle(notices,"stone",(xx-.257,S-.065,xx+.017,S-.043),base+2.012,base+2.184,.006)
            h.label("facade.south.official_number","260",(xx-.117,S-.079,base+2.099),.071,"S",PHOTOS)
        else:
            for y in (-9.24,-8.91):
                for z in (base+1.65,base+2.015):
                    rectangle(notices,"mullion",(xx-.031,y-.128,xx+.012,y+.130),z,z+.291,.008)

    entry=h.group("facade.south.entrance_operable_glass","door",PHOTOS,state="photo_estimated",walk="obstacle",level="L1")
    rectangle(entry,"metal",(DOOR_L,S-.033,DOOR_R,S+.127),base+2.805,base+2.856,.006)
    for a,b in ((DOOR_L,ENTRY-.974),(ENTRY+.974,DOOR_R)):
        rectangle(entry,"metal",(a,S-.033,b,S+.127),base+.024,base+.083,.007)
    for x in (DOOR_L+.03,DOOR_L+.57,ENTRY-.953,ENTRY+.953,DOOR_R-.586,DOOR_R-.031):
        rectangle(entry,"mullion",(x-.029,S-.042,x+.029,S+.120),base+.071,base+2.83,.006)
    for a,b in ((DOOR_L+.052,DOOR_L+.525),(DOOR_L+.617,ENTRY-1.004),
                  (ENTRY+.997,DOOR_R-.626),(DOOR_R-.532,DOOR_R-.058)):
        rectangle(entry,"curtain_soft",(a,S-.015,b,S+.023),base+.070,base+2.805,.009)
    for sign in (-1,1):
        x=ENTRY+sign*.944
        rectangle(entry,"mullion",(x-.034,S+.057,x+.035,S+1.21),base+.019,base+2.73,.012)
        rectangle(entry,"glass",(x-.026,S+.109,x+.020,S+1.148),base+.136,base+2.61,.005)
        for y in (S+.087,S+1.153):
            rectangle(entry,"mullion",(x-.033,y-.022,x+.034,y+.025),base+.016,base+2.728,.004)
        across(entry,"metal",(x+sign*.07,S+.988,base+.902),(x+sign*.07,S+.988,base+1.38),.016,12)
    sign=h.group("facade.south.official_stone_inscription","sign",PHOTOS,state="photo_estimated")
    ax,bx,zp=ENTRY-1.92,ENTRY+1.91,zlow+.158
    plate=box(ax,zp,bx,zp+.714)
    flat_skin(sign,plate,-.015,.059,"xz",RAIN_FRONT-.018,-1,"limestone")
    flat_skin(sign,plate.buffer(.061,join_style=2).difference(plate.buffer(-.055,join_style=2)),-.017,.110,
              "xz",RAIN_FRONT-.032,-1,"stone")
    raw=HERE/"实拍门匾描迹.json"
    if raw.is_file():
        data=load(raw)
        for feature in data["regions"]:
            f=affine_transform(shape(feature),[3.58,0,0,.57,ax+.124,zp+.069])
            flat_skin(sign,f,.050,.091,"xz",RAIN_FRONT-.020,-1,"relief")
    else:
        h.label("facade.south.title","冼為堅堂",(ENTRY,RAIN_FRONT-.083,zp+.349),.56,"S",PHOTOS,state="photo_estimated")
