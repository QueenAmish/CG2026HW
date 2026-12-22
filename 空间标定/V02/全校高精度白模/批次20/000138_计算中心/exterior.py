"""Exterior geometry identified from the north-east 2024 aerial sequence."""
from geometry import Solid, edge_transform, grid_shell, opening, slab

LENGTH = 49.64
WING = 20.85
RECESS = 14.56
EAST_TIER = 39.74
WEST_TIER = 9.63
OUTER_THICKNESS = .315
FOOT = 14.91
L1, L2, L3 = 15.86, 19.54, 23.18
EAST_ROOF = 23.14
WEST_REAR_ROOF = 23.39
WEST_UPPER_ROOF = 27.25
HIGH_ROOF = 27.42
ENTRY_V = 7.80
ENTRY_RIGHT = ENTRY_V + 1.175
ENTRY_LEFT = ENTRY_V - 1.175
PRIMARY_SOURCE = ("G04", "G02", "G03")
DESIGN = ("L01", "G01")
BODY = [(0,0), (LENGTH,0), (LENGTH,WING), (EAST_TIER,WING), (EAST_TIER,RECESS),
        (WEST_TIER,RECESS), (WEST_TIER,WING), (0,WING)]
UPPER_BODY = [(0,0), (EAST_TIER,0), (EAST_TIER,RECESS), (0,RECESS)]
FLOOR_PLAN = [(0, LENGTH, 0, RECESS), (0, WEST_TIER, RECESS, WING),
              (EAST_TIER, LENGTH, RECESS, WING)]


def polygon_corner_offsets(poly):
    normals = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        length = ((q[0]-p[0])**2+(q[1]-p[1])**2)**.5
        normals.append((-(q[1]-p[1])/length, (q[0]-p[0])/length))
    offsets = []
    for index in range(len(poly)):
        a, b = normals[index-1], normals[index]
        denominator = 1 + a[0]*b[0] + a[1]*b[1]
        offsets.append(((a[0]+b[0])/denominator, (a[1]+b[1])/denominator))
    return offsets


def outer_segment(p, q, dp, dq, lo, hi, openings):
    length, profile = edge_transform(p, q)
    xs, zs = [0., length], [lo, hi]
    for x0, x1, z0, z1 in openings:
        if not 0 < x0 < x1 < length or not lo < z0 < z1 < hi:
            raise ValueError(("Exterior opening outside solid wall", p, q, (x0, x1, z0, z1)))
        xs.extend((x0, x1))
        zs.extend((z0, z1))

    def point(s, z, side):
        if side:
            return profile(s, 0., z)
        t = s/length
        u, v, _ = profile(s, 0., z)
        return (u + OUTER_THICKNESS*((1-t)*dp[0]+t*dq[0]),
                v + OUTER_THICKNESS*((1-t)*dp[1]+t*dq[1]), z)

    body = grid_shell(xs, zs, lambda s,z: not any(x0 < s < x1 and z0 < z < z1 for x0,x1,z0,z1 in openings),
                      point, "walls", "reveal")
    return body, profile


