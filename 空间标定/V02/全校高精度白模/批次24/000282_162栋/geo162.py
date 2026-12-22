"""本栋几何部件与稳定构件登记。"""
from collections import defaultdict
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
SPEC = json.loads((ROOT / "设计定位.json").read_text(encoding="utf8"))
INPUT = json.loads((ROOT / "campus_input.json").read_text(encoding="utf8"))
ANGLE = math.radians(SPEC["u_azimuth_ccw_from_world_east_deg"])
C, S = math.cos(ANGLE), math.sin(ANGLE)
X0, Y0 = SPEC["origin_xy_m"]
U0, V0, U1, V1 = SPEC["body_uv_m"]
LEVELS = SPEC["levels_z_m"]
ROOF = SPEC["roof_z_m"]
CORRIDOR = SPEC["corridor_limits_v_m"]
LIFT_CENTERS = (-5.18, 5.18)
LIFT_STARTS = (-7.63, -5.39, -3.15)
DRAFT = "D162-DESIGN-PLAN"
AERIAL = "D162-AERIAL-2024"
PLAN = "D162-REFIT-L1"
ROOM = "D162-ROOM-2021"
SITE = "V01/校园显示地形"

COLORS = {
    "cladding": (0.79,0.765,0.733,1),
    "reveal": (0.67,0.649,0.615,1),
    "paint": (0.91,0.905,0.88,1),
    "stone": (0.87,0.875,0.858,1),
    "floor": (0.77,0.773,0.747,1),
    "tile": (0.83,0.836,0.828,1),
    "ceiling": (0.91,0.917,0.90,1),
    "paving": (0.743,0.742,0.70,1),
    "site": (0.695,0.711,0.681,1),
    "concrete": (0.708,0.711,0.693,1),
    "rail": (0.365,0.388,0.380,1),
    "frame": (0.567,0.586,0.570,1),
    "glass": (0.474,0.535,0.541,1),
    "glazing_high": (0.63,0.68,0.68,1),
    "wood": (0.785,0.739,0.674,1),
    "wood_dark": (0.660,0.613,0.558,1),
    "linen": (0.888,0.893,0.883,1),
    "hardware": (0.47,0.49,0.48,1),
    "equipment": (0.80,0.805,0.784,1),
    "screen": (0.404,0.448,0.452,1),
    "joint": (0.578,0.573,0.55,1),
    "lamp": (0.967,0.954,0.885,1),
    "section": (0.49,0.54,0.52,1),
}

def world(point):
    u,v,z = point
    return (X0+C*u-S*v, Y0+S*u+C*v, z)

def local_xy(point):
    x,y = point[:2]
    return ((x-X0)*C+(y-Y0)*S, -(x-X0)*S+(y-Y0)*C)

class MeshParts:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.material_ids = []

    def add(self, vertices, faces, material):
        off = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(off+j for j in p) for p in faces)
        self.material_ids.extend([material]*len(faces))

    def box(self,x,y,z,X,Y,Z,mat):
        if min(X-x,Y-y,Z-z)<0.0001:
            return
        self.prism([(x,y),(X,y),(X,Y),(x,Y)],z,Z,mat)

    def prism(self, points, low, high, mat):
        if high-low<.0001:
            return
        n=len(points)
        verts=[(u,v,z) for z in (low,high) for u,v in points]
        faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
        faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
        self.add(verts,faces,mat)

    def transform_boxes(self, bounds, depth0, depth1, low, high, axis, mat):
        a,b = bounds
        if axis == "u":
            self.box(a,depth0,low,b,depth1,high,mat)
        else:
            self.box(depth0,a,low,depth1,b,high,mat)

    def rotated_box(self,cx,cy,z,width,depth,top,theta,mat):
        c,s=math.cos(theta),math.sin(theta)
        outline=[(cx+u*c-v*s,cy+u*s+v*c) for u,v in
                 ((-width/2,-depth/2),(width/2,-depth/2),(width/2,depth/2),(-width/2,depth/2))]
        self.prism(outline,z,top,mat)

    def cylinder(self,start,end,radius,mat,sides=12):
        start,end=Vector(start),Vector(end)
        if (end-start).length < 1e-5:
            return
        axis=(end-start).normalized()
        a=axis.cross(Vector((0,0,1)))
        if a.length<1e-5:
            a=axis.cross(Vector((0,1,0)))
        a.normalize()
        b=axis.cross(a).normalized()
        circles=[]
        for center in (start,end):
            circles.extend(tuple(center+radius*(math.cos(t)*a+math.sin(t)*b))
                           for t in [2*math.pi*i/sides for i in range(sides)])
        faces=[tuple(range(sides-1,-1,-1)),tuple(range(sides,2*sides))]
        faces.extend((i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides))
        self.add(circles,faces,mat)

    def ramp(self,x,y,X,Y,from_z,to_z,thickness,mat,axis="v"):
        if axis == "v":
            zs=(from_z,from_z,to_z,to_z)
        else:
            zs=(from_z,to_z,to_z,from_z)
        plan=[(x,y),(X,y),(X,Y),(x,Y)]
        verts=[(u,v,h-drop) for drop in (thickness,0) for (u,v),h in zip(plan,zs)]
        faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        self.add(verts,faces,mat)

    def irregular_strip(self,outer,inner,low,high,mat):
        """Make a plinth strip whose lower edge follows surveyed display terrain."""
        pts=[outer[0],outer[1],inner[1],inner[0]]
        verts=[(u,v,z) for (u,v),z in zip(pts,(low[0],low[1],low[1],low[0]))]
        verts.extend((u,v,high) for u,v in pts)
        self.add(verts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)

