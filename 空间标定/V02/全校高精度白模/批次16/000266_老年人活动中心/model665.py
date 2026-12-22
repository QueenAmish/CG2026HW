"""Editable solid placement and interface data for building 665."""
from collections import Counter
import json
import math
from pathlib import Path

import bpy
from geometry665 import materials

FIRST=14.96
HEIGHTS=(3.36,3.06,3.01,2.92)
FLOORS=tuple(FIRST+sum(HEIGHTS[:i]) for i in range(4))
ROOF_Z=FIRST+sum(HEIGHTS)
WEST=-7.10
EAST=19.58
SOUTH=-27.43
MAIN_SOUTH=-14.41
ELBOW=-11.21
NW_X=-4.85
NW_Y=-4.80
RING=[(WEST,SOUTH),(1.06,SOUTH),(1.06,MAIN_SOUTH),(EAST,MAIN_SOUTH),(EAST,0),
      (0,0),(NW_X,NW_Y),(NW_X,ELBOW),(WEST,ELBOW)]
COURT=(5.52,13.75,-10.79,-6.41)
CORE=(-4.42,-.57,-10.51,-5.19)
WALL=.28
HALL_N=-5.58
HALL_S=-11.56
HALL_W=4.55
HALL_E=14.57
ENTRY=(17.82,-16.02,20.04)
P_FROZEN="F665-FROZEN"
P_ENT="F665-ENTRY"
P_HIST="F665-FOUND"
P_PLAN="F665-MAP"
P_ROOF="F665-ROOF"
P_COUNTRYARD="F665-COURT"
P_ROOMS="F665-ROOMS"
P_210="F665-210"
P_HALL="F665-HALL"
P_SUPPORT="F665-DESIGN"


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write(path,data):
    Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


def coordinate_frame(data):
    ring=data["frozen_plan"]["coordinates"][0]
    a,b=ring[1],ring[0]
    span=math.dist(a,b)
    u=[(b[i]-a[i])/span for i in range(2)]
    return {"translation":a,"u":u,"v":[-u[1],u[0]]}


class Building:
    def __init__(self, scene, campus):
        self.scene=scene
        self.campus=campus
        self.frame=coordinate_frame(campus)
        self.palette=materials()
        self.root=bpy.data.collections.new("Campus_Model")
        scene.collection.children.link(self.root)
        self.collections={}
        self.components={}
        self.anchors={}
        self.rooms={}
        self.levels=[]
        self.routes=[]
        self.controls=[]

    def point(self,xyz):
        x,y,z=xyz
        t,u,v=(self.frame[k] for k in ("translation","u","v"))
        return (t[0]+x*u[0]+y*v[0],t[1]+x*u[1]+y*v[1],z)

    def local(self,xyz):
        t,u,v=(self.frame[k] for k in ("translation","u","v"))
        x,y=xyz[0]-t[0],xyz[1]-t[1]
        return (x*u[0]+y*u[1],x*v[0]+y*v[1],xyz[2])

    def room(self,key,level,label,use,bounds,door,source=P_SUPPORT,state="inferred"):
        self.rooms[key]={"id":key,"level":level,"name":label,"use":use,"bounds":bounds,"access":door,
                         "state":state,"source_ids":source if isinstance(source,list) else [source],
                         "fixture_ids":[]}
        return self.rooms[key]

    def add(self,key,mesh,role,level="",source=P_SUPPORT,state="inferred",walk=None,room=None,group=None):
        if not mesh.faces or key in self.components:
            raise ValueError(f"empty or repeated component {key}")
        geometry=bpy.data.meshes.new(key+" 网格")
        world=[self.point(v) for v in mesh.vertices]
        geometry.from_pydata(world,[],mesh.faces)
        self.anchors[key]=world[:12]
        channels={}
        for color in dict.fromkeys(mesh.tags):
            channels[color]=len(geometry.materials)
            geometry.materials.append(self.palette[color])
        for face,color,smooth in zip(geometry.polygons,mesh.tags,mesh.smooth,strict=True):
            face.material_index=channels[color]
            face.use_smooth=smooth
        geometry.update()
        item=bpy.data.objects.new(key,geometry)
        label=group or (level+" · 方润华楼" if level else "方润华楼 · 场地")
        if label not in self.collections:
            self.collections[label]=bpy.data.collections.new(label)
            self.root.children.link(self.collections[label])
        self.collections[label].objects.link(item)
        for k in ("part_id","entity_id","geometry_revision"):
            item[k]=self.campus[k]
        item["role"]=role
        item["model_level"]=level
        item["component_id"]=key
        item["evidence_state"]=state
        item["source_ids_json"]=json.dumps([source] if isinstance(source,str) else list(source),ensure_ascii=False)
        if walk:
            item["walk_role"]=walk
        if room:
            item["room_id"]=room
            self.rooms[room]["fixture_ids"].append(key)
        self.components[key]=item
        return item

    def path(self,key,level,locations,clearance=.18):
        self.routes.append({"id":key,"level":level,"points":[self.point(v) for v in locations],
                            "clearance_m":clearance})

    def control(self,key,index):
        self.controls.append({"component_id":key,"vertex_index":index,"expected_xyz":self.anchors[key][index]})

    def manifest(self,contacts):
        return {**{name:self.campus[name] for name in ("part_id","entity_id","geometry_revision")},
                "scene":self.scene.name,"collection":self.root.name,"public_name":"665方润华楼",
                "design_revision":"B16-665-2026-R01","coordinate_frame":self.campus["coordinates"],
                "transform":self.frame,"primary_local_outline":RING,
                "primary_world_outline":[self.point((x,y,FIRST))[:2] for x,y in RING],
                "court_local_rectangle":COURT,"entry_portal_local_xyz":ENTRY,
                "level_sources":"四层见基金会专页，实际高程为模型推定。",
                "elevator_scope":"2018独立验收约34.93平方米，公开证书未发布井位；不把推测井位安在主体上。",
                "floor_first_display_m":FIRST,"roof_eave_display_m":ROOF_Z,
                "levels":self.levels,"rooms":list(self.rooms.values()),"paths":self.routes,
                "site_contacts":contacts,"control_points":self.controls,
                "roles":dict(Counter(obj["role"] for obj in self.components.values()))}
