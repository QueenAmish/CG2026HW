"""Local grade representation and actual supported entrance steps."""
import gzip
import json
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from geom import Assembly,contains,rectangle,triangulate


def distance(ring,x,y):
    p=Vector((x,y))
    out=[]
    for a,b in zip(ring,ring[1:]+ring[:1]):
        a,b=Vector(a),Vector(b)
        u=b-a
        q=min(1.,max(0.,(p-a).dot(u)/u.length_squared))
        out.append((p-a-q*u).length)
    return min(out)


class Site:
    def __init__(self,P,profile,reference):
        with gzip.open(reference,"rt",encoding="utf8") as q:
            raw=json.load(q)
        self.P,self.spec=P,profile
        self.points=[(*P.frame.local(x,y),z) for x,y,z in raw["vertices"]]
        self.faces=raw["faces"]
        self.native=BVHTree.FromPolygons([Vector(q) for q in self.points],self.faces,all_triangles=True)
        cx,cy=profile.entry
        self.w=2.66 if profile.number=="168" else 2.80
        self.landing=1.31
        self.run=3.81 if profile.number=="168" else 4.0
        self.toe=cy-self.run
        self.native_toe=self.ray(self.native,cx,self.toe)
        self.toe_z=min(profile.floor-.24,self.native_toe)
        # A straight forecourt surface leads into the first riser. Its side slopes
        # blend through points on the same constrained TIN as the frozen context.
        self.outer=self.toe-2.10
        self.apron=rectangle(cx-self.w-.27,self.outer,cx+self.w+.27,self.toe)
        self.terrain_change=None

    @staticmethod
    def ray(tree,x,y):
        hit=tree.ray_cast(Vector((x,y,65)),(0,0,-1),94)[0]
        return float(hit.z) if hit is not None else None

    def surface(self,x,y):
        return self.ray(self.active,x,y)

    def apron_z(self,y):
        x,_=self.spec.entry
        h=self.ray(self.native,x,self.outer)
        t=max(0.,min(1.,(y-self.outer)/(self.toe-self.outer)))
        return h+(self.toe_z-h)*t

    def override(self,rings,x,y,old):
        px,py=self.spec.entry
        u=abs(x-px)
        w=self.w
        if self.outer-.92<=y<=py+.01 and u<=w+1.16:
            blend_x=min(1.,max(0.,(w+1.16-u)/.89))
            blend_y=min(1.,max(0.,(y-self.outer+.92)/.92))
            if y<=self.toe:
                cand=self.apron_z(y)
            else:
                cand=self.toe_z-.070*min(1.,(y-self.toe)/.55)
            return old+(cand-old)*blend_x*blend_y
        if any(contains(r,(x,y)) and distance(r,x,y)>.012 for r in rings):
            return min(old,self.spec.floor-.246)
        return old

    def terrain(self,g,context):
        P=self.P
        rings=[P.frame.ring]
        old=list(self.points)
        segments=sorted({tuple(sorted((a,b))) for f in self.faces for a,b in zip(f,f[1:]+f[:1])})
        xx,yy=zip(*[p[:2] for p in old])
        mx,my=min(xx),min(yy)
        Mx,My=max(xx),max(yy)
        nominal=(max(mx+3,-12),max(my+4,-16),min(Mx-4,max(x for x,y in rings[0])+12),
                 min(My-3,max(y for x,y in rings[0])+11))
        x0,y0,x1,y1=nominal
        patch=rectangle(x0,y0,x1,y1)
        px,py=self.spec.entry
        aux=[]
        for x in (px-self.w-1.16,px-self.w-.27,px-self.w*.45,px,px+self.w*.45,px+self.w+.27,px+self.w+1.16):
            for y in (self.outer-.92,self.outer,self.toe,self.toe+.48,py):
                aux.append((x,y))
        for x in range(math.ceil(x0),math.floor(x1)+1,2):
            for y in range(math.ceil(y0),math.floor(y1)+1,2):
                aux.append((x,y))
        verts,faces=triangulate([patch,*rings,self.apron],[q[:2] for q in old]+aux,segments)
        interiors,exts=[],[]
        inner_outline=[]
        deltas=[]
        frozen=[]
        vertices_z={(round(x,3),round(y,3)):z for x,y,z in self.points}
        for x,y in verts:
            z=self.ray(self.native,x,y)
            if z is None:
                z=vertices_z.get((round(x,3),round(y,3)))
            frozen.append(z)
            if z is None:
                interiors.append((x,y,0))
                exts.append((x,y,0))
                deltas.append(0.)
                continue
            h=z if distance(patch,x,y)<.0004 else self.override(rings,x,y,z)
            interiors.append((x,y,h))
            exts.append((x,y,z))
            deltas.append(h-z)
        t_in,t_out=[],[]
        cut=fill=0.
        for f in faces:
            if any(frozen[i] is None for i in f):
                continue
            a,b,c=(verts[i] for i in f)
            at=((a[0]+b[0]+c[0])/3,(a[1]+b[1]+c[1])/3)
            if contains(patch,at):
                if not contains(self.apron,at):
                    t_in.append(f)
                m=abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))*.5
                volume=m*sum(deltas[i] for i in f)/3
                cut+=max(0.,-volume)
                fill+=max(0.,volume)
            else:
                t_out.append(f)
        data=Assembly()
        data.mesh(interiors,t_in,"land")
        surf=P.emit("view_grade_local_closed_transition",g,data,"site",walk="support",
                    source=(self.spec.source+"-DESIGN","V01/校园显示地形"))
        visual=Assembly()
        if t_out:
            visual.mesh(exts,t_out,"land")
            P.emit("frozen_terrain_context",context,visual,"reference",diagnostic=True)
        pavers=Assembly()
        upper=[(x,y,self.apron_z(y)) for x,y in self.apron]
        lower=[(x,y,h-.14) for x,y,h in upper]
        pavers.loft([lower,upper],"precast")
        P.emit("entrance_stone_forecourt_plane",g,pavers,"site",walk="support",anchor=True,
               source=self.spec.source+"-DESIGN")
        v=len(interiors)
        self.active=BVHTree.FromPolygons([Vector(a) for a in [*interiors,*upper]],
                 [*t_in,(v,v+1,v+2),(v,v+2,v+3)],all_triangles=True)
        self.terrain_change={"input_surface":"V01/校园显示地形","patch_local_boundary":patch,
                             "approx_cut_m3":cut,"approx_fill_m3":fill,
                             "max_cut_m":max(-i for i in deltas),"max_fill_m":max(deltas),
                             "toe_nominal_z_m":self.toe_z,"apron_projection":self.apron,
                             "profiles":[{"offset_x_m":x-px,"stations":[
                                 {"y":round(y,4),"old_z_m":self.ray(self.native,x,y),"surface_z_m":self.surface(x,y)}
                                 for y in (self.outer-1.6,self.outer,self.toe,self.toe+.4,py)]}
                                 for x in (px-self.w*.70,px,px+self.w*.70)]}

    def direct_entry(self,g):
        P,s=self.P,self.spec
        cx,cy=s.entry
        start_x,start_y=s.site_approach
        grade=self.surface(cx,self.toe)
        n=max(2,math.ceil((s.floor-grade)/.164))
        rise=(s.floor-grade)/n
        run=(self.run-self.landing)/n
        steps,edges,rails=Assembly(),Assembly(),Assembly()
        route=[]
        for i in range(21):
            t=i/20
            x=start_x*(1-t)+cx*t
            y=start_y*(1-t)+self.toe*t
            route.append((x,y,self.surface(x,y)))
        for i in range(n):
            y0=self.toe+i*run
            z=grade+(i+1)*rise
            steps.box((cx-self.w,y0,grade-.43,cx+self.w,y0+run,z),"granite")
            for j in range(2):
                edges.box((cx-self.w+.025,y0+.044+j*.031,z-.013,cx+self.w-.025,y0+.055+j*.031,z+.001),"gray")
            route.append((cx,y0+run*.51,z))
        steps.box((cx-self.w,cy-self.landing,grade-.43,cx+self.w,cy+.355,s.floor),"precast")
        route.extend(((cx,cy-self.landing/2,s.floor),(cx,cy+.75,s.floor)))
        for x in (cx-self.w+.24,cx+self.w-.24):
            u=self.toe+.17
            v=cy-self.landing+.30
            rails.pipe(((x,u,grade+.91),(x,v,s.floor+.97)),.031,"aluminum",12)
            for t in (0,.28,.60,1.):
                y=u*(1-t)+v*t
                rr=math.floor((y-self.toe)/run)
                z=grade+min(n,rr+1)*rise
                rails.shoe(x,y,z,.082,.102)
                rails.pipe(((x,y,z+.010),(x,y,grade+.91+(s.floor+.06-grade)*t)),.018,"metal",8)
        P.emit("street_stair_risers_and_front_stone_platform",g,steps,"stair",walk="support",
               source=s.source+"-DESIGN",anchor=True)
        P.emit("front_stair_anti_slip_insets",g,edges,"step_nosing",source=s.source+"-DESIGN")
        P.emit("entrance_treads_bolted_handrails",g,rails,"railing",walk="obstacle",source=s.source+"-DESIGN")
        self.terrain_change.update({"riser_count":n,"riser_m":rise,"tread_run_m":run})
        return route

    def footing(self,g):
        P,s=self.P,self.spec
        a=Assembly()
        ring=P.frame.ring
        for p,q in zip(ring,ring[1:]+ring[:1]):
            h=min(self.ray(self.native,*p),self.ray(self.native,*q),s.floor-.25)-.45
            start,end=Vector(p),Vector(q)
            n=Vector((-(q[1]-p[1]),q[0]-p[0])).normalized()*.14
            p,q=start+n,end+n
            a.beam((*p,(s.floor-.235+h)/2),(*q,(s.floor-.235+h)/2),.32,s.floor-.235-h,"granite")
        P.emit("perimeter_foundation_at_native_grade",g,a,"foundation",source=s.source+"-DESIGN")

