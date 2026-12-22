"""North elevation of Building 507 after review against the August 2026 photos.

The broad structural piers, lower brick breastwalls and locally recessed window
stacks are separately editable. The center doorway is reconstructed as a nearly
flush brick arch with embedded stonework and deeply set timber joinery.
"""

from math import cos, hypot, radians, sin, sqrt, tau

from geometry import Aperture, EAVE_Z, Face, Mesh, NORTH, P0, P1, PLAN, SOIL_Z, SRC_N
from geometry import U0, U1, V1, VP, Z, lerp, wall_sections

DETAIL = PLAN["north_revision"]
WING = Face("u", V1 + DETAIL["bay_face_offset_from_north_m"], 1)
ENTRY = Face("u", VP, 1)
STONE_TOP = SOIL_Z + .153
COURSE = .074
BRICK = .235
JOINT = .009


def branch_bays():
    row = PLAN["facade"]["north_wing"]
    return (("W", U0, P0, row["wing_windows_u_m"][:4]),
            ("E", P1, U1, row["wing_windows_u_m"][4:]))


def local_bricks(face, mesh, start, end, low, high, inside, front, exclusions=(), seed=0):
    """Lay lapped rows of mesh bricks on a real backing, leaving opening and reveal margins."""
    first = int((low - STONE_TOP) // COURSE)
    last = int((high - STONE_TOP) // COURSE) + 1
    for row in range(first, last):
        za = max(low, STONE_TOP + row * COURSE + JOINT / 2)
        zb = min(high, STONE_TOP + (row + 1) * COURSE - JOINT / 2)
        if zb - za < .019:
            continue
        intervals = [(start, end)]
        for exclusion in exclusions:
            if isinstance(exclusion,Aperture):
                bottom,top=exclusion.bottom-.009,exclusion.head+.141
                if za>=top or zb<=bottom:
                    continue
                portion=sqrt(min(1.,max(0.,(top-za)/exclusion.bow)))
                half=exclusion.width*.5*portion+.048
                x0,x1=exclusion.center-half,exclusion.center+half
            else:
                x0,x1,bottom,top=exclusion
                if za>=top or zb<=bottom:
                    continue
            spaces = []
            for a, b in intervals:
                if b <= x0 or a >= x1:
                    spaces.append((a, b))
                else:
                    if a < x0:
                        spaces.append((a, x0))
                    if x1 < b:
                        spaces.append((x1, b))
            intervals = spaces
        pitch = .130 if (row + seed) % 7 == 0 else BRICK + JOINT
        phase = (row % 2) * pitch * .5 + (seed % 5) * .041
        for a, b in intervals:
            col = int((a - phase) // pitch)
            while phase + col * pitch < b:
                x = phase + col * pitch
                left, right = max(a, x + JOINT / 2), min(b, x + pitch - JOINT / 2)
                if right - left >= .032:
                    variant = (row * 5 + col * 3 + seed) % 17
                    stone = "brick_light" if variant == 0 else "brick_recess" if variant in (3, 12) else "brick"
                    texture = .002 if variant in (2, 9, 14) else 0.
                    face.rect(mesh, left, right, za, zb, inside, front + texture, stone)
                col += 1
    return mesh


def voussoirs(face, slot, *, radial, front, back, count):
    arch = Mesh()
    mortar = Mesh()
    start,end=slot.left,slot.right

    def outer(t):
        z=slot.z(t)
        slope=-8*slot.bow*(t-slot.center)/(slot.width**2)
        scale=radial/hypot(slope,1.)
        return t-slope*scale,z+scale

    for i in range(count):
        a,c=lerp(start,end,i/count),lerp(start,end,(i+1)/count)
        cover=[(a,slot.z(a)),(c,slot.z(c)),outer(c),outer(a)]
        face.shape(mortar,cover,back,min(front-.004,-.003),"mortar")
        a,c=a+.0036,c-.0036
        cover=[(a,slot.z(a)),(c,slot.z(c)),outer(c),outer(a)]
        face.shape(arch,cover,back-.003,front,"brick" if i % 7 else "brick_recess")
    return mortar.combine(arch)


def niche_cut(slot, *, arched=False):
    # The arch returns into the masonry. Brick infill is omitted around that opening;
    # its curved edge is filled by the actual voussoirs and mortar.
    return slot if arched else (slot.left-.015,slot.right+.015,slot.bottom-.007,slot.head+.012)


def casement(b, key, face, slot, target_wall, level, *, depth, panels=4, surround="stone",
             stone_projection=.046, twin_transoms=False):
    mesh=Mesh()
    glass=Mesh()
    a,c,z=slot.left,slot.right,slot.bottom
    # Mortise-and-tenon outer sash and separate intermediate wood stiles.
    for x in (a+.005,c-.057):
        face.rect(mesh,x,x+.052,z+.006,slot.z(x+.026)-.018,depth-.024,depth+.026,"timber")
    face.rect(mesh,a+.009,c-.009,z+.004,z+.056,depth-.024,depth+.026,"timber")
    arc=slot.arc()
    for (u,za),(v,zb) in zip(arc[:-1],arc[1:]):
        face.shape(mesh,[(u,za-.060),(v,zb-.060),(v,zb-.007),(u,za-.007)],
                   depth-.025,depth+.027,"timber")
    transoms=(.237,.478,.712,.861) if twin_transoms else (.36,.71)
    for n in range(1,panels):
        t=lerp(a,c,n/panels)
        w=.047 if n*2==panels else .034
        end=lerp(z,slot.head,.712) if twin_transoms else slot.z(t)-.055
        face.rect(mesh,t-w/2,t+w/2,z+.052,end,depth-.029,depth+.036,"timber")
    for p in transoms:
        h=lerp(z,slot.head,p)
        rail=.026 if twin_transoms and p>=.71 else .017
        face.rect(mesh,a+.051,c-.052,h-rail,h+rail,depth-.021,depth+.031,"timber_light")
    if twin_transoms:
        split=slot.center
        for low,high in zip((.022,.237,.478),(.237,.478,.712)):
            zl,zh=lerp(z,slot.head,low)+.014,lerp(z,slot.head,high)-.014
            face.rect(glass,a+.050,split-.021,zl,zh,depth-.012,depth-.003,"glass")
            face.rect(glass,split+.021,c-.050,zl,zh,depth-.012,depth-.003,"glass")
        face.rect(glass,a+.050,c-.050,lerp(z,slot.head,.712)+.018,
                  lerp(z,slot.head,.861)-.018,depth-.012,depth-.003,"glass")
        bottom=lerp(z,slot.head,.861)+.012
    else:
        bottom=z+.049
    shape=[(a+.050,bottom),(c-.050,bottom)]+[(t,slot.z(t)-.053)
                for t in reversed([lerp(a+.050,c-.050,i/15) for i in range(16)])]
    face.shape(glass,shape,depth-.012,depth-.003,"glass")
    b.add(key+"-WOOD-CASEMENT",mesh,"window_frame",SRC_N,state="photo_estimated",level=level)
    b.add(key+"-GLAZING",glass,"window",SRC_N,state="photo_estimated",level=level,walk="obstacle")
    trim=Mesh()
    face.rect(trim,a-.105,c+.105,z-.087,z-.028,-.225,stone_projection-.014,"stone_dark")
    face.rect(trim,a-.125,c+.125,z-.044,z+.003,-.138,stone_projection,"stone")
    if slot.bow:
        trim.combine(voussoirs(face,slot,radial=.145,front=.018,back=-.301,count=23))
    elif surround == "embedded_stone":
        face.rect(trim,a-.108,c+.108,slot.head+.007,slot.head+.145,-.128,.038,"stone")
    else:
        face.rect(trim,a-.071,c+.071,slot.head+.006,slot.head+.086,-.100,.025,"stone")
    b.add(key+"-SILL-AND-HEAD",trim,"window_reveal",SRC_N,state="photo_estimated",level=level)
    b.opening(key,face,slot,target_wall,level)


def stable_pier(b, key, face, left, right, z0, z1, depth, *, level=None, spans=None, seed=0):
    # The masonry load path continues through every storey. Keys at the foot and
    # eave are part of the same physical component and overlap the backing.
    mesh=Mesh()
    face.rect(mesh,left,right,z0,z1,-.176,depth-.016,"mortar")
    local_bricks(face,mesh,left,right,z0+.009,z1-.183,depth-.033,depth+.001,seed=seed)
    face.rect(mesh,left,right,z0,z0+.056,-.176,depth+.007,"brick_shadow")
    face.rect(mesh,left-.008,right+.008,z0+.049,z0+.119,-.166,depth+.012,"brick")
    cap_start=z1-.228
    for i,(spread,out) in enumerate(((.010,.010),(.022,.029),(.046,.056))):
        low=cap_start+i*.071
        face.rect(mesh,left-spread,right+spread,low-.005,low+.071,-.164,depth+out,"brick_recess")
        local_bricks(face,mesh,left-spread,right+spread,low,low+.071,depth+out-.014,depth+out+.007,seed=seed+i)
    b.add(key,mesh,"pilaster",SRC_N,state="photo_estimated",level=level,spans=spans,walk="obstacle",
          properties={"masonry_support_z_m":z0,"masonry_top_z_m":z1,"candidate_visible_width_m":right-left,
                      "brick_face_depth_to_bay_m":depth-.019,"wall_face_axis":"north"})


def north_stone_base(b):
    runs=[("WEST",WING,U0,P0+.905),("EAST",WING,P1-.430,U1),
          ("PORCH-W",ENTRY,P0,NORTH-1.082),("PORCH-E",ENTRY,NORTH+1.082,P1)]
    for tag,face,a,c in runs:
        layers=Mesh()
        face.rect(layers,a,c,SOIL_Z-.075,STONE_TOP,-.318,.153,"stone")
        face.rect(layers,a,c,STONE_TOP-.027,STONE_TOP+.012,-.327,.165,"stone")
        face.rect(layers,a,c,STONE_TOP,Z[0]+.005,-.394,.003,"brick_recess")
        local_bricks(face,layers,a,c,STONE_TOP+.017,Z[0]+.001,-.016,.021,seed=3)
        b.add("507-N-LOW-COURSE-AND-BREASTWORK-"+tag,layers,"foundation",SRC_N,state="photo_estimated",level="L1")
    for i,(u,sign) in enumerate(((P0,-1),(P1,1)),1):
        edge=Face("v",u,sign)
        layers=Mesh()
        edge.rect(layers,V1-.038,VP,SOIL_Z-.070,STONE_TOP+.009,-.293,.147,"stone")
        edge.rect(layers,V1-.038,VP,STONE_TOP,Z[0]+.006,-.312,.003,"brick_recess")
        local_bricks(edge,layers,V1-.015,VP-.012,STONE_TOP+.02,Z[0]+.003,-.012,.018,seed=i+4)
        b.add(f"507-N-LOW-COURSE-PORCH-RETURN-{i}",layers,"foundation",SRC_N,state="photo_estimated",level="L1")


def wing_arches(row_index, centers):
    floor=Z[row_index]
    loft_specs=[
        (2.003,.52,2.973,.254),
        (1.936,.49,2.952,0.),
        (1.903,.55,2.839,0.),
    ]
    width,sill,head,bow=loft_specs[row_index]
    return [Aperture(x,width + (.051 if n%3==1 else 0),floor+sill,floor+head,bow) for n,x in enumerate(centers)]


def shallow_panel(b, key, face, slot, level, upper_sill=None):
    if upper_sill is None:
        return
    left,right=slot.left-.090,slot.right+.090
    za,zb=slot.head+.102,upper_sill-.09
    plate=Mesh()
    # Two short members and dark returning end jambs form one window-width niche.
    face.rect(plate,left,right,za-.071,za+.011,-.060,.051,"stone")
    face.rect(plate,left,right,zb-.007,zb+.062,-.040,.055,"stone")
    face.rect(plate,left,left+.070,za,zb,-.055,.040,"brick_recess")
    face.rect(plate,right-.070,right,za,zb,-.055,.040,"brick_recess")
    face.rect(plate,left+.071,right-.071,za+.003,zb-.011,-.096,.002,"brick_recess")
    local_bricks(face,plate,left+.073,right-.073,za+.024,zb-.025,-.019,.007,seed=3)
    b.add(key+"-LOCAL-RECESSED-PANEL",plate,"window_reveal",SRC_N,state="photo_estimated",level=level,
          properties={"panel_clear_between_piers":True,"width_m":right-left})


def bay_walls(b):
    specs=branch_bays()
    all_lv=("L1","L2","L3")
    for index,z in enumerate(Z):
        level=all_lv[index]
        top=Z[index+1] if index<2 else EAVE_Z-.060
        for tag,a,c,centers in (specs if index<2 else (*specs,
                         ("CENTER_ABOVE",P0,P1,PLAN["facade"]["north_wing"]["central_axes_u_m"]))):
            slots=wing_arches(index,centers)
            key=f"507-N-MAIN-WALL-{level}-{tag}"
            wall=wall_sections(WING,a,c,z,top,.369,slots,"mortar")
            b.add(key,wall,"wall",SRC_N,state="photo_estimated",level=level,walk="obstacle")
            field=Mesh()
            exclusions=[niche_cut(slot,arched=index==0) for slot in slots]
            if index==1:
                for slot in slots:
                    exclusions.append((slot.left-.105,slot.right+.105,slot.head+.005,top))
            if index==2:
                for slot in slots:
                    exclusions.append((slot.left-.105,slot.right+.105,z,slot.bottom-.031))
            local_bricks(WING,field,a+.002,c-.002,z+.002,top-.003,-.015,.019,exclusions,index+(3 if tag=="W" else 1))
            b.add(key+"-BAY-BRICKS",field,"wall_face",SRC_N,state="photo_estimated",level=level)
            for serial,slot in enumerate(slots,1):
                opening=f"{key}-WINDOW-{serial:02}"
                casement(b,opening,WING,slot,key,level,depth=-.127 if index else -.153)
                if index==1:
                    shallow_panel(b,opening,WING,slot,level,Z[2]+.550)

    # Measured-looking long spans are rendered from the photo-estimated project
    # and anchored continuously at both the stone course and the eave.
    pier_records=DETAIL["continuous_piers_u_m"]
    for serial,entry in enumerate(pier_records,1):
        left,right,depth=entry["span_m"][0],entry["span_m"][1],entry["depth_outside_bay_plane_m"]
        stable_pier(b,f"507-N-WING-{entry['wing']}-CONTINUOUS-BRICK-PIER-{serial:02}",WING,left,right,
                    STONE_TOP,EAVE_Z-.064,depth,spans=all_lv,seed=serial)
    for i,x in enumerate((18.58,22.73),1):
        stable_pier(b,f"507-N-CENTER-UPPER-SHORT-PIER-{i}",WING,x-.43,x+.43,Z[2],
                    EAVE_Z-.067,.095,level="L3",seed=6+i)


def inner_leaf(face, hinge, width, direction, floor):
    mesh=Mesh()
    low,high=floor+.014,floor+2.236
    for t in (0.,width-.064):
        mesh.box(t,t+.064,-.023,.029,low,high,"timber")
    for z0,z1 in [(low,low+.105),(low+.554,low+.612),(high-.071,high)]:
        mesh.box(.052,width-.051,-.025,.030,z0,z1,"timber")
    mesh.box(.062,width-.063,-.010,.018,low+.101,low+.555,"timber_light")
    mesh.box(.097,width-.097,-.023,-.010,low+.149,low+.511,"timber")
    mesh.box(.076,width-.075,-.010,.008,low+.608,high-.071,"glass")
    mesh.box(width/2-.026,width/2+.024,-.026,.032,low+.589,high-.065,"timber")
    for z in (low+.962,low+1.339,low+1.711):
        mesh.box(.055,width-.055,-.026,.032,z-.021,z+.021,"timber")
    mesh.rod((width-.117,-.060,low+1.031),(width-.117,-.026,low+1.031),.017,"metal",8)
    mesh.rod((width-.117,-.060,low+1.031),(width-.192,-.060,low+1.037),.014,"metal",8)
    angle=radians(81)

    def transform(point):
        x,depth,z=point
        shifted=direction*(x*cos(angle)-depth*sin(angle))
        depth=-.065-x*sin(angle)-depth*cos(angle)
        return face.xyz(hinge+shifted,depth,z)

    return Mesh().combine(mesh,transform)


def timber_gate(b, depth):
    face=Face("u", VP-depth, 1)
    z=Z[0]
    left,right=NORTH-1.027,NORTH+1.027
    a,c=NORTH-.619,NORTH+.619
    shell=Mesh()
    for u,width in ((left,.064),(a-.047,.087),(c-.042,.087),(right-.064,.064)):
        face.rect(shell,u,u+width,z,z+2.302,-.053,.008,"timber")
    face.rect(shell,left,right,z+2.227,z+2.302,-.058,.009,"timber")
    face.rect(shell,left,right,z-.008,z+.025,-.097,.051,"timber")
    for lo,hi in ((left+.059,a-.035),(c+.037,right-.064)):
        face.rect(shell,lo,hi,z+.049,z+.593,-.046,.004,"timber_light")
        face.rect(shell,lo,hi,z+.606,z+2.221,-.043,-.032,"glass")
        for row in (z+.598,z+.937,z+1.318,z+1.702):
            face.rect(shell,lo,hi,row-.024,row+.022,-.049,.006,"timber")
    b.add("507-N-DEEP-TIMBER-PORTAL-FIXED-SIDELIGHTS",shell,"door_frame",SRC_N,
          state="photo_estimated",level="L1",walk="obstacle",
          properties={"glazing_depth_from_arch_face_m":depth,"opening_clear_between_stiles_m":1.17})
    for name,u,sign in (("LEFT",a+.032,1),("RIGHT",c-.031,-1)):
        leaf=inner_leaf(face,u,.58,sign,z)
        b.add(f"507-N-DEEP-TIMBER-PORTAL-{name}-OPEN",leaf,"door",SRC_N,
              state="photo_estimated",level="L1",walk="obstacle",
              properties={"opening_pose_degrees":81,"hinged_leaf":True})
    # The stone threshold and upper lintel continue the brick-lined opening
    # through to the thinner center timber frame, without an outer stone sleeve.
    reveal=Mesh()
    face.rect(reveal,left,right,z-.024,z+.001,-.161,.234,"stone_dark")
    face.rect(reveal,left,right,z+2.313,z+2.394,-.081,.487,"plaster")
    for a0,c0 in ((NORTH-1.101,left),(right,NORTH+1.101)):
        face.rect(reveal,a0,c0,z,z+2.376,-.087,.463,"brick_recess")
    b.add("507-N-DEEP-DOOR-REVEAL",reveal,"door_frame",SRC_N,state="photo_estimated",level="L1",walk="obstacle")
    b.opening("507-N-DEEP-TIMBER-PORTAL",face,Aperture(NORTH,1.175,z,z+2.232),
              "507-N-DEEP-DOOR-REVEAL","L1")
    # The little entrance vestibule has a continuous flat ceiling below the
    # curved brick intrados. Fill the space above it into the arch's rear bed.
    # The packing is entirely above the usable door opening.
    fill=Mesh()
    ENTRY.rect(fill,NORTH-1.106,NORTH+1.106,z+DETAIL["north_entrance_hood_height_m"]+.011,
               z+2.754,-.575,-.226,"mortar")
    ENTRY.rect(fill,NORTH-1.095,NORTH+1.095,z+DETAIL["north_entrance_hood_height_m"],
               z+2.365,-.581,-.207,"plaster")
    b.add("507-N-ARCH-TO-FLAT-HOOD-CONTINUITY",fill,"ceiling",SRC_N,
          state="photo_estimated",level="L1",walk="obstacle")

    lamp=Mesh()
    u,v=NORTH,VP-.255
    hang=z+2.305
    lamp.rod((u,v,hang-.027),(u,v,hang+.007),.056,"metal",12)
    lamp.rod((u,v,hang-.174),(u,v,hang-.021),.020,"dark",10)
    rings=[(-.092,.011),(-.073,.062),(-.035,.082),(.018,.081),(.051,.057),(.067,.023)]
    pts=[(u+r*cos(tau*k/16),v+r*sin(tau*k/16),hang-.197+h) for h,r in rings for k in range(16)]
    faces=[tuple(range(15,-1,-1)),tuple(range(80,96))]
    faces.extend((j*16+k,j*16+(k+1)%16,(j+1)*16+(k+1)%16,(j+1)*16+k) for j in range(5) for k in range(16))
    lamp.add(pts,faces,"paper")
    item=b.add("507-N-SHORT-REVEAL-GLASS-GLOBE",lamp,"equipment",SRC_N,state="photo_estimated",level="L1")
    for face_data in item.data.polygons:
        if item.data.materials[face_data.material_index].name=="paper":
            face_data.use_smooth=True


def north_door_arch(b, slot):
    profile=voussoirs(ENTRY,slot,radial=.172,front=.016,back=-.322,count=29)
    b.add("507-N-FLUSH-BRICK-ENTRY-ARCH",profile,"window_reveal",SRC_N,state="photo_estimated",level="L1",
          properties={"outer_arch_relief_m":.016,"visible_brick_ends_checked":True})
    spring=slot.head-slot.bow
    stones=Mesh()
    for side in (-1,1):
        t=NORTH+side*(slot.width*.498+.086)
        ENTRY.shape(stones,[(t-.097,spring-.103),(t+.099,spring-.103),
                           (t+.078,spring+.139),(t-.066,spring+.153)],
                    -.115,.031,"stone")
    ENTRY.shape(stones,[(NORTH-.091,slot.head-.036),(NORTH+.103,slot.head-.035),
                       (NORTH+.132,slot.head+.239),(NORTH-.126,slot.head+.241)],
                -.129,.035,"stone_dark")
    b.add("507-N-ENTRY-ARCH-EMBEDDED-KEY-AND-SPRING-STONES",stones,"window_reveal",SRC_N,
          state="photo_estimated",level="L1")
    b.lettering("507-N-ORIGINAL-NAME-KEYSTONE","第一寄宿舍",ENTRY,NORTH,.042,slot.head+.115,.054,SRC_N,
                material="dark",vertical=True)


def north_center(b):
    cap=PLAN["rear_projection"]["parapet_base_z_m"]
    crest=PLAN["rear_projection"]["parapet_crown_z_m"]
    doorway=Aperture(NORTH,2.18,Z[0],Z[0]+2.692,.278)
    L1=(Aperture(NORTH-3.72,1.66,Z[0]+.53,Z[0]+2.916,.246),doorway,
        Aperture(NORTH+3.86,1.654,Z[0]+.53,Z[0]+2.895,.238))
    L2=(Aperture(NORTH-3.84,1.42,Z[1]+.491,Z[1]+2.602),
        Aperture(NORTH-1.43,.588,Z[1]+.485,Z[1]+2.611),
        Aperture(NORTH,1.30,Z[1]+.480,Z[1]+2.864,.151),
        Aperture(NORTH+1.444,.617,Z[1]+.485,Z[1]+2.633),
        Aperture(NORTH+3.93,1.459,Z[1]+.491,Z[1]+2.602))
    for index,(level,bottom,top,slots) in enumerate(
            (("L1",Z[0],Z[1],L1),("L2",Z[1],cap,L2))):
        key=f"507-N-PROJECTING-PORTAL-WALL-{level}"
        wall=wall_sections(ENTRY,P0,P1,bottom,top,.39,slots,"mortar")
        b.add(key,wall,"wall",SRC_N,state="photo_estimated",level=level,walk="obstacle")
        field=Mesh()
        local_bricks(ENTRY,field,P0+.006,P1-.006,bottom+.001,top-.003,-.013,.012,
                     [niche_cut(x,arched=bool(x.bow)) for x in slots],index+7)
        b.add(key+"-FLESH-BRICKWORK",field,"wall_face",SRC_N,state="photo_estimated",level=level)
        for i,slot in enumerate(slots,1):
            if slot==doorway:
                north_door_arch(b,slot)
                b.opening("507-N-STONE-ARCH",ENTRY,slot,key,"L1")
                continue
            central_upper=index==1 and i==3
            depth=-DETAIL["central_upper_frame_setback_from_arch_m"] if central_upper else -.163
            casement(b,f"507-N-REVISED-PORCH-{level}-WINDOW-{i}",ENTRY,slot,key,level,depth=depth,
                    panels=1 if slot.width<.65 else 2, surround="embedded_stone",
                    stone_projection=.073 if index else .058,twin_transoms=central_upper)
            if central_upper:
                face_stone=Mesh()
                ENTRY.shape(face_stone,[(NORTH-.104,slot.head-.012),(NORTH+.105,slot.head-.012),
                                        (NORTH+.123,slot.head+.181),(NORTH-.118,slot.head+.188)],
                            -.122,.032,"stone_dark")
                b.add("507-N-SECOND-LEVEL-ARCH-WINDOW-EMBEDDED-KEYSTONE",face_stone,"window_reveal",
                      SRC_N,state="photo_estimated",level="L2")
    for i,(u,sign) in enumerate(((P0,-1),(P1,1)),1):
        side=Face("v",u,sign)
        for level,z,top in (("L1",Z[0],Z[1]),("L2",Z[1],cap)):
            wall=Mesh()
            side.rect(wall,V1-.063,VP-.342,z,top,-.318,0,"mortar")
            local_bricks(side,wall,V1-.046,VP-.321,z,top,-.010,.017,seed=i)
            b.add(f"507-N-PORTAL-SIDE-{i}-{level}",wall,"wall",SRC_N,state="photo_estimated",level=level,walk="obstacle")
    for i,(left,right,depth) in enumerate(((P0,P0+.571,.077),(NORTH-2.39,NORTH-1.944,.091),
                 (NORTH+1.96,NORTH+2.405,.092),(P1-.574,P1,.078)),1):
        stable_pier(b,f"507-N-PORCH-CONTINUOUS-BRICK-JAMB-{i}",ENTRY,left,right,STONE_TOP,cap-.020,depth,
                    spans=("L1","L2"),seed=i+10)
    crown=[(P0,cap+.044),(NORTH-2.40,cap+.052),(NORTH-2.015,crest-.06),(NORTH-1.28,crest+.035),
           (NORTH-.829,crest+.076),(NORTH-.829,crest+.188),(NORTH+.829,crest+.188),
           (NORTH+.829,crest+.076),(NORTH+1.36,crest+.032),(NORTH+2.03,crest-.071),
           (NORTH+2.41,cap+.049),(P1,cap+.044)]
    coping=Mesh()
    ENTRY.shape(coping,[(P0,cap-.012),(P1,cap-.012)]+list(reversed(crown)),-.390,.008,"brick")
    for (a,za),(c,zc) in zip(crown[:-1],crown[1:]):
        if c-a<1e-7:
            continue
        ENTRY.shape(coping,[(a,za-.031),(c,zc-.031),(c,zc+.051),(a,za+.051)],-.404,.070,"stone_dark")
    # Bonded brick ribbon set lightly proud only on the center portion of the crown.
    seg=[(NORTH+lerp(-2.39,2.42,k/19),cap+(.024+.179*(1-((k-9.5)/9.5)**2)))
         for k in range(20)]
    for (a,za),(c,zc) in zip(seg[:-1],seg[1:]):
        ENTRY.shape(coping,[(a+.003,za-.069),(c-.003,zc-.069),(c-.003,zc),(a+.003,za)],
                    -.051,.025,"brick_recess")
    b.add("507-N-PORTAL-STEPPED-CURVED-CROWN",coping,"stringcourse",SRC_N,state="photo_estimated",level="L2")
    timber_gate(b,DETAIL["north_leaf_setback_m"])


def build_north(building):
    north_stone_base(building)
    bay_walls(building)
    north_center(building)
