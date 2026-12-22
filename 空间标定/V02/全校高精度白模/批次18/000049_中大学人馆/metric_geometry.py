"""Metric mesh and semantic primitives."""

from dataclasses import dataclass
import json
import math

from mathutils import Vector
from mathutils.geometry import tessellate_polygon
import bpy


PAL = {
    "mortar":(.70,.698,.684),
    "brick":(.81,.803,.788),
    "alt":(.777,.771,.755),
    "stone":(.67,.67,.657),
    "stone_dark":(.594,.596,.584),
    "stone_light":(.735,.737,.723),
    "joint":(.49,.49,.475),
    "roof":(.425,.435,.433),
    "tile":(.554,.567,.56),
    "ridge":(.621,.642,.629),
    "post":(.487,.49,.48),
    "frame":(.294,.302,.30),
    "iron":(.43,.441,.435),
    "metal":(.578,.583,.578),
    "glass":(.47,.518,.524),
    "glass_light":(.61,.638,.64),
    "glass_mid":(.53,.557,.558),
    "panelling":(.661,.651,.625),
    "floor":(.692,.674,.632),
    "floor_alt":(.711,.694,.655),
    "ivory":(.879,.872,.84),
    "plaster":(.848,.844,.813),
    "lining":(.782,.772,.746),
    "linen":(.885,.877,.851),
    "fabric":(.771,.765,.743),
    "fabric_shadow":(.642,.636,.61),
    "equipment":(.586,.598,.586),
    "ceramic":(.914,.916,.902),
    "light":(.982,.975,.944),
    "site":(.759,.776,.739),
    "walk":(.716,.719,.692),
    "edge":(.635,.648,.616),
}


def materials(building):
    table = {}
    for key,col in PAL.items():
        mat = bpy.data.materials.new(building+" /"+key)
        mat.diffuse_color = (*col,1)
        mat.roughness = .82 if key not in {"glass","glass_mid","glass_light","ceramic"} else .48
        mat.use_nodes = True
        node=mat.node_tree.nodes.get("Principled BSDF")
        node.inputs["Base Color"].default_value = (*col,1)
        node.inputs["Roughness"].default_value = mat.roughness
        if key == "light":
            node.inputs["Emission Color"].default_value = (*col,1)
            node.inputs["Emission Strength"].default_value = .18
        table[key] = mat
    return table


def orientation(poly):
    return sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(poly,poly[1:]+poly[:1]))*.5


