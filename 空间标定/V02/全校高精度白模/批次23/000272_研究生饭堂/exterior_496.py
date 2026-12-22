"""496 facade openings, west hip, east service deck and the signed north entry."""

import math
from pathlib import Path

import bpy

from geometry_496 import Opening, Parts, clear_wall, joined_box


WEST = ["496-WALK21","496-DRONE24","496-SAT"]
NORTH = ["496-WALK21","496-ENTRY19","496-DAY23","496-SAT"]
SOUTH = ["496-DRONE24","496-CAD24","496-SAT","496-LAYOUT"]
EAST = ["496-CAD24","496-SAT","496-LAYOUT"]


def window_units(axis, fixed, inward, slots):
    trim, glass = Parts(), Parts()
    outer = fixed-inward*.050
    face = fixed+inward*.100
    sill_edge = fixed-inward*.125
    inner = fixed+inward*.235
    frame = sorted((face,face+inward*.061))
    stone = sorted((sill_edge,inner))
    cover = sorted((outer,face+inward*.025))
    for opening in slots:
        a,b,p,q = opening.lo,opening.hi,opening.bottom,opening.top
        rail = .052 if opening.form=="window" else .061
        for pair in ((a,a+rail),(b-rail,b)):
            joined_box(trim,axis,*frame,*pair,p+.004,q-.004,"frame")
        for low,high in ((p+.006,p+.006+rail),(q-.006-rail,q-.006)):
            joined_box(trim,axis,*frame,a+rail,b-rail,low,high,"frame")
        n = 3 if b-a >= 2.7 else 2
        for j in range(1,n):
            m = a+(b-a)*j/n
            joined_box(trim,axis,*frame,m-.027,m+.027,p+rail,q-rail,"frame")
        if q-p > .8:
            middle = p+(q-p)*.65
            joined_box(trim,axis,*frame,a+rail,b-rail,middle-.026,middle+.026,"frame")
        gp = sorted((face+inward*.032,face+inward*.049))
        joined_box(glass,axis,*gp,a+rail+.005,b-rail-.005,p+rail+.006,q-rail-.006,"glass")
        if opening.form=="window":
            joined_box(trim,axis,*stone,a-.052,b+.052,p-.071,p+.003,"plaster")
            joined_box(trim,axis,*cover,a-.065,b+.065,q+.011,q+.068,"band")
            for lo,hi in ((a-.042,a),(b,b+.042)):
                joined_box(trim,axis,*cover,lo,hi,p+.012,q+.010,"plaster")
    return trim,glass


def door_frames(axis,fixed,inward,slots):
    p = Parts()
    d0,d1 = sorted((fixed+inward*.014,fixed+inward*.19))
    for slot in slots:
        for a,b in ((slot.lo,slot.lo+.066),(slot.hi-.066,slot.hi)):
            joined_box(p,axis,d0,d1,a,b,slot.bottom+.008,slot.top,"frame")
        joined_box(p,axis,d0,d1,slot.lo+.066,slot.hi-.066,slot.top-.067,slot.top,"frame")
        if slot.form == "service":
            # The leaf is parked against the jamb, leaving the actual opening usable.
            u0,u1 = sorted((fixed+inward*.16,fixed+inward*.94))
            joined_box(p,axis,u0,u1,slot.lo+.078,slot.lo+.129,slot.bottom+.027,slot.top-.094,"steel")
    return p


