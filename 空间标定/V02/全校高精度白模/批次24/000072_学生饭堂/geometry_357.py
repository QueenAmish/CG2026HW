"""Editable mesh primitives and stable metadata for the 357 survey candidate."""
import json
import math
import site
import sys
from collections import defaultdict
from pathlib import Path

import bpy
import numpy as np

sys.path.append(site.getusersitepackages())
import shapely
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

HERE = Path(__file__).resolve().parent
PLAN = "YZY357-SITE25"
AIR = "YZY357-AIR21"
LAND = "YZY357-FROZEN"
ADJACENT = "YZY357-NBR"
INF = "YZY357-INF"
OPERATIONS = "YZY357-USE25"
STALLS = "YZY357-STALL25"
HYGIENE = "YZY357-WASH25"
VENTILATION = "YZY357-MEP25"
HISTORY = "YZY357-HIST17"

COLORS = {
    "plaster": (.77,.76,.73), "beam": (.87,.85,.81), "deep": (.58,.57,.54),
    "tile": (.67,.65,.61), "reveal": (.70,.69,.66), "roof": (.52,.51,.48),
    "stone": (.70,.70,.67), "site": (.64,.65,.62), "paving": (.73,.73,.69),
    "seam": (.35,.36,.35), "metal": (.42,.44,.44), "frame": (.30,.34,.35),
    "glass": (.64,.71,.73), "floor": (.85,.84,.80), "ceiling": (.91,.89,.84),
    "oak": (.70,.66,.58), "plastic": (.77,.76,.69), "stainless": (.71,.72,.72),
    "rubber": (.44,.44,.42), "ceramic": (.91,.89,.85), "light": (.97,.97,.94),
    "counter": (.81,.80,.76), "cabinet": (.76,.74,.69), "label": (.45,.49,.50),
}

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def compatible_poly(g):
    if g.is_empty:
        return
    if g.geom_type == "Polygon":
        if g.area > 1e-6:
            yield orient(g, sign=1)
    elif hasattr(g,"geoms"):
        for sub in g.geoms:
            yield from compatible_poly(sub)


def vec(xy):
    return np.asarray(xy, dtype=float)


def direction(a,b):
    shift=vec(b)-vec(a)
    return shift/np.linalg.norm(shift)


def product(a,b):
    return a[0]*b[1]-a[1]*b[0]


class Geometry:
    def __init__(self):
        self.verts=[]
        self.faces=[]
        self.mats=[]
        self._points={}

    def indexed(self, point):
        key=tuple(round(float(v),8) for v in point)
        n=self._points.get(key)
        if n is None:
            n=len(self.verts)
            self.verts.append(key)
            self._points[key]=n
        return n

    def face(self, pts, material):
        ids=[self.indexed(v) for v in pts]
        if len(set(ids))==len(ids):
            self.faces.append(ids)
            self.mats.append(material)

    def prism(self, geom, z0,z1, material):
        if z0>=z1-1e-7:
            return
        for poly in compatible_poly(geom):
            for tri in shapely.constrained_delaunay_triangles(poly).geoms:
                if tri.area < 1e-7:
                    continue
                p=list(orient(tri,sign=1).exterior.coords)[:-1]
                self.face([(x,y,z1) for x,y in p],material)
                self.face([(x,y,z0) for x,y in reversed(p)],material)
            for ring in [poly.exterior,*poly.interiors]:
                p=list(ring.coords)
                for a,b in zip(p,p[1:]):
                    self.face([(*a,z0),(*b,z0),(*b,z1),(*a,z1)],material)

    def poly(self, points,z0,z1,material):
        if z1<=z0+1e-7:
            return
        polygon=Polygon(points)
        if polygon.area < 1e-7:
            return
        p=list(orient(polygon,sign=1).exterior.coords)[:-1]
        if len(p)>4:
            self.prism(polygon,z0,z1,material)
            return
        self.face([(*a,z1) for a in p],material)
        self.face([(*a,z0) for a in reversed(p)],material)
        for a,b in zip(p,p[1:]+p[:1]):
            self.face([(*a,z0),(*b,z0),(*b,z1),(*a,z1)],material)

    def box(self,x0,y0,x1,y1,z0,z1,material):
        if x1>x0+1e-7 and y1>y0+1e-7:
            self.poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],z0,z1,material)

    def run(self,p,u,s0,s1,depth0,depth1,z0,z1,material):
        n=vec((-u[1],u[0]))
        self.poly([p+u*s0+n*depth0,p+u*s1+n*depth0,p+u*s1+n*depth1,p+u*s0+n*depth1],z0,z1,material)

    def cylinder(self, x,y,z0,z1,radius,material, sides=18, top_radius=None):
        if z1 <= z0+1e-7:
            return
        t=np.arange(sides)*2*math.pi/sides
        r=radius if top_radius is None else top_radius
        a=[(x+radius*math.cos(i),y+radius*math.sin(i),z0) for i in t]
        b=[(x+r*math.cos(i),y+r*math.sin(i),z1) for i in t]
        self.face(reversed(a),material)
        self.face(b,material)
        for i in range(sides):
            j=(i+1)%sides
            self.face([a[i],a[j],b[j],b[i]],material)

    def rod(self,p0,p1,radius,material,n=12):
        a,b=vec(p0),vec(p1)
        axis=b-a
        length=np.linalg.norm(axis)
        if not length:
            return
        axis/=length
        ref=vec((0,0,1)) if abs(axis[2])<.9 else vec((1,0,0))
        base=np.cross(ref,axis)
        base/=np.linalg.norm(base)
        normal=np.cross(axis,base)
        t=np.arange(n)*2*math.pi/n
        offsets=[radius*(base*math.cos(i)+normal*math.sin(i)) for i in t]
        low=[a+x for x in offsets]
        high=[b+x for x in offsets]
        self.face(reversed(low),material)
        self.face(high,material)
        for i in range(n):
            j=(i+1)%n
            self.face([low[i],low[j],high[j],high[i]],material)


