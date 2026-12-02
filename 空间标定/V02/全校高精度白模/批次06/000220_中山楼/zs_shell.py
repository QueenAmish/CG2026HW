"""Current three-arch front, measured C-wall outline, flat wings and clock tower."""

from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from zs_common import (EAST_WALL, FRONT_REFS, L1, LEVELS, N_DOOR_U, NORTH_WALL, PORTAL_CENTRE, PORTAL_END,
                       PORTAL_HI, PORTAL_LO, ROOF_REFS, SIDE_REFS, SOUTH_WALL, S_DOOR_U, TOP, Z,
                       add_box, axis_rect, cuboid, ellipse, face_strip, loft, pieces, prism, projected_wall,
                       slope_slab, tube, turned)


THK=.43
MAIN_CROWN=38.18
Z_FOUND=14.87
PORTAL_ARCHES=((-4.29,1.94,19.87,21.61),(PORTAL_CENTRE,3.12,19.95,22.19),(8.26,1.94,19.87,21.61))


def arched(center,radius,bottom,spring,cap,segments=40):
    corners=[(center+radius*math.cos(a),spring+(cap-spring)*math.sin(a)) for a in np.linspace(0,math.pi,segments+1)]
    return Polygon([(center-radius,bottom),(center+radius,bottom),*corners])


def inward(a,b,body):
    t=np.asarray(b)-np.asarray(a)
    t/=np.linalg.norm(t)
    n=np.array([-t[1],t[0]])
    mid=(np.asarray(a)+b)*.5
    if not body.contains(Point(mid+n*.07)):
        n=-n
    return n


def line_facade(hall,key,a,b,tag,apertures,refs,top):
    dx=np.asarray(b)-a
    size=float(np.linalg.norm(dx))
    if size<.18:
        return
    inward_normal=inward(a,b,hall.footprint)
    wall=hall.component(key,"wall",refs,state="photo_estimated",walk="obstacle",group=f"facade_{tag}")
    trim=hall.component(key+".cornices_and_pilasters","wall_trim",refs,state="photo_estimated",group=f"facade_{tag}")
    win=hall.component(key+".window_frames_and_glass","window",refs,state="photo_estimated",group=f"facade_{tag}_glass")
    holes=unary_union([x[0] for x in apertures])
    wall_outline=box(0.,Z_FOUND,size,top-.119)
    base=box(0.,Z_FOUND,size,L1+8.15)
    for material,poly in (("lining_cut",base),("wall",wall_outline.difference(base))):
        projected_wall(wall,material,poly.difference(holes),a,b,0.,THK,inward_normal)
    for z0,z1,depth,tone in ((L1-.39,L1+.16,.15,"stone"),(L1+7.82,L1+8.10,.163,"trim"),
                             (31.603,31.815,.162,"fine"),(34.99,35.12,.139,"trim"),(top-.52,top-.31,.207,"canopy"),
                             (top-.21,top+.02,.274,"trim")):
        if z0>=top or (tag.startswith("court") and z0>31.5 and z1<top-.30):
            continue
        layer=box(-.005,z0,size+.005,z1).difference(holes)
        projected_wall(trim,tone,layer,a,b,-depth,.031,inward_normal)
    for aperture,kind in apertures:
        left,lo,right,hi=aperture.bounds
        if kind=="door":
            opening=aperture.buffer(.055,join_style=2).difference(aperture)
            projected_wall(trim,"trim",opening,a,b,-.075,.15,inward_normal)
            for q in (left+.038,right-.043):
                projected_wall(trim,"metal",box(q-.032,lo+.014,q+.032,hi-.08),a,b,-.024,.065,inward_normal)
            architrave=box(left+.02,hi-.089,right-.02,hi-.017)
            projected_wall(trim,"metal",architrave,a,b,-.022,.078,inward_normal)
            if tag in {"north","south"}:
                fan=box(left+.098,hi-.359,right-.091,hi-.083)
                projected_wall(win,"glass",fan,a,b,.214,.246,inward_normal)
                projected_wall(win,"metal",fan.buffer(.026).difference(fan),a,b,.16,.273,inward_normal)
                projected_wall(win,"metal",box(left+.143,lo+.083,left+.184,hi-.361),a,b,.378,1.290,inward_normal)
                projected_wall(win,"glass",box(left+.154,lo+.133,left+.173,hi-.401),a,b,.451,1.220,inward_normal)
                projected_wall(win,"metal",box(left+.143,lo+.081,left+.184,lo+.142),a,b,.460,1.230,inward_normal)
            hall.doors.append(dict(id=key+f".door.{(left+right)*.5:.3f}",boundary_start=list(a),
                                  local_xy=(np.asarray(a)+dx/size*(left+right)*.5).tolist(),
                                  clear_width_m=right-left,clear_height_m=hi-lo,source_state="inferred_exact_hardware"))
            continue
        glass=aperture.buffer(-.075,join_style=2)
        if glass.is_empty:
            continue
        frame=aperture.buffer(.091,join_style=2).difference(glass)
        projected_wall(win,"trim" if kind in {"arch","tall_arch"} else "stone",frame,a,b,-.086,.127,inward_normal)
        projected_wall(win,"glass",glass,a,b,.132,.153,inward_normal)
        parts=5 if kind=="tall_arch" else 4 if right-left>=1.85 else 3
        for v in np.linspace(left,right,parts+1)[1:-1]:
            bar=glass.intersection(box(v-.029,lo,v+.029,hi+.005))
            projected_wall(win,"metal",bar,a,b,.056,.131,inward_normal)
        nHoriz=4 if kind=="tall_arch" else 2
        for h in np.linspace(lo,hi,nHoriz+1)[1:-1]:
            bar=glass.intersection(box(left,h-.037,right,h+.037))
            projected_wall(win,"metal",bar,a,b,.053,.131,inward_normal)
        if kind=="louver":
            slit=glass.intersection(box(left+.049,lo+.052,right-.049,lo+.495))
            projected_wall(win,"shadow",slit,a,b,.119,.155,inward_normal)
            for h in np.linspace(lo+.08,lo+.463,6):
                projected_wall(win,"metal",box(left+.052,h-.024,right-.053,h+.025),a,b,.008,.078,inward_normal)
        if kind!="tall_arch":
            projected_wall(win,"stone",box(left-.14,lo-.16,right+.14,lo+.019),a,b,-.243,.26,inward_normal)


