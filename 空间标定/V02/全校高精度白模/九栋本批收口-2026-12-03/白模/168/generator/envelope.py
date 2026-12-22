"""Editable apartment walls, fenestration, apartment balconies and split roofs."""
import math
from mathutils import Vector

from geom import Assembly,contains,rectangle,round_ring,signed_area
from layout import UPPER168,LOW_EW_GALLERY168,LOW_SHAFTS168


def solve_edge(a,b):
    length=math.dist(a,b)
    ux,uy=(b[0]-a[0])/length,(b[1]-a[1])/length
    def at(u,v,z):
        return a[0]+ux*u-uy*v,a[1]+uy*u+ux*v,z
    return length,(ux,uy),at


def resolve_facade(rings,units):
    result={}
    for spec in units:
        if not spec.balcony:
            continue
        c=spec.aperture()
        align=spec.outward
        choices=[]
        for i,ring in enumerate(rings):
            for j,(a,b) in enumerate(zip(ring,ring[1:]+ring[:1])):
                length,uv,at=solve_edge(a,b)
                if uv[1]*align[0]-uv[0]*align[1]<.83:
                    continue
                dxy=c[0]-a[0],c[1]-a[1]
                t=dxy[0]*uv[0]+dxy[1]*uv[1]
                v=dxy[1]*uv[0]-dxy[0]*uv[1]
                if 1.18<t<length-1.18 and abs(v)<.74:
                    choices.append((abs(v),i,j,t,at(*[t,0,0])[:2]))
        if not choices:
            raise ValueError(f"Balcony wall is outside the authored plan {spec.id} {c}")
        _,i,j,u,xy=min(choices)
        result[spec.id]=(i,j,u,xy,(rings[i][j],rings[i][(j+1)%len(rings[i])]))
    return result


