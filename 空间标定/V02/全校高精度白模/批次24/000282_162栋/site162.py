"""162 栋场地显示接合与独立地下工程候选。"""
import gzip
import json
import math

from mathutils import Vector
from mathutils.bvhtree import BVHTree
from geo162 import (ROOT,SPEC,U0,U1,V0,V1,LEVELS,SITE,DRAFT,MeshParts,local_xy,
                    clipped_plate,strip_open,swing_door)

PATCH=(-62.0,-15.6,63.0,28.9)
GROUND=LEVELS["L1"]
B1=LEVELS["B1"]
ROOF_B1=SPEC["b1_top_z_m"]
RAMP_V=(-19.6,22.8)
RAMP_U=SPEC["north_ramp_u_m"]
RAMP_HALF=2.45

def clamp(x, a=0.0, b=1.0):
    return min(max(x,a),b)

def clip(poly, dim, edge, keep_positive):
    if not poly:
        return []
    keep=1 if keep_positive else -1
    result=[]
    line=poly[-1]
    old=keep*(line[dim]-edge)
    for point in poly:
        new=keep*(point[dim]-edge)
        if (old>=0) != (new>=0):
            t=old/(old-new)
            result.append(tuple(p+t*(q-p) for p,q in zip(line,point)))
        if new>=0:
            result.append(point)
        line,old=point,new
    return result

def clipped(poly, bounds):
    x,y,X,Y=bounds
    for dim,edge,direction in ((0,x,True),(0,X,False),(1,y,True),(1,Y,False)):
        poly=clip(poly,dim,edge,direction)
    return poly

def polygon_area(poly):
    return .5*abs(sum(p[0]*q[1]-q[0]*p[1] for p,q in zip(poly,poly[1:]+poly[:1])))

