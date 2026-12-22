"""Window openings, relief, canopy and roof structure for 705."""
import math

import bpy
from mathutils import Vector

from geometry113 import (BASEMENT, CROWN, EAST_TERRACES, GROUND, LENGTH, LEVELS,
                         NORTH_CORRIDOR, ORDER, PODIUM, ROOF, RF_OUTLINE, SOURCES,
                         SOUTH_FACADE_RANGE, UPPER_RECESS, Geometry, north_line,
                         outline, rectangle)


def line(a,b,s):
    return tuple(a[i]+s*(b[i]-a[i]) for i in range(2))


class Span:
    """Wall segment with clear openings expressed along its own plan axis."""
    def __init__(self,geom,a,b,d0,d1,low,high,mat="wall"):
        self.geom=geom
        self.a,self.b=a,b
        self.length=math.dist(a,b)
        self.d0,self.d1=d0,d1
        self.low,self.high=low,high
        self.mat=mat

    def piece(self,s0,s1,z0,z1,mat=None,d0=None,d1=None):
        geom=self.geom
        geom.plane_edge(line(self.a,self.b,s0/self.length),line(self.a,self.b,s1/self.length),
                        self.d0 if d0 is None else d0,self.d1 if d1 is None else d1,
                        z0,z1,mat or self.mat)

    def open(self,apertures):
        cursor=0.
        for s0,s1,z0,z1 in sorted(apertures):
            self.piece(cursor,s0,self.low,self.high)
            self.piece(s0,s1,self.low,z0)
            self.piece(s0,s1,z1,self.high)
            cursor=s1
        self.piece(cursor,self.length,self.low,self.high)
        return self

    def glazed(self,frame,glazing,center,s0,s1,z0,z1,mullions=2,
               transom=True,clear=False,rails=False,rail_side=1.):
        f=Span(frame,self.a,self.b,center-.040,center+.04,self.low,self.high,"frame")
        g=Span(glazing,self.a,self.b,center-.011,center+.012,self.low,self.high,
               "glass_clear" if clear else "glass")
        f.piece(s0,s0+.055,z0,z1)
        f.piece(s1-.055,s1,z0,z1)
        f.piece(s0+.055,s1-.055,z0,z0+.05)
        f.piece(s0+.055,s1-.055,z1-.055,z1)
        for k in range(1,mullions+1):
            x=s0+(s1-s0)*k/(mullions+1)
            f.piece(x-.026,x+.026,z0+.05,z1-.055)
        if transom:
            h=z0+(z1-z0)*.69
            f.piece(s0+.055,s1-.055,h-.026,h+.026)
        if rails:
            edge=center+rail_side*.20
            f.piece(s0,s1,z0+.89,z0+.94,mat="metal",d0=edge,d1=edge+.04)
            f.piece(s0,s1,z0+.43,z0+.46,mat="metal",d0=edge,d1=edge+.015)
            for k in range(0,mullions+2):
                x=s0+.07+(s1-s0-.14)*k/(mullions+1)
                f.piece(x-.018,x+.018,z0+.04,z0+.90,mat="metal",d0=edge,d1=edge+.04)
        g.piece(s0+.04,s1-.04,z0+.035,z1-.04)

    def portal(self,frame,leaf,center,s0,s1,z0,z1,double=True,outward=True):
        f=Span(frame,self.a,self.b,center-.052,center+.045,self.low,self.high,"frame")
        f.piece(s0,s0+.055,z0,z1)
        f.piece(s1-.055,s1,z0,z1)
        f.piece(s0+.055,s1-.055,z1-.06,z1)
        sides=[(s0+.085,1.)]
        if double:
            sides.append((s1-.085,-1.))
        for x,sgn in sides:
            p=line(self.a,self.b,x/self.length)
            ax=(self.b[0]-self.a[0])/self.length
            ay=(self.b[1]-self.a[1])/self.length
            size=(s1-s0)*(.46 if double else .88)
            door0=(p[0]-ay*center,p[1]+ax*center)
            swing=1. if outward else -1.
            door1=(door0[0]+ay*size*swing+ax*.12*sgn,door0[1]-ax*size*swing+ay*.12*sgn)
            open_dir=1. if not double else .86
            door1=line(door0,door1,open_dir)
            leaf.plane_edge(door0,door1,-.016,.016,z0+.025,z1-.085,"glass_clear")
            leaf.plane_edge(door0,door1,-.029,.029,z0+.025,z0+.075,"frame")
            leaf.plane_edge(door0,door1,-.029,.029,z1-.14,z1-.085,"frame")
            h=line(door0,door1,.9)
            leaf.cylinder(*h,z0+.89,z0+1.13,.025,"metal",10)