def wall(P,g,key,a,b,z,top,opening_list,source,*,depth=.334,material="masonry",outdoors=True):
    length,uv,project=solve_edge(a,b)
    core,trim,panes,leaf=Assembly(),Assembly(),Assembly(),Assembly()
    end=0.
    for index,(p,q,h0,h1,kind) in enumerate(sorted(opening_list),1):
        if p<end-1e-4 or q>length+.0002:
            raise ValueError(f"Wall openings overlap {key} {p},{q},{end},{length}")
        low,high=z+h0,z+h1
        core.box((end,0,z,p,depth,top),material)
        core.box((p,0,z,q,depth,low),material)
        core.box((p,0,high,q,depth,top),material)
        end=q
        if kind=="gap":
            continue
        P.openings.append({"wall":key,"open_id":index,"kind":kind,
                           "a":project(p,0,low),"b":project(q,0,high),"depth":depth,
                           "inward":(-uv[1],uv[0]),"outdoors":outdoors})
        center=depth*.65
        f=.044 if kind=="window" else .051
        for u in (p,q-f):
            trim.box((u,center-.044,low,u+f,center+.063,high),"aluminum")
            trim.box((u+.006,center-.053,low+.009,u+f-.006,center-.044,high-.010),"seal")
        for h in ((low,high-f) if kind=="window" else (high-f,)):
            trim.box((p+f,center-.044,h,q-f,center+.063,h+f),"aluminum")
        if kind=="window":
            n=3 if q-p>=1.7 else 2
            w=(q-p-2*f)/n
            for j in range(n):
                lo=p+f+w*j
                hi=lo+w
                if j:
                    trim.box((lo-.019,center-.043,low+f,lo+.020,center+.069,high-f),"aluminum")
                split=high-.36
                blocks=((low+f,split-.02),(split+.027,high-f)) if high-low>1.15 else ((low+f,high-f),)
                if len(blocks)==2:
                    trim.box((lo+.019,center-.045,split-.020,hi-.019,center+.067,split+.020),"aluminum")
                for m,t in blocks:
                    trim.box((lo+.018,center+.040,m,lo+.039,center+.076,t),"aluminum")
                    trim.box((hi-.041,center+.040,m,hi-.017,center+.076,t),"aluminum")
                    panes.box((lo+.036,center+.056,m+.014,hi-.035,center+.068,t-.014),"glass")
            if outdoors:
                trim.box((p-.035,-.098,low-.039,q+.035,depth+.045,low+.014),"precast")
                trim.box((p-.022,-.089,high+.018,q+.022,.036,high+.066),"precast")
                trim.box((p-.036,-.095,low-.037,q+.036,-.071,low-.019),"seal")
        elif kind in {"balcony","entry"}:
            # A full-width structural opening with partially retracted side leaves.
            side=(q-p)*.24
            for u,v in ((p+.052,p+side),(q-side,q-.053)):
                trim.box((u,center+.068,low+.036,u+.031,center+.102,high-.068),"aluminum")
                trim.box((v-.034,center+.069,low+.036,v,center+.102,high-.068),"aluminum")
                trim.box((u,center+.068,low+.036,v,center+.10,low+.071),"aluminum")
                trim.box((u,center+.068,high-.09,v,center+.10,high-.056),"aluminum")
                panes.box((u+.029,center+.079,low+.065,v-.027,center+.095,high-.087),"door_glass")
                leaf.pipe(((v-.043,center+.101,z+.78),(v-.043,center+.147,z+.82),
                           (v-.044,center+.147,z+1.13),(v-.044,center+.102,z+1.17)),.013,"metal",8)
            trim.box((p+.049,center-.095,z-.025,q-.049,center+.163,z+.003),"granite")
        else:
            hinge=p+.070
            deep=center+.084
            width=min(q-p-.142,.95)
            leaf.fillet((hinge-.015,center-.012,z+.031,hinge+.024,deep+width,high-.060),"laminate",.016)
            for t in (.16,.93,1.77):
                leaf.pipe(((hinge+.027,center-.007,z+t),(hinge+.027,center-.007,z+t+.081)),.013,"metal",8)
            for side in (-1,1):
                x=hinge+.03*side
                leaf.pipe(((x,deep+width-.135,z+.99),(x+.055*side,deep+width-.135,z+.99),
                           (x+.055*side,deep+width-.248,z+.992)),.011,"metal",8)
    core.box((end,0,z,length,depth,top),material)
    P.emit(key,g,core,"wall",warp=project,walk="obstacle",source=source)
    P.emit(key+"_sash_reveal_and_threshold",g,trim,"window_frame",warp=project,walk="obstacle",source=source)
    P.emit(key+"_actual_glazing",g,panes,"window",warp=project,walk="obstacle",source=source)
    P.emit(key+"_door_hinge_and_pull",g,leaf,"door",warp=project,walk="obstacle",source=source)


