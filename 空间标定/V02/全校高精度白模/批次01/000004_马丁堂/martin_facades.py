"""Directional masonry, openings, masonry trim and truncation roof."""

import math

import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from martin_common import (DEPTH, EAVE, L1_FLOOR_DEPTH, ROOF_TOP, SOUTH_DOOR_WIDTH,
                           WALL, XE, XW, YN, YS, Z,
                           cuboid, eased_box, elliptical_arch, loft, merge_meshes, polygonal,
                           prism, rectangle_loft, relief_bricks, ring_segment, rotated,
                           sphere, translated, tube, turned)


class Elevation:
    def __init__(self, hall, side, axis, datum, outward, bounds, refs, documented):
        self.hall, self.side, self.axis, self.datum, self.outward = hall, side, axis, datum, outward
        self.lo, self.hi = bounds
        self.sources = refs
        self.state = "photo_estimated" if documented else "inferred"
        self.openings = []

    def face_prism(self, outline, lo, hi):
        return prism(polygonal(outline), lo, hi, self.axis, self.datum, self.outward)

    def p(self, u, off, z):
        normal = self.datum + self.outward*off
        return (u,normal,z) if self.axis == "xz" else (normal,u,z)

    def add(self, tag, material, outline, lo, hi, role="detail", walk=None):
        if outline.is_empty or outline.area < 1e-8:
            return
        self.hall.add(f"ext.{self.side}.{tag}.{material}", material, self.face_prism(outline,lo,hi),
                      role, self.sources, state=self.state, level="shell", walk=walk)

    def opening(self, name, cx, width, base, spring, crown=0, door=False):
        shape = (elliptical_arch(cx,width*.5,base,spring,crown) if crown
                 else box(cx-width*.5,base,cx+width*.5,spring))
        self.openings.append((name,cx,width,base,spring,crown,door,shape))

    def solid(self):
        flat = box(self.lo,Z["B1"]-.18,self.hi,EAVE-.175)
        cuts=[o[-1] for o in self.openings]
        if self.side=="south":
            floor=Z["L1"]
            cuts.append(box(-SOUTH_DOOR_WIDTH/2,floor-L1_FLOOR_DEPTH,SOUTH_DOOR_WIDTH/2,floor+.003))
        cut = unary_union(cuts)
        wall = flat.difference(cut)
        lower = wall.intersection(box(self.lo,Z["B1"]-.19,self.hi,Z["L1"]-.075))
        upper = wall.difference(lower)
        self.add("plinth","base",lower,-WALL,0,"wall","obstacle")
        self.add("wall","brick",upper,-WALL,0,"wall","obstacle")
        body = polygonal(upper.difference(box(self.lo,Z["B1"]-1,self.hi,Z["L1"]-.047)))
        brush = self.hall.group(f"ext.{self.side}.brick_bond","detail",self.sources,state=self.state,level="shell")
        relief_bricks(brush,body,self.axis,self.datum,self.outward,course=.103,length=.24,rise=.0055)
        for z, thick in ((Z["L1"]-.116,.154),(Z["L1"]+2.55,.13),(Z["L2"]-.04,.124),(Z["L3"]-.044,.103),(EAVE-.435,.13)):
            strip=box(self.lo+.006,z-thick/2,self.hi-.006,z+thick/2).difference(cut.buffer(.028))
            self.add(f"band_{z:.2f}","stone",strip,.002,.077)
        for name,x,w,base,spring,crown,door,shape in self.openings:
            self.detail_opening(name,x,w,base,spring,crown,door,shape)

    def detail_opening(self,name,x,w,base,spring,crown,door,shape):
        jambs=shape.buffer(.063,quad_segs=8).difference(shape)
        frame=shape.difference(shape.buffer(-.065))
        if self.side=="south" and name=="f1.03":
            jambs=jambs.difference(box(x-w/2,base-.064,x+w/2,base+.002))
            frame=frame.difference(box(x-w/2+.065,base-.002,x+w/2-.065,base+.0652))
        self.add(name+".jambs","trim",jambs,-.088,.034)
        self.add(name+".frame","frame",frame,-.255,-.131,"window" if not door else "door")
        if (not door) and base>Z["L1"]-.03:
            self.add(name+".sill","stone",box(x-w*.5-.10,base-.067,x+w*.5+.10,base-.005),-.08,.125)
        if crown:
            count=max(11,int(w*9))
            rings=[ring_segment(x,spring,w*.5,crown,.142,math.pi*i/count+.004,math.pi*(i+1)/count-.004,5)
                   for i in range(count)]
            batch=merge_meshes(self.face_prism(s,-.014,.028) for s in rings)
            self.hall.add(f"ext.{self.side}.{name}.voussoirs","field",batch,"detail",self.sources,
                          state=self.state,level="shell")
        if door:
            self.door_furniture(name,x,w,base,spring,crown,shape)
            return
        inner=shape.buffer(-.064)
        self.add(name+".glazing","frost",inner,-.224,-.196,"window","obstacle")
        panes=(8 if w>=2.6 else (2 if base<Z["L1"]-.25 else 3))
        for i in range(1,panes):
            line=x-w/2+w*i/panes
            self.add(name+".grille","frame",box(line-.016,base,line+.016,spring+crown+.001).intersection(inner),
                     -.168,-.132,"window")
        levels = np.linspace(base,spring+crown,6 if w>=2.6 else 5)[1:-1]
        for i,z in enumerate(levels):
            t=.023 if (i==len(levels)-1 and base>Z["L1"]-.25) else .015
            self.add(name+".grille","frame",box(x-w/2,z-t,x+w/2,z+t).intersection(inner),-.167,-.128,"window")
        if base>=Z["L2"]-.03 and w>2.6:
            self.flower_band(name+".lattice",x,w,base-.225)

    def flower_band(self,name,x,w,z):
        shape=box(x-w*.49,z-.085,x+w*.49,z+.085)
        spacings=max(4,round(w/.26))
        holes=[]
        for t in np.linspace(x-w*.45,x+w*.45,spacings):
            for dx,dz in ((.042,0),(-.042,0),(0,-.043),(0,.043)):
                holes.append(Point(t+dx,z+dz).buffer(.032,quad_segs=5))
        self.add(name,"tile",shape.difference(unary_union(holes)),.015,.064)

    def door_furniture(self,name,x,w,base,spring,crown,shape):
        tall=spring-(.20 if crown else .13)
        self.add(name+".transom","frost",shape.intersection(box(x-w/2,tall,x+w/2,spring+crown+.1)).buffer(-.022),
                 -.223,-.183,"window","obstacle")
        self.add(name+".transom_rail","frame",box(x-w*.5,tall-.062,x+w*.5,tall+.018),-.244,-.083,"door")
        for i in range(1,10):
            mid=x-w/2+w*i/10
            self.add(name+".transom_grille","frame",box(mid-.013,tall,mid+.013,spring+crown).intersection(shape),-.166,-.122)
        if w>1.65:
            positions=(x-w*.311,x+w*.311)
            for dc in (-1,1):
                left=min(x+dc*w*.311,x+dc*w*.496)
                right=max(x+dc*w*.311,x+dc*w*.496)
                side=box(left,base+.051,right,tall-.026)
                self.add(name+".sidelights","frame",side.difference(side.buffer(-.059)),-.24,-.123,"door","obstacle")
                self.add(name+".sidelight_glass","frost",side.buffer(-.058),-.232,-.206,"door","obstacle")
                for z in np.linspace(base+.19,tall-.14,7):
                    self.add(name+".sidelight_grille","frame",box(left,z-.014,right,z+.014),-.169,-.122)
            leaf_width=w*.296
        else:
            positions=(x-w*.45,)
            leaf_width=w*.88
        top=tall-.046
        for j,pivot in enumerate(positions):
            # Open leaves are recessed and affine-rotated around their actual jambs.
            off=-.397
            y0=self.datum+off*self.outward
            y1=y0-self.outward*leaf_width
            low,high=sorted((y0,y1))
            track=self.hall.group(f"ext.{self.side}.{name}.leaf{j}","door",self.sources,state=self.state,
                                  level="shell",walk="obstacle",notes="展示状态的实体开启门扇")
            for at in (low,high-.058):
                track("frame",eased_box(pivot-.035,at,pivot+.035,at+.058,base+.023,top,.011))
            for zi in (base+.024,base+.485,base+.87,top-.073):
                track("frame",eased_box(pivot-.035,low,pivot+.035,high,zi,zi+.068,.011))
            track("frame",cuboid(pivot-.018,low+.055,pivot+.021,high-.055,base+.043,base+.50))
            track("frost",cuboid(pivot-.012,low+.054,pivot+.012,high-.054,base+.56,top-.07))
            for zi in np.arange(base+.88,top-.15,.284):
                track("frame",cuboid(pivot-.022,low+.036,pivot+.022,high-.036,zi,zi+.016))
            mid=(low+high)*.5
            track("frame",cuboid(pivot-.021,mid-.013,pivot+.021,mid+.013,base+.56,top-.07))
            knob=(pivot,y1+self.outward*.12,base+.94)
            track("stone",tube([(knob[0]-.062,knob[1],knob[2]-.055),(knob[0]-.063,knob[1],knob[2]+.061)],.013,13),True)

    def pier(self,x,word,cap=True,width=.59):
        # Wide edges receive a recessed center and a sequence of projecting courses.
        fres=box(x-width/2,Z["L1"]-.035,x+width/2,EAVE-.332)
        slots=[box(x-width*.342,z+.19,x+width*.342,z+2.52) for z in (Z["L1"]+2.76,Z["L2"]+2.73)]
        shell=polygonal(fres.difference(unary_union(slots)))
        self.add(f"{word}.pier","brick",shell,-.013,.128)
        self.add(f"{word}.outset","field",fres.difference(shell),-.016,.071)
        for z, wide, thick in ((Z["L1"]-.084,.156,.124),(Z["L2"]-.054,.144,.093),(Z["L3"]-.062,.128,.095)):
            self.add(f"{word}.pilaster_neck_{z:.2f}","stone",box(x-width/2-wide*.4,z-thick,x+width/2+wide*.4,z),.002,wide)
        if cap:
            for i in range(5):
                zz=EAVE-.672+i*.079
                dx=.018+i*.009
                self.add(f"{word}.capital","field",box(x-width/2-dx,zz,x+width/2+dx,zz+.057),.124,.151+dx)

    def panel(self,name,x,z,w):
        background=box(x-w/2,z-.205,x+w/2,z+.205)
        self.add(name+".inlay_frame","field",background.difference(background.buffer(-.037)),.011,.078)
        self.add(name+".back","brick",background.buffer(-.038),.008,.030)
        # Alternating masonry laid in a herringbone pattern under the narrow lights.
        design=[]
        for i,v in enumerate(np.linspace(x-w*.48,x+w*.48,17)):
            shift=(.11 if i%2==0 else -.11)
            p=Polygon(((v-.07,z-.152),(v-.01,z-.154),(v+shift+.068,z+.145),(v+shift+.009,z+.146)))
            p=p.intersection(background.buffer(-.042))
            if p.area>1e-7:
                design.append(self.face_prism(p,.030,.048))
        if design:
            self.hall.add(f"ext.{self.side}.{name}.herringbone","field",merge_meshes(design),"detail",self.sources,
                          state=self.state,level="shell")