def rail(geom,a,b,z,h=1.12,pattern=1.35,plate=True,offset=0.):
    geom.plane_edge(a,b,offset-.030,offset+.030,z+h-.04,z+h,"metal")
    geom.plane_edge(a,b,offset-.024,offset+.024,z+.09,z+.124,"frame")
    if plate:
        geom.plane_edge(a,b,offset-.012,offset+.012,z+.125,z+h-.05,"glass_clear")
    n=max(2,math.ceil(math.dist(a,b)/pattern))
    for i in range(0,n+1):
        p=line(a,b,i/n)
        geom.box(p[0]-.026,p[0]+.026,p[1]-.026,p[1]+.026,z,z+h,"metal")


def glyphs(message,font_path,u,v,z,size,hgap=0.,vertical=False):
    if font_path is None:
        return None
    font=bpy.data.fonts.get("Facade glyphs")
    if font is None:
        font=bpy.data.fonts.load(str(font_path),check_existing=True)
        font.name="Facade glyphs"
    chars=list(message) if vertical else [message]
    geom=Geometry()
    for i,chars_i in enumerate(chars):
        curve=bpy.data.curves.new("sign outline","FONT")
        curve.body=chars_i
        curve.font=font
        curve.size=size
        curve.extrude=.045
        curve.align_x="CENTER"
        curve.align_y="CENTER"
        obj=bpy.data.objects.new("glyph extraction",curve)
        bpy.context.scene.collection.objects.link(obj)
        bpy.context.view_layer.update()
        tmp=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        geom.add([(u+w.co.x,v-w.co.z,z+w.co.y-i*hgap) for w in tmp.vertices],
                 [tuple(f.vertices) for f in tmp.polygons],"screen" if vertical else "white")
        obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
        bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.curves.remove(curve)
    return geom if geom.faces else None