def main_east(hall,vertices):
    p0=np.asarray(vertices[7]);p1=np.asarray(vertices[5])
    diff=p1-p0;unit=diff/np.linalg.norm(diff)
    width=float(np.linalg.norm(diff))
    to_s=lambda v:float((np.array([EAST_WALL,v])-p0)@unit)
    atr=[]
    for centre,half,_,__ in PORTAL_ARCHES:
        s=to_s(centre)
        atr.append((box(s-half*.73,L1-.021,s+half*.73,L1+3.03),"door"))
    sides=[PORTAL_CENTRE+d*v for d in (-1,1) for v in (6.52,10.27,14.10,18.01,24.65)]
    for level,z in LEVELS.items():
        n=int(level[1:])
        if n==7:
            continue
        for y in sides:
            if n<3 and abs(y-PORTAL_CENTRE)<9.70:
                continue
            c=to_s(y)
            half=1.06 if abs(y-PORTAL_CENTRE)<21. else 1.44
            lo,hi=z+.512,z+2.91
            if n==6:
                atr.append((arched(c,half,lo,hi-.49,hi),"arch"))
            else:
                atr.append((box(c-half,lo,c+half,hi),"louver"))
    high=to_s(PORTAL_CENTRE)
    atr.append((arched(high,2.98,27.01,34.57,37.53),"tall_arch"))
    line_facade(hall,"shell.east.main",p0,p1,"east",atr,FRONT_REFS,MAIN_CROWN)
    apron=hall.component("shell.east.white_orders_and_panels","pilaster",FRONT_REFS,state="photo_estimated",group="facade_east")
    n=inward(p0,p1,hall.footprint)
    for v in (-27.82,-21.08,-15.93,-12.19,-8.37,-2.19,6.22,12.43,16.14,20.03,24.63,31.64):
        s=to_s(v)
        lo=L1+8.08 if abs(v-PORTAL_CENTRE)<8.9 else L1+.07
        if abs(v-PORTAL_CENTRE)<5.:
            lo=22.38
        projected_wall(apron,"wall",box(s-.256,lo,s+.256,MAIN_CROWN-.60),p0,p1,-.22,.055,n)
        for z,d in ((lo+.02,.263),(MAIN_CROWN-.88,.27)):
            projected_wall(apron,"trim",box(s-.315,z,s+.315,z+.18),p0,p1,-d,.047,n)
    for c,d in zip(np.linspace(2.,width-2.,50),np.linspace(2.,width-2.,50)[1:]):
        projected_wall(apron,"trim",box(c+.01,MAIN_CROWN-.453,c+.278,MAIN_CROWN-.312),p0,p1,-.226,-.015,n)
    paint=hall.component("shell.east.upper_terrace_balustrade","rail",FRONT_REFS,state="photo_estimated",group="facade_east")
    for va,vb in ((-24.43,-3.31),(7.42,29.58)):
        s0,s1=to_s(va),to_s(vb)
        zz=LEVELS["L7"]
        for z0,z1 in ((zz-.101,zz+.099),(zz+.94,zz+1.048)):
            projected_wall(paint,"fine",box(s0,z0,s1,z1),p0,p1,-.174,.182,n)
        for s in np.arange(s0+.245,s1-.23,.255):
            xy=p0+unit*s+n*.025
            paint("trim",turned(float(xy[0]),float(xy[1]),((zz+.087,.068),(zz+.17,.072),(zz+.25,.044),(zz+.46,.056),
                           (zz+.686,.041),(zz+.808,.060),(zz+.927,.074)),12))
        for s in np.linspace(s0,s1,6):
            projected_wall(paint,"wall",box(s-.176,zz-.052,s+.176,zz+1.025),p0,p1,-.18,.20,n)
    recess=hall.component("shell.east.recessed_L7_windows","window",FRONT_REFS,state="photo_estimated",group="facade_east_glass")
    for va,vb in ((-22.85,-3.35),(7.55,27.71)):
        for c,d in zip(np.linspace(va,vb,9),np.linspace(va,vb,9)[1:]):
            add_box(recess,"wall",23.63,c,24.01,d,LEVELS["L7"]-.09,LEVELS["L7"]+.65,.014)
            add_box(recess,"wall",23.63,c,24.01,d,TOP-.58,TOP-.03,.014)
            add_box(recess,"glass",23.78,c+.065,23.805,d-.064,LEVELS["L7"]+.64,TOP-.548,.004)
            for y in (c+.08,(c+d)*.5,d-.078):
                add_box(recess,"metal",23.79,y-.035,23.998,y+.035,LEVELS["L7"]+.61,TOP-.535,.009)
    hall.anchor("shell.east.main",8)


