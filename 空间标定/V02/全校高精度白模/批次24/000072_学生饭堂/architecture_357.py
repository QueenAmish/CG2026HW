"""357 enclosure, real openings, roof junctions, and occupied stair flights."""
import math

import numpy as np
from shapely.geometry import LineString, Polygon, box as rect

from geometry_357 import (
    ADJACENT, AIR, INF, LAND, PLAN, VENTILATION, Geometry, direction, product, vec,
)

GROUP_SHELL = "357 · enclosure"
GROUP_ROOF = "357 · roof terraces"
GROUP_STAIR = "357 · stairs"
STAIR_OPEN = rect(5.18,5.77,8.87,10.52)
STAIR_A = (5.25,6.86)
STAIR_B = (7.19,8.80)
STAIR_START = 5.78
STAIR_RUN = .274 * 11
STAIR_CENTER = STAIR_START + STAIR_RUN
STAIR_LANDING = 10.52


def direction_name(a,b):
    d=direction(a,b)
    if abs(d[0])>abs(d[1]):
        return "north" if d[0]>0 else "south"
    return "east" if d[1]>0 else "west"


def finish_window(p,d,s0,s1,sill,head,kind):
    opening=Geometry()
    sill_z,head_z=sill,head
    run=opening.run
    run(p,d,s0-.03,s1+.03,-.115,.329,sill_z-.06,sill_z,"stone")
    run(p,d,s0-.025,s1+.025,-.097,.29,head_z,head_z+.072,"beam")
    for x0,x1 in [(s0,s0+.076),(s1-.076,s1)]:
        run(p,d,x0,x1,.103,.295,sill_z,head_z,"frame")
    run(p,d,s0+.074,s1-.074,.106,.293,sill_z+.015,sill_z+.080,"frame")
    run(p,d,s0+.074,s1-.074,.106,.293,head_z-.073,head_z-.005,"frame")
    n=max(1,math.ceil((s1-s0)/1.23))
    cells=np.linspace(s0+.074,s1-.074,n+1)
    for i,(a,b) in enumerate(zip(cells,cells[1:])):
        if i>0:
            run(p,d,a-.025,a+.026,.114,.276,sill_z+.08,head_z-.07,"frame")
        # The two narrow depths separate the metal glazing bead from the glass.
        run(p,d,a+.029,b-.029,.195,.213,sill_z+.079,head_z-.072,"glass")
        if kind=="ribbon":
            run(p,d,a+.028,b-.028,.10,.273,sill_z+.79,sill_z+.834,"frame")
    if kind=="clerestory":
        for z in np.arange(sill_z+.19,head_z-.12,.21):
            run(p,d,s0+.07,s1-.07,.121,.183,z,z+.021,"metal")
    return opening


def hinged_portal(p,d,s0,s1,z0,z1,kind,wall_depth,finish=True):
    g=Geometry()
    n=vec((-d[1],d[0]))
    height=z1-z0
    p=vec(p)
    for a,b in [(s0,s0+.081),(s1-.081,s1)]:
        g.run(p,d,a,b,.022,wall_depth-.018,z0,z1,"frame")
    g.run(p,d,s0+.079,s1-.079,.022,wall_depth-.018,z1-.082,z1,"frame")
    # Side leaves are open, restrained at the hinge; the center span stays clear.
    leaf_width=min(1.02,(s1-s0-.18)/2.0)
    glass=kind not in {"service","opaque"}
    both=(kind!="opaque" and s1-s0>1.69)
    hinges=[(s0+.083,1),(s1-.083,-1)] if both else [(s0+.083,1)]
    for s,hand in hinges:
        hinge=p+d*s+n*(wall_depth-.045)
        along=direction(hinge,hinge+n-d*.08*hand)
        panel_h=height-.13
        g.run(hinge,along,0,.047,-.027,.028,z0+.022,z0+panel_h,"frame")
        g.run(hinge,along,leaf_width-.067,leaf_width,-.026,.028,z0+.022,z0+panel_h,"frame")
        g.run(hinge,along,.037,leaf_width-.050,-.029,.028,z0+.022,z0+.10,"frame")
        g.run(hinge,along,.037,leaf_width-.050,-.029,.028,z0+panel_h-.065,z0+panel_h,"frame")
        g.run(hinge,along,.040,leaf_width-.060,-.009,.010,z0+.101,z0+panel_h-.065,
              "glass" if glass else "cabinet")
        for h in [.33,1.92]:
            if h<panel_h-.15:
                g.cylinder(*hinge,z0+h,z0+h+.075,.028,"metal",12)
        grip=hinge+along*(leaf_width-.16)
        gn=vec((-along[1],along[0]))
        g.rod((*(grip+gn*.060),z0+.90),(*(grip+gn*.060),z0+1.18),.021,"metal")
        for z in [z0+.93,z0+1.14]:
            g.rod((*grip,z),(*(grip+gn*.06),z),.016,"metal")
    if finish:
        g.run(p,d,s0-.035,s1+.035,-.077,.033,z0-.065,z0,"stone")
        g.run(p,d,s0-.101,s1+.101,-.080,.02,z1,z1+.116,"beam")
    return g