def south_offices(model,lev,low,high):
    grid,wall,frames,glazing,fascias=Geometry(),Geometry(),Geometry(),Geometry(),Geometry()
    x0,x1=SOUTH_FACADE_RANGE
    step=(x1-x0)/12
    high_void=lev in {"L16","L17"}
    base_band=lev=="L04"
    last=7 if high_void else 12
    for col in range(last+1):
        x=x0+col*step
        w=.70 if col in {0,12,7} else (.64 if col%2==0 else .47)
        if not base_band:
            dx0=x if col==0 else x-w/2
            dx1=x if col==12 or (high_void and col==7) else x+w/2
            grid.box(dx0,dx1,-.08,.83,low,high,"stone")
            # Inset horizontal cladding channel on tall vertical frame.
            if col in {0,12}:
                fascias.box(dx0+.05,dx1-.05,-.097,-.083,low+.07,low+.095,"joint")
    if not base_band:
        grid.box(x0,x0+step*last,-.08,1.21,high-.53,high,"stone")
    for i in range(last):
        a,b=x0+i*step,x0+(i+1)*step
        curb=low+(.28 if base_band else .97)
        lintel=high-(.37 if base_band else .49)
        off=2.21 if base_band else 1.26
        span=Span(wall,(a,off),(b,off),0.,.30,low,high)
        w=b-a
        span.open([(.36,w-.32,curb,lintel)])
        span.glazed(frames,glazing,.11,.36,w-.32,curb,lintel,3,True)
        if not base_band:
            fascias.box(a+.08,b-.08,.20,.87,low+.06,low+.29,"soffit")
            fascias.box(a+.28,b-.24,.54,.59,low+.38,low+1.07,"louver")
            fascias.box(a+.22,b-.20,.49,.68,low+1.07,low+1.115,"stone")
            for j in (1,2,3,4):
                x=a+.28+(w-.52)*j/5
                fascias.box(x-.014,x+.014,.525,.61,low+.39,low+1.07,"metal")
        else:
            rail(fascias,(a+.04,.12),(b-.04,.12),low,1.10)
    if grid.faces:
        model.mesh(f"{lev}-S-GRID",grid,"column","photo_estimated",["south","west"],model.shell,lev,walk="obstacle",feature="south_grid")
    model.mesh(f"{lev}-S-DEEP-WALL",wall,"wall","photo_estimated",["south","plan"],model.shell,lev,walk="obstacle")
    model.mesh(f"{lev}-S-FRAMES",frames,"window","photo_estimated",["south","west"],model.shell,lev,walk="obstacle")
    model.mesh(f"{lev}-S-GLAZING",glazing,"window","photo_estimated",["south","plan"],model.shell,lev,walk="obstacle")
    model.mesh(f"{lev}-S-WINDOW-TRAYS",fascias,"screen","photo_estimated",["south","west"],model.shell,lev,walk="obstacle")
    if high_void:
        a,b=UPPER_RECESS
        glass_side,panel,gl,frm=Geometry(),Geometry(),Geometry(),Geometry()
        wall=Span(panel,(a,3.85),(b,3.85),.0,.29,low,high)
        
        threshold=51.29 if lev=="L16" else 59.70
        ll=threshold-a-1.09
        rr=threshold-a+1.09
        wall.open([(.2,ll-.13,low+.14,high-.37),(ll,rr,low,low+2.38),
                   (rr+.13,b-a-.20,low+.14,high-.37)])
        wall.glazed(frm,gl,.02,.2,ll-.13,low+.14,high-.37,3,True,True)
        wall.glazed(frm,gl,.02,rr+.13,b-a-.20,low+.14,high-.37,5,True,True)
        wall.portal(frm,glass_side,.02,ll,rr,low,low+2.38)
        glass_side.box(a-.29,a+.13,-.08,3.94,low,high,"stone")
        glass_side.box(b-.34,b,-.08,3.94,low,high,"stone")
        if lev=="L16":
            rail(glass_side,(a+.16,.19),(b-.22,.19),low,1.16)
            glass_side.box(a,b,-.07,3.92,low-.46,low-.17,"soffit")
        if lev=="L17":
            p,q=54.8,64.7
            glass_side.box(p,q,.90,3.88,low-.40,low-.05,"stone")
            rail(glass_side,(p,.96),(q,.96),low,1.11)
            rail(glass_side,(p,.96),(p,3.86),low,1.11)
            rail(glass_side,(q,.96),(q,3.86),low,1.11)
            model.mesh(f"{lev}-S-CANTILEVER-DECK",Geometry().box(p,q,.9,3.9,low-.055,low,"tile"),
                       "floor","photo_estimated",["south","west"],model.shell,lev,walk="support",feature="south_upper_deck")
        gl.add(frm.vertices,frm.faces,"frame")
        model.mesh(f"{lev}-S-HIGH-GLASS",gl,"window","photo_estimated",["south","plan16"],model.shell,lev,walk="obstacle")
        panel.add(glass_side.vertices,glass_side.faces,"soffit")
        if lev=="L16":
            model.mesh(f"{lev}-S-TERRACE-PAVERS",Geometry().box(a+.14,b-.09,.14,3.86,low-.055,low+.013,"tile"),
                       "floor","photo_estimated",["south","plan16"],model.shell,lev,walk="support",feature="south_upper_deck")
        model.mesh(f"{lev}-S-HIGH-RETURNS",panel,"wall","photo_estimated",["south","west"],model.shell,lev,walk="obstacle",feature="south_upper_recess")