class MeshBuffer:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.colors = []
        self.smooths = []

    def add(self, vertices, faces, material, smooth=False):
        offset=len(self.vertices)
        self.vertices.extend(tuple(v) for v in vertices)
        for face in faces:
            self.faces.append(tuple(index+offset for index in face))
            self.colors.append(material)
            self.smooths.append(smooth)

    def box(self, x0,x1,y0,y1,z0,z1, material, matrix=None):
        if min(x1-x0,y1-y0,z1-z0) < 1e-6:
            return
        points=[(x,y,z) for z in (z0,z1)
                for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1))]
        if matrix:
            points=[matrix(*p) for p in points]
        faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        self.add(points,faces,material)

    def prism(self, poly, z0, z1, material, matrix=None, flip=False):
        if z1-z0 < 1e-6 or len(poly)<3:
            return
        ring=[]
        for coordinate in poly:
            corner=tuple(coordinate)
            if not ring or math.dist(ring[-1],corner)>1e-7:
                ring.append(corner)
        if len(ring)>3 and math.dist(ring[0],ring[-1])<1e-7:
            ring.pop()
        if len(ring)<3 or abs(orientation(ring))<1e-9:
            return
        if orientation(ring)<0:
            ring.reverse()
        vv=[Vector((x,y,0)) for x,y in ring]
        ids={tuple(p):i for i,p in enumerate(vv)}
        triangles=[[v if isinstance(v,int) else ids[tuple(v)] for v in face]
                   for face in tessellate_polygon([vv])]
        n=len(ring)
        verts=[(x,y,z) for z in (z0,z1) for x,y in ring]
        if matrix:
            verts=[matrix(*p) for p in verts]
        faces=[tuple(reversed(q)) for q in triangles] + [tuple(i+n for i in q) for q in triangles]
        faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
        self.add(verts,[tuple(reversed(f)) for f in faces] if flip else faces,material)

    def circle(self, x,y,z0,z1,r, material,n=16, theta=0):
        ring=[(x+r*math.cos(theta+i*math.tau/n), y+r*math.sin(theta+i*math.tau/n)) for i in range(n)]
        self.prism(ring,z0,z1,material)

    def tube(self, knots, radii, material, n=10, caps=True, smooth=True):
        if len(knots)<2:
            return
        centers=[Vector(p) for p in knots]
        values=[radii]*len(knots) if isinstance(radii,(float,int)) else radii
        points=[]
        for i,center in enumerate(centers):
            prev=centers[max(0,i-1)]
            nxt=centers[min(len(centers)-1,i+1)]
            tangent=(nxt-prev).normalized()
            guide=Vector((0,0,1)) if abs(tangent.z)<.89 else Vector((0,1,0))
            a=tangent.cross(guide).normalized()
            b=tangent.cross(a).normalized()
            for j in range(n):
                angle=j*math.tau/n
                points.append(center + values[i]*(math.cos(angle)*a+math.sin(angle)*b))
        faces=[]
        for row in range(len(centers)-1):
            for i in range(n):
                j=(i+1)%n
                faces.append((row*n+i,row*n+j,(row+1)*n+j,(row+1)*n+i))
        self.add(points,faces,material,smooth=smooth)
        if caps:
            off=len(points)-n
            self.add([*points[:n],*points[-n:]],[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))],material)

    def lathe(self, x,y, profiles, material, segments=24, bottom=True, top=True):
        vertices=[(x+r*math.cos(i*math.tau/segments),y+r*math.sin(i*math.tau/segments),z)
                  for z,r in profiles for i in range(segments)]
        surf=[]
        for row in range(len(profiles)-1):
            for j in range(segments):
                k=(j+1)%segments
                surf.append((row*segments+j,row*segments+k,(row+1)*segments+k,(row+1)*segments+j))
        self.add(vertices,surf,material,True)
        rings=[]
        if bottom:
            rings.append(tuple(range(segments-1,-1,-1)))
        if top:
            rings.append(tuple(range(len(vertices)-segments,len(vertices))))
        if rings:
            self.add(vertices,rings,material)

    def cushion(self, cx,cy,z0,z1,width,dep, radius, material):
        rings=[]
        for t,scale in ((0,.93),(.13,.985),(.36,1),(.72,1),(.95,.98),(1,.91)):
            rx,ry=width*scale/2,dep*scale/2
            r=min(radius,rx*.9,ry*.9)
            row=[]
            for ox,oy,base in ((rx-r,ry-r,0),(-rx+r,ry-r,90),(-rx+r,-ry+r,180),(rx-r,-ry+r,270)):
                for j in range(7):
                    a=math.radians(base+j*15)
                    row.append((cx+ox+r*math.cos(a),cy+oy+r*math.sin(a),z0+t*(z1-z0)))
            rings.append(row)
        verts=[p for row in rings for p in row]
        n=len(rings[0])
        faces=[(k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j)
               for k in range(len(rings)-1) for j in range(n)]
        self.add(verts,faces,material,True)
        self.add(verts,[tuple(range(n-1,-1,-1)),tuple(range(len(verts)-n,len(verts)))],material)

    def merge(self, other, matrix):
        offset=len(self.vertices)
        self.vertices.extend(matrix(*v) for v in other.vertices)
        self.faces.extend(tuple(offset+j for j in f) for f in other.faces)
        self.colors.extend(other.colors)
        self.smooths.extend(other.smooths)


@dataclass
class Port:
    left: float
    right: float
    bottom: float
    head: float
    rise: float = 0

    def ceiling(self, x):
        if self.rise <= 0:
            return self.head
        x=(2*x-self.left-self.right)/(self.right-self.left)
        return self.head+self.rise*math.sqrt(max(0,1-x*x))


