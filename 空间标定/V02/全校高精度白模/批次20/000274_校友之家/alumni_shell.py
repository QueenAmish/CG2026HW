"""The heritage shell, porches and fitted joinery of the South Campus alumni house."""
from math import ceil, floor, radians, cos, sin
from mathutils import Vector
from alumni_geometry import Solids

WALL_EDGES = {
    "WEST": ([1,0],False),
    "NORTH": ([0,-1],False),
    "EAST": ([-1,0],False),
    "SOUTH-W": ([0,1],False),
    "SOUTH-RETURN": ([-1,0],False),
    "SOUTH-RECESSED": ([0,1],False),
}
PIERS={"WEST":(3.83,6.82,9.62),"NORTH":(5.47,10.95),
       "SOUTH-W":(),"SOUTH-RECESSED":(),"EAST":(5.30,9.37)}

class WallFrame:
    def __init__(self,p,row):
        self.p=p
        self.id=row["id"]
        self.a=Vector(row["line_uv"][0]);self.b=Vector(row["line_uv"][1])
        self.axis=(self.b-self.a).normalized();self.length=(self.b-self.a).length
        self.thickness=row["thickness_m"]
        self.openings=row["openings"]
        self.source=row["source_ids"]
        self.outer=self.id in WALL_EDGES
        self.base=self.p.f
        self.top=self.p.z["wall_top"] if self.outer else self.p.f+2.85
        if self.outer:
            side,_=WALL_EDGES[self.id]
            self.side=Vector(side)
            t=self.thickness
            self.start_end_miter={
                "WEST":(t,-t), "NORTH":(t,-t),"EAST":(t,-t),"SOUTH-W":(t,-t),
                "SOUTH-RETURN":(t,t),"SOUTH-RECESSED":(-t,-t),
            }[self.id]
        else:
            self.side=Vector((-self.axis.y,self.axis.x))
            self.start_end_miter=(0,0)

    def xyz(self,u,v,z,miter=False):
        if miter:
            if abs(u)<1e-6:
                u+=v/self.thickness*self.start_end_miter[0]
            elif abs(u-self.length)<1e-6:
                u+=v/self.thickness*self.start_end_miter[1]
        point=self.a+u*self.axis+v*self.side
        return (point.x,point.y,z)

    def box(self,solids,u0,u1,v0,v1,z0,z1):
        solids.supply([self.xyz(u,v,z) for z in (z0,z1)
                       for u,v in ((u0,v0),(u1,v0),(u1,v1),(u0,v1))],
                      [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])

def build_wall_body(frame):
    p=frame.p
    openings=[(o["at"]-o["width"]/2,o["at"]+o["width"]/2,
               p.f+o["bottom"],p.f+o["top"]) for o in frame.openings]
    x=sorted({0,frame.length,*[q for o in openings for q in o[:2]]})
    z=sorted({p.f,frame.top,*[q for o in openings for q in o[2:]]})
    min_depth=0 if frame.outer else -frame.thickness/2
    max_depth=frame.thickness if frame.outer else frame.thickness/2
    solid=Solids()
    grid={}
    for j,z0 in enumerate(z[:-1]):
        for i,x0 in enumerate(x[:-1]):
            xp,zp=(x0+x[i+1])/2,(z0+z[j+1])/2
            if not any(a<xp<b and c<zp<d for a,b,c,d in openings):
                grid[(i,j)]=True
    vertex_ids={}
    def idx(i,j,side):
        key=(i,j,side)
        if key not in vertex_ids:
            vertex_ids[key]=len(solid.vertices)
            solid.vertices.append(frame.xyz(x[i],min_depth if side==0 else max_depth,z[j],miter=True))
        return vertex_ids[key]
    def face(*points):
        solid.faces.append(tuple(idx(*q) for q in points))
    for i,j in grid:
        face((i,j,0),(i+1,j,0),(i+1,j+1,0),(i,j+1,0))
        face((i,j,1),(i,j+1,1),(i+1,j+1,1),(i+1,j,1))
        if (i-1,j) not in grid:
            face((i,j,0),(i,j+1,0),(i,j+1,1),(i,j,1))
        if (i+1,j) not in grid:
            face((i+1,j,0),(i+1,j,1),(i+1,j+1,1),(i+1,j+1,0))
        if (i,j-1) not in grid:
            face((i,j,0),(i,j,1),(i+1,j,1),(i+1,j,0))
        if (i,j+1) not in grid:
            face((i,j+1,0),(i+1,j+1,0),(i+1,j+1,1),(i,j+1,1))
    if frame.axis.cross(frame.side)<0:
        solid.faces=[tuple(reversed(f)) for f in solid.faces]
    p.object("wall-"+frame.id.lower(),"Brick wall "+frame.id if frame.outer else "Partition "+frame.id,
             solid,"Masonry" if frame.outer else "Fixed interior","wall","brick" if frame.outer else "plaster",
             frame.source,state="photo_estimated" if frame.outer else "inferred",walk="obstacle")

