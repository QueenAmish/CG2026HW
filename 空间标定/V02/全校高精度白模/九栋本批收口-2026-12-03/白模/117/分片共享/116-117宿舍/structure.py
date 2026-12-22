"""New dorm building structure, curtain-free window voids, and real floors and circulation."""

from math import floor

from dorm_mesh import Geometry, frame_opening, glazing
from rear_window_117 import make_window


def add(rig,key,geo,role,mat,**kwargs):
    return rig.create(key,geo,role,mat,**kwargs)


def rectangle_cells(rectangles,cuts=()):
    xs=sorted({r[i] for r in [*rectangles,*cuts] for i in (0,2)})
    ys=sorted({r[i] for r in [*rectangles,*cuts] for i in (1,3)})
    def inside(p,r):
        return r[0]<p[0]<r[2] and r[1]<p[1]<r[3]
    for a,b in zip(xs,xs[1:]):
        for c,d in zip(ys,ys[1:]):
            m=((a+b)/2,(c+d)/2)
            if any(inside(m,r) for r in rectangles) and not any(inside(m,r) for r in cuts):
                yield a,c,b,d


def slab_mesh(rectangles,cuts,bottom,top):
    mesh=Geometry()
    for a,b,c,d in rectangle_cells(rectangles,cuts):
        mesh.box(a,c,b,d,bottom,top)
    return mesh


def strips(points):
    for i,(a,b) in enumerate(zip(points,points[1:])):
        dx,dy=b[0]-a[0],b[1]-a[1]
        if abs(dx)>.001 and abs(dy)<.001:
            yield i,"x",min(a[0],b[0]),max(a[0],b[0]),a[1],1 if dx>0 else -1
        elif abs(dy)>.001:
            yield i,"y",min(a[1],b[1]),max(a[1],b[1]),a[0],-1 if dy>0 else 1


def opening_door(geo,opening,axis,normal,thickness,inward,glass=None,ext=False,transom_panes=1):
    left,right,base,top=opening
    offset=min(normal,normal+inward*thickness)+.021
    depth=max(.054,thickness-.042)
    frame_opening(geo,opening,offset,depth,axis,width=.048,open_floor=True)
    edge=normal+.026*inward
    leaves=(left+.079,right-.081) if right-left>1.58 else (left+.074,)
    transom=top-.38 if ext else top-.05
    for i,x in enumerate(leaves):
        reach=min(.84,(right-left)/len(leaves)-.17)
        q0,q1=sorted((edge,edge+inward*reach))
        if ext:
            geo.between(x-.025,x+.025,q0,q1,base+.018,base+.074,axis)
            geo.between(x-.025,x+.025,q0,q1,transom-.055,transom-.014,axis)
            for y in (q0+.022,q1-.022):
                geo.between(x-.026,x+.026,y-.020,y+.020,base+.055,transom-.021,axis)
            glass.between(x-.008,x+.009,q0+.039,q1-.039,base+.073,transom-.049,axis)
        else:
            geo.between(x-.022,x+.022,q0,q1,base+.018,transom-.013,axis)
        for side in (-1,1):
            u=x+side*.041
            y=edge+inward*(reach-.11)
            a=(u,y,base+.90) if axis=="x" else (y,u,base+.90)
            b=(u,y,base+1.245) if axis=="x" else (y,u,base+1.245)
            geo.tube(a,b,.013,9)
    if ext:
        geo.between(left+.046,right-.046,offset,offset+depth,transom-.022,transom+.022,axis)
        if transom_panes==1:
            glass.between(left+.05,right-.05,offset+.018,offset+.034,transom+.023,top-.049,axis)
        else:
            door_left,door_right=left+.046,right-.046
            span=(door_right-door_left)/transom_panes
            boundaries=[door_left+span*i for i in range(transom_panes+1)]
            half_stile=.020
            for u in boundaries[1:-1]:
                geo.between(u-half_stile,u+half_stile,offset+.009,offset+.045,
                            transom+.016,top-.040,axis)
            # Glazing overlaps the inner rebate by 2 mm to connect to all sides.
            tolerance=half_stile-.002
            for i,(a,b) in enumerate(zip(boundaries,boundaries[1:])):
                u0=a+tolerance if i else a
                u1=b-tolerance if i+1<transom_panes else b
                glass.between(u0,u1,offset+.018,offset+.034,
                              transom+.020,top-.046,axis)