def side_shell(hall,vtx):
    for k,(a,b) in enumerate(zip(vtx,vtx[1:])):
        if k in (5,6):
            continue
        a=np.asarray(a);b=np.asarray(b)
        t=(b-a)/np.linalg.norm(b-a)
        n=inward(a,b,hall.footprint)
        width=float(np.linalg.norm(b-a))
        is_long=abs(t[0])>.77
        if is_long:
            tag="north" if n[1]<-.5 else "south"
            tag=tag if abs(a[1])>27.5 else "court_"+tag
        else:
            tag="west" if n[0]>.5 else "return"
            tag="court_west" if n[0]>.5 and a[0]>-20 else tag
        hi=(Z["roof_south_flat_candidate"] if ((a[1]+b[1])*.5)<-9.6 else Z["roof_north_flat_candidate"] if ((a[1]+b[1])*.5)>21.1 else TOP)
        count=max(2,int(width/4.65))
        ticks=np.linspace(1.73,width-1.73,count)
        door_center=None
        if tag in {"north","south"}:
            door_center=float((np.array([N_DOOR_U if tag=="north" else S_DOOR_U,float(a[1])])-a)@t)
        arr=[]
        for level,z in LEVELS.items():
            idx=int(level[1:])
            for c in ticks:
                if door_center is not None and idx==1 and abs(c-door_center)<2.52:
                    continue
                half=min(1.36,width*.17) if tag.startswith("court") else min(1.17,width*.12)
                if c-half<.26 or c+half>width-.25:
                    continue
                base=z+.74 if idx>2 else z+.49
                roof=min(z+2.86,hi-.3)
                if idx==6 and tag in {"north","south","west"}:
                    arr.append((arched(float(c),half,base,roof-.37,roof),"arch"))
                else:
                    arr.append((box(c-half,base,c+half,roof),"louver" if idx<6 and is_long else "rect"))
        if door_center is not None:
            w=1.52 if tag=="north" else 1.09
            arr.append((box(door_center-w,L1-.043,door_center+w,L1+2.62),"door"))
        line_facade(hall,f"shell.{tag}.{k:02}",a,b,tag,arr,SIDE_REFS,hi)