def west_facade(model,lev,low,high):
    body,frames,glazing,detail=Geometry(),Geometry(),Geometry(),Geometry()
    for a,b,holes in [(1,10.20,[(1.34,1.95),(3.00,3.61)]),
                      (12.25,north_line(0.,lev),[(6.46,6.99)])]:
        span=Span(body,(0,a),(0,b),-.34,0.,low,high)
        cut=[(s,t,low+.81,high-.60) for s,t in holes]
        span.open(cut)
        for s,t,r,q in cut:
            span.glazed(frames,glazing,-.21,s,t,r,q,0,False)
            span.piece(s-.055,t+.055,r-.08,r,mat="stone",d0=-.35,d1=.085)
        detail.box(-.012,.018,a+.06,b-.046,low+.13,low+.16,"joint")
    body.box(0,9.15,0,.43,low,high,"stone")
    body.box(0,.35,0,1.06,low,high,"wall")
    body.box(0,2.12,9.88,10.23,low,high,"wall")
    body.box(1.79,2.12,10.24,12.18,low,high,"wall")
    body.box(0,2.12,12.18,12.55,low,high,"wall")
    body.box(8.83,9.15,.44,2.27,low,high,"wall")
    if lev in {"L07","L10","L13","L16"}:
        detail.box(9.15,13.7,2.21,2.49,low,low+.21,"soffit")
        rail(detail,(9.25,2.20),(13.63,2.20),low+.09,1.02)
        detail.box(9.15,13.7,2.17,2.44,high-.22,high,"soffit")
    else:
        detail.box(9.15,13.68,2.42,2.65,low,low+.61,"screen")
        detail.box(9.15,13.68,2.42,2.65,high-.40,high,"screen")
        for i in range(1,12):
            z=low+.65+i*(high-low-1.17)/12
            detail.box(9.2,13.64,2.36,2.49,z,z+.056,"louver")
        detail.box(9.20,9.31,2.40,2.56,low,high,"frame")
        detail.box(13.54,13.66,2.40,2.56,low,high,"frame")
    glazing.add(frames.vertices,frames.faces,"frame")
    model.mesh(f"{lev}-W-CORE-RETURN",body,"wall","photo_estimated",["west","plan"],model.shell,lev,walk="obstacle",feature="west_return")
    model.mesh(f"{lev}-W-SLIT-FRAMES",glazing,"window","photo_estimated",["west","plan"],model.shell,lev,walk="obstacle")
    model.mesh(f"{lev}-W-LOUVER-GAP",detail,"screen","photo_estimated",["west","south"],model.shell,lev,walk="obstacle",feature="west_louvers")


def north_facade(model,lev,low,high):
    wall,frames,glass,trim,piers=Geometry(),Geometry(),Geometry(),Geometry(),Geometry()
    v=12
    # The measured plan trace includes an extra north step on L16.
    route=[(0.,north_line(0.,lev)),(64.45,north_line(64.45,lev))]
    if lev=="L16":
        route=[route[0],(37.,north_line(37.,lev)),(37.,north_line(37.)),route[1]]
    for j,(a,b) in enumerate(zip(route,route[1:])):
        span=Span(wall,a,b,-.35,0.,low,high)
        if abs(a[0]-b[0])<.5:
            span.open([])
            continue
        n=(8 if j==0 else 6) if lev=="L16" else 14
        w=span.length/n
        clear=lev=="L16" and j==0
        sill=low+(.17 if clear else .82)
        head=high-.37
        opens=[]
        for i in range(n):
            aa=.39 if i%2==0 else .185
            bb=.19 if i%2==0 else .40
            opens.append((w*i+aa,w*(i+1)-bb,sill,head))
        span.open(opens)
        for s,t,z0,z1 in opens:
            span.glazed(frames,glass,-.18,s,t,z0,z1,2,True,clear,clear,-1.)
            span.piece(s-.035,t+.035,z0-.087,z0,mat="stone",d0=-.33,d1=.12)
        for i in range(n+1):
            x=w*i
            deep=.30 if i%2==0 else .15
            wide=.58 if i%2==0 else .215
            p=Span(piers,a,b,-.19,deep,low,high,"stone")
            p.piece(max(0,x-wide*.5),min(span.length,x+wide*.5),low,high)
        span.piece(0,span.length,low+.10,low+.145,mat="joint",d0=.008,d1=.031)
        span.piece(0,span.length,high-.34,high-.13,mat="soffit",d0=-.04,d1=.10)
    wall.box(64.10,64.45,19.9,22.94,low,high,"wall")
    glass.add(frames.vertices,frames.faces,"frame")
    model.mesh(f"{lev}-N-OBLIQUE-WALL",wall,"wall","photo_estimated",["plan","plan16","estimate"],model.shell,lev,walk="obstacle",feature="north_wall")
    model.mesh(f"{lev}-N-SASHES",glass,"window","photo_estimated",["plan","plan16"],model.shell,lev,walk="obstacle")
    model.mesh(f"{lev}-N-MAJOR-MINOR-PIERS",piers,"column","photo_estimated",["plan","plan16"],model.shell,lev,walk="obstacle",feature="north_window_piers")