def clipped_plate(parts, bounds, low, top, holes, mat="floor"):
    """Plate with through slots, joining adjacent solid cells before extrusion."""
    x,y,X,Y=bounds
    cut=[(max(a,x),max(b,y),min(A,X),min(B,Y)) for a,b,A,B in holes if a<X and A>x and b<Y and B>y]
    lines=sorted({x,X,*(u for a,b,A,B in cut for u in (a,A))})
    for a,A in zip(lines,lines[1:]):
        blocked=sorted((b,B) for p,b,P,B in cut if p<(a+A)/2<P)
        cursor=y
        for b,B in blocked:
            parts.box(a,cursor,low,A,b,top,mat)
            cursor=max(cursor,B)
        parts.box(a,cursor,low,A,Y,top,mat)

def strip_open(parts, axis, along, cross, z0, z1, openings, mat="cladding"):
    """Solid wall strips surrounding physically empty rectangular apertures."""
    a,b=along
    stops=sorted({a,b,*(min(b,max(a,q)) for p in openings for q in p[:2])})
    for start,end in zip(stops,stops[1:]):
        voids=sorted((lo,hi) for p,q,lo,hi in openings if p<(start+end)/2<q)
        cursor=z0
        for lo,hi in voids:
            parts.transform_boxes((start,end),*cross,cursor,min(z1,lo),axis,mat)
            cursor=max(cursor,hi)
        parts.transform_boxes((start,end),*cross,cursor,z1,axis,mat)

def aperture_frame(parts, axis, a,b,near,far,z0,z1, columns=2, glass=True, frame="frame", shade="glass"):
    """Frame thickness and a recessed glazing pane surround each true wall void."""
    s=.065
    for aa,bb in ((a,a+s),(b-s,b)):
        parts.transform_boxes((aa,bb),near,far,z0,z1,axis,frame)
    for low,hi in ((z0,z0+s),(z1-s,z1)):
        parts.transform_boxes((a+s,b-s),near,far,low,hi,axis,frame)
    depth=(near+far)/2
    w=(b-a-2*s)/columns
    for j in range(columns):
        aa=a+s+j*w
        if glass:
            parts.transform_boxes((aa+.025,aa+w-.025),depth-.012,depth+.012,z0+s,z1-s,axis,shade)
        if j:
            parts.transform_boxes((aa-.025,aa+.025),near+.012,far-.012,z0+s,z1-s,axis,frame)

def swing_door(parts, axis, a,b,center,z0,z1, opening_side=1, paired=False, leaf=True):
    thick=.056
    aperture_frame(parts,axis,a,b,center-.054,center+.054,z0,z1,columns=1,glass=False,frame="wood_dark")
    if not leaf:
        return
    # The saved state shows occupied circulation doors open into each destination.
    if axis=="u":
        hinges=[(a+.07,center,opening_side)]
        if paired:
            hinges.append((b-.07,center,opening_side))
        width=(b-a-.15)/(2 if paired else 1)
        for x,y,side in hinges:
            xx=x+(.025 if x<(a+b)/2 else -.025)
            parts.rotated_box(xx,y+side*width*.5,z0+.025,width,thick,z1-.09,
                              side*math.pi/2,"wood")
            parts.cylinder((xx-.035,y+side*(width-.13),z0+1.0),
                           (xx+.06,y+side*(width-.13),z0+1.0),.023,"hardware",8)
    else:
        width=b-a-.15
        y=a+.094
        parts.rotated_box(center+opening_side*width/2,y,z0+.025,width,thick,z1-.09,0,"wood")
        parts.cylinder((center+opening_side*(width-.11),y-.035,z0+1),
                       (center+opening_side*(width-.11),y+.06,z0+1),.023,"hardware",8)

def outlets(parts,x,y,z,face=1):
    parts.box(x-.13,y-.022,z,x+.13,y+.022,z+.094,"paint")
    for u in (-.065,.065):
        parts.box(x+u-.013,y+face*.025-.007,z+.032,x+u+.013,y+face*.025+.007,z+.058,"frame")