def wall(builder, label, level, axis, fixed, inward, span, top, windows, *, finish="wall",
         doors=(), sources=EAST, state="inferred", base=None, details=()):
    z = builder.floors[level] if base is None else base
    bottom,other = sorted((fixed,fixed+inward*.232))
    slots = [Opening(a,b,z+h0,z+h1) for a,b,h0,h1 in windows]
    portal = [Opening(a,b,z,z+h,k) for a,b,h,k in doors]
    core = Parts()
    clear_wall(core,axis,span,bottom,other,z,top,slots+portal,finish)
    key = f"496.{level}.{label}"
    builder.add(f"{key}.Wall",core,"shell","wall",state,sources,level=level,walk="obstacle")
    if slots:
        frame,pane = window_units(axis,fixed,inward,slots)
        builder.add(f"{key}.CasementsAndReveals",frame,"shell","window_frame",state,sources,level=level,walk="obstacle")
        builder.add(f"{key}.Glazing",pane,"shell","window",state,sources,level=level,walk="obstacle")
    if portal:
        frames = door_frames(axis,fixed,inward,portal)
        builder.add(f"{key}.DoorFrames",frames,"shell","door_frame",state,sources,level=level,walk="obstacle")
    trim = Parts()
    out = sorted((fixed-inward*.071,fixed-inward*.004))
    for lo,hi in zip(sorted({span[0],span[1],*(s.lo for s in portal),*(s.hi for s in portal)}),
                     sorted({span[0],span[1],*(s.lo for s in portal),*(s.hi for s in portal)})[1:]):
        if not any(s.lo <= lo and hi <= s.hi for s in portal):
            joined_box(trim,axis,*out,lo,hi,z,z+(.26 if level=="L1" else .17),"plinth" if level=="L1" else "band")
    for a,b,h0,h1,extension,mat in details:
        face = sorted((fixed-inward*extension,fixed+inward*.008))
        joined_box(trim,axis,*face,a,b,z+h0,z+h1,mat)
    builder.add(f"{key}.PlinthAndBands",trim,"shell","trim",state,sources,level=level,walk="obstacle")


