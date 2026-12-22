import math

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from geometry_296 import Parts, WallLine, headers, hole, rail, rect


def mix(a,b,f):
    return tuple(p*(1-f)+q*f for p,q in zip(a,b))


def dist_segment(point,a,b):
    ax,ay=a; bx,by=b; x,y=point
    divisor=(bx-ax)**2+(by-ay)**2
    if divisor<1.e-9:
        return math.dist(point,a)
    t=max(0.,min(1.,((x-ax)*(bx-ax)+(y-ay)*(by-ay))/divisor))
    return math.hypot(x-(ax+t*(bx-ax)),y-(ay+t*(by-ay)))


def smooth(x):
    t=max(0.,min(1.,x))
    return t*t*(3-2*t)


def polygon_distance(point,ring):
    x,y=point
    inside=False
    for (x0,y0),(x1,y1) in zip(ring,ring[1:]+ring[:1]):
        if (y0>y)!=(y1>y) and x<x0+(y-y0)*(x1-x0)/(y1-y0):
            inside=not inside
    if inside:
        return 0.
    return min(dist_segment(point,a,b) for a,b in zip(ring,ring[1:]+ring[:1]))


class DisplaySite:
    def __init__(self,builder,data,ext,floor):
        self.builder=builder
        self.freeze=BVHTree.FromPolygons([Vector(v) for v in data["vertices"]],data["faces"],all_triangles=True)
        self.ext=ext
        self.floor=floor
        self.road=[]
        for r in builder.campus["nearby_roads"]:
            pts=[builder.local((*p,0))[:2] for p in r["geometry_local"]["coordinates"]]
            self.road.extend(zip(pts,pts[1:]))
        self.apron=builder.concept["site"]["entry_path_uv_m"][:4]

    def base(self,pt):
        world=self.builder.world((*pt,65.))
        hit=self.freeze.ray_cast(Vector(world),Vector((0,0,-1)),100.)[0]
        return None if hit is None else hit.z

    def adjusted(self,pt,raw):
        distance=polygon_distance(pt,self.ext)
        building=smooth((5.2-distance)/5.2)
        u,v=pt
        # Keep naturally lower grades. The continuous footing reaches below them.
        result=raw*(1-building)+min(raw,self.floor-.27)*building
        d=min(dist_segment(pt,a,b) for a,b in zip(self.apron,self.apron[1:]))
        apron=smooth((6.4-d)/6.4)*smooth((u-63)/12)*smooth((94-u)/5.2)
        target=14.99 + max(0.,u-79.4)*.018
        return result*(1-apron)+target*apron

    def create(self):
        chunk=Parts()
        local_points=[]
        stamps={}
        delta=[]
        for i in range(75):
            for j in range(43):
                u,v=-8+i*1.4,-7+j*1.4
                # Cone in toward the stair plaza because the southwest parcel belongs to adjacent parts.
                if (u>76 and v<12+(u-76)*.65) or (u>87 and v<31):
                    continue
                h=self.base((u,v))
                if h is None:
                    continue
                surface=self.adjusted((u,v),h)
                local_points.append((u,v,surface)); stamps[i,j]=len(local_points)-1
                delta.append(surface-h)
        faces=[]; mat=[]
        for i in range(74):
            for j in range(42):
                corners=[stamps.get(key) for key in ((i,j),(i+1,j),(i+1,j+1),(i,j+1))]
                if any(k is None for k in corners):
                    continue
                for tri in ((corners[0],corners[1],corners[2]),(corners[0],corners[2],corners[3])):
                    faces.append(tri)
                    mid=tuple(sum(local_points[k][axis] for k in tri)/3 for axis in (0,1))
                    road=min(dist_segment(mid,a,b) for a,b in self.road)
                    apron=min(dist_segment(mid,a,b) for a,b in zip(self.apron,self.apron[1:]))
                    mat.append("path" if road<2.65 else "tile" if apron<5.2 and mid[0]>66 else "soil")
        chunk.add(local_points,faces,"soil")
        chunk.finish=mat
        self.mesh=self.builder.mesh("494.Site.Grade",chunk,"01 场地及入口", "site","inferred",["S-BASE","S-MAP24"],walk="support")
        self.bvh=BVHTree.FromPolygons([Vector(p) for p in local_points],faces,all_triangles=True)
        total_cut=total_fill=0.
        for indices in faces:
            a,b,c=[Vector(local_points[i][:2]) for i in indices]
            area=abs((b-a).cross(c-a))*.5
            error=sum(delta[i] for i in indices)/3
            total_cut+=max(0.,-error)*area
            total_fill+=max(0.,error)*area
        self.summary={"maximum_cut_m":abs(min(delta)),"maximum_fill_m":max(delta),"sampled_surface_vertices":len(delta),
            "sampled_cut_m3":total_cut,"sampled_fill_m3":total_fill,"sample_grid_m":1.4,
            "scope":"Graded local preview grade relative to the immutable display terrain. Excludes retaining and pavement solids."}

    def sample(self,p):
        hit=self.bvh.ray_cast(Vector((*p,65.)),Vector((0,0,-1)),100.)[0]
        return None if hit is None else hit.z

    def z(self,p):
        z=self.sample(p)
        if z is None:
            raise ValueError(f"No proposed saved surface at {p}")
        return z