def east_high(model,lev,low,high):
    wall,frames,glazing,screen,deck,railing=Geometry(),Geometry(),Geometry(),Geometry(),Geometry(),Geometry()
    off=5.86
    left=68.76
    running_garden=lev in EAST_TERRACES
    a,b=(LENGTH,5.85),(LENGTH,19.9)
    far=Span(wall,a,b,0.,.34,low,high,"screen")
    holes=[(.76,1.67,low+.78,high-.59),(3.15,3.87,low+.9,high-.62),
           (11.66,12.72,low+.98,high-.69)]
    if lev in {"L18","L19"}:
        holes=holes[:2]
    far.open(holes)
    for s,t,z0,z1 in holes:
        far.glazed(frames,glazing,.225,s,t,z0,z1,1,True)
    n=Span(wall,(64.45,19.9),(LENGTH,19.9),-.34,0.,low,high,"screen")
    n_holes=[(1.0,2.65,low+.94,high-.52),(7.78,9.01,low+.97,high-.53),
             (13.8,15.15,low+.95,high-.5)]
    n.open(n_holes)
    for s,t,z0,z1 in n_holes:
        n.glazed(frames,glazing,-.12,s,t,z0,z1,1,True)
    wall.box(left-.34,left,0.,5.85,low,high,"soffit")
    # Deep east court with clear backed facade and staggered floor edge.
    front=Span(wall,(left,9.25),(76.25,9.25),0.,.25,low,high,"screen")
    ll=front.length
    if running_garden:
        openings=[(.21,1.69,low+.41,high-.36),(2.61,4.59,low,low+2.42),
                  (5.18,ll-.22,low+.45,high-.35)]
    else:
        openings=[(.25,ll-.2,low+.62,high-.38)]
    front.open(openings)
    for s,t,z0,z1 in openings:
        if running_garden and z0==low:
            front.portal(frames,railing,.12,s,t,z0,z1)
        else:
            front.glazed(frames,glazing,.08,s,t,z0,z1,2,True)
    far_south=Span(wall,(76.18,6.37),(LENGTH,6.37),0.,.28,low,high,"screen")
    far_open=[(.65,4.22,low+.85,high-.48)]
    far_south.open(far_open)
    for s,t,z0,z1 in far_open:
        far_south.glazed(frames,glazing,.13,s,t,z0,z1,3,True)
    if lev in {"L18","L19"}:
        start,end=left+.13,LENGTH
    else:
        start,end=76.27,LENGTH
    # Full depth pier screen; solid caps belong to the slab above.
    screen.box(start,end,5.56,5.91,high-.59,high,"screen")
    screen.box(start,end,5.56,5.91,low,low+.33,"screen")
    groups=7 if lev in {"L18","L19"} else 4
    for i in range(groups+1):
        x=start+(end-start)*i/groups
        screen.box(max(start,x-.21),min(end,x+.21),5.52,6.07,low+.33,high-.59,"screen")
    if lev=="L19":
        screen.box(left,LENGTH,5.54,6.08,high-.85,high+.18,"screen")
    if running_garden:
        deck.box(left+.09,76.21,5.49,9.38,low-.65,low-.34,"stone")
        deck.box(left+.13,76.17,5.57,9.26,low-.34,low-.28,"tile")
        deck.box(left+2.68,left+4.58,8.75,9.28,low-.29,low-.14,"tile")
        deck.box(left+2.68,left+4.58,9.02,9.43,low-.145,low,"tile")
        rail(railing,(left+.13,5.62),(76.17,5.62),low-.28,1.15)
        rail(railing,(76.17,5.62),(76.17,9.23),low-.28,1.15)
        model.mesh(f"{lev}-E-GARDEN-DECK",deck,"floor","photo_estimated" if lev=="L10" else "inferred",
                   ["plan","south"],model.shell,lev,walk="support",feature="east_garden_deck")
        model.mesh(f"{lev}-E-RAIL-AND-DOORS",railing,"railing","photo_estimated" if lev=="L10" else "inferred",
                   ["plan","south"],model.shell,lev,walk="obstacle")
    glazing.add(frames.vertices,frames.faces,"frame")
    model.mesh(f"{lev}-E-MAIN-AND-RECESS",wall,"wall","photo_estimated",["south","plan","estimate"],model.shell,lev,walk="obstacle",feature="east_court_support")
    model.mesh(f"{lev}-E-SCREEN",screen,"screen","photo_estimated",["south","plan"],model.shell,lev,walk="obstacle",feature="east_screen")
    model.mesh(f"{lev}-E-FRAMES",glazing,"window","inferred",["south","plan","estimate"],model.shell,lev,walk="obstacle")