class Face:
    """Line of the façade in building-local coordinates, ordered CCW."""

    def __init__(self, start, end):
        x,y=start
        u,v=end
        self.center = (x,y)
        self.length=math.hypot(u-x,v-y)
        self.u=((u-x)/self.length,(v-y)/self.length)
        self.n=(-self.u[1],self.u[0])

    def p(self,s,z,d=0):
        return (self.center[0]+s*self.u[0]+d*self.n[0],
                self.center[1]+s*self.u[1]+d*self.n[1],z)

    def prism(self, mesh, polygon, low, high, material):
        mesh.prism(polygon,low,high,material,matrix=self.p,flip=True)

    def band(self, mesh, s0,s1,z0,z1, low,high, material):
        self.prism(mesh, [(s0,z0),(s1,z0),(s1,z1),(s0,z1)], low,high,material)

    def wall(self, z0,z1, depth, apertures, masonry=False):
        mesh=MeshBuffer()
        cuts={0.,self.length}
        for a in apertures:
            cuts.update(x for x in (a.left,a.right) if 1e-5<x<self.length-1e-5)
            if a.rise:
                cuts.update(a.left+(a.right-a.left)*(1-math.cos(j*math.pi/32))/2 for j in range(1,32))
        cuts=sorted(c for c in cuts if 0 <= c <= self.length)
        for s,t in zip(cuts,cuts[1:]):
            mid=(s+t)/2
            openings=sorted((a for a in apertures if a.left<mid<a.right),key=lambda a:a.bottom)
            low=(z0,z0)
            for a in openings:
                b=max(z0,a.bottom)
                if b>max(low)+1e-6:
                    self.prism(mesh,[(s,low[0]),(t,low[1]),(t,b),(s,b)],0,depth,"mortar")
                low=(min(z1,a.ceiling(s)),min(z1,a.ceiling(t)))
            if z1>min(low)+1e-5:
                self.prism(mesh,[(s,low[0]),(t,low[1]),(t,z1),(s,z1)],0,depth,"mortar")
        if masonry:
            self.bricks(mesh,z0,z1,apertures)
        return mesh

    def bricks(self, mesh, z0,z1, apertures, brick_h=.071, brick_w=.237,
               depth_low=-.011,depth_high=.001):
        row=0
        while z0+row*brick_h < z1-.014:
            zb=z0+row*brick_h+.0021
            zt=min(zb+brick_h-.005,z1-.006)
            stride=-(row%2)*brick_w*.5
            while stride < self.length-.008:
                lo=max(stride+.003,.008)
                hi=min(stride+brick_w-.003,self.length-.008)
                if hi-lo>.016 and zt-zb>.012:
                    occupied=False
                    for a in apertures:
                        a0=max(a.left-.016,lo)
                        a1=min(a.right+.016,hi)
                        if a0>=a1:
                            continue
                        p=min(max((a.left+a.right)*.5,a0),a1)
                        overlap=zt>=a.bottom-.015 and zb<=a.ceiling(p)+.015
                        if overlap:
                            occupied=True
                            break
                    if not occupied:
                        mat="alt" if (row*17+int(stride*73))%13 in {1,5,6} else "brick"
                        self.band(mesh,lo,hi,zb,zt,depth_low,depth_high,mat)
                stride+=brick_w
            row+=1

    def fan(self, mesh, center, spring, rx, rz, thickness, pieces, material, depth=-.045, offset=0):
        rx+=offset
        rz+=offset
        for i in range(pieces):
            a=i*math.pi/pieces+.005
            b=(i+1)*math.pi/pieces-.005
            xy=[(center+rx*math.cos(a),spring+rz*math.sin(a)),
                (center+(rx+thickness)*math.cos(a),spring+(rz+thickness)*math.sin(a)),
                (center+(rx+thickness)*math.cos(b),spring+(rz+thickness)*math.sin(b)),
                (center+rx*math.cos(b),spring+rz*math.sin(b))]
            self.prism(mesh,xy,depth,.018,material)

    def line(self,mesh,coords,r,material,d=-.07,n=10):
        mesh.tube([self.p(x,z,d) for x,z in coords],r,material,n=n)

    def rhombus(self, mesh,s,z,w,h,depth=-.042):
        self.prism(mesh, [(s-w/2,z),(s,z-h/2),(s+w/2,z),(s,z+h/2)],depth,.002,"stone")


