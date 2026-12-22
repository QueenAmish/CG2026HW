"""Editable construction primitives in the survey-aligned building frame."""
import json
import math

import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


MATERIALS = {
     "masonry": (.698,.695,.681), "cream": (.905,.902,.885), "precast": (.827,.827,.814),
    "coping": (.69,.722,.708), "granite": (.61,.608,.590), "gray": (.53,.525,.51),
    "aluminum": (.42,.443,.448), "seal": (.245,.252,.252), "glass": (.56,.65,.65),
    "door_glass": (.61,.69,.685), "ceiling": (.89,.888,.873), "lamp": (.94,.937,.925),
    "floor": (.74,.724,.69), "oak": (.65,.62,.565), "laminate": (.68,.664,.64),
    "lift_s304_brushed": (.65,.663,.664), "lift_s304_mirror": (.70,.714,.721),
    "seat": (.76,.737,.705), "metal": (.37,.392,.405), "board": (.29,.308,.306),
    "white": (.90,.896,.873), "cloth": (.70,.705,.714), "rubber": (.40,.402,.408),
    "land": (.58,.598,.557), "planted": (.58,.60,.54), "soil": (.50,.505,.47),
}


class SurveyFrame:
    def __init__(self, plan):
        origin=plan[0][2]
        a,b=plan[0][4:6]
        self.origin=Vector(origin)
        self.u=Vector((b[0]-a[0],b[1]-a[1])).normalized()
        self.v=Vector((-self.u.y,self.u.x))
        self.rings=[[self.local(x,y) for x,y in ring[:-1]] for ring in plan]

    def world(self,x,y,z):
        q=self.origin+x*self.u+y*self.v
        return q.x,q.y,z

    def local(self,x,y):
        q=Vector((x,y))-self.origin
        return q.dot(self.u),q.dot(self.v)


def rectangle(x0,y0,x1,y1):
    return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]


def contains(poly,p):
    x,y=p
    count=sum(((b>y)!=(d>y)) and (x < (c-a)*(y-b)/(d-b)+a)
              for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]))
    return bool(count%2)


def triangulate(rings, vertices=(), edges=()):
    points=list(vertices)
    boundaries=list(edges)
    for ring in rings:
        start=len(points)
        points.extend(ring)
        boundaries.extend((start+i,start+(i+1)%len(ring)) for i in range(len(ring)))
    nodes,_,faces,*_=delaunay_2d_cdt([Vector(p) for p in points],boundaries,[],0,.00006)
    return [tuple(p) for p in nodes],faces


def signed_area(ring):
    return .5*sum(x*b-y*a for (x,y),(a,b) in zip(ring,ring[1:]+ring[:1]))


def outline_union(rings):
    """Return non-overlapping polygon shells and holes for the plan plates."""
    nodes,faces=triangulate(rings)
    boundary={}
    for face in faces:
        p=[nodes[i] for i in face]
        inside=(sum(q[0] for q in p)/len(p),sum(q[1] for q in p)/len(p))
        if not any(contains(ring,inside) for ring in rings):
            continue
        oriented=list(face if signed_area(p)>0 else reversed(face))
        for a,b in zip(oriented,oriented[1:]+oriented[:1]):
            key=min(a,b),max(a,b)
            if key in boundary:
                del boundary[key]
            else:
                boundary[key]=a,b
    edges=set(boundary.values())
    successors={}
    for a,b in sorted(edges):
        successors.setdefault(a,[]).append(b)
    loops=[]
    while edges:
        first,current=min(edges)
        history=[first]
        previous=first
        edges.remove((first,current))
        while current!=first:
            history.append(current)
            options=[dest for dest in successors.get(current,()) if (current,dest) in edges]
            if not options:
                raise ValueError("Unclosed design footprint.")
            x,y=nodes[current]
            dx,dy=x-nodes[previous][0],y-nodes[previous][1]
            dest=min(options,key=lambda i:math.atan2(dx*(nodes[i][1]-y)-dy*(nodes[i][0]-x),
                                                    dx*(nodes[i][0]-x)+dy*(nodes[i][1]-y)))
            edges.remove((current,dest))
            previous,current=current,dest
        ring=[nodes[i] for i in history]
        if abs(signed_area(ring))>1e-6:
            loops.append(ring)
    outers=[[r] for r in loops if signed_area(r)>0]
    for hole in (r for r in loops if signed_area(r)<0):
        containers=[i for i in outers if contains(i[0],hole[0])]
        if len(containers)!=1:
            raise ValueError("The design footprint hole lacks a unique containing shell.")
        containers[0].append(hole)
    return outers