def long_face(face, frontage):
    centers=(-20.4,-13.6,-6.8,0,6.8,13.6,20.4)
    slims=(-23.75,-17.00,-10.20,-3.4,3.4,10.2,17.,23.75)
    for j,x in enumerate(centers):
        middle=j==3
        face.opening(f"f1.{j:02d}",x,SOUTH_DOOR_WIDTH if middle else 3.76,
                     Z["L1"] if middle else Z["L1"]+.61,Z["L1"]+2.50,.331 if middle else .313,middle)
        for level in ("L2","L3"):
            face.opening(f"{level.lower()}.{j:02d}",x,3.79 if middle else 3.74,Z[level]+.62,Z[level]+3.19)
        if not middle:
            face.opening(f"b1.{j:02d}",x,.79,Z["L1"]-.866,Z["L1"]-.401)
    for j,x in enumerate(slims):
        side_door=frontage and j==0
        face.opening(f"n1.{j:02d}",x,1.23 if side_door else 1.34,Z["L1"] if side_door else Z["L1"]+.74,
                     Z["L1"]+2.47,0,side_door)
        for level in ("L2","L3"):
            face.opening(f"{level.lower()}n.{j:02d}",x,1.32,Z[level]+.72,Z[level]+3.185)
        face.panel(f"inlay.{j:02d}",x,Z["L2"]+.298,1.21)
    breaks=[-25.07,-22.36,-18.48,-15.55,-11.64,-8.73,-4.76,-1.99,2.0,4.82,8.75,11.60,15.56,18.43,22.38,25.07]
    for j,x in enumerate(breaks[1:-1],1):
        face.pier(x,f"p{j:02d}",width=.54)
    for i in (-1,1):
        x=i*3.39
        for j,(dx,dz,ww,hh) in enumerate(((-.29,-.16,.16,.17),(-.28,.13,.18,.19),(0,-.023,.28,.17),(.28,-.144,.15,.15),(.28,.126,.16,.19))):
            z=Z["L1"]+2.803+dz
            face.add("entrance_inlay","stone",box(x+dx-ww/2,z-hh/2,x+dx+ww/2,z+hh/2),.008,.059)


