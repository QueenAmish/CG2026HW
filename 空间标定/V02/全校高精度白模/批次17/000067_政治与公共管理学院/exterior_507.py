"""Building 507's south verandas, north entrance porch, and four exterior faces."""

from math import cos, radians, sin, tau

from geometry import Aperture, EAVE_Z, Face, GALLERY, Mesh, NORTH, P0, P1, PLAN
from geometry import SOIL_Z, SOUTH, SRC_E, SRC_N, SRC_PLAN, SRC_S, SRC_W
from geometry import U0, U1, V0, V1, VP, Z, lerp, wall_sections
from north_507 import build_north

SOUTH_ARCADE = Face("u", V0, -1)
SOUTH_INNER = Face("u", GALLERY, -1)
CENTRAL_PIERS = PLAN["facade"]["south"]["bays_boundaries_u_m"][5:7]


def shell_wall(b, name, face, a, c, bottom, top, width, apertures, source,
               level, state="photo_estimated", material="brick"):
    mesh = wall_sections(face, a, c, bottom, top, width, apertures, material)
    return b.add(name, mesh, "wall", source, state=state, level=level, walk="obstacle")


def arc_band(frame, aperture, thickness=.13, y0=.001, y1=.055, material="brick_light", pieces=15):
    mesh = Mesh()
    for index in range(pieces):
        ta = lerp(aperture.left, aperture.right, index / pieces)
        tb = lerp(aperture.left, aperture.right, (index + 1) / pieces)
        va,vb = ta+.003,tb-.003
        za,zb = aperture.z(va),aperture.z(vb)
        frame.shape(mesh,[(va,za),(vb,zb),(vb,zb+thickness),(va,za+thickness)],
                    y0,y1,material if index % 6 else "brick_recess")
    return mesh


def fit_window(b, id, frame, slot, wall_id, level, src, state="photo_estimated",
               outside_trim=True, mullions=3):
    frame_body=Mesh()
    side=slot.width
    x=slot.center
    lo=slot.bottom
    left,right=slot.left,slot.right
    inset0,inset1=-.193,-.117
    for a,c in [(left,left+.068),(right-.068,right)]:
        frame.rect(frame_body,a,c,lo,slot.z((a+c)/2),inset0,inset1,"timber")
    frame.rect(frame_body,left,right,lo,lo+.066,inset0,inset1,"timber")
    arc=slot.arc()
    for (a,za),(c,zc) in zip(arc[:-1],arc[1:]):
        frame.shape(frame_body,[(a,za-.070),(c,zc-.070),(c,zc),(a,za)],
                    inset0,inset1,"timber")
    for number in range(1,mullions):
        t=lerp(left+.053,right-.053,number/mullions)
        frame.rect(frame_body,t-.022,t+.022,lo+.055,slot.z(t)-.057,inset0-.006,inset1+.011,"timber")
    for ratio in (.37,.73):
        z=lo+(slot.head-lo)*ratio
        frame.rect(frame_body,left+.047,right-.047,z-.022,z+.024,inset0-.004,inset1+.007,"timber_light")
    poly=[(left+.059,lo+.055),(right-.059,lo+.055)]
    poly.extend((t,slot.z(t)-.068) for t in reversed([lerp(left+.059,right-.059,k/16) for k in range(17)]))
    pane=frame.shape(Mesh(),poly,-.168,-.157,"glass")
    b.add(id+"-PANE",pane,"window",src,state=state,level=level,walk="obstacle",
          properties={"opening_width_m":side})
    b.add(id+"-CASEMENT",frame_body,"window_frame",src,state=state,level=level)
    if outside_trim:
        sill=Mesh()
        frame.rect(sill,left-.12,right+.12,lo-.104,lo-.039,-.208,.117,"stone")
        frame.rect(sill,left-.145,right+.145,lo-.043,lo+.005,-.215,.154,"stone")
        if slot.bow:
            sill.combine(arc_band(frame,slot,thickness=.135,pieces=15))
        else:
            frame.rect(sill,left-.115,right+.115,slot.head+.015,slot.head+.139,-.026,.071,"stone")
        b.add(id+"-SILL-LINTEL",sill,"window_reveal",src,state=state,level=level)
    b.opening(id,frame,slot,wall_id,level)


