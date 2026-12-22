"""Measured-role room furnishings assembled at actual local openings and floor levels."""

import gzip
import json
from math import atan2, cos, pi, sin, sqrt
from pathlib import Path

from dorm_mesh import Geometry


ASSET=Path(__file__).resolve().parent/"117_room_asset.json.gz"
COLOURS={
    "enamel":(.69,.70,.71), "frame":(.345,.36,.373), "case":(.545,.58,.588),
    "desk":(.77,.766,.752),"linen":(.84,.84,.83),
    "frosted":(.68,.72,.74),"wetseam":(.50,.545,.555),
}


class RoomFrame:
    def __init__(self, left,right,threshold,direction,z):
        self.width=right-left
        self.x=left if direction>0 else right
        self.y=threshold
        self.dir=direction
        self.z=z

    def xyz(self,p):
        x,y,z=p
        return self.x+self.dir*x,self.y+self.dir*y,self.z+z


def material(rig,label,rgb):
    import bpy
    m=bpy.data.materials.new(label)
    m.diffuse_color=(*rgb,1.)
    m.roughness=.72
    rig.materials[label]=m


def sample_details(rig):
    for name,rgb in COLOURS.items():
        material(rig,name,rgb)
    with gzip.open(ASSET,"rt",encoding="utf-8") as file:
        return json.load(file)


def component(rig,frame,room,key,geometry,role,material,*,walk="obstacle",slot=None,src=None,photo=False):
    aligned=Geometry()
    aligned.add_mirrored(geometry,frame.xyz)
    obj=rig.create(room+"-"+key,aligned,role,material,walk=walk,room=room,
                   fixture=key if slot is None else key.rsplit("-",1)[0],bed_slot=slot,
                   src=src,state="photo_estimated" if photo else "inferred")
    return obj["component_id"]


def sample_object(rig,frame,room,key,parts,placement,role="furniture",walk="obstacle",slot=None,src=None,state="photo_estimated"):
    geo=Geometry()
    spans=[]
    for mat,verts,faces in parts:
        if mat not in rig.materials:
            mat="desk" if mat=="plaster" else "darker"
        start=len(geo.faces)
        geo.push([frame.xyz(placement(p)) for p in verts],faces)
        spans.append((mat,start,len(geo.faces)))
    mesh=rig.create(room+"-"+key,geo,role,spans[0][0],walk=walk,room=room,
                    fixture=key if slot is None else key.rsplit("-",1)[0],bed_slot=slot,
                    src=src or ["D117-FURN","D117-SAMPLE","D117-DESIGN"],state=state)
    index={spans[0][0]:0}
    for mat,start,end in spans:
        if mat not in index:
            index[mat]=len(mesh.data.materials)
            mesh.data.materials.append(rig.materials[mat])
        for p in mesh.data.polygons[start:end]:
            p.material_index=index[mat]
    return mesh["component_id"]


def recessed_panel_part(y0,y1,z0,z1,slot_y,slot_z):
    """Close a panel around one cut finger recess facing the dormitory aisle."""
    corners=((y0,z0),(y1,z0),(y1,z1),(y0,z1))
    angles=sorted({2*pi*i/20 for i in range(20)} |
                  {atan2(z-slot_z,y-slot_y)%(2*pi) for y,z in corners})
    outer,opening,recess=[],[],[]
    for a in angles:
        v,z=cos(a),sin(a)
        limits=[]
        if abs(v)>1e-9:
            limits.append(((y1 if v>0 else y0)-slot_y)/v)
        if abs(z)>1e-9:
            limits.append(((z1 if z>0 else z0)-slot_z)/z)
        t=min(limits)
        radius=1/sqrt((v/.019)**2+(z/.056)**2)
        outer.append((2.730,slot_y+t*v,slot_z+t*z))
        opening.append((2.730,slot_y+radius*v,slot_z+radius*z))
        recess.append((2.751,slot_y+radius*v*.90,slot_z+radius*z*.90))
    back=[(2.762,y,z) for _,y,z in outer]
    n=len(outer)
    obverse,interior=[],[]
    for i in range(n):
        j=(i+1)%n
        obverse.append((j,i,n+i,n+j))
        obverse.append((i,j,3*n+j,3*n+i))
        interior.append((n+j,n+i,2*n+i,2*n+j))
    obverse.append(tuple(3*n+i for i in range(n)))
    interior.append(tuple(3*n-1-i for i in range(n)))
    points=outer+opening+recess+back
    return [("desk",points,obverse+interior)]


