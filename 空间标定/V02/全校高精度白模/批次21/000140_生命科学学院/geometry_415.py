from math import cos, sin, pi
import json

import bpy
from mathutils import Vector


class Builder:
    def __init__(self, campus, plan):
        self.campus = campus
        self.plan = plan
        frame = plan["frame_world"]
        self.origin = frame["xy0_m"]
        self.u = frame["positive_u"]
        self.v = frame["positive_v"]
        self.parts = {}
        self.collections = {}
        self.controls = []
        self.rooms = []
        self.paths = []
        self.contacts = []
        self.stats = {}
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = bpy.context.scene
        self.scene.name = "415 旧生物楼"
        self.scene.unit_settings.system = "METRIC"
        self.scene.unit_settings.scale_length = 1.0
        self.root = bpy.data.collections.new("Campus_Model")
        self.scene.collection.children.link(self.root)
        self.palette = self.materials()
        for group in ("Site", "Envelope", "Roof", "Statuary", "L1", "L2", "L3", "L4"):
            collection = bpy.data.collections.new(group)
            self.root.children.link(collection)
            self.collections[group] = collection

    def xyz(self, point):
        x, y, z = point
        return (self.origin[0] + x*self.u[0] + y*self.v[0],
                self.origin[1] + x*self.u[1] + y*self.v[1], z)

    @staticmethod
    def materials():
        colors = {
            "Wall": (.75,.727,.684), "Pier": (.79,.766,.718), "Soffit": (.66,.662,.64),
            "Stone": (.83,.825,.785), "Plinth": (.61,.611,.585), "Roof": (.64,.665,.635),
            "RoofTile": (.71,.742,.70), "RoofEnd": (.74,.741,.714), "Reveal": (.61,.60,.566),
            "Sash": (.51,.522,.501), "Glass": (.35,.408,.397), "Louvre": (.672,.660,.621),
            "Floor": (.73,.733,.703), "Inside": (.82,.82,.78), "Pave": (.63,.645,.621),
            "Tarmac": (.49,.51,.492), "Lawn": (.58,.603,.545), "Earth": (.657,.664,.609),
            "Statuary": (.84,.826,.767), "Pedestal": (.49,.508,.495), "Text": (.69,.7,.641),
            "Fabric": (.65,.669,.639), "Wood": (.725,.697,.647), "Hardware": (.46,.499,.471),
            "Ceiling": (.873,.869,.82), "Screen": (.898,.905,.854), "Book": (.61,.627,.59),
        }
        result = {}
        for name,color in colors.items():
            mat = bpy.data.materials.new(name)
            mat.diffuse_color = (*color, 1.0)
            mat.use_nodes = True
            shader = mat.node_tree.nodes.get("Principled BSDF")
            shader.inputs["Base Color"].default_value = (*color,1.0)
            shader.inputs["Roughness"].default_value = .28 if name == "Glass" else .72
            if name == "Glass":
                shader.inputs["Metallic"].default_value = .22
            result[name] = mat
        return result

    def mesh(self, cid, verts, faces, material, group, role, source, state="inferred", walk=None,
             room=None, tag=None, smooth=False):
        if not faces or cid in self.parts:
            raise ValueError(f"Empty or repeated component {cid}")
        mesh = bpy.data.meshes.new(cid)
        mesh.from_pydata([self.xyz(v) for v in verts], [], faces)
        mesh.update()
        obj = bpy.data.objects.new(cid, mesh)
        self.collections[group].objects.link(obj)
        mesh.materials.append(self.palette[material])
        if smooth:
            for poly in mesh.polygons:
                poly.use_smooth = True
        obj["part_id"] = self.campus["part_id"]
        obj["entity_id"] = self.campus["entity_id"]
        obj["geometry_revision"] = self.campus["geometry_revision"]
        obj["component_id"] = cid
        obj["role"] = role
        obj["evidence_state"] = state
        obj["source_ids_json"] = json.dumps(list(source))
        obj["display_group"] = group
        if tag:
            obj["display_tag"] = tag
        if walk:
            obj["walk_role"] = walk
        if room:
            obj["room_id"] = room
        self.parts[cid] = obj
        return obj

    def solid(self, cid, unit, material, group, role, source, **kwargs):
        return self.mesh(cid, unit.vertices, unit.faces, material, group, role, source, **kwargs)

    def box(self, cid, rect, material, group, role, source, **kwargs):
        unit = Mesh()
        unit.box(*rect)
        return self.solid(cid, unit, material, group, role, source, **kwargs)

    def checkpoint(self,cid,expected,index=0):
        self.controls.append({"component_id":cid, "vertex_index":index,
                              "expected_xyz":[round(q,8) for q in self.xyz(expected)]})

    def route(self,cid,level,points,clearance=.19):
        self.paths.append({"id":cid, "level":level, "clearance_m":clearance,
                           "points":[[round(q,7) for q in self.xyz(p)] for p in points]})

    def contact(self,cid,point):
        self.contacts.append({"id":cid,"xyz":[round(q,7) for q in self.xyz(point)]})