def window(b, cid, desc, profile, bounds, group, state, refs, level, pane_count=2):
    x0, x1, z0, z1 = bounds
    frame = Solid()
    trim = .061 if z1-z0 > 1 else .047
    glass_spans = []
    def framed(xa, xb, za, zb, depth=(-.002,.142), material="frame"):
        frame.transformed_box(xa, xb, depth[0], depth[1], za, zb, material, profile)
    framed(x0+.011, x0+trim, z0+.041, z1-.009)
    framed(x1-trim, x1-.012, z0+.041, z1-.009)
    framed(x0+.052, x1-.052, z1-trim, z1-.011)
    framed(x0+.046, x1-.046, z0+.022, z0+trim+.010, (0.,.164))
    xs = [x0+trim] + [x0 + (x1-x0)*i/pane_count for i in range(1,pane_count)] + [x1-trim]
    for x in xs[1:-1]:
        framed(x-.022, x+.022, z0+trim+.011, z1-trim, (.036,.138))
    for xa, xb in zip(xs,xs[1:]):
        glass_spans.append((xa+.025, xb-.025))
    glazing = Solid()
    sill = Solid()
    for xa,xb in glass_spans:
        glazing.transformed_box(xa, xb, .120, .148, z0+trim+.016, z1-trim-.009, "glass", profile)
    sill.transformed_box(x0-.067,x1+.068,-.117,.182,z0-.030,z0+.033,"soffit",profile)
    reveal = Solid()
    reveal.transformed_box(x0-.059,x0-.006,-.047,.022,z0+.037,z1+.030,"reveal",profile)
    reveal.transformed_box(x1+.006,x1+.059,-.047,.022,z0+.037,z1+.030,"reveal",profile)
    reveal.transformed_box(x0-.004,x1+.004,-.053,.02,z1-.002,z1+.047,"reveal",profile)
    props = {"state":state,"sources":refs,"walk":"obstacle","level":level}
    b.add(cid, desc, frame, "window_frame", group, **props)
    b.add(f"{cid}.sill", f"{desc} · Sill", sill, "window_sill", group, **props)
    b.add(f"{cid}.reveal", f"{desc} · Construction return", reveal, "window_reveal", group, **props)
    b.add(f"{cid}.glazing", f"{desc} · Glazing", glazing, "window", group, **props)


def entry_assembly(b, profile):
    x0, x1, z0, z1 = ENTRY_LEFT, ENTRY_RIGHT, L1, L1+2.52
    parts = Solid()
    def bar(a0,a1,d0,d1,bottom,top,mat):
        parts.transformed_box(a0,a1,d0,d1,bottom,top,mat,profile)
    bar(x0+.01,x0+.082,-.025,.252,z0,z1-.09,"frame")
    bar(x1-.082,x1-.01,-.025,.252,z0,z1-.09,"frame")
    bar(x0+.03,x1-.03,-.035,.234,z1-.126,z1-.012,"frame")
    bar(x0+.075,x1-.075,.033,.191,z0+2.28,z0+2.332,"frame")
    bar(x0+.095,x1-.095,.092,.112,z0+2.335,z1-.134,"glass")
    b.add("EX.E.portal.frame","106东入口候选 · 门套和门头",parts,"door_frame","exterior",walk="obstacle",
          sources=("G04", "L01"),level="L1")
    leaves = Solid()
    for side, pos in [(1,x0+.104),(-1,x1-.104)]:
        d0,d1=.153,1.113
        ea, eb = min(pos,pos+side*.073), max(pos,pos+side*.073)
        leaves.transformed_box(ea,eb,d0,d0+.055,z0+.027,z0+2.246,"frame",profile)
        leaves.transformed_box(ea,eb,d1-.055,d1,z0+.027,z0+2.246,"frame",profile)
        leaves.transformed_box(ea,eb,d0+.055,d1-.055,z0+.030,z0+.116,"frame",profile)
        leaves.transformed_box(ea,eb,d0+.055,d1-.055,z0+2.168,z0+2.245,"frame",profile)
        leaves.transformed_box(ea+.027,eb-.027,d0+.052,d1-.052,z0+.115,z0+2.173,"glass",profile)
        handle_a=profile(pos+side*.072,d1-.137,z0+.89)
        handle_b=profile(pos+side*.072,d1-.137,z0+1.06)
        leaves.beam(handle_a,handle_b,.016,"rail")
    b.add("EX.E.portal.leaves","106东入口候选 · 双门扇（开启）",leaves,"door","exterior",walk="obstacle",
          sources=("G04","L01"),level="L1")
    saddle = Solid()
    saddle.transformed_box(x0-.028,x1+.028,-.055,.344,z0-.048,z0,"soffit",profile)
    b.add("EX.E.portal.sill","106东入口候选 · 门槛",saddle,"threshold","exterior",walk="support",level="L1")
    canopy = Solid()
    def cover_point(s,d,bottom):
        return profile(s,d,bottom)
    canopy.transformed_box(ENTRY_V-1.57,ENTRY_V+1.57,-1.36,-.06,L1+2.66,L1+2.86,"soffit",cover_point)
    canopy.transformed_box(ENTRY_V-1.585,ENTRY_V+1.585,-1.382,-1.335,L1+2.60,L1+2.86,"concrete",profile)
    for sign in [-1,1]:
        ss=ENTRY_V+sign*1.30
        canopy.transformed_box(ss-.10,ss+.10,-.105,.024,L1+2.30,L1+2.68,"concrete",profile)
        canopy.beam(profile(ss,-.13,L1+2.34),profile(ss,-1.06,L1+2.65),.061,"concrete",sides=6)
    b.add("EX.E.portal.canopy","106东入口候选 · 浅雨篷及托座",canopy,"canopy","exterior",
          state="photo_estimated",sources=("G04","L01"),walk="obstacle",level="L1")
    b.probe("E入口真实开口",(LENGTH+.32,ENTRY_V,L1+1.12),(-1,0,0),.66,False,["wall","door_frame","door"])
    b.probe("E入口上槛墙体",(LENGTH+.30,ENTRY_V,L1+2.98),(-1,0,0),.69,True,["wall"],.20,.51)
    b.probe("E雨篷实体",(LENGTH+.78,ENTRY_V,L1+3.25),(0,0,-1),1.2,True,["canopy"],.27,.66)