def entrance_lockers(asset):
    # Retain the 2023 case and plinth meshes. Replace the sample's slab-and-rod doors.
    parts=[p for p in asset["extras"]["lockers"] if min(v[0] for v in p[1])>=2.759]
    for y in (.26,.83,1.40):
        left,right=y+.012,y+.552
        seam=(left+right)/2
        for z0,z1 in ((.084,1.17),(1.184,2.246)):
            for a,b,x in ((left,seam-.002,seam-.067),(seam+.002,right,seam+.067)):
                parts.extend(recessed_panel_part(a,b,z0,z1,x,z0+.44))
    return parts


def storage(geo,x,y,w,d,height):
    pane=.029
    geo.chamfer_box(x+.071,x+w-.071,y+.04,y+d-.041,0,.061,.012)
    for a in (x,x+w-pane):
        geo.box(a,a+pane,y,y+d,.055,height)
    geo.box(x+pane,x+w-pane,y+d-.03,y+d,.052,height)
    for z in (height-.033,.065):
        geo.box(x+pane,x+w-pane,y,y+d-.03,z,z+.028)
    for i in range(2):
        left=x+pane+i*(w-2*pane)/2
        right=left+(w-2*pane)/2-.012
        geo.chamfer_box(left+.004,right,y-.018,y+.002,.084,height-.051,.012)
        t=right-.061
        geo.tube((t,y-.035,.893),(t,y-.035,1.069),.010,9)
        for h in (.911,1.043):
            geo.tube((t,y-.007,h),(t,y-.035,h),.009,7)


def desk(geo,x,y,w=.93,d=.56,top=.742):
    geo.chamfer_box(x-w/2,x+w/2,y-d/2,y+d/2,top-.034,top,.024)
    for u in (x-w/2+.045,x+w/2-.045):
        for v in (y-d/2+.048,y+d/2-.048):
            geo.box(u-.015,u+.015,v-.016,v+.016,0,top-.033)
    geo.box(x+w/2-.28,x+w/2-.047,y-d/2+.034,y+d/2-.034,top-.219,top-.035)
    for i in (.086,.167):
        geo.tube((x+w/2-.225,y-d/2+.022,top-i),
                 (x+w/2-.118,y-d/2+.022,top-i),.009,8)


def chair(geo,x,y,side=-1):
    geo.chamfer_box(x-.204,x+.204,y-.209,y+.209,.409,.459,.036)
    by=y+side*.177
    for dx in (-.166,.166):
        for dy in (-.163,.163):
            geo.tube((x+dx*1.06,y+dy*1.06,.010),(x+dx*.97,y+dy*.97,.422),.014,8)
        geo.tube((x+dx,by,.439),(x+dx,by+side*.029,.813),.015,8)
    geo.chamfer_box(x-.192,x+.192,by-.022,by+.036,.603,.831,.035)


def low_bed(geo,x,y,width=.92,depth=1.99):
    for a in (x+.032,x+width-.032):
        for b in (y+.029,y+depth-.029):
            geo.chamfer_box(a-.028,a+.028,b-.028,b+.028,0,.432,.009)
    geo.chamfer_box(x,x+width,y,y+depth,.295,.412,.025)
    geo.chamfer_box(x+.025,x+width-.025,y+.034,y+depth-.039,.412,.518,.032)
    geo.chamfer_box(x+.137,x+width-.137,y+depth-.44,y+depth-.105,.512,.607,.046)
    geo.chamfer_box(x-.011,x+width+.011,y+depth-.032,y+depth+.058,.277,.800,.030)
    for i in range(2):
        by=y+.262+i*.56
        geo.chamfer_box(x-.011,x+.125,by,by+.523,.059,.282,.012)
        geo.tube((x-.021,by+.17,.215),(x-.021,by+.36,.215),.009,8)