def public_portal(p,d,s0,s1,z0,z1,kind,wall_depth):
    """Recessed double-leaf entrance, with working gap, glazing stops and bolted hardware."""
    frame, fittings=Geometry(),Geometry()
    inward=vec((-d[1],d[0]))
    north=kind=="entry"
    jamb=.115
    side_width=.387 if north else .306
    transom=z1-(.381 if north else .351)
    face_depth=.041
    hinge_depth=.213
    a,b=s0+jamb,s1-jamb
    pivots=(a+side_width,b-side_width)
    casings=((s0-.064,s0+.086),(s1-.086,s1+.064))
    for near,far in casings:
        frame.run(p,d,near,far,-.093,-.018,z0-.014,z1+.091,"stone")
        frame.run(p,d,near+.022,far-.022,-.018,face_depth+.018,z0,z1+.034,"reveal")
    frame.run(p,d,s0-.067,s1+.067,-.093,-.016,z1+.024,z1+.105,"stone")
    # Exposed inner and outer returns are part of the solid jamb profile.
    for far_a,far_b in ((s0,a),(b,s1)):
        frame.run(p,d,far_a,far_b,face_depth,wall_depth-.022,z0,z1,"frame")
        frame.run(p,d,far_a+.025,far_b-.025,wall_depth-.024,wall_depth+.021,z0+.028,z1-.024,"metal")
    for gate in pivots:
        frame.run(p,d,gate-.052,gate+.052,.083,.290,z0+.012,transom-.025,"frame")
        frame.run(p,d,gate-.029,gate+.029,.052,.083,z0+.036,transom-.025,"metal")
    frame.run(p,d,a,b,face_depth,wall_depth-.020,z1-.088,z1,"frame")
    frame.run(p,d,a,b,.069,.285,transom-.028,transom+.049,"frame")
    for sa,sb in ((a,pivots[0]-.052),(pivots[1]+.052,b)):
        frame.run(p,d,sa,sb,.080,.285,z0+.003,z0+.091,"frame")
        frame.run(p,d,sa+.011,sb-.008,.166,.183,z0+.092,transom-.030,"glass")
        frame.run(p,d,sa,sb,.110,.201,z0+1.009,z0+1.056,"metal")
    for sx in pivots:
        frame.run(p,d,sx-.025,sx+.025,.102,.268,transom+.049,z1-.087,"frame")
    lite_spans=(a,pivots[0]-.025,pivots[0]+.025,pivots[1]-.025,pivots[1]+.025,b)
    for sa,sb in zip(lite_spans[::2],lite_spans[1::2]):
        frame.run(p,d,sa+.010,sb-.010,.164,.181,transom+.056,z1-.091,"glass")
    frame.run(p,d,s0-.024,s1+.024,-.112,.342,z0-.048,z0+.008,"stone")
    frame.run(p,d,a,b,.019,.039,z0+.007,z0+.014,"metal")
    for strip in (.094,.114,.134):
        frame.run(p,d,a+.011,b-.011,strip,strip+.007,z0+.007,z0+.011,"metal")

    leaves=[]
    width=(pivots[1]-pivots[0])*.5-.045
    angles=(66.,77.) if north else (58.,70.)
    for i,(s,hand) in enumerate(zip(pivots,(1,-1))):
        hinge=p+d*s+inward*hinge_depth
        swing=math.radians(angles[i])
        along=d*(math.cos(swing)*hand)+inward*math.sin(swing)
        across=vec((-along[1],along[0]))
        top=transom-.063
        g=Geometry()
        # Two stiles and the bottom protection rail leave a fully glazed center.
        for xa,xb in ((.021,.084),(width-.092,width)):
            g.run(hinge,along,xa,xb,-.036,.036,z0+.028,top,"frame")
        g.run(hinge,along,.084,width-.092,-.036,.036,z0+.028,z0+.205,"frame")
        g.run(hinge,along,.084,width-.092,-.034,.034,top-.070,top,"frame")
        g.run(hinge,along,.084,width-.092,-.015,.015,z0+.205,top-.070,"glass")
        g.run(hinge,along,.084,width-.092,-.038,.038,z0+.976,z0+1.043,"metal")
        for sign in (-1,1):
            lo,hi=sorted((sign*.038,sign*.048))
            g.run(hinge,along,.086,width-.093,lo,hi,z0+.052,z0+.187,"stainless")
        leaves.append(g)

        for h in (.245,1.067,top-z0-.198):
            zz=z0+h
            pivot=hinge+along*.011
            fittings.cylinder(*pivot,zz-.057,zz+.058,.025,"metal",14)
            fittings.cylinder(*pivot,zz+.058,zz+.074,.020,"stainless",12)
            fittings.run(hinge,along,.033,.119,-.039,-.029,zz-.052,zz+.050,"metal")
            fittings.run(p,d,s-.032,s+.034,hinge_depth-.045,hinge_depth-.019,zz-.062,zz+.068,"metal")

        grip=hinge+along*(width-.115)
        for sense in (-1,1):
            bar=grip+across*(sense*.112)
            for hz in (.928,1.313):
                foot=grip+across*(sense*.037)
                fittings.rod((*foot,z0+hz),(*bar,z0+hz),.018,"metal")
            fittings.rod((*bar,z0+.891),(*bar,z0+1.352),.024,"stainless")
        fittings.run(hinge,along,width-.107,width-.019,-.042,-.036,z0+.903,z0+1.036,"stainless")
        fittings.run(hinge,along,width-.010,width+.002,-.022,.022,z0+.942,z0+.988,"metal")
        fittings.run(hinge,along,.142,.421,-.052,.040,top-.137,top-.063,"metal")
        arm=hinge+along*.301
        elbow=hinge+along*.212+inward*.131
        header=p+d*(s+.203*hand)+inward*.176
        fittings.rod((*arm,top-.070),(*elbow,top-.043),.014,"stainless")
        fittings.rod((*elbow,top-.043),(*header,transom-.036),.014,"stainless")
    return frame, leaves, fittings


