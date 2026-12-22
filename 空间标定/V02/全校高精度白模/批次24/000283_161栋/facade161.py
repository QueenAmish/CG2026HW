"""The four facades, the North arcade and the South entrance in Building 161."""
from __future__ import annotations

import math
from geom161 import Form
from lobby161 import furnish_lobby
from rooms161 import framed_opening,wall

NORTH=("S161-plan","S161-north","S161-aerial","S161-aerial24")
SOUTH=("S161-plan","S161-sat","S161-room")
ROOF=("S161-aerial","S161-aerial24","S161-sat")


def balcony_row(m,lid,z,top,side,wing,bays,shaft=None):
    north=side=="N"
    v=19.15 if north else 0.
    cross=(v-.254,v) if north else (v,v+.254)
    sources=NORTH if north else SOUTH
    finish=Form()
    openings=[]
    skipped=[]
    for i,(a,b) in enumerate(bays):
        if shaft and a>=shaft.x0-.003 and b<=shaft.x1+.003:
            skipped.append((a,b))
            continue
        if north:
            left,right=(.56,.325) if i%2==0 else (.325,.56)
        else:
            left,right=(.54,.36) if i%2==0 else (.36,.54)
        openings.append((a+left,b-right,z+.29,z+2.61))
        if north:
            joins_next=(i%2==0 and i+1<len(bays)
                        and not(shaft and bays[i+1][0]>=shaft.x0-.003 and bays[i+1][1]<=shaft.x1+.003))
            left_lip=a+(.14 if i%2==0 else .0)
            right_lip=b+(.0 if joins_next else -.125)
            finish.box(left_lip,right_lip,v-.16,v+.084,z+.14,z+.292,"trim")
            finish.box(a+.16,b-.159,v+.083,v+.124,z+.218,z+.274,"trim")
            finish.box(a+.112,a+.19,v+.012,v+.045,z+.31,top-.022,"brick_detail")
        else:
            finish.box(a+.08,b-.08,v-.115,v+.041,z+.147,z+.28,"trim")
            finish.box(a+.145,a+.207,v-.045,v+.008,z+.308,top-.012,"brick_detail")
        if north and lid in {"L2","L3","L4"} and 58.<a<84.:
            for row in range(2,32):
                g=z+.087*row
                finish.box(a+.122,a+.319,v+.001,v+.010,g,g+.006,"joint")
    if skipped:
        centre=(skipped[0][0]+skipped[-1][1])/2
        opening=(centre-.51,centre+.51,z+1.035,z+2.335)
        openings.append(opening)
        framed_opening(m,f"{lid}-N-{wing}-STAIR-LIGHT",opening[:2],(v-.22,v-.081),
                       opening[2],opening[3],lid,sources=NORTH,state="photo_estimated",
                       feature="north_stair_window_stack")
        finish.box(centre-.74,centre+.74,v-.18,v+.057,z+.89,z+1.035,"trim")
        for delta in (-.955,.955):
            finish.box(centre+delta-.029,centre+delta+.029,v,v+.036,z,top,"brick_detail")
    cid=f"{lid}-{side}-{wing}-BALCONY-MASONRY"
    wall(m,cid,(bays[0][0],bays[-1][1]),cross,z,top,openings,mat="brick",
         level=lid,group="Facade walls",state="photo_estimated",sources=sources,
         feature="north_balcony_openings" if north else "south_balcony_openings")
    m.add(f"{lid}-{side}-{wing}-LEDGES","trim",finish,level=lid,group="Facade details",
          state="photo_estimated",sources=sources,
          feature="north_lipped_sills" if north else "south_lipped_sills")
    if openings:
        a,b,z0,z1=openings[0]
        x=(a+b)/2
        m.aperture(cid+"-SAMPLE",cid,(x,v-.38,z),(x,v+.37,z),z0+.17,z1-.15)