def textile(geo,p0,p1,y,lo,hi):
    first,top=[],[]
    for i in range(67):
        x=p0+(p1-p0)*i/66
        fold=.044*cos(2*pi*(x-p0)/.122)
        first.append((x,y+fold,lo+.016*cos(i*.3)))
        top.append((x,y+.87*fold,hi))
    n=len(first)
    pts=first+top
    pts+=[(x,y+.005,z) for x,y,z in pts]
    fs=[]
    for k in range(n-1):
        j=k+1
        fs.extend([(k,j,n+j,n+k),(2*n+k,3*n+k,3*n+j,2*n+j),
                   (k,2*n+k,2*n+j,j),(n+k,n+j,3*n+j,3*n+k)])
    fs.extend([(0,n,3*n,2*n),(n-1,3*n-1,4*n-1,2*n-1)])
    geo.push(pts,fs)


def room_services(rig,frame,room,depth,height,asset,window_center=None):
    mid=frame.width/2 if window_center is None else window_center
    ids=[]
    blinds,hardware,network=(Geometry() for _ in range(3))
    for a,b in ((mid-1.52,mid-.93),(mid+.93,mid+1.52)):
        textile(blinds,a,b,depth-.154,.91,min(height-.16,2.67))
    hardware.tube((mid-1.57,depth-.141,min(height-.15,2.677)),
                  (mid+1.57,depth-.141,min(height-.15,2.677)),.016,10)
    for x in (mid-1.49,mid+1.49):
        hardware.tube((x,depth-.151,min(height-.15,2.677)),
                      (x,depth+.01,min(height-.15,2.677)),.019,9)
    network.chamfer_box(.021,.047,depth-1.63,depth-1.51,.78,.893,.008)
    for y in (depth-1.602,depth-1.573):
        network.box(.043,.048,y-.008,y+.008,.822,.845)
    ids.append(component(rig,frame,room,"drapery",blinds,"curtain","window_textile",walk=None))
    ids.append(component(rig,frame,room,"curtain-rail",hardware,"equipment","metal",walk=None))
    ids.append(component(rig,frame,room,"network-and-power",network,"equipment","ceramic",walk=None))
    if asset:
        beam=Geometry()
        beam.box(-.005,frame.width+.005,1.77,2.03,height-.216,height+.003)
        photo_source=["D117-FURN","D117-OFFICIAL-ROOM-READBACK","D117-DESIGN"]
        ids.append(component(rig,frame,room,"cross-beam",beam,"structure","plaster",walk=None,
                             src=photo_source,photo=True))
        tile=Geometry()
        for n in range(1,round(frame.width/.551)):
            x=n*.551
            tile.box(x-.004,x+.004,.151,depth-.055,.001,.003)
        for n in range(1,round(depth/.553)):
            y=n*.553
            tile.box(.151,frame.width-.15,y-.004,y+.004,.001,.003)
        ids.append(component(rig,frame,room,"tile-joints",tile,"floor_finish","structure",walk=None))
        light_ys=(1.21,depth*.458)
        fan_ys=(.94,depth*.705)
        for j,(light_y,fan_y) in enumerate(zip(light_ys,fan_ys),1):
            def across_beam(point):
                x,v,z=point
                return (mid+v-1.31,light_y+1.825-x,z+(height-3.129))
            ids.append(sample_object(rig,frame,room,f"light-{j}",asset["extras"]["light"],
                                     across_beam,role="equipment",walk=None,src=photo_source))
            def hang_fan(point):
                x,v,z=point
                return (x+mid-1.81,v+fan_y-.92,z+(height-3.129))
            fan_source=photo_source if j==1 else ["D117-DESIGN"]
            ids.append(sample_object(rig,frame,room,f"fan-{j}",asset["extras"]["fan"],
                                     hang_fan,role="equipment",walk=None,src=fan_source,
                                     state="photo_estimated" if j==1 else "inferred"))
        def at_window(point):
            x,y,z=point
            return (x+mid-1.825,y+depth-6.13,z+(height-3.129))
        ids.append(sample_object(rig,frame,room,"wall-AC",asset["extras"]["ac"],at_window,
                                 role="equipment",walk=None))
    else:
        fittings=Geometry()
        for y in (depth*.55,):
            fittings.chamfer_box(mid-.057,mid+.057,y-.51,y+.51,height-.053,height,.011)
            fittings.tube((mid,depth*.74,height),(mid,depth*.74,height-.28),.022,10)
            y0=depth*.74
            fittings.tube((mid,y0,height-.34),(mid,y0,height-.26),.056,12)
            for i in range(3):
                a=i*2*pi/3
                u=(cos(a),sin(a))
                v=(-sin(a),cos(a))
                outline=[(mid+u[0]*r+v[0]*s,y0+u[1]*r+v[1]*s)
                         for r,s in ((.033,-.026),(.24,-.058),(.25,.046),(.036,.024))]
                fittings.prism(outline,height-.343,height-.329)
        fittings.chamfer_box(mid-.54,mid+.54,depth-.224,depth-.013,height-.33,height-.119,.025)
        ids.append(component(rig,frame,room,"lighting-fan-and-ac",fittings,"equipment","ceramic",walk=None))
    return ids