def miter(ring,i,width):
    a=vec(ring[i])
    before=direction(ring[i-1],a)
    after=direction(a,ring[(i+1)%len(ring)])
    b=a+vec((-before[1],before[0]))*width
    c=a+vec((-after[1],after[0]))*width
    if abs(product(before,after))<1e-5:
        return c
    return b+before*(product(c-b,after)/product(before,after))


def segment_wall(p,d,length,z0,z1,depth,openings,miter0=None,miter1=None):
    g=Geometry()
    n=vec((-d[1],d[0]))

    def block(a,b,start,end):
        q0,q1=p+d*a,p+d*b
        u0=miter0 if abs(a)<1e-6 and miter0 is not None else q0+n*depth
        u1=miter1 if abs(b-length)<1e-6 and miter1 is not None else q1+n*depth
        g.poly([q0,q1,u1,u0],start,end,"plaster")

    station=0.
    for a,b,base,top,kind in openings:
        block(station,a,z0,z1)
        block(a,b,z0,z0+base)
        block(a,b,z0+top,z1)
        station=b
    block(station,length,z0,z1)
    return g


def outer_walls(project):
    for lv,roof in (("L1","L2"),("L2","L3"),("L3","L3_roof")):
        z,zt=project.z[lv],project.z[roof]-.23
        ring=project.plan["high_uv" if lv=="L3" else "shell_uv"]
        # The L1 and L2 list is indexed against the individually read outer edges.
        faces=project.plan["facade_bays"][lv]
        for i,(a,b) in enumerate(zip(ring,ring[1:]+ring[:1])):
            point=vec(a)
            d=direction(a,b)
            length=float(np.linalg.norm(vec(b)-point))
            openings=faces.get(str(i),[])
            thick=.31 if lv=="L3" else .345
            side=direction_name(a,b)
            wall=segment_wall(point,d,length,z,zt,thick,openings,
                              miter(ring,i,thick),miter(ring,(i+1)%len(ring),thick))
            source=(PLAN,AIR,INF) if side in {"west","north"} else (PLAN,INF)
            state="photo_estimated" if side in {"west","north"} else "inferred"
            project.add(f"{lv}.outer.wall.{i+1:02d}",wall,"wall",GROUP_SHELL,
                        source=source,state=state,walk="obstacle",level=lv,side=side)
            details=Geometry()
            # The large white lintel string courses are read separately on north and west.
            for s0,s1,zz0,zz1,kind in openings:
                pad=.045 if side!="south" else .012
                if kind in {"window","clerestory","ribbon"}:
                    key="window"
                    mesh=finish_window(point,d,s0,s1,z+zz0,z+zz1,kind)
                elif lv=="L1" and ((i==0 and kind=="entry") or (i==12 and kind=="side_entry")):
                    base_id=f"{lv}.outer.door.{i+1:02d}.{s0:.2f}"
                    frame,leaves,fittings=public_portal(point,d,s0,s1,z+zz0,z+zz1,kind,thick)
                    door_params=dict(source=source,state="inferred",walk="obstacle",level=lv,side=side)
                    project.add(base_id,frame,"door",GROUP_SHELL,**door_params)
                    for leaf_no,leaf in enumerate(leaves,1):
                        project.add(f"{base_id}.leaf.{leaf_no}",leaf,"door",GROUP_SHELL,**door_params)
                    project.add(f"{base_id}.hardware",fittings,"door",GROUP_SHELL,**door_params)
                    continue
                else:
                    key="door"
                    mesh=hinged_portal(point,d,s0,s1,z+zz0,z+zz1,kind,thick)
                project.add(f"{lv}.outer.{key}.{i+1:02d}.{s0:.2f}",mesh,key,GROUP_SHELL,
                            source=source,state=state,walk="obstacle",level=lv,side=side)
                if kind=="ribbon" and side in {"west","north"}:
                    details.run(point,d,s0-pad,s1+pad,-.145,-.011,z+zz1+.064,z+zz1+.147,"beam")
                    details.run(point,d,s0-pad,s1+pad,-.161,-.009,z+zz0-.103,z+zz0-.064,"beam")
            if details.faces:
                project.add(f"{lv}.outer.drip.{i+1:02d}",details,"trim",GROUP_SHELL,
                            source=source,state=state,level=lv,side=side)


