"""Three independent roof systems, the eastern round portico and its lower ends."""

import math
import numpy as np
from shapely import Point, Polygon, box
from shapely.geometry.polygon import orient

from architecture import assemble_door, glazing_bay, level_refs, shell_segments
from design import (A101,A101_SHAPE,A_MAIN,A_REF,B_MAIN,B_REF,B_ROUND,B_SKY,C_MAIN,C_REF,C_ROUND,C_SKY,
                    ROOF,ROUND_ROOFS,Z,entry_arc,entry_surface,plate_band)
from kit import Plane, cube, eased, loft, polygons, prism, revolve, rod


def east_portico(reg):
    slab=reg.component("portico-vault-and-band","东向弧形钢混檐体与实际圆窗","roof","A3","Portico","photo_estimated",A_REF,"obstacle")
    frame=reg.component("portico-oculi","连续檐板圆孔窗与立体环框","window","A3","Portico","photo_estimated",A_REF)
    column=reg.component("portico-columns","东广阶上四根连续圆柱及柱座","column","A1","Portico","photo_estimated",A_REF,"obstacle")
    fascia=reg.component("portico-edges","弧檐封边、雨口和分缝","trim","A3","Portico","photo_estimated",A_REF)
    roof_plan=plate_band(lambda _:24.78,entry_arc)
    soffit=17.58
    slab("stone_light",prism(roof_plan,soffit,soffit+.27))
    slab("roof_shell",prism(plate_band(lambda _:25.0,lambda v:entry_arc(v)-.025),20.47,20.72))
    for i,y in enumerate((-13.25,-4.31,4.71,13.41)):
        x=entry_arc(y)-.79
        z=Z["A1"]
        profile=[
            (z-.019,.58),(z+.065,.58),(z+.14,.536),(z+.176,.493),
            (z+.22,.455),(z+.26,.446),(soffit-.29,.437),(soffit-.23,.452),
            (soffit-.15,.471),(soffit-.015,.449),(soffit+.01,.449)
        ]
        column("stone",revolve(x,y,profile=profile,n=48),True)
        for j in range(1,53):
            za=z+.28+j*(soffit-z-.53)/53
            column("mortar",revolve(x,y,[(za-.001,.438),(za+.002,.440)],48),True)
        slab("plaster",eased(24.86,y-.66,x+.56,y+.66,soffit+.055,soffit+.655,.041))
        fascia("stone_light",revolve(x-1.31,y+.02,[(soffit-.018,.113),(soffit+.007,.142)],18),True)

    # The curved outer head is assembled as adjacent panels with actual oculus openings.
    for i,(a,b) in enumerate(zip(np.linspace(-18.8,18.8,16)[:-1],np.linspace(-18.8,18.8,16)[1:])):
        pin=np.array([entry_arc(a),a])
        end=np.array([entry_arc(b),b])
        l=np.linalg.norm(end-pin)
        tangent=(end-pin)/l
        wall=Plane(pin,tangent,(-tangent[1],tangent[0]))
        rad=.335 if i not in (0,14) else .247
        m=l*.53
        z0=19.55
        cut=Point(m,z0).buffer(rad,quad_segs=16)
        slab("wall",wall.extrude(box(0.,17.82,l,20.51).difference(cut),-.005,.29))
        rp=Point(m,z0).buffer(rad+.072,quad_segs=19)
        ip=Point(m,z0).buffer(rad-.058,quad_segs=19)
        frame("stone_light",wall.extrude(rp.difference(ip),-.101,.058))
        frame("glass_matte",wall.extrude(ip,.168,.208))
        frame("metal",wall.block(m-.011,z0-rad+.058,m+.011,z0+rad-.058,.121,.19))
        for z in [17.96,18.30,18.60,18.88,20.19,20.43]:
            fascia("mortar",wall.block(.012,z-.004,l-.012,z+.004,-.02,-.004))
        fascia("stone_light",wall.block(0.,20.49,l,20.69,-.078,.101))
        fascia("stone",wall.block(0.,17.75,l,17.89,-.053,.098))
    for y in (-18.8,18.8):
        slab("wall",cube(24.88,y-.018,entry_arc(y)-.045,y+.23,17.73,20.50))
    # Short outfacing concrete frames and sloped cheek at the upper approach.
    for y in (-13.9,-3.9,6.25,16.75):
        end=16.76+math.sin(y*.11)*.38
        slab("stone",eased(24.91,y-.22,25.31,y+.22,20.71,23.48,.023))
        slab("stone_light",eased(25.01,y-.20,27.66,y+.20,23.10,23.49,.031))
        slab("stone",eased(27.30,y-.20,27.66,y+.20,20.68,23.37,.023))
    for v in (-19.57,19.08):
        q=Plane((24.92,v),(1.,0.),(0.,-1. if v>0 else 1.))
        g=Polygon([(0.,20.73),(5.05,20.72),(2.95,22.25),(.02,23.16)])
        slab("stone_light",q.extrude(g,0,.24))