def dorm_fittings(rig,frame,key,count,depth,height,asset):
    ids=[]
    w=frame.width
    if count==4:
        for side,times in (("left",(1.97,4.13)),("right",(2.13,4.30))):
            offset=w-3.65 if side=="right" else .055
            for i,y in enumerate(times):
                slot=i+1 if side=="left" else i+3
                for name,parts in asset["lofts"][side].items():
                    ids.append(sample_object(rig,frame,key,f"{name}-{slot}",parts,
                                             lambda p:(p[0]+offset,p[1]+y,p[2]),slot=slot))
        ids.append(sample_object(rig,frame,key,"entrance-lockers",entrance_lockers(asset),
                                 lambda p:(p[0]+w-3.65,p[1]+.10,p[2]),
                                 src=["D117-FURN","D117-OFFICIAL-ROOM-READBACK","D117-DESIGN"]))
    else:
        for slot in range(1,count+1):
            group={kind:Geometry() for kind in ("bed","desk","chair","wardrobe")}
            if count==1:
                x=.18
                bed_y=depth-2.21
                table_x=w-.68
                table_y=depth-.71
                wardrobe_x=w-.93
                wardrobe_y=.31
            else:
                x=.17 if slot==1 else w-1.10
                bed_y=depth-2.23
                table_x=.66 if slot==1 else w-.66
                table_y=depth-2.68
                wardrobe_x=.18 if slot==1 else w-.89
                wardrobe_y=2.14 if slot==1 else .19
            low_bed(group["bed"],x,bed_y,.91,1.99)
            desk(group["desk"],table_x,table_y,.86,.48)
            chair(group["chair"],table_x,table_y-.47,-1)
            storage(group["wardrobe"],wardrobe_x,wardrobe_y,.71,.52,1.97)
            for name,part in group.items():
                ids.append(component(rig,frame,key,f"{name}-{slot}",part,"furniture",
                                     "bed" if name=="bed" else "furniture",slot=slot))
    if count==1:
        bookshelf,books=(Geometry() for _ in range(2))
        edge=frame.width-.027
        y=depth-.77
        bookshelf.box(edge-.033,edge+.015,y-.41,y+.41,.88,1.66)
        for side in (-1,1):
            t=y+side*.39
            bookshelf.box(edge-.273,edge-.020,t-.018,t+.018,.86,1.656)
            bookshelf.tube((edge-.245,t,.853),(edge-.023,t,.81),.012,8)
        for tier in (.91,1.208,1.504):
            bookshelf.chamfer_box(edge-.275,edge-.024,y-.375,y+.377,tier,tier+.032,.008)
            for index in range(9):
                position=y-.338+index*.072
                book_height=.123+(index%4)*.016
                books.chamfer_box(edge-.221,edge-.051,position,position+.031+(index%3)*.008,
                                  tier+.032,tier+.032+book_height,.006)
        ids.append(component(rig,frame,key,"bookshelf",bookshelf,"furniture","furniture",walk="obstacle"))
        ids.append(component(rig,frame,key,"shelf-books",books,"furniture","seat_wood",walk=None))
    ids.extend(room_services(rig,frame,key,depth,height,asset))
    return ids