def shell(builder):
    b1,l1,l2 = (builder.floors[key] for key in ("B1","L1","L2"))
    l1_top,l2_top,eave = l2-.242,builder.design["roof_z_m"]["eaves"]-.020,builder.design["roof_z_m"]["eaves"]
    portal = builder.design["entry"]["main_candidate"]
    middle,half = portal["local_u_center"],portal["clear_width"]/2
    wall(builder,"NorthEntry","L1","u",43.5,-1,(-11.3,24.3),l1_top,
         [(-9.5,-6.85,.82,2.66),(-5.93,-3.19,.82,2.66),(-2.28,.38,.82,2.66),(1.26,3.52,.85,2.58),
          (5.1,7.45,.87,2.53),(22.1,23.8,.76,2.24)],
         doors=[(middle-half,middle+half,2.58,"public"),(19.02,21.20,2.29,"service")],
         finish="masonry",sources=NORTH,state="photo_estimated",
         details=[(a,a+.28,0,3.24,.115,"masonry") for a in (-10.75,-6.43,-2.87,.78,4.3,7.79,23.94)])
    wall(builder,"WestHip","L1","v",-11.3,1,(17.832,43.268),l1_top,
         [(18.72,21.56,.73,2.70),(22.44,25.12,.73,2.70),(26.00,28.66,.73,2.70),
          (29.58,32.08,.76,2.68),(33.19,35.72,.76,2.68),(36.73,39.38,.79,2.67),(40.31,42.70,.79,2.67)],
         finish="masonry",sources=WEST,state="photo_estimated",
         details=[(a,a+.27,0,3.23,.119,"masonry") for a in (18.04,21.87,25.56,29.04,32.57,36.12,39.80,42.91)])
    wall(builder,"WestHipReturn","L1","u",17.6,1,(-11.3,-5.0),l1_top,
         [(-10.47,-8.21,1.01,2.64),(-7.5,-5.60,1.01,2.64)],sources=WEST,state="photo_estimated")
    wall(builder,"WestInset","L1","v",-5,1,(5.032,17.6),l1_top,
         [(6.04,8.62,1.00,2.52),(9.2,10.9,1.06,2.47),(14.7,16.95,.78,2.67)],
         doors=[(11.66,13.31,2.22,"service")],sources=WEST+SOUTH,state="photo_estimated")
    wall(builder,"WestInsetReturn","L1","u",4.8,1,(-5.0,2.0),l1_top,
         [(-4.1,-2.5,1.36,2.56),(-1.26,.70,1.36,2.56)],sources=SOUTH)
    wall(builder,"LowSouthStep","L1","v",2.0,1,(.43,4.8),l1_top,
         [(.83,2.45,1.06,2.61)],sources=SOUTH)
    wall(builder,"SouthService","L1","u",.2,1,(2.0,24.3),l1_top,
         [(3.1,5.65,1.12,2.55),(7.2,10.32,1.20,2.60),(12.02,15.36,1.10,2.54),(17.1,19.69,1.10,2.54)],
         doors=[(21.39,23.18,2.23,"service")],sources=SOUTH,state="photo_estimated")
    wall(builder,"EastService","L1","v",24.3,-1,(.432,43.268),l1_top,
         [(1.23,3.25,1.20,2.63),(6.58,9.51,1.22,2.60),(10.34,12.50,1.22,2.60),(15.44,18.8,1.18,2.68),
          (20.64,23.0,1.17,2.61),(28.3,31.0,.97,2.71),(35.7,38.1,.91,2.66),(39.6,42.35,.91,2.66)],
         doors=[(24.0,25.60,2.30,"service")],sources=EAST)

    wall(builder,"WestHip","L2","v",-11.3,1,(17.832,43.268),l2_top,
         [(18.72,21.56,.65,2.54),(22.44,25.12,.65,2.54),(26.00,28.66,.63,2.54),
          (29.58,32.08,.63,2.54),(33.19,35.72,.62,2.54),(36.73,39.38,.62,2.54),(40.31,42.70,.73,2.56)],
         sources=WEST,state="photo_estimated",
         details=[(a,a+.25,0,3.04,.09,"band") for a in (18.03,21.88,25.57,29.14,32.62,36.14,39.82,43.0)])
    wall(builder,"North","L2","u",43.5,-1,(-11.3,24.3),l2_top,
         [(-9.68,-7.02,.72,2.57),(-5.92,-3.4,.72,2.58),(-2.25,.38,.72,2.57),(1.55,4.28,.72,2.57),
          (6.1,8.66,.83,2.52),(9.4,11.81,.83,2.52),(12.58,15.18,.83,2.52),(17.21,19.65,.98,2.51),(20.74,23.52,1.0,2.51)],
         sources=NORTH,state="photo_estimated")
    wall(builder,"WestHipReturn","L2","u",17.6,1,(-11.3,-4.3),l2_top,
         [(-10.37,-8.18,.90,2.53),(-7.4,-4.9,.90,2.53)],sources=WEST,state="photo_estimated")
    wall(builder,"WestInset","L2","v",-4.3,1,(7.632,17.6),l2_top,
         [(8.68,10.7,.86,2.43),(11.33,13.42,.86,2.43),(14.65,16.73,.86,2.43)],sources=WEST,state="photo_estimated")
    wall(builder,"UpperSouth","L2","u",7.4,1,(-4.3,24.3),l2_top,
         [(-3.1,-.80,.77,2.48),(.29,2.72,.77,2.48),(3.58,5.66,.78,2.49),(7.47,9.63,.79,2.48),
          (11.2,13.77,1.15,2.48),(15.22,17.29,1.14,2.48),(18.42,21.08,1.12,2.48),(22.06,23.7,1.07,2.53)],
         sources=SOUTH,state="photo_estimated",
         details=[(a,a+.19,.31,2.99,.081,"band") for a in (-3.89,-.38,3.1,6.6,10.6,14.46,17.72,21.55)])
    wall(builder,"East","L2","v",24.3,-1,(7.632,43.268),l2_top,
         [(8.36,10.68,1.07,2.51),(11.4,13.88,1.07,2.51),(15.4,17.72,1.02,2.49),
          (18.7,21.13,1.14,2.48),(22.08,24.67,1.14,2.48),(27.7,30.27,.89,2.54),
          (31.6,33.05,1.23,2.48),(35.48,38.18,.75,2.50),(39.52,42.06,.75,2.50)],sources=EAST)
    # Only the south-facing portion below grade has exterior apertures.
    b1_top=l1-.23
    points=builder.design["projections"]["B1"]
    for i,(a,b) in enumerate(zip(points,points[1:]+points[:1])):
        horizontal=a[1]==b[1]
        axis="u" if horizontal else "v"
        k=0 if horizontal else 1
        span=tuple(sorted((a[k],b[k])))
        sign=1 if (horizontal and b[k]>a[k]) or (not horizontal and b[k]<a[k]) else -1
        daylight=horizontal and a[1]==.2
        wall(builder,f"BasementEdge{i+1:02d}","B1",axis,a[1-k],sign,span,b1_top,
             [(5.05,7.68,.75,2.12),(8.4,10.97,.75,2.12),(17.0,19.27,.75,2.12),(20.34,22.31,.75,2.12)] if daylight else [],
             doors=[(12.15,14.82,2.34,"public")] if daylight else (),
             sources=SOUTH+["496-PAPER15"] if daylight else ["496-LAYOUT"],finish="band")
    glazed_return(builder,l1,l1_top)
    entry_trim(builder,l1,portal)
    exterior_services(builder,l1,l2)