def endwall(m,lid,z,top,x,side):
    west=side=="W"
    sources=("S161-aerial","S161-aerial24") if west else ("S161-sat","S161-fit")
    state="photo_estimated" if west else "inferred"
    low,high=(x,x+.266) if west else (x-.266,x)
    p=min(1.31,top-z-1.22)
    opening=(9.056,10.075,z+p,z+p+.89) if west else (8.94,10.11,z+p,z+p+1.13)
    channels=[(6.34,6.49,z,top),(12.17,12.318,z,top)] if west else [(6.72,6.87,z,top)]
    wall(m,f"{lid}-{side}-END-WALL",(0,19.15),(low,high),z,top,[opening,*channels],
         axis="YZ",mat="brick",level=lid,group="Facade walls",state=state,sources=sources,
         feature=f"{side.lower()}_end_grooved_wall")
    finish=Form()
    t0,t1=(x+.111,x+.264) if west else (x-.264,x-.111)
    for a,b,_,_ in channels:
        finish.box(t0,t1,a,b,z,top,"brick_detail")
    finish.box(low-.017,high+.016,opening[0]-.09,opening[1]+.09,opening[2]-.115,opening[2],"trim")
    if lid=="L1":
        finish.box(low-.023,high+.023,.245,18.905,z,z+.44,"masonry")
    m.add(f"{lid}-{side}-END-SLOT-REVEALS","trim",finish,level=lid,group="Facade details",
          state=state,sources=sources,feature=f"{side.lower()}_end_recess_return")
    framed_opening(m,f"{lid}-{side}-END-WINDOW",opening[:2],(low+.085,high-.10),opening[2],opening[3],
                   lid,axis="YZ",sources=sources,state=state,feature=f"{side.lower()}_end_small_windows")


def arcade(m,z,top,cols):
    y0,y1=18.57,19.15
    piers=Form()
    for index,x in enumerate(cols):
        base_l=max(.02,x-.42)
        base_r=min(121.14,x+.42)
        stem_l=max(.02,x-.292)
        stem_r=min(121.14,x+.292)
        piers.box(base_l,base_r,y0-.101,y1+.076,z,z+.112,"masonry")
        piers.box(base_l+.025,base_r-.025,y0-.066,y1+.052,z+.112,z+.397,"trim")
        piers.box(stem_l,stem_r,y0,y1,z+.397,z+2.385,"brick")
        piers.box(stem_l-.068,stem_r+.069,y0-.039,y1+.051,z+2.382,z+2.512,"brick_detail")
        if 9<=index<=15:
            for row in range(23):
                zz=z+.45+row*.084
                piers.box(stem_l+.007,stem_r-.007,y1,y1+.006,zz,zz+.006,"joint")
                piers.box(stem_l-.004,stem_l,y0,y1,zz,zz+.006,"joint")
                for delta in ((-.173,.086) if row%2==0 else (-.26,-.037,.215)):
                    xj=x+delta
                    piers.box(xj,xj+.007,y1,y1+.005,zz+.006,zz+.082,"joint")
    m.add("L1-N-ARCADE-COLUMN-PIERS","column",piers,level="L1",group="North arcade",walk="obstacle",
          state="photo_estimated",sources=NORTH,feature="arcade_pier_shaft_and_bases")
    arcs,keystone,cap=Form(),Form(),Form()
    evidence=[]
    for i,(l,r) in enumerate(zip(cols,cols[1:])):
        a,b=l+.291,r-.291
        mid=(a+b)/2
        half=(b-a)/2
        spring,rise=z+2.392,.824
        radius=(half*half+rise*rise)/(2*rise)
        center_z=spring+rise-radius
        ext=math.asin(half/radius)
        def p(t,off=0):
            return mid+(radius+off)*math.sin(t),center_z+(radius+off)*math.cos(t)
        lower=[p(-ext+2*ext*j/24) for j in range(25)]
        arcs.prism(lower+[(b,top),(a,top)],y0,y1,"brick",axis="Y")
        for j in range(15):
            t0=-ext+2*ext*j/15+.001
            t1=-ext+2*ext*(j+1)/15-.001
            bump=.163 if j!=7 else .221
            outline=[p(t0),p(t1),p(t1,bump),p(t0,bump)]
            (arcs if j!=7 else keystone).prism(outline,y1-.016,y1+(.025 if j!=7 else .049),
                                             "brick_detail" if j!=7 else "trim",axis="Y")
        if i in (0,10,12,22):
            evidence.append({"span_x":[a,b],"spring_z_m":spring,"crown_z_m":spring+rise,
                             "intrados_depth_m":y1-y0,"radius_m":radius})
            m.aperture(f"L1-ARCADE-BAY-{i+1:02d}","L1-N-ARCADE-ARCHES",
                       (mid,y0-.25,z),(mid,y1+.15,z),z+1.52,z+2.56)
        cap.box(mid-.195,mid+.195,18.05,18.38,top-.19,top-.122,"equipment")
    m.add("L1-N-ARCADE-ARCHES","wall",arcs,level="L1",group="North arcade",walk="obstacle",
          state="photo_estimated",sources=NORTH,feature="arcade_true_arch_relief")
    m.add("L1-N-ARCADE-KEYSTONES","trim",keystone,level="L1",group="North arcade",
          state="photo_estimated",sources=NORTH,feature="arcade_keystones")
    cap.box(.03,121.135,18.29,19.23,top-.121,top-.012,"trim")
    m.add("L1-N-ARCADE-CORNICE","trim",cap,level="L1",group="North arcade",
          sources=NORTH,state="photo_estimated",feature="arcade_slab_edge")
    m.meta["arcade_cross_section_m"]=evidence


