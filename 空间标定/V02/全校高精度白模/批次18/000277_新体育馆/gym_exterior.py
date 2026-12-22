"""Gym 369 perimeter apertures, doubled metal roof and topographic interfaces."""
from __future__ import annotations

import bisect
import math

from mathutils.bvhtree import BVHTree

from gym_mesh import FACADE,SRC_FROZEN,Solid,Terrain,facade_place,line_at,panel,read,rect_points,ring_slab

def mix(a,b,t):
    return a+(b-a)*t

def ease(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)

def ramp_surface(g, a,b, extent, z0,z1, cross_axis, mat=0):
    if cross_axis=="x":
        x0,x1=extent
        xy=[(x0,a,z0),(x1,a,z0),(x1,b,z1),(x0,b,z1)]
    else:
        y0,y1=extent
        xy=[(a,y0,z0),(b,y0,z1),(b,y1,z1),(a,y1,z0)]
    g.append(xy+[(x,y,z-.35) for x,y,z in xy],
             [(0,1,2,3),(7,6,5,4),(4,5,1,0),(5,6,2,1),(6,7,3,2),(7,4,0,3)],mat)

def handrail(g, points, height=.94, stride=1.1, pilaster=.036, crossbars=True):
    for p,q in zip(points,points[1:]):
        n=max(1,math.ceil(math.dist(p,q)/stride))
        for j in range(n+1):
            x,y,z=line_at(p,q,j/n)
            g.bar((x,y,z),(x,y,z+height),pilaster,7)
            if crossbars:
                g.box(x-.071,y-.071,z+.012,x+.071,y+.071,z+.043)
        for h in ([height,.65,.37] if crossbars else [height]):
            g.bar((p[0],p[1],p[2]+h),(q[0],q[1],q[2]+h),.034 if h==height else .018,8)

def staircase(g, x0,x1, y0,y1, start,end, steps, base=None,reverse=False, mat=0):
    """Draw rectilinear solid steps and return each tread-centre elevation."""
    points=[]
    for i in range(steps):
        a=mix(y0,y1,i/steps)
        b=mix(y0,y1,(i+1)/steps)
        z=mix(start,end,(i+1)/steps)
        bottom=min(start-.27,z-.35) if base is None else base
        if reverse:
            g.box(min(a,b),x0,bottom,max(a,b),x1,z,mat)
            points.append(((a+b)/2,(x0+x1)/2,z))
        else:
            g.box(x0,min(a,b),bottom,x1,max(a,b),z,mat)
            points.append(((x0+x1)/2,(a+b)/2,z))
    return points

class SharedPlaza:
    """Join the 369 grade patch to the actual 359 surface in V01 coordinates."""
    def __init__(self, model):
        self.m=model
        ctl=read(model.folder/"359场地边线.json")
        self.edge=ctl
        self.north=ctl["north_edge_world_y"]
        self.east=ctl["east_edge_world_x"]
        self.north_rows=ctl["north_x_to_z"]
        self.east_rows=ctl["east_y_to_z"]
        self.north_keys=[row[0] for row in self.north_rows]
        self.east_keys=[row[0] for row in self.east_rows]
        self.west=self.north_keys[0]

    def boundary_height(self,k,side):
        rows,keys=(self.north_rows,self.north_keys) if side=="north" else (self.east_rows,self.east_keys)
        i=max(0,min(len(keys)-2,bisect.bisect_right(keys,k)-1))
        a,b=rows[i],rows[i+1]
        return mix(a[1],b[1],max(0.,min(1.,(k-a[0])/(b[0]-a[0]))))

    def blend(self,u,v,z):
        x,y,_=self.m.w((u,v,z))
        if self.west<=x<=self.east and self.north-.0001<=y<self.north+5.4:
            return mix(self.boundary_height(x,"north"),z,ease((y-self.north)/5.4))
        if y<=self.north and self.east-.0001<=x<self.east+4.5:
            return mix(self.boundary_height(y,"east"),z,ease((x-self.east)/4.5))
        return z

    def world_polys(self,points):
        """Include every 359 boundary vertex in the north and east meeting edges."""
        world=[self.m.w(p) for p in points]
        def clip(poly,i,level,sign):
            out=[]
            for a,b in zip(poly,poly[1:]+poly[:1]):
                da,db=(a[i]-level)*sign,(b[i]-level)*sign
                if da>=-1.e-8:
                    out.append(a)
                if (da>=-1.e-8)!=(db>=-1.e-8):
                    p=list(line_at(a,b,da/(da-db)))
                    p[i]=level
                    out.append(tuple(p))
            return out
        top=clip(world,1,self.north,1)
        below=clip(world,1,self.north,-1)
        rp=clip(below,0,self.east,1)
        for poly in (top,rp):
            if len(poly)<3:
                continue
            rim=[]
            for a,b in zip(poly,poly[1:]+poly[:1]):
                x,y,z=a
                if abs(y-self.north)<.00005 and self.west-.00005<=x<=self.east+.00005:
                    z=self.boundary_height(x,"north")
                elif abs(x-self.east)<.00005 and y<=self.north+.00005:
                    z=self.boundary_height(y,"east")
                rim.append((x,y,z))
                if abs(y-self.north)<.00005 and abs(b[1]-self.north)<.00005:
                    lo,hi=sorted((x,b[0]))
                    p=bisect.bisect_right(self.north_keys,lo+.00005)
                    q=bisect.bisect_left(self.north_keys,hi-.00005)
                    points=[(key,self.north,self.boundary_height(key,"north")) for key in self.north_keys[p:q]]
                    rim.extend(points if b[0]>=x else reversed(points))
                elif abs(x-self.east)<.00005 and abs(b[0]-self.east)<.00005:
                    lo,hi=sorted((y,b[1]))
                    p=bisect.bisect_right(self.east_keys,lo+.00005)
                    q=bisect.bisect_left(self.east_keys,hi-.00005)
                    points=[(self.east,key,self.boundary_height(key,"east")) for key in self.east_keys[p:q]]
                    rim.extend(points if b[1]>=y else reversed(points))
            cleaned=[]
            for p in rim:
                if not cleaned or math.dist(p,cleaned[-1])>1.e-5:
                    cleaned.append(p)
            if len(cleaned)>2 and math.dist(cleaned[0],cleaned[-1])<=1.e-5:
                cleaned.pop()
            if len(cleaned)>2:
                yield cleaned