def glazed_return(builder,l1,top):
    frame,glass,base = Parts(), Parts(), Parts()
    u0,u1,v0,v1 = -6.16,-5.018,11.45,13.68
    base.box(u0,v0,l1-.26,u1,v1,l1+.51,"wall")
    base.box(u0-.09,v0-.075,top-.17,u1+.018,v1+.075,top,"deck")
    for i in range(4):
        v=v0+(v1-v0)*i/3
        frame.box(u0-.018,v-.035,l1+.51,u0+.085,v+.035,top-.15,"frame")
    for z in (l1+.51,l1+1.74,top-.188):
        frame.box(u0-.018,v0,z,u0+.085,v1,z+.043,"frame")
    glass.box(u0+.032,v0+.035,l1+.557,u0+.057,v1-.035,top-.189,"glass")
    for a,b in ((v0,v0+.034),(v1-.034,v1)):
        glass.box(u0+.086,a,l1+.55,u1,b,top-.19,"glass")
    for label,p,role in (("Base",base,"wall"),("Mullions",frame,"window_frame"),("Pane",glass,"window")):
        builder.add(f"496.West.GlazedTurn.{label}",p,"shell",role,"photo_estimated",WEST,level="L1",walk="obstacle")


def entry_trim(builder, z, portal):
    u0,u1=portal["canopy_u"]
    v=portal["wall_v"]
    mid=portal["local_u_center"]
    soffit,top=z+2.66,z+3.78
    canopy = Parts()
    canopy.box(u0,v-.115,soffit,u1,v+1.165,top,"plaster")
    canopy.box(u0-.035,v+1.155,top-.045,u1+.035,v+1.222,top+.027,"band")
    canopy.box(u0+.05,v+1.158,soffit+.035,u1-.05,v+1.215,soffit+.089,"band")
    builder.add("496.North.EntryCanopy",canopy,"shell","canopy","photo_estimated",NORTH,level="L1",walk="obstacle")
    trim = Parts()
    for i in range(1,7):
        u=u0+(u1-u0)*i/7
        trim.box(u-.009,v+1.165,soffit+.091,u+.009,v+1.183,top-.048,"seam")
    for u in (9.52,12.0,14.49,17.03,19.48,22.02):
        trim.tube((u,v+.59,soffit-.033),(u,v+.59,soffit),.088,"porcelain",22)
    for u in (8.22,21.95):
        trim.box(u,v-.01,z+2.42,u+.110,v+.49,soffit,"band")
    builder.add("496.North.SoffitLightsAndJointCovers",trim,"shell","trim","photo_estimated",NORTH,level="L1")
    leaves=Parts()
    lo,hi=mid-portal["clear_width"]/2,mid+portal["clear_width"]/2
    # The two gates are open against deep jambs and preserve the middle clear passage.
    for u,sign in ((lo+.092,1),(hi-.092,-1)):
        first=len(leaves.vertices)
        center=u+sign*.35
        for j in range(7):
            yy=v-.10+.101*j
            leaves.tube((u,yy,z+1.0),(u,yy,z+2.17),.019,"steel",8)
        leaves.box(u-.021,v-.130,z+.060,u+.021,v+.590,z+.99,"steel")
        leaves.tube((u,v-.13,z+.997),(u,v+.59,z+.997),.038,"frame",8)
        for k in range(1,9):
            angle=math.pi*k/8
            prev=math.pi*(k-1)/8
            a=(u,v+.234+math.cos(prev)*.345,z+2.18+math.sin(prev)*.328)
            b=(u,v+.234+math.cos(angle)*.345,z+2.18+math.sin(angle)*.328)
            leaves.tube(a,b,.019,"steel",8)
            if k<8:
                leaves.tube((u,v+.234,z+2.182),b,.010,"steel",8)
        for k in range(1,7):
            h=z+1.05+k*.096
            leaves.tube((u,v-.11,h),(u,v+.58,h),.013,"steel",8)
        leaves.tube((center,v-.115,z+1.04),(center+sign*.20,v-.115,z+1.04),.024,"frame",10)
        leaves.tube((u,v+.59,z+1.0),(u,v+.59,z+2.18),.025,"frame",10)
        theta=math.radians(32)*sign
        co,si=math.cos(theta),math.sin(theta)
        for i in range(first,len(leaves.vertices)):
            x,y,h=leaves.vertices[i]
            dx,dy=x-u,(y-v)*1.24
            leaves.vertices[i]=(u+co*dx+si*dy,v-si*dx+co*dy,h)
    builder.add("496.North.OpenArchedGrilleGates",leaves,"shell","door_leaf","photo_estimated",NORTH,level="L1",walk="obstacle")
    side=Parts()
    for a,b in ((19.09,20.088),(20.128,21.135)):
        side.box(a,v-.11,z+.040,b,v-.047,z+1.048,"steel")
        side.box(a,v-.109,z+2.178,b,v-.048,z+2.232,"frame")
        for q in (a,a+.49,b-.033):
            side.box(q,v-.11,z+1.049,q+.032,v-.048,z+2.180,"frame")
        for j in range(1,8):
            x=a+(b-a)*j/8
            side.tube((x,v-.089,z+1.050),(x,v-.089,z+2.178),.014,"steel",8)
        for h in (1.331,1.642,1.954):
            side.tube((a,v-.095,z+h),(b,v-.095,z+h),.012,"steel",8)
        x=(a+b)/2
        side.tube((x,v-.038,z+.79),(x,v-.038,z+.935),.021,"frame",10)
    builder.add("496.North.AdjacentPanelledServiceGate",side,"shell","door_leaf","photo_estimated",NORTH,level="L1",walk="obstacle")
    facing=Parts()
    for a,b in ((15.52,16.40),(16.41,17.287),(17.297,18.170),(18.180,18.875)):
        for low,high in ((.28,.99),(1.001,1.76),(1.771,2.565)):
            facing.box(a,v+.003,z+low,b,v+.023,z+high,"masonry")
    for k,xx in enumerate((15.81,16.61,17.41,18.21)):
        h=z+1.987+(k%2)*.017
        facing.box(xx-.313,v+.023,h,xx+.326,v+.053,h+.304,"accent")
        facing.box(xx-.283,v+.052,h+.027,xx+.294,v+.068,h+.275,"plaster")
    builder.add("496.North.EntryFacingJointsAndPlaques",facing,"shell","trim","photo_estimated",NORTH,level="L1")
    sign=Parts()
    font = Path("C:/Windows/Fonts/msyh.ttc")
    if font.exists():
        font_asset=bpy.data.fonts.load(str(font),check_existing=True)
        for u,char in zip((18.11,15.99,13.85,11.37),"学一食堂"):
            glyph=bpy.data.curves.new(f"496 Sign {char}",type="FONT")
            glyph.font=font_asset
            glyph.body=char
            glyph.align_x="CENTER"
            glyph.align_y="CENTER"
            glyph.size=.85
            glyph.extrude=.020
            obj=bpy.data.objects.new("temporary inscription",glyph)
            builder.diagnostics.objects.link(obj)
            bpy.context.view_layer.update()
            ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh=ev.to_mesh()
            sign.mesh([(u-q.co.x,v+1.179+q.co.z,soffit+.597+q.co.y) for q in mesh.vertices],
                      [tuple(f.vertices) for f in mesh.polygons],"text")
            ev.to_mesh_clear()
            bpy.data.objects.remove(obj,do_unlink=True)
            bpy.data.curves.remove(glyph)
        builder.add("496.North.IndividualSignCharacters",sign,"shell","inscription","documented",NORTH,level="L1")