def entrance(m,z,top):
    cfg=m.design["entry"]
    a,b=cfg["porch_span_x"]
    p=cfg["glazed_door_center_x"]
    out=-cfg["wall_projection_m"]
    edge=-cfg["canopy_projection_m"]
    portal=(p-2.12,p+2.12,z,z+3.08)
    sidelights=[(a+1.11,a+6.95,z+.64,z+2.93),(b-6.7,b-.99,z+.64,z+2.93)]
    wall(m,"L1-S-MAIN-PORCH-ENCLOSURE",(a,b),(out-.123,out+.134),z,top-.34,
         [portal,*sidelights],mat="brick",level="L1",group="South entry",
         sources=SOUTH,state="photo_estimated",feature="south_entrance_opening")
    for i,(l,r,low,high) in enumerate(sidelights):
        framed_opening(m,f"L1-S-PORCH-SIDELIGHT-{i+1}",(l,r),(out-.10,out+.08),low,high,"L1",
                       sources=SOUTH,feature="south_sidelights")
    framed_opening(m,"L1-S-ENTRY-FRAME",portal[:2],(out-.11,out+.092),z,z+3.08,"L1",
                   pane=False,sources=SOUTH,feature="south_entrance_glazed_threshold")
    leaves,panes=Form(),Form()
    for a0,a1 in ((p-2.065,p-1.02),(p+1.02,p+2.065)):
        for shift in (-.035,.036):
            y=out+shift
            leaves.box(a0,a0+.059,y-.03,y+.03,z+.061,z+3.002,"frame")
            leaves.box(a1-.06,a1,y-.03,y+.03,z+.061,z+3.002,"frame")
            leaves.box(a0+.059,a1-.06,y-.03,y+.03,z+.055,z+.12,"frame")
            leaves.box(a0+.059,a1-.06,y-.03,y+.03,z+2.938,z+3.008,"frame")
            panes.box(a0+.059,a1-.06,y-.013,y+.012,z+.12,z+2.938,"glass")
    m.add("L1-S-ENTRY-PARKED-LEAVES","door",leaves,level="L1",group="South entry",walk="obstacle",
          sources=SOUTH,feature="south_entrance_glazed_threshold")
    m.add("L1-S-ENTRY-PANES","glazing",panes,level="L1",group="South entry",
          walk="obstacle",sources=SOUTH,feature="fixed_glazing")
    m.aperture("L1-S-MAIN-ENTRY","L1-S-MAIN-PORCH-ENCLOSURE",(p,out-.30,z),(p,out+.30,z),z+.76,z+2.1)
    for name,x in (("W",a),("E",b)):
        wall(m,"L1-S-PORCH-RETURN-"+name,(out,0.),(x-.14,x+.14),z,top-.34,
             axis="YZ",mat="brick",level="L1",group="South entry",sources=SOUTH,
             state="photo_estimated",feature="south_entrance_returns")
    columns,canopy=Form(),Form()
    for x in (a+.58,a+5.12,a+9.58,b-9.02,b-4.50,b-.612):
        columns.box(x-.26,x+.26,edge+.16,edge+.715,z,z+.162,"masonry")
        columns.box(x-.209,x+.209,edge+.198,edge+.677,z+.162,top-.563,"brick")
        columns.box(x-.259,x+.258,edge+.154,edge+.72,top-.56,top-.338,"brick_detail")
    m.add("L1-S-PORCH-PIERS","column",columns,level="L1",group="South entry",walk="obstacle",
          sources=SOUTH,feature="south_canopy_piervariation")
    canopy.box(a-.1,b+.11,edge-.09,.044,top-.346,top-.052,"trim")
    canopy.box(a-.123,b+.121,edge-.127,edge-.007,top-.204,top+.023,"trim")
    canopy.box(a+.015,b-.014,edge-.121,edge-.097,top-.312,top-.287,"frame")
    m.add("L1-S-PORCH-CANOPY","roof",canopy,level="L1",group="South entry",
          sources=SOUTH,state="photo_estimated",feature="south_entry_depth")
    lobby=Form()
    lobby.box(72.30,75.63,1.39,2.08,z,z+.911,"wood")
    lobby.box(72.15,75.67,1.32,2.12,z+.911,z+.967,"trim")
    lobby.box(72.94,73.66,1.68,1.798,z+.967,z+1.288,"equipment")
    lobby.box(56.62,58.45,1.29,1.73,z+.37,z+.48,"wood")
    for xx in (56.65,58.37):
        lobby.box(xx,xx+.064,1.31,1.67,z,z+.37,"metal")
    for offset in (-1.54,0.,1.54):
        lobby.box(p+offset-.39,p+offset+.39,-.90,-.63,top-.422,top-.373,"equipment")
    rid="L1-SOUTH-LOBBY"
    m.room(rid,"L1","Residence entrance and reception","reception",[a,b,out,8.5],
           "documented",("S161-entry","S161-plan"))
    m.add("L1-S-INFORMATION-DESK-AND-SEATING","furniture",lobby,level="L1",group="Common area furnishings",
          room=rid,walk="obstacle",sources=("S161-entry","S161-fit"),feature="first_floor_reception")
    furnish_lobby(m,z,rid)