def round_ends(reg):
    for wing,plan,wall_reference in [("B",B_ROUND,B_REF),("C",C_ROUND,C_REF)]:
        level=wing+"1"; z=Z[level]
        zr=ROUND_ROOFS[wing]
        if wing=="B":
            plan=plan.difference(A101_SHAPE.buffer(-.012,join_style=2))
        loose=reg.component(f"{wing}-round-floor",f"{wing} 圆端室内实底板","floor",level,level,"inferred",("FS-04","FS-32"),"both")
        loose("floor",prism(plan,z-.29,z))
        ext=reg.component(f"{wing}-round-walls",f"{wing} 圆端低体弧墙及外门洞","wall",level,level,"photo_estimated",("FS-03","FS-04","FS-32"),"obstacle")
        trim=reg.component(f"{wing}-round-joinery",f"{wing} 圆端实窗框、侧门及石勒脚","window",level,level,"photo_estimated",wall_reference,"both")
        door_port=None
        for start,end,length,p in shell_segments(plan):
            mid=(np.array(start)+end)*.5
            if abs(start[0]-14.74)<.03 and abs(end[0]-14.74)<.03:
                continue
            if wing=="B" and A101_SHAPE.boundary.distance(Point(*mid))<.035:
                continue
            edge=abs(p.u[0])>.13
            gate=(wing=="B" and mid[0]>32.4 and mid[1]>-36 and length>2.65 and p.u[1]>.50)
            gate=gate or (wing=="C" and mid[0]>34.3 and mid[1]>33.0 and mid[1]<36.1 and length>2.30)
            door=gate and door_port is None
            if door:
                opening=local_round_door(length,z)
                assemble_door(trim,p,length*.5,1.92,z,.31,2.37,True,True)
                door_port={"point":p.xyz(length*.5,z),"inward":p.d}
            else:
                lower=z+(.45 if wing=="C" else .64)
                upper=z+(2.03 if wing=="C" else 1.24)
                l=.24
                r=length-l
                if r-l>.43 and (mid[0]>22 or edge):
                    opening=box(l,lower,r,upper)
                    glazing_bay(trim,p,l,r,True,lower,upper,.31,max(1,int(length/.8)))
                else:
                    opening=Polygon()
            shape=box(0.,z-.20,length,zr).difference(opening)
            ext("wall",p.extrude(shape,0,.31))
            if length>1.0:
                trim("stone",p.block(.004,zr-.17,length-.004,zr-.068,-.079,.014))
            for h in np.arange(z+.25,zr-.28,.28):
                if not door and (opening.is_empty or not (opening.bounds[1]<h<opening.bounds[3])):
                    trim("mortar",p.block(.007,h-.003,length-.007,h+.003,-.011,.001))
        if door_port is None:
            raise ValueError(f"No controlled external round end opening {wing}")
        cover=reg.component(f"{wing}-round-roof",f"{wing} 连体圆端封顶、坡缘与低顶接缝","roof",level,f"Roof {wing} lower","photo_estimated",("FS-03","FS-04","FS-32"))
        cover("roof_shell",prism(plan.buffer(.14,quad_segs=12),zr-.28,zr+.14))
        cover("stone",prism(plan.buffer(.18).difference(plan.buffer(-.18)),zr+.13,zr+.25))
        yield wing,door_port