TRANSFER_WEST=(13.86,25.95)
TRANSFER_EAST=(26.72,34.75)
TRANSFER_GLAZED_U=(26.91,34.49)


def transfer_screen(z,h,relief,left,right):
    """The two 2026 bays attach separately to the centre pier."""
    for a,b in [(13.52,13.87),(25.94,26.73),(34.74,35.15)]:
        relief.box(a,b,-.19,.97,z-.04,h-.19,"stone")
        relief.box(a-.018,b+.018,-.185,.98,h-.20,h+.035,"soffit")
    for x0,x1,geom in (
        (*TRANSFER_WEST,left),(*TRANSFER_EAST,right),
    ):
        for hz,thk in [(z+.105,.058),(z+.665,.065),(h-1.177,.074),(h-.28,.065)]:
            geom.box(x0,x1,-.044,.126,hz,hz+thk,"frame")
        slots=math.floor((x1-x0-.11)/.182)
        for i in range(slots+1):
            u=x0+.044+i*(x1-x0-.088)/slots
            if geom is left or u<TRANSFER_GLAZED_U[0] or u>TRANSFER_GLAZED_U[1]:
                geom.box(u-.023,u+.023,-.025,.076,z+.151,h-.213,"screen")
            else:
                geom.box(u-.023,u+.023,-.025,.076,z+.151,z+.719,"screen")
                geom.box(u-.023,u+.023,-.025,.076,h-1.107,h-.213,"screen")
        for u in (x0+.027,x1-.027):
            geom.box(u-.027,u+.027,-.039,.145,z+.142,h-.215,"frame")
    # Independent glazing reveal behind the right upper and lower grilles.
    a,b=TRANSFER_GLAZED_U
    for u in (a,b):
        relief.box(u-.070,u+.070,.174,.782,z+.720,h-1.113,"frame")
    relief.box(a+.066,b-.066,.174,.782,z+.720,z+.822,"soffit")
    relief.box(a+.066,b-.066,.174,.782,h-1.215,h-1.113,"frame")
    relief.box(13.52,35.15,-.24,.81,z-.16,z+.044,"stone")