class Mesh:
    def __init__(self):
        self.vertices = []
        self.faces = []

    def geometry(self,vertices,faces):
        offset = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(i + offset for i in face) for face in faces)

    def prism(self,poly,bottom,top):
        if top <= bottom or len(poly)<3:
            raise ValueError((poly,bottom,top))
        if signed_area(poly) < 0:
            poly = poly[::-1]
        count = len(poly)
        verts = [(x,y,z) for z in (bottom,top) for x,y in poly]
        faces = [tuple(reversed(range(count))),tuple(range(count,2*count))]
        faces += [(i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count)]
        self.geometry(verts,faces)

    def box(self,x0,x1,y0,y1,z0,z1):
        if x1-x0<.00001 or y1-y0<.00001 or z1-z0<.00001:
            return
        self.prism([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],z0,z1)

    def polygon_in_plane(self, poly, start, end, to_xyz):
        count=len(poly)
        verts=[to_xyz(x,y,depth) for depth in (start,end) for x,y in poly]
        faces=[tuple(reversed(range(count))),tuple(range(count,2*count))]+[
            (i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count)]
        origin=Vector(to_xyz(0.0,0.0,0.0))
        basis=[Vector(to_xyz(*p))-origin for p in [(1,0,0),(0,1,0),(0,0,1)]]
        if basis[0].cross(basis[1]).dot(basis[2])<0:
            faces=[face[::-1] for face in faces]
        self.geometry(verts,faces)

    def block_in_plane(self,s0,s1,d0,d1,z0,z1,to_xyz):
        if min(s1-s0,d1-d0,z1-z0)<.00001:
            return
        self.polygon_in_plane([(s0,z0),(s1,z0),(s1,z1),(s0,z1)],d0,d1,to_xyz)

    def between(self,a,b,radius=.025,sides=10):
        a, b = Vector(a), Vector(b)
        axis = b - a
        if axis.length < .00001:
            return
        axis.normalize()
        p = axis.cross(Vector((0,0,1)))
        if p.length < .002:
            p = axis.cross(Vector((0,1,0)))
        p.normalize()
        q = axis.cross(p)
        vs=[]
        for center in (a,b):
            for i in range(sides):
                t=i*2*pi/sides
                vs.append(tuple(center+radius*(cos(t)*p+sin(t)*q)))
        self.geometry(vs,[tuple(reversed(range(sides))),tuple(range(sides,2*sides))]+[
            (i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides)])

    def ellipse(self,x,y,z,r1,r2,height,sides=28):
        self.prism([(x+r1*cos(i*2*pi/sides),y+r2*sin(i*2*pi/sides)) for i in range(sides)],z,z+height)

    def frustum(self,x,y,z1,z2,a,b,c,d):
        self.geometry([(x+dx,y+dy,z) for z,w,g in [(z1,a,b),(z2,c,d)]
                       for dx,dy in [(-w,-g),(w,-g),(w,g),(-w,g)]],
                       [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])

    def transform(self,transform):
        self.vertices = [transform(*v) for v in self.vertices]
        origin=Vector(transform(0.0,0.0,0.0))
        basis=[Vector(transform(*p))-origin for p in [(1,0,0),(0,1,0),(0,0,1)]]
        if basis[0].cross(basis[1]).dot(basis[2])<0:
            self.faces=[face[::-1] for face in self.faces]
        return self


def signed_area(poly):
    return .5*sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))


def interior(point,poly):
    x,y=point
    return sum((a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]
               for a,b in zip(poly,poly[1:]+poly[:1]))%2==1


def level_slab(poly,holes,z,depth=.23):
    xs=sorted(set([p[0] for p in poly]+[p for h in holes for p in h[:2]]))
    ys=sorted(set([p[1] for p in poly]+[p for h in holes for p in h[2:]]))
    cells={}
    for i,(x0,x1) in enumerate(zip(xs,xs[1:])):
        for j,(y0,y1) in enumerate(zip(ys,ys[1:])):
            x,y=(x0+x1)/2,(y0+y1)/2
            if interior((x,y),poly) and not any(a<x<b and c<y<d for a,b,c,d in holes):
                cells[i,j]=(x0,x1,y0,y1)
    mesh=Mesh()
    indices={}
    def vertex(p):
        if p not in indices:
            indices[p]=len(mesh.vertices)
            mesh.vertices.append(p)
        return indices[p]
    for (i,j),(x0,x1,y0,y1) in cells.items():
        b0,b1,b2,b3,t0,t1,t2,t3 = [vertex((x,y,k)) for k in (z-depth,z)
                               for x,y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]]
        mesh.faces.extend([(b3,b2,b1,b0),(t0,t1,t2,t3)])
        for side,face in [
            ((i,j-1),(b0,b1,t1,t0)),((i+1,j),(b1,b2,t2,t1)),
            ((i,j+1),(b2,b3,t3,t2)),((i-1,j),(b3,b0,t0,t3)),
        ]:
            if side not in cells:
                mesh.faces.append(face)
    return mesh
