"""Roof, enclosure, circulation, and public-bath scenario for the independent building 116."""

from collections import Counter
from math import ceil
from mathutils import Vector

from build_dorm import Dorm
from dorm_mesh import Geometry, readable_sign
from fixtures import RoomFrame, basin_fixture, component, dorm_fittings, material, shower_fixture, support_room, toilet_fixture
from structure import Stair, actual_site, rounded_mesh, slab_mesh, wall


def set_width(geo,layout):
    located=Geometry()
    located.add_mirrored(geo,layout)
    return located


class Dorm116(Dorm):
    def __init__(self,folder,scene):
        super().__init__(folder,scene)
        self.cn=self.options["corridor_north_m"]
        self.rectangles=[(0,0,self.l,self.d)]
        self.stair=Stair("west-stair",.40,3.21,7.32,flight=2.45,landing=1.21)
        self.bath_start=self.l-5.55
        self.north=self.room_bays(3.62,self.bath_start,7)
        self.south=self.room_bays(.319,self.bath_start,8)
        for name,rgb in (("wetseam",(.58,.61,.62)),("roof_channel",(.47,.455,.44)),
                         ("roof_lap",(.605,.573,.542)),("frosted",(.68,.72,.72))):
            material(self.rig,name,rgb)

    def room_bays(self,start,end,count):
        return [(start+(end-start)*i/count,start+(end-start)*(i+1)/count)
                for i in range(count)]

    def building_face(self,level,n,z,cap):
        stem=f"{self.tag}-{level}"
        head=min(z+2.432,cap-.15)
        end=self.l
        outer=self.d
        south=[]
        north=[(.813,2.912,z+1.02,head,3)]
        for seq,windows in ((self.south,south),(self.north,north)):
            for j,(a,b) in enumerate(seq,1):
                center=(a+b)*.5
                span=.84 if j%3 else .91
                windows.append((center-span,center+span,z+.875+.03*(j%2),head,3))
            windows.extend(((end-4.57,end-3.28,z+1.44,head-.021,2),
                            (end-2.33,end-1.20,z+1.44,head-.021,2)))
        self.window_band(stem+"-south-wall","x",0,end,0,1,z,cap,south,brick=n==0,controls=n in (0,3))
        self.window_band(stem+"-north-wall","x",0,end,outer,-1,z,cap,north,brick=n==0,controls=n==3)
        doorway=(self.cy-1.013,self.cy+1.013,z,z+2.287)
        east=[(1.93,3.57,z+1.54,head-.04,2),(8.15,9.93,z+1.52,head-.04,2)]
        if n:
            east.append((self.cy-.665,self.cy+.665,z+.973,head,2))
        self.window_band(stem+"-east-wall","y",.319,outer-.319,end,-1,z,cap,east,
                         () if n else (doorway,),brick=True,controls=n==0)
        west=[(1.39,3.283,z+.911,head,3),(5.04,6.68,z+1.07,head,3),(8.41,10.11,z+1.17,head,2)]
        self.window_band(stem+"-west-wall","y",.319,outer-.319,0,1,z,cap,west,brick=True)
        when=Geometry()
        for _,axis,a,b,c,inward in [(0,"x",.02,end-.02,0,1),(0,"x",.02,end-.02,outer,-1)]:
            near,far=sorted((c-.045*inward,c+.009*inward))
            when.between(a,b,near,far,z-.13,z+.024,axis)
        self.rig.add(stem+"-struck-masonry-belt",when,"cornice","structure")
        if n==0:
            plaque=Geometry()
            plaque.box(end+.012,end+.039,self.cy+1.135,self.cy+1.388,z+1.57,z+1.782)
            self.rig.add("D116-east-number-plate",plaque,"signage","darker")
            tile=readable_sign("116",(end+.048,self.cy+1.261,z+1.682),self.rig,self.rig.active_floor,
                               side="east",size=.113,material="pilaster")
            tile["source_ids_json"]='["D116-MAP","D116-DESIGN"]'
            tile["evidence_state"]="inferred"

    def lodgings(self,level,n,z,cap):
        for group,location,direction,threshold in (("S",self.south,-1,self.cs),("N",self.north,1,self.cn)):
            for j,(a,b) in enumerate(location,1):
                key=f"{self.tag}-{level}-{group}{j:02}"
                frame=RoomFrame(a,b,threshold,direction,z)
                depth=threshold-.318 if direction<0 else self.d-.318-threshold
                position=frame.width*.512
                x=frame.xyz((position,0,0))[0]
                wall(self.rig,key+"-front-wall","x",a,b,threshold,direction,z,cap,
                     doors=((x-.455,x+.455,z,z+2.23),),depth=.14)
                v0,v1=sorted(frame.xyz((0,y,0))[1] for y in (.14,depth))
                if a>.34:
                    wall(self.rig,key+"-party-wall","y",v0,v1,a,1,z,cap,depth=.12)
                management=group=="S" and j==len(location) and n==0
                if management:
                    ids=support_room(self.rig,frame,key,depth,True)
                    self.room(key,level,"reception","宿管及等候",ids)
                    self.path(key+"-enter",level,[(x,self.cy,z),frame.xyz((position,.88,0))],.16)
                else:
                    ids=dorm_fittings(self.rig,frame,key,1,depth,cap-z,None)
                    self.room(key,level,"dormitory","单人宿舍",ids,["D116-FIT"],
                              design_beds=1,bathroom_id=f"{self.tag}-{level}-bath",
                              room_frame={"location":[a,b,threshold,direction],
                                          "canonical_depth_m":depth,"door_lateral_m":position})
                    self.path(key+"-enter",level,[(x,self.cy,z),frame.xyz((position,1.02,0)),
                                                  frame.xyz((position,depth-1.11,0))],.18)
                if level=="L3" and j==4:
                    self.render_rooms["single" if direction<0 else "north"]=key

    def wet_wing(self,level,z,cap,basins,toilets,showers,heater,screen):
        key=f"{self.tag}-{level}-bath"
        for use,side,threshold in (("shower",-1,self.cs),("toilet",1,self.cn)):
            a,b=self.bath_start,self.l-.319
            frame=RoomFrame(a,b,threshold,side,z)
            width=frame.width
            dist=threshold-.32 if side<0 else self.d-.32-threshold
            first,second=width*.274,width*.721
            central=width*.54
            x=frame.xyz((central,0,0))[0]
            source=["D116-FIT","D116-DESIGN"]
            wall(self.rig,key+"-"+use+"-front","x",a,b,threshold,side,z,cap,
                 doors=((x-.525,x+.525,z,z+2.23),),depth=.145,source=source)
            y0,y1=sorted(frame.xyz((0,t,0))[1] for t in (.145,dist))
            wall(self.rig,key+"-"+use+"-party-wall","y",y0,y1,a,1,z,cap,depth=.123)
            pt,t1=2.65,2.79
            wy=frame.xyz((0,pt,0))[1]
            opening=tuple(sorted([(frame.xyz((u-.438,0,0))[0],frame.xyz((u+.438,0,0))[0])
                                  for u in (first,second)],key=lambda p:p[1]))
            apertures=tuple((min(x,y),max(x,y),z,z+2.07) for x,y in opening)
            wall(self.rig,key+"-"+use+"-stall-wall","x",a+.138,b,wy,side,z,cap,
                 doors=apertures,depth=.102,source=source)
            local_screen=Geometry()
            local_screen.box(width*.493,width*.512,t1,dist-.012,0,2.18)
            screen.add_mirrored(local_screen,frame.xyz)
            for v in (1.21,1.91):
                geo=Geometry()
                basin_fixture(geo,.48,v,-1,include_mirror=False)
                base=.131 if side>0 else .019
                geo.chamfer_box(base,base+.032,v-.22,v+.22,1.101,1.687,.012)
                for k in (-.177,.177):
                    geo.box(base-.030,base+.012,v+k-.019,v+k+.019,1.127,1.169)
                geo.tube((base-.023,v,.49),(.405,v,.49),.021,9)
                basins.add_mirrored(geo,frame.xyz)
            for i,u in enumerate((first,second),1):
                fixture=Geometry()
                if use=="shower":
                    pipe=u-.44
                    shower_fixture(fixture,pipe,dist-.305)
                    for h in (.923,2.084):
                        fixture.tube((pipe,dist-.305,h),(pipe,dist+.019,h),.017,9)
                        fixture.box(pipe-.045,pipe+.045,dist-.010,dist+.024,h-.043,h+.043)
                    showers.add_mirrored(fixture,frame.xyz)
                else:
                    toilet_fixture(fixture,u,dist-.45,1)
                    toilets.add_mirrored(fixture,frame.xyz)
                self.path(f"{key}-{use}-{i}",level,[(x,self.cy,z),
                         frame.xyz((central,1.366,0)),frame.xyz((u,1.87,0)),
                         frame.xyz((u,3.15,0))],.15)
            tank=Geometry()
            tank.chamfer_box(width-.85,width-.34,dist-.34,dist-.041,1.85,2.36,.059)
            for dx in (width-.74,width-.47):
                tank.tube((dx,dist-.09,.328),(dx,dist-.09,1.87),.017,9)
                tank.tube((dx,dist-.09,.329),(dx,dist+.02,.329),.017,8)
            tank.box(width-.804,width-.686,dist-.054,dist+.019,2.016,2.11)
            heater.add_mirrored(tank,frame.xyz)
        ids=[]
        for suffix,geom,role,mat in [
            ("wash-basins",basins,"equipment","ceramic"),("toilets",toilets,"equipment","ceramic"),
            ("showers",showers,"equipment","metal"),("water-heater",heater,"equipment","structure"),
            ("bath-partitions",screen,"partition","wetseam")]:
            item=self.rig.create(key+"-"+suffix,geom,role,mat,room=key,fixture=suffix,
                                 walk="obstacle",src=["D116-FIT","D116-DESIGN"])
            ids.append(item["component_id"])
        self.room(key,level,"public_bath","共用盥洗、厕位和淋浴",ids,["D116-FIT"])

    def east_front(self):
        gate=self.gate
        e=self.surface["entry"]
        z=self.base
        center=gate.lateral
        hw=self.options["entry_half_width_m"]
        landing,pilasters,rail,hood,tread_nose=(Geometry() for _ in range(5))
        y=e["wall_to_top_platform_end_m"]
        landing.box(center-hw,center+hw,-.004,y,z-.276,z)
        stations=[]
        for i in range(e["steps"]):
            q=y+i*e["stair_tread_m"]
            h=z-(i+1)*e["step_rise_m"]
            landing.box(center-hw,center+hw,q,q+e["stair_tread_m"],z-.51,h)
            tread_nose.box(center-hw+.035,center+hw-.035,q+e["stair_tread_m"]-.026,
                           q+e["stair_tread_m"],h-.028,h+.001)
            stations.append((*gate.station(q+e["stair_tread_m"]/2),h))
        for x in (center-hw+.065,center+hw-.065):
            rear15=z+.94
            toe=z+.94-e["steps"]*e["step_rise_m"]
            end=e["stair_end_m"]-.045
            rail.tube((x,.28,rear15),(x,y,rear15),.025,10)
            rail.tube((x,y,rear15),(x,end,toe),.025,10)
            for v in (.31,.58,.86,1.15,1.43,end):
                value=z-e["step_rise_m"]*sum(v>y+j*e["stair_tread_m"] for j in range(e["steps"]))
                rail.tube((x,v,value),(x,v,value+.94),.014,8)
            cap_x=x-.13 if x<center else x+.13
            pilasters.box(cap_x-.069,cap_x+.069,.10,.227,z,z+2.533)
            pilasters.tube((cap_x,.187,z+2.285),(cap_x,1.37,z+2.61),.028,9)
        hood.box(center-1.23,center+1.23,-.054,1.498,z+2.533,z+2.682)
        hood.box(center-1.26,center+1.26,1.463,1.52,z+2.514,z+2.701)
        def transform(p):
            return (*gate.uv(p[0],p[1]),p[2])
        for name,geo,role,mat,walk in [
            ("east-step-and-landing",landing,"stair","paving","support"),
            ("east-entry-rails",rail,"handrail","metal","obstacle"),
            ("east-canopy-brackets",pilasters,"equipment_bracket","metal","obstacle"),
            ("east-rain-cover",hood,"canopy","structure",None),("east-noses",tread_nose,"tread_nosing","metal",None)]:
            self.rig.add(self.tag+"-"+name,set_width(geo,transform),role,mat,walk=walk,layer=self.rig.site,
                         src=["D116-DESIGN"])
        seq=[tuple(row) for row in e["approach_local"]]
        seq.extend(reversed(stations))
        seq.extend([(*gate.station(.68),z),(*gate.station(-.22),z),(self.l-.76,self.cy,z)])
        self.path("east-walk-and-two-treads","L1",seq,.245)

    def roof(self):
        z=self.top
        eave=self.options["roof_eave_m"]
        zridge=z+self.options["roof_rise_m"]
        x0,x1=-eave,self.l+eave
        y0,y1=-eave,self.d+eave
        center=(y0+y1)/2
        rise=(y1-y0)/2
        a,b,c,d=(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)
        west,east=(x0+rise,center,zridge),(x1-rise,center,zridge)
        vertices=[a,b,c,d,west,east]
        faces=[(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4)]
        solid=Geometry()
        top=[*faces]
        top.extend(tuple(i+6 for i in reversed(f)) for f in faces)
        for j in range(4):
            i=(j+1)%4
            top.append((j,j+6,i+6,i))
        solid.push(vertices+[(x,y,h-.183) for x,y,h in vertices],top)
        deck=slab_mesh(self.rectangles,[],z-.234,z-.137)
        skin,seams,hip,leaders=(Geometry() for _ in range(4))
        all_faces=((a,b,west,east),(b,c,east,east),(c,d,east,west),(d,a,west,west))
        for left,right,start,end in all_faces:
            tiles(skin,seams,left,right,start,end)
        nose=[(-.042,-.037),(-.042,.010),(-.029,.025),(.041,.025),
              (.069,.004),(.069,-.055),(-.029,-.055)]
        fascia=[(-.019,-.176),(-.019,-.110),(-.008,-.088),(.100,-.088),
                (.112,-.101),(.112,-.185),(.084,-.201),(.008,-.201)]
        soffit=[(.021,-.196),(.021,-.161),(eave+.036,-.161),
                (eave+.036,-.222),(.060,-.222)]
        rim,lower,return_plate=(perimeter_section(x0,x1,y0,y1,z,profile)
                               for profile in (nose,fascia,soffit))
        self.details["eave_section_readback"]={
            "source_ids":["D116-EAVES-2021-2024","D116-DESIGN"],
            "state":"photo_estimated",
            "eave_plane_z_m":z,
            "direction_convention":"正数为从檐口坐标线向内的横向距离",
            "local_section_inward_dz_m":{"upper_lip":nose,"lower_edge":fascia,"soffit_return":soffit}
        }
        for p,q in ((a,west),(d,west),(b,east),(c,east),(west,east)):
            ridge_tiles(hip,p,q)
        for x in (.42,self.l-.42):
            for y in (.02,self.d-.02):
                height=z-.143
                leaders.tube((x,y,self.base+.15),(x,y,height),.058,13)
                leaders.tube((x,y,height),(x,y-.19 if y<1 else y+.19,z+.026),.055,13)
                for h in (self.base+.28,self.base+3.11,self.base+6.25,self.base+9.21):
                    leaders.tube((x-.071,y,h),(x+.071,y,h),.019,8)
        for suffix,geo,role,mat,source in [
            ("hip-shell",solid,"roof","tile","D116-ROOF"),("eave-support-and-attic-ceiling",deck,"structure","structure","D116-DESIGN"),
            ("tile-field",skin,"roof_tile","roof_lap","D116-ROOF"),("sloped-tile-channels",seams,"roof_tile","roof_channel","D116-ROOF"),
            ("ridge-and-four-hips",hip,"roof_ridge","tile","D116-ROOF"),
            ("eave-nose",rim,"cornice","pilaster","D116-EAVES-2021-2024"),
            ("eave-lower-edge",lower,"cornice","roof_lap","D116-EAVES-2021-2024"),
            ("eave-soffit-plate",return_plate,"cornice","structure","D116-EAVES-2021-2024"),
            ("downpipes",leaders,"equipment","metal","D116-DESIGN")]:
            obj,points=self.rig.add("D116-"+suffix,geo,role,mat,layer=self.rig.roof,
                                    src=[source,"D116-DESIGN"],
                                    state="photo_estimated" if source=="D116-EAVES-2021-2024" else "inferred")
            if suffix in ("eave-nose","eave-lower-edge","eave-soffit-plate"):
                self.rig.add_checks(obj,points,(0,5,10))
        self.roof_top=zridge+.102

    def run(self):
        actual_site(self)
        self.east_front()
        for n,z in enumerate(self.floors):
            level=f"L{n+1}"
            self.collection(level)
            cap=self.cap(n)
            self.store_slab(level,n,z,(self.stair,))
            self.building_face(level,n,z,cap)
            self.stair_room(level,n,self.stair,z,cap,self.d-.32)
            self.lodgings(level,n,z,cap)
            self.wet_wing(level,z,cap,*[Geometry() for _ in range(5)])
            self.corridor(level,z,cap)
        suite=Counter(str(r["design_beds"]) for r in self.rooms if r["use"]=="dormitory")
        self.details={"dorm_capacity_basis":{"design_room_counts":dict(suite),"state":"inferred"},
                      "hip_roof_basis":{"source":["D116-ROOF","D116-SAT-427146","D116-SAT-427147"],
                                        "rise_m":self.options["roof_rise_m"],"eave_m":self.options["roof_eave_m"]}}
        self.roof()
        self.save()