def podium_facade(model,lev,z,h):
    poly=outline(lev)
    ext,frm,glass,leaves=Geometry(),Geometry(),Geometry(),Geometry()
    relief,screen,canopy=Geometry(),Geometry(),Geometry()
    screen_right=Geometry()
    for a,b in zip(poly,poly[1:]+poly[:1]):
        face=Span(ext,a,b,.0,.38,z-.45 if lev=="L01" else z,h,"plinth" if lev=="L01" else "wall")
        r=face.length
        is_south=a[1]<1.5 and b[1]<1.5 and b[0]-a[0]>3.
        openings=[]; doors=[]
        is_transfer=lev=="L02" and is_south and 10.<a[0]<14.
        if is_south:
            n=max(1,int(r/3.6))
            if a[0]>60. and lev=="L01":
                doors=[(7.91,10.25,z,z+3.06)]
                openings=[(x,y,z+.08,h-.51) for x,y in ((.37,3.75),(4.02,7.65),(10.5,r-.33))]
            elif a[0]>10. and a[0]<14 and lev=="L01":
                doors=[(3.15,5.78,z,z+2.98),(29.15,31.29,z,z+2.82),
                       (39.80,42.05,z,z+2.80),(48.60,51.15,z,z+2.87)]
                exclusions=[(d[0]-.30,d[1]+.32) for d in doors]
                for i in range(1,19):
                    x=r*i/19-.95
                    y=min(r-.28,x+2.21)
                    if all(y<s or x>t for s,t in exclusions):
                        openings.append((x,y,z+.16,h-.61))
            elif is_transfer:
                openings.extend([
                    (TRANSFER_WEST[0]-.02-a[0],TRANSFER_WEST[1]+.04-a[0],z+.28,h-.26),
                    (TRANSFER_GLAZED_U[0]-.17-a[0],TRANSFER_GLAZED_U[1]+.17-a[0],z+.77,h-1.163),
                ])
                for i in range(n):
                    x=.19+r*i/n
                    y=r*(i+1)/n-.25
                    if a[0]+x>35.25 and y-x>.4:
                        openings.append((x,y,z+.42,h-.42))
            elif a[0]<.1 and lev=="L01":
                doors=[(.70,2.05,z,z+2.73)]
                openings=[(4.35,7.1,z+.75,h-.67)]
            else:
                for i in range(n):
                    x=.19+r*i/n
                    y=r*(i+1)/n-.25
                    if y-x>.4:
                        openings.append((x,y,z+(.65 if lev=="L03" else .42),h-.42))
        elif a[1]>19.7 and b[1]>19.7 and r>3:
            n=int(r/4.1)
            for i in range(n):
                x=.4+r*i/n; y=r*(i+1)/n-.4
                openings.append((x,y,z+.88,h-.60))
            if a[0]>70 and lev=="L01":
                doors=[(6.18,7.81,z,z+2.22)]
                openings=[q for q in openings if q[1]<5.95 or q[0]>8.0]
        elif a[0]>=LENGTH-.005 and lev=="L01":
            doors=[(4.50,6.16,z,z+2.46)]
            openings=[(.49,4.10,z+.19,h-.5),(7.0,r-2.48,z+.96,h-.57)]
        elif r>7.5:
            openings=[(r*.35,r*.55,z+.91,h-.75),(r*.68,r*.85,z+.91,h-.75)]
        face.open(openings+doors)
        for s,t,zz,hh in openings:
            big_showcase=is_transfer and 26.4<a[0]+s<27.
            divisions=4 if big_showcase else (4 if is_transfer and a[0]+s<26.0 else 2)
            face.glazed(frm,glass,.246 if big_showcase else .215,s,t,zz,hh,
                        divisions,True,lev in {"L01","L02"})
        for s,t,zz,hh in doors:
            face.portal(frm,leaves,.288,s,t,zz,hh,t-s>1.58)
        if is_south:
            face.piece(0,r,h-.18,h,mat="stone",d0=-.27,d1=.48)
            for i in range(1,n):
                s=r*i/n
                if not is_transfer or a[0]+s>35.25:
                    face.piece(s-.17,s+.17,z,h,mat="stone",d0=-.32,d1=.02)
    if lev=="L02":
        transfer_screen(z,h,relief,screen,screen_right)
    if lev=="L01":
        for u in (69.1,81.34):
            relief.box(u-.23,u+.23,-.45,.1,z, h+.15,"stone")
            relief.box(u-.36,u+.36,-.56,.20,z-.095,z+.24,"plinth")
        canopy.box(68.48,81.82,-1.05,1.54,h-.19,h+.04,"soffit")
        canopy.box(68.48,81.82,-1.08,-.90,h-.21,h+.04,"frame")
        for u in (69.0,72.,75.,78.,81.):
            canopy.box(u-.04,u+.04,-.90,1.25,h-.25,h-.19,"metal")
        canopy.box(81.76,84.04,3.63,12.49,h-.51,h-.32,"glass_clear")
        for n in (3.68,7.3,10.6,12.40):
            canopy.beam((81.83,n,h-.54),(84.03,n,h-.54),.095,.125)
        canopy.box(72.86,77.09,20.29,21.37,z+2.48,z+2.58,"glass_clear")
        for u in (72.96,77.01):
            canopy.beam((u,20.36,z+2.26),(u,21.31,z+2.51),.073,.094)
    for key,g,role,ref,feature in [
        ("WALLS",ext,"wall",["works","showfront"],"podium"),
        ("WINDOWS",glass,"window",["works","showfront"],None),
        ("FRAMES",frm,"window",["showfront"],None),
        ("HINGED-ENTRY-LEAVES",leaves,"door",["works","showfront"],"public_entries"),
        ("RETURN-JAMBS",relief,"column",["south","showfront"],"podium_face"),
        ("TRANSFER-LATTICE",screen,"screen",["showfront","transfer"],"transfer_screen_left"),
        ("TRANSFER-LATTICE-RIGHT",screen_right,"screen",["showfront","transfer"],"transfer_screen_right"),
        ("CANOPIES",canopy,"roof",["works","fire"],"site_canopies")]:
        if g.faces:
            model.mesh(f"{lev}-PODIUM-{key}",g,role,"photo_estimated",ref,model.shell,lev,walk="obstacle",feature=feature)


