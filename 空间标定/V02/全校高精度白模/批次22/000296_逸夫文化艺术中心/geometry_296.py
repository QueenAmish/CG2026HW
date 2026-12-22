import json
import math

import bpy
from mathutils import Matrix, Vector


MATERIALS = {
    "wall": (.71,.69,.65), "lime": (.89,.87,.81), "concrete": (.76,.75,.70), "rail": (.64,.65,.64),
    "dark": (.30,.34,.35), "roof": (.55,.59,.55), "glass": (.53,.64,.65), "tile": (.79,.78,.73),
    "path": (.68,.70,.65), "soil": (.68,.70,.61), "plant": (.63,.69,.57), "wood": (.78,.74,.65),
    "seat": (.67,.68,.68), "white": (.93,.92,.87), "metal": (.57,.61,.62), "av": (.36,.42,.41),
    "lamp": (.98,.98,.93), "board": (.51,.57,.53), "lawn": (.72,.75,.64),
    "seminar_neutral": (.86,.86,.86), "seminar_trim": (.66,.66,.66),
    "seminar_lamp": (.95,.95,.95), "seminar_charcoal": (.37,.37,.37),
}


def read(path):
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def rect(u0,v0,u1,v1):
    return [(u0,v0),(u1,v0),(u1,v1),(u0,v1)]


class Parts:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.finish = []

    def add(self, vertices, polygons, finish):
        start = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(index + start for index in p) for p in polygons)
        self.finish.extend([finish] * len(polygons))

    def prism(self, boundary, lo, hi, finish="concrete"):
        if hi - lo <= .0005:
            return
        pts = list(boundary)
        if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(pts,pts[1:]+pts[:1])) < 0:
            pts.reverse()
        n = len(pts)
        self.add([(*p,z) for z in (lo,hi) for p in pts],
            [tuple(reversed(range(n))),tuple(range(n,2*n))] + [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],finish)

    def loft(self, bottom, top, finish="concrete"):
        n = len(top)
        self.add(list(bottom)+list(top), [tuple(reversed(range(n))),tuple(range(n,2*n))]
             + [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)], finish)

    def box(self, u0,v0,z0,u1,v1,z1,finish="concrete"):
        if u1-u0 > .0005 and v1-v0 > .0005:
            self.prism(rect(u0,v0,u1,v1),z0,z1,finish)

    def beam(self, first, last, width, depth=None, finish="lime"):
        a,b = Vector(first), Vector(last)
        run=b-a
        if run.length <= .0005:
            return
        axis=run.normalized()
        reference=Vector((0.,0.,1.)) if abs(axis.z)<.96 else Vector((0.,1.,0.))
        cross=axis.cross(reference).normalized()
        vertical=cross.cross(axis).normalized()
        cross*=width*.5
        vertical*=(depth if depth is not None else width)*.5
        points=[(-cross-vertical),(-cross+vertical),(cross+vertical),(cross-vertical)]
        self.loft([a+p for p in points],[b+p for p in points],finish)

    def tube(self, first,last,r,finish="metal",segments=12,r2=None):
        a,b=Vector(first),Vector(last)
        axial=b-a
        if axial.length <= .0005:
            return
        axis=axial.normalized()
        ref=Vector((0,0,1)) if abs(axis.z)<.92 else Vector((0,1,0))
        ux=axis.cross(ref).normalized()
        uy=axis.cross(ux).normalized()
        pcs=[ux*math.cos(i*math.tau/segments)+uy*math.sin(i*math.tau/segments) for i in range(segments)]
        self.loft([a+r*p for p in pcs],[b+(r2 if r2 is not None else r)*p for p in pcs],finish)

    def ellipsoid(self,center,radii,finish="plant",sectors=12,rings=6):
        a,b,c=center
        x,y,z=radii
        vertices=[(a,b,c-z)]
        for j in range(1,rings):
            height=-math.pi*.5+math.pi*j/rings
            for k in range(sectors):
                phase=math.tau*k/sectors
                vertices.append((a+x*math.cos(height)*math.cos(phase),b+y*math.cos(height)*math.sin(phase),c+z*math.sin(height)))
        vertices.append((a,b,c+z))
        faces=[]
        last=len(vertices)-1
        for k in range(sectors):
            n=(k+1)%sectors
            faces.append((0,1+n,1+k))
            for j in range(rings-2):
                q=1+j*sectors
                faces.append((q+k,q+n,q+sectors+n,q+sectors+k))
            q=1+(rings-2)*sectors
            faces.append((q+k,q+n,last))
        self.add(vertices,faces,finish)


