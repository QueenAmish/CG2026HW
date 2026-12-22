"""Geometry utilities for the measured and inferred components of building 371."""
from math import cos, radians, sin, sqrt
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import bpy
import bmesh
import json

GRAY = {
    "brick": (.71,.705,.69), "brick_light": (.748,.745,.73), "mortar": (.64,.64,.63),
    "wood": (.47,.47,.455), "wood_high": (.58,.58,.565), "tile": (.51,.518,.515),
    "tile_light": (.55,.557,.554), "structure": (.565,.57,.56), "glass": (.37,.39,.39),
    "ground": (.59,.61,.58), "stone": (.695,.698,.685), "floor": (.74,.734,.71),
    "plaster": (.86,.86,.848), "hardware": (.42,.426,.42), "paper": (.91,.91,.90),
    "upholstery": (.67,.679,.667), "metal": (.61,.617,.608),
}

def polygon_faces(n):
    return [tuple(reversed(range(n))), tuple(range(n,2*n)),
            *((i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n))]

class Solids:
    def __init__(self):
        self.vertices = []
        self.faces = []

    def supply(self, vertices, faces):
        i = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(i+j for j in row) for row in faces)

    def prism(self, points, low, high):
        pts = list(points)
        self.supply([(x,y,z) for z in (low,high) for x,y in pts], polygon_faces(len(pts)))

    def box(self, bounds):
        x0,y0,z0,x1,y1,z1=bounds
        self.prism([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],z0,z1)

    def patch(self, top, bottom):
        count = len(top)
        self.supply(list(bottom)+list(top),polygon_faces(count))

    def rod(self, a,b,radius,sides=10):
        start,end=Vector(a),Vector(b)
        direction=(end-start).normalized()
        u=direction.cross(Vector((0,0,1)))
        if u.length<.001:
            u=Vector((1,0,0))
        u.normalize()
        v=direction.cross(u)
        ring=[radius*(cos(i*6.28318530718/sides)*u+sin(i*6.28318530718/sides)*v) for i in range(sides)]
        self.supply([tuple(c+r) for c in (start,end) for r in ring],polygon_faces(sides))

class Project:
    def __init__(self, campus, spec):
        self.campus=campus
        self.spec=spec
        self.scene=bpy.context.scene
        self.scene.name="SYSU_371_Alumni_House"
        self.scene.unit_settings.system="METRIC"
        self.scene.unit_settings.scale_length=1.0
        self.scene["project_display_crs"]="EPSG:32649; V01 shifted XY; EGM2008 display Z"
        self.scene["part_id"]=campus["part_id"]
        self.scene["entity_id"]=campus["entity_id"]
        self.scene["geometry_revision"]=campus["geometry_revision"]
        self.scene["display_revision"]=spec["display_revision"]
        self.w=spec["wall_length_east_m"]; self.d=spec["wall_width_north_m"]
        self.z=spec["elevations_z_m"]; self.f=self.z["floor"]
        self.p=spec["support_parts"]
        angle=radians(spec["grid_azimuth_east_ccw_deg"])
        self.c=cos(angle); self.s=sin(angle)
        center=spec["centroid_v01_xy"]
        self.x=center[0]-self.c*self.w/2+self.s*self.d/2
        self.y=center[1]-self.s*self.w/2-self.c*self.d/2
        self.placement=Matrix(((self.c,-self.s,0,self.x),(self.s,self.c,0,self.y),(0,0,1,0),(0,0,0,1)))
        self.campus_collection=bpy.data.collections.new("Campus_Model")
        self.scene.collection.children.link(self.campus_collection)
        self.diagnostics=bpy.data.collections.new("371 Views and Reference")
        self.scene.collection.children.link(self.diagnostics)
        self.groups={}
        for name in ("Site","Masonry","Joinery","Roof","Fixed interior","Furnishings"):
            group=bpy.data.collections.new("371 "+name)
            self.campus_collection.children.link(group)
            self.groups[name]=group
        self.materials={}
        for name,color in GRAY.items():
            mat=bpy.data.materials.new("371 "+name)
            mat.diffuse_color=(*color,1)
            mat.use_nodes=True
            shader=mat.node_tree.nodes.get("Principled BSDF")
            shader.inputs["Base Color"].default_value=(*color,1)
            shader.inputs["Roughness"].default_value=.47 if name in ("wood","stone","metal") else .64
            if name=="glass":
                shader.inputs["Transmission Weight"].default_value=.38
                shader.inputs["Roughness"].default_value=.31
            self.materials[name]=mat
        self.components={}
        self.rooms={room["id"]:[] for room in spec["rooms"]}

    def world(self, xyz):
        return tuple(self.placement@Vector(xyz))

    def object(self,cid,label,geom,group,role,material,src,state="photo_estimated",
               walk=None,room=None,bevel=0):
        if cid in self.components or not geom.faces:
            raise ValueError(f"Duplicate or empty component: {cid}")
        mesh=bpy.data.meshes.new(cid)
        mesh.from_pydata(geom.vertices,[],geom.faces)
        mesh.update()
        if group != "Site" or role not in ("site",):
            edit=bmesh.new()
            edit.from_mesh(mesh)
            bmesh.ops.recalc_face_normals(edit,faces=list(edit.faces))
            edit.to_mesh(mesh)
            edit.free()
        obj=bpy.data.objects.new(label,mesh)
        self.groups[group].objects.link(obj)
        obj.matrix_world=self.placement
        obj.data.materials.append(self.materials[material])
        obj["part_id"]=self.campus["part_id"]
        obj["entity_id"]=self.campus["entity_id"]
        obj["geometry_revision"]=self.campus["geometry_revision"]
        obj["component_id"]=cid
        obj["role"]=role
        obj["evidence_state"]=state
        obj["source_ids_json"]=json.dumps(src,ensure_ascii=False)
        obj["display_group"]=group
        if walk:
            obj["walk_role"]=walk
        if room:
            obj["room_id"]=room
            self.rooms[room].append(cid)
        if bevel:
            mod=obj.modifiers.new("Edge radius in metres","BEVEL")
            mod.width=bevel
            mod.segments=2
            mod.limit_method="ANGLE"
            mod.use_clamp_overlap=True
            normal=obj.modifiers.new("Corner normals","WEIGHTED_NORMAL")
            normal.keep_sharp=True
        self.components[cid]=obj
        return obj

    def box(self,cid,label,bounds,group,role,material,src,**options):
        geom=Solids();geom.box(bounds)
        return self.object(cid,label,geom,group,role,material,src,**options)