def basement_envelope(model,lev,z,up):
    walls=Geometry()
    for i,(a,b) in enumerate(zip(BASEMENT,BASEMENT[1:]+BASEMENT[:1])):
        wall=Span(walls,a,b,-.12,.43,z-.28,up+.015,"concrete")
        wall.open([(4.34,8.72,z,z+2.57)] if lev=="B1" and i==0 else [])
    model.mesh(f"{lev}-RETAINING-WALLS",walls,"wall","inferred",["earth","building"],model.shell,lev,walk="obstacle")


def roof_frame(model):
    wall,rib,small,slabs,cap=Geometry(),Geometry(),Geometry(),Geometry(),Geometry()
    for a,b in zip(RF_OUTLINE,RF_OUTLINE[1:]+RF_OUTLINE[:1]):
        wall.plane_edge(a,b,-.13,.18,ROOF-.02,ROOF+1.05,"stone")
        wall.plane_edge(a,b,-.20,.22,ROOF+1.05,ROOF+1.16,"soffit")
    for u0,u1,v0,v1 in [(0.,8.96,-.09,2.6),(.04,.76,21.8,25.2),
                         (73.62,77.6,.24,5.66),(73.62,77.6,16.0,19.9)]:
        cap.box(u0,u1,v0,v1,ROOF,CROWN-.65,"stone")
    for i in range(7):
        u=9.1+i*(67.9-9.1)/6
        vb=min(24.55,north_line(u)-.28)
        rib.box(u-.30,u+.30,1.35,3.02,ROOF,CROWN-.62,"stone")
        rib.box(u-.25,u+.25,vb-1.34,vb-.24,ROOF,CROWN-.62,"stone")
        rib.box(u-.37,u+.37,1.08,vb,CROWN-.91,CROWN-.14,"soffit")
    slabs.box(0,9.1,-.14,25.34,CROWN-.66,CROWN,"stone")
    slabs.box(67.9,78.3,-.14,20.30,CROWN-.66,CROWN,"stone")
    slabs.box(9.1,67.9,-.14,1.13,CROWN-.66,CROWN,"stone")
    q=[(9.1,24.65),(9.1,25.34),(67.9,20.30),(67.9,19.61)]
    slabs.prism(q,CROWN-.66,CROWN,"stone")
    for i in range(6):
        a=9.1+i*(67.9-9.1)/6
        for j in range(1,5):
            u=a+j*(67.9-9.1)/30
            max_v=25.34+(20.30-25.34)*(u-9.1)/(67.9-9.1)
            small.box(u-.095,u+.095,1.09,max_v-.55,CROWN-.56,CROWN-.25,"concrete")
    small.box(9.12,67.83,11.02,11.20,CROWN-.47,CROWN-.20,"soffit")
    for key,g,role,feature in [("PARAPET",wall,"wall","roof_parapet"),("END-PIERS",cap,"column","roof_end_support"),
        ("PRIMARY-RIBS",rib,"roof","roof_ribs"),("SECONDARY-BEAMS",small,"roof","roof_purlins"),
        ("SOLID-ENDS",slabs,"roof","roof_slab_ends")]:
        model.mesh(f"RF-CROWN-{key}",g,role,"photo_estimated",["roof","south","west","works"],
                   model.shell,"RF",walk="obstacle",feature=feature)


def envelope(model,font_path):
    for i,lev in enumerate(ORDER[:-1]):
        z,up=LEVELS[lev],LEVELS[ORDER[i+1]]
        if lev.startswith("B"):
            basement_envelope(model,lev,z,up)
        elif lev in {"L01","L02","L03"}:
            podium_facade(model,lev,z,up)
        else:
            south_offices(model,lev,z,up)
            west_facade(model,lev,z,up)
            north_facade(model,lev,z,up)
            east_high(model,lev,z,up)
    roof_frame(model)
    letters=glyphs("中山大学国家大学科技园",font_path,4.3,-.11,76.1,2.18,3.12,True)
    if letters:
        model.mesh("SIGN-SOUTH-WEST-STACK",letters,"sign","photo_estimated",["south","west"],model.shell,feature="vertical_sign")
    transfer=glyphs("中山大学科技成果交易服务与产业化中心",font_path,19.93,-.080,21.53,.60)
    if transfer:
        model.mesh("SIGN-SOUTH-TRANSFER-SCREEN",transfer,"sign","photo_estimated",["showfront"],model.shell,"L02")