def site_entry(builder,site,l2):
    info=builder.concept["site"]
    an,bn,bs,sa=info["stair_outline_uv_m"]
    foot=info["stair_foot_uv_m"]
    bottom=site.z(foot)
    z0=bottom+.015
    groups="01 场地及入口"
    source_ids=["S-MAP24","S-ENTRY23","S-ENTRY14","S-EXAM"]
    split=21
    levels=[]
    top_north=[]; top_south=[]
    z_values=[]
    body,trim=Parts(),Parts()

    def rail_edge(low,high,t,offset):
        x,y=mix(low,high,t)
        return (x+.44*math.sin(math.pi*t), y+offset*math.sin(math.pi*t))

    for i in range(split):
        t0,t1=i/split,(i+1)/split
        y0,zl=rail_edge(bn,an,t0,.30),rail_edge(bs,sa,t0,-.60)
        y1,zr=rail_edge(bn,an,t1,.30),rail_edge(bs,sa,t1,-.60)
        z=z0+(l2-z0)*(i+1)/split
        body.prism([y0,zl,zr,y1],min(site.z(mix(y0,zl,.5))-.22,z-.35),z,"concrete")
        nosing_a,nosing_b=mix(y0,y1,.082),mix(zl,zr,.082)
        trim.beam((*nosing_a,z+.009),(*nosing_b,z+.009),.044,.012,"lime")
        centre=mix(mix(y0,zl,.5),mix(y1,zr,.5),.50)
        levels.append((*centre,z))
        top_north.append(mix(y0,zl,.015)); top_south.append(mix(zl,y0,.037)); z_values.append(z)
    top_north.append(an); top_south.append(sa); z_values.append(l2)
    builder.mesh("494.Entry.01.RealSteps",body,groups,"stair","photo_estimated",source_ids,walk="support",level="L2")
    builder.mesh("494.Entry.02.Nosings",trim,groups,"stair_finish","photo_estimated",source_ids,level="L2")
    rail(builder,"494.Entry.03.SouthStoneBalusters",groups,top_south,z_values,1.03,source_ids,"L2",state="photo_estimated",spacing=.27,classic=True)
    for index,p in enumerate((top_south[0],top_south[-1])):
        pillar=Parts()
        z=z_values[0 if index==0 else -1]
        pillar.box(p[0]-.16,p[1]-.16,z-.09,p[0]+.16,p[1]+.16,z+.15,"lime")
        pillar.tube((*p,z+.11),(*p,z+.93),.108,"lime",14,.087)
        pillar.tube((*p,z+.93),(*p,z+1.06),.125,"lime",14,.10)
        builder.mesh(f"494.Entry.03.Newel{index+1}",pillar,groups,"post","photo_estimated",source_ids,walk="obstacle",level="L2")
    # The retaining screen is thicker than a rail, with two documented outlines facing out toward the road.
    back, crest, courses=Parts(),Parts(),Parts()
    for i,(a,b) in enumerate(zip(top_north,top_north[1:])):
        line=WallLine(a,b,.53)
        high0=max(z_values[i]+.83,z0+3.63+2.36*i/split)
        high1=max(z_values[i+1]+.83,z0+3.63+2.36*(i+1)/split)
        floor0=site.z(a)-.19; floor1=site.z(b)-.19
        line.panel(back,[(0,floor0),(line.length,floor1),(line.length,high1),(0,high0)],"concrete",(-.06,.266))
        line.panel(crest,[(0,high0-.06),(line.length,high1-.06),(line.length,high1+.054),(0,high0+.054)],"lime",(-.36,.365))
        for layer in range(11):
            low=z0-.055+layer*.535
            top=min(low+.512,high0-.045,high1-.045)
            if top-low>.06:
                start=.011 if (i+layer)%3==0 else .002
                line.strip(courses,start,line.length-.006,low,top,"lime",(.265,.286))
    builder.mesh("494.Entry.04.NorthCurvedRetainingScreen",back,groups,"wall","photo_estimated",source_ids,walk="obstacle",level="L2")
    builder.mesh("494.Entry.05.NorthCoping",crest,groups,"coping","photo_estimated",source_ids,level="L2")
    builder.mesh("494.Entry.05.NorthFacingCoursePanels",courses,groups,"moulding","photo_estimated",source_ids,level="L2")
    archline=WallLine(top_north[-1],top_north[0],.28)
    low=z0+.26
    height=z0+3.16
    arch_list=[hole(archline,archline.length*f,width=3.72,low=low,high=height,crown=1.86,kind="open",priority="documented") for f in (.28,.70)]
    arc_wall,edges,backing,bearings=Parts(),Parts(),Parts(),Parts()
    headers(archline,arc_wall,arch_list,z0-.22,z0+3.38,"concrete",(.035,.267))
    from geometry_296 import arc_profile
    for detail in arch_list:
        curve=arc_profile(detail)
        left,right=detail["s"]-1.86,detail["s"]+1.86
        arc_face=[(left,low),(right,low),*reversed(curve)]
        # The public design brief describes two surfaces for mounting reliefs, not open arches.
        archline.panel(backing,arc_face,"wall",(.011,.132))
        builder.geometry_qa.setdefault("north_arch_recesses",[]).append({"width_m":detail["width"],"height_m":detail["hi"]-detail["lo"],
            "crown_m":detail["arch"],"outside":builder.world(archline.xyz(detail["s"],.338,low+1.32)),
            "inside":builder.world(archline.xyz(detail["s"],-.072,low+1.32)),"back_id":"494.Entry.06.ArchedOpaqueBacking"})
        for (a,b),(c,d) in zip(curve,curve[1:]):
            archline.panel(edges,[(a,b),(c,d),(c,d+.101),(a,b+.101)],"lime",(.265,.306))
        for s in (detail["s"]-1.86,detail["s"]+1.86):
            archline.strip(edges,s-.038,s+.038,low,height-1.86,"lime",(.264,.306))
    builder.mesh("494.Entry.06.ArchedNorthRecessPair",arc_wall,groups,"wall","documented",["S-ARCH14","S-ENTRY23","S-MAP24"],walk="obstacle",level="L2")
    builder.mesh("494.Entry.06.ArchedOpaqueBacking",backing,groups,"wall","inferred",["S-ARCH14","S-ENTRY23"],walk="obstacle",level="L2")
    builder.mesh("494.Entry.07.ArchedStoneSurrounds",edges,groups,"moulding","photo_estimated",["S-ARCH14","S-ENTRY14"],level="L2")
    for j,at in enumerate((.33,archline.length*.489,archline.length-.33),1):
        uv=archline.xyz(at,.195,0)[:2]
        z=site.z(uv)
        archline.strip(bearings,at-.23,at+.23,z-.30,z0+3.49,"concrete",(.13,.374))
        builder.geometry_qa.setdefault("pillar_contacts",[]).append({"id":f"north_arch_end_{j}","expected":builder.world((*uv,z))})
    builder.mesh("494.Entry.07.ArchPanelBearingEnds",bearings,groups,"post","inferred",["S-ARCH14","S-MAP24"],walk="obstacle",level="L2")
    bridge=Parts()
    bridge.prism(info["approach_landing_uv_m"],l2-.40,l2,"concrete")
    door_pad=[(53.64,30.57),(54.32,30.57),(54.32,33.10),(53.64,33.10)]
    bridge.prism(door_pad,l2-.255,l2,"lime")
    builder.mesh("494.Entry.08.CurvedEntryBridge",bridge,groups,"floor","photo_estimated",source_ids,walk="support",level="L2")
    sidepts=info["approach_landing_uv_m"]
    rail(builder,"494.Entry.09.BridgeSouthBalustrade",groups,sidepts[5:],l2,.96,source_ids,"L2",state="photo_estimated",classic=True,spacing=.28)
    rail(builder,"494.Entry.10.BridgeNorthParapet",groups,sidepts[:5],l2,1.05,source_ids,"L2",state="photo_estimated",spacing=.25)
    support=Parts()
    for u,v in ((57.95,31.72),(64.01,32.56)):
        base=site.z((u,v))
        support.box(u-.37,v-.38,base-.22,u+.37,v+.38,base+.13,"concrete")
        support.tube((u,v,base+.115),(u,v,l2-.40),.25,"concrete",16)
        support.box(u-.30,v-.30,l2-.51,u+.30,v+.30,l2-.395,"lime")
        builder.geometry_qa.setdefault("pillar_contacts",[]).append({"id":f"bridge_{u}","expected":builder.world((u,v,base))})
    builder.mesh("494.Entry.11.BridgeBearingPiers",support,groups,"column","inferred",source_ids,walk="obstacle",level="L1")
    paving=Parts()
    for i in range(18):
        for j in range(30):
            u=78.35+i*.71; v=27.8+j*.71
            if polygon_distance((u+.34,v+.34),[an,bn,bs,sa])<1.1 or polygon_distance((u+.34,v+.34),[(78,34),(84,32),(91,35),(91,47),(80,45)])>.4:
                continue
            cells=rect(u+.008,v+.008,u+.69,v+.69)
            zs=[site.sample(p) for p in cells]
            if any(h is None for h in zs):
                continue
            hi=[(*p,z+.017) for p,z in zip(cells,zs)]
            lo=[(x,y,z-.062) for x,y,z in hi]
            paving.loft(lo,hi,"concrete" if (i+3*j)%17==0 else "tile")
    builder.mesh("494.Entry.12.PavedForecourt",paving,groups,"site_finish","inferred",source_ids,walk="support",level="L1")
    raw=info["entry_path_uv_m"]
    bridge_axis=[raw[3],(67.2,33.05),(65.7,33.11),*raw[4:]]
    route=[(*uv,site.z(uv)) for uv in raw[:3]]+levels+[(*uv,l2) for uv in bridge_axis]
    builder.geometry_qa["stair_support"].append({"kind":"external","id":"494.Entry.01.RealSteps","stations":[builder.world(x) for x in levels],"riser_count":split,"difference_m":l2-z0})
    return route