class Building:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene=bpy.context.scene
        self.scene.name="SYSU_SC_162"
        units=self.scene.unit_settings
        units.system="METRIC"
        units.length_unit="METERS"
        units.scale_length=1.0
        self.root=self.collection("Campus_Model",self.scene.collection)
        self.context=self.collection("Campus_Context",self.scene.collection)
        self.groups={}
        self.materials={}
        self.meshes={}
        self.rooms={}
        self.fixture_ids=defaultdict(list)
        self.control_points=[]
        self.paths=[]
        self.site_contacts=[]
        self.roof_components=[]
        self.facade_features=[]
        self.metrics={}
        for name,color in COLORS.items():
            mat=bpy.data.materials.new(name)
            mat.diffuse_color=color
            mat.roughness=.64 if "glass" not in name else .23
            self.materials[name]=mat
        for key in ("SITE","SHELL","ROOF","B1",*(f"L{i}" for i in range(1,14))):
            self.groups[key]=self.collection(f"162 · {key}",self.root)
        self.root["part_id"]=INPUT["part_id"]
        self.root["entity_id"]=INPUT["entity_id"]
        self.root["geometry_revision"]=INPUT["geometry_revision"]
        self.root["design_revision"]=SPEC["design_revision"]

    @staticmethod
    def collection(name, parent):
        coll=bpy.data.collections.new(name)
        parent.children.link(coll)
        return coll

    def new(self, cid, parts, role, level, *, evidence="inferred", sources=(DRAFT,),
            walk=None, room=None, name=None, notes=None, context=False):
        if cid in self.meshes:
            raise ValueError(f"Duplicate component {cid}")
        if not parts.faces:
            raise ValueError(f"Empty mesh {cid}")
        mesh=bpy.data.meshes.new(cid)
        reference=parts.vertices[0]
        mesh.from_pydata([(u-reference[0],v-reference[1],z-reference[2]) for u,v,z in parts.vertices],
                         [],parts.faces)
        names=list(dict.fromkeys(parts.material_ids))
        for key in names:
            mesh.materials.append(self.materials[key])
        colors={key:i for i,key in enumerate(names)}
        mesh.polygons.foreach_set("material_index",[colors[key] for key in parts.material_ids])
        mesh.update()
        obj=bpy.data.objects.new(name or cid,mesh)
        (self.context if context else self.groups[level]).objects.link(obj)
        obj.location=world(reference)
        obj.rotation_euler.z=ANGLE
        obj["part_id"]=INPUT["part_id"]
        obj["entity_id"]=INPUT["entity_id"]
        obj["geometry_revision"]=INPUT["geometry_revision"]
        obj["component_id"]=cid
        obj["role"]=role
        obj["evidence_state"]=evidence
        obj["source_ids_json"]=json.dumps(sources,ensure_ascii=False)
        obj["model_level"]=level
        if notes:
            obj["description"]=notes
        if walk:
            obj["walk_role"]=walk
        if room:
            obj["room_id"]=room
            if role in {"equipment","furniture","exhibit"}:
                self.fixture_ids[room].append(cid)
        self.meshes[cid]=obj
        if level=="ROOF":
            self.roof_components.append(cid)
        return obj

    def box(self,cid,bounds,role,level,mat,**kwargs):
        parts=MeshParts()
        parts.box(*bounds,mat)
        return self.new(cid,parts,role,level,**kwargs)

    def anchor(self,cid,local_expected,vertex=0):
        self.control_points.append({"component_id":cid,"vertex_index":vertex,"expected_xyz":world(local_expected)})

    def room(self,rid,level,name,use,bounds,*,state="inferred",sources=(DRAFT,),**extra):
        self.rooms[rid]={"id":rid,"level":level,"name":name,"use":use,"bounds_uv_m":bounds,
                         "state":state,"source_ids":sources,**extra}

    def path(self,cid,level,points,buffer=.20,**extra):
        self.paths.append({"id":cid,"level":level,"points":[world(p) for p in points],
                           "clearance_m":buffer,**extra})

    def contact(self,cid,point,role):
        self.site_contacts.append({"id":cid,"xyz":world(point),"purpose":role})

    def write_manifest(self, output):
        levels=[{"id":key,"floor_z_m":height,"state":"inferred",
                 "source_ids":[DRAFT,INPUT["frozen_source_ids"][0]]} for key,height in LEVELS.items()]
        levels.append({"id":"RF","floor_z_m":ROOF,"state":"inferred","source_ids":[AERIAL,DRAFT]})
        for cid,row in self.rooms.items():
            row["fixture_ids"]=self.fixture_ids.get(cid,[])
        record={
            "part_id":INPUT["part_id"],"entity_id":INPUT["entity_id"],
            "geometry_revision":INPUT["geometry_revision"],"design_revision":SPEC["design_revision"],
            "selected_period":"2026知行社区启用后",
            "scene":self.scene.name,"collection":self.root.name,"coordinates":INPUT["coordinates"],
            "body_candidate_uv_m":SPEC["body_uv_m"],"source_frozen_plan":INPUT["frozen_plan"],
            "center_xy_m":SPEC["origin_xy_m"],"building_azimuth_ccw_from_world_east_deg":SPEC["u_azimuth_ccw_from_world_east_deg"],
            "levels":levels,"rooms":list(self.rooms.values()),"paths":self.paths,"site_contacts":self.site_contacts,
            "control_points":self.control_points,"facade_features":self.facade_features,
            "physical_measures":self.metrics,"independent_candidate":True,
            "terrain_assoc":{"source":INPUT["context_terrain"],"patch_role":"site","context_collection":self.context.name},
        }
        output.write_text(json.dumps(record,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