def wall(rig,key,axis,lo,hi,line,inward,z,top,*,windows=(),doors=(),depth=.15,
         exterior=False,material=None,brick_detail=False,source=None,controls=False,
         door_transom_panes=1, room_window=None):
    shell,frames,panes,trim,leaves,brick= (Geometry() for _ in range(6))
    back=line+inward*depth
    rig.wall_bands(shell,lo,hi,min(line,back),max(line,back),z,top,
                   [*(row[:4] for row in windows),*doors],axis)
    for bay, (a, b, c, d, n) in enumerate(windows, 1):
        sampled_bay = room_window is not None and bay == room_window["bay_index"]
        clear=(a,b,c,d)
        off=min(line,back)+depth*.43
        if sampled_bay:
            make_window(rig, clear, off, .079, axis, room_window)
        else:
            glazing(frames,panes,clear,off,.079,axis,panes=n,transom=d-c>1.28)
        inside=line+inward*(depth+.036)
        outside=line-inward*.087
        trim.between(a-.065,b+.065,min(inside,outside),max(inside,outside),c-.056,c+.004,axis)
        drip0,drip1=sorted((line-inward*.073,line-inward*.046))
        trim.between(a-.051,b+.051,drip0,drip1,c-.069,c-.039,axis)
        l,h=sorted((line-inward*.022,line+inward*.051))
        trim.between(a-.076,b+.076,l,h,d,d+.066,axis)
        if sampled_bay:
            continue
        # The inner sliding sash sits forward of the primary extrusion. The
        # latch and overlapping mid-rails stay in the reveal.
        for s in range(n):
            left=a+s*(b-a)/n+.048
            right=a+(s+1)*(b-a)/n-.048
            loc=off+.036 if s%2 else off-.021
            frame_opening(frames,(left,right,c+.054,d-.059),loc,.027,axis,width=.018)
            if d-c>1.12:
                trim.between(right-.063,right-.035,loc+.024,loc+.058,c+.59,c+.711,axis)
    for opening in doors:
        opening_door(leaves,opening,axis,line,depth,inward,panes,ext=exterior,
                     transom_panes=door_transom_panes)
    structural=add(rig,key,shell,"wall",material or ("facing" if exterior else "interior"),
                   src=source,walk="obstacle")
    if controls:
        points=[rig.frame.xyz(p) for p in shell.vertices]
        rig.add_checks(structural,points,(0,1,4))
    if brick_detail:
        cladding(brick,axis,lo,hi,line,inward,z,top,[*(p[:4] for p in windows),*doors])
    for suffix,part,role,mat,walk in (
        ("profile-frames",frames,"window_frame","window","obstacle"),
        ("glazing",panes,"window","pane","obstacle"),("sills-heads",trim,"sill","pilaster",None),
        ("door-sets",leaves,"door","metal" if exterior else "door","obstacle"),
        ("facing-masonry",brick,"masonry_facing","brick",None)):
        if part.faces:
            photo_entry=door_transom_panes>1 and bool(doors) and suffix in ("glazing","door-sets")
            src=[*source,"D117-ENTRY-TRANSOM-2023"] if photo_entry else source
            add(rig,key+"-"+suffix,part,role,mat,walk=walk,src=src,
                state="photo_estimated" if photo_entry else "inferred")
    return structural


def cladding(geo,axis,lo,hi,line,inward,z,top,openings):
    module=.234
    close=min(line,line-inward*.0075)
    far=max(line,line-inward*.0075)
    start=z+.01
    course=0
    while start<top-.011:
        end=min(top-.009,start+.061)
        if end-start<.012:
            break
        blocks=[(lo+.004,hi-.004)]
        for a,b,c,d in openings:
            if start<d+.006 and end>c-.006:
                split=[]
                for x,y in blocks:
                    if y<=a or x>=b:
                        split.append((x,y))
                    else:
                        if x<a:
                            split.append((x,a))
                        if b<y:
                            split.append((b,y))
                blocks=split
        shift=(course%2)*module/2
        for a,b in blocks:
            u=floor((a-shift)/module)*module+shift
            while u<b:
                x,y=max(a,u+.004),min(b,u+module-.004)
                if y-x>.020:
                    geo.between(x,y,close,far,start,end,axis)
                u+=module
        start+=.068
        course+=1


def rounded_mesh(geo,outline,above,below):
    if len(above)!=4 or len(below)!=4:
        raise ValueError("expected quadrilateral")
    geo.push([*below,*above],[(3,2,1,0),(4,5,6),(4,6,7),(0,1,5,4),
                              (1,2,6,5),(2,3,7,6),(3,0,4,7)])


