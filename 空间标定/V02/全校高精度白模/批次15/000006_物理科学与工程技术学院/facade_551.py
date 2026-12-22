"""Editable wall grids, apertures, window groups and entrance details based on 551 photographs."""
from dataclasses import dataclass
import math

from data_551 import (FACE_NAMES, TOP_NAMES, PLAN, MAIN_PLAN, FLOORS, MAIN_EAVE,
                      WING_EAVE, WALL_DEPTH, FLOOR_HEIGHT, MAIN_ENTRY, NORTH_ENTRY,
                      FREEZE, SURVEY, PHOTO, SCOPE, PLATFORM, PROGRAM)
from geometry_551 import Face, MeshBuffer


@dataclass(frozen=True)
class Opening:
    left: float
    right: float
    bottom: float
    top: float
    style: str
    vents: bool = False

    @property
    def center(self):
        return .5*(self.left+self.right)


def doorway(center, width, z, height=2.23, style="door"):
    return Opening(center-width/2, center+width/2, z, z+height, style)


def wall_block(mesh, face, left, right, bottom, top, depth0, depth1, mat):
    """Add one solid façade block in the local s-z-depth frame."""
    if min(right-left, top-bottom, depth1-depth0) < 1e-6:
        return
    vertices = [face.p(s,z,d) for d in (depth0,depth1)
                for s,z in ((left,bottom),(right,bottom),(right,top),(left,top))]
    mesh.add(vertices, [(0,1,2,3),(7,6,5,4),(4,5,1,0),(5,6,2,1),(6,7,3,2),(7,4,0,3)], mat)


def panel(face, z0, z1, width, openings, material, corner=(0.,0.)):
    """Make both faces and geometric reveals of a wall from the same opening edges."""
    xs = sorted({0.,face.length, *(v for hole in openings for v in (hole.left,hole.right))})
    zs = sorted({z0,z1, *(v for hole in openings for v in (hole.bottom,hole.top))})
    nx, nz = len(xs)-1, len(zs)-1
    solid = set()
    for i in range(nx):
        for j in range(nz):
            s,z = (xs[i]+xs[i+1])/2, (zs[j]+zs[j+1])/2
            if not any(h.left<s<h.right and h.bottom<z<h.top for h in openings):
                solid.add((i,j))
    mesh = MeshBuffer()
    coords, lookup, polygons = [], {}, []
    def point(i,j,k):
        key = (i,j,k)
        if key not in lookup:
            s=xs[i]
            if k and i in (0,nx):
                s += corner[0 if i==0 else 1]
            lookup[key] = len(coords)
            coords.append(face.p(s,zs[j],k*width))
        return lookup[key]
    for i,j in sorted(solid):
        a,b,c,d = (point(i,j,0),point(i+1,j,0),point(i+1,j+1,0),point(i,j+1,0))
        e,f,g,h = (point(i,j,1),point(i+1,j,1),point(i+1,j+1,1),point(i,j+1,1))
        polygons.extend(((a,b,c,d),(h,g,f,e)))
        for neighbor, quad in (((i,j-1),(a,e,f,b)),((i+1,j),(b,f,g,c)),
                               ((i,j+1),(c,g,h,d)),((i-1,j),(d,h,e,a))):
            if neighbor not in solid:
                polygons.append(quad)
    mesh.add(coords,polygons,material)
    return mesh


def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]


def corner_shift(face, adjacent):
    delta=tuple(WALL_DEPTH*(adjacent.n[i]-face.n[i]) for i in range(2))
    denom=cross(face.u,adjacent.u)
    return cross(delta,adjacent.u)/denom if abs(denom)>.001 else 0.


def regular_places(length, count, margin):
    pitch=(length-2*margin)/(count-1) if count>1 else 0
    return [margin + i*pitch for i in range(count)]


