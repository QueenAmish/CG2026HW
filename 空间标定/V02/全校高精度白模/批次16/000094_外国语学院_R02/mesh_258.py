"""米制构件缓冲和场景语义登记，复用本校校园模型交付接口。"""

import json
import math

from mathutils import Vector
from mathutils.geometry import tessellate_polygon
import bpy


PAL = {
    "mortar":(.719,.708,.688),
    "brick":(.755,.745,.724),
    "alt":(.759,.750,.734),
    "stone":(.67,.67,.657),
    "stone_dark":(.594,.596,.584),
    "stone_light":(.735,.737,.723),
    "joint":(.49,.49,.475),
    "roof":(.521,.526,.517),
    "tile":(.554,.567,.56),
    "ridge":(.621,.642,.629),
    "post":(.487,.49,.48),
    "frame":(.294,.302,.30),
    "iron":(.43,.441,.435),
    "glass":(.47,.518,.524),
    "glass_light":(.61,.638,.64),
    "glass_mid":(.513,.553,.555),
    "panelling":(.641,.637,.609),
    "floor":(.692,.674,.632),
    "floor_alt":(.711,.694,.655),
    "ivory":(.879,.872,.84),
    "plaster":(.821,.813,.784),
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


def materials():
    table = {}
    for key,col in PAL.items():
        mat = bpy.data.materials.new("258 / "+key)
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
        is_loop=len(centers)>3 and (centers[-1]-centers[0]).length<1.e-6
        if is_loop:
            centers.pop()
            values=values[:-1]
        points=[]
        last_axis=None
        for i,center in enumerate(centers):
            prev=centers[(i-1)%len(centers)] if is_loop else centers[max(0,i-1)]
            nxt=centers[(i+1)%len(centers)] if is_loop else centers[min(len(centers)-1,i+1)]
            tangent=(nxt-prev).normalized()
            if last_axis is None:
                guide=Vector((0,0,1)) if abs(tangent.z)<.89 else Vector((0,1,0))
                side=tangent.cross(guide).normalized()
            else:
                side=last_axis-(last_axis.dot(tangent))*tangent
                if side.length<1.e-6:
                    guide=Vector((0,0,1)) if abs(tangent.z)<.89 else Vector((0,1,0))
                    side=tangent.cross(guide)
                side.normalize()
            last_axis=side
            vertical=tangent.cross(side).normalized()
            for j in range(n):
                angle=j*math.tau/n
                points.append(center + values[i]*(math.cos(angle)*side+math.sin(angle)*vertical))
        faces=[]
        for row in range(len(centers) if is_loop else len(centers)-1):
            next_row=(row+1)%len(centers)
            for i in range(n):
                j=(i+1)%n
                faces.append((row*n+i,row*n+j,next_row*n+j,next_row*n+i))
        if caps and not is_loop:
            first=len(points)-n
            faces.extend((tuple(range(n-1,-1,-1)),tuple(range(first,first+n))))
        self.add(points,faces,material,smooth=smooth)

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



class Face:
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
        obj["evidence_state"] = status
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
              "state": "documented" if state == "documented" else "inferred", "evidence_detail": state,
              "fixture_ids":[],"local_limits_xy_m":[a,b,c,d]}
        self.room_index[key]=data
        self.records["rooms"].append(data)

    def path(self,id,level,points,width=.15):
        self.records["paths"].append({"id":id,"level":level,"points":[self.xyz(v) for v in points],
                                      "clearance_m":width})

    def control(self,key,idx):
        xyz=self.initial_vertices[key][idx]
        self.records["control_points"].append({"component_id":key,"vertex_index":idx,"expected_xyz":xyz})

