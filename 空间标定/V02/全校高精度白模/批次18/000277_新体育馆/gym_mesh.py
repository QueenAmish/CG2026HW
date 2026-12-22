"""Local-metre mesh construction and saved-manifest bookkeeping for SYSU South gym 369."""
from __future__ import annotations

import gzip
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

U, V = 0, 1
SRC_FROZEN = "V01/校园显示地形"
FACADE = {"S":"GYM369-SOUTH","E":"GYM369-EAST","N":"GYM369-NORTH","W":"GYM369-WEST"}
LIGHTS = {
    "wall": (0.69, .675, .646), "recess":(.535,.525,.498), "trim":(.80,.792,.752),
    "plinth":(.70,.717,.713), "roof":(.445,.485,.474),"seam":(.506,.534,.522),
    "glass":(.38,.48,.49),"frame":(.58,.617,.60), "structure":(.42,.453,.459),
    "floor":(.72,.70,.656),"site":(.565,.589,.547),"paver":(.636,.647,.625),
    "road":(.492,.507,.504),"lawn":(.554,.585,.537), "soil":(.50,.527,.479),
    "wall_inside":(.777,.756,.705),"screen":(.28,.338,.345),"court":(.776,.739,.651),
    "line":(.90,.892,.853),"alternate":(.595,.658,.633),"alternate2":(.631,.587,.54),
    "seat_high":(.586,.612,.624),"seat_mid":(.481,.535,.556),"seat_low":(.710,.709,.655),
    "seat_temp":(.596,.570,.533),"metal":(.555,.583,.581),"fabric":(.70,.699,.669),
}

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def make_collection(name, parent):
    result = bpy.data.collections.new(name)
    parent.children.link(result)
    return result

