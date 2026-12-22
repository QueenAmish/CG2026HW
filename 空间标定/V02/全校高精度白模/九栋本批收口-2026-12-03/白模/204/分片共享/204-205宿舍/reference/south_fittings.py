"""Fittings specific to the 121 electrical room and the 123 private suites."""

import math

from white_mesh import Geometry, frame_opening
from yard_fittings import open_bowl
from mathutils.bvhtree import BVHTree
from mathutils import Vector


def place_beds(templates,b,room,left,right,z):
    ids=[]
    src=[b.tag+"-FIT",b.tag+"-DESIGN"]
    if b.tag=="D121":
        src.insert(1,b.tag+"-GOODS")
    for side,anchor in ((1,left+.184),(-1,right-.184)):
        for i in range(3):
            slot=i+1+(3 if side<0 else 0)
            y=.418+i*2.137
            for item,kind,color in templates:
                mesh=Geometry()
                mesh.add_mirrored(item,lambda p:(anchor+side*p[0],y+p[1],z+p[2]),side<0)
                key=f"{room}-{kind}-{slot}"
                b.create(key,mesh,"furniture",color,room=room,fixture=kind,bed_slot=slot,
                         walk="obstacle",state="inferred",src=src)
                ids.append(key)
    return ids


def mounted(b,key,part,g,style="structure",role="equipment",walk="obstacle",smooth_faces=0):
    name=key+"-"+part
    obj=b.create(name,g,role,style,room=key,fixture=part,walk=walk)
    for poly in obj.data.polygons[:smooth_faces]:
        poly.use_smooth=len(poly.vertices)==4
    return name


def electrical_fixtures(b,key,l,r,z,c):
    cabinets=Geometry()
    for i in range(4):
        y=.63+i*.92
        cabinets.chamfer_box(l+.28,l+1.045,y+.029,y+.84,z,z+.102,.019)
        cabinets.chamfer_box(l+.25,l+1.085,y,y+.874,z+.102,z+1.98,.022)
        cabinets.box(l+1.082,l+1.113,y+.06,y+.826,z+.156,z+1.922)
        cabinets.tube((l+1.131,y+.714,z+.918),(l+1.131,y+.714,z+1.147),.014)
        cabinets.box(l+1.114,l+1.133,y+.215,y+.574,z+1.431,z+1.602)
        for j in range(6):
            h=z+.336+j*.047
            cabinets.box(l+1.113,l+1.123,y+.203,y+.610,h,h+.014)
    bench=Geometry()
    for x in (r-.905,r-.253):
        for y in (c-3.58,c-2.39):
            bench.box(x-.024,x+.024,y-.024,y+.024,z,z+.806)
    bench.chamfer_box(r-.938,r-.217,c-3.633,c-2.339,z+.804,z+.852,.021)
    bench.chamfer_box(r-.755,r-.435,c-3.401,c-2.98,z+.852,z+1.135,.027)
    bench.tube((r-.742,c-2.980,z+1.056),(r-.438,c-2.980,z+1.056),.013)
    return [mounted(b,key,"closed-equipment-cabinets",cabinets),
            mounted(b,key,"maintenance-bench",bench,role="furniture")]


def support_wing(b,key,x0,x1,v,n,z,laundry):
    f=Geometry()
    # Keep the full entrance axis open. Heavier cases line the end wall.
    for i in range(3):
        x=x0+.165+i*(x1-x0-.36)/3
        width=(x1-x0-.47)/3
        if laundry:
            f.chamfer_box(x,x+width,n-.815,n-.20,z,z+1.018,.026)
            f.tube((x+.5*width,n-.829,z+.49),(x+.5*width,n-.791,z+.49),min(.289,width*.38),28)
            f.tube((x+.5*width,n-.839,z+.49),(x+.5*width,n-.822,z+.49),min(.216,width*.30),28)
            f.box(x+.104,x+width-.097,n-.839,n-.809,z+.842,z+.958)
        else:
            f.chamfer_box(x,x+width,n-.716,n-.20,z,z+1.924,.023)
            f.box(x+.058,x+width-.073,n-.728,n-.712,z+.075,z+1.852)
            f.tube((x+width-.131,n-.754,z+.956),(x+width-.131,n-.754,z+1.168),.010)
    return [mounted(b,key,"washing-machines" if laundry else "cleaning_storage",f)]