class Project:
    def __init__(self,root):
        self.root=root
        self.plan=read(root/"design_357.json")
        self.campus=read(root/"campus_input.json")
        self.evidence=read(root/"evidence.json")
        self.z=self.plan["elevations"]
        self.shell=Polygon(self.plan["shell_uv"])
        self.high=Polygon(self.plan["high_uv"])
        self.well=Polygon(self.plan["void_uv"])
        self.origin=self.plan["axes"]["origin_xy_m"]
        a=math.radians(self.plan["axes"]["u_clockwise_from_east_deg"])
        self.c,self.s=math.cos(a),math.sin(a)
        self.scene=bpy.context.scene
        self.scene.name="SYSU 357 | 园中园"
        self.scene.unit_settings.system="METRIC"
        self.scene.unit_settings.scale_length=1.0
        self.scene["crs"]="EPSG:32649"
        self.scene["vertical_datum"]="EGM2008"
        self.scene["origin_v01_xy"]=list(self.campus["coordinates"]["origin_v01"][i] for i in ("easting_m","northing_m"))
        self.model=bpy.data.collections.new("Campus_Model")
        self.scene.collection.children.link(self.model)
        self.reference=bpy.data.collections.new("357_Viewport_reference")
        self.scene.collection.children.link(self.reference)
        self.groups={}
        self.materials={}
        self.ids=set()
        self.fixtures=defaultdict(list)
        self.anchors=[]
        self.contacts=[]
        self.routes=[]
        self.site_record={}
        self.protected_edges=[12,13,14,15,16,17]
        self.sources={row["id"] for row in self.evidence["records"]}
        self.sources.update(self.campus["frozen_source_ids"])

    def make_group(self,name,outside=False):
        group=self.groups.get(name)
        if group is None:
            group=bpy.data.collections.new(name)
            (self.reference if outside else self.model).children.link(group)
            self.groups[name]=group
        return group

    def material(self,name):
        if name not in self.materials:
            rgb=COLORS[name]
            mat=bpy.data.materials.new(f"357 · {name}")
            mat.diffuse_color=(*rgb,1.0)
            mat.use_nodes=True
            surface=mat.node_tree.nodes.get("Principled BSDF")
            surface.inputs["Base Color"].default_value=(*rgb,1.0)
            surface.inputs["Roughness"].default_value=.38 if name in {"metal","stainless","glass"} else .71
            if name=="glass":
                surface.inputs["Transmission Weight"].default_value=.25
                surface.inputs["Roughness"].default_value=.19
            self.materials[name]=mat
        return self.materials[name]

    def uv(self,x,y,z=None):
        return ((x-self.origin[0])*self.c-(y-self.origin[1])*self.s,
                -(x-self.origin[0])*self.s-(y-self.origin[1])*self.c)

    def xyz(self,u,v,z):
        return (self.origin[0]+u*self.c-v*self.s,self.origin[1]-u*self.s-v*self.c,z)

    def add(self,key,geo,role,group, *, source=(INF,), state="inferred", walk=None, room=None, outside=False,
            level=None, side=None, cut=None, anchor=None):
        if not geo.faces:
            raise ValueError(f"357 empty mesh {key}")
        cid=f"357.{key}"
        if cid in self.ids:
            raise ValueError(f"357 duplicate mesh id {cid}")
        self.ids.add(cid)
        mesh=bpy.data.meshes.new(cid)
        mesh.from_pydata([self.xyz(*v) for v in geo.verts],[],[list(reversed(row)) for row in geo.faces])
        ordered=list(dict.fromkeys(geo.mats))
        for name in ordered:
            mesh.materials.append(self.material(name))
        mat_ids={name:i for i,name in enumerate(ordered)}
        for poly,m in zip(mesh.polygons,geo.mats):
            poly.material_index=mat_ids[m]
        mesh.update()
        obj=bpy.data.objects.new(cid,mesh)
        self.make_group(group,outside).objects.link(obj)
        if outside:
            return obj
        if not set(source)<=self.sources:
            raise ValueError(f"357 missing tagged evidence on {cid}")
        obj["part_id"]=self.campus["part_id"]
        obj["entity_id"]=self.campus["entity_id"]
        obj["geometry_revision"]=self.campus["geometry_revision"]
        obj["component_id"]=cid
        obj["role"]=role
        obj["evidence_state"]=state
        obj["source_ids_json"]=json.dumps(list(source))
        if walk:
            obj["walk_role"]=walk
        if room:
            obj["room_id"]=room
            if role in {"furniture","equipment","fixture"}:
                self.fixtures[room].append(cid)
        if level:
            obj["level"]=level
        if side:
            obj["side"]=side
        if cut:
            obj["cut_group"]=cut
        if anchor is not None:
            self.anchors.append({"component_id":cid,"vertex_index":anchor,"expected_xyz":self.xyz(*geo.verts[anchor])})
        return obj

    def box(self,key,coords,mat,role,group,**params):
        g=Geometry()
        g.box(*coords,mat)
        return self.add(key,g,role,group,**params)

    def route(self,key,level,points,clearance=.19):
        self.routes.append({"id":key,"level":level,"points":[self.xyz(*p) for p in points],"clearance_m":clearance})

    def contact(self,key,u,v,z):
        self.contacts.append({"id":key,"xyz":self.xyz(u,v,z)})