def attach_site(m):
    terr=Terrain(m)
    seam=SharedPlaza(m)
    xmin,xmax,ymin,ymax=-56.0,57.0,-70.0,58.0
    gx=sorted({xmin,xmax, -52,-49,-47.8,-44.8,-40,-35,-17.4,-14.2,-13,0,13,14.2,17.4,35,40,44.8,49,52.6,53,56,
               *[float(x) for x in range(-56,57,2)]})
    gy=sorted({ymin,ymax,-65,-63,-59.6,-59.4,-53.4,-51.85,-47.3,-43.75,-35,-3,-2.1,-1.75,-1.65,0,1.65,1.75,2.1,3,35,43.75,47.3,49,52,55,
               *[float(y) for y in range(-70,59,2)]})
    floor=m.z["l1"]
    def grade(x,y):
        frozen=terr.frozen(x,y)
        inside=abs(x)<45.4 and -47.45<y<47.45
        if inside:
            return min(frozen,floor-.41)
        layer=frozen
        south=ease((-y-45)/6.5)*ease((y+70)/7.5)*ease((53-abs(x))/17)
        south_med=9.35+0.011*(-59.40-y)-.022*max(0,abs(x)-16)
        layer=mix(layer,south_med,south*.92)
        if y<=-59.4 and abs(x)<=14.5:
            layer=mix(layer,9.35,(1-ease((-59.4-y)/5.8))*.98)
        if x>=44.8:
            weight=ease((57-x)/8.3)*ease((8.1-abs(y))/5.1)
            target=floor if x<=47.9 else mix(floor,terr.frozen(56.,y),ease((x-47.9)/8.1))
            layer=mix(layer,target,weight)
        if x<=-44.8:
            weight=ease((56+x)/8.0)*ease((8.1-abs(y))/5.1)
            target=floor if x>=-45.8 else mix(terr.frozen(-53.5,y),floor,ease((x+53.5)/7.7))
            layer=mix(layer,target,weight)
        if y>=47.30:
            weight=ease((58-y)/8.5)*ease((11-abs(x))/5)
            target=floor if y<48.20 else mix(floor,terr.frozen(x,57.4),ease((y-48.2)/9.2))
            layer=mix(layer,target,weight)
        return layer

    grades={(u,v):seam.blend(u,v,grade(u,v)) for u in gx for v in gy}
    g=Solid()
    cut=fill=0.
    deltas=[]
    for a,b in zip(gx,gx[1:]):
        for c,d in zip(gy,gy[1:]):
            x,y=(a+b)/2,(c+d)/2
            in_plinth=-44.8<x<44.8 and -47.3<y<47.3
            at_east_ramp=44.8<x<52.6 and abs(y)<1.65
            at_west_treads=-47.8<x<-44.8 and abs(y)<1.75
            if in_plinth or at_east_ramp or at_west_treads:
                continue
            nodes=[(a,c),(b,c),(b,d),(a,d)]
            pts=[(u,v,grades[u,v]) for u,v in nodes]
            group=1 if y<-58.8 and abs(x)<49 else 2 if (x>49.2 or x<-47.7) else 0
            if y<-47.3 and y>-58.7 and abs(x)>19:
                group=3
            for tri in ([pts[0],pts[1],pts[2]],[pts[0],pts[2],pts[3]]):
                for trimmed in seam.world_polys(tri):
                    uv=[m.local(point) for point in trimmed]
                    area=abs(sum(uv[i][0]*uv[(i+1)%len(uv)][1]-uv[(i+1)%len(uv)][0]*uv[i][1] for i in range(len(uv)))*.5)
                    if area<.000001:
                        continue
                    g.append(uv,[tuple(range(len(uv)))],group)
                    diffs=[z-terr.frozen(u,v) for u,v,z in uv]
                    deltas.extend(diffs)
                    cut+=area*sum(-min(0,f) for f in diffs)/len(diffs)
                    fill+=area*sum(max(0,f) for f in diffs)/len(diffs)
    m.create("369-site-grade","369 局部场地及通路接合","site","SITE",g,
             ["site","paver","road","lawn"],"inferred",[SRC_FROZEN,"GYM369-SITE","GYM369-PANOSITE","GYM369-SONGTAOEDGE"],walk="support")
    from_model=BVHTree.FromPolygons([m.w(p) for p in g.vertices],g.faces)
    def surface(x,y):
        xw,yw,_=m.w((x,y,0))
        ray=from_model.ray_cast((xw,yw,24),(0,0,-1),40)[0]
        if ray is not None:
            return ray.z
        return seam.blend(x,y,grade(x,y))

    m.terrain=terr
    m.site_z=surface
    m.meta["site"]={"cut_approx_m3":round(cut,3),"fill_approx_m3":round(fill,3),
      "min_change_m":round(min(deltas),3),"max_change_m":round(max(deltas),3),
      "method":"Exterior cut/fill against frozen terrain; accepted 359 north/east mesh seam, other edges as frozen",
      "south_plaza_neighbor":seam.edge["other_building"],"north_edge_world_y":seam.north,"east_edge_world_x":seam.east}
    for key,x,y in [("southwest",-43,-49),("southeast",43,-49),("northwest",-43,48),("northeast",43,48),
                    ("west_shoe",-46,20),("east_shoe",46,-25),("north_shoe",7,50),("south_approach",0,-59.28)]:
        m.site_contact(key,(x,y,surface(x,y)),"display surface at building perimeter or south forecourt")
    for source,points in {
       "west":[[-53.5,0],[-51,0],[-48,0],[-45.8,0],[-44.8,0]],
       "east":[[55.5,0],[53,0],[50.5,0],[47.9,0],[44.8,0]],
       "north":[[56.9,0],[54,0],[51.5,0],[49,0],[47.3,0]],
    }.items():
        if source=="north":
            pts=[(0,y,surface(0,y)) for y,_ in points]
        else:
            pts=[(x,y,surface(x,y)) for x,y in points]
        pts[-1]=(pts[-1][0],pts[-1][1],floor)
        setattr(m,source+"_path",pts)
        if source=="west":
            approach=Solid()
            steps=staircase(approach,-1.75,1.75,-47.8,-44.8,surface(-47.8,0),floor,6,base=7.3,reverse=True)
            m.create("369-west-athlete-step","西侧运动员门短步梯","stair","SITE",approach,
                     ["plinth"],"inferred",["GYM369-WEST","GYM369-DESIGN"],walk="support")
            m.west_path=pts[:2]+[(-47.82,0,surface(-47.82,0))]+steps+[( -44.8,0,floor)]
        if source=="east":
            approach=Solid()
            ramp_surface(approach,44.8,52.6,(-1.65,1.65),floor,surface(52.6,0),"y")
            m.create("369-east-flush-ramp","东贵宾及无障碍缓接","stair","SITE",approach,
                     ["paver"],"inferred",["GYM369-DESIGN","GYM369-EAST"],walk="support")
            m.east_path=[(55.5,0,surface(55.5,0)),(53,0,surface(53,0)),
                (52.6,0,surface(52.6,0)),(50.0,0,mix(floor,surface(52.6,0),(50.-44.8)/(52.6-44.8))),
                (47.5,0,mix(floor,surface(52.6,0),(47.5-44.8)/(52.6-44.8))),(44.8,0,floor)]
    pave=Solid()
    for j in range(12):
        hy=-62.8+j*.38
        for i in range(102):
            hx=-44.6+i*.875+.44*(j%2)
            if not (-45<hx<45 and hy+.35<-58.95):
                continue
            xe,ye=hx+.855,hy+.352
            pts=[(x,y,surface(x,y)+.009) for x,y in [(hx,hy),(xe,hy),(xe,ye),(hx,ye)]]
            for clipped in seam.world_polys(pts):
                trimmed=[m.local(q) for q in clipped]
                if trimmed:
                    pave.append([(u,v,z+.002) for u,v,z in trimmed],[tuple(range(len(trimmed)))],(i+j)%2)
    m.create("369-south-square-pavers","南广场分块浅色铺装","site","SITE",pave,
             ["paver","plinth"],"photo_estimated","GYM369-PANOSITE")