def actual_site(build):
    b,surface,tag=build.rig,build.surface,build.tag
    site_ids=[]
    for key in ("site","context"):
        data=surface[key]
        group_ids={}
        for name in set(data["groups"]):
            group_ids[name]=[]
        for face,style in zip(data["faces"],data["groups"],strict=True):
            group_ids[style].append(face)
        for mat,faces in sorted(group_ids.items()):
            geo=Geometry()
            # Trim unreferenced vertices to keep separate, edit-friendly materials.
            indices=sorted({i for row in faces for i in row})
            renumber={j:i for i,j in enumerate(indices)}
            geo.push([data["vertices"][i] for i in indices],
                     [tuple(renumber[i] for i in row) for row in faces])
            name=f"{tag}-{key}-{mat}"
            add(b,name,geo,"site","paving" if mat=="paving" else "ground",world=True,
                layer=b.site if key=="site" else b.context,
                walk="support" if key=="site" else None,src=["V01/校园显示地形"])
            if key=="site":
                site_ids.append(name)
    footing=Geometry()
    for segment in surface["footing_edges_local"]:
        ix,iy=segment["inset_uv_m"]
        for (x,y,z),(u,v,h) in zip(segment["nodes"],segment["nodes"][1:]):
            border=[(x,y),(u,v),(u+ix,v+iy),(x+ix,y+iy)]
            base=[(a,c,e-.143) for (a,c),e in zip(border,(z,h,h,z))]
            top=[(a,c,build.base-.17) for a,c in border]
            if any(point[2]>build.base-.17 for point in base):
                base=[(a,c,min(h,build.base-.19)) for a,c,h in base]
            rounded_mesh(footing,border,top,base)
    obj,p=b.add(tag+"-grounded-plinth",footing,"foundation","base",layer=b.found,
                src=[tag+"-DESIGN","V01/校园显示地形"])
    b.add_checks(obj,p,(0,4,6))
    build.site_ids=site_ids


def make_front_117(build):
    rig=build.rig
    entry=build.surface["entry"]
    gate=build.gate
    x=gate.lateral
    y=gate.wall
    z=build.base
    ramp=entry["ramp_profile"]
    end=ramp["end_m"]
    start=1.43
    hw=build.options["entry_half_width_m"]
    land,plate,noses,guard,cover,brackets,drain= (Geometry() for _ in range(7))
    land.box(x-hw-.84,x+hw+.84,y-.008,y+start,z-.299,z)
    ln=[(x-hw,y+start),(x+hw,y+start),(x+hw,y+end),(x-hw,y+end)]
    rise=[z,z,ramp["edge_z_m"][1],ramp["edge_z_m"][0]]
    rounded_mesh(plate,ln,[(a,b,c) for (a,b),c in zip(ln,rise)],
                 [(a,b,c-.174) for (a,b),c in zip(ln,rise)])
    for side in (-1,1):
        a=x+side*(hw-.092)
        low=ramp["edge_z_m"][0 if side<0 else 1]
        guard.tube((a,y+.18,z+1.037),(a,y+start,z+1.037),.024,12)
        guard.tube((a,y+start,z+1.037),(a,y+end-.059,low+1.042),.024,12)
        for i in range(22):
            d=.18+i*(end-.26)/22
            rr=z+max(0,d-start)/(end-start)*(low-z)
            guard.tube((a,y+d,rr+.003),(a,y+d,rr+1.031),.012,8)
            if i%4==0:
                guard.box(a-.033,a+.033,y+d-.031,y+d+.031,rr,rr+.018)
    for a in (x-hw-.81,x+hw+.81):
        b=x-hw+.04 if a<x else x+hw-.04
        guard.tube((a,y+start-.039,z+1.037),(b,y+start-.039,z+1.037),.022,11)
        for j in range(6):
            c=a+(b-a)*j/6
            guard.tube((c,y+start-.039,z),(c,y+start-.039,z+1.037),.012,8)
    cover.box(x-1.82,x+1.82,y-.048,y+1.365,z+2.711,z+2.841)
    cover.box(x-1.855,x+1.855,y+1.339,y+1.412,z+2.697,z+2.864)
    for a in (x-1.34,x+1.34):
        brackets.box(a-.049,a+.049,y-.028,y+.081,z+2.504,z+2.749)
        brackets.tube((a,y+.065,z+2.603),(a,y+1.071,z+2.743),.032,9)
    for i in range(20):
        a=x-hw+.046+i*(2*hw-.067)/20
        level=ramp["edge_z_m"][0]+(a-(x-hw))/(2*hw)*(ramp["edge_z_m"][1]-ramp["edge_z_m"][0])
        drain.box(a,a+.047,y+end-.027,y+end+.038,level-.014,level+.001)
    fixtures=[("door-landing",land,"stair","paving","support"),
              ("north-ramp",plate,"ramp","floor","support"),
              ("bluegray-ramp-rails",guard,"handrail","metal","obstacle"),
              ("entrance-canopy",cover,"canopy","structure",None),
              ("entrance-canopy-bracing",brackets,"equipment_bracket","metal",None),
              ("entry-drain-grid",drain,"drain","metal",None)]
    for name,mesh,role,mat,walk in fixtures:
        add(rig,build.tag+"-"+name,mesh,role,mat,layer=rig.site,walk=walk,
            src=[build.tag+"-EXTERIOR",build.tag+"-DESIGN"])
    tail=[tuple(row) for row in entry["approach_local"] if row[1]>y+end+.012]
    tail.extend([(x,y+end,ramp["center_z_m"]),
                 (x,y+(start+end)/2,(z+ramp["center_z_m"])/2),
                 (x,y+start,z),(x,y+.24,z),(x,build.cy,z)])
    build.path("north-campus-way-to-lobby","L1",tail,.27)