def exterior_services(builder,l1,l2):
    parts=Parts()
    for u,v,start in ((24.52,33.8,l1+.53),(24.52,6.34,l1+.43),(-11.52,42.98,l1+.11),
                      (-11.53,18.0,l1+.06),(23.95,.02,l1+.24),(3.55,.03,l1+.19)):
        end = l2+2.85 if v>7 else l2-.38
        parts.tube((u,v,start+.17),(u,v,end),.053,"frame",12)
        parts.tube((u,v,start+.17),(u-.19 if u>10 else u+.19,v,start+.039),.053,"frame",12)
        for hh in (l1+.94,l1+2.97,l2+1.82):
            if hh < end:
                parts.tube((u,v,hh-.03),(u,v,hh+.03),.073,"band",12)
                if u>24.3 or u<-11.3:
                    wall_u=24.29 if u>24.3 else -11.29
                    parts.tube((u,v,hh),(wall_u,v,hh),.026,"frame",10)
                else:
                    parts.tube((u,v,hh),(u,.223,hh),.026,"frame",10)
    vent=Parts()
    for v in (15.0,19.5,23.35):
        vent.box(24.3,v-.39,l1+1.36,24.52,v+.39,l1+1.79,"shadow")
        for h in range(5):
            z=l1+1.41+h*.070
            vent.box(24.48,v-.353,z,24.565,v+.353,z+.024,"steel")
    builder.add("496.Outer.RainwaterPipes",parts,"shell","downspout","inferred",WEST+EAST,walk="obstacle")
    builder.add("496.East.KitchenLouvers",vent,"shell","louver","inferred",EAST,level="L1",walk="obstacle")