def make_arch(x,w,sill,shoulder,n=16):
    xx=[x-w/2+w*j/n for j in range(n+1)]
    zz=[shoulder+w*.5*math.sqrt(max(0,1-((q-x)/(w*.5))**2)) for q in xx]
    return [(x-w/2,sill),(x+w/2,sill)]+list(reversed(list(zip(xx,zz))))

def openings_wall(lo,hi, bottom,top, openings, place, inside,outside):
    """A continuous wall at tangent segments, with real rectangular and arched openings."""
    solid=Solid()
    cursor=lo
    for rec in sorted(openings,key=lambda r:r[0]):
        x,b,h,w,arch=rec
        left,right=x-w/2,x+w/2
        if left<cursor-.005:
            raise ValueError(f"Overlapping openings {place} {left} after {cursor}")
        panel(solid,cursor,left,bottom,top,inside,outside,place)
        panel(solid,left,right,bottom,b,inside,outside,place)
        if arch:
            curve=make_arch(x,w,b,h)[2:][::-1]
            for (a,z1),(c,z2) in zip(curve,curve[1:]):
                if top>max(z1,z2):
                    solid.face_prism([(a,z1),(c,z2),(c,top),(a,top)],inside,outside,place)
        else:
            panel(solid,left,right,h,top,inside,outside,place)
        cursor=right
    panel(solid,cursor,hi,bottom,top,inside,outside,place)
    return solid

def arch_frame(g,x,b,h,w,place,mm=.095,depth=-.28,mat=0):
    points=make_arch(x,w,b,h)[2:][::-1]
    for a,q in zip(points,points[1:]):
        g.bar(place(a[0],depth,a[1]),place(q[0],depth,q[1]),mm,7,mat)
    for pos in [x-w/2,x+w/2]:
        g.bar(place(pos,depth,b),place(pos,depth,h),mm,7,mat)
    g.bar(place(x-w/2,depth,b),place(x+w/2,depth,b),mm,7,mat)