class Stair:
    def __init__(self, name, left,right,front,flight=2.51,landing=1.16):
        self.name=name
        self.left=left
        self.right=right
        self.front=front
        self.run=flight
        self.back=front+flight+landing
        aisle=(right-left-.222)/2
        self.walk_ranges=((left+.006,left+aisle),(right-aisle,right-.006))
        self.hole=(left,front,right,self.back)

    def install(self,build,index,z,top):
        rig=build.rig
        stem=f"{build.tag}-L{index+1}-{self.name}"
        flight,rails,noses,waist=(Geometry() for _ in range(4))
        ranges=self.walk_ranges
        x1,x2=((a+b)/2 for a,b in ranges)
        y0,y1=self.front,self.front+self.run
        if index+1==len(build.floors):
            guard=Geometry()
            for a,b in (((self.left,y0),(self.left,self.back)),
                        ((self.left,self.back),(self.right,self.back)),
                        ((self.right,y0),(self.right,self.back)),
                        ((self.left,y0),(ranges[0][1],y0))):
                guard.tube((*a,z+.96),(*b,z+.96),.024,10)
                for t in (.0,.32,.67,1.):
                    u,v=(a[i]+t*(b[i]-a[i]) for i in (0,1))
                    guard.tube((u,v,z-.031),(u,v,z+.96),.016,8)
            add(rig,stem+"-last-floor-guards",guard,"handrail","metal",walk="obstacle")
            return
        high=build.floors[index+1]
        risers=18
        step=(high-z)/risers
        count=risers//2-1
        mid=z+(count+1)*step
        pitch=self.run/count
        path=[(x1,y0-.24,z)]
        rails_z=[]
        for side,(lo,hi) in enumerate(ranges):
            a=z if side==0 else mid
            poly=[]
            for i in range(count):
                low=y0+i*pitch if side==0 else y1-(i+1)*pitch
                top_step=a+(i+1)*step
                flight.box(lo,hi,low,low+pitch,top_step-step-.19,top_step)
                edge=low if side==0 else low+pitch-.022
                noses.box(lo+.026,hi-.026,edge,edge+.022,top_step-.028,top_step+.002)
                poly.append(((lo+hi)/2,low+pitch/2,top_step))
            if side==0:
                path.extend(poly)
                path.extend([(x1,y1+.52,mid),(x2,y1+.52,mid)])
            else:
                path.extend(poly)
                path.append((x2,y0-.24,high))
            for xx in (lo+.04,hi-.04):
                start,end=(a,mid) if side==0 else (high,mid)
                rails.tube((xx,y0,start+.94),(xx,y1,end+.94),.026,9)
                for j in range(9):
                    v=j/8
                    u=y0+v*(y1-y0)
                    h=start+v*(end-start)
                    rails.tube((xx,u,h-.022),(xx,u,h+.94),.014,8)
            lower_start,lower_end=(a,mid) if side==0 else (high,mid)
            underside=[(lo,y0,lower_start-.26),(hi,y0,lower_start-.26),
                       (hi,y1,lower_end-.26),(lo,y1,lower_end-.26)]
            solid=[(x,y,h+.144) for x,y,h in underside]
            rounded_mesh(waist,None,solid,underside)
        flight.box(self.left,self.right,y1,self.back,mid-.25,mid)
        for a,b in (((self.left+.032,y1),(self.left+.032,self.back-.04)),
                    ((self.left+.032,self.back-.04),(self.right-.032,self.back-.04)),
                    ((self.right-.032,y1),(self.right-.032,self.back-.04))):
            rails.tube((*a,mid+.94),(*b,mid+.94),.026,9)
            for t in (0,.35,.65,1):
                u,v=(a[i]+t*(b[i]-a[i]) for i in (0,1))
                rails.tube((u,v,mid),(u,v,mid+.94),.014,8)
        for name,geo,role,mat,walk in (
            ("continuous-treads",flight,"stair","structure","support"),
            ("waist-slabs",waist,"structure","structure",None),
            ("tread-noses",noses,"tread_nosing","window",None),
            ("grips-and-guards",rails,"handrail","metal","obstacle")):
            add(rig,stem+"-"+name,geo,role,mat,walk=walk)
        approach=[(x1,build.cy,z),*path,(x2,build.cy,high)]
        build.path(stem+f"-to-L{index+2}",f"L{index+2}",approach,.21)