def local_round_door(le,z):
    return box(le*.5-.96,z-.027,le*.5+.96,z+2.38)


def glass_sky(add,opening,z):
    if opening.is_empty:
        return
    minx,miny,maxx,maxy=opening.bounds
    if maxx-minx<1.5 or maxy-miny<.95:
        return
    center=(maxy+miny)*.5
    width=(maxy-miny)*.5
    xx=np.linspace(minx,maxx,round((maxx-minx)/1.26)+1)
    yy=np.linspace(miny,maxy,19)

    def top(y):
        return z+.25+.83*math.sqrt(max(0.,1.-((y-center)/width)**2))

    for x in xx:
        points=[(x,y,top(y)+.035) for y in yy]
        add("metal",rod(points,.033,9),True)
    for y in [miny,(miny+center)*.5,center,(maxy+center)*.5,maxy]:
        add("metal",rod([(minx,y,top(y)+.039),(maxx,y,top(y)+.039)],.031,9),True)
    for a,b in zip(xx[:-1],xx[1:]):
        if b-a<.04:
            continue
        for l,r in zip(yy[:-1],yy[1:]):
            x0=a+.012;x1=b-.012
            vr=[(x0,l,top(l)),(x1,l,top(l)),(x1,r,top(r)),(x0,r,top(r))]
            add("sky-glass",loft([[(x,y,t-.037) for x,y,t in vr],vr]))
    for y in (miny,maxy):
        add("stone",eased(minx-.1,y-.12,maxx+.1,y+.12,z-.14,z+.254,.035))
    # End glazing fully closes both low roofs.
    for x in (minx,maxx):
        ring=[(x,y,top(y)) for y in yy]
        p=Plane((x,miny),(0.,1.),(1.,0.))
        shape=Polygon([(0.,z+.13),(maxy-miny,z+.13)]+[(y-miny,h) for _,y,h in ring[::-1]])
        add("sky-glass",p.extrude(shape,-.018,.018))


def mech(ac,x,y,z,w,depth,kind):
    ac("stone",eased(x-w*.56,y-depth*.53,x+w*.56,y+depth*.53,z,z+.21,.03))
    for t in (-1,1):
        u=x+t*w*.33
        ac("metal",cube(u-.064,y-depth*.42,u+.064,y+depth*.42,z+.21,z+.31))
    if kind=="axial":
        ac("equipment",eased(x-w*.50,y-depth*.50,x+w*.50,y+depth*.50,z+.28,z+.91,.064))
        ac("metal",revolve(x,y,[(z+.91,.39*depth),(z+.95,.40*depth)],29),True)
        for i in range(9):
            a=(i-4)*.071*depth
            extent=math.sqrt(max(0.,(.37*depth)**2-a*a))
            ac("joinery",cube(x+a-.006,y-extent,x+a+.006,y+extent,z+.95,z+.96))
        for k in range(7):
            za=z+.36+k*.061
            ac("metal",cube(x-w*.45,y-depth*.51,x+w*.45,y-depth*.50,za,za+.022))
    else:
        ac("equipment",loft([[(x-w*.29,y-depth*.30,z+.25),(x+w*.29,y-depth*.30,z+.25),
                              (x+w*.29,y+depth*.30,z+.25),(x-w*.29,y+depth*.30,z+.25)],
                             [(x-w*.29,y-depth*.30,z+.8),(x+w*.29,y-depth*.30,z+.8),
                              (x+w*.29,y+depth*.30,z+.8),(x-w*.29,y+depth*.30,z+.8)],
                             [(x-w*.47,y-depth*.48,z+1.09),(x+w*.47,y-depth*.48,z+1.09),
                              (x+w*.47,y+depth*.48,z+1.09),(x-w*.47,y+depth*.48,z+1.09)]]))
        ac("metal",eased(x-w*.50,y-depth*.50,x+w*.50,y+depth*.50,z+1.08,z+1.18,.023))