def balcony(P,g,s,k,edge,j,u,z,top,project,*,northwest_photo_bay=False):
    floor,skeleton,inner,drain=Assembly(),Assembly(),Assembly(),Assembly()
    width=3.78 if s.number=="168" else 3.50
    dep=1.92 if northwest_photo_bay else (1.56 if s.number=="168" else 1.43)
    corner_radius=.34 if northwest_photo_bay else .185
    corner_segments=7 if northwest_photo_bay else 5
    z_floor=z-.014
    a,b=u-width/2,u+width/2
    pts=round_ring(a,-dep,b,.053,corner_radius,corner_segments)
    floor.loft([[(x,y,z_floor-.192) for x,y in pts],[(x,y,z_floor) for x,y in pts]],"precast")
    lip=round_ring(a-.007,-dep-.019,b+.007,.032,corner_radius,corner_segments)
    floor.loft([[(x,y,z_floor-.16) for x,y in lip],[(x,y,z_floor-.018) for x,y in lip]],"cream")
    guard_y=-dep+.072
    ceiling=top+.224 if k<s.levels else top+.233
    for t in (a+.229,b-.229):
        skeleton.beam((t,guard_y+.075,z_floor-.069),(t,.062,z_floor-.069),.148,.211,"precast")
        skeleton.box((t-.061,guard_y+.084,z_floor-.366,t+.061,.077,z_floor-.089),"precast")
        if s.number=="168":
            # The shallow bow projects from a continuous pale concrete frame.
            skeleton.fillet((t-.114,guard_y+.034,z_floor,t+.117,guard_y+.296,ceiling),"cream",.036)
            skeleton.fillet((t-.119,guard_y+.019,z_floor-.041,t+.123,guard_y+.305,z_floor+.095),"precast",.025)
    if s.number=="168":
        upper=round_ring(a-.024,-dep-.014,b+.024,.104,corner_radius+.034,corner_segments)
        skeleton.loft([[(x,y,ceiling-.165) for x,y in upper],[(x,y,ceiling-.005) for x,y in upper]],"cream")
    rail=[(a+.123,-.09),(a+.123,guard_y+corner_radius-.033),
          (a+.179,guard_y+.087),(a+.283,guard_y+.011),
          (b-.283,guard_y+.011),(b-.179,guard_y+.087),
          (b-.125,guard_y+corner_radius-.033),(b-.125,-.088)] if northwest_photo_bay else [
          (a+.123,-.09),(a+.123,guard_y+.151),(a+.239,guard_y+.011),
          (b-.238,guard_y+.011),(b-.125,guard_y+.151),(b-.125,-.088)]
    for p,q in zip(rail,rail[1:]):
        skeleton.beam((*p,z_floor+.956),(*q,z_floor+.956),.046,.055,"aluminum")
        skeleton.beam((*p,z_floor+.31),(*q,z_floor+.31),.032,.043,"metal")
        n=max(2,math.ceil(math.dist(p,q)/.16))
        for j in range(n):
            t=j/(n-1)
            x=p[0]*(1-t)+q[0]*t
            y=p[1]*(1-t)+q[1]*t
            skeleton.pipe(((x,y,z_floor+.008),(x,y,z_floor+.945)),.014 if j%3 else .019,"metal",8)
        for point in (p,q):
            skeleton.shoe(*point,z_floor,.073,.073)
    for x in (a+.52,b-.51):
        inner.pipe(((x,-.19,z_floor+1.84),(x,-.19,z_floor+2.40)),.019,"metal",8)
    inner.pipe(((a+.51,-.19,z_floor+1.86),(b-.52,-.19,z_floor+1.86)),.023,"aluminum",12)
    drain.pipe(((a+.453,guard_y+.205,z_floor-.025),(a+.453,guard_y+.204,z_floor+.002)),.064,"seal",12)
    drain.box((a+.418,guard_y+.173,z_floor+.001,a+.489,guard_y+.236,z_floor+.007),"aluminum")
    rid=f"L{k}_{edge}_balcony"
    slug=f"L{k}_{edge}"
    source=(s.source+"-FIT",s.source+"-VIDEO")
    if northwest_photo_bay:
        source+=("D168-QA-NW-2024","D168-QA-NW-DESIGN")
    P.emit(slug+"_projecting_rounded_slab",g,floor,"balcony_floor",warp=project,
           room=rid,walk="support",source=source,anchor=(k in (2,8)))
    P.emit(slug+"_slab_bearing_and_rounded_guard",g,skeleton,"railing",warp=project,
           room=rid,walk="obstacle",source=source)
    P.emit(slug+"_clothes_rail",g,inner,"equipment",warp=project,room=rid,source=source)
    P.emit(slug+"_physical_deck_drain",g,drain,"equipment",warp=project,room=rid,source=source)
    return {"id":rid,"level":f"L{k}","name":"阳台","use":"balcony","state":"inferred",
            "source_ids":list(source),
            "fixture_ids":[slug+e for e in ("_projecting_rounded_slab","_slab_bearing_and_rounded_guard",
                                             "_clothes_rail","_physical_deck_drain")]}