def build_wall_relief(frame):
    p=frame.p
    cuts=[(door["at"]-door["width"]/2-.018,door["at"]+door["width"]/2+.018,
           p.f+door["bottom"]-.02,p.f+door["top"]+.11) for door in frame.openings]
    plain=Solids();bright=Solids()
    pitch=.248;course=.068
    for j in range(floor((frame.top-p.f)/course)):
        base=p.f+j*course
        low=base+.004;high=min(base+.063,frame.top-.058)
        if high<=low:
            continue
        for i in range(-1,ceil(frame.length/pitch)):
            start=max(.007,(i+(j%2)*.50)*pitch+.004)
            end=min(frame.length-.007,(i+(j%2)*.50)*pitch+.242)
            if end-start<.024:
                continue
            intervals=[(start,end)]
            for u0,u1,z0,z1 in cuts:
                if low>z1 or high<z0:
                    continue
                intervals=[part for a,b in intervals
                           for part in [(a,min(b,u0)),(max(a,u1),b)] if part[1]-part[0]>.027]
            for a,b in intervals:
                target=bright if (i*7+j*11)%9<2 else plain
                frame.box(target,a,b,-(.010+.002*((i+j)%4)),.002,low,high)
    for suffix,geo,color in (("main",plain,"brick"),("light",bright,"brick_light")):
        p.object(f"brick-courses-{frame.id.lower()}-{suffix}",f"Brick courses {frame.id} {suffix}",geo,
                 "Masonry","brick_relief",color,frame.source)
    foundation=Solids(); skirt=Solids()
    if frame.id=="EAST":
        vent_centres=[v-frame.a.y for v in (4.54,8.73,11.26)]
        vent_edges=[(u-.122,u+.122) for u in vent_centres]
        solid_ranges=list(zip([0.]+[r for l,r in vent_edges],[l for l,r in vent_edges]+[frame.length]))
        frame.box(foundation,0,frame.length,-.007,.27,9.18,9.365)
        frame.box(foundation,0,frame.length,-.007,.27,9.496,p.f-.003)
        for l,r in solid_ranges:
            frame.box(foundation,l,r,-.007,.27,9.365,9.496)
            frame.box(skirt,l+.005,r-.005,-.057,-.005,9.36,9.49)
    else:
        for start,end in parallel_segments(frame.length,frame.openings,"door"):
            points=[(start,-.007),(end,-.007),(end,.27),(start,.27)]
            foundation.patch([frame.xyz(u,v,p.f-.003,True) for u,v in points],
                             [frame.xyz(u,v,9.18,True) for u,v in points])
            if end-start>.05:
                frame.box(skirt,start+.008,end-.008,-.057,-.005,9.36,9.49)
    p.object("foundation-"+frame.id.lower(),"Low wall foundation "+frame.id,foundation,
             "Masonry","foundation","mortar",frame.source,state="inferred")
    p.object("wall-base-"+frame.id.lower(),"Low brick plinth "+frame.id,skirt,
             "Masonry","plinth","stone",frame.source,bevel=.012)
    piers=Solids()
    for u in PIERS.get(frame.id,()):
        frame.box(piers,u-.126,u+.126,-.071,-.005,p.f-.134,frame.top-.145)
        frame.box(piers,u-.157,u+.157,-.102,-.004,p.f-.160,p.f+.115)
        frame.box(piers,u-.156,u+.156,-.10,-.005,frame.top-.145,frame.top-.042)
        for i in range(44):
            z0=p.f-.018+i*.069
            if z0>frame.top-.15:break
            frame.box(piers,u-.124,u+.124,-.079,-.069,z0,z0+.057)
    if piers.faces:
        p.object("wall-piers-"+frame.id.lower(),"Shallow wall piers "+frame.id,piers,
                 "Masonry","pilaster","brick",frame.source,bevel=.005)