def well_walls(project):
    ring=project.plan["void_uv"]
    for lv,end in (("L1","L2"),("L2","L3")):
        z,top=project.z[lv],project.z[end]
        for i,(a,b) in enumerate(zip(ring,ring[1:]+ring[:1])):
            p=vec(b)
            d=direction(b,a)
            length=math.dist(a,b)
            openings=[]
            if i in (0,2):
                openings=[(.72,length-.71,1.08,2.74,"ribbon")]
            if i==1:
                openings=[(.91,3.18,1.08,2.63,"window"),(5.02,8.15,1.08,2.63,"window")]
            if i==3:
                openings=[(.75,3.54,1.04,2.68,"window"),(5.2,8.64,1.04,2.68,"window")]
            if lv=="L1" and i==2:
                mid=length*.53
                openings=[(mid-.60,mid+.60,0,2.36,"service")]
            g=segment_wall(p,d,length,z,top-.236,.21,openings)
            group=f"357 · {lv} partitions"
            project.add(f"{lv}.well.wall.{i}",g,"wall",group,source=(PLAN,INF),walk="obstacle",level=lv,cut="well")
            for a0,b0,base,head,kind in openings:
                g=(finish_window(p,d,a0,b0,z+base,z+head,kind) if kind!="service"
                    else hinged_portal(p,d,a0,b0,z+base,z+head,kind,.21))
                project.add(f"{lv}.well.opening.{i}.{a0:.2f}",g,"door" if kind=="service" else "window",
                            group,source=(PLAN,INF),walk="obstacle",level=lv,cut="well")


def perimeter_band(project,key,poly,outer,inner,z0,z1,mat,lv,**params):
    g=Geometry()
    area=poly.buffer(outer,join_style="mitre").difference(poly.buffer(-inner,join_style="mitre"))
    g.prism(area,z0,z1,mat)
    project.add(key,g,"trim",GROUP_ROOF,level=lv,**params)