def open_leaf(frame, slot, t0, width, direction, angle=79, compound=False, glazing=True, hinge_depth=.105):
    """Assemble a correctly hinged timber sash in the open display position."""
    leaf=Mesh()
    angle=radians(angle)
    base=slot.bottom+.025
    height=min(slot.head-slot.bottom-.154,2.36)
    for x in (0.0,width-.083):
        leaf.box(x,x+.083,-.025,.027,base,base+height,"timber")
    for z,h in [(base,.142),(base+.47,.074),(base+height-.074,.074)]:
        leaf.box(.064,width-.072,-.025,.027,z,z+h,"timber")
    if glazing:
        leaf.box(.074,width-.080,-.014,.012,base+.517,base+height-.068,"glass")
        leaf.box(.078,width-.086,-.022,.019,base+.11,base+.467,"timber_light")
        for z in (base+.815,base+1.14,base+1.47,base+1.80):
            if z<base+height-.10:
                leaf.box(.069,width-.076,-.027,.029,z-.019,z+.019,"timber_light")
        leaf.box(width/2-.019,width/2+.019,-.028,.03,base+.52,base+height-.063,"timber")
    else:
        leaf.box(.072,width-.075,-.019,.018,base+.13,base+height-.08,"timber_light")
        for level in (base+.19,base+.96,base+1.47):
            leaf.box(.101,width-.105,-.025,-.019,level,level+.027,"trim")
    leaf.rod((width-.13,-.075,base+1.06),(width-.13,-.023,base+1.06),.021,"metal",9)
    leaf.rod((width-.13,-.075,base+1.06),(width-.245,-.073,base+1.06),.020,"metal",9)
    if compound:
        for z in (base+.37,base+1.76):
            leaf.rod((.015,-.031,z-.04),(.015,-.031,z+.05),.024,"metal",9)

    def turned(p):
        x,d,z=p
        distance=direction*(x*cos(angle)-d*sin(angle))
        depth=-hinge_depth-x*sin(angle)-d*cos(angle)
        return frame.xyz(t0+distance,depth,z)

    return Mesh().combine(leaf,turned)


def fit_door(b,id,face,slot,wall_id,level,src,state="inferred",double=False,ceremonial=False, sweep=79, hinge_depth=.105):
    casing=Mesh()
    left,right=slot.left,slot.right
    if ceremonial:
        rim=.105
        depth0,depth1=-.23,.055
    else:
        rim=.061
        depth0,depth1=-.196,-.042
    for a,c in [(left,left+rim),(right-rim,right)]:
        face.rect(casing,a,c,slot.bottom,slot.z((a+c)/2),depth0,depth1,"timber")
    for (a,za),(c,zc) in zip(slot.arc()[:-1],slot.arc()[1:]):
        face.shape(casing,[(a,za-rim),(c,zc-rim),(c,zc),(a,za)],depth0,depth1,"timber")
    if slot.bow:
        lower=slot.head-slot.bow-.168
        face.rect(casing,left+rim,right-rim,lower-.028,lower+.025,depth0,depth1,"timber")
        arch_top=[(t,z-.092) for t,z in reversed(slot.arc())]
        face.shape(casing,[(left+.086,lower),(right-.086,lower)]+arch_top,-.13,-.117,"glass")
    b.add(id+"-FRAME",casing,"door_frame",src,state=state,level=level,walk="obstacle")
    if double:
        size=slot.width/2-.075
        for tag,hinge,sign in [("LEFT",left+.071,1),("RIGHT",right-.071,-1)]:
            leaf=open_leaf(face,slot,hinge,size,sign,angle=sweep,compound=True,glazing=ceremonial,hinge_depth=hinge_depth)
            b.add(f"{id}-{tag}-OPEN",leaf,"door",src,state=state,level=level,walk="obstacle",
                  properties={"opening_pose_degrees":sweep,"hinged_leaf":True})
    else:
        leaf=open_leaf(face,slot,left+.057,slot.width-.111,1,angle=86,glazing=ceremonial)
        b.add(id+"-OPEN",leaf,"door",src,state=state,level=level,walk="obstacle",
              properties={"opening_pose_degrees":86,"hinged_leaf":True})
    b.opening(id,face,slot,wall_id,level)