def outer_walls(b):
    lower = []
    bays = b.plan["window_centers"]
    for index in range(8):
        specs = []
        if index == 0:
            for level,z in [("L1",L1),("L2",L2)]:
                for n,u in enumerate(bays["south"]["bays"],1):
                    if level == "L1" and 46.0 < u < 49.0:
                        continue
                    specs.append((opening(u,1.90 if n in (2,11) else 2.14,z+.87,z+2.57),"inferred",DESIGN,level,3))
        elif index == 1:
            specs.extend((opening(v,1.28,L2+2.55,L2+3.107),"photo_estimated",PRIMARY_SOURCE,"L2",2)
                         for v in [2.95,4.73,6.45,11.55,13.33,15.10])
        elif index in (2,6):
            width = LENGTH-EAST_TIER if index==2 else WEST_TIER
            for level,z in [("L1",L1),("L2",L2)]:
                specs.extend((opening(width*x,1.05,z+1.23,z+2.52),"inferred",DESIGN,level,2)
                             for x in (.20,.49,.78))
        elif index in (3,5):
            for level,z in [("L1",L1),("L2",L2)]:
                specs.append((opening(3.25,1.43,z+1.14,z+2.40),"inferred",DESIGN,level,2))
        elif index == 4:
            for level,z in [("L1",L1),("L2",L2)]:
                specs.extend((opening(EAST_TIER-u,1.44,z+.99,z+2.45),
                             "photo_estimated" if u > 30 else "inferred",
                             PRIMARY_SOURCE if u > 30 else DESIGN,level,2)
                             for u in bays["north_recess"]["bays"])
        else:
            for level,z in [("L1",L1),("L2",L2)]:
                specs.extend((opening(WING-v,1.63,z+1.01,z+2.51),"inferred",DESIGN,level,2)
                             for v in bays["west"]["bays"])
        lower.append(specs)
    upper = [
        [(opening(u,2.14,L3+.87,L3+2.62),"inferred",DESIGN,"L3",3)
         for u in bays["south"]["bays"] if u < 38.50]
        +[(opening(38.32,1.75,L3+.87,L3+2.62),"inferred",DESIGN,"L3",3)],
        [(opening(v,1.42,L3+1.03,L3+2.61),"photo_estimated",PRIMARY_SOURCE,"L3",2)
         for v in bays["east_setback_wall"]["bays"]],
        [(opening(EAST_TIER-u,1.44,L3+.96,L3+2.59),
          "photo_estimated" if u > 29 else "inferred",PRIMARY_SOURCE if u > 29 else DESIGN,"L3",2)
         for u in [2.4,6.1,*bays["north_recess"]["bays"]]],
        [(opening(RECESS-v,1.66,L3+1.01,L3+2.53),"inferred",DESIGN,"L3",2)
         for v in bays["west"]["bays"] if v < 14.56],
    ]
    for stage,poly,rows,directions,lo,hi in [
        ("LOW",BODY,lower,["S","E","EN","EI","N","WI","WN","W"],FOOT,EAST_ROOF),
        ("HIGH",UPPER_BODY,upper,["S","E","N","W"],EAST_ROOF,HIGH_ROOF),
    ]:
        offsets = polygon_corner_offsets(poly)
        for i,(p,q,specs,face) in enumerate(zip(poly,poly[1:]+poly[:1],rows,directions)):
            cuts = [spec[0] for spec in specs]
            if face=="E" and stage=="LOW":
                cuts.append(opening(ENTRY_V,2.35,L1-.007,L1+2.52))
            if face=="E" and stage=="HIGH":
                cuts.append(opening(13.00,.94,L3-.006,L3+2.29))
                specs = [spec for spec in specs if abs((spec[0][0]+spec[0][1])/2 - 13.)>.91]
                cuts = [spec[0] for spec in specs] + [opening(13.00,.94,L3-.006,L3+2.29)] if L3-.006>lo else [spec[0] for spec in specs]
            body, placement = outer_segment(p,q,offsets[i],offsets[(i+1)%len(poly)],lo,hi,cuts)
            photo = face in ("E","N","EI","EN")
            tag=f"EX.{stage}.{face}"
            b.add(f"{tag}.body",f"{face} {stage} · Solid wall with jambs",body,"wall","exterior",
                  state="photo_estimated" if photo else "inferred",
                  sources=PRIMARY_SOURCE if photo else DESIGN,walk="obstacle")
            for number,(bounds,state,refs,level,panes) in enumerate(specs,1):
                window(b,f"{tag}.window-{number:02}",f"{face} {level} window {number:02}",
                       placement,bounds,"exterior",state,refs,level,panes)
            if face=="E" and stage=="LOW":
                entry_assembly(b,placement)
            if face=="E" and stage=="HIGH":
                door = Solid()
                door.transformed_box(12.55,13.45,.072,.122,L3+.012,L3+2.22,"secondary",placement)
                b.add("EX.HIGH.E.maintenance","东退台维修门",door,"door","exterior",walk="obstacle",level="L3")
            length,_ = edge_transform(p,q)
            bands = Solid()
            zs=[16.16] if stage=="LOW" else []
            zs.extend([L2-.07,EAST_ROOF-.063] if stage=="LOW" else [HIGH_ROOF-.09])
            for z in zs:
                spans=[(.04,length-.042)]
                if face=="E" and stage=="LOW" and z<17:
                    spans=[(.04,ENTRY_LEFT-.045),(ENTRY_RIGHT+.045,length-.042)]
                for xa,xb in spans:
                    bands.transformed_box(xa,xb,-.047 if z<22 else -.092,.010,z-.10,z+.014,
                                          "plinth" if z<17 else "concrete",placement)
            b.add(f"{tag}.bands",f"{face} {stage} · Profiled sill and coping lines",
                  bands,"stringcourse","exterior",sources=PRIMARY_SOURCE if photo else DESIGN,
                  state="photo_estimated" if photo else "inferred",walk="obstacle")
            if face=="N":
                piers = Solid()
                axes=sorted(set((xa+xb)*.5 for xa,xb,_,_ in cuts))
                positions=[.26,*[(a+c)*.5 for a,c in zip(axes,axes[1:])],length-.26]
                for pos in positions:
                    if any(xa-.23<pos<xb+.23 for xa,xb,_,_ in cuts):
                        continue
                    foot=15.53 if stage=="LOW" else lo
                    crown=hi if stage=="LOW" else hi-.158
                    piers.transformed_box(pos-.122,pos+.122,-.145,-.001,foot,crown,"secondary",placement)
                    if stage=="LOW":
                        piers.transformed_box(pos-.151,pos+.151,-.176,-.001,foot,foot+.064,"plinth",placement)
                    else:
                        piers.transformed_box(pos-.145,pos+.145,-.156,.001,crown,crown+.083,"concrete",placement)
                if piers.faces:
                    b.add(f"{tag}.piers","北立面退进分格、柱头和根部",piers,"pilaster","exterior",
                          state="photo_estimated",sources=PRIMARY_SOURCE,walk="obstacle")
    for w, d in enumerate([2.95,4.73,6.45,11.55,13.33,15.10],1):
        b.probe(f"东檐短窗实洞-{w}",(LENGTH+.4,d,L2+2.80),(-1,0,0),.84,False,["wall"])
        b.probe(f"东檐窗玻璃退入-{w}",(LENGTH+.4,d+.19,L2+2.80),(-1,0,0),.92,True,["window"],.41,.58)
    for u in (31.16,35.30,38.50):
        b.probe(f"北上段窗溜口-{u}",(u,RECESS+.37,L3+1.64),(0,-1,0),.79,False,["wall"])
    b.probe("北折段实际立面分格与墙间距",(33.23,RECESS+.39,L3+1.62),(0,-1,0),.28,True,["pilaster"],.20,.285)
    for z in [EAST_ROOF-.025,EAST_ROOF-.003,EAST_ROOF+.003,EAST_ROOF+.025]:
        b.probe(f"北柱竖肋过层线连续 {z:.3f}",(33.23,RECESS+.38,z),(0,-1,0),.31,True,["pilaster"],.215,.259)