def smooth01(x):
    v=max(0.,min(1.,x))
    return v*v*(3-2*v)

class Grade:
    def __init__(self,model,terrain):
        self.p=model
        self.tree=BVHTree.FromPolygons(terrain["vertices"],terrain["faces"],all_triangles=True)
        self.w=model.w;self.d=model.d
        self.west_centre=8.19

    def raw(self,u,v):
        xyz=self.p.world((u,v,30))
        location=self.tree.ray_cast(Vector(xyz),Vector((0,0,-1)),35)[0]
        if location is None:
            raise ValueError(f"Terrain survey does not cover {u, v}")
        return location.z

    def approach_top(self,x):
        return 9.24+.0235*max(0,-3.75-x)

    def height(self,u,v):
        baseline=self.raw(u,v)
        dx=max(0,-u,u-self.w);dy=max(0,-v,v-self.d)
        blend=smooth01((sqrt(dx*dx+dy*dy)-1.1)/7.3)
        target=9.35+.02*(.5-min(1,max(0,v/self.d)))
        model=target+(baseline-target)*blend
        corridor=(1-smooth01((abs(v-self.west_centre)-.77)/.85))
        mix=smooth01((u+13.1)/1.2)*(1-smooth01((u+3.65)/.65))*corridor
        return model+(min(model,self.approach_top(u)-.035)-model)*mix

    def make(self):
        model=self.p
        src=["FROZEN-TERRAIN-371","HERITAGE-P74-MAP","HERITAGE-P74-W","HERITAGE-P74-S"]
        geometry=Solids()
        x0,y0,x1,y1=-14.4,-9.3,self.w+9.6,self.d+9.25
        nx,ny=121,89
        baseline=[]
        impact=[]
        for j in range(ny):
            y=y0+(y1-y0)*j/(ny-1)
            for i in range(nx):
                x=x0+(x1-x0)*i/(nx-1)
                height=self.height(x,y)
                base=self.raw(x,y)
                geometry.vertices.append((x,y,height))
                baseline.append(base)
                impact.append(height-base)
        for j in range(ny-1):
            for i in range(nx-1):
                n=j*nx+i
                geometry.faces.extend(((n,n+1,n+nx+1),(n,n+nx+1,n+nx)))
        model.object("site-grade","Local lawn and grade connection",geometry,"Site",
                     "site","ground",src,state="inferred",walk="support")
        unit_area=(x1-x0)*(y1-y0)/(nx-1)/(ny-1)/2
        cut=fill=0.
        for face in geometry.faces:
            delta=sum(impact[i] for i in face)/3*unit_area
            cut+=max(0,-delta); fill+=max(0,delta)
        boundary=[i for i in range(nx*ny) if i<nx or i>=nx*(ny-1) or i%nx in (0,nx-1)]
        return {"site_area_m2":(x1-x0)*(y1-y0),"approx_cut_m3":cut,"approx_fill_m3":fill,
                "max_cut_m":-min(impact),"max_fill_m":max(impact),
                "max_edge_difference_m":max(abs(impact[i]) for i in boundary),
                "boundary_uv_points":[list(geometry.vertices[i]) for i in boundary]}