def foundation(b):
    # Individual plinth sides follow the retained rise to the actual first gallery.
    for label,frame,a,c,source in (
        ("S",SOUTH_ARCADE,U0,U1,SRC_S),
        ("E",Face("v",U1,1),V0,V1-.34,SRC_E),("W",Face("v",U0,-1),V0,V1-.34,SRC_W)):
        face=Mesh()
        frame.rect(face,a,c,SOIL_Z-.095,Z[0]-.072,-.33,.023,"stone_dark")
        frame.rect(face,a,c,Z[0]-.072,Z[0],-.32,.049,"stone")
        b.add("507-PLINTH-"+label,face,"foundation",source,state="photo_estimated",level="L1")
    body=Mesh().box(U0+.16,U1-.16,V0+.16,V1-.12,SOIL_Z-.21,Z[0]-.18,"stone_dark")
    body.box(P0+.02,P1-.02,V1-.12,VP-.12,SOIL_Z-.21,Z[0]-.18,"stone_dark")
    b.add("507-PERIMETER-FOOTING",body,"foundation",SRC_PLAN,level="L1",walk="obstacle")


def brick_panel(piece, left, right, vface, z, lvl, idx):
    width=right-left
    piece.box(left,right,vface+.115,vface+.245,z+.075,z+.803,"brick_recess")
    for x in (left,(left+right)/2-.077,right-.155):
        piece.box(x,x+.155,vface-.004,vface+.245,z+.042,z+.83,"brick")
    for k in range(2):
        a=left+.16+k*width/2
        c=left+(k+1)*width/2-.098
        for row in range(8):
            pitch=.075
            ypos=vface+.098
            lo=z+.130+pitch*row
            x=a-(.13 if row%2 else 0)
            while x < c:
                sta,end=max(a,x)+.005,min(c,x+.247)-.005
                if end>sta:
                    piece.box(sta,end,ypos,ypos+.020,lo,lo+.067,
                              "brick_light" if (int((x-a)*4)+row+idx)%7==0 else "brick")
                x+=.253
        for j in range(max(1,int((c-a)/.095))):
            x=a+j*.095
            piece.box(x,min(x+.074,c),vface+.064,vface+.153,z+.742,z+.832,"brick_shadow")
    piece.box(left,right,vface-.044,vface+.273,z+.813,z+.922,"trim")
    piece.box(left,right,vface-.021,vface+.273,z-.003,z+.145,"brick_light")