def frame_window(g,opening, place):
    x,b,h,w,arch=opening
    if arch:
        g.face_prism(make_arch(x,w-.22,b+.08,h-.03),-.345,-.314,place,1)
        arch_frame(g,x,b,h,w-.15,place)
        g.bar(place(x,-.277,b+.04),place(x,-.277,h+w*.5-.10),.035,6,0)
        for z in [b+1.14,b+2.84,b+5.61,b+7.34,h-.06]:
            if z<h:
                g.bar(place(x-w*.463,-.267,z),place(x+w*.463,-.267,z),.034,6,0)
    else:
        panel(g,x-w/2+.05,x+w/2-.05,b+.047,h-.052,-.265,-.24,place,1)
        for pos in [x-w/2+.04,x+w/2-.04]:
            g.bar(place(pos,-.21,b),place(pos,-.21,h),.042,6,0)
        for z in [b+.03,h-.04]:
            g.bar(place(x-w/2,-.212,z),place(x+w/2,-.212,z),.041,6,0)
        if h-b>1.45:
            g.bar(place(x,-.229,b),place(x,-.229,h),.030,6,0)

def jamb_trim(g,x,b,h,w,place,mat=0):
    # 22 voussoirs, alternately set 6 mm apart along the curved recess.
    r0=w*.5+.014
    r1=w*.5+.27
    for i in range(22):
        a=i*math.pi/22+.0025
        d=(i+1)*math.pi/22-.0025
        q=[(x+r*math.cos(t),h+r*math.sin(t)) for t,r in [(a,r0),(d,r0),(d,r1),(a,r1)]]
        g.face_prism(q,-.026,.108,place,mat)
    for sign in [-1,1]:
        a,c=sorted((x+sign*r0,x+sign*r1))
        panel(g,a,c,b,h,-.024,.116,place,mat)
        panel(g,a-.025,c+.025,b,b+.23,-.02,.195,place,1)
    panel(g,x-w*.53,x+w*.53,b-.087,b+.02,-.06,.148,place,1)

def deco_door(g, center,b,h,w, place, *, passed=False, trim=False):
    left,right=center-w*.5,center+w*.5
    for q in (left+.08,right-.08):
        panel(g,q-.075,q+.075,b,h+.10,-.24,.042,place,0)
    panel(g,left-.075,right+.075,h-.06,h+.095,-.24,.045,place,0)
    if trim:
        panel(g,left-.30,left-.07,b,h+.25,-.038,.348,place,1)
        panel(g,right+.07,right+.30,b,h+.25,-.038,.348,place,1)
        panel(g,left-.30,right+.30,h+.09,h+.27,-.04,.348,place,1)
    if passed:
        side=left+.25
        for y in [-.28,-.99]:
            g.bar(place(side,y,b+.07),place(side,y,h-.19),.049,7,0)
        corners=[place(side-.034,-.28,b+.12),place(side-.034,-1.03,b+.12),
                 place(side-.034,-1.03,h-.225),place(side-.034,-.28,h-.225)]
        g.append(corners,[tuple(range(4))],2)
    else:
        for x in (center,left+.17,right-.17):
            g.bar(place(x,-.23,b+.08),place(x,-.23,h-.08),.057,7,0)
        panel(g,left+.12,right-.12,b+.13,h-.15,-.29,-.262,place,2)

def band_rows(m,side,layer,half, usable, bottom, top, openings, source_ids, thickness):
    place=facade_place(side,half)
    wall=openings_wall(-usable,usable,bottom,top,openings,place,-thickness,0)
    m.create(f"369-{side}-{layer.lower()}-wall",f"{side} 墙体与内收实洞","wall",layer,wall,
             ["plinth" if layer=="PLINTH" else "wall"],"photo_estimated" if side!="N" else "inferred",
             source_ids,walk="obstacle",anchors=(1,) if side in ("S","W") and layer=="ENVELOPE" else ())
    return place

def exterior_plinth(m):
    z,z2=m.z["l1"],m.z["l2"]
    spec={
      "S": ([(-35.6,1.45),(-31.9,1.08),(-27.6,.87),(-23.42,1.30),(24.80,1.1),(28.1,.91),
             (31.55,1.26),(36.0,1.1),(41.0,1.15)],None),
      "E": ([(-37,3.7),(-29.1,2.5),(-24.04,2.15),(-16.2,3.55),(-9.7,2.45),(10.84,1.9),
             (18.4,3.65),(26.14,2.25),(31.2,2.6),(39.0,1.4)],(0,7.4)),
      "N": ([(-36.1,1.35),(-27.8,2.1),(-21.1,2.9),(-12.7,2.0),(12.8,2.0),(22.3,2.3),
             (29.5,2.58),(37.5,1.66)],(0,8.3)),
      "W": ([(-41.0,.76),(-38.10,.76),(-35.19,.76),(-32.28,.76),(-27.64,.68),(-23.8,.8),
             (10.3,.74),(13.4,.74),(16.3,.74),(22.5,2.3),(31.4,.85),(34.22,.82),(37.95,1.08),(41.2,.84)],(0,6.6)),
    }
    for side,(windows,door) in spec.items():
        lateral=side in ("E","W")
        plane=44.8 if lateral else 47.3
        usable=(47.3-.50) if lateral else 44.8
        openings=[]
        for x,w in windows:
            if side in ("E","S"):
                base,height=z+.61,z+1.89 if side=="S" else z+2.09
            else:
                base,height=z+.2,z+2.61
            openings.append((x,base,height,w,False))
        if door:
            openings.append((door[0],z,z+3.21,door[1],False))
        ids=[FACADE[side],"GYM369-DESIGN","GYM369-SITE"]
        p=band_rows(m,side,"PLINTH",plane,usable,m.z["b1"]-.32,z2-.07,openings,ids,.56)
        b=Solid()
        for entry in openings:
            if door and entry[0]==door[0]:
                continue
            frame_window(b,entry,p)
        m.create(f"369-{side}-basement-windows",f"{side} 台基低层真窗","window","PLINTH",b,["frame","glass"],
                 "inferred" if side=="N" else "photo_estimated",ids)
        c=Solid()
        panel(c,-usable,usable,z2-.31,z2-.09,-.035,.107,p)
        for t in range(-int(usable),int(usable)+1,3):
            panel(c,t,t+.036,z2-.31,z2-.055,.109,.119,p,1)
        m.create(f"369-{side}-plinth-edge",f"{side} 台基勒脚盖板分缝","trim","PLINTH",c,
                 ["trim","recess"],"photo_estimated",ids)
        if door:
            b=Solid()
            deco_door(b,0,z,z+3.21,door[1], p, passed=True)
            m.create(f"369-{side}-grade-door",f"{side} 首层入馆门扇和框","door","PLINTH",b,["metal","trim","glass"],
                     "inferred" if side=="N" else "photo_estimated",ids,walk="obstacle")