def floor_and_roof(project):
    z=project.z
    shell,well=project.shell,project.well
    full=shell.difference(well)
    base=Geometry()
    base.prism(full,z["L1"]-2.90,z["L1"]-.233,"tile")
    project.add("continuous.footing",base,"foundation",GROUP_SHELL,source=(PLAN,LAND,INF),anchor=1)
    for name,poly in [
        ("L1",full),("L2",full.difference(STAIR_OPEN)),
        ("L3",project.high.difference(STAIR_OPEN))]:
        floor=Geometry()
        floor.prism(poly,z[name]-.233,z[name],"floor")
        floor.prism(poly.buffer(-.033,join_style="mitre"),z[name]-.264,z[name]-.234,"ceiling")
        project.add(f"{name}.deck",floor,"floor",f"357 · {name} floor",source=(PLAN,INF),walk="support",level=name,anchor=0)
    perimeter_band(project,"plinth.shallow.skirting",shell,.030,.065,z["L1"]-1.07,z["L1"]-.41,
                   "stone","L1",source=(PLAN,AIR,INF))
    perimeter_band(project,"L2.white.slab.edge",shell,.085,.067,z["L2"]-.226,z["L2"]+.053,
                   "beam","L2",source=(PLAN,AIR,INF),state="photo_estimated")
    perimeter_band(project,"two.storey.roof.fascia",shell,.086,.077,z["L3"]-.233,z["L3"]+.051,
                   "beam","ROOF",source=(PLAN,AIR,INF),state="photo_estimated")
    g=Geometry()
    low=full.difference(project.high)
    g.prism(low,z["L3"]-.233,z["L3"],"roof")
    project.add("two.storey.roof.structure",g,"roof",GROUP_ROOF,source=(PLAN,AIR),state="photo_estimated",walk="support",level="ROOF",anchor=1)
    gr=Geometry()
    roof=Polygon(project.plan["high_roof_uv"])
    gr.prism(roof,z["L3_roof"]-.232,z["L3_roof"],"roof")
    project.add("three.storey.notched.roof.structure",gr,"roof",GROUP_ROOF,source=(PLAN,AIR),state="photo_estimated",walk="support",level="ROOF",anchor=2)
    perimeter_band(project,"three.storey.drain.fascia",roof,.063,.10,z["L3_roof"]-.21,z["L3_roof"]+.039,
                   "beam","ROOF",source=(PLAN,AIR),state="photo_estimated")
    perimeter_band(project,"three.storey.solid.parapet",roof,.017,.219,z["L3_roof"],23.65,
                   "reveal","ROOF",source=(PLAN,AIR),state="photo_estimated",walk="obstacle")
    perimeter_band(project,"three.storey.parapet.cap",roof,.046,.240,23.65,z["L3_parapet"],
                   "deep","ROOF",source=(PLAN,AIR),state="photo_estimated")
    perimeter_band(project,"two.storey.solid.parapet",shell,.019,.192,z["L3"]+.02,20.44,
                   "plaster","ROOF",source=(PLAN,AIR,INF),walk="obstacle")
    perimeter_band(project,"two.storey.parapet.cap",shell,.048,.222,20.44,20.535,
                   "beam","ROOF",source=(PLAN,AIR,INF))
    g=Geometry()
    rim=well.buffer(.205,join_style="mitre").difference(well)
    g.prism(rim.difference(project.high.buffer(.035)),z["L3"],20.53,"beam")
    project.add("open.airwell.water.upstand",g,"roof",GROUP_ROOF,source=(PLAN,INF),walk="obstacle",level="ROOF")
    g=Geometry()
    g.prism(well,z["L1"]-.59,z["L1"]-.012,"paving")
    project.add("airwell.floor.open.to.sky",g,"site","357 · L1 floor",source=(PLAN,INF),walk="support",level="L1")
    drains=Geometry()
    for i in range(12):
        yy=16.37+i*.042
        drains.box(25.05,yy,28.64,yy+.022,z["L1"]-.012,z["L1"]+.016,"metal")
    project.add("airwell.grated.drain",drains,"equipment","357 · L1 floor",source=(PLAN,INF),level="L1")

    roof_fittings(project)