class Solid:
    def __init__(self):
        self.vertices, self.faces, self.indices = [], [], []

    def append(self, vertices, faces, mat=0):
        start=len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(start+i for i in face) for face in faces)
        self.indices.extend([mat]*len(faces))

    def box(self, x0,y0,z0,x1,y1,z1, mat=0):
        if min(x1-x0,y1-y0,z1-z0)<=1.e-7:
            return
        self.append([(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
                     (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],
                    [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)

    def prism(self, polygon, lo,hi, mat=0):
        if not polygon or hi-lo<=1.e-7:
            return
        n=len(polygon)
        area=sum(polygon[i][0]*polygon[(i+1)%n][1]-polygon[(i+1)%n][0]*polygon[i][1] for i in range(n))
        ring = polygon if area>=0 else polygon[::-1]
        vertices=[(x,y,z) for z in (lo,hi) for x,y in ring]
        caps=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
        walls=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        self.append(vertices,caps+walls,mat)

    def face_prism(self, polygon, start,end, place, mat=0):
        """Extrude a counterclockwise tangent-height polygon across a facade."""
        count=len(polygon)
        if count<3 or end-start<1.e-6:
            return
        area=sum(polygon[i][0]*polygon[(i+1)%count][1]-polygon[(i+1)%count][0]*polygon[i][1] for i in range(count))
        ring=polygon if area>0 else polygon[::-1]
        pts=[place(u,n,z) for n in (start,end) for u,z in ring]
        caps=[tuple(reversed(range(count))),tuple(range(count,2*count))]
        sides=[(i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count)]
        a=Vector(place(0,0,0))
        tangent=Vector(place(1,0,0))-a
        outward=Vector(place(0,1,0))-a
        vertical=Vector(place(0,0,1))-a
        faces=caps+sides if tangent.cross(vertical).dot(outward)>0 else [tuple(reversed(f)) for f in caps+sides]
        self.append(pts,faces,mat)

    def bar(self, start,end,radius, sides=8, mat=0):
        a,b=Vector(start),Vector(end)
        direct=b-a
        if direct.length<1.e-6 or radius<=0:
            return
        direct.normalize()
        normal=Vector((0,0,1))
        if abs(direct.dot(normal))>.86:
            normal=Vector((0,1,0))
        x=direct.cross(normal).normalized()
        y=direct.cross(x).normalized()
        angles=[math.tau*j/sides for j in range(sides)]
        pts=[tuple(point+radius*(math.cos(t)*x+math.sin(t)*y)) for point in (a,b) for t in angles]
        faces=[tuple(reversed(range(sides))),tuple(range(sides,2*sides))]
        faces.extend((i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides))
        self.append(pts,faces,mat)

    def ring(self, center, radius, thickness, plane="xy", count=36, mat=0):
        c=Vector(center)
        if plane=="xy": ax,ay=Vector((1,0,0)),Vector((0,1,0))
        elif plane=="xz": ax,ay=Vector((1,0,0)),Vector((0,0,1))
        else: ax,ay=Vector((0,1,0)),Vector((0,0,1))
        points=[c+radius*(math.cos(math.tau*i/count)*ax+math.sin(math.tau*i/count)*ay) for i in range(count)]
        for a,b in zip(points,points[1:]+points[:1]):
            self.bar(a,b,thickness,6,mat)

    def rotated_boxes(self, specs, pt, angle, mat=0):
        c,s=math.cos(angle),math.sin(angle)
        scratch=Solid()
        for bounds in specs:
            scratch.box(*bounds)
        self.append([(pt[0]+c*x-s*y,pt[1]+s*x+c*y,pt[2]+z) for x,y,z in scratch.vertices],scratch.faces,mat)

    def extend(self, solid):
        if not solid.vertices:
            return
        start=len(self.vertices)
        self.vertices.extend(solid.vertices)
        self.faces.extend(tuple(start+i for i in face) for face in solid.faces)
        self.indices.extend(solid.indices)

def facade_place(side, half):
    """Direction normal points outward; local tangent increases east or north."""
    if side=="S":
        return lambda t,n,z:(t,-half-n,z)
    if side=="N":
        return lambda t,n,z:(t,half+n,z)
    if side=="E":
        return lambda t,n,z:(half+n,t,z)
    return lambda t,n,z:(-half-n,t,z)

def panel(g,a,b,z0,z1,lo,hi,place,mat=0):
    if b>a and z1>z0:
        g.face_prism([(a,z0),(b,z0),(b,z1),(a,z1)],lo,hi,place,mat)

def rect_points(rect):
    a,b,c,d=rect
    return [(a,b),(c,b),(c,d),(a,d)]

def ring_slab(g, outer, inner, z0,z1, mat=0):
    x0,y0,x1,y1=outer
    ix0,iy0,ix1,iy1=inner
    for box in [(x0,y0,ix0,y1),(ix1,y0,x1,y1),(ix0,y0,ix1,iy0),(ix0,iy1,ix1,y1)]:
        g.box(box[0],box[1],z0,box[2],box[3],z1,mat)

class Model:
    def __init__(self, folder):
        self.folder=Path(folder)
        self.input=read(self.folder/"campus_input.json")
        self.d=read(self.folder/"预审骨架.json")
        self.z=self.d["z"]
        self.r=self.d["extents_uv"]
        self.center=self.d["coordinates"]["center_xy"]
        self.u=self.d["coordinates"]["u_east"]
        self.v=self.d["coordinates"]["v_north"]
        self.ids=set()
        self.mesh={}
        self.fixture_ids={}
        self.control=[]
        self.paths=[]
        self.contacts=[]
        self.levels=[]
        self.rooms=[]
        self.meta={}
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene=bpy.context.scene
        self.scene.name="Gymnasium_369"
        self.scene.unit_settings.system="METRIC"
        self.scene.unit_settings.scale_length=1.
        self.scene["coordinate_note"]="EPSG:32649, V01 米制原点; EGM2008 project display"
        self.scene["part_id"]=self.input["part_id"]
        self.root=make_collection("Campus_Model",self.scene.collection)
        self.static=make_collection("Review_Context",self.scene.collection)
        self.layers={}
        for key in ["SITE","PLINTH","ENVELOPE","DORMSIDE","ROOF","TRUSS","B1","L1","L2","L3",
                    "B1_FURN","B1_CEILING","L1_FURN","L2_FURN","L3_FURN","BOWL","BOWL_UPPER","PLAY","SOUND"]:
            self.layers[key]=make_collection("GYM_369_"+key,self.root)
        self.materials={}
        for key,color in LIGHTS.items():
            m=bpy.data.materials.new("GYM369_"+key)
            m.diffuse_color=(*color,1.0)
            m.use_nodes=True
            bs=m.node_tree.nodes.get("Principled BSDF")
            bs.inputs["Base Color"].default_value=(*color,1.0)
            bs.inputs["Roughness"].default_value=.47 if key not in {"glass","metal"} else .30
            if key=="metal":
                bs.inputs["Metallic"].default_value=.50
            self.materials[key]=m
        self.scene.render.film_transparent=False
        self.scene.world=bpy.data.worlds.new("369 neutral world")
        self.scene.world.color=(.32,.32,.32)

    def w(self, xyz):
        x,y,z=xyz
        return (self.center[0]+self.u[0]*x+self.v[0]*y,self.center[1]+self.u[1]*x+self.v[1]*y,z)

    def local(self, xyz):
        x,y,z=xyz
        x,y=x-self.center[0],y-self.center[1]
        return (x*self.u[0]+y*self.u[1],x*self.v[0]+y*self.v[1],z)

    def create(self, comp,label,role,layer,g,materials,state,source, walk=None,room=None, anchors=(), tags=None,
               smoothing=False):
        if comp in self.ids or not g.faces:
            raise ValueError(f"Empty or repeated component {comp}")
        self.ids.add(comp)
        mesh=bpy.data.meshes.new(comp)
        mesh.from_pydata([self.w(p) for p in g.vertices],(),g.faces)
        mesh.update()
        mesh.validate()
        for material in materials:
            mesh.materials.append(self.materials[material])
        for polygon,index in zip(mesh.polygons,g.indices):
            polygon.material_index=index
            if smoothing: polygon.use_smooth=True
        obj=bpy.data.objects.new(label,mesh)
        self.layers[layer].objects.link(obj)
        obj["part_id"]=self.input["part_id"]
        obj["entity_id"]=self.input["entity_id"]
        obj["geometry_revision"]=self.input["geometry_revision"]
        obj["component_id"]=comp
        obj["role"]=role
        obj["evidence_state"]=state
        obj["source_ids_json"]=json.dumps([source] if isinstance(source,str) else source,ensure_ascii=False)
        if walk:
            obj["walk_role"]=walk
        if tags:
            for key,value in tags.items():
                obj[key]=value
        if room:
            obj["room_id"]=room
            self.fixture_ids.setdefault(room,[]).append(comp)
        self.mesh[comp]=obj
        for i in anchors:
            self.control.append({"component_id":comp,"vertex_index":i,"expected_xyz":list(self.w(g.vertices[i]))})
        return obj

    def box(self,comp,label,role,layer,bounds,material,state,source,**kwargs):
        g=Solid()
        g.box(*bounds)
        return self.create(comp,label,role,layer,g,[material],state,source,**kwargs)

    def path(self,key,level,points,buffer=.2,info=None):
        r={"id":key,"level":level,"points":[self.w(p) for p in points],"clearance_m":buffer}
        if info:
            r["description"]=info
        self.paths.append(r)

    def site_contact(self,key,p,description):
        self.contacts.append({"id":key,"xyz":self.w(p),"description":description})

    def save(self):
        manifest={k:self.input[k] for k in ("part_id","entity_id","geometry_revision")}
        manifest.update({"display_revision":"GYM-369-R02","name":"新体育馆 369 栋",
             "scene":self.scene.name,"collection":"Campus_Model","levels":self.levels,
             "control_points":self.control,"paths":self.paths,"site_contacts":self.contacts,"rooms":self.rooms,
             "coordinate_detail":self.d["coordinates"],"production_notes":self.meta})
        self.scene.render.image_settings.file_format="PNG"
        self.scene.render.resolution_x=1480
        self.scene.render.resolution_y=1040
        self.scene.render.resolution_percentage=100
        self.scene.view_settings.view_transform="Standard"
        self.scene.render.engine="BLENDER_WORKBENCH"
        sh=self.scene.display.shading
        sh.light="STUDIO"
        sh.color_type="MATERIAL"
        sh.show_cavity=True
        sh.cavity_type="BOTH"
        sh.curvature_ridge_factor=1.25
        sh.curvature_valley_factor=1.1
        sh.show_shadows=True
        sh.show_object_outline=False
        sh.background_type="WORLD"
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(self.folder/"model.blend"),compress=True)
        (self.folder/"model.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

class Terrain:
    def __init__(self, model):
        self.m=model
        with gzip.open(model.folder/"terrain_input.json.gz","rt",encoding="utf-8") as stream:
            data=json.load(stream)
        self.raw=data
        self.tree=BVHTree.FromPolygons(data["vertices"],data["faces"],all_triangles=True)

    def frozen(self,u,v):
        x,y,_=self.m.w((u,v,0))
        point=self.tree.ray_cast((x,y,85),(0,0,-1),120)[0]
        if point is None:
            raise ValueError(f"Outside supplied terrain {u},{v}")
        return point.z

def line_at(a,b,t):
    return tuple(x+(y-x)*t for x,y in zip(a,b))