def solid_box(bounds):
    x,y,z,a,b,c=bounds
    return ([(x,y,z),(a,y,z),(a,b,z),(x,b,z),(x,y,c),(a,y,c),(a,b,c),(x,b,c)],
            [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])


def round_ring(x,y,a,b,r,t=3):
    r=min(r,(a-x)*.47,(b-y)*.47)
    return [(u+r*math.cos(math.radians(c+j*90/t)),v+r*math.sin(math.radians(c+j*90/t)))
            for u,v,c in ((a-r,y+r,-90),(a-r,b-r,0),(x+r,b-r,90),(x+r,y+r,180))
            for j in range(t+1)]


class Assembly:
    def __init__(self):
        self.v=[]
        self.f=[]
        self.m=[]

    def mesh(self,vertices,faces,material):
        offset=len(self.v)
        self.v.extend(vertices)
        self.f.extend(tuple(i+offset for i in f) for f in faces)
        self.m.extend([material]*len(faces))

    def absorb(self,other,transform=None):
        start=len(self.v)
        self.v.extend(transform(*p) for p in other.v) if transform else self.v.extend(other.v)
        self.f.extend(tuple(i+start for i in p) for p in other.f)
        self.m.extend(other.m)

    def box(self,bounds,material):
        if min(bounds[i+3]-bounds[i] for i in range(3))>1e-5:
            vs,fs=solid_box(bounds)
            self.mesh(vs,fs,material)

    def loft(self,rings,material,cap=True):
        n=len(rings[0])
        vertices=[v for ring in rings for v in ring]
        faces=[tuple(reversed(range(n))),tuple(range(len(vertices)-n,len(vertices)))] if cap else []
        faces.extend((a+i,a+(i+1)%n,a+(i+1)%n+n,a+i+n)
                     for a in range(0,len(vertices)-n,n) for i in range(n))
        self.mesh(vertices,faces,material)

    def fillet(self,b,material,r=.026,chamfer=.005):
        x,y,z,a,t,h=b
        c=min(chamfer,(h-z)*.23,r*.48)
        self.loft([[(u,v,k) for u,v in round_ring(x+i,y+i,a-i,t-i,r-i)]
                   for i,k in ((c,z),(0,z+c),(0,h-c),(c,h))],material)

    def profile(self,pts,first,last,material,axis="z"):
        funcs={"x":lambda a,b,c:(c,a,b),"y":lambda a,b,c:(a,c,b),"z":lambda a,b,c:(a,b,c)}
        p=pts[::-1] if axis=="y" else pts
        self.loft([[funcs[axis](x,y,t) for x,y in p] for t in (first,last)],material)

    def pipe(self,path,r,material,n=10):
        p=[Vector(q) for q in path]
        rings=[]
        for i,q in enumerate(p):
            u=(p[min(i+1,len(p)-1)]-p[max(i-1,0)]).normalized()
            if i==0:
                by=Vector((0,0,1)) if abs(u.z)<.90 else Vector((0,1,0))
                v=by.cross(u).normalized()
            else:
                v=(v-u*v.dot(u)).normalized()
            w=u.cross(v)
            rings.append([tuple(q+r*(math.cos(j*math.tau/n)*v+math.sin(j*math.tau/n)*w)) for j in range(n)])
        self.loft(rings,material)

    def beam(self,a,b,width,depth,material):
        a,b=Vector(a),Vector(b)
        u=(b-a).normalized()
        v=Vector((0,0,1)).cross(u)
        if v.length<1e-6:
            v=Vector((0,1,0))
        v.normalize()
        w=u.cross(v)
        vs,fs=solid_box((0,-width/2,-depth/2,(b-a).length,width/2,depth/2))
        self.mesh([tuple(a+x*u+y*v+z*w) for x,y,z in vs],fs,material)

    def shoe(self,x,y,z,w,d):
        self.fillet((x-w/2,y-d/2,z,x+w/2,y+d/2,z+.011),"metal",.015)
        for s in (-1,1):
            u,v=x+s*w*.31,y+s*d*.3
            self.pipe(((u,v,z+.01),(u,v,z+.017)),.011,"aluminum",8)

    def slab(self,outer,holes,bottom,top,material):
        vs,faces=triangulate([outer,*holes])
        boundary=set()
        selected=[]
        for f in faces:
            cx=sum(vs[i][0] for i in f)/len(f)
            cy=sum(vs[i][1] for i in f)/len(f)
            if contains(outer,(cx,cy)) and not any(contains(h,(cx,cy)) for h in holes):
                selected.append(tuple(f))
                for a,b in zip(f,f[1:]+f[:1]):
                    if (b,a) in boundary:
                        boundary.remove((b,a))
                    else:
                        boundary.add((a,b))
        n=len(vs)
        both=[(x,y,z) for z in (bottom,top) for x,y in vs]
        self.mesh(both,[tuple(reversed(f)) for f in selected]+
                  [tuple(n+i for i in f) for f in selected]+
                  [(a,b,b+n,a+n) for a,b in sorted(boundary)],material)


