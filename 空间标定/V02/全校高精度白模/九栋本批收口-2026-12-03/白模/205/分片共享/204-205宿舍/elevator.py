"""The independently registered 204/205 elevator wells and landings. Based on the batch 11 lift builder."""

def rectangle(a,b,c,d):
    return [(a,b),(c,b),(c,d),(a,d)]
from white_mesh import Geometry, frame_opening


class Lift:
    def __init__(self,building,settings):
        self.yard=building
        self.spec=settings
        self.left,_,self.right,self.end = (*settings["addition_plan_uv"][0], *settings["addition_plan_uv"][2])
        self.old = settings["middle_north_wall_m"]
        self.div = self.end - settings["elevator_shaft_depth_m"]
        self.mid=(self.right+self.left)/2.
        self.verified=settings.get("verified_elevator_layout")
        self.begin=settings["addition_plan_uv"][0][1]
        self.clear_half=self.verified["clear_link_width_m"]/2 if self.verified else .865
        self.landings=[]

    def shell_portal(self,z):
        return self.mid-self.clear_half,self.mid+self.clear_half,z,z+2.326

    def add_floor(self,n):
        yard=self.yard
        b=yard.b
        level=f"L{n+1}"
        z=yard.floors[n]
        top=yard.floors[n+1] if n+1<len(yard.floors) else yard.top
        l,r,x,a,d=self.left,self.right,self.mid,self.div,self.end
        state="documented" if n==0 else "inferred"
        tags=[self.yard.b.tag+"-PLAN",self.yard.b.tag+"-DESIGN"]
        if self.verified:
            tags.append("D205-VERIFIED-2025")
        gallery,safety,shaft,door,threshold,controls=(Geometry() for _ in range(6))
        if self.verified:
            throat=self.clear_half+.083
            gallery.box(x-throat,x+throat,self.old-.012,self.begin,z-.228,z)
            gallery.box(l,r,self.begin,a+.009,z-.228,z)
        else:
            gallery.box(l,r,self.old,a+.009,z-.228,z)
        gallery_name=level+"-lift-gallery-slab"
        b.create(gallery_name,gallery,"floor","floor",walk="both",src=tags)
        if self.verified:
            # The guards sit outside the documented clear span. On the east their
            # throat section terminates at the attached windowed cheek.
            sides=((x-self.clear_half-.027,a-.017),(x+self.clear_half+.027,self.begin+.029))
        else:
            edges=(r-.090,) if n==0 and b.tag=="D204" else (l+.090,r-.090)
            sides=tuple((u,a-.017) for u in edges)
        for u,tail in sides:
            begin=self.old+.045
            safety.tube((u,begin,z+1.084),(u,tail,z+1.084),.027)
            safety.tube((u,begin,z+.14),(u,tail,z+.14),.014)
            count=max(2, round((tail-begin)/.19)+1)
            if not self.verified:
                count=16
            for i in range(count):
                y=self.old+.078+(tail-self.old-.153)*i/(count-1)
                safety.tube((u,y,z),(u,y,z+1.072),.013)
            for y in (self.old+.11,tail-.117):
                safety.chamfer_box(u-.048,u+.048,y-.055,y+.055,z-.02,z+1.111,.013)
        rail_name=level+"-lift-gallery-guards"
        b.create(rail_name,safety,"railing","metal",walk="obstacle",src=tags)
        if b.tag=="D205":
            self.windowed_link(b,level,z,top,r,a)
        # The attachment has true vertical shaft walls and its own south landing panels.
        slab_bottom=z-.225 if n==0 else z
        shaft.box(l,l+.221,a,d,slab_bottom,top)
        shaft.box(r-.210,r,a,d,slab_bottom,top)
        shaft.box(l+.220,r-.208,d-.218,d,slab_bottom,top)
        aperture=(x-.628,x+.628,z,z+2.263)
        b.wall_bands(shaft,l+.219,r-.208,a,a+.224,slab_bottom,top,[aperture])
        shaft_name=level+"-lift-shaft-enclosure"
        b.create(shaft_name,shaft,"wall","plaster",state=state,walk="obstacle",src=tags)
        door_room=level+"-lift-hall"
        door_name=level+"-lift-landing-door-and-frame"
        open_now=level==self.spec["staging_cabin_floor"]
        frame_opening(door,aperture,a+.043,.142,open_floor=True,width=.056)
        if open_now:
            door.box(x-.808,x-.565,a+.128,a+.161,z+.015,z+2.204)
            door.box(x+.565,x+.808,a+.128,a+.161,z+.015,z+2.204)
        else:
            for u0,u1 in ((x-.561,x-.007),(x+.007,x+.561)):
                door.box(u0,u1,a+.126,a+.171,z+.011,z+2.202)
                door.box(u0+.021,u1-.021,a+.116,a+.126,z+.079,z+2.157)
            door.box(x-.014,x+.014,a+.152,a+.172,z+.014,z+2.200)
        door_obj=b.create(door_name,door,"door","metal",walk="obstacle",room=door_room,
                            fixture="elevator_landing_door",src=tags)
        door_obj["mode"]="open_at_parked_car" if open_now else "closed_with_no_car"
        threshold_name=level+"-lift-door-sill"
        threshold.chamfer_box(x-.565,x+.565,a-.025,a+.251,z-.052,z,.006)
        b.create(threshold_name,threshold,"floor","floor",walk="both",src=tags)
        key=level+"-lift-call-panel"
        controls.chamfer_box(x+.786,x+.947,a-.037,a+.009,z+.955,z+1.352,.012)
        for h in (1.043,1.143):
            controls.tube((x+.865,a-.040,z+h),(x+.865,a-.057,z+h),.027,18)
        controls.chamfer_box(x+.808,x+.924,a-.044,a-.038,z+1.217,z+1.311,.006)
        controls.box(x-.13,x+.13,a-.021,a+.009,z+2.359,z+2.439)
        b.create(key,controls,"equipment","window",walk="obstacle",room=door_room,fixture="elevator_controls",src=tags)
        yard.room(door_room,level,"elevator_landing","加建电梯连廊及候梯区",[door_name,key])
        start=(x,yard.cy,z)
        end=(x,a-.331,z)
        route=level+"-lift-hall-access"
        yard.path(route,level,[start,(x,self.old-.375,z),(x,self.old-.091,z),
                              (x,self.old+.295,z),(x,a-.820,z),end],.226)
        record={"level":level,"gallery_slab":gallery_name,"walkway_guard":rail_name,
                "shaft_segment":shaft_name,"landing_door":door_name,"threshold":threshold_name,
                "call_station":key,"hall_access_route_id":route,"room_id":door_room,
                "door_pose":door_obj["mode"],"landing_xyz_m":list(yard.f.xyz(end)),
                "door_front_xyz_local_m":[x,a+.121,z],"geometry_z_state":"inferred"}
        if open_now:
            record.update(self.car(level,z,end))
        self.landings.append(record)

    def windowed_link(self,b,level,z,top,x,end):
        """Glazed east side of the link, visible beside the blind shaft cheek."""
        from white_mesh import glazing
        face,frames,panes,sills=(Geometry() for _ in range(4))
        start=self.begin if self.verified else self.old+.441
        thickness=(self.right-self.left)/2-self.clear_half if self.verified else .151
        win=[(start+.28,start+1.24,z+1.02,z+2.302),
             (start+1.41,start+2.79,z+1.02,z+2.302)]
        top=top-.221
        b.wall_bands(face,start,end+.015,x-thickness,x,z-.009,top,win,"y")
        for op in win:
            a,d,low,_=op
            glazing(frames,panes,op,x-.061,.098,"y",panes=2,transom=False)
            sills.between(a-.037,d+.037,x-.11,x+.085,low-.062,low+.011,"y")
        sources=["D205-AERIAL-2024","D205-PLAN","D205-DESIGN"]
        if self.verified:
            sources.append("D205-VERIFIED-2025")
        for g,k,role,m,walk in ((face,"cheek","wall","plaster","obstacle"),(frames,"frames","window","window","obstacle"),
                                (panes,"glazing","window","pane","obstacle"),(sills,"sills","trim","pilaster",None)):
            b.create(f"{level}-lift-east-link-{k}",g,role,m,state="photo_estimated",walk=walk,
                     src=sources)

    def car(self,level,z,end):
        b=self.yard.b
        path=self.yard.path
        x,a=self.mid,self.div
        platform,enclosure,handle=Geometry(),Geometry(),Geometry()
        body=level+"-parked-elevator-cabin-shell"
        floor=level+"-parked-elevator-cabin-floor"
        car_room=level+"-parked-elevator-cabin"
        frame=level+"-parked-elevator-cabin-controls"
        tags=[self.yard.b.tag+"-PLAN",self.yard.b.tag+"-DESIGN"]
        platform.chamfer_box(x-.855,x+.855,a+.209,a+2.155,z-.143,z,.026)
        for xx in (x-.845,x+.803):
            enclosure.box(xx,xx+.044,a+.248,a+2.153,z,z+2.311)
        enclosure.box(x-.801,x+.804,a+2.108,a+2.155,z,z+2.311)
        enclosure.box(x-.847,x+.846,a+.244,a+2.154,z+2.311,z+2.357)
        for xx in (x-.804,x+.801):
            handle.tube((xx,a+.591,z+.905),(xx,a+1.776,z+.905),.022)
        handle.chamfer_box(x+.782,x+.804,a+.428,a+.708,z+.874,z+1.485,.008)
        for y in (a+.515,a+.609):
            for h in (.954,1.060,1.169,1.279,1.391):
                handle.tube((x+.783,y,z+h),(x+.770,y,z+h),.017,12)
        handle.chamfer_box(x-.352,x+.352,a+1.018,a+1.139,z+2.277,z+2.311,.015)
        b.create(floor,platform,"floor","floor",walk="both",src=tags)
        b.create(body,enclosure,"equipment","interior",walk="obstacle",room=car_room,fixture="single_static_elevator_car",src=tags)
        b.create(frame,handle,"equipment","metal",walk="obstacle",room=car_room,fixture="cabin_controls_and_handhold",src=tags)
        self.yard.room(car_room,level,"elevator_car","首层静置轿厢",[body,frame])
        route=level+"-open-door-to-car"
        path(route,level,[end,(x,a-.073,z),(x,a+.069,z),(x,a+.245,z),(x,a+.462,z),(x,a+1.180,z)],.207)
        return {"parked_car_shell":body,"parked_car_floor":floor,"parked_car_route_id":route,"parked_car_controls":frame}

    def add_top(self):
        b=self.yard.b
        z=self.yard.top
        low=z+.15
        high=z+1.225
        l,r,a,d=self.left,self.right,self.div,self.end
        g,roof=Geometry(),Geometry()
        if self.verified:
            neck=self.clear_half+.155
            g.box(self.mid-neck,self.mid+neck,self.old,self.begin,z-.210,z+.075)
            g.chamfer_box(l-.070,r+.071,self.begin,a-.013,z-.210,z+.075,.025)
        else:
            g.chamfer_box(l-.070,r+.071,self.old,a-.013,z-.210,z+.075,.025)
        for u in (l+.084,r-.080):
            g.tube((u,self.old+.036,z-.395),(u,a-.027,z-.395),.041,10)
            for y in (self.old+.134,a-.130):
                g.tube((u,y,z-.403),(u,y,z-.205),.038)
        b.create("lift-gallery-top-rain-cover",g,"roof","pilaster",src=[self.yard.b.tag+"-PLAN",self.yard.b.tag+"-DESIGN"])
        roof.box(l,l+.221,a,d,z,high-.168)
        roof.box(r-.210,r,a,d,z,high-.168)
        roof.box(l+.219,r-.209,d-.218,d,z,high-.168)
        roof.box(l+.219,r-.209,a,a+.221,z,high-.168)
        roof.chamfer_box(l-.095,r+.095,a-.091,d+.089,high-.180,high,.033)
        vents=Geometry()
        for i in range(6):
            f=low+.055+i*.083
            vents.chamfer_box(self.mid-.427,self.mid+.427,d,d+.028,f,f+.035,.005)
        b.create("lift-capping-overrun",roof,"roof","plaster",src=[self.yard.b.tag+"-PLAN",self.yard.b.tag+"-DESIGN"])
        b.create("lift-shaft-top-vents",vents,"equipment","metal",src=[self.yard.b.tag+"-DESIGN"])
        rails=Geometry()
        for u in (l+.258,r-.248):
            rails.box(u-.032,u+.032,a+1.131,a+1.215,self.yard.base-.231,high-.172)
        for u in (self.mid-.115,self.mid+.115):
            rails.tube((u,a+1.518,self.yard.base+2.339),(u,a+1.518,high-.172),.013,10)
        b.create("lift-shaft-guide-rails-and-suspension",rails,"equipment","metal",src=[self.yard.b.tag+"-DESIGN"])
        self.yard.max_top=max(self.yard.max_top,high)

    def geo(self,points):
        return {"type":"Polygon","coordinates":[[self.yard.f.xy(*p) for p in points]]}

    def manifest(self):
        l,r,s,a,d=self.left,self.right,self.old,self.div,self.end
        f=self.yard.f
        return {
            "primary_display_outline":self.geo(self.spec["shell_outline_uv"]),
            "elevator_attachment":{
                "source_record_ids":[self.yard.b.tag+"-PLAN",self.yard.b.tag+"-SEALED",self.yard.b.tag+"-FIT"] +
                    (["D205-VERIFIED-2025"] if self.verified else []),
                "placement_state":"documented",
                "height_state":"inferred",
                "documented_gfa_m2":self.spec["elevator_documented_gfa_m2"],
                "verified_2025_layout":self.verified,
                "documented_addition_and_primary_floor_count":6,
                "local_uv_bounds_m":[l,s,r,d],
                "gallery_local_uv_bounds_m":[l,s,r,a],
                "shaft_local_uv_bounds_m":[l,a,r,d],
                "gallery_world_projection":self.geo(rectangle(l,r,s,a)),
                "shaft_world_projection":self.geo(rectangle(l,r,a,d)),
                "lowest_and_highest_display_z_m":[self.yard.base,self.yard.top+1.225],
                "static_open_cabin_on_level":self.spec["staging_cabin_floor"],
                "landings":self.landings,
            },
        }