class Terrain:
    def __init__(self):
        with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf8") as stream:
            terrain=json.load(stream)
        self.faces=terrain["faces"]
        self.raw=[(*local_xy(p),p[2]) for p in terrain["vertices"]]
        self.frozen=BVHTree.FromPolygons(self.raw,self.faces,all_triangles=True)
        self.patch_surface=None
        self.sections=[]
        self.integrals={}

    @staticmethod
    def height(tree,u,v):
        position=tree.ray_cast(Vector((u,v,30.0)),Vector((0,0,-1)),40)[0]
        return float(position.z) if position is not None else None

    def grade(self,u,v):
        h=self.height(self.patch_surface,u,v) if self.patch_surface else None
        return h if h is not None else self.height(self.frozen,u,v)

    @staticmethod
    def proposal(u,v,z):
        edge_x=clamp((61.0-abs(u))/4.5)
        edge_n=clamp((20.8-v)/6.6)
        edge_s=clamp((v+14.40)/2.5)
        activation=edge_x*edge_n*edge_s
        if activation<=0:
            return z
        # Keep the west side below its sill, while the east podium retains the fall.
        high_z=10.62-.012*max(0,u+10)
        simple=min(high_z,z+.79)
        if v>11:
            simple=min(simple,10.49)
        return z+(simple-z)*activation

    def build(self, b):
        x,y,X,Y=PATCH
        ramps=[(u-RAMP_HALF-.09,11.76,u+RAMP_HALF+.09,RAMP_V[1]) for u in RAMP_U]
        # The building replaces the display terrain beneath the structural footprint.
        exclusions=ramps+[(U0+.012,V0+.012,U1-.012,V1-.012)]
        edges_x=sorted({x,X,*range(-61,63),*(v for r in exclusions for v in (r[0],r[2]))})
        edges_y=sorted({y,Y,-14.4,20.8,*(range(-15,29)),*(v for r in exclusions for v in (r[1],r[3]))})
        active=MeshParts()
        surrounding=MeshParts()
        cut=fill=maximum=area=0.0
        out_boxes=((-150,-150,x,150),(X,-150,150,150),(x,-150,X,y),(x,Y,X,150))

        def addface(shape, builder, changed):
            nonlocal cut,fill,maximum,area
            if len(shape)<3 or polygon_area(shape)<1e-8:
                return
            coords=[(u,v,self.proposal(u,v,z) if changed else z) for u,v,z in shape]
            if changed:
                deltas=[q[2]-p[2] for p,q in zip(shape,coords)]
                A=polygon_area(shape)
                fill+=A*sum(max(d,0) for d in deltas)/len(deltas)
                cut+=A*sum(max(-d,0) for d in deltas)/len(deltas)
                maximum=max(maximum,max(abs(d) for d in deltas))
                area+=A
            builder.add(coords,[(0,i,i+1) for i in range(1,len(coords)-1)],"site")

        for face in self.faces:
            tri=[self.raw[i] for i in face]
            for bounds in out_boxes:
                addface(clipped(tri,bounds),surrounding,False)
            poly=clipped(tri,PATCH)
            if not poly:
                continue
            lo_x=min(p[0] for p in poly)
            hi_x=max(p[0] for p in poly)
            lo_y=min(p[1] for p in poly)
            hi_y=max(p[1] for p in poly)
            for a,A in zip(edges_x,edges_x[1:]):
                if A<=lo_x or a>=hi_x:
                    continue
                for c,C in zip(edges_y,edges_y[1:]):
                    if C<=lo_y or c>=hi_y:
                        continue
                    if any(r0<(a+A)/2<r1 and s0<(c+C)/2<s1 for r0,s0,r1,s1 in exclusions):
                        continue
                    addface(clipped(poly,(a,c,A,C)),active,True)
        self.patch_surface=BVHTree.FromPolygons(active.vertices,active.faces,all_triangles=True)
        b.new("SITE-GRADE",active,"site","SITE",evidence="inferred",sources=(SITE,DRAFT),
              walk="support",name="162 场地连续显示补片")
        b.new("CTX-FROZEN-TIN",surrounding,"site","SITE",evidence="documented",sources=(SITE,),
              context=True,name="绕补片裁切的冻结地形")
        outer_edge_tests=[]
        for u,v in ((x,c) for c in range(-15,29,2)):
            outer_edge_tests.append((u,v))
        for u,v in ((X,c) for c in range(-15,29,2)):
            outer_edge_tests.append((u,v))
        for u in range(-60,61,4):
            outer_edge_tests.extend(((u,y),(u,Y)))
        seam_errors=[abs(self.grade(u,v)-self.height(self.frozen,u,v)) for u,v in outer_edge_tests]
        self.integrals={"estimate_method":"逐三角片局部裁切与顶点差积分；车库明切槽另计",
                        "net_cut_estimate_m3":round(cut,3),"net_fill_estimate_m3":round(fill,3),
                        "max_changed_height_m":round(maximum,4),"graded_context_area_m2":round(area,2),
                        "perimeter_samples":len(seam_errors),"max_display_seam_m":round(max(seam_errors),6)}
        for v in (-12.21,12.22,18.7,26.0):
            self.sections.append({"axis":"u","v_m":v,"samples":[
                [u,self.height(self.frozen,u,v),self.grade(u,v)] for u in range(-58,61,4)]})
        self.sections.append({"axis":"v","u_m":0,"samples":[
            [v,self.height(self.frozen,0,v),self.grade(0,v)] for v in range(12,29)]})
        b.metrics["site_patch"]=self.integrals

    def entry_and_plinth(self,b):
        plinth=MeshParts()
        # Segment sill skirts so the fine mesh follows the local cut/fill rather than bridging it.
        run_u=[U0+i*(U1-U0)/44 for i in range(45)]
        for v,signal in ((V0,-1),(V1,1)):
            for a,A in zip(run_u,run_u[1:]):
                if v>0 and any(abs((a+A)/2-u)<RAMP_HALF+.18 for u in RAMP_U):
                    continue
                g=[min(GROUND-.45,self.grade(u,v+signal*.21)-.045) for u in (a,A)]
                outer=[(a,v),(A,v)]
                inner=[(a,v-signal*.47),(A,v-signal*.47)]
                if signal>0:
                    outer.reverse(); inner.reverse(); g.reverse()
                plinth.irregular_strip(outer,inner,g,GROUND-.22,"concrete")
        run_v=[V0+i*(V1-V0)/16 for i in range(17)]
        for u,signal in ((U0,-1),(U1,1)):
            for a,A in zip(run_v,run_v[1:]):
                g=[min(GROUND-.45,self.grade(u+signal*.21,v)-.045) for v in (a,A)]
                outer=[(u,a),(u,A)]
                inner=[(u-signal*.47,a),(u-signal*.47,A)]
                if signal<0:
                    outer.reverse(); inner.reverse(); g.reverse()
                plinth.irregular_strip(outer,inner,g,GROUND-.22,"concrete")
        b.new("SITE-PLINTH",plinth,"foundation","SITE",sources=(SITE,DRAFT),walk="obstacle")
        ref=[]
        for key,u,v in (
            ("SW",-53.7,-12.24),("S_MID",0,-12.24),("SE",53.0,-12.24),
            ("W_END",-55.51,1.3),("E_END",55.51,.8),("NW",-41.2,12.26),("NE",42.7,12.26),
        ):
            z=self.grade(u,v)
            b.contact(key,(u,v,z),"墙脚外邻地面")
            ref.append((u,v,z))
        walk=MeshParts()
        approach=27.1
        bottom=self.grade(0,approach)+.007
        lower=GROUND-.424
        walk.ramp(-1.7,18.15,1.7,approach,lower,bottom,.21,"paving")
        walk.box(-1.7,17.7,lower-.21,1.7,18.15,lower,"paving")
        stairs=[]
        for i in range(3):
            end=17.7-i*.43
            top=lower+(i+1)*(GROUND-lower)/3
            walk.box(-1.7,end-.43,lower-.26,1.7,end,top,"stone")
            stairs.append((0,end-.215,top))
            walk.box(-1.69,end-.03,top-.020,1.69,end+.007,top+.004,"joint")
        walk.box(-2.7,14.64,GROUND-.26,2.7,16.41,GROUND,"paving")
        b.new("SITE-ENTRY-WALK",walk,"site","SITE",sources=(SITE,"D162-PERMIT-PLAN",DRAFT),
              walk="support",name="北主入口人行铺地与三步踏面")
        rail=MeshParts()
        for u in (-1.62,1.62):
            rail.cylinder((u,16.44,GROUND+.91),(u,17.7,lower+.91),.037,"rail")
            for i in (0,2):
                _,v,z=stairs[i]
                rail.cylinder((u,v,z),(u,v,z+.91),.025,"rail",10)
        b.new("SITE-ENTRY-HANDRAILS",rail,"rail","SITE",sources=(DRAFT,),walk="obstacle")
        b.box("SITE-NORTH-PORCH-LANDING",(-10.6,11.88,GROUND-.21,10.6,14.64,GROUND),
              "site","SITE","paving",walk="support",sources=("D162-REFIT-L1",DRAFT))
        b.box("SITE-NORTH-PORCH-FOUNDATION",(-10.49,12.11,9.03,10.49,14.55,GROUND-.21),
              "foundation","SITE","concrete",walk="obstacle",sources=(SITE,DRAFT),
              notes="连续台基落到当地形以下，承托六根门廊柱及北雨篷。")
        b.path("OUTDOOR-NORTH-TO-L1","L1",[(0,approach,bottom),(0,22.1,bottom+(lower-bottom)*(approach-22.1)/(approach-18.15)),
                   (0,18.15,lower),(0,17.81,lower),*stairs,(0,16.28,GROUND),(0,13.2,GROUND),
                   (0,11.85,GROUND),(0,1.0,GROUND)],kind="primary_outdoor_entry")
        b.contact("NORTH_THRES",(0,13.25,GROUND),"北入口台面")
        self.sections.append({"axis":"v","u_m":0,"planned_entry_steps_uvz":stairs,
                              "north_approach_z_m":bottom,"entry_surface_z_m":GROUND})

    def ramp_garage(self,b):
        b1_walk=[]
        for i,u in enumerate(RAMP_U):
            z0=self.height(self.frozen,u,RAMP_V[1])+.025
            sid=("WEST","EAST")[i]
            floor=MeshParts()
            floor.ramp(u-RAMP_HALF,RAMP_V[0],u+RAMP_HALF,RAMP_V[1],B1,z0,.20,"paving")
            # Vehicle ramp centre joints and wheel curbs keep the lateral profile legible.
            slope=(z0-B1)/(RAMP_V[1]-RAMP_V[0])
            for side in (-1,1):
                v0,v1=RAMP_V
                x=u+side*(RAMP_HALF-.11)
                floor.ramp(x-.08,v0,x+.08,v1,B1+.105,z0+.105,.13,"stone")
            b.new(f"B1-DRIVE-{sid}",floor,"site","B1",evidence="inferred",
                  sources=("D162-PERMIT-PLAN",DRAFT),walk="support")
            sides=MeshParts()
            for sign in (-1,1):
                x=u+sign*RAMP_HALF
                vertices_v=sorted({*([RAMP_V[0]+2*i for i in range(22)]),11.76,RAMP_V[1]})
                for low,high in zip(vertices_v,vertices_v[1:]):
                    zc=B1+(low-RAMP_V[0])*slope
                    zn=B1+(high-RAMP_V[0])*slope
                    grades=(self.grade(x+sign*.17,low),self.grade(x+sign*.17,high))
                    if high<=11.76:
                        # Retaining structure continues beneath the terrain on the courtyard side.
                        top=min(ROOF_B1-.247,min(grades)-.085)
                    else:
                        top=min(GROUND-.27,max(grades)+.15)
                    if top <= max(zc,zn):
                        continue
                    outer=[(x,low),(x,high)]
                    inner=[(x+sign*.26,low),(x+sign*.26,high)]
                    if sign>0:
                        outer.reverse(); inner.reverse(); low_h=(zn,zc)
                    else:
                        low_h=(zc,zn)
                    sides.irregular_strip(outer,inner,tuple(q-.19 for q in low_h),top,"concrete")
                for v in (13.0,15.8,18.6,21.0):
                    zz=max(self.grade(x+sign*.17,v),B1+(v-RAMP_V[0])*slope+.24)
                    sides.cylinder((x+sign*.09,v,zz),(x+sign*.09,v,zz+.93),.031,"rail",10)
                for v0,v1 in zip((13.,15.8,18.6),(15.8,18.6,21.0)):
                    z_0=self.grade(x+sign*.17,v0)
                    z_1=self.grade(x+sign*.17,v1)
                    if z_0 is not None and z_1 is not None:
                        sides.cylinder((x+sign*.09,v0,z_0+.9),(x+sign*.09,v1,z_1+.9),.028,"rail",10)
            b.new(f"B1-DRIVE-{sid}-WALLS",sides,"foundation","B1",sources=(DRAFT,),walk="obstacle")
            ramp_pts=[(u,v,B1+(v-RAMP_V[0])*slope) for v in (RAMP_V[1],18.14,13.0,4.0,-6.0,-14.0,-19.6)]
            b.path(f"B1-CAR-{sid}","B1",ramp_pts,kind="vehicle_approach")
            b1_walk.append({"direction":sid,"slope":round(slope,4),"stations_uvz":ramp_pts})
        b.metrics["vehicle_ramps"]=b1_walk