def upper_skin(m):
    z=m.z["l2"]
    arch_head=24.44
    top=26.26
    for side,name in (("S","south"),("E","east"),("N","north"),("W","west")):
        lateral=side in ("E","W")
        usable=43.75-.58 if lateral else 40.
        half=40. if lateral else 43.75
        ids=[FACADE[side],"GYM369-ROOF"]
        arcs=[(x,z+.30,arch_head,2.43,True) for x in m.d["elevations"][name]["arc_centers"]]
        if side=="S":
            doors=[(x,z,z+5.89,2.35,False) for x in (-3.12,0,3.12)]
            doors.extend((x,z,z+2.25,1.28,False) for x in (-10.65,10.65))
        elif side=="N":
            doors=[(x,z,z+2.6,2.0,False) for x in (-7.48,7.48)]
        else:
            doors=[(x,z,z+4.5,1.85,False) for x in (-4.16,-1.42,1.42,4.16)]
            doors.extend((x,z,z+2.45,1.45,False) for x in (-7.55,7.55))
        p=band_rows(m,side,"ENVELOPE",half,usable,z,top,arcs+doors,ids,.61)
        glass,brick,leaf=Solid(),Solid(),Solid()
        for opening in arcs:
            x,b,h,w,_=opening
            frame_window(glass,opening,p)
            jamb_trim(brick,x,b,h,w,p)
            for sign in [-1,1]:
                a=x+sign*(w*.5+.38)
                panel(brick,a-.085,a+.085,b,top-.045,-.012,.27,p,0)
            panel(brick,x-w*.58,x+w*.58,b-.08,b+.091,-.045,.24,p,1)
        for x,b,h,w,_ in doors:
            deco_door(leaf,x,b,h,w,p,passed=(side=="S" and abs(x)<.01) or (side!="S" and (x<0 and abs(x)<2.0 or side=="N")),
                      trim=side!="N" and abs(x)<5.0)
        m.create(f"369-{side}-arch-recesses",f"{side} 拱窗券石、内收收边与砖墩","trim","ENVELOPE",brick,
                 ["recess","trim"],"inferred" if side=="N" else "photo_estimated",ids)
        m.create(f"369-{side}-arch-glazing",f"{side} 深窗框、横窗梁及玻璃","window","ENVELOPE",glass,
                 ["frame","glass"],"inferred" if side=="N" else "photo_estimated",ids)
        m.create(f"369-{side}-gallery-doors",f"{side} 环廊入口门组","door","ENVELOPE",leaf,["frame","trim","glass"],
                 "inferred" if side=="N" else "photo_estimated",ids,walk="obstacle")
        if side=="S":
            ornament=Solid()
            panel(ornament,-12.47,12.47,top,27.95,-.35,.28,p)
            for x in (-10.15,10.15):
                panel(ornament,x-1.62,x+1.62,z+2.8,top+.12,-.13,.345,p,0)
                for j in range(-5,6):
                    rail=x+j*.262
                    panel(ornament,rail-.037,rail+.037,20.5,24.05,.348,.442,p,2)
                    panel(ornament,rail-.055,rail+.055,25.02,27.66,.352,.472,p,1)
                panel(ornament,x-1.68,x+1.68,24.69,24.91,.18,.524,p,1)
                panel(ornament,x-1.69,x+1.69,z,z+.32,.051,.351,p,1)
            for i,x in enumerate((-3.05,0,3.05)):
                panel(ornament,x-.94,x+.94,22.4,24.13,.025,.244,p,2)
                plaque=m.create(f"369-S-sign-support-{i+1}",f"南门单方匾底板 {i+1}","sign","ENVELOPE",
                               _boxed_facade(p,x-.84,x+.84,22.55,23.98,.246,.359),["recess"],"photo_estimated",ids)
                sign_mesh(m,"体育馆"[i],f"369-S-sign-glyph-{i+1}",p(x,.388,23.24),.98,0.,ids)
            m.create("369-S-center-projection","南门楼墙凸、砖肋和框格","trim","ENVELOPE",ornament,
                     ["wall","trim","recess"],"photo_estimated",ids)
        if lateral:
            em=Solid()
            for x in (-5.25,-2.4,2.4,5.25):
                panel(em,x-.22,x+.22,20.1,26.16,-.04,.26,p,0)
            for j in range(19):
                zz=21.3+j*.255
                panel(em,-4.9,4.9,zz,zz+.13,-.04,.091,p,1)
            em.ring(p(0,.26,24.5),1.34,.10,"yz",mat=0)
            em.ring(p(0,.274,24.5),min(.96,1.12),.033,"yz",mat=0)
            for t,u,v,q in [(-.63,24.03,.63,24.03),(-.49,24.48,.49,24.48),
                            (-.37,24.85,.37,24.85),(-.44,24.08,-.44,24.47),
                            (.44,24.08,.44,24.47),(0,24.48,0,25.37)]:
                em.bar(p(t,.28,u),p(v,.28,q),.051,7,0)
            zd=20.2
            em.face_prism([(-6.5,zd-.16),(6.5,zd-.16),(6.5,zd+.34),(-6.5,zd+.34)],-.04,1.48,p,0)
            awning=Solid()
            for j in range(62):
                t=-6.51+j*.21
                awning.bar(p(t,0,zd+1.03),p(t,1.5,zd+.32),.060,6,0)
            m.create(f"369-{side}-medallion-panel",f"{side} 校徽浮雕、砖格和门头","trim","ENVELOPE",em,
                     ["trim","recess"],"photo_estimated",ids)
            m.create(f"369-{side}-entry-canopy",f"{side} 凹门小雨篷坡面","roof","ENVELOPE",awning,["roof"],
                     "photo_estimated",ids)
        cler=[]
        for ii in range(-21,22):
            x=ii*1.97
            if abs(x)>(usable-.62) or abs(x)<(12.7 if side=="S" else 6.9 if lateral else 6.0):
                continue
            cler.append((x,26.54,27.65,.991,False))
        g=openings_wall(-usable,usable,top,28.04,cler,p,-.54,.02)
        m.create(f"369-{side}-upper-ribbon",f"{side} 白色窗带及连续墙线","wall","ENVELOPE",g,["trim"],
                 "inferred" if side=="N" else "photo_estimated",ids)
        t=Solid()
        for rec in cler:
            frame_window(t,rec,p)
        m.create(f"369-{side}-upper-frames",f"{side} 檐下真实高窗框","window","ENVELOPE",t,["frame","glass"],
                 "inferred" if side=="N" else "photo_estimated",ids)