def doorway_arch_trim(put,pos,centre,half,spring,cap,depth):
    outer=arched(centre,half+.157,L1-.06,spring,cap+.127)
    inner=arched(centre,half,L1-.08,spring,cap)
    face_strip(put,"fine","x",pos,outer.difference(inner),depth)
    strip=outer.buffer(.056,join_style=2).difference(outer)
    face_strip(put,"trim","x",pos+.098,strip,.082)
    add_box(put,"trim",pos-.052,centre-.104,pos+.173,centre+.105,cap+.099,cap+.262,.014)


def portal(hall):
    front=PORTAL_END
    low=PORTAL_LO;high=PORTAL_HI
    opening=unary_union([arched(y,w,L1-.046,s,h) for y,w,s,h in PORTAL_ARCHES])
    put=hall.component("portal.front.triple_arch_structure","wall",FRONT_REFS,state="photo_estimated",walk="obstacle",group="portal")
    face_strip(put,"wall","x",front-.05,box(low,L1-.38,high,25.28).difference(opening),.42)
    for side in (low,high):
        add_box(put,"wall",EAST_WALL-.01,side-.143,front+.18,side+.147,L1-.20,25.13,.017)
    pediment=hall.component("portal.moulded_pediment_and_soffit","roof_edge",FRONT_REFS,state="photo_estimated",group="portal")
    cap=Polygon([(low-.23,25.14),(high+.23,25.14),(high+.23,25.43),(PORTAL_CENTRE,26.18),(low-.23,25.42)])
    face_strip(pediment,"trim","x",front+.024,cap,.649)
    body=Polygon([(low+.41,25.27),(high-.41,25.27),(PORTAL_CENTRE,25.871)])
    face_strip(pediment,"wall","x",front+.375,body,.115)
    add_box(pediment,"fine",EAST_WALL-.055,low-.26,front+.33,high+.23,25.095,25.43,.039)
    for h in (22.41,22.53,24.98):
        add_box(pediment,"trim",front-.38,low-.205,front+.40,high+.208,h-.057,h+.057,.016)
    niche=hall.component("portal.stone_archivolts_and_ionic_columns","column",FRONT_REFS,state="photo_estimated",walk="obstacle",group="portal")
    for cy,half,spring,cap in PORTAL_ARCHES:
        doorway_arch_trim(niche,front+.187,cy,half,spring,cap,.15)
    glazing=hall.component("portal.front.recessed_glazed_leaves_and_fanlights","window",FRONT_REFS,
                           state="photo_estimated",walk="obstacle",group="facade_east_glass")
    glassplane=front-.268
    for i,(cy,half,spring,cap) in enumerate(PORTAL_ARCHES):
        outline=arched(cy,half-.056,L1+.024,spring,cap-.071)
        transom=20.227 if i==1 else 19.812
        clear=1.37 if i==1 else .001
        door=box(cy-clear,L1-.05,cy+clear,transom-.09)
        glass=outline.difference(door)
        face_strip(glazing,"glass","x",glassplane,glass,.032)
        face_strip(glazing,"metal","x",glassplane+.012,outline.buffer(.062).difference(outline).intersection(
            box(cy-half-.059,L1+.022,cy+half+.059,cap+.015)),.098)
        for z,th in ((L1+.13,.085),(18.45,.053),(19.01,.062),(transom,.091),(spring+.32,.051)):
            face_strip(glazing,"metal","x",glassplane+.029,glass.intersection(box(cy-half,z-th,cy+half,z+th)),.076)
        for q in np.linspace(cy-half,cy+half,7)[1:-1]:
            # Recessed center sliding leaves are parked clear of the walk route.
            face_strip(glazing,"metal","x",glassplane+.033,glass.intersection(box(q-.033,L1+.075,q+.033,transom)),.083)
        if i==1:
            for sign in (-1.,1.):
                q=cy+sign*clear
                face_strip(glazing,"metal","x",glassplane+.057,box(q-.041,L1+.01,q+.041,transom),.10)
                glazing("metal",tube([(glassplane+.165,q+sign*.207,L1+.91),(glassplane+.165,q+sign*.207,L1+1.29)],.031,12))
        fan=[]
        for angle in np.linspace(.18,math.pi-.18,7):
            out=(cy+(half-.081)*math.cos(angle),spring+(cap-spring-.10)*math.sin(angle))
            fan.append(((glassplane+.071,cy,spring-.10),(glassplane+.071,*out)))
        for points in fan:
            glazing("metal",tube(list(points),.023,9))
    for y in (-6.49,-2.08,6.04,10.47):
        add_box(niche,"stone",front-.142,y-.48,front+.611,y+.48,L1-.019,L1+.253,.029)
        add_box(niche,"fine",front-.105,y-.413,front+.575,y+.414,L1+.251,L1+.359,.022)
        x=front+.235
        rings=[(L1+.35,.286),(L1+.42,.30),(L1+.53,.255),(L1+.62,.227),
               (19.65,.194),(19.781,.226),(19.91,.251),(20.014,.288)]
        niche("fine",turned(x,y,rings,30))
        add_box(niche,"trim",x-.33,y-.347,x+.33,y+.347,19.946,20.122,.027)
        for q in (-1.,1.):
            ring=[]
            for t in np.linspace(0,2.4*math.pi,35):
                rad=.125-.012*t
                ring.append((x+.343,y+q*(.204+rad*math.cos(t)),19.987+rad*math.sin(t)))
            niche("trim",tube(ring,.019,9))
    windows=hall.component("portal.upper_lights_and_window_wall","window",FRONT_REFS,state="photo_estimated",group="facade_east_glass")
    py=np.linspace(low+1.39,high-1.37,10)
    # The upper register is an inset glazed face with thick reveals and moulded stone sills.
    for a,b in zip(py,py[1:]):
        add_box(windows,"reveal",front-.218,a+.168,front+.205,b-.157,22.79,24.69,.028)
        add_box(windows,"glass",front+.184,a+.23,front+.206,b-.224,22.88,24.609,.006)
        for d in (a+.249,(a+b)*.5,b-.23):
            add_box(windows,"metal",front+.198,d-.024,front+.243,d+.024,22.869,24.647,.004)
        add_box(windows,"stone",front+.151,a+.155,front+.33,b-.146,22.762,22.842,.018)
    hall.anchor("portal.stone_archivolts_and_ionic_columns",0)