def short_face(face, east):
    # End bays are independently listed. East window treatment uses the 1919 rhythm and the current period closure.
    stations=((2.91,1.18),(6.53,3.42),(12.27,3.51),(16.10,1.26)) if east else ((2.90,1.18),(6.37,3.51),(11.82,3.47),(15.82,1.25))
    for j,(y,width) in enumerate(stations):
        face.opening(f"f1.{j}",y,width,Z["L1"]+(.62 if width>2 else .76),Z["L1"]+2.43,.328 if width>2 else 0)
        for level in ("L2","L3"):
            face.opening(f"{level.lower()}.{j}",y,width,Z[level]+.62,Z[level]+3.19)
        face.opening(f"b1.{j}",y,.67,Z["L1"]-.881,Z["L1"]-.401)
        if width<2:
            face.panel(f"inlay.{j}",y,Z["L2"]+.285,1.07)
    for j,y in enumerate((4.11,9.30,14.26)):
        face.pier(y,f"p{j:02d}",width=.68)


def shell(hall):
    sides=[Elevation(hall,"south","xz",YS,-1,(XW,XE),("MT-S1","MT-S2","MT-DOC1","MT-PRESS"),True),
           Elevation(hall,"north","xz",YN,1,(XW,XE),("MT-N1","MT-DOC1"),True),
           Elevation(hall,"east","yz",XE,1,(YS+WALL,YN-WALL),("MT-E1","MT-ROOF","MT-W1"),False),
           Elevation(hall,"west","yz",XW,-1,(YS+WALL,YN-WALL),("MT-W1","MT-DOC1","MT-WALK"),True)]
    for side in sides:
        if side.side in {"south","north"}:
            long_face(side,side.side=="south")
        else:
            short_face(side,side.side=="east")
        side.solid()
    wrap=hall.group("ext.corner.corners","detail",("MT-W1","MT-DOC1"),state="photo_estimated",level="shell")
    for x,y in ((XW,YS),(XE,YS),(XW,YN),(XE,YN)):
        sx=-1 if x<0 else 1
        sy=-1 if y<6 else 1
        ax,bx=sorted((x+sx*.112,x-sx*.305));ay,by=sorted((y+sy*.110,y-sy*.307))
        wrap("brick",cuboid(ax,ay,bx,by,Z["L1"]-.091,EAVE-.201))
        for z in (Z["L1"]-.052,Z["L1"]+2.55,Z["L2"]-.061,Z["L3"]-.045,EAVE-.446):
            wrap("stone",eased_box(ax-.017,ay-.017,bx+.017,by+.017,z-.053,z+.061,.017))
        for i in range(5):
            off=i*.012
            zz=EAVE-.616+i*.083
            wrap("field",cuboid(ax-off,ay-off,bx+off,by+off,zz,zz+.064))
    seat=box(XW-.072,YS-.072,XE+.072,YN+.072).difference(box(XW+.05,YS+.05,XE-.05,YN-.05))
    hall.add("ext.corner.continuous_granite","stone",prism(seat,Z["L1"]-.238,Z["L1"]-.104),"detail",
             ("MT-W1","MT-DOC1"),state="photo_estimated",level="shell")
    # The carved plaque is populated with outline glyph meshes in Blender.
    plaque=eased_box(-1.76,YS-.123,1.76,YS-.020,Z["L1"]+3.37,Z["L1"]+3.730,.016)
    hall.add("ext.south.anthropology_plaque","trim",plaque,"sign",("MT-S1","MT-S2"),state="photo_estimated",level="shell")
    datestone=eased_box(-25.164,YS-.174,-24.486,YS-.044,Z["L1"]-.295,Z["L1"]-.015,.014)
    hall.add("ext.south.ad1905_cornermark","stone",datestone,"detail",("MT-P1",),state="photo_estimated",level="shell")
    hall.add("ext.south.history_datelabel_back","panel",eased_box(-25.139,YS-.071,-24.559,YS-.024,Z["L1"]+.36,Z["L1"]+1.00,.012),
             "sign",("MT-P1",),state="photo_estimated",level="shell")
    hall.add("ext.south.number_plaque","frost",eased_box(1.747,YS-.077,2.072,YS-.024,23.030,23.225,.010),"sign",
             ("MT-S1",),state="photo_estimated",level="shell")
    hall.anchor("ext.south.anthropology_plaque",0)
    hall.anchor("ext.west.plinth.base",0)
    hall.anchor("ext.north.wall.brick",4)