class Builder:
    def __init__(self, scene, model, diag, campus, concept):
        self.scene=scene
        self.collection=model
        self.diag=diag
        self.campus=campus
        self.concept=concept
        self.groups={}
        self.objects={}
        self.geometry_qa={"openings":[],"stair_support":[],"wall_junctions":[]}
        frame=concept["local_building_frame"]
        u,v,o=frame["u_unit"],frame["v_unit"],frame["origin_xy_m"]
        self.matrix=Matrix(((u[0],v[0],0,o[0]),(u[1],v[1],0,o[1]),(0,0,1,0),(0,0,0,1)))
        self.palette={}
        for name,rgb in MATERIALS.items():
            mat=bpy.data.materials.new(name)
            mat.diffuse_color=(*rgb,1.)
            self.palette[name]=mat

    def world(self, point):
        return tuple(self.matrix @ Vector(point))

    def local(self, point):
        return tuple(self.matrix.inverted() @ Vector(point))

    def group(self,name):
        if name not in self.groups:
            self.groups[name]=bpy.data.collections.new(name)
            self.collection.children.link(self.groups[name])
        return self.groups[name]

    def mesh(self, ident, shape, group, role, state, source_ids, walk=None, room=None, level=None):
        if not shape.faces:
            return None
        if ident in self.objects:
            raise ValueError(f"Duplicate component {ident}")
        mesh=bpy.data.meshes.new(ident)
        mesh.from_pydata(shape.vertices, [], shape.faces)
        mesh.update()
        finishes=list(dict.fromkeys(shape.finish))
        finish_index={name:i for i,name in enumerate(finishes)}
        for name in finishes:
            mesh.materials.append(self.palette[name])
        if len(finishes)>1:
            mesh.polygons.foreach_set("material_index",[finish_index[name] for name in shape.finish])
        obj=bpy.data.objects.new(ident,mesh)
        self.group(group).objects.link(obj)
        obj.matrix_world=self.matrix
        obj["part_id"]=self.campus["part_id"]
        obj["entity_id"]=self.campus["entity_id"]
        obj["geometry_revision"]=self.campus["geometry_revision"]
        obj["component_id"]=ident
        obj["role"]=role
        obj["evidence_state"]=state
        obj["source_ids_json"]=json.dumps(list(dict.fromkeys(source_ids)),ensure_ascii=False,separators=(",",":"))
        if walk:
            obj["walk_role"]=walk
        if room:
            obj["room_id"]=room
        if level:
            obj["level_id"]=level
        self.objects[ident]=obj
        return obj

    def box(self, ident, bounds, group, role, state, source_ids, finish="concrete", **attrs):
        shape=Parts()
        shape.box(*bounds,finish)
        return self.mesh(ident,shape,group,role,state,source_ids,**attrs)


class WallLine:
    def __init__(self, a, b, thickness):
        self.a=Vector(a)
        vector=Vector(b)-self.a
        self.length=vector.length
        self.axis=vector.normalized()
        self.cross=Vector((-self.axis.y,self.axis.x))
        self.thickness=thickness

    def xyz(self, s, t, z):
        u,v=self.a+s*self.axis+t*self.cross
        return (u,v,z)

    def axes_s(self, uv):
        return (Vector(uv)-self.a).dot(self.axis)

    def panel(self, mesh, outline, finish, depth=None):
        n=len(outline)
        a,b=depth or (-self.thickness*.5,self.thickness*.5)
        verts=[self.xyz(s,t,z) for t in (a,b) for s,z in outline]
        mesh.add(verts,[tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)],finish)

    def strip(self, mesh, first,last,bottom,top, finish, depth=None):
        if last-first>.0005 and top-bottom>.0005:
            self.panel(mesh,[(first,bottom),(last,bottom),(last,top),(first,top)],finish,depth)


def hole(body, datum, *, width, low, high, kind="window", crown=.0, priority="inferred", divisions=2):
    offset=body.axes_s(datum) if not isinstance(datum,(float,int)) else datum
    return {"s":offset,"width":width,"lo":low,"hi":high,"kind":kind,"arch":crown,"state":priority,"divisions":divisions}


def headers(sector, shell, openings, z0,z1, finish, depth=None):
    last=0.
    for h in sorted(openings,key=lambda h:h["s"]):
        s,t=h["s"]-h["width"]*.5,h["s"]+h["width"]*.5
        if not (last-.002 <= s < t <= sector.length+.001 and z0-.002 <= h["lo"] < h["hi"] <= z1+.002):
            raise ValueError(f"Opening outside wall {s},{t}, last {last}, wall {sector.length} and heights {h['lo'],h['hi'],z0,z1}")
        sector.strip(shell,last,s,z0,z1,finish,depth)
        sector.strip(shell,s,t,z0,h["lo"],finish,depth)
        if h["arch"]:
            samples=arc_profile(h)
            for (a,x),(b,y) in zip(samples,samples[1:]):
                sector.panel(shell,[(a,x),(b,y),(b,z1),(a,z1)],finish,depth)
        else:
            sector.strip(shell,s,t,h["hi"],z1,finish,depth)
        last=t
    sector.strip(shell,last,sector.length,z0,z1,finish,depth)


def arc_profile(h,n=16):
    return [(h["s"]-h["width"]*.5*math.cos(math.pi*i/n), h["hi"]-h["arch"]+h["arch"]*math.sin(math.pi*i/n)) for i in range(n+1)]