def arcade(b):
    gaps=PLAN["facade"]["south"]["bays_boundaries_u_m"]
    vface=V0-.016
    for i,z in enumerate(Z):
        level=f"L{i+1}"
        roofline=Z[i+1]-.215 if i<2 else EAVE_Z-.13
        edge=Mesh()
        spans=((U0-.02,CENTRAL_PIERS[0]-.354),(CENTRAL_PIERS[0]+.354,CENTRAL_PIERS[1]-.354),
               (CENTRAL_PIERS[1]+.354,U1+.02))
        for a,c in spans:
            edge.box(a,c,V0-.118,V0+.48,roofline,roofline+.185,"trim")
            edge.box(a,c,V0-.146,V0+.49,roofline+.126,roofline+.197,"stone")
            if i:
                edge.box(a,c,V0-.092,V0+.32,z-.112,z+.034,"trim")
        b.add(f"507-S-ARCADE-ENTABLATURE-{level}",edge,"stringcourse",SRC_S,state="photo_estimated",level=level)
        for j,u in enumerate(gaps):
            if j in (5,6):
                continue
            brick=j in (0,len(gaps)-1)
            x=max(U0+.22,min(U1-.22,u))
            shaft_width=.465 if brick else (.466 if i==0 else .425)
            base_width=shaft_width+.13
            mat="brick" if brick else "trim"
            column=Mesh()
            column.box(x-base_width/2,x+base_width/2,vface-.005,vface+.565,z,z+.164,mat)
            column.box(x-shaft_width/2,x+shaft_width/2,vface+.056,vface+.49,z+.149,roofline-.172,mat)
            for tier,w in enumerate((shaft_width+.062,shaft_width+.143)):
                a=roofline-.186+tier*.072
                column.box(x-w/2,x+w/2,vface+.018-tier*.031,vface+.533+tier*.025,a,a+.068,mat)
            b.add(f"507-S-ARCADE-SQUARE-PIER-{level}-{j:02}",column,"pilaster",SRC_S,state="photo_estimated",
                  level=level,walk="obstacle")
        for k,(a,c) in enumerate(zip(gaps[:-1],gaps[1:]),1):
            if i == 0 and k == 6:
                continue
            panel=Mesh()
            brick_panel(panel,a+.20,c-.20,vface,z,level,k)
            b.add(f"507-S-RECESSED-BRICK-PARAPET-{level}-{k:02}",panel,"guardrail",SRC_S,
                  state="photo_estimated",level=level,walk="obstacle")
    for index,u in enumerate(CENTRAL_PIERS,1):
        pier=Mesh()
        pier.box(u-.354,u+.354,V0-.104,V0+.561,SOIL_Z-.10,EAVE_Z-.49,"brick")
        pier.box(u-.390,u+.390,V0-.14,V0+.580,SOIL_Z-.073,Z[0]+.04,"stone_dark")
        for i in range(3):
            w=.371+i*.046
            z=EAVE_Z-.62+i*.105
            pier.box(u-w,u+w,V0-.122-i*.024,V0+.576,z,z+.083,"brick_light" if i==1 else "brick")
        for row in range(round((EAVE_Z-Z[0]-.68)/.077)):
            z=Z[0]+.058+row*.077
            for k in range(3):
                a=u-.353+k*.235
                if (row+k)%7 not in (1,4):
                    pier.box(a+.005,a+.227,V0-.111,V0-.103,z,z+.069,
                             "brick_light" if (row+2*k)%5==0 else "brick")
        b.add(f"507-S-FULL-HEIGHT-BRICK-PIER-{index}",pier,"pilaster",SRC_S,
              state="photo_estimated",spans=("L1","L2","L3"),walk="obstacle")

    mouth=Mesh()
    s=SOUTH
    face=SOUTH_ARCADE
    face.rect(mouth,s-1.292,s-1.077,Z[0],Z[0]+2.610,-.201,.166,"stone")
    face.rect(mouth,s+1.077,s+1.292,Z[0],Z[0]+2.610,-.201,.166,"stone")
    face.rect(mouth,s-1.304,s+1.304,Z[0]+2.408,Z[0]+2.637,-.203,.187,"stone")
    face.rect(mouth,s-1.348,s+1.348,Z[0]+2.603,Z[0]+2.683,-.205,.216,"stone")
    face.rect(mouth,s-1.166,s+1.166,Z[0]+2.686,Z[0]+3.126,-.163,.122,"timber")
    face.rect(mouth,s-1.10,s+1.10,Z[0]+2.743,Z[0]+3.089,.120,.143,"timber_light")
    face.rect(mouth,s-1.28,s+1.28,Z[0]+3.091,Z[0]+3.160,-.169,.179,"trim")
    b.add("507-S-PORTAL-STONE-AND-PANEL",mouth,"door_frame",SRC_S,state="photo_estimated",level="L1",walk="obstacle")
    marker=Mesh()
    face.rect(marker,s-1.976,s-1.565,Z[0]+1.02,Z[0]+1.52,.10,.14,"stone_dark")
    b.add("507-S-DOOR-NUMBER-PLATE",marker,"signage",SRC_S,state="photo_estimated",level="L1")
    b.lettering("507-S-IASH-PLAQUE","中山大学人文高等研究院",face,s,.146,Z[0]+2.922,.193,
                SRC_S,material="dark")
    b.lettering("507-S-NUMBER-GLYPHS","507",face,s-1.775,.143,Z[0]+1.123,.111,SRC_S,material="paper")

    for tag,hinge,sign in (("LEFT",s-1.061,1),("RIGHT",s+1.061,-1)):
        gate=Mesh()
        w=1.03
        bottom=Z[0]+.022
        def top(x):
            return Z[0]+.776+.336*sin(x/w*1.42)
        for x in (0.,w-.066):
            gate.box(x,x+.061,-.034,.041,bottom,top(x+.03),"timber")
        gate.box(.032,w-.028,-.041,.045,bottom,bottom+.082,"timber")
        gate.box(.041,w-.040,-.039,.041,bottom+.496,bottom+.566,"timber")
        for i in range(12):
            a,c=w*i/12,w*(i+1)/12
            gate.beam((a,0,top(a)),(c,0,top(c)),.060,.064,"timber")
        for i in range(1,10):
            x=lerp(.054,w-.06,i/10)
            gate.box(x-.018,x+.018,-.021,.023,bottom+.564,top(x),"timber")
        # Crossing timber strips form the low lattice on both hinged gate leaves.
        for i in range(-5,8):
            for slope in (-1,1):
                v0=bottom+.066
                v1=bottom+.505
                x=i*.141+.02
                xa,xb=max(.052,min(x,x+slope*.439)),min(w-.055,max(x,x+slope*.439))
                if xa>=xb:
                    continue
                za,zb=v0+(xa-x)/slope,v0+(xb-x)/slope
                gate.beam((xa,.004*slope,za),(xb,.004*slope,zb),.023,.024,"timber")
        angle=radians(71)
        def yaw(p):
            x,d,z=p
            return hinge+sign*(x*cos(angle)-d*sin(angle)),V0+.185+x*sin(angle)+d*cos(angle),z
        b.add(f"507-S-PORTAL-LATTICE-{tag}",Mesh().combine(gate,yaw),"door",SRC_S,state="photo_estimated",
              level="L1",walk="obstacle",properties={"opening_pose_degrees":71,"hinged_leaf":True})
    fixtures=Mesh()
    for i,z in enumerate(Z):
        under=Z[i+1]-.235 if i<2 else EAVE_Z-.15
        for left,right in zip(gaps[:-1],gaps[1:]):
            x=(left+right)/2
            y=1.60
            fixtures.rod((x,y,under-.025),(x,y,under),.108,"metal",14)
            fixtures.rod((x,y,under-.207),(x,y,under-.025),.024,"dark",9)
            fixtures.rod((x,y,under-.247),(x,y,under-.198),.064,"metal",12)
            rings=[(-.131,.023),(-.113,.068),(-.078,.111),(-.030,.128),
                   (.025,.128),(.073,.111),(.106,.072),(.123,.034)]
            center=under-.365
            pts=[(x+r*cos(tau*k/16),y+r*sin(tau*k/16),center+dz)
                 for dz,r in rings for k in range(16)]
            faces=[tuple(range(15,-1,-1)),tuple(range(112,128))]
            faces.extend((row*16+k,row*16+(k+1)%16,(row+1)*16+(k+1)%16,(row+1)*16+k)
                         for row in range(7) for k in range(16))
            fixtures.add(pts,faces,"paper")
    pendants=b.add("507-S-ARCADE-BARE-GLASS-PENDANTS",fixtures,"equipment",SRC_S,
                   state="photo_estimated",spans=("L1","L2","L3"))
    for face in pendants.data.polygons:
        if pendants.data.materials[face.material_index].name=="paper":
            face.use_smooth=True