def roof(hall):
    roof=hall.component("roof.main.flat_three_wings","roof",ROOF_REFS,state="photo_estimated",group="roof")
    balcony_recess=unary_union([box(23.99,a,31.,b) for a,b in ((-20.12,-3.30),(7.40,22.19))])
    bound=hall.footprint.buffer(.28,join_style=2).difference(balcony_recess)
    bands=((box(-50,-45,35,-9.63),Z["roof_south_flat_candidate"]),(box(-50,-9.63,35,21.22),TOP),
           (box(-50,21.22,35,44),Z["roof_north_flat_candidate"]))
    edge=hall.component("roof.parapets_and_drainage_coping","roof_edge",ROOF_REFS,state="photo_estimated",group="roof")
    for box0,h in bands:
        patch=bound.intersection(box0)
        for g in pieces(patch):
            roof("roof",prism(g,h-.289,h))
        parapet=patch.difference(bound.buffer(-.439,join_style=2))
        for g in pieces(parapet):
            edge("wall",prism(g,h-.051,h+.64))
        cover=bound.buffer(.075,join_style=2).intersection(box0).difference(bound.buffer(-.470,join_style=2))
        for g in pieces(cover):
            edge("trim",prism(g,h+.61,h+.718))
    for y0,y1,h in ((-28.33,-20.18,42.57),(23.10,32.38,42.40)):
        poly=Polygon([(18.99,y0+.22),(23.31,y0),(25.16,y0+1.43),(25.31,y1-1.24),
                      (23.67,y1),(18.92,y1),(17.43,y1-1.55),(17.49,y0+1.56)])
        edge("wall",prism(poly,h-1.64,h-.65))
        edge("fine",prism(poly,h-.918,h-.38))
        edge("wall",prism(poly.buffer(.162,join_style=2),h-.50,h+.042))
        edge("trim",prism(poly.buffer(.311,join_style=2),h+.003,h+.151))
        edge("roof",prism(poly.buffer(.09,join_style=2),h+.151,h+.253))
    cuts=hall.component("roof.supported_shallow_service_housings","wall",ROOF_REFS,level="shell",state="inferred",group="roof")
    for i,(u,v,w,l,h) in enumerate(((-26.33,28.03,5.0,4.22,.64),(-18.42,-21.88,4.0,5.02,.58),(9.41,-20.81,4.71,4.0,.65),
            (10.03,26.98,3.60,5.43,.70),(11.19,5.92,3.4,5.24,.53))):
        zz=Z["roof_north_flat_candidate"] if v>21.2 else Z["roof_south_flat_candidate"] if v<-9.64 else TOP
        add_box(cuts,"wall",u-w*.5,v-l*.5,u+w*.5,v+l*.5,zz-.053,zz+h,.038)
        add_box(cuts,"trim",u-w*.5-.099,v-l*.5-.096,u+w*.5+.095,v+l*.5+.101,zz+h-.05,zz+h+.112,.025)
    hall.anchor("roof.main.flat_three_wings",5)