def edge_rail(b, cid, name, ring, deck, sources, roof_role):
    rail = Solid()
    curb = Solid()
    for a,q in ring:
        length,place = edge_transform(a,q)
        curb.transformed_box(.0,length,.0,.15,deck-.012,deck+.15,"concrete",place)
        for z in (deck+.39,deck+.66,deck+.94):
            rail.beam(place(.0,.09,z),place(length,.09,z),.0235,"rail",8)
        n=max(1,round(length/2.28))
        for i in range(n+1):
            station=length*i/n
            station=max(.03,min(length-.03,station))
            rail.beam(place(station,.09,deck+.116),place(station,.09,deck+.964),.022,"rail",8)
            curb.transformed_box(max(0.,station-.10),min(length,station+.10),.002,.184,deck+.13,deck+.189,"secondary",place)
    b.add(cid+".rails",name+" · 三根横栏及立杆",rail,"guardrail","roof",state="photo_estimated",sources=sources,walk="obstacle")
    b.add(cid+".plinth",name+" · 栏杆实体圈梁与柱脚",curb,roof_role,"roof",state="photo_estimated",sources=sources)


def roofs(b):
    overhang = .14
    main_shapes = [(WEST_TIER-.001,EAST_TIER+.057,-overhang,RECESS+overhang)]
    west_shapes = [(-overhang,WEST_TIER+.001,-overhang,RECESS+overhang)]
    east_shapes = [(EAST_TIER,LENGTH+overhang,-overhang,WING+overhang)]
    west_rear_shapes = [(-overhang,WEST_TIER+overhang,RECESS,WING+overhang)]
    for cid,label,rects,top in [
        ("RF.main","中段高平顶",main_shapes,HIGH_ROOF),
        ("RF.west-south","西主翼平顶",west_shapes,WEST_UPPER_ROOF),
        ("RF.east","东翼低露台",east_shapes,EAST_ROOF),
        ("RF.west-north","西翼北低台",west_rear_shapes,WEST_REAR_ROOF),
    ]:
        b.add(cid,label,slab(rects,[],top-.23,top,"concrete"),"roof_slab","roof",
              state="photo_estimated",sources=PRIMARY_SOURCE,walk="support")
    east_edges = [
        ((EAST_TIER+.045,.016),(LENGTH-.048,.016)),
        ((LENGTH-.048,.016),(LENGTH-.048,WING-.048)),
        ((LENGTH-.048,WING-.048),(EAST_TIER+.048,WING-.048)),
        ((EAST_TIER+.048,WING-.048),(EAST_TIER+.048,RECESS+.022)),
    ]
    edge_rail(b,"RF.east.edge","东翼低露台",east_edges,EAST_ROOF,PRIMARY_SOURCE,"parapet")
    edge_rail(b,"RF.west-rear.edge","西翼低露台", [
              ((WEST_TIER-.046,RECESS+.041),(WEST_TIER-.046,WING-.048)),
              ((WEST_TIER-.046,WING-.048),(.043,WING-.048)),
              ((.043,WING-.048),(.043,RECESS+.044))],WEST_REAR_ROOF,PRIMARY_SOURCE,"parapet")
    high_edges = [
        ((WEST_TIER,.025),(EAST_TIER-.027,.025)),
        ((EAST_TIER-.027,.025),(EAST_TIER-.027,RECESS-.055)),
        ((EAST_TIER-.027,RECESS-.055),(WEST_TIER,RECESS-.055)),
    ]
    edge_rail(b,"RF.main.edge","中段高屋面",high_edges,HIGH_ROOF,PRIMARY_SOURCE,"parapet")
    west_cover = Solid()
    for side,u0,u1 in [(0,.48,4.73),(1,4.73,9.29)]:
        z0,z1 = (27.63,28.28) if side==0 else (28.28,27.63)
        quad = [(u0,1.09),(u1,1.09),(u1,14.06),(u0,14.06)]
        verts=[(u,v,(z0 if u==u0 else z1)+dz) for dz in (-.076,0) for u,v in quad]
        west_cover.polyhedron(verts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),
                                     (1,2,6,5),(2,3,7,6),(3,0,4,7)],"soffit")
        for n in range(7):
            t=(n+.43)/7.0
            u=u0+(u1-u0)*t
            z=z0+(z1-z0)*t+.012
            west_cover.beam((u,1.14,z),(u,14.03,z),.015,"frame",6)
    b.add("RF.west.light-shed","西翼亮色浅坡覆顶和板缝",west_cover,"roof","roof",
          state="photo_estimated",sources=PRIMARY_SOURCE)
    supports = Solid()
    for u in [.71,4.73,9.05]:
        top = 28.217 if u==4.73 else 27.62
        for v in [1.34,6.78,13.84]:
            supports.box(u-.10,u+.10,v-.10,v+.10,WEST_UPPER_ROOF-.005,top,"secondary")
        supports.beam((u,1.37,top-.029),(u,13.83,top-.029),.049,"frame",6)
    b.add("RF.west.light-support","西翼覆顶支承框、柱脚",supports,"roof_support","roof",
          sources=("G04","L01"))
    stage = Solid()
    base = HIGH_ROOF
    stage.box(18.77,24.64,5.12,9.02,base-.011,base+.153,"concrete")
    stage.box(20.45,22.81,6.06,8.01,base+.13,base+.92,"secondary")
    stage.box(20.39,22.86,6.0,8.06,base+.90,base+1.035,"soffit")
    for u,v in [(19.47,5.95),(19.49,8.1),(23.80,6.1),(23.80,8.06)]:
        stage.box(u-.46,u+.46,v-.40,v+.40,base+.121,base+.299,"rail")
        stage.box(u-.42,u+.42,v-.35,v+.35,base+.294,base+1.03,"case")
        stage.box(u-.44,u+.44,v-.37,v+.37,base+1.02,base+1.10,"soffit")
        for k in range(4):
            z=base+.43+k*.127
            stage.box(u-.30,u+.31,v-.366,v-.351,z,z+.024,"screen")
    for row in range(2):
        v=8.60+row*.16
        stage.beam((19.0,v,base+.174),(24.71,v,base+.174),.056,"rail")
        stage.beam((24.70,v,base+.174),(25.69,11.65+row*.13,base+.18),.050,"rail")
    b.add("RF.plant","中段屋面四机组、中央箱和管线支承",stage,"rooftop_equipment","roof",
          state="photo_estimated",sources=PRIMARY_SOURCE)
    b.probe("东露台低盖厚度",(44.8,6.8,EAST_ROOF+.24),(0,0,-1),.70,True,["roof_slab"],.21,.268)
    b.probe("高平顶位于东低露台之上",(27.25,9.3,HIGH_ROOF+.24),(0,0,-1),.7,True,["roof_slab"],.21,.27)
    b.probe("机组台座与屋面接触",(19.47,5.95,HIGH_ROOF+.12),(0,0,-1),.30,True,["roof_slab"],.10,.15)


def build_exterior(b):
    outer_walls(b)
    roofs(b)