def envelope(P,g,s,k,rings,z,top,units):
    sockets=resolve_facade(rings,units)
    homes=[]
    for i,ring in enumerate(rings):
        for j,(a,b) in enumerate(zip(ring,ring[1:]+ring[:1])):
            length,uv,point=solve_edge(a,b)
            if length<.1:
                continue
            west_shoulder=s.number=="168" and abs(a[0])<.07 and abs(b[0])<.07 and uv[1]<-.99
            west_north_wing=(s.number=="168" and max(abs(a[0]-9.22),abs(b[0]-9.22))<.07
                             and uv[1]<-.99 and a[1]>31.8)
            found=[]
            for spec in units:
                if spec.id in sockets and sockets[spec.id][:2]==(i,j):
                    u=sockets[spec.id][2]
                    found.append((u-1.02,u+1.02,0,2.29,"balcony"))
                    homes.append(balcony(P,g,s,k,spec.id,j,u,z,top,point,
                                         northwest_photo_bay=s.number=="168" and spec.id in {"WN4","WSH4"}))
            if k==1:
                x,y=s.entry
                axis=(x-a[0])*uv[0]+(y-a[1])*uv[1]
                side=(y-a[1])*uv[0]-(x-a[0])*uv[1]
                if abs(side)<.072 and 2.07<axis<length-2.07 and uv[0]>.8:
                    found.append((axis-1.73,axis+1.73,0,2.58,"entry"))
            # Small window openings are interrupted by the actual unit balcony bays.
            count=max(1,round(length/(3.11 if s.number=="168" else 3.46)))
            for k0 in range(count):
                x=(k0+.5)*length/count
                size=min(2.02,length/count-.51)
                # The wide red-masonry plates sit between aperture groups on 168.
                if west_shoulder:
                    # The blank masonry field starts at the outside north corner.
                    opaque=x<.45*length
                elif west_north_wing:
                    opaque=point(x,0,0)[1]>23.20
                else:
                    opaque=s.number=="168" and length>11.7 and (
                        (abs(uv[1])>.83 and .37*length<x<.70*length) or
                        (abs(uv[0])>.86 and x<.16*length))
                if size>.58 and not opaque and all(x+size/2+.25<p or x-size/2-.25>q for p,q,*_ in found):
                    found.append((x-size/2,x+size/2,.87,2.52,"window"))
            name=f"L{k}_facade_{i+1}_{j+1:02}"
            sources=(s.source+"-VIDEO",s.source+"-DESIGN")
            if west_shoulder or west_north_wing:
                sources+=("D168-QA-NW-2024","D168-QA-NW-DESIGN")
            wall(P,g,name,a,b,z,top,found,sources,material="masonry" if k>1 else "granite")
            details=Assembly()
            if s.number=="168":
                if west_shoulder or west_north_wing:
                    # A continuous, lightly projecting slab edge on the photographed brickwork.
                    details.fillet((.004,-.158,top-.090,length-.006,.034,top+.077),"precast",.023)
                else:
                    details.box((.011,-.113,top-.070,length-.012,.036,top+.029),"coping")
                if length>7.0:
                    corners=(length-.27,) if west_shoulder else (() if west_north_wing else (.27,length-.27))
                    for loc in corners:
                        details.fillet((loc-.136,-.121,z,loc+.133,.012,top+.008),"precast",.018)
                    for p,q,h0,h1,kind in found:
                        if kind=="balcony":
                            for x in (p-.06,q+.06):
                                details.box((x-.056,-.107,z+.02,x+.058,.005,top+.009),"cream")
            else:
                details.box((.007,-.102,top-.037,length-.007,.041,top+.036),"precast")
                n=max(1,round(length/3.55))
                for ix in range(n+1):
                    u=min(length-.107,max(.108,ix*length/n))
                    if all(not (p-.095<u<q+.095) for p,q,*_ in found):
                        details.fillet((u-.121,-.295,z,u+.125,.023,top+.006),"cream",.018)
            P.emit(name+"_projecting_floor_belt_and_true_ribs",g,details,"pilaster",warp=point,
                   source=sources)
    return homes,sockets