def main_roofs(reg):
    for name,plan,slit,refs in [("A",A_MAIN,Polygon(),A_REF),("B",B_MAIN,B_SKY,B_REF),("C",C_MAIN,C_SKY,C_REF)]:
        z=ROOF[name]
        group=f"Roof {name}"
        top=reg.component(f"{name}-roof-primary",f"{name} 独立防水屋面、女儿墙和检修路","roof","",group,"photo_estimated",refs)
        border=plan.buffer(.17,join_style=2)
        sheet=border.difference(slit)
        top("roof_shell",prism(sheet,z-.26,z+.165))
        rim=border.difference(plan.buffer(-.24,join_style=2))
        top("stone",prism(rim,z+.15,z+.99))
        top("roof_trim",prism(border.buffer(.058).difference(plan.buffer(-.295,join_style=2)),z+.975,z+1.047))
        for ly,v in enumerate(np.arange(plan.bounds[1]+.66,plan.bounds[3]-.4,.64)):
            for q in polygons(sheet.intersection(box(plan.bounds[0]+.41,v-.014,plan.bounds[2]-.3,v+.014))):
                top("roof_edge",prism(q,z+.166,z+.178))
        if not slit.is_empty:
            rafters=reg.component(f"{name}-skylight",f"{name} 纵天光断面、玻璃节点与扣缝","roof","",group,"photo_estimated",refs)
            glass_sky(rafters,slit,z+.021)
        units=reg.component(f"{name}-roof-equipment",f"{name} 屋面机组、风帽与平台","equipment","",group,"inferred",refs)
        if name=="A":
            mech(units,19.1,-13.35,z+.165,2.42,1.38,"axial")
            mech(units,18.9,14.0,z+.165,1.45,1.02,"stack")
        else:
            mids=[-30.1,-17.90] if name=="B" else [18.8,28.56]
            for j,y in enumerate(mids):
                for k,x in enumerate(np.arange(-29.4,10.96,2.72)):
                    depth=1.26+(j*.13)
                    if not plan.buffer(-1.).covers(Point(x,y)):
                        continue
                    if Point(x,y).distance(slit)<1.05:
                        continue
                    mech(units,x,y,z+.165,1.31 if k%3 else 1.57,depth,"axial" if (k+j)%4 else "stack")
                a=-29.7;b=10.59
                if plan.buffer(-.52).covers(Point(a,y-.86)) and plan.buffer(-.52).covers(Point(b,y-.86)):
                    units("metal",rod([(a,y-.86,z+.34),(b,y-.86,z+.34)],.11,12),True)
                    for x in np.linspace(a,b,8):
                        units("stone",cube(x-.11,y-.96,x+.11,y-.75,z+.16,z+.28))
            rear_x=11.67
            rear_y=(-28.1 if name=="B" else 31.5)
            housing=box(rear_x-.92,rear_y-1.34,rear_x+1.13,rear_y+1.30)
            if plan.contains(housing):
                units("wall",prism(housing,z+.114,z+1.94))
                units("stone_light",prism(housing.buffer(.105),z+1.94,z+2.07))
                for dx in np.linspace(-.74,.74,9):
                    units("metal",cube(rear_x+dx-.044,rear_y-1.361,rear_x+dx+.043,rear_y-1.33,z+.79,z+1.43))