def windows_at(name, length, level, z, door):
    if name=="south-main":
        centers=[1.82, *(5.24+i*4.04 for i in range(8)), length-1.88]
        ports=[(x,1.10 if i in {0,9} else 2.46,"narrow" if i in {0,9} else "main")
               for i,x in enumerate(centers)]
    elif name=="north-main":
        ports=[(x,1.57,"plain") for x in regular_places(length,13,1.65)]
    elif name in {"south-west-wing","south-east-wing","north-east-wing"}:
        ports=[(x,1.73,"wing") for x in regular_places(length,5,1.55)]
    elif name=="east-wing":
        ports=[(x,1.80 if i%4 else 1.32,"east") for i,x in enumerate(regular_places(length,9,1.62))]
    elif name=="west-wing":
        ports=[(x,1.66,"west") for x in regular_places(length,7,1.72)]
    elif "upper" in name:
        ports=[(x,1.32 if i in {1,4} else 1.60,"upper")
               for i,x in enumerate(regular_places(length,6,1.63))]
    else:
        ports=[(x,1.32,"return") for x in regular_places(length,2,1.35)]
    windows=[]
    for j,(x,w,style) in enumerate(ports):
        if door and door.left-.35<x+w/2 and x-w/2<door.right+.35:
            continue
        sill=.93 if style not in {"narrow","return"} else .86
        height=1.62 if style not in {"narrow","upper"} else 1.78
        if style=="wing":
            sill,height=.81,1.92
        windows.append(Opening(x-w/2,x+w/2,z+sill,z+sill+height,style,(j+level)%3!=1))
    return windows


def wing_sash(face,opening,frame,glass):
    a,b,z,t=opening.left,opening.right,opening.bottom,opening.top
    transom=t-.598
    center=(a+b)/2
    for x in (a+.037,b-.037):
        wall_block(frame,face,x-.034,x+.034,z+.012,t-.012,.10,.23,"frame")
    wall_block(frame,face,center-.035,center+.035,z+.049,transom+.015,.115,.232,"frame")
    for h in (z+.042,transom,t-.045):
        wall_block(frame,face,a+.049,b-.049,h-.035,h+.035,.10,.234,"frame")
    wall_block(glass,face,a+.072,center-.035,z+.077,transom-.036,.172,.187,"glass_mid")
    wall_block(glass,face,center+.035,b-.072,z+.077,transom-.036,.172,.187,"glass_mid")
    start=a+.072
    if opening.vents:
        terminal=a+.342
        wall_block(frame,face,terminal-.026,terminal+.026,transom+.035,t-.08,.108,.228,"frame")
        for i in range(8):
            z_row=transom+.082+i*.050
            wall_block(frame,face,start,terminal-.028,z_row,z_row+.023,.13,.212,"iron")
        start=terminal+.026
    wall_block(glass,face,start,b-.073,transom+.036,t-.081,.172,.188,"glass_light")


def principal_sash(face,opening,frame,glass,stone):
    # The broad bays have a recessed three-leaf lower bank and a divided top light.
    a,b,z,t=opening.left,opening.right,opening.bottom,opening.top
    transom=t-.54
    for x in (a+.036,b-.036):
        wall_block(frame,face,x-.035,x+.035,z+.006,t-.008,.125,.247,"frame")
    under=[a+.069,a+(b-a)*.345,a+(b-a)*.670,b-.067]
    for x in under[1:-1]:
        wall_block(frame,face,x-.031,x+.031,z+.048,transom+.02,.137,.253,"frame")
    for h in (z+.048,transom,t-.044):
        wall_block(frame,face,a+.061,b-.060,h-.034,h+.034,.120,.250,"frame")
    for i,(s0,s1) in enumerate(zip(under,under[1:])):
        wall_block(glass,face,s0+.03,s1-.03,z+.083,transom-.035,.190,.206,"glass_mid")
    s0=a+.072
    if opening.vents:
        ventilation=a+.353
        wall_block(frame,face,ventilation-.027,ventilation+.027,transom+.030,t-.073,
                   .119,.249,"frame")
        for k in range(8):
            h=transom+.072+k*.042
            wall_block(frame,face,s0,ventilation-.027,h,h+.020,.135,.238,"iron")
        s0=ventilation+.03
    crossbar=a+(b-a)*.494
    wall_block(frame,face,crossbar-.023,crossbar+.023,transom+.032,t-.074,.134,.25,"frame")
    for left,right in ((s0,crossbar-.023),(crossbar+.023,b-.071)):
        wall_block(glass,face,left,right,transom+.034,t-.078,.187,.206,"glass_light")
    wall_block(stone,face,a-.039,b+.039,z-.064,z+.015,-.025,.178,"stone")