def corner_registers(hall):
    """Shallow folded end registers read separately from the frozen structural silhouette."""
    for key,lower,upper,middle,roof_z in (
        ("south",-28.35,-19.86,-22.67,42.56),
        ("north",22.68,32.26,26.63,42.39),
    ):
        refs=FRONT_REFS+ROOF_REFS
        wall=hall.component("shell.end_register."+key,"end_bay_cladding",refs,state="photo_estimated",group="facade_east")
        glass=hall.component("shell.end_bay_glazing."+key,"window",refs,state="photo_estimated",group="facade_east_glass")
        main=(lower+.59,upper-.62)
        depth=25.55
        holes=[]
        for level,z in LEVELS.items():
            n=int(level[1:])
            u=1.43 if n>=6 else 1.49
            lo,hi=z+.514,z+2.898
            holes.append(arched(middle,u,lo,hi-.52,hi) if n>=6 else box(middle-u,lo,middle+u,hi))
        body=box(main[0],L1-.171,main[1],roof_z-.21)
        low=body.intersection(box(lower,L1-.18,upper,L1+7.86))
        for panel,material in ((low,"lining_cut"),(body.difference(low),"wall")):
            face_strip(wall,material,"x",depth,panel.difference(unary_union(holes)),.319)
        for z,h,d in ((L1+.02,.14,.12),(L1+7.82,.284,.212),(31.63,.155,.179),(35.10,.133,.173),
                       (38.057,.248,.218),(roof_z-.35,.184,.25),(roof_z-.154,.150,.32)):
            face_strip(wall,"trim","x",depth+.08,box(main[0]-.17,z,main[1]+.14,z+h),d+.418)
        yz=Polygon([(24.879,lower),(depth+.128,main[0]),(depth+.125,main[0]+.11),(24.86,lower+.196)])
        wall("wall",prism(yz,L1-.151,roof_z-.09))
        yz=Polygon([(24.89,upper),(depth+.128,main[1]),(depth+.125,main[1]-.113),(24.87,upper-.197)])
        wall("wall",prism(yz,L1-.151,roof_z-.09))
        for h in holes:
            a,b,c,d=h.bounds
            frame=h.buffer(.064,join_style=2).difference(h.buffer(-.072,join_style=2))
            face_strip(glass,"trim","x",depth+.194,frame,.130)
            face_strip(glass,"glass","x",depth+.037,h.buffer(-.07),.028)
            for x in np.linspace(a,c,5)[1:-1]:
                face_strip(glass,"metal","x",depth+.133,h.intersection(box(x-.028,b,x+.027,d)),.055)
            for z in (b+.464,b+(d-b)*.58):
                face_strip(glass,"metal","x",depth+.13,h.intersection(box(a,z-.029,c,z+.030)),.051)
            face_strip(glass,"stone","x",depth+.179,box(a-.095,b-.140,c+.097,b+.018),.287)