def openings_frame(sector, h, frame, aperture):
    s,t=h["s"]-h["width"]*.5,h["s"]+h["width"]*.5
    base,top=h["lo"],h["hi"]
    edge=.056
    front=-sector.thickness*.5
    if h["kind"]=="open":
        return
    for at in (s,t):
        sector.strip(frame,at-edge,at+edge,base,top-h["arch"],"lime",(front-.028,front+.105))
    if h["arch"]:
        arc=arc_profile(h)
        for (a,z),(b,w) in zip(arc,arc[1:]):
            sector.panel(frame,[(a,z-edge*.65),(b,w-edge*.65),(b,w+edge),(a,z+edge)],"lime",(front-.028,front+.105))
    else:
        sector.strip(frame,s,t,top-edge,top+edge,"lime",(front-.028,front+.105))
    if h["kind"]=="door":
        if h.get("leaf",True):
            hinge=Vector(sector.xyz(s+.055,sector.thickness*.55,base+.06))
            hinge_top=hinge+Vector((0.,0.,top-base-.12))
            leaf_dir=(.26*sector.axis-.965*sector.cross).normalized()
            k=Vector((leaf_dir.x,leaf_dir.y,0))*min(.70,h["width"]*.60)
            across=Vector((-leaf_dir.y,leaf_dir.x,0))*.044
            aperture.loft([hinge,hinge+k,hinge+k+across,hinge+across],[hinge_top,hinge_top+k,hinge_top+k+across,hinge_top+across],"wood")
            aperture.tube(hinge+k*.87+Vector((0.,0.,1.0)),hinge+k*.87+across+Vector((0.,0.,1.0)),.024,"dark",8)
        return
    sector.strip(frame,s-.08,t+.08,base-.05,base+.058,"lime",(front-.09,front+.135))
    gl=(-.014,.014)
    if h["arch"]:
        arch=arc_profile(h)
        outline=[(s+.02,base+.03),(t-.02,base+.03)]+[(a,z-.027) for a,z in reversed(arch)]
        sector.panel(aperture,outline,"glass",gl)
    else:
        sector.strip(aperture,s+.026,t-.026,base+.02,top-.02,"glass",gl)
    for j in range(1,h["divisions"]):
        at=s+(t-s)*j/h["divisions"]
        to=top-h["arch"]+h["arch"]*math.sqrt(max(0.,1-(2*j/h["divisions"]-1)**2))
        sector.strip(frame,at-.024,at+.024,base+.02,to-.012,"rail",(-.052,.028))
    if top-base>1.2:
        h0=base+(top-base)*.53
        sector.strip(frame,s+.03,t-.03,h0-.024,h0+.024,"rail",(-.048,.029))


def wall_line(builder, label, group, sector, z0,z1, openings=(), *, sources, state="inferred", finish="wall", level=None, furnish=True, material_depth=None):
    shell,frame,infill=Parts(),Parts(),Parts()
    headers(sector,shell,openings,z0,z1,finish,material_depth)
    body=builder.mesh(label,shell,group,"wall",state,sources,walk="obstacle",level=level)
    for h in openings:
        if furnish:
            openings_frame(sector,h,frame,infill)
        z=h["lo"]+(h["hi"]-h["lo"])*(.33 if h["arch"] else .48)
        if h["kind"] in {"door","window","open"}:
            builder.geometry_qa["openings"].append({"wall_id":label,"kind":h["kind"],"source_ids":sources,
                "centre":builder.world(sector.xyz(h["s"],0.,z)),"outer":builder.world(sector.xyz(h["s"],-sector.thickness*.65,z)),
                "inner":builder.world(sector.xyz(h["s"],sector.thickness*.65,z)),"width_m":h["width"]})
    builder.mesh(label+".frame",frame,group,"window_frame",state,sources,walk="obstacle",level=level)
    builder.mesh(label+".leaf_glass",infill,group,"opening_infill",state,sources,walk="obstacle",level=level)
    return body


def rail(builder,label,group,pts,base,height,sources,level=None,state="inferred", spacing=.18, classic=False):
    segment=Parts()
    for i,(a,b) in enumerate(zip(pts,pts[1:])):
        z0,z1=(base,base) if isinstance(base,(float,int)) else (base[i],base[i+1])
        segment.beam((*a,z0+height),(*b,z1+height),.107,.103,"lime")
        segment.beam((*a,z0+.12),(*b,z1+.12),.10,.08,"concrete")
        dist=math.dist(a,b)
        n=max(1,math.ceil(dist/spacing))
        for j in range(n):
            t=(j+.47)/n
            u,v=(a[0]*(1-t)+b[0]*t,a[1]*(1-t)+b[1]*t)
            z=z0*(1-t)+z1*t
            if classic:
                segment.tube((u,v,z+.12),(u,v,z+.33),.047,"lime",10,.032)
                segment.tube((u,v,z+.33),(u,v,z+.60),.032,"lime",10,.052)
                segment.tube((u,v,z+.60),(u,v,z+height-.04),.052,"lime",10,.034)
            else:
                segment.tube((u,v,z+.14),(u,v,z+height-.03),.022,"rail",8)
    return builder.mesh(label,segment,group,"guard",state,sources,walk="obstacle",level=level)