def perimeter_section(x0,x1,y0,y1,z,profile):
    """Form one closed perimeter band with physical mitres at the four corners."""
    vertices=[]
    faces=[]
    for inward,dz in profile:
        vertices.extend(((x0+inward,y0+inward,z+dz),(x1-inward,y0+inward,z+dz),
                         (x1-inward,y1-inward,z+dz),(x0+inward,y1-inward,z+dz)))
    for segment in range(len(profile)):
        a,b=segment*4,((segment+1)%len(profile))*4
        for j in range(4):
            n=(j+1)%4
            faces.append((a+j,a+n,b+n,b+j))
    geo=Geometry()
    geo.push(vertices,faces)
    return geo


def interp(a,b,t):
    return tuple((1-t)*p+t*q for p,q in zip(a,b))


def tiles(skin,seams,left,right,rleft,rright):
    # Each surface strip has real thickness and preserves the trapezium or hip triangle.
    strips=ceil((Vector(left)-Vector(rleft)).length/.31)
    columns=ceil((Vector(right)-Vector(left)).length/.231)
    for n in range(strips):
        u0=(n+.045)/strips
        u1=(n+.984)/strips
        a,b=interp(left,rleft,u0),interp(right,rright,u0)
        c,d=interp(left,rleft,u1),interp(right,rright,u1)
        if (Vector(d)-Vector(c)).length<.04:
            break
        for j in range(columns):
            f0=(j+.035)/columns
            f1=(j+.966)/columns
            p=(interp(a,b,f0),interp(a,b,f1),interp(c,d,f1),interp(c,d,f0))
            upper=[(x,y,z+(.038 if i<2 else .021)) for i,(x,y,z) in enumerate(p)]
            lower=[(x,y,h-.019) for x,y,h in upper]
            rounded_mesh(skin,None,upper,lower)
            if j%2==0 and n<strips-1:
                a0=interp(p[0],p[1],.85)
                a1=interp(p[3],p[2],.85)
                seams.tube((*a0[:2],a0[2]+.038),(*a1[:2],a1[2]+.035),.013,5)


def ridge_tiles(geometry,p,q):
    length=(Vector(q)-Vector(p)).length
    count=ceil(length/.35)
    for i in range(count):
        a=interp(p,q,i/count)
        b=interp(p,q,(i+1)/count)
        a=(*a[:2],a[2]+.041)
        b=(*b[:2],b[2]+.041)
        geometry.tube(a,b,.058,9,.054)