def courtyard(builder,site,l1):
    zone="01 场地及入口"
    pattern=Parts()
    # The floor surrounds planted pockets and a clear east-west walking strip.
    pattern.box(13.91,13.59,l1-.24,48.29,15.22,l1,"tile")
    pattern.box(13.91,21.73,l1-.24,48.29,23.53,l1,"tile")
    pattern.box(13.91,15.22,l1-.24,15.72,21.73,l1,"tile")
    pattern.box(46.57,15.22,l1-.24,48.29,21.73,l1,"tile")
    pattern.box(15.72,15.22,l1-.24,46.57,17.36,l1,"tile")
    builder.mesh("494.Court.Paving",pattern,zone,"floor","inferred",["S-MAP24","S-BASE","S-GARDEN14"],walk="support",level="L1")
    planting=Parts()
    for i,(u,v,r) in enumerate(((21.64,19.47,1.88),(30.86,19.33,1.65),(40.22,19.45,1.70))):
        for a,b in zip(range(16),range(1,17)):
            q=[(u+r*math.cos(math.tau*j/16),v+r*math.sin(math.tau*j/16)) for j in (a,b)]
            planting.beam((*q[0],l1+.12),(*q[1],l1+.12),.14,.21,"concrete")
        planting.tube((u,v,l1-.21),(u,v,l1+.025),r-.08,"lawn",24)
        stem,branches=Parts(),Parts()
        root=site.z((u,v))
        stem.tube((u,v,root-.05),(u+.14,v+.2,l1+3.05+i*.33),.122,"wood",11,.082)
        for k in range(6):
            a=k*math.tau/6+i*.40
            x,y=u+math.cos(a)*(1.4+.16*(k%2)),v+math.sin(a)*1.50
            z=l1+3.69+i*.25+.48*(k%3)
            stem.tube((u+.12,v+.16,l1+2.12+i*.18),(x,y,z),.053,"wood",8,.023)
            for n in range(5):
                angle=(n+.36*k)*math.tau/5
                pos=(x+.62*math.cos(angle),y+.63*math.sin(angle))
                branches.ellipsoid((*pos,z+.10+.18*(n%3)),(.70+.11*((k+n)%3),.68+.085*(n%2),.69+.12*(k%2)),"plant",11,6)
        builder.mesh(f"494.Court.Tree{i+1}.Trunk",stem,zone,"planting","inferred",["S-GARDEN14","S-ESRI","S-AIR24"],walk="obstacle",level="L1")
        builder.mesh(f"494.Court.Tree{i+1}.Canopy",branches,zone,"planting","inferred",["S-GARDEN14","S-ESRI","S-AIR24"],level="L1")
    builder.mesh("494.Court.Planters",planting,zone,"garden","inferred",["S-MAP24","S-GARDEN14"],walk="obstacle",level="L1")