def porch(P,g,s,z):
    x,y=s.entry
    heads,col,stairs=Assembly(),Assembly(),Assembly()
    for xx in (x-2.42,x+2.42):
        yy=y-.82
        col.fillet((xx-.202,yy-.201,z,xx+.202,yy+.201,z+.117),"granite",.029)
        col.fillet((xx-.163,yy-.162,z+.112,xx+.169,yy+.161,z+2.78),"precast",.028)
        col.box((xx-.195,yy-.219,z+2.743,xx+.198,yy+.220,z+2.848),"cream")
    heads.fillet((x-2.72,y-1.30,z+2.829,x+2.72,y+.24,z+3.066),"precast",.066)
    heads.box((x-2.606,y-1.269,z+2.789,x+2.602,y-1.065,z+2.882),"cream")
    for xx in (x-1.62,x,x+1.62):
        heads.fillet((xx-.327,y-.832,z+2.788,xx+.321,y-.659,z+2.837),"lamp",.019)
    P.emit("both_entrance_portico_columns_fixed_on_landings",g,col,"column",walk="obstacle",
           source=s.source+"-DESIGN",anchor=True)
    P.emit("entry_recess_flat_canopy_with_concrete_edges",g,heads,"canopy",source=s.source+"-DESIGN")


def top_perimeter(P,g,s,ring,tag,z,level=.67):
    a=Assembly()
    for p,q in zip(ring,ring[1:]+ring[:1]):
        if math.dist(p,q)<.16:
            continue
        a.beam((*p,z+level/2),(*q,z+level/2),.155,level,"cream")
        a.beam((*p,z+level+.025),(*q,z+level+.025),.239,.061,"precast")
    P.emit(tag,g,a,"roof_trim",source=(s.source+"-AIR",s.source+"-VIDEO"))