def short_ends(b):
    for suffix,data_key,u,sign,src in (("E","east",U1,1,SRC_E),("W","west",U0,-1,SRC_W)):
        f=Face("v",u,sign)
        layout=PLAN["facade"][data_key]
        for i,z in enumerate(Z):
            level=f"L{i+1}"
            top=Z[i+1] if i<2 else EAVE_Z-.064
            slots=[Aperture(v,1.37 if j==0 else 1.51,z+.60,z+2.73,.23 if i==0 else 0)
                   for j,v in enumerate(layout["main_window_v_m"])]
            slots.append(Aperture((layout["narrow_south_axis_v_m"] if data_key=="east" else layout["narrow_gallery_axis_v_m"]),.68,z+.72,z+2.59,.16 if i==0 else 0))
            wall=f"507-{suffix}-END-WALL-{level}"
            shell_wall(b,wall,f,V0+.44,V1-.015,z,top,.35,slots,src,level,"inferred")
            for j,slot in enumerate(slots,1):
                fit_window(b,f"{wall}-WINDOW-{j:02}",f,slot,wall,level,src,"inferred",
                           mullions=2 if slot.width>1.0 else 1)
            trims=Mesh()
            f.rect(trims,V0+.443,V1-.016,top-.137,top-.075,-.046,.072,"brick_light")
            f.rect(trims,V0+.445,V0+.685,z+.05,top-.131,-.018,.109,"brick")
            f.rect(trims,V1-.231,V1-.017,z+.051,top-.131,-.01,.080,"brick")
            b.add(wall+"-CORNERS",trims,"pilaster",src,state="inferred",level=level)