def parallel_segments(length,openings,kind):
    end=0
    for opening in sorted(openings,key=lambda o:o["at"]):
        if opening["kind"]==kind:
            near=opening["at"]-opening["width"]/2
            yield (end,near)
            end=opening["at"]+opening["width"]/2
    yield (end,length)

def build_window(frame,o):
    p=frame.p
    cid=o["id"].lower()
    m=o["at"];a=m-o["width"]/2;b=m+o["width"]/2
    lo,hi=p.f+o["bottom"],p.f+o["top"]
    wood=Solids();leaf=Solids();mesh_glass=Solids();trim=Solids();head=Solids()
    for limiter in (a,b-.059):
        frame.box(wood,limiter,limiter+.059,.065,.219,lo,hi)
    for band in (lo,hi-.061):
        frame.box(wood,a+.059,b-.059,.065,.215,band,band+.061)
    frame.box(mesh_glass,a+.062,b-.062,.167,.174,lo+.063,hi-.064)
    leaves=[(a+.062,b-.061)] if o["width"]<.71 else [(a+.061,m-.008),(m+.008,b-.061)]
    for left,right in leaves:
        for edge in (left,right-.039):
            frame.box(wood,edge,edge+.039,.018,.081,lo+.053,hi-.055)
        for base in (lo+.057,lo+(hi-lo)*.50,hi-.103):
            frame.box(wood,left+.038,right-.038,.018,.085,base,base+.042)
        count=floor((hi-lo-.17)/.056)
        for i in range(count):
            z1=lo+.108+i*.056
            if abs(z1-(lo+hi)/2)<.040:
                continue
            # Tilted blades leave daylight between each pair of adjacent leaf surfaces.
            sides=[(.017,z1),(.066,z1+.026),(.066,z1+.037),(.017,z1+.012)]
            vertices=[frame.xyz(pos,d,z) for pos in (left+.039,right-.039) for d,z in sides]
            leaf.supply(vertices,[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)])
    trim.patch([frame.xyz(a-.105,-.129,lo-.009),frame.xyz(b+.105,-.129,lo-.009),
                frame.xyz(b+.105,.081,lo+.034),frame.xyz(a-.105,.081,lo+.034)],
               [frame.xyz(a-.105,-.129,lo-.082),frame.xyz(b+.105,-.129,lo-.082),
                frame.xyz(b+.105,.081,lo-.027),frame.xyz(a-.105,.081,lo-.027)])
    sill_slot_n=ceil((b-a+.12)/.072)
    for i in range(sill_slot_n):
        u=a-.06+i*(b-a+.12)/sill_slot_n
        step=(b-a+.12)/sill_slot_n
        offset=.048*((u-m)/(.5*o["width"]+.06))**2
        frame.box(head,u+.003,u+step-.003,-.036,.003,hi+.006,hi+.179-offset)
    src=[*frame.source,"HERITAGE-P74-WOOD"]
    for suffix,label,geo,target,color,width in (
        ("frame","Original wood frame",wood,"window","wood",.007),
        ("louvres","Open-gap timber louvres",leaf,"window","wood",0),
        ("glazing","Inset pane",mesh_glass,"window","glass",0),
        ("sill","Draining sill",trim,"window_trim","stone",.005),
        ("head","Upright-brick header",head,"window_trim","brick_light",.005),
    ):
        p.object(cid+"-"+suffix,label+" "+o["id"],geo,"Joinery",target,color,src,bevel=width)