def roof(hall):
    sources=("MT-ROOF","MT-DOC1","MT-PRESS")
    plan=(-26.014,0.018,26.014,19.151)
    cap=(-23.46,2.48,23.46,16.72)
    x0,y0,x1,y1=plan
    q0,w0,q1,w1=cap
    near=hall.group("roof.truncated_hip","roof",sources,state="photo_estimated",level="roof",walk="obstacle")
    near("trim",rectangle_loft(((x0+.027,y0+.027,x1-.027,y1-.027,EAVE-.163),(x0,y0,x1,y1,EAVE-.088),
                                 (x0,y0,x1,y1,EAVE+.006))))
    near("tile",rectangle_loft(((x0,y0,x1,y1,EAVE-.025),(x0,y0,x1,y1,EAVE+.047),(q0,w0,q1,w1,ROOF_TOP-.028))))
    near("stone",eased_box(q0,w0,q1,w1,ROOF_TOP-.082,ROOF_TOP+.017,.023))
    guard=box(q0-.024,w0-.024,q1+.024,w1+.024).difference(box(q0+.070,w0+.070,q1-.070,w1-.070))
    near("base",prism(guard,ROOF_TOP-.071,ROOF_TOP+.163))
    brackets=hall.group("roof.hem_brackets","detail",("MT-DOC1","MT-W1"),state="photo_estimated",level="roof")
    for wall in (YS,YN):
        outward=-1 if wall==YS else 1
        for x in np.linspace(-24.76,24.76,28):
            y_edge=wall+outward*1.165
            poly=Polygon(((wall,EAVE-.588),(wall+outward*.36,EAVE-.46),(y_edge,EAVE-.19),(y_edge,EAVE-.113),
                          (wall,EAVE-.093)))
            brackets("trim",prism(poly,x-.078,x+.078,"yz"))
    for wall in (XW,XE):
        out=-1 if wall==XW else 1
        for y in np.linspace(2.22,16.95,10):
            poly=Polygon(((wall,EAVE-.563),(wall+.242*out,EAVE-.42),(wall+.58*out,EAVE-.224),
                           (wall+.58*out,EAVE-.110),(wall,EAVE-.095)))
            brackets("trim",prism(poly,y-.064,y+.064,"xz"))
    tiles=hall.group("roof.tile_courses","roof",sources,state="photo_estimated",level="roof")
    # Parametric strips maintain the mitre. Ends share the exact corner-to-corner edges.
    def mapper(p,q,r,s):
        p,q,r,s=map(np.array,(p,q,r,s))
        def lerp(u,t):
            return p*(1-u)*(1-t)+q*u*(1-t)+r*(1-u)*t+s*u*t
        return lerp
    strips=(mapper((x0,y0,EAVE+.044),(x1,y0,EAVE+.044),(q0,w0,ROOF_TOP-.025),(q1,w0,ROOF_TOP-.025)),
            mapper((x1,y0,EAVE+.044),(x1,y1,EAVE+.044),(q1,w0,ROOF_TOP-.025),(q1,w1,ROOF_TOP-.025)),
            mapper((x1,y1,EAVE+.044),(x0,y1,EAVE+.044),(q1,w1,ROOF_TOP-.025),(q0,w1,ROOF_TOP-.025)),
            mapper((x0,y1,EAVE+.044),(x0,y0,EAVE+.044),(q0,w1,ROOF_TOP-.025),(q0,w0,ROOF_TOP-.025)))
    for side,f in enumerate(strips):
        span=(x1-x0) if side%2==0 else y1-y0
        n=round(span/.281)
        for j in range(n):
            m=(j+.5)/n
            for i in range(10):
                t0=i/10
                t1=min(1.,(i+1.13)/10)
                f0=f(m,t0)+[0,0,.019]
                f1=f(m,t1)+[0,0,.019]
                tiles("tile",tube([f0,f1],.050,7),True)
        tiles("trim",tube([f(0.,0.),f(0.,1.)],.061,11),True)
    for a,b in (((25.45,.34,EAVE-.07),(25.89,.13,EAVE+.08)),((-25.45,.34,EAVE-.07),(-25.89,.13,EAVE+.08)),
                ((25.45,18.78,EAVE-.07),(25.89,19.03,EAVE+.08)),((-25.45,18.78,EAVE-.07),(-25.89,19.03,EAVE+.08))):
        near("trim",tube([a,b],.051,12),True)