def _boxed_facade(place,a,b,z0,z1,lo,hi):
    g=Solid();panel(g,a,b,z0,z1,lo,hi,place);return g

def sign_mesh(m,text,component,point,font_height,angle,ids):
    """Convert glyph outlines to an editable solid built with the facade orientation."""
    import bpy
    from pathlib import Path
    from mathutils import Matrix
    path=Path("C:/Windows/Fonts/msyh.ttc")
    font=bpy.data.fonts.get("369 Sign glyphs")
    if font is None and path.is_file():
        font=bpy.data.fonts.load(str(path));font.name="369 Sign glyphs"
    curve=bpy.data.curves.new(component,"FONT")
    curve.body=text
    if font is not None:
        curve.font=font
    curve.size=font_height
    curve.align_x="CENTER"
    curve.align_y="CENTER"
    curve.extrude=.046
    curve.bevel_depth=.004
    temp=bpy.data.objects.new(component,curve)
    m.static.objects.link(temp)
    evaluated=temp.evaluated_get(bpy.context.evaluated_depsgraph_get())
    dat=evaluated.to_mesh()
    g=Solid()
    x0,y0,z0=point
    c,s=math.cos(angle),math.sin(angle)
    vs=[(x0+v.co.x*c+v.co.z*s,y0+v.co.x*s-v.co.z*c,z0+v.co.y) for v in dat.vertices]
    g.append(vs,[tuple(f.vertices) for f in dat.polygons])
    evaluated.to_mesh_clear()
    bpy.data.objects.remove(temp,do_unlink=True)
    bpy.data.curves.remove(curve)
    if font is not None and not font.users:
        bpy.data.fonts.remove(font)
    if g.faces:
        m.create(component,text,"sign","ENVELOPE",g,["trim"],"photo_estimated",ids)

def roof_band(g, ring_a,ring_b, za,zb,thickness,mat=0):
    for i in range(len(ring_a)):
        j=(i+1)%len(ring_a)
        coords=[(*ring_a[i],za),(*ring_a[j],za),(*ring_b[j],zb),(*ring_b[i],zb)]
        g.append(coords+[(x,y,z-thickness) for x,y,z in coords],
                 [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],mat)