def hollow_basin(geo,x,y,z,sx,sy,h):
    n=24
    rings=[]
    for width,height in ((.65,0),(1,h),(.85,h-.006),(.47,.012)):
        rings.append([(x+sx*.5*width*cos(i*2*pi/n),y+sy*.5*width*sin(i*2*pi/n),z+height)
                      for i in range(n)])
    faces=[tuple(reversed(range(n))),tuple(range(3*n,4*n))]
    for s in range(3):
        faces.extend((s*n+i,s*n+(i+1)%n,(s+1)*n+(i+1)%n,(s+1)*n+i) for i in range(n))
    geo.push([p for points in rings for p in points],faces)


def basin_fixture(geo,x,y,toward=1,include_mirror=True):
    geo.chamfer_box(x-.12,x+.12,y-.086,y+.085,0,.76,.032)
    hollow_basin(geo,x,y,.75,.46,.37,.106)
    s=y+toward*.149
    geo.tube((x,s,.85),(x,s,.987),.015,9)
    geo.tube((x,s,.987),(x,s-toward*.13,.987),.014,9)
    if include_mirror:
        geo.box(x-.223,x+.223,s-.014,s+.017,1.098,1.660)


def toilet_fixture(geo,x,y,toward=1):
    geo.chamfer_box(x-.124,x+.124,y-.136,y+.193,0,.332,.053)
    hollow_basin(geo,x,y,.31,.385,.54,.132)
    s=y+toward*.228
    geo.chamfer_box(x-.165,x+.165,s-.091,s+.093,.397,.735,.027)
    geo.tube((x+.076,s,.736),(x+.076,s,.75),.015,12)


def shower_fixture(geo,x,y):
    geo.tube((x,y,.88),(x,y,2.147),.014,9)
    geo.tube((x,y,2.146),(x+.203,y,2.146),.014,9)
    geo.tube((x+.202,y,2.105),(x+.202,y,2.147),.051,12)
    geo.tube((x,y,.98),(x+.053,y,.98),.025,8)
    geo.chamfer_box(x+.09,x+.29,y-.115,y+.085,0,.015,.02)
    for j in range(6):
        u=x+.11+j*.029
        geo.box(u,u+.01,y-.099,y+.066,.014,.020)


def private_fittings(rig,frame,room):
    basin,wc,shower,extract=(Geometry() for _ in range(4))
    basin_fixture(basin,.335,1.47,1)
    toilet_fixture(wc,.399,.392,-1)
    shower_fixture(shower,1.129,1.72)
    extract.chamfer_box(.185,.487,1.83,1.871,2.176,2.42,.015)
    for i in range(9):
        z=2.19+i*.023
        extract.box(.214,.457,1.819,1.831,z,z+.012)
    return [component(rig,frame,room,key,geom,"equipment",mat,walk=walk)
            for key,geom,mat,walk in [
                ("wash-basin-and-mirror",basin,"ceramic","obstacle"),
                ("toilet-and-cistern",wc,"ceramic","obstacle"),
                ("shower-and-drain",shower,"metal","obstacle"),
                ("bathroom-exhaust",extract,"structure",None)]]


def support_room(rig,frame,room,depth,reception):
    deskset,store,work=(Geometry() for _ in range(3))
    if reception:
        u=frame.width/2
        y=depth-.84
        desk(deskset,u,y,min(1.28,frame.width-.48),.62)
        chair(deskset,u,y-.63,-1)
        work.chamfer_box(u-.22,u+.22,y-.067,y+.067,.743,.77,.011)
        work.box(u-.024,u+.024,y-.017,y+.017,.77,.994)
        work.chamfer_box(u-.22,u+.22,y-.045,y+.055,.970,1.237,.024)
        storage(store,frame.width-.58,1.22,.45,.47,1.82)
    else:
        storage(store,frame.width-.80,depth-.64,.66,.51,2.04)
        for y in (1.36,2.19):
            store.chamfer_box(.21,.62,y,y+.49,0,1.08,.021)
            work.tube((.26,y+.15,1.076),(.26,y+.15,1.68),.012,9)
    return [component(rig,frame,room,key,g,role,mat) for key,g,role,mat in (
        ("service-desk-and-chair",deskset,"furniture","furniture"),("service-storage",store,"furniture","furniture"),
        ("service-equipment",work,"equipment","metal")) if g.faces]