def european_lion(put, mirrored):
    """Build the seated, shield-bearing European silhouette shown in the field report."""
    base=.172
    pad=Polygon(((-.340,-.390),(.320,-.390),(.377,-.318),(.377,.310),(.307,.364),
                 (-.308,.364),(-.375,.307),(-.375,-.313)))
    put("stone",prism(pad,0.,base))
    put("trim",prism(pad.buffer(-.017),base-.009,base+.018))
    # The continuous torso narrows as the chest rises from the rear seated hips.
    torso=[(.178,.126,.17,.22),(.218,.157,.22,.228),(.306,.128,.248,.237),(.412,.066,.219,.237),
           (.541,-.019,.193,.204),(.672,-.086,.178,.161),(.797,-.140,.163,.143),(.890,-.170,.125,.114)]
    put("stone",loft([[(rx*math.cos(a),cy+ry*math.sin(a),z) for a in np.linspace(0,math.tau,36,endpoint=False)]
                    for z,cy,rx,ry in torso]),True)
    for s in (-1,1):
        put("stone",sphere(s*.166,.188,.331,.133,.158,.177,24,16),True)
        put("stone",sphere(s*.126,.060,.235,.101,.124,.055,24,14),True)
    # The photographed animal has one front leg planted and one paw resting on the shield.
    hold=1.0 if mirrored else -1.0
    grounded=-hold
    put("stone",tube([(grounded*.129,-.198,.708),(grounded*.160,-.207,.589),
                      (grounded*.157,-.228,.401),(grounded*.166,-.300,.237)],.072,21),True)
    put("stone",sphere(grounded*.162,-.328,.226,.112,.103,.046,27,15),True)
    for k in (0,1,2):
        put("stone",sphere(grounded*.162+(k-1)*.038,-.393,.214,.024,.041,.028,16,11),True)
    cx=hold*.163
    shield_edge=Polygon([(cx-.157,.659),(cx-.143,.787),(cx+.151,.787),(cx+.164,.679),(cx+.139,.455),
                         (cx+.064,.287),(cx,.230),(cx-.066,.291),(cx-.138,.460)])
    put("stone",prism(shield_edge,-.388,-.325,"xz"))
    fillet=shield_edge.buffer(-.013).difference(shield_edge.buffer(-.033))
    if not fillet.is_empty:
        put("trim",prism(fillet,-.403,-.383,"xz"))
    put("stone",tube([(hold*.147,-.168,.701),(hold*.188,-.262,.656),(hold*.160,-.370,.722)],.066,20),True)
    put("stone",sphere(hold*.155,-.401,.721,.091,.066,.044,24,16),True)
    for j in range(3):
        put("stone",sphere(hold*.15+(j-1)*.033,-.431,.713,.019,.031,.026,15,10),True)
    for k in range(6):
        az=k*math.tau/6
        points=[(cx+s*math.cos(az+t*.78),-.397,.505+t*.064+s*math.sin(az+t*.78))
                for t,s in ((0.,.015),(.23,.044),(.55,.074),(.78,.057),(1.,.028))]
        put("trim",tube(points,.0095,12),True)
    # The mane reads as separate layered lobes and swept locks rather than round bumps.
    put("stone",sphere(0,-.115,.793,.211,.195,.256,32,25),True)
    for sign in (-1,1):
        for k in range(8):
            f=k/7
            xx=sign*(.082+.115*f)
            points=[(xx,-.180-.037*f,1.116-.101*f),
                    (xx+sign*.039,-.207-.009*f,1.026-.088*f),
                    (xx+sign*.041,-.240+.030*f,.919-.093*f),
                    (xx+sign*.011,-.244+.052*f,.840-.119*f),
                    (xx-sign*.022,-.251+.063*f,.794-.110*f)]
            put("stone",tube(points,.022+.002*f,12),True)
        for k in range(4):
            f=k/3
            x=sign*(.036+.041*f)
            put("stone",tube([(x,-.279,.900),(x+sign*.035,-.313,.816),
                               (x+sign*.052,-.306,.751),(x+sign*.036,-.240,.681)],.026,13),True)
    z=1.030
    put("stone",sphere(0,-.228,z,.155,.121,.176,29,23),True)
    for s in (-1,1):
        put("stone",sphere(s*.121,-.212,z+.109,.053,.047,.064,20,14),True)
        put("stone",sphere(s*.117,-.248,z+.111,.027,.017,.032,17,11),True)
        put("stone",sphere(s*.051,-.355,z-.061,.070,.078,.061,24,18),True)
        put("stone",tube([(s*.030,-.333,z+.047),(s*.067,-.349,z+.056),(s*.092,-.323,z+.040)],.012,13),True)
        put("base",sphere(s*.061,-.343,z+.022,.021,.017,.016,22,14),True)
    put("stone",sphere(0,-.335,z-.025,.059,.083,.079,27,19),True)
    put("base",sphere(0,-.407,z-.072,.052,.038,.028,25,17),True)
    put("stone",sphere(0,-.381,z-.135,.074,.069,.027,24,15),True)
    put("base",tube([(-.063,-.404,z-.102),(0,-.417,z-.105),(.063,-.404,z-.1)],.009,12),True)
    for x in (-.039,.039):
        put("trim",tube([(x,-.423,z-.105),(x,-.418,z-.124)],.006,10),True)
    put("stone",tube([(0,.253,.341),(hold*.168,.257,.284),(hold*.236,.097,.239),
                       (hold*.182,-.026,.232),(hold*.081,-.057,.257)],.043,17),True)


def lion(hall, prefix, center, *, mirrored, room):
    """A photographed indoor sculpture type with explicitly inferred placement."""
    x,y,z=center
    location="马丁堂南门内成对石狮有现场报道，放置朝向、距门数值、另一件姿态和基座尺寸属于显示推定。"
    group=hall.group(prefix,"furniture",("MT-PRESS",),state="photo_estimated",level="L1",room=room,
                     walk="obstacle",notes=location)
    def put(material, mesh, smooth=False):
        vv=[(x+a,y+b,z+c) for a,b,c in mesh["vertices"]]
        group(material,{"vertices":vv,"faces":mesh["faces"]},smooth)
    european_lion(put,mirrored=mirrored)
    for key in (key for key in hall.rows.keys() if key.startswith(prefix+".")):
        hall.rows[key]["placement_state"]="inferred"
        hall.rows[key]["placement_observation"]=location
        hall.rows[key]["exhibit_shape"]="European seated lion holding a shield"