def roof_finish(m):
    ring0=rect_points(m.r["lower_eave"])
    ring1=rect_points(m.r["lower_inner"])
    ring2=rect_points(m.r["upper_eave"])
    ring3=rect_points(m.r["roof_shoulder"])
    half=m.r["ridge"][1][1]
    ridge0=[(0,-half),(0,-half),(0,half),(0,half)]
    z=m.z
    lower,upper=Solid(),Solid()
    roof_band(lower,ring0,ring1,z["lower_eave"],z["lower_inner"],.34)
    roof_band(upper,ring2,ring3,z["upper_eave"],z["shoulder"],.30)
    # Ridge end sheets have a triangular outer surface with a real underside.
    for i in range(4):
        j=(i+1)%4
        coords=[(*ring3[i],z["shoulder"]),(*ring3[j],z["shoulder"]),(*ridge0[j],z["ridge"])]
        if ridge0[i]!=ridge0[j]:
            coords.append((*ridge0[i],z["ridge"]))
        n=len(coords)
        faces=[tuple(range(n)),tuple(reversed(range(n,2*n)))]
        faces.extend((k,(k+1)%n,(k+1)%n+n,k+n) for k in range(n))
        upper.append(coords+[(x,y,h-.28) for x,y,h in coords],faces)
    guides=[(ring0,ring1,z["lower_eave"],z["lower_inner"]),
            (ring2,ring3,z["upper_eave"],z["shoulder"]),(ring3,ridge0,z["shoulder"],z["ridge"])]
    seams,rail,windows=Solid(),Solid(),Solid()
    for A,B,a,b in guides:
        for i in range(4):
            j=(i+1)%4
            count=math.ceil(math.dist(A[i],A[j])/.49)
            for k in range(1,count):
                aa=line_at(A[i],A[j],k/count)
                bb=line_at(B[i],B[j],k/count)
                seams.bar((*aa,a+.048),(*bb,b+.048),.021,5)
            seams.bar((*A[i],a+.045),(*B[i],b+.045),.12,7)
    for A,a in [(ring0,z["lower_eave"]),(ring2,z["upper_eave"])]:
        for i in range(4):
            j=(i+1)%4
            start,end=A[i],A[j]
            edge=math.dist(start,end)
            dx,dy=(end[0]-start[0])/edge,(end[1]-start[1])/edge
            cross=(-dy,dx)
            inset=.20
            front=-.035
            polygon=[(q[0]+k*cross[0],q[1]+k*cross[1]) for q,k in
                     [(start,front),(end,front),(end,inset),(start,inset)]]
            rail.prism(polygon,a-.57,a+.032,0)
            count=math.ceil(math.dist(A[i],A[j])/1.22)
            for k in range(1,count):
                xy=line_at(A[i],A[j],k/count)
                q=(xy[0]+front*cross[0]-.007*cross[0],xy[1]+front*cross[1]-.007*cross[1])
                rail.bar((*q,a-.56),(*q,a+.043),.017,5,1)
    seams.bar((0,-half,z["ridge"]+.043),(0,half,z["ridge"]+.043),.14,7)
    for side in ("S","E","N","W"):
        lateral=side in ("E","W")
        a=31.60 if lateral else 34.30
        halfspan=34.30 if lateral else 31.60
        p=facade_place(side,a)
        panel(windows,-halfspan,halfspan,30.61,32.73,-.21,-.16,p,1)
        for k in range(-math.floor(halfspan),math.floor(halfspan)+1):
           panel(windows,k-.046,k+.046,30.57,32.76,-.12,.022,p,0)
        panel(windows,-halfspan,halfspan,30.57,30.79,-.18,.03,p,0)
        panel(windows,-halfspan,halfspan,32.59,32.77,-.18,.03,p,0)
    m.create("369-lower-hip-roof","下层大坡金属屋面实际厚壳","roof","ROOF",lower,["roof"],"photo_estimated",
             ["GYM369-ROOF","GYM369-SECTION"],anchors=(0,))
    m.create("369-upper-hip-roof","上重檐四坡、坡折与短主脊","roof","ROOF",upper,["roof"],"photo_estimated",
             ["GYM369-ROOF","GYM369-SECTION"],anchors=(35,))
    m.create("369-roof-standing-seams","双层坡屋面立缝和折脊压梁","trim","ROOF",seams,["seam"],"photo_estimated","GYM369-ROOF")
    m.create("369-eave-aluminium-panels","上下檐口铝板端梁、分缝和角收边","trim","ROOF",rail,["trim","recess"],
             "photo_estimated",["GYM369-ROOF","GYM369-SOUTH"])
    m.create("369-roof-intertier-clerestory","双屋面间连续高侧采光窗","window","ROOF",windows,["structure","glass"],
             "photo_estimated",["GYM369-ROOF","GYM369-SECTION"])