def gallery_back(b):
    for i,z in enumerate(Z):
        level=f"L{i+1}"
        top=Z[i+1]-.025 if i<2 else EAVE_Z-.08
        central=Aperture(SOUTH if i==0 else 21.09,2.48 if i==0 else 1.88,z,z+2.76,.24)
        slots=[(central,"CENTRAL",None)]
        for room in PLAN["rooms"][level]:
            a,c=room["u_m"]
            center=room["door_u_m"]
            door_width=1.56 if room["id"]=="L1-105" else .99
            door=Aperture(center,door_width,z,z+2.38,.135 if i==0 else .089)
            slots.append((door,"ROOM",room))
            for direction,boundary in ((-1,a),(1,c)):
                clear=abs(boundary-center)-door_width/2
                if clear>1.27 and room["use"]!="sanitary":
                    t=center+direction*(door_width/2+.28+(min(clear-.48,1.55))/2)
                    width=min(clear-.48,1.55)
                    slots.append((Aperture(t,width,z+.88,z+2.46,.12),"WINDOW",room))
        wall=f"507-S-RECESSED-INTERIOR-WALL-{level}"
        shell_wall(b,wall,SOUTH_INNER,U0+.328,U1-.328,z,top,.24,[x[0] for x in slots],
                   SRC_S+("507-IASH-USE",),level,"inferred","plaster" if i==0 else "brick")
        for n,(slot,kind,room) in enumerate(slots,1):
            id=f"507-{level}-GALLERY-{n:02}"
            if i and kind in {"ROOM","WINDOW"}:
                reveal=arc_band(SOUTH_INNER,slot,.116,.002,.043,"brick_light",13)
                SOUTH_INNER.rect(reveal,slot.left-.057,slot.left+.005,slot.z(slot.left)-.167,
                                slot.z(slot.left)+.004,-.070,.035,"brick")
                SOUTH_INNER.rect(reveal,slot.right-.006,slot.right+.056,slot.z(slot.right)-.167,
                                slot.z(slot.right)+.004,-.070,.035,"brick")
                b.add(id+"-ARCH-BRICK-REVEAL",reveal,"window_reveal",SRC_S,
                      state="photo_estimated",level=level)
            if kind=="WINDOW":
                fit_window(b,id,SOUTH_INNER,slot,wall,level,SRC_S,"inferred",False,mullions=2)
            elif kind=="CENTRAL":
                if i==0:
                    fit_door(b,"507-S-INNER-ARCHED-DOUBLE-DOOR",SOUTH_INNER,slot,wall,level,SRC_S,
                             "photo_estimated",double=True,ceremonial=True,sweep=152,hinge_depth=.273)
                else:
                    beam=arc_band(SOUTH_INNER,slot,.102,.006,.059,"brick_light")
                    b.add(id+"-ARCH-TRIM",beam,"door_frame",SRC_S,state="inferred",level=level)
                    b.opening(id,SOUTH_INNER,slot,wall,level)
            else:
                fit_door(b,id,SOUTH_INNER,slot,wall,level,SRC_PLAN+("507-105",),
                         double=room["id"]=="L1-105")
                if room["id"]=="L1-105":
                    mark=Mesh()
                    x=slot.right+.245
                    SOUTH_INNER.rect(mark,x-.112,x+.111,z+1.439,z+1.590,.003,.021,"stone_dark")
                    b.add("507-L1-STUDY-105-ROOM-ID-PLATE",mark,"signage",("507-105",),state="inferred",level=level)
                    b.lettering("507-L1-ROOM-105-ID","105",SOUTH_INNER,x,.024,z+1.510,.100,
                                ("507-105",),material="paper")


def exterior(building):
    foundation(building)
    arcade(building)
    build_north(building)
    short_ends(building)
    gallery_back(building)