def bike_shelters(b,frame,surface,x_ratios):
    """Place the two separately removable candidates on actual display ground."""
    raw=surface["site"]
    ground=BVHTree.FromPolygons([Vector(v) for v in raw["vertices"]],raw["faces"])
    props=[]
    for i,fraction in enumerate(x_ratios,1):
        x=frame.length*fraction
        y=frame.spine
        x0,x1=x-2.24,x+2.24
        a,c=y+.67,y+2.84
        stations=[]
        for u,v in ((x0+.22,a+.11),(x1-.22,a+.11),(x0+.22,c-.11),(x1-.22,c-.11)):
            east,north=frame.xy(u,v)
            p=ground.ray_cast(Vector((east,north,surface["floor_z_m"]+3.)),Vector((0,0,-1)),8.0)[0]
            if p is None:
                raise ValueError("自行车棚候选脚点不在显示地面")
            surface["contacts"].append({"id":f"bike-shelter-{i}-contact-{len(stations)+1}",
                                        "xyz":[east,north,p.z]})
            stations.append((u,v,p.z))
        level=max(t[2] for t in stations)+2.275
        frame_geo,deck=Geometry(),Geometry()
        for u,v,z in stations:
            frame_geo.chamfer_box(u-.08,u+.08,v-.08,v+.08,z,z+.062,.013)
            frame_geo.tube((u,v,z+.06),(u,v,level+(v-a)*.055),.046,16)
        for u in (x0+.22,x1-.22):
            frame_geo.tube((u,a+.05,level-.029),(u,c-.05,level+(c-a)*.055-.029),.035)
        for v in (a+.10,c-.10):
            z=level+(v-a)*.055-.038
            frame_geo.tube((x0+.06,v,z),(x1-.06,v,z),.039)
        dz=.055*(c-a)
        deck.push([(x0,a,level),(x1,a,level),(x1,c,level+dz),(x0,c,level+dz),
                   (x0,a,level+.058),(x1,a,level+.058),(x1,c,level+dz+.058),(x0,c,level+dz+.058)],
                  [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        for j in range(1,17):
            u=x0+j*(x1-x0)/17
            deck.tube((u,a+.03,level+.067),(u,c-.03,level+dz+.067),.013,10)
        prefix=f"north-bicycle-stop-{i}"
        for label,geometry,material in (("frame",frame_geo,"metal"),("sloping-cover",deck,"pilaster")):
            b.create(prefix+"-"+label,geometry,"site_accessory",material,layer=b.site,walk="obstacle",
                     state="inferred",src=[b.tag+"-RENO",b.tag+"-DESIGN"])
        props.append({"id":prefix,"state":"inferred","location_status":"candidate_display",
                      "source_ids":[b.tag+"-RENO"],"local_display_bounds_m":[x0,a,x1,c]})
    return props


def toilet_ceramic(g,x,y,z):
    """One rolled ceramic rim around an open bowl, supported by the pedestal."""
    profile=(
        (.000,.103,.131,.049),(.016,.122,.146,.042),(.052,.123,.147,.038),
        (.111,.109,.129,.030),(.177,.103,.128,.022),(.217,.124,.152,.013),
        (.267,.145,.178,.006),(.309,.170,.207,.003),(.354,.187,.225,0.),
        (.381,.189,.227,0.),(.396,.187,.225,0.),(.405,.180,.217,0.),
        (.405,.151,.183,0.),(.397,.144,.176,0.),(.377,.131,.149,0.),
        (.345,.101,.112,.008),(.302,.067,.074,.017),(.282,.033,.040,.021))
    n=60
    xs=[math.cos(i*math.tau/n) for i in range(n)]
    ys=[math.sin(i*math.tau/n) for i in range(n)]
    verts=[(x+a*xs[i],y+v+c*ys[i],z+h) for h,a,c,v in profile for i in range(n)]
    faces=[tuple(reversed(range(n)))]
    for k in range(len(profile)-1):
        for i in range(n):
            j=(i+1)%n
            faces.append((k*n+i,k*n+j,(k+1)*n+j,(k+1)*n+i))
    m=(len(profile)-1)*n
    faces.append(tuple(range(m,m+n)))
    g.push(verts,faces)
    return len(g.faces)


def private_bath(b,key,x0,x1,y0,y1,z,ceil,walls,frames):
    center=(x0+x1)/2
    aperture=(center-.403,center+.403,z,z+2.121)
    b.wall_bands(walls,x0,x1,y0-.052,y0+.055,z,ceil,[aperture])
    for x in (x0,x1-.089):
        walls.box(x,x+.089,y0+.055,y1-.027,z,ceil)
    frame_opening(frames,aperture,y0-.051,.112,open_floor=True,width=.032)
    leaf=center+.354
    frames.box(leaf,leaf+.037,y0+.018,y0+.622,z+.014,z+2.092)
    frames.tube((leaf-.017,y0+.491,z+.961),(leaf-.017,y0+.554,z+.961),.013)

    wash,toilet,shower=Geometry(),Geometry(),Geometry()
    x=x1-.268
    y=y0+.844
    wash.chamfer_box(x-.107,x+.122,y-.126,y+.137,z,z+.744,.025)
    start=len(wash.vertices)
    open_bowl(wash,(x,y),(.183,.205),(.155,.167),(z+.836,z+.745),"rectangle")
    lip=wash.vertices[start:start+32]
    lower=[(x+(u-x)*.65,y+(v-y)*.62,z+.744) for u,v,_ in lip]
    wash.push(lower+lip,[(i,(i+1)%32,32+(i+1)%32,32+i) for i in range(32)]+
              [tuple(reversed(range(32)))])
    wash.tube((x,y,z+.745),(x,y,z+.749),.0138,20)
    bowl_faces=len(wash.faces)
    wash.tube((x+.137,y+.059,z+.829),(x+.137,y+.059,z+.973),.016,16)
    wash.tube((x+.137,y+.059,z+.968),(x+.048,y+.059,z+.966),.014,16)
    wash.box(x1-.113,x1-.088,y-.172,y+.171,z+1.066,z+1.566)
    x=x0+.269
    y=y0+.969
    ceramic=toilet_ceramic(toilet,x,y,z)
    toilet.chamfer_box(x-.147,x+.148,y+.136,y+.301,z+.385,z+.731,.023)
    toilet.tube((x+.069,y+.248,z+.731),(x+.069,y+.248,z+.748),.023,18)
    x=x1-.261
    y=y1-.37
    shower.tube((x+.106,y,z+.058),(x+.106,y,z+2.14),.015,16)
    shower.tube((x+.107,y,z+2.139),(x-.104,y,z+2.141),.015,16)
    shower.tube((x-.104,y,z+2.102),(x-.104,y,z+2.142),.052,23)
    shower.tube((x+.108,y+.08,z+1.11),(x+.108,y-.12,z+1.11),.036,18)
    shower.box(center-.051,center+.051,y-.052,y+.052,z+.001,z+.005)
    for i in range(5):
        v=y-.042+i*.021
        shower.box(center-.044,center+.044,v,v+.005,z+.005,z+.007)
    vent=Geometry()
    a,c=y1-.63,y1-.314
    vent.chamfer_box(x0+.088,x0+.125,a,c,ceil-.446,ceil-.203,.011)
    for i in range(9):
        u=ceil-.414+i*.022
        vent.tube((x0+.13,a+.034,u),(x0+.13,c-.035,u),.0048,10)
    return [mounted(b,key,"wash-basin-and-mirror",wash,"ceramic",smooth_faces=bowl_faces),
            mounted(b,key,"toilet-and-cistern",toilet,"ceramic",smooth_faces=ceramic),
            mounted(b,key,"shower-and-drain",shower,"metal",walk=None),
            mounted(b,key,"bathroom-exhaust",vent,"ceramic",walk=None)],center