def trim_window(face, op, frame, glass, stone):
    if op.style=="main":
        principal_sash(face,op,frame,glass,stone)
        return
    if op.style=="wing":
        wing_sash(face,op,frame,glass)
        return
    a,b,z,t=op.left,op.right,op.bottom,op.top
    w=b-a
    border=.072
    lines=[a+.035,b-.035]
    if w>2.13:
        lines.extend((a+w*.35,a+w*.65))
    elif w>1.42:
        lines.append(a+w*.53)
    for x in lines:
        wall_block(frame,face,x-border/2,x+border/2,z+.05,t-.045,.111,.215,"frame")
    transom=t-.48
    for h in (z+.046,transom,t-.043):
        wall_block(frame,face,a+.032,b-.031,h-.033,h+.033,.105,.224,"frame")
    sorted_x=sorted(lines)
    for edge, next_edge in zip(sorted_x,sorted_x[1:]):
        if op.vents and op.style in {"main","east","wing"} and edge==sorted_x[0] and w>2.4:
            grille = edge+.31
            wall_block(frame,face,grille-.028,grille+.028,z+.08,t-.069,.103,.203,"frame")
            for row in range(22):
                h=z+.15+.060*row
                if abs(h-transom)>.045:
                    wall_block(frame,face,edge+.040,grille-.030,h,h+.025,.111,.206,"iron")
            edge = grille
        for lo,hi in ((z+.081,transom-.035),(transom+.035,t-.077)):
            wall_block(glass,face,edge+.035,next_edge-.035,lo,hi,.169,.181,
                       "glass_mid" if lo<transom else "glass_light")
    rim=.075 if op.style in {"east","west","plain","upper"} else .100
    stone_finish="stone" if op.style not in {"main","narrow"} else "stone_light"
    wall_block(stone,face,a-rim-.045,b+rim+.045,z-.08,z+.032,-.15,.129,stone_finish)
    for s0,s1 in ((a-rim,a+.008),(b-.008,b+rim)):
        wall_block(stone,face,s0,s1,z+.032,t+.02,-.035,.123,stone_finish)
    wall_block(stone,face,a-rim,b+rim,t+.02,t+rim,-.056,.113,stone_finish)


def entry_face(face, op, level, south):
    z=op.bottom
    a,c=op.left,op.right
    mesh=MeshBuffer()
    join=MeshBuffer()
    frame_points = (a+.14,op.center-.96,op.center+.96,c-.14) if south else (
        a+.14,op.center-1.02,op.center+1.02,c-.14)
    for index,x in enumerate(frame_points):
        width=.16 if south else .24
        wall_block(mesh,face,x-width/2,x+width/2,z,z+2.51,-.004,.38,
                   "frame" if south else "stone_light")
        if not south:
            wall_block(mesh,face,x-.15,x+.15,z,z+.16,-.045,.39,"stone")
    for left,right in ((frame_points[0],frame_points[1]),(frame_points[2],frame_points[3])):
        wall_block(mesh,face,left+.09,right-.09,z+.10,z+1.94,.21,.235,"glass_mid")
        wall_block(mesh,face,left+.08,right-.08,z+.012,z+.12,.182,.25,"frame")
        wall_block(mesh,face,left+.08,right-.08,z+1.94,z+2.03,.184,.26,"frame")
        wall_block(mesh,face,left+.09,right-.09,z+2.025,z+2.41,.21,.235,"glass_light")
    wall_block(mesh,face,a,c,z+2.43,z+2.53,.008,.36,"frame" if south else "stone")
    wall_block(mesh,face,op.center-.88,op.center+.88,z+2.08,z+2.12,.154,.23,"frame")
    wall_block(mesh,face,op.center-.88,op.center+.88,z+2.12,z+2.42,.17,.20,"glass_light")
    wall_block(join,face,a-.12,c+.12,z-.084,z+.005,-.09,.39,"stone_light")
    leaves=MeshBuffer()
    for sign in (-1,1):
        x=op.center+sign*(.833 if south else .899)
        for upper,lower in ((z+.085,z+.017),(z+2.089,z+2.018)):
            wall_block(leaves,face,x-.037,x+.037,lower,upper,.262,.958,"frame")
        for far in (.272,.944):
            wall_block(leaves,face,x-.039,x+.039,z+.068,z+2.033,far-.034,far+.034,"frame")
        wall_block(leaves,face,x-.023,x+.022,z+.082,z+2.023,.306,.913,"glass_mid")
        leaves.tube([face.p(x-.075,z+1.04,.86),face.p(x+.075,z+1.04,.86)],.015,"iron",n=8)
    if south:
        dx,dy=face.n
        shift=.285
        for piece in (mesh,leaves):
            piece.vertices=[(x+shift*dx,y+shift*dy,h) for x,y,h in piece.vertices]
        for side in (a,c):
            wall_block(mesh,face,side-.052,side+.052,z+.009,z+2.536,-.040,.702,"stone")
        wall_block(mesh,face,a-.021,c+.021,z+2.505,z+2.588,-.044,.691,"plaster")
    return mesh,join,leaves