def middle(m,lid,z,top,x0,x1,first=False):
    if first:
        back=15.55
        openings=[(2.4,5.2),(7.8,10.2),(12.7,15.0),(25.7,28.8),(34.2,39.1),
                  (46.1,49.8),(55.9,60.2),(70.5,73.5),(77.7,82.2),(89.4,94.55),
                  (107.4,109.8),(115.2,118.5)]
        cuts=[(a,b,z+1.01,z+2.37) for a,b in openings]
        door=(63.98,66.22,z,z+2.35)
        wall(m,"L1-N-ARCADE-INTERIOR-ENCLOSURE",(.27,120.89),(back-.136,back+.137),
             z,top,[*cuts,door],level=lid,group="North arcade",sources=NORTH,
             feature="arcade_porch_back_wall")
        for i,(a,b,z0,z1) in enumerate(cuts):
            framed_opening(m,f"L1-N-ARCADE-BACK-WINDOW-{i+1:02d}",(a,b),(back-.08,back+.068),
                           z0,z1,lid,sources=NORTH,feature="arcade_inset_openings")
        framed_opening(m,"L1-N-ARCADE-PASSAGE-DOOR",door[:2],(back-.067,back+.07),z,z+2.35,
                       lid,pane=False,sources=NORTH,feature="arcade_secondary_entry")
        m.aperture("L1-N-ARCADE-SECONDARY-PASSAGE","L1-N-ARCADE-INTERIOR-ENCLOSURE",(65.1,15.03,z),
                   (65.1,15.96,z),z+.79,z+1.82)
        return
    n=19.15-m.design["center_wall_recess_m"]["north"]
    s=m.design["center_wall_recess_m"]["south"]
    for side,y in (("N",n),("S",s)):
        start=x0+.55
        stop=x1-.55
        units=5 if side=="N" else 4
        pitch=(stop-start)/units
        voids=[]
        trim=Form()
        sources=NORTH if side=="N" else SOUTH
        for i in range(units):
            x=start+pitch*i
            d=(x+.36,x+pitch-.36,z+.90,z+2.44)
            voids.append(d)
            framed_opening(m,f"{lid}-{side}-CORE-CASING-{i+1}",d[:2],(y-.068,y+.068),
                           d[2],d[3],lid,sources=sources,
                           state="photo_estimated" if side=="N" else "inferred",feature="centre_window_groups")
            y0,y1=(y+.10,y+.154) if side=="N" else (y-.152,y-.10)
            trim.box(d[0]-.13,d[0]-.048,y0,y1,z,top,"brick_detail")
            trim.box(d[1]+.049,d[1]+.13,y0,y1,z,top,"brick_detail")
            trim.box(d[0]-.075,d[1]+.075,y0,y1,z+.773,z+.90,"trim")
        wall(m,f"{lid}-{side}-CENTRAL-FACADE",(x0,x1),(y-.118,y+.117),z,top,voids,mat="brick",
             level=lid,group="Facade walls",sources=sources,
             state="photo_estimated" if side=="N" else "inferred",feature=f"{side.lower()}_recessed_middle")
        m.add(f"{lid}-{side}-CORE-SILL-RECESS","trim",trim,level=lid,group="Facade details",
              sources=sources,feature="centre_window_reveals")
    for u in (x0,x1):
        for k,v0,v1 in (("N",n,19.12),("S",.025,s)):
            wall(m,f"{lid}-{k}-{u:.1f}-FACADE-RETURN",(v0,v1),(u-.155,u+.155),z,top,
                 axis="YZ",mat="brick",level=lid,group="Facade walls",sources=NORTH,
                 feature="central_facade_setback_return")

