"""Frozen-ground joins and three switchback stair cores for Building 161."""
from __future__ import annotations

from dataclasses import dataclass
import gzip
import json
import math

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from geom161 import Form, rail, write
from rooms161 import wall, framed_opening


def smooth(t):
    s=min(1.,max(0.,t))
    return s*s*(3-2*s)


def linspace(a,b,count):
    return [a+(b-a)*i/count for i in range(count+1)]


def surface_bvh(form):
    return BVHTree.FromPolygons([Vector(v) for v in form.vertices],form.faces)


def elevation(tree,u,v):
    hit=tree.ray_cast(Vector((u,v,90.)),Vector((0,0,-1)),110.)[0]
    return None if hit is None else float(hit.z)


def grated_drain(form,u0,u1,v,z):
    form.box(u0,u1,v-.087,v-.071,z-.044,z,"frame")
    form.box(u0,u1,v+.071,v+.087,z-.044,z,"frame")
    for i in range(math.ceil((u1-u0)/.09)):
        x=u0+.09*i
        form.box(x+.014,min(x+.039,u1),v-.071,v+.071,z-.035,z,"metal")


def foundation(m,length,width,z):
    plan=m.design["entry"]
    xc=plan["glazed_door_center_x"]
    ar0,ar1=plan["porch_span_x"]
    ar_v=-plan["canopy_projection_m"]
    xmin,xmax=-3.4,length+3.4
    vn=23.0

    with gzip.open(m.root/"terrain_input.json.gz","rt",encoding="utf-8") as stream:
        tin=json.load(stream)
    frozen_form=Form()
    frozen_form.geometry([m.local @ Vector(p) for p in tin["vertices"]],tin["faces"],"ground")
    base=surface_bvh(frozen_form)

    def raw(u,v):
        return elevation(base,u,v)

    def vs(u):
        porch_zone=smooth((u-ar0+2.15)/1.55)*smooth((ar1+2.15-u)/1.55)
        ramp_zone=smooth((u-xc+10.2)/3.25)*smooth((xc+10.2-u)/3.25)
        return -2.65-1.76*porch_zone-4.79*ramp_zone

    def grade(u,v,boundary=False):
        alt=raw(u,v)
        if alt is None:
            return None
        start=vs(u)
        edge_weight=(smooth((u-xmin)/2.85)*smooth((xmax-u)/2.85)*
                     smooth((v-start)/2.15)*smooth((vn-v)/2.15))
        if -.02<v<width+.15:
            floor_boundary=z-.43
        elif v>=width+.15:
            floor_boundary=z-.29+(v-width-.15)*.08
        else:
            floor_boundary=z-.30+(-v)*.015
        cut_z=min(alt,floor_boundary)
        result=alt + edge_weight*(cut_z-alt)
        span_weight=smooth((u-(xc-4.9))/1.35)*smooth(((xc+4.9)-u)/1.35)
        if span_weight and v<=ar_v:
            at_start=raw(u,-9.2)
            if at_start is not None:
                along=min(1.,max(0.,(v+9.2)/(ar_v+9.2)))
                target=at_start+(z-at_start)*along
                result=(1-span_weight)*result+span_weight*target
        if boundary:
            return alt
        return result

    xs=sorted(set(linspace(xmin,xmax,218)+[xc-8.,xc-4.9,xc-3.55,xc,xc+3.55,xc+4.9,xc+8.,0.,length]))
    ny=56
    coords=[]
    for xi,u in enumerate(xs):
        for j,v in enumerate(linspace(vs(u),vn,ny)):
            at_edge=(xi in {0,len(xs)-1} or j in {0,ny})
            y=grade(u,v,at_edge)
            if y is None:
                raise ValueError(f"Frozen clip has no site support at {u:.3f},{v:.3f}")
            coords.append((u,v,y))
    terrain=Form()
    terrain.vertices=coords
    cut,fill=0.,0.
    max_exc,max_fill=0.,0.
    for row in range(len(xs)-1):
        for col in range(ny):
            a=row*(ny+1)+col
            b=(row+1)*(ny+1)+col
            for face in ((a,b,b+1),(a,b+1,a+1)):
                terrain.faces.append(face)
                A,B,C=(coords[i] for i in face)
                u,v=[(A[i]+B[i]+C[i])/3 for i in (0,1)]
                is_paving=abs(u-xc)<4.89 and ar_v-.05>v and v> -9.19
                terrain.materials.append("paving" if is_paving else "soil")
                du=(B[0]-A[0],B[1]-A[1])
                dv=(C[0]-A[0],C[1]-A[1])
                area=.5*abs(du[0]*dv[1]-du[1]*dv[0])
                errors=[p[2]-raw(p[0],p[1]) for p in (A,B,C)]
                dif=sum(errors)/3
                cut+=area*max(0.,-dif)
                fill+=area*max(0.,dif)
                max_exc=max(max_exc,-min(errors))
                max_fill=max(max_fill,max(errors))
    m.add("161-SITE-TRANSITION","site",terrain,group="Grade and approaches",walk="support",
          sources=("V01/校园显示地形","S161-fit"),feature="terrain_transition")
    ground=surface_bvh(terrain)

    # The context strips start on the same sampled rim, so there are no overlapping top faces.
    context=Form()
    def band(xcuts,lim1,lim2):
        zs={}
        for i,u in enumerate(xcuts):
            for j,v in enumerate(linspace(lim1(u),lim2(u),25)):
                el=raw(u,v)
                if el is not None:
                    zs[i,j]=(u,v,el)
        for i in range(len(xcuts)-1):
            for j in range(25):
                inds=((i,j),(i+1,j),(i+1,j+1),(i,j+1))
                for ids in (inds[:3],(inds[0],inds[2],inds[3])):
                    if all(k in zs for k in ids):
                        context.geometry([zs[k] for k in ids],[(0,1,2)],"ground")
    band(xs,lambda u:-43,vs)
    band(xs,lambda u:vn,lambda u:75)
    band(linspace(-28,xmin,55),lambda u:-43,lambda u:75)
    band(linspace(xmax,length+31,55),lambda u:-43,lambda u:75)
    m.add("161-CONTEXT-FROZEN-OUTSIDE","reference",context,render_context=True)

    foot=Form()
    footage=[]
    def stem(add_range,span,side,top=z-.238,mat="masonry"):
        for u0,u1 in zip(add_range,add_range[1:]):
            vv0,vv1=span
            if side=="N":
                a,b=(u0,vv1),(u1,vv1)
                verts=((u0,vv0),(u1,vv0),(u1,vv1),(u0,vv1))
            elif side=="S":
                a,b=(u0,vv0),(u1,vv0)
                verts=((u0,vv0),(u1,vv0),(u1,vv1),(u0,vv1))
            else:
                a,b=(vv1,u0),(vv1,u1)
                verts=((vv0,u0),(vv1,u0),(vv1,u1),(vv0,u1))
            bases=[min(z-.38,elevation(ground,*p) or raw(*p))-.09 for p in verts]
            foot.geometry([(*p,g) for p,g in zip(verts,bases)]+[(*p,top) for p in verts],
                          [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
            mid=tuple((x+y)*.5 for x,y in zip(a,b))
            footage.append({"point_uv":mid,"display_z":elevation(ground,*mid),"stem_base_picked":min(bases)})
    stem(linspace(0,length,46),(0.,.44),"S")
    stem(linspace(0,length,46),(width-.5,width),"N")
    stem(linspace(.45,width-.62,15),(0.,.47),"W")
    stem(linspace(.45,width-.62,15),(length-.47,length),"E")
    # A continuous pier-and-plinth support under both ends of the raised south porch.
    stem(linspace(ar0,xc-4.80,14),(ar_v,ar_v+.31),"S",top=z-.235)
    stem(linspace(xc+4.80,ar1,14),(ar_v,ar_v+.31),"S",top=z-.235)
    stem(linspace(ar_v+.31,-.010,9),(ar0-.018,ar0+.22),"W",top=z-.235)
    stem(linspace(ar_v+.31,-.010,9),(ar1-.22,ar1+.018),"E",top=z-.235)
    for x in (ar0+.58,ar0+5.12,ar0+9.58,ar1-9.02,ar1-4.50,ar1-.612):
        graph_z=elevation(ground,x,ar_v+.49) or raw(x,ar_v+.49)
        foot.box(x-.32,x+.32,ar_v+.12,ar_v+.86,min(z-.37,graph_z)-.11,z-.235,"masonry")
    for u in m.design["arcade"]["column_centres_x"]:
        g=elevation(ground,u,18.68)
        foot.box(max(.01,u-.38),min(length-.01,u+.38),18.09,19.14,
                 min(z-.38,g)-.13,z-.238,"masonry")
    m.add("161-SITE-STRUCTURAL-PLINTH","foundation",foot,group="Grade and approaches",walk="obstacle",
          sources=("V01/校园显示地形","S161-fit"),feature="foundation_contact")

    apron=Form()
    apron.box(ar0,ar1,ar_v,0,z-.23,z,"paving")
    for i in range(5):
        d=.51*i
        yy=ar_v+.17+d
        apron.box(xc-3.53,xc+3.53,yy,yy+.014,z-.002,z,"trim")
    m.add("161-SOUTH-PORCH-APRON","site",apron,group="Grade and approaches",walk="support",
          sources=("S161-plan","S161-fit"),feature="entry_approach")

    drain=Form()
    for a,b in ((1,ar0-.2),(ar1+.2,length-1.)):
        for x in linspace(a,b,70):
            lane=-.60
            sea=elevation(ground,x,lane)
            if sea is not None:
                grated_drain(drain,x,x+.38,lane,sea+.012)
    m.add("161-SOUTH-LINEAR-DRAINS","equipment",drain,group="Grade and approaches",
          feature="site_drain")

    ramp=[]
    for y in (-9.11,-8.25,-7.4,-6.55,-5.65,-4.8,ar_v-.085):
        cast=elevation(ground,xc,y)
        if cast is None:
            raise ValueError(f"No approach at {y}")
        ramp.append((xc,y,cast))
    ramp.extend([(xc,ar_v+.12,z),(xc,-2.45,z),(xc,-.20,z),(xc,1.30,z)])
    m.meta["site_access"]={"from_campus_route":list(m.xyz(ramp[0])),"ramp_run_m":abs(ar_v+9.11),
                           "north_courtyard_preserved_past_v":vn,"ground_cross_section":"site_readback_profiles.json"}
    m.contact("main_south_approach",ramp[2],"161-SITE-TRANSITION")
    m.contact("main_south_threshold",(xc,ar_v+.4,z),"161-SOUTH-PORCH-APRON")
    for name,u,v in (("southwest",.9,-.31),("south_long",27.,-.28),("southeast",length-.6,-.34),
                     ("east",length+.25,8.1),("northeast",length-.85,width+.28),
                     ("north_courtyard",47.,22.99),("northwest",1.03,width+.29),("west",-.24,10.1)):
        m.contact(name,(u,v,elevation(ground,u,v)),"161-SITE-TRANSITION")

    # Short northern stairs continue the arcade to the lower, independently retained shared yard.
    north=Form()
    nx=64.40
    north_values=[22.30,21.55,20.85,20.19,19.15]
    z_out=elevation(ground,nx,22.63)
    north_way=[(nx,22.79,elevation(ground,nx,22.79)),(nx,22.55,elevation(ground,nx,22.55))]
    for i,(y1,y0) in enumerate(zip(north_values,north_values[1:])):
        zz=z_out+(z-z_out)*(i+1)/(len(north_values)-1)
        north.box(nx-1.17,nx+1.17,y0,y1,min(z_out,elevation(ground,nx,(y1+y0)/2))-.09,zz,"stair")
        north_way.append((nx,(y1+y0)/2,zz))
    m.add("161-NORTH-COURTYARD-STEPS","stair",north,level="SITE",group="Grade and approaches",
          walk="support",sources=("S161-plan","S161-fit"),feature="arcade_steps")
    sides=Form()
    for dx in (-1.02,1.02):
        rail(sides,[(nx+dx,north_way[2][1],north_way[2][2]),
                    (nx+dx,19.42,z)],z,bar_spacing=.43,leg_height=.99)
    m.add("161-NORTH-COURTYARD-GUARDS","railing",sides,group="Grade and approaches",
          walk="obstacle",feature="arcade_guard")

    profiles={}
    for tag,cross in (("west",4.),("entry",xc),("east",111.)):
        items=[]
        for v in (-9.2,-6,-4,-2.6,-.25,0,1.,8.5,15.55,19.15,19.6,20.5,22.95,23.0):
            base_z=raw(cross,v)
            new_z=elevation(ground,cross,v)
            items.append({"v_m":v,"frozen_z_m":base_z,"display_ground_z_m":new_z,
                          "world_xy_m":list(m.xyz((cross,v,0.))[:2])})
        profiles[tag]=items
    rim_checks=[]
    for index,u in enumerate(xs):
        for v in (vs(u),vn):
            rim_checks.append({"u":u,"v":v,"expected_z":raw(u,v)})
    write(m.root/"site_readback_profiles.json",
          {"purpose":"Display transition, metric consistency and volume estimates",
           "cut_grid_m3":cut,"fill_grid_m3":fill,"max_cut_m":max_exc,"max_fill_m":max_fill,
           "patch_boundary":{"u_limits":[xmin,xmax],"north_limit":vn,"south_variable_v":True},
           "profiles":profiles,"rim_samples":rim_checks[::10],
           "engineered_foundation_samples_not_grade_fill":footage[::5]})
    return ramp,north_way


@dataclass(frozen=True)
class Core:
    key:str
    x0:float
    x1:float
    y0:float
    y1:float
    side:str

    @property
    def run0(self):
        return self.x0+1.93

    @property
    def run1(self):
        return self.run0+3.12

    @property
    def turn(self):
        return self.run1+.61

    @property
    def stair_void(self):
        return self.run0,self.run1+1.21,self.y0+.17,self.y1-.18

    @property
    def door(self):
        return self.x0+.82, self.y0 if self.side=="N" else self.y1

    @property
    def lanes(self):
        return self.y0+1.162,self.y1-1.162

    def shaft_walls(self,m,level,z,top):
        rid=f"{level}-{self.key}"
        m.room(rid,level,f"{self.key} staircase","stairwell",[self.x0,self.x1,self.y0,self.y1])
        p,vy=self.door
        span=1.20
        doorlo,doorhi=p-span/2,p+span/2
        out_v=self.y1 if self.side=="N" else self.y0
        wall(m,rid+"-HALL",(self.x0,self.x1),(vy-.115,vy+.115),z,top,
             [(doorlo,doorhi,z,z+2.19)],level=level,group="Stair cores",feature="stair_core_walls")
        framed_opening(m,rid+"-FRAME",(doorlo,doorhi),(vy-.07,vy+.07),z,z+2.19,level,
                       pane=False,feature="stair_access_doors")
        f=Form()
        hinge=doorlo+.04
        sg=1 if self.side=="N" else -1
        v0,v1=sorted((vy+sg*.15,vy+sg*1.13))
        f.box(hinge-.054,hinge-.009,v0,v1,z+.012,z+2.14,"equipment")
        f.box(hinge-.065,hinge+.01,v0+.09,v0+.131,z+1.039,z+1.08,"frame")
        m.add(rid+"-OPEN-FIRE-LEAF","door",f,level=level,group="Stair cores",walk="obstacle",
              feature="stair_access_doors")
        wall(m,rid+"-OUTER",(self.x0,self.x1),(out_v-.10,out_v+.10),z,top,
             level=level,group="Stair cores",feature="stair_core_walls")
        for side,x in (("WEST",self.x0),("EAST",self.x1)):
            wall(m,rid+"-"+side,(self.y0+.1,self.y1-.1),(x-.105,x+.105),z,top,
                 axis="YZ",level=level,group="Stair cores",feature="stair_core_walls")
        m.aperture(rid+"-DOOR",rid+"-HALL",(p,vy-.24,z),(p,vy+.24,z),z+.63,z+1.63)

    def run(self,m,level,z,next_z,next_level):
        rise=next_z-z
        n=12 if rise>4 else 10
        h=rise/(2*n)
        tread=(self.run1-self.run0)/n
        y_a,y_b=self.lanes
        half=z+rise/2
        for tag,y,travel,base in (("LOWER",y_a,1,z),("UPPER",y_b,-1,half)):
            start=self.run0 if travel==1 else self.run1
            poly=[(start,base-.09)]
            for i in range(n):
                v0=start+i*travel*tread
                v1=v0+travel*tread
                t=base+h*(i+1)
                poly.extend(((v0,t),(v1,t)))
            poly.extend(((start+travel*n*tread,base+n*h-.29),
                         (start+travel*.17,base-.25)))
            f=Form()
            f.prism(poly,y-.665,y+.665,"stair",axis="Y")
            for i in range(n):
                x0=start+i*travel*tread
                x1=x0+travel*.038
                f.box(min(x0,x1),max(x0,x1),y-.65,y+.65,base+h*(i+1)-.022,base+h*(i+1),"trim")
            m.add(f"{level}-{self.key}-{tag}","stair",f,level=level,group="Stair cores",walk="support",
                  feature="full_depth_treads")
        landing=Form()
        landing.box(self.run1,self.run1+1.25,self.y0+.13,self.y1-.13,half-.205,half,"stair")
        m.add(f"{level}-{self.key}-HALF-LANDING","floor",landing,level=level,
              group="Stair cores",walk="support",feature="half_landing")

        guards=Form()
        for y,direction,base in ((y_a,1,z),(y_b,-1,half)):
            start=self.run0 if direction==1 else self.run1
            end=start+direction*n*tread
            for dy in (-.61,.61):
                gy=y+dy
                guards.beam((start,gy,base+h+.91),(end,gy,base+n*h+.91),.052,.045,"frame")
                guards.beam((start,gy,base+h+.53),(end,gy,base+n*h+.53),.031,.032,"metal")
                for j in range(0,n,2):
                    xx=start+(j+.56)*direction*tread
                    zz=base+(j+1)*h
                    guards.beam((xx,gy,zz),(xx,gy,zz+.882),.037,.037,"frame")
                    guards.box(xx-.052,xx+.052,gy-.043,gy+.043,zz,zz+.012,"metal")
        rail(guards,[(self.run1+1.17,y_a-.54,half),(self.run1+1.17,y_b+.54,half)],half,
             bar_spacing=.19,leg_height=1.00)
        m.add(f"{level}-{self.key}-RAILS","railing",guards,level=level,group="Stair cores",walk="obstacle",
              feature="stair_handrails")
        xdoor,vd=self.door
        sg=1 if self.side=="N" else -1
        low=[(self.run0+(i+.53)*tread,y_a,z+(i+1)*h) for i in range(n)]
        high=[(self.run1-(i+.53)*tread,y_b,half+(i+1)*h) for i in range(n)]
        before=[(xdoor,vd-sg*.52,z),(xdoor,vd,z),
                (xdoor,y_a,z),(self.run0-.53,y_a,z)]
        turn=[(self.turn,y_a,half),(self.turn,y_b,half)]
        finish=[(self.run0-.52,y_b,next_z),(xdoor,y_b,next_z)]
        if next_level!="RF":
            finish.extend([(xdoor,vd,next_z),(xdoor,vd-sg*.53,next_z)])
        return before+low+turn+high+finish