def roof(P,g,s):
    high=Assembly()
    tops=list(UPPER168) if s.number=="168" else [P.frame.ring]
    z=s.main_roof
    for i,outer in enumerate(tops):
        recess=[rectangle(*LOW_SHAFTS168[i])] if s.number=="168" else []
        high.slab(outer,recess,z-.227,z,"precast")
        if recess:
            hidden=Assembly()
            hidden.slab(recess[0],[],z-.57,z-.313,"gray")
            P.emit(f"upper_wing{i+1}_depressed_service_well_base",g,hidden,"roof",source=s.source+"-AIR")
            top_perimeter(P,g,s,recess[0],f"roof{i+1}_service_well_edge",z,.378)
        top_perimeter(P,g,s,outer,f"upper_roof{i+1}_coping",z,s.parapet)
    P.emit("main_roof_load_bearing_decks",g,high,"roof",source=(s.source+"-AIR",s.source+"-VIDEO"),
           anchor=True)
    if s.number=="168":
        deck=Assembly()
        low=s.z(s.center_end+1)
        for i,outer in enumerate(LOW_EW_GALLERY168):
            deck.slab(outer,[],low-.226,low,"precast")
            top_perimeter(P,g,s,outer,f"lower_deck_section{i+1}_coping",low,.63)
        P.emit("lower_bridge_and_shoulder_rooftop_plates",g,deck,"roof_deck",
               source=(s.source+"-AIR",s.source+"-VIDEO"),anchor=True)
        photo_sources=("D168-QA-NW-2024","D168-QA-NW-DESIGN")
        curb=Assembly()
        outer=rectangle(1.1,16.61,7.3,22.26)
        inner=rectangle(1.54,17.03,6.86,21.83)
        curb.slab(outer,[inner],low-.012,low+.28,"precast")
        inset=rectangle(2.04,17.50,6.36,21.34)
        curb.slab(inner,[inset],low-.009,low+.115,"granite")
        P.emit("west_shoulder_inset_rectangular_roof_curb",g,curb,"roof_equipment",
               source=photo_sources,anchor=True)
        upstand=Assembly()
        vx,vy=6.46,13.03
        upstand.fillet((vx-.39,vy-.38,low-.013,vx+.40,vy+.38,low+.21),"granite",.042)
        upstand.pipe(((vx,vy,low+.19),(vx,vy,low+1.13)),.151,"precast",16)
        upstand.pipe(((vx,vy,low+1.11),(vx,vy,low+1.20)),.181,"cream",16)
        P.emit("west_shoulder_observed_roof_upstand",g,upstand,"roof_equipment",
               source=photo_sources,anchor=True)
    if s.number=="168":
        terrace_step,joints=Assembly(),Assembly()
        for index,(x,y,a,b) in enumerate(((9.62,28.81,17.62,31.67),(50.56,28.77,58.82,31.66)),1):
            terrace_step.fillet((x,y,z-.004,a,b,z+.548),"precast",.051)
            terrace_step.fillet((x-.03,y-.03,z+.530,a+.03,b+.035,z+.602),"cream",.068)
            shelter=Assembly()
            bx=x+(a-x)*.51
            shelter.box((bx-1.113,b-1.940,z+.595,bx+1.112,b-.263,z+1.947),"masonry")
            shelter.fillet((bx-1.216,b-2.024,z+1.92,bx+1.208,b-.166,z+2.124),"precast",.036)
            # Finite parapet returns and a protected metal access gate.
            joints.box((x+.019,y+.018,z+.598,x+.174,b-.021,z+1.03),"cream")
            joints.box((x-.028,y+.016,z+1.022,x+.224,b-.017,z+1.094),"precast")
            joints.box((a-.177,y+.048,z+.597,a-.021,b-.041,z+1.029),"cream")
            for i in range(7):
                u=bx-.788+.238*i
                shelter.box((u,b-1.959,z+.944,u+.128,b-1.938,z+1.63),"aluminum")
            P.emit(f"fine_roof_step{index}_secondary_stairhead",g,shelter,"roof_equipment",
                   source=(s.source+"-AIR",s.source+"-DESIGN"),anchor=True)
        P.emit("two_north_wing_raised_rooftop_sectors",g,terrace_step,"roof_equipment",
               source=(s.source+"-AIR",s.source+"-VIDEO"))
        P.emit("covered_raised_sector_parapet_returns",g,joints,"roof_trim",source=s.source+"-DESIGN")
    for j,(x,y) in enumerate(((14.28,19.5),(53.42,19.52)) if s.number=="168" else ((6.6,23.06),(41.5,22.98)),1):
        box,gear=Assembly(),Assembly()
        photo_core=s.number=="168" and j==1
        half_width,half_depth,body=(2.20,1.51,2.28) if photo_core else (1.75,1.10,1.82)
        front=y-half_depth
        box.fillet((x-half_width-.13,front-.14,z,x+half_width+.14,y+half_depth+.15,z+.108),"granite",.046)
        box.box((x-half_width,front,z+.105,x+half_width,y+half_depth+.02,z+body),"masonry")
        box.fillet((x-half_width-.13,front-.12,z+body-.008,x+half_width+.11,y+half_depth+.13,z+body+.144),
                   "precast",.042)
        if photo_core:
            # A second, narrower roof level sits on the photographed high service volume.
            box.box((x-1.36,y-.59,z+body+.137,x+.89,y+.92,z+body+.68),"masonry")
            box.fillet((x-1.46,y-.71,z+body+.671,x+.99,y+1.02,z+body+.794),"precast",.033)
        for a in (x-.87,x+.89):
            gear.fillet((a-.373,front-.033,z+1.08,a+.37,front-.014,z+1.63),"aluminum",.019)
            for k in range(9):
                h=z+1.12+k*.050
                gear.box((a-.328,front-.054,h,a+.326,front-.032,h+.017),"seal")
        sources=(s.source+"-AIR","D168-QA-NW-2024","D168-QA-NW-DESIGN") if photo_core else s.source+"-AIR"
        P.emit(f"roof_access_service_caps_{j}",g,box,"roof_equipment",source=sources,anchor=True)
        P.emit(f"roof_access_service_caps_{j}_vent_louvers",g,gear,"equipment",source=s.source+"-DESIGN")