def approach_stairs(m):
    z=m.z["l2"]
    sd=Solid()
    zmid=11.98
    sections=[(-11.55,11.55),(-17.35,-14.23),(14.23,17.35)]
    main=[]
    for x0,x1 in sections:
        low=staircase(sd,x0,x1,-58.82,-54.34,9.35,zmid,16,base=7.52)
        sd.box(x0,-54.34,7.52,x1,-52.33,zmid)
        upper=staircase(sd,x0,x1,-52.33,-47.30,zmid,z,16,base=7.52)
        if x0==-11.55:
            main=low+[(0,-53.55,zmid)]+upper
    m.create("369-S-public-stair","南广场双段主梯及两侧实踏","stair","SITE",sd,["trim"],"photo_estimated",
             ["GYM369-DESIGN","GYM369-SOUTH"],walk="support",anchors=(6,))
    m.south_path=[(0,-59.28,m.site_z(0,-59.28)),(0,-59.02,m.site_z(0,-59.02)),(0,-58.84,m.site_z(0,-58.84))]+main+[(0,-47.24,z)]
    m.site_contact("south_first_tread",main[0],"south public stair tread")
    planters=Solid()
    for a,b in [(-14.23,-11.55),(11.55,14.23)]:
        ramp_surface(planters,-58.82,-47.30,(a,b),9.64,z+.34,"x",0)
        ramp_surface(planters,-58.55,-47.57,(a+.25,b-.25),9.72,z+.36,"x",1)
        for x in (a,b):
            planters.bar((x,-58.82,9.72),(x,-47.30,z+.42),.073,6,0)
    m.create("369-S-planting-beds","南正阶带沿花池","site","SITE",planters,["plinth","soil"],
             "photo_estimated",["GYM369-SOUTH","GYM369-PANOSITE"],walk="obstacle")
    shoots=Solid()
    for s in (-1,1):
        for i in range(5):
            x=s*(11.86+i*.47)
            for j in range(32):
                y=-58.35+j*.330
                base=mix(9.72,z+.36,(y+58.55)/10.98)
                for leaf in range(5):
                    angle=leaf*1.255+(i*7+j*3)*.13
                    cx,cy=math.cos(angle),math.sin(angle)
                    w=.055
                    h=.13+.059*((i+j+leaf)%4)
                    c=(x,y,base+h*.32)
                    d=(x+.13*cx,y+.13*cy,base+h*.84)
                    tip=(x+.25*cx,y+.25*cy,base+h)
                    shoots.append([c,(d[0]-cy*w,d[1]+cx*w,d[2]),tip,(d[0]+cy*w,d[1]-cx*w,d[2])],[(0,1,2,3)])
    m.create("369-S-flower-bed-low-planting","南正阶低矮成簇植栽几何","site","SITE",shoots,["lawn"],"photo_estimated",
             "GYM369-SOUTH")
    g=Solid()
    for x in (-17.44,17.44):
        handrail(g,[(x,-58.82,9.35),(x,-54.34,zmid),(x,-52.33,zmid),(x,-47.3,z)],.91,.97)
    m.create("369-S-short-rails","南阶临空挡边及侧扶手","railing","SITE",g,["metal"],"inferred","GYM369-SOUTH",walk="obstacle")

    for side,sign,x in [("W",-1,-44.78),("E",1,44.78)]:
        stairs,met,foundation=Solid(),Solid(),Solid()
        if side=="W":
            ranges=[(24,8.1),(-24,-8.1)]
        else:
            ranges=[(-26,-9.0),(29,13.0)]
        for ii,(hi_y,lo_y) in enumerate(ranges):
            x0,x1=sorted((x,x+sign*2.7))
            y0,y1=sorted((hi_y,lo_y))
            y_mid=(hi_y+lo_y)/2
            sgn=1 if hi_y>lo_y else -1
            zstart=max(8.18,m.site_z(x+sign*2.0,lo_y))
            low=staircase(stairs,x0,x1,lo_y,y_mid,zstart,(zstart+z)/2,19,base=zstart-.35)
            high=staircase(stairs,x0,x1,y_mid,hi_y,(zstart+z)/2,z,19,base=(zstart+z)/2-.45)
            attach=sorted((hi_y,hi_y+sgn*2.2))
            stairs.box(x0,attach[0],z-.33,x1,attach[1],z)
            handrail(met,[(x+sign*2.68,lo_y,zstart),(x+sign*2.68,y_mid,(zstart+z)/2),
                         (x+sign*2.68,hi_y,z),(x+sign*2.68,hi_y+sgn*2.1,z)],.97,1.14)
            for yy in (y_mid,hi_y):
                lower=m.site_z(x+sign*1.18,yy)-.10
                upper=(zstart+z)/2-.40 if yy==y_mid else z-.33
                foundation.box(x+sign*1.18-.17,yy-.24,lower,x+sign*1.18+.17,yy+.24,upper)
        m.create(f"369-{side}-external-stairs",f"{side} 环廊外折梯与接板","stair","SITE",stairs,["plinth"],
                 "photo_estimated" if side=="W" else "inferred",[FACADE[side],"GYM369-DESIGN"],walk="support")
        m.create(f"369-{side}-external-rail",f"{side} 外折梯梯梁侧栏杆","railing","SITE",met,["metal"],
                 "photo_estimated" if side=="W" else "inferred",[FACADE[side],"GYM369-DESIGN"],walk="obstacle")
        m.create(f"369-{side}-stair-columns",f"{side} 台阶与地面支承墩","column","SITE",foundation,["plinth"],
                 "inferred",[FACADE[side],"GYM369-SITE"],walk="obstacle")

    plinth,rail=Solid(),Solid()
    ring_slab(plinth,m.r["plinth"],m.r["wall"],z-.37,z)
    m.create("369-outdoor-ring-walk","+6.000 四向完整环形平台","floor","PLINTH",plinth,["paver"],"documented",
             ["GYM369-DESIGN","GYM369-SECTION"],walk="support",anchors=(4,))
    for side,lo,hi in [
       ("S",-44.8,-17.65),("S",17.65,44.8),("N",-44.8,44.8),
       ("E",-47.27,-28.5),("E",-25,-9.2),("E",-7.4,27),("E",31.5,47.27),
       ("W",-47.27,-26.5),("W",-23.,-8),("W",-7.8,7.8),("W",8.,23),("W",26.5,47.27)]:
        p=facade_place(side,44.8 if side in ("E","W") else 47.3)
        panel(rail,lo,hi,z,z+.15,-.19,.01,p,0)
        panel(rail,lo,hi,z+.83,z+.99,-.17,.03,p,0)
        count=math.ceil((hi-lo)/.46)
        for i in range(count):
            t=mix(lo,hi,(i+.5)/count)
            panel(rail,t-.043,t+.043,z+.15,z+.83,-.19,-.014,p,0)
            if not i%12:
                panel(rail,t-.13,t+.13,z,z+1.02,-.21,.035,p,0)
    m.create("369-gallery-plinth-parapet","环平台石材角柱及竖槽实栏","railing","PLINTH",rail,["trim"],
             "photo_estimated",["GYM369-SOUTH","GYM369-WEST"],walk="obstacle")

def build_exterior(m):
    attach_site(m)
    exterior_plinth(m)
    upper_skin(m)
    roof_finish(m)
    approach_stairs(m)