def masonry(face, ports, z0, z1, treatment, stem):
    mesh=MeshBuffer()
    for row in range(45):
        lo=z0+.006+.078*row
        hi=min(lo+.069,z1-.008)
        if hi<=lo+.02:
            break
        # Subtle separately editable brick courses at the photograph-visible faces.
        for idx in range(int(face.length/.244)+2):
            s=max(.007,(idx-.5*(row%2))*.244+.004)
            t=min(face.length-.007,(idx+1-.5*(row%2))*.244-.004)
            if t<=s+.028:
                continue
            if any(s<b and t>a and lo<d and hi>c for a,b,c,d in treatment):
                continue
            if any(t>h.left-.105 and s<h.right+.105 and lo<h.top+.088 and hi>h.bottom-.095 for h in ports):
                continue
            variation="alt" if (3*idx+7*row+stem)%19 in {4,7,14} else "brick"
            wall_block(mesh,face,s,t,lo,hi,-.0045,.0023,variation)
    return mesh


def lintels(face, windows, z, name, index):
    details=MeshBuffer()
    treatment=[]
    if name=="south-main":
        for op in windows:
            if op.style!="main":
                continue
            a,b=op.left-.044,op.right+.044
            low,high=z+.005,op.bottom-.064
            wall_block(details,face,a,b,low,high,-.026,.006,"plaster")
            treatment.append((a,b,low,high))
            lower=op.top+.010
            upper=z+FLOOR_HEIGHT-.005
            if index in {1,2}:
                wall_block(details,face,a,b,lower,upper,-.026,.008,"plaster")
                treatment.append((a,b,lower,upper))
            if index in {3,4}:
                upper=z+2.895 if index==3 else z+3.31
                wall_block(details,face,a,b,lower,upper,-.027,.007,"panelling")
                treatment.append((a,b,lower,upper))
    if windows and name in {"south-west-wing","south-east-wing","north-east-wing"}:
        a,b=windows[0].left-.104,windows[-1].right+.104
        low,high=windows[0].bottom,windows[0].top
        wall_block(details,face,a,b,low-.077,low+.025,-.122,.10,"stone_light")
        wall_block(details,face,a,b,high+.005,high+.097,-.065,.104,"stone_light")
        for left,right in ((a,a+.106),(b-.106,b)):
            wall_block(details,face,left,right,low+.023,high+.008,-.07,.105,"stone_light")
    if name in {"north-main","east-wing"}:
        # Long apron lines read through the separated real openings.
        for group in (windows[i:i+4] for i in range(0,len(windows),4)):
            if group and group[-1].right-group[0].left < 14.8:
                wall_block(details,face,group[0].left-.19,group[-1].right+.19,
                           z+.81,z+.835,-.174,-.015,"stone")
    return details,treatment