def basement(b,terrain):
    x,y,X,Y=SPEC["b1_envelope_uv_m"]
    slab=MeshParts()
    slab.box(x,y,B1-.29,X,Y,B1,"floor")
    b.new("B1-FLOOR",slab,"floor","B1",walk="support")
    deck=MeshParts()
    roof_holes=[(u-RAMP_HALF-.19,-18.55,u+RAMP_HALF+.19,Y+.1) for u in RAMP_U]
    roof_holes.append((6.62,-5.55,15.9,-1.64))
    clipped_plate(deck,(x,y,X,Y),ROOF_B1-.245,ROOF_B1,roof_holes,"concrete")
    b.new("B1-ROOF-DECK",deck,"floor","B1",walk="both")
    b.anchor("B1-FLOOR",(x,y,B1-.29))
    west_east=MeshParts()
    west_east.box(x-.31,y,B1,x,Y,ROOF_B1,"concrete")
    west_east.box(X,y,B1,X+.31,Y,ROOF_B1,"concrete")
    west_east.box(x,y-.31,B1,X,y,ROOF_B1,"concrete")
    opens=[(u-RAMP_HALF-.045,u+RAMP_HALF+.045,B1,z) for u,z in zip(RAMP_U,(10.82,10.82))]
    strip_open(west_east,"u",(x,X),(Y,Y+.30),B1,ROOF_B1,opens,"concrete")
    b.new("B1-CLOSING-WALLS",west_east,"wall","B1",walk="obstacle")
    columns=MeshParts()
    for u in range(-44,47,8):
        for v in (-37.7,-20.85,-3.82,13.3):
            if 6<u<17 and -6<v<-1:
                continue
            columns.box(u-.27,v-.31,B1,u+.27,v+.31,ROOF_B1-.245,"concrete")
            columns.box(u-.47,v-.53,ROOF_B1-.47,u+.47,v+.53,ROOF_B1-.245,"concrete")
    b.new("B1-COLUMN-GRID",columns,"column","B1",walk="obstacle")
    equipment_rooms=(
        ("MECH","水泵设备间","mechanical",(-49.1,-49.55,-34.0,-43.8)),
        ("ELEC","配电控制间","mechanical",(19.0,-49.55,31.1,-43.8)),
        ("CYCLE","非机动车停放","bicycle",(-30.5,-49.55,17.5,-43.8)),
        ("STORE","车库维护间","service",(34.0,-49.55,46.5,-43.8)),
    )
    for label,name,use,bounds in equipment_rooms:
        a,c,A,C=bounds
        rid=f"B1-{label}"
        b.room(rid,"B1",name,use,bounds,sources=(DRAFT,"D162-PERMIT-PLAN"))
        walls=MeshParts()
        mid=(a+A)/2
        walls.box(a-.12,c,B1,a+.12,C,ROOF_B1-.25,"paint")
        walls.box(A-.12,c,B1,A+.12,C,ROOF_B1-.25,"paint")
        walls.box(a+.12,c-.12,B1,A-.12,c+.12,ROOF_B1-.25,"paint")
        strip_open(walls,"u",(a+.12,A-.12),(C-.12,C+.12),B1,ROOF_B1-.25,[(mid-.66,mid+.66,B1,B1+2.21)],"paint")
        swing_door(walls,"u",mid-.66,mid+.66,C,B1,B1+2.21,opening_side=-1)
        b.new(rid+"-ENCLOSURE",walls,"wall","B1",walk="obstacle",room=rid)
        kit=MeshParts()
        if label=="MECH":
            for u in (a+1.5,a+4.7,a+7.9,a+11.1):
                kit.box(u-.53,c+.40,B1,u+.53,c+2.17,B1+.20,"concrete")
                kit.cylinder((u,c+.71,B1+.61),(u,c+1.80,B1+.61),.30,"equipment",16)
                kit.cylinder((u,c+1.8,B1+.61),(u,c+2.3,B1+.61),.13,"hardware")
                kit.cylinder((u,c+2.3,B1+.59),(u,c+2.3,B1+1.58),.11,"hardware")
            kit.cylinder((a+.72,c+2.3,B1+1.58),(A-.7,c+2.3,B1+1.58),.12,"rail")
        elif label=="CYCLE":
            for u in [a+.75+i*.74 for i in range(61) if abs(a+.75+i*.74-mid)>1.5]:
                kit.cylinder((u,c+.38,B1),(u,c+.38,B1+.64),.031,"rail",8)
                kit.cylinder((u,c+.38,B1+.64),(u,c+1.32,B1+.64),.031,"rail",8)
                kit.cylinder((u,c+1.32,B1+.64),(u,c+1.32,B1),.031,"rail",8)
        else:
            for u in range(math.ceil(a+1),math.floor(A-1),2):
                kit.box(u-.61,c+.30,B1,u+.61,c+.91,B1+1.95,"equipment")
                kit.box(u-.45,c+.92,B1+1.03,u+.45,c+.955,B1+1.73,"screen")
                kit.box(u+.35,c+.96,B1+.64,u+.43,c+.995,B1+.97,"hardware")
        b.new(rid+"-EQUIPMENT",kit,"equipment","B1",walk="obstacle",room=rid)
        b.path(rid+"-ENTRY","B1",[(mid,C+.8,B1),(mid,C-.85,B1)],kind="room_access",room_id=rid)
    lines=MeshParts()
    physical=MeshParts()
    stall_count=0
    for r,row in enumerate((-41.7,-31.2,-23.9,-13.5,-5.7,6.0)):
        sign=1 if r%2 else -1
        for i in range(30):
            u=-44.5 + i*3.04
            if 5.0<u<16.5 and row in (-5.7,6.0):
                continue
            stall_count+=1
            lines.box(u-.028,row,B1+.001,u+.028,row+4.68,B1+.008,"joint")
            lines.box(u+.09,row+.06,B1+.002,u+2.99,row+.10,B1+.008,"joint")
            physical.box(u+.55,row+(.25 if sign<0 else 4.45),B1,u+2.45,
                         row+(.42 if sign<0 else 4.62),B1+.095,"concrete")
    b.room("B1-PARK","B1","机动车停放与通道","parking",(x,y,X,Y),sources=("D162-PERMIT-PLAN",DRAFT),
           white_model_bays=stall_count,confirmed_site_marked_spaces=180)
    b.new("B1-STALL-PAINT",lines,"line","B1")
    b.new("B1-WHEEL-STOPS",physical,"equipment","B1",room="B1-PARK",walk="obstacle")
    fixtures=MeshParts()
    for u in (-40.0,-12.0,26.0,41.0):
        for v in (-35.3,-18.8,1.7):
            fixtures.box(u-.13,v-.62,ROOF_B1-.33,u+.13,v+.62,ROOF_B1-.245,"lamp")
    for u,v in ((-32,-39),(-14,-17),(20,-23),(35,-11),(-45,5)):
        fixtures.box(u-.16,v-.15,B1,u+.16,v+.15,B1+1.32,"equipment")
        fixtures.box(u-.115,v-.164,B1+.81,u+.115,v-.149,B1+1.15,"screen")
    b.new("B1-LIGHT-CHARGE",fixtures,"equipment","B1",room="B1-PARK")
    terrain.ramp_garage(b)
    b.metrics["below_ground"]={"candidate_outer_area_m2":round((X-x)*(Y-y),2),
                               "documented_gfa_m2":7607.84,"roof_project_z_m":ROOF_B1,
                               "plan_south_limit_state":"inferred","proposed_stall_markings":stall_count}