class Project:
    def __init__(self,frame,identity,scene):
        self.frame=frame
        self.scene=scene
        self.ids={k:identity[k] for k in ("part_id","entity_id","geometry_revision")}
        self.root=self.group("Campus_Model",scene.collection)
        self.controls=[]
        self.openings=[]
        self.audit_contacts=[]
        self.materials={}
        for key,rgb in MATERIALS.items():
            material=bpy.data.materials.new(key)
            material.diffuse_color=(*rgb,1.)
            material.use_nodes=True
            node=material.node_tree.nodes.get("Principled BSDF")
            node.inputs["Base Color"].default_value=(*rgb,1.)
            node.inputs["Roughness"].default_value=.32 if "glass" in key else .67
            if key.startswith("lift_s304"):
                node.inputs["Metallic"].default_value=.8
                node.inputs["Roughness"].default_value=.13 if key.endswith("mirror") else .36
            if key=="lamp":
                node.inputs["Emission Color"].default_value=(.94,.94,.91,1)
                node.inputs["Emission Strength"].default_value=.35
            self.materials[key]=material

    @staticmethod
    def group(name,parent):
        col=bpy.data.collections.new(name)
        parent.children.link(col)
        return col

    def emit(self,key,group,a,role,*,warp=None,walk=None,room=None,source="YT-REBUILD",
             state="inferred",anchor=False,diagnostic=False):
        if not a.f:
            return None
        xyz=[self.frame.world(*(warp(*v) if warp else v)) for v in a.v]
        mesh=bpy.data.meshes.new(key)
        mesh.from_pydata(xyz,[],a.f)
        obj=bpy.data.objects.new(key,mesh)
        group.objects.link(obj)
        mats=list(dict.fromkeys(a.m))
        idx={key:i for i,key in enumerate(mats)}
        for k in mats:
            mesh.materials.append(self.materials[k])
        mesh.polygons.foreach_set("material_index",[idx[m] for m in a.m])
        mesh.update()
        if not diagnostic:
            obj.update_tag()
            for k,v in self.ids.items():
                obj[k]=v
            obj["component_id"]=key
            obj["role"]=role
            obj["evidence_state"]=state
            obj["source_ids_json"]=json.dumps([source] if isinstance(source,str) else list(source))
            if walk:
                obj["walk_role"]=walk
            if room:
                obj["room_id"]=room
        if anchor:
            first=a.f[0][0]
            self.controls.append({"component_id":key,"vertex_index":first,"expected_xyz":xyz[first]})
        return obj