def ring_facades(builder, level_index, points, names):
    z=FLOORS[level_index]
    level=f"L{level_index+1}"
    faces=[Face(a,b) for a,b in zip(points,points[1:]+points[:1])]
    opening_samples=[]
    for i,(name,face) in enumerate(zip(names,faces)):
        north=name=="north-main"
        south=name=="south-main"
        evidence=(SURVEY,PHOTO,SCOPE) if south or north else (SURVEY,SCOPE)
        state="inferred" if name in {"west-wing","west-main-upper"} else "photo_estimated"
        thickness=WALL_DEPTH if level_index<4 else .355
        prev,next_face=faces[i-1],faces[(i+1)%len(faces)]
        miter=(corner_shift(face,prev),corner_shift(face,next_face))
        if level_index==0 and (south or north):
            desired=MAIN_ENTRY if south else NORTH_ENTRY
            door=doorway((desired-face.center[0])/face.u[0],3.53 if south else 5.10,z,2.55,
                         "south-entry" if south else "north-entry")
        elif level_index==0 and name=="west-wing-south-return":
            door=doorway(face.length*.47,1.54,z,2.29,"service-entry")
        else:
            door=None
        ports=windows_at(name,face.length,level_index,z,door)
        all_holes=ports+([door] if door else [])
        prefix=f"{level}-{name}"
        high=min(z+FLOOR_HEIGHT, MAIN_EAVE if level_index==4 else WING_EAVE if level_index==3 else 100.)
        identity=[FREEZE,*evidence]
        builder.emit(prefix+"-wall",prefix+" exterior wall",
                     panel(face,z,high,thickness,all_holes,"mortar",miter),"wall",identity,state,
                     level,"obstacle")
        windows=MeshBuffer()
        glass=MeshBuffer()
        surround=MeshBuffer()
        for hole in ports:
            trim_window(face,hole,windows,glass,surround)
        if ports:
            builder.emit(prefix+"-frames",prefix+" frames and ventilation sashes",windows,"window_frame",
                         evidence,state,level,"obstacle")
            builder.emit(prefix+"-glazing",prefix+" separate panes",glass,"window",evidence,state,level,"obstacle")
            if surround.faces:
                builder.emit(prefix+"-sills",prefix+" head, jamb and sill surrounds",surround,"window_sill",
                             evidence,state,level,"obstacle")
        bands,treatment=lintels(face,ports,z,name,level_index)
        if bands.faces:
            builder.emit(prefix+"-bands",prefix+" spandrels and horizontal trims",bands,
                         "facade_trim",evidence,state,level,"obstacle")
        # The south principal, wing heads and named turns receive the surveyed running bond.
        cladding=masonry(face,all_holes,z,high,treatment,i+level_index) if (
            south or name in {"north-main","south-west-wing","south-east-wing"} or
            level_index<=1 and name in {"east-wing","north-east-wing","west-wing-south-return"}) else None
        if cladding and cladding.faces:
            builder.emit(prefix+"-cladding",prefix+" masonry courses",cladding,
                         "brickwork",evidence,state,level)
        if door:
            if south or north:
                entrance,threshold,leaves=entry_face(face,door,level,south)
                builder.emit(prefix+"-portal",prefix+" frame and sidelights",entrance,"door_frame",
                             evidence,state,level,"obstacle")
                builder.emit(prefix+"-open-entry-leaves",prefix+" open framed entry leaves",leaves,"door",
                             evidence,state,level,"obstacle")
                builder.emit(prefix+"-threshold",prefix+" threshold",threshold,"threshold",evidence,
                             state,level,"support")
            else:
                service=MeshBuffer()
                wall_block(service,face,door.left+.03,door.right-.04,z+.006,z+2.24,.19,.252,"glass_mid")
                wall_block(service,face,door.center-.028,door.center+.028,z+.006,z+2.24,.153,.26,"frame")
                builder.emit(prefix+"-service-door",prefix+" service door leaves",service,
                             "door",evidence,"photo_estimated",level,"obstacle")
        for hole in all_holes:
            opening_samples.append({"id":prefix+"-"+hole.style+f"-{hole.center:.2f}",
                 "wall":prefix+"-wall","outside":builder.xyz(face.p(hole.center,(hole.bottom+hole.top)/2,-.20)),
                 "inside":builder.xyz(face.p(hole.center,(hole.bottom+hole.top)/2,thickness+.17)),
                 "width_m":round(hole.right-hole.left,4),"height_m":round(hole.top-hole.bottom,4)})
    return opening_samples