def build_door(frame,o):
    p=frame.p;cid=o["id"].lower()
    a=o["at"]-o["width"]/2; b=o["at"]+o["width"]/2
    low=p.f+o["bottom"];high=p.f+o["top"]
    state=o.get("state","inferred" if not frame.outer else "photo_estimated")
    src=frame.source if cid!="w-main" else [*frame.source,"HERITAGE-P74-DOOR"]
    casing=Solids(); threshold=Solids(); glass=Solids(); leaf=Solids(); handle=Solids()
    if frame.outer:
        v0=.036;v1=.229;hinge=.153
    else:
        v0=-.09;v1=.095;hinge=.019
    for u0,u1 in ((a,a+.075),(b-.075,b)):
        frame.box(casing,u0,u1,v0,v1,low,high)
    frame.box(casing,a+.075,b-.075,v0,v1,high-.071,high)
    leaf_high=high-.11
    if frame.outer:
        leaf_high=high-.436
        frame.box(casing,a+.076,b-.076,v0,v1,leaf_high,leaf_high+.070)
        frame.box(glass,a+.078,b-.078,.105,.119,leaf_high+.073,high-.074)
        if cid=="w-main":
            frame.box(casing,(a+b)/2-.026,(a+b)/2+.026,v0,.167,leaf_high+.066,high-.07)
        frame.box(threshold,a+.027,b-.027,-.143,frame.thickness+.012,low-.083,low)
        if o["id"]=="W-MAIN":
            brick=Solids()
            for i in range(18):
                t=(b-a+.12)/18
                u=a-.06+i*t
                frame.box(brick,u+.003,u+t-.003,-.067,.002,high+.003,high+.155)
            p.object(cid+"-brick-head","West door upright brick head",brick,"Masonry","door_trim","brick_light",src)
    hinge_points=[(a+.078,1),(b-.078,-1)] if cid=="w-main" else [(a+.078,1)]
    for axis_u,sign in hinge_points:
        width=(b-a-.167)/(2 if cid=="w-main" else 1)
        direction=-1 if frame.id in ("INT-GALLERY",) else 1
        angle=radians(95 if cid=="w-main" else 93)
        def pos(x,depth,z,h=axis_u,sgn=sign):
            u=h+sgn*(x*cos(angle)-depth*sin(angle))
            v=hinge+direction*(x*sin(angle)+depth*cos(angle))
            return frame.xyz(u,v,z)
        def block(target,x0,x1,y0,y1,z0,z1):
            target.supply([pos(x,y,z) for z in (z0,z1)
                           for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1))],
                          [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        block(leaf,0,width,-.022,.025,low+.015,leaf_high-.018)
        for edge in (0,width-.057):
            block(leaf,edge,edge+.057,-.031,.032,low+.028,leaf_high-.021)
        for z0 in (low+.045,low+.71,low+1.21,leaf_high-.074):
            block(leaf,.056,width-.056,-.030,.031,z0,z0+.048)
        handle.rod(pos(width-.07,-.071,low+1.02),pos(width-.07,.07,low+1.02),.022,10)
        handle.rod(pos(width-.13,-.073,low+1.02),pos(width-.035,-.073,low+1.02),.018,10)
    for suffix,label,geo,color,walk in (
        ("case","Door casing and transom",casing,"wood","obstacle"),
        ("leaf","Open panel door leaf",leaf,"wood_high","obstacle"),
        ("hardware","Lever and latch",handle,"hardware",None),
        ("glass","Door toplight",glass,"glass",None),
        ("threshold","Stone threshold",threshold,"stone","support"),
    ):
        if geo.faces:
            p.object(cid+"-"+suffix,label+" "+o["id"],geo,"Joinery","door",color,src,state=state,walk=walk,bevel=.004)

def full_exterior(p):
    for wall in p.spec["walls"]:
        frame=WallFrame(p,wall)
        build_wall_body(frame)
        if frame.outer:
            build_wall_relief(frame)
        for opening in frame.openings:
            if opening["kind"]=="door":
                build_door(frame,opening)
            else:
                build_window(frame,opening)
    mark=Solids()
    frame=WallFrame(p,p.spec["walls"][0])
    frame.box(mark,8.90,9.23,-.083,-.016,p.f+2.01,p.f+2.17)
    p.object("west-number-plaque","West house-number plate 371",mark,"Joinery","sign","hardware",
             ["HERITAGE-P74-DOOR"],state="documented",bevel=.008)
    bpy=__import__("bpy")
    data=bpy.data.curves.new("371 relief glyphs","FONT")
    data.body="371"; data.align_x="CENTER"; data.align_y="CENTER";data.size=.115
    data.extrude=.002
    mark_obj=bpy.data.objects.new("Three-digit plaque inscription",data)
    p.groups["Joinery"].objects.link(mark_obj)
    from mathutils import Matrix
    loc=Vector(frame.xyz(9.065,-.090,p.f+2.089))
    local=Matrix(((0,0,-1,loc.x),(-1,0,0,loc.y),(0,1,0,loc.z),(0,0,0,1)))
    mark_obj.matrix_world=p.placement@local
    with bpy.context.temp_override(object=mark_obj,active_object=mark_obj,selected_objects=[mark_obj]):
        mark_obj.select_set(True)
        bpy.ops.object.convert(target="MESH")
        mark_obj.select_set(False)
    mark_obj.data.materials.append(p.materials["paper"])
    for key,value in (("part_id",p.campus["part_id"]),("entity_id",p.campus["entity_id"]),
                      ("geometry_revision",p.campus["geometry_revision"]),
                      ("component_id","west-number-371"),("role","sign"),("evidence_state","documented"),
                      ("source_ids_json",'["HERITAGE-P74-DOOR"]'),("display_group","Joinery")):
        mark_obj[key]=value
    p.components["west-number-371"]=mark_obj
    lights=Solids();bracket=Solids()
    for u in (3.83,6.82,9.62):
        z=p.f+2.59
        frame.box(bracket,u-.047,u+.047,-.115,-.054,z+.10,z+.25)
        lights.rod(frame.xyz(u,-.076,z+.205),frame.xyz(u,-.23,z+.198),.019,10)
        frame.box(lights,u-.065,u+.065,-.288,-.169,z-.078,z+.102)
        frame.box(lights,u-.073,u+.073,-.3,-.158,z+.071,z+.115)
    p.object("west-wall-lanterns","West wall lanterns and brackets",lights,"Joinery","equipment","hardware",
             ["PRESS-2018-W"],bevel=.009)
    p.object("west-wall-lantern-mounts","West lantern support plates",bracket,"Joinery","equipment","metal",
             ["PRESS-2018-W"],bevel=.007)
    enamel=Solids();slot=Solids()
    for v in (3.39,10.75):
        enamel.box((p.w+.18,v-.43,9.39,p.w+.58,v+.43,9.955))
        enamel.box((p.w+.14,v-.48,9.337,p.w+.63,v+.48,9.39))
        for k in range(8):
            zz=9.47+.053*k
            slot.box((p.w+.581,v-.37,zz,p.w+.591,v+.37,zz+.022))
    p.object("east-condenser-bodies","Two east wall gridded units with plinths",enamel,"Masonry","equipment","metal",
             ["HERITAGE-P74-E"],bevel=.009)
    p.object("east-condenser-face","East units ventilation faces",slot,"Masonry","equipment","hardware",
             ["HERITAGE-P74-E"],bevel=.009)
    openings=Solids();jamb=Solids()
    for v in (4.54,8.73,11.26):
        for i in range(4):
            z0=9.378+i*.030
            openings.box((p.w-.188,v-.121,z0,p.w-.168,v+.121,z0+.008))
        jamb.box((p.w-.022,v-.16,9.48,p.w+.045,v+.16,9.54))
        for on_side in (-1,1):
            u=v+on_side*.137
            jamb.box((p.w-.022,u-.018,9.36,p.w+.037,u+.018,9.495))
    p.object("east-foundation-vent-grilles","East wall foot ventilation gaps",openings,"Masonry","vent","hardware",
             ["HERITAGE-P74-E"],bevel=.003)
    p.object("east-foundation-vent-bead","Foundation vent masonry surround",jamb,"Masonry","vent_trim","brick",
             ["HERITAGE-P74-E"],bevel=.008)

def floor_and_porches(p,grade):
    corner=p.p["south_porch_start_x"];pd=p.p["south_porch_back_y"]
    floorplan=[(0,0),(corner,0),(corner,pd),(p.w,pd),(p.w,p.d),(0,p.d)]
    slab=Solids()
    slab.prism(floorplan,p.f-.218,p.f)
    p.object("l1-slab","L1 solid foot-supported floor",slab,"Fixed interior","floor","floor",
             ["HERITAGE-P74-MAP"],state="inferred",walk="support",bevel=.004)
    porch=p.z["porch"]
    p.box("south-porch-slab","South covered porch deck",(corner,.02,9.30,p.w,pd+.10,porch),
          "Site","floor","floor",["HERITAGE-P74-S","HERITAGE-P74-PIER"],walk="support",bevel=.008)
    p.box("south-entry-step","South porch tread",(8.70,-.48,9.31,10.31,.046,9.428),"Site","stair","stone",
          ["HERITAGE-P74-S"],walk="support",bevel=.009)
    p.box("north-door-step","North side exterior landing",(14.16,p.d-.006,9.23,15.60,p.d+.46,9.456),
          "Site","stair","stone",["HERITAGE-P74-N"],state="inferred",walk="support",bevel=.01)
    lowest=p.z["west_walk_end"]; step=p.z["west_step_1"]; upper=p.z["west_deck"]
    center=grade.west_centre
    ww=1.63
    approach=Solids()
    bounds=(-11.7,center-ww/2,-3.74,center+ww/2)
    approach.patch([(u,v,grade.approach_top(u)) for u,v in [(bounds[0],bounds[1]),(bounds[2],bounds[1]),(bounds[2],bounds[3]),(bounds[0],bounds[3])]],
                   [(u,v,grade.approach_top(u)-.098) for u,v in [(bounds[0],bounds[1]),(bounds[2],bounds[1]),(bounds[2],bounds[3]),(bounds[0],bounds[3])]])
    p.object("west-walk","Campus footpath toward the west door",approach,"Site","path","stone",
             ["HERITAGE-P74-MAP","HERITAGE-P74-W"],state="inferred",walk="support")
    joints=Solids()
    for i in range(1,17):
        x=-11.70+i*.478
        top=grade.approach_top(x)
        joints.box((x-.014,center-ww/2+.006,top-.001,x+.014,center+ww/2-.006,top+.003))
    p.object("west-walk-joints","West path paving lines",joints,"Site","paving_joint","mortar",
             ["HERITAGE-P74-W"],state="inferred")
    for label,x0,x1,top in (("lower",-3.78,-3.45,lowest),("upper",-3.45,-3.17,step)):
        p.box("west-step-"+label,"West gate "+label+" tread",(x0,center-1.01,9.19,x1,center+1.01,top),
              "Site","stair","stone",["PRESS-2018-W","HERITAGE-P74-W"],walk="support",bevel=.007)
    p.box("west-deck-frame","West deck timber perimeter and subframe",(-3.17,.02,9.27,-.018,p.d-.03,upper-.042),
          "Site","platform","structure",["HERITAGE-P74-W","PRESS-2018-W"],bevel=.005)
    timber=Solids();trim=Solids()
    for i in range(88):
        y=.027+i*.139
        timber.box((-3.16,y,upper-.051,-.022,y+.132,upper))
    for u in (-3.17,-.092):
        trim.box((u,.03,9.365,u+.078,p.d-.03,upper-.001))
    p.object("west-deck-boards","Western deck 88 boards",timber,"Site","floor","wood_high",
             ["HERITAGE-P74-W","PRESS-2018-W"],walk="support",bevel=.003)
    p.object("west-deck-edge","West deck perimeter fascia",trim,"Site","platform","wood",
             ["HERITAGE-P74-W","PRESS-2018-W"],bevel=.006)
    pickets=Solids()
    for y0,y1 in ((.19,center-1.0),(center+1.0,p.d-.18)):
        for z1 in (upper+.13,upper+.74):
            pickets.box((-3.15,y0,z1,-3.05,y1,z1+.066))
        n=ceil((y1-y0)/.182)
        for i in range(n+1):
            y=y0+i*(y1-y0)/n
            f=.040 if i%13==0 or i in (0,n) else .025
            pickets.box((-3.104-f,y-f,upper-.034,-3.104+f,y+f,upper+.82+(0.055 if f>.03 else 0)))
    p.object("west-timber-rail","West platform timber rails with open entry",pickets,"Site","railing","wood",
             ["HERITAGE-P74-W","PRESS-2018-W"],walk="obstacle",bevel=.005)
    porch_posts(p)

def porch_posts(p):
    z=p.z["porch"]
    beam_z=p.z["eave_soffit"]
    src=["HERITAGE-P74-S","HERITAGE-P74-E","HERITAGE-P74-PIER","HERITAGE-P74-RAIL"]
    for index,u in enumerate(p.p["porch_posts_x"],1):
        core=Solids();bricks=Solids()
        v=.223
        stem=.167
        core.box((u-.223,v-.21,9.34,u+.223,v+.21,z+.18))
        core.box((u-.185,v-.183,z+.158,u+.185,v+.183,z+.225))
        core.box((u-stem,v-stem,z+.219,u+stem,v+stem,beam_z-.247))
        for i,(sz,k) in enumerate(((.184,.247),(.203,.174),(.225,.101))):
            core.box((u-sz,v-sz,beam_z-k,u+sz,v+sz,beam_z-k+.076))
        for i in range(41):
            zz=z+.231+i*.069
            if zz+.058>=beam_z-.247:
                break
            for side in (-1,1):
                inner=side*(stem-.002);outer=side*(stem+.009)
                v0,v1=sorted((v+inner,v+outer))
                x0,x1=sorted((u+inner,u+outer))
                split=.07 if i%2==0 else -.06
                for a,b in ((-stem+.003,split-.004),(split+.004,stem-.003)):
                    bricks.box((u+a,v0,zz,u+b,v1,zz+.059))
                    bricks.box((x0,v+a,zz,x1,v+b,zz+.059))
        p.object(f"south-pier-{index}","South porch brick pier no. "+str(index),core,"Masonry","column","brick",
                 src,walk="obstacle",bevel=.009)
        p.object(f"south-pier-{index}-masonry","Staggered porch pier masonry "+str(index),bricks,"Masonry","brick_relief","brick_light",
                 src,bevel=.004)
    for index,(x0,x1) in enumerate(((6.24,8.74),(10.33,11.5),(11.81,16.09)),1):
        rail=Solids();head=Solids(); y=.21
        rail.box((x0,y-.132,z-.082,x1,y+.135,z+.154))
        rail.box((x0,y-.119,z+.136,x1,y+.119,z+.203))
        rail.box((x0,y-.113,z+.642,x1,y+.113,z+.751))
        n=ceil((x1-x0)/.244)
        for i in range(n+1):
            step=x0+.046+i*(x1-x0-.092)/n
            rail.box((step-.046,y-.083,z+.199,step+.046,y+.083,z+.661))
        for i in range(max(1,ceil((x1-x0)/.073))):
            u=x0+i*.073
            head.box((u+.002,y-.134,z+.728,min(x1,u+.069),y+.134,z+.795))
        p.object(f"south-brick-rail-{index}","Perforated south masonry rail "+str(index),rail,"Masonry","railing","brick",
                 src,walk="obstacle",bevel=.008)
        p.object(f"south-brick-rail-coping-{index}","Set-on-edge rail coping "+str(index),head,"Masonry","railing","brick_light",
                 src,bevel=.004)
    rail=Solids();cap=Solids()
    x=p.w-.22
    rail.box((x-.115,.40,z-.086,x+.115,2.48,z+.200))
    rail.box((x-.113,.40,z+.643,x+.113,2.48,z+.748))
    for i in range(9):
        v=.471+i*.239
        rail.box((x-.08,v-.050,z+.192,x+.08,v+.050,z+.658))
    for i in range(29):
        v=.396+i*.072
        cap.box((x-.136,v+.001,z+.73,x+.136,v+.067,z+.795))
    p.object("east-porch-brick-rail","Return porch rail against the east masonry corner",rail,"Masonry","railing","brick",
             src,walk="obstacle",bevel=.008)
    p.object("east-porch-brick-rail-coping","East porch coping bricks",cap,"Masonry","railing","brick_light",
             src,bevel=.004)