def tower(hall):
    base=hall.component("tower.main_shaft_and_ledges","wall",ROOF_REFS+FRONT_REFS,state="photo_estimated",group="tower")
    trim=hall.component("tower.moulding_and_clock_badge","wall_trim",ROOF_REFS+FRONT_REFS,state="photo_estimated",group="tower")
    x0,y0,x1,y1=(16.96,-1.94,25.37,5.90)
    z0,z1=TOP-.15,52.70
    y=PORTAL_CENTRE
    pedestal=hall.component("tower.lower_front_pedestal_between_balconies","wall_trim",FRONT_REFS,
                            state="photo_estimated",group="tower")
    add_box(pedestal,"wall",21.48,y-4.52,x1+.152,y+4.52,37.62,41.22,.048)
    add_box(pedestal,"lining_cut",x1+.138,y-3.98,x1+.211,y+3.98,39.067,40.584,.028)
    for z,d in ((38.71,.227),(38.93,.17),(40.59,.191),(40.86,.254),(41.067,.290)):
        add_box(pedestal,"trim",x1-.013,y-4.57,x1+d,y+4.57,z,z+.134,.015)
    profile=box(y0,z0,y1,z1)
    openings=[arched(y,1.07,45.32,48.44,49.06),box(y-1.75,50.59,y-1.17,51.81),box(y+1.19,50.59,y+1.75,51.81)]
    face_strip(base,"wall","x",x1-.18,profile.difference(unary_union(openings)),.425)
    for g in openings:
        face_strip(trim,"trim","x",x1+.038,g.buffer(.075,join_style=2).difference(g.buffer(-.041)),.152)
        face_strip(trim,"glass","x",x1-.118,g.buffer(-.055),.028)
    for line in (y-.251,y+.251):
        add_box(trim,"metal",x1-.169,line-.019,x1-.112,line+.019,45.468,48.56,.002)
    for z in np.linspace(45.55,48.60,7):
        add_box(trim,"metal",x1-.161,y-1.00,x1-.105,y+1.0,float(z)-.025,float(z)+.025,.005)
    for vv in (y0,y1):
        add_box(base,"wall",x0,vv-.22,x1,vv+.21,z0,z1,.032)
    add_box(base,"wall",x0-.12,y0,x0+.318,y1,z0,z1,.027)
    for a0,b0,c0,d0,e0,f0 in ((x0-.31,y0-.24,x1+.29,y1+.243,z1-.04,z1+.235),
                               (x0-.52,y0-.38,x1+.49,y1+.38,z1+.195,z1+.548),
                               (x0-.31,y0-.22,x1+.30,y1+.24,z1+.523,z1+.693)):
        add_box(trim,"trim",a0,b0,c0,d0,e0,f0,.039)
    for cy in (y-2.81,y+2.81):
        add_box(trim,"fine",x1-.09,cy-.164,x1+.064,cy+.164,z0+.13,z1-.28,.018)
    for tx in np.linspace(y0+.24,y1-.21,28):
        add_box(trim,"canopy",x1+.27,float(tx)-.04,x1+.371,float(tx)+.039,z1+.117,z1+.238,.006)
    # Museum review geometry of the round school tablet; no fictitious mechanical clock.
    med=Point(y,49.41).buffer(.693,quad_segs=40)
    face_strip(trim,"stone","x",x1+.104,med,.150)
    face_strip(trim,"trim","x",x1+.208,med.difference(Point(y,49.41).buffer(.516,quad_segs=36)),.078)
    face_strip(trim,"fine","x",x1+.235,med.difference(Point(y,49.41).buffer(.628,quad_segs=36)),.038)
    badge=Polygon([(y-.39,49.22),(y-.39,49.35),(y-.293,49.35),(y-.293,49.46),(y-.141,49.46),
                  (y-.141,49.60),(y,49.69),(y+.141,49.60),(y+.141,49.46),(y+.293,49.46),
                  (y+.293,49.35),(y+.39,49.35),(y+.39,49.22)])
    halls=unary_union([arched(y+i*.175,.053,49.217,49.328,49.389,16) for i in (-1,0,1)])
    face_strip(trim,"trim","x",x1+.237,badge.difference(halls),.051)
    m=hall.component("tower.upper_square_pavilion_and_shallow_dome","roof",ROOF_REFS+FRONT_REFS,state="photo_estimated",group="tower")
    a,b,c,d=18.25,-.474,24.16,4.44
    lo,hi=53.36,55.48
    square=box(b,lo,d,hi)
    windows=unary_union([box(q-.286,lo+.318,q+.286,55.066) for q in (y-1.14,y+1.14)])
    face_strip(m,"wall","x",c,square.difference(windows),.333)
    for v in (b,d):
        add_box(m,"wall",a,v-.142,c,v+.142,lo,hi,.015)
    add_box(m,"wall",a-.165,b,a+.155,d,lo,hi,.015)
    face_strip(m,"glass","x",c-.081,windows,.025)
    face_strip(m,"metal","x",c+.021,windows.buffer(.062).difference(windows),.075)
    for q in (y-1.14,y+1.14):
        add_box(m,"trim",c-.075,q-.354,c+.185,q+.354,lo+.225,lo+.318,.023)
    m("trim",tube([(c+.181,y,lo+.258),(c+.181,y,54.977),(c+.181,y-.661,55.284)],.056,12))
    m("trim",tube([(c+.181,y,54.977),(c+.181,y+.661,55.284)],.056,12))
    add_box(m,"trim",a-.171,b-.165,c+.178,d+.163,55.42,55.69,.036)
    xi=(a+c)*.5
    dome=[ellipse(xi,y,h,rx,ry,48) for h,rx,ry in ((55.69,1.73,1.69),(55.829,1.68,1.633),(56.048,1.42,1.387),
          (56.28,1.044,.995),(56.469,.634,.62),(56.562,.169,.164),(56.58,.035,.035))]
    m("roof",loft(dome))
    for t in np.linspace(0,math.tau,17)[:-1]:
        pts=[(xi+rx*math.cos(t),y+ry*math.sin(t),h) for h,rx,ry in ((55.7,1.736,1.698),(55.835,1.685,1.639),
              (56.054,1.427,1.393),(56.286,1.052,.999),(56.477,.639,.628),(56.57,.175,.171))]
        m("metal",tube(pts,.013,9))
    hall.anchor("tower.upper_square_pavilion_and_shallow_dome",0)
    hall.anchor("tower.main_shaft_and_ledges",3)


def build_shell(hall):
    verts=list(hall.footprint.exterior.coords)
    main_east(hall,verts)
    side_shell(hall,verts)
    portal(hall)
    roof(hall)
    corner_registers(hall)
    tower(hall)