class Builder:
    def __init__(self, scene, campus, config, mat):
        self.scene=scene
        self.campus=campus
        self.coord=config["transformation"]
        self.materials=mat
        self.root=bpy.data.collections.new("Campus_Model")
        scene.collection.children.link(self.root)
        self.groups={}
        self.objects={}
        self.initial_vertices={}
        self.records={"rooms":[], "paths":[], "levels":[], "control_points":[]}
        self.room_index={}

    def xyz(self,p):
        a,b,c=p
        u,v,t=(self.coord[k] for k in ("u","v","translation"))
        return (t[0]+a*u[0]+b*v[0],t[1]+a*u[1]+b*v[1],c)

    def collection(self, heading):
        if heading not in self.groups:
            result=bpy.data.collections.new(heading)
            self.root.children.link(result)
            self.groups[heading]=result
        return self.groups[heading]

    def emit(self,key,name,buffer,role,source,status="inferred",level="",walk=None,room=None,group=None):
        if key in self.objects:
            raise ValueError(f"duplicate component ID {key}")
        if not buffer.faces:
            raise ValueError(f"missing geometry {key}")
        mesh=bpy.data.meshes.new(name+" / mesh")
        geometry=[self.xyz(v) for v in buffer.vertices]
        self.initial_vertices[key]=geometry[:5]
        mesh.from_pydata(geometry,[],buffer.faces)
        assigned=list(dict.fromkeys(buffer.colors))
        for tag in assigned:
            mesh.materials.append(self.materials[tag])
        indices={tag:i for i,tag in enumerate(assigned)}
        for f,tag,smooth in zip(mesh.polygons,buffer.colors,buffer.smooths,strict=True):
            f.material_index=indices[tag]
            f.use_smooth=smooth
        mesh.update()
        obj=bpy.data.objects.new(name,mesh)
        target=self.collection(group or ("F-"+level if level else "Architecture"))
        target.objects.link(obj)
        for field in ('part_id', 'entity_id', 'geometry_revision'):
            obj[field] = self.campus[field]
        obj["component_id"]=key
        obj["role"]=role
        obj["source_ids_json"]=json.dumps(list(source),ensure_ascii=False)
        obj["evidence_state"] = {"diagram_aligned_display": "photo_estimated", "diagram_and_image_derived_display": "photo_estimated",
                                 "observed_tier_display_dims_inferred": "photo_estimated", "observed_silhouette_inferred_exact_use": "photo_estimated",
                                 "documented_use_approximate_location": "documented", "diagram_location_display_grade": "photo_estimated",
                                 "frozen_context": "documented"}.get(status, status if status in ("inferred", "documented", "photo_estimated", "measured") else "inferred")
        obj["evidence_detail"] = status
        obj["model_level"]=level
        obj["component_group"]=target.name
        if walk:
            obj["walk_role"]=walk
        if room:
            obj["room_id"]=room
            self.room_index[room]["fixture_ids"].append(key)
        self.objects[key]=obj
        return obj

    def room(self,key,level,name,use,rect,state="inferred"):
        a,b,c,d=rect
        data={"id":key,"level":level,"name":name,"use":use,
              "state": "documented" if state == "documented_use_approximate_location" else "inferred", "evidence_detail": state,
              "fixture_ids":[],"local_limits_xy_m":[a,b,c,d]}
        self.room_index[key]=data
        self.records["rooms"].append(data)

    def path(self,id,level,points,width=.15):
        self.records["paths"].append({"id":id,"level":level,"points":[self.xyz(v) for v in points],
                                      "clearance_m":width})

    def control(self,key,idx):
        xyz=self.initial_vertices[key][idx]
        self.records["control_points"].append({"component_id":key,"vertex_index":idx,"expected_xyz":xyz})


def basic_rails(mesh, a,b, z, height=.90, interval=.153):
    ax,ay=a
    bx,by=b
    d=math.hypot(bx-ax,by-ay)
    if d<.04:
        return
    mesh.tube([(ax,ay,z+height),(bx,by,z+height)],.034,"frame",12)
    mesh.tube([(ax,ay,z+.14),(bx,by,z+.14)],.015,"iron",9)
    count=max(2,int(d/interval)+1)
    for j in range(count+1):
        t=j/count
        x=ax+t*(bx-ax)
        y=ay+t*(by-ay)
        mesh.lathe(x,y,[(z,.021),(z+.05,.025),(z+.16,.012),(z+height-.025,.013)],"iron",9)