def roof_fittings(project):
    for name,x,y,z,w,h in [
        ("lower.east.makeup",35.4,-1.7,19.7,3.04,1.65),
        ("lower.south.exhaust",35.7,23.6,19.7,3.4,2.0),
        ("upper.notch.exhaust",20.9,5.0,22.93,2.12,1.47),
    ]:
        g=Geometry()
        g.box(x-.17,y-.19,x+w+.17,y+h+.19,z,z+.145,"stone")
        g.box(x,y,x+w,y+h,z+.145,z+.94,"stainless")
        g.box(x-.035,y-.034,x+w+.04,y+h+.034,z+.94,z+1.02,"metal")
        for k in range(9):
            zz=z+.27+k*.066
            g.box(x+.10,y-.017,x+w-.10,y+.008,zz,zz+.021,"frame")
        for x1 in [x+w*.26,x+w*.72]:
            g.cylinder(x1,y+h*.50,z+1.02,z+1.11,min(w,h)*.285,"frame",23)
            g.cylinder(x1,y+h*.50,z+1.11,z+1.138,min(w,h)*.245,"stainless",23)
            for angle in np.linspace(0,2*math.pi,8,endpoint=False):
                r=min(w,h)*.207
                a=(x1+r*math.cos(angle),y+h*.5+r*math.sin(angle),z+1.159)
                g.rod((x1,y+h*.5,z+1.145),a,.017,"metal",8)
        project.add(f"roof.{name}",g,"equipment",GROUP_ROOF,source=(AIR,VENTILATION,INF),walk="obstacle",level="ROOF")
    g=Geometry()
    # Downpipes are carried by brackets on the short east returns, away from the 353 seam.
    for x,y,top in [(46.83,-4.39,19.76),(46.22,35.61,19.77),(30.98,-.19,22.94)]:
        g.cylinder(x,y,11.39,top,.058,"metal",14)
        for z in np.arange(12.27,top-1,2.25):
            g.box(x-.172,y-.096,x+.065,y+.096,z,z+.052,"frame")
    project.add("roof.downpipes.with.brackets",g,"equipment",GROUP_ROOF,source=(AIR,PLAN,INF),level="ROOF")


def stairs(project):
    for low,high in (("L1","L2"),("L2","L3")):
        z0,z1=project.z[low],project.z[high]
        step=(z1-z0)/22
        g=Geometry()
        rails=Geometry()
        path=[]
        centers=((STAIR_A[0]+STAIR_A[1])/2,(STAIR_B[0]+STAIR_B[1])/2)
        path.extend([(centers[0],STAIR_START-.71,z0),(centers[0],STAIR_START-.055,z0)])
        for flight,span in enumerate((STAIR_A,STAIR_B)):
            for idx in range(11):
                a=STAIR_START+idx*.274 if flight==0 else STAIR_CENTER-(idx+1)*.274
                zz=z0+step*(1+flight*11+idx)
                g.box(span[0],a,span[1],a+.274,zz-.26,zz,"stone")
                # The side rails remain outside the clearance cylinder.
                if idx%2==0:
                    for x in [span[0]+.045,span[1]-.045]:
                        yy=a+.12
                        rails.cylinder(x,yy,zz,zz+.92,.026,"metal",10)
                path.append((centers[flight],a+.137,zz))
            if flight==0:
                zz=z0+11*step
                g.box(5.25,STAIR_CENTER,8.80,STAIR_LANDING+.015,zz-.29,zz,"stone")
                path.extend([(centers[0],9.56,zz),(centers[1],9.56,zz)])
            for x in [span[0]+.046,span[1]-.046]:
                start_y=STAIR_START+.11 if flight==0 else STAIR_CENTER-.11
                end_y=STAIR_CENTER-.13 if flight==0 else STAIR_START+.13
                start_z=z0+step*(1+flight*11)+.91
                end_z=z0+step*(11+flight*11)+.91
                rails.rod((x,start_y,start_z),(x,end_y,end_z),.031,"metal")
        exit_v=5.35 if high=="L3" else 5.06
        path.extend([(centers[1],STAIR_START-.19,z1),(centers[1],exit_v,z1),(11.86,exit_v,z1)])
        project.add(f"{low}.to.{high}.dogleg.treads",g,"stair",GROUP_STAIR,
                    source=(PLAN,INF),walk="support",level=low,anchor=1)
        project.add(f"{low}.to.{high}.handrails",rails,"railing",GROUP_STAIR,
                    source=(PLAN,INF),walk="obstacle",level=low)
        project.route(f"{low}_dogleg_to_{high}",high,path,.20)
    g=Geometry()
    for z in (project.z["L2"],project.z["L3"]):
        for u in (4.99,9.04):
            g.rod((u,5.78,z+1.05),(u,10.62,z+1.05),.028,"metal")
            for v in np.linspace(5.78,10.62,9):
                g.cylinder(u,v,z,z+1.05,.019,"metal",10)
        g.rod((4.99,10.62,z+1.05),(9.04,10.62,z+1.05),.028,"metal")
        for u in np.linspace(4.99,9.04,9):
            g.cylinder(u,10.62,z,z+1.05,.019,"metal",10)
    project.add("stair.upper.landing.guards",g,"railing",GROUP_STAIR,walk="obstacle",level="STAIR")


def build_shell(project):
    floor_and_roof(project)
    outer_walls(project)
    well_walls(project)
    stairs(project)