def roof(builder):
    p=builder.design["projections"]
    meta=builder.design["roof_z_m"]
    u0,v0,u1,v1=p["west_hip_surround"]
    h,r=meta["eaves"],meta["hip_ridge"]
    u=(u0+u1)/2
    ridge_ends=((u,23.92,r),(u,37.22,r))
    ground=[(u0,v0,h),(u1,v0,h),(u1,v1,h),(u0,v1,h)]
    exterior=[*ground,*ridge_ends]
    faces=[(0,1,4),(1,2,5,4),(2,3,5),(3,0,4,5)]
    hip=Parts()
    hip.mesh(exterior+[(x,y,z-.18) for x,y,z in exterior],
             faces+[tuple(6+i for i in reversed(f)) for f in faces]+[(i,i+6,(i+1)%4+6,(i+1)%4) for i in range(4)],"roof")
    builder.add("496.Roof.WestHippedShell",hip,"roof","roof","photo_estimated",WEST,walk="obstacle")
    edges=Parts()
    for i,j in ((0,4),(1,4),(2,5),(3,5),(4,5)):
        a,b=exterior[i],exterior[j]
        edges.tube((a[0],a[1],a[2]+.018),(b[0],b[1],b[2]+.018),.042,"seam",8)
    for lo,hi in zip(ground,ground[1:]+ground[:1]):
        a=(lo[0],lo[1],h-.090)
        b=(hi[0],hi[1],h-.090)
        edges.tube(a,b,.091,"band",10)
    for v in (19.44,23.10,28.6,33.9,39.65):
        u_v=-9.70
        rise=min((u_v-u0)/(u-u0),(v-v0)/(23.92-v0),(v1-v)/(v1-37.22))*(r-h)
        z=h+rise-.11
        edges.tube((u_v,v,z),(u_v,v,z+.49),.105,"plaster",12)
        edges.tube((u_v,v,z+.43),(u_v,v,z+.52),.155,"plaster",12)
    builder.add("496.Roof.WestSeamGuttersBreathers",edges,"roof","roof_trim","photo_estimated",WEST)
    deck=Parts()
    deck.box(5.63,7.08,20.923,24.63,43.83,meta["deck_top"],"deck")
    deck.box(-4.62,7.08,20.923,5.63,17.26,meta["deck_top"],"deck")
    deck.box(5.22,17.26,20.54,5.66,43.83,20.923,"deck")
    deck.box(2.0,-.147,17.335,24.63,7.08,meta["south_extension_top"],"deck")
    deck.box(-5.16,4.65,17.335,2.0,7.08,meta["south_extension_top"],"deck")
    builder.add("496.Roof.EastAndSouthSteppedDecks",deck,"roof","roof","photo_estimated",SOUTH+EAST,walk="obstacle")
    parapet=Parts()
    z0,z1=meta["deck_top"],meta["deck_parapet"]
    for a,b,c,d in ((5.64,43.64,24.63,43.83),(24.44,7.08,24.63,43.64),(-4.62,7.08,24.44,7.27),
                    (-4.62,7.27,-4.43,17.26),(-4.43,17.073,5.63,17.26)):
        parapet.box(a,b,z0,c,d,z1,"plaster")
        parapet.box(a-.027,b-.027,z1,c+.027,d+.027,z1+.069,"band")
    for a,b,c,d in ((2,-.147,24.63,.02),(24.45,.02,24.63,6.85),(-5.16,4.65,2,4.84)):
        parapet.box(a,b,meta["south_extension_top"],c,d,meta["south_extension_top"]+.40,"plaster")
    parapet.box(5.52,17.26,h-.023,5.635,43.83,h+.024,"seam")
    builder.add("496.Roof.EastParapetsAndCoping",parapet,"roof","roof_trim","photo_estimated",SOUTH+EAST,walk="obstacle")
    equipment=Parts()
    equipment.box(15.98,12.78,z0,20.81,16.81,22.99,"plaster")
    equipment.box(15.76,12.55,22.99,21.02,17.03,meta["service_headhouse_top"],"roof")
    equipment.box(9.20,25.08,z0,11.87,26.93,22.04,"band")
    equipment.box(9.11,24.98,22.04,11.98,27.03,22.18,"deck")
    for u,v in ((7.65,18.18),(13.25,10.6),(19.34,20.35),(10.01,23.4),(11.74,36.25),(21.75,31.04)):
        equipment.box(u-.42,v-.43,z0,u+.42,v+.43,z0+.20,"band")
        equipment.tube((u,v,z0+.20),(u,v,z0+.62),.23,"steel",18)
        equipment.tube((u,v,z0+.61),(u,v,z0+.76),.28,"steel",18,top_radius=.22)
    for x in (13.12,20.76):
        for y in (29.0,40.8):
            equipment.box(x-.075,y-.075,z0,x+.075,y+.075,z0+1.06,"steel")
        equipment.box(x-.082,28.85,z0+1.064,x+.082,40.95,z0+1.17,"frame")
    for j in range(12):
        y=29.02+j*1.055
        equipment.tube((13.12,y,z0+1.17),(20.76,y,z0+1.17),.068,"seam",8)
    equipment.box(13.09,38.05,z0+1.225,20.79,40.97,z0+1.313,"deck")
    for z in (21.55,21.73,21.91,22.09,22.27):
        equipment.box(16.02,12.738,z,17.3,12.78,z+.07,"filter")
    builder.add("496.Roof.ServiceHousingFramesAndFans",equipment,"roof","roof_equipment","photo_estimated",SOUTH+EAST,walk="obstacle")
    builder.control("496.Roof.WestHippedShell",ridge_ends[1])
