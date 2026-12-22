"""Meter-based geometry and manifest helpers for the 161 dormitory."""
from __future__ import annotations

from collections import defaultdict
import gzip
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def write(path,payload):
    path.write_text(json.dumps(payload,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")


STYLE = {
    "brick": (.66,.642,.612,1), "brick_detail": (.608,.592,.563,1),
    "joint": (.53,.53,.506,1), "wall": (.81,.804,.778,1),
    "frame": (.30,.314,.312,1), "metal": (.44,.47,.466,1),
    "masonry": (.592,.588,.56,1), "trim": (.852,.848,.822,1),
    "floor": (.735,.732,.697,1), "balcony": (.662,.659,.63,1),
    "stair": (.75,.748,.717,1), "paving": (.638,.65,.625,1),
    "soil": (.53,.55,.503,1), "ground": (.588,.609,.561,1),
    "porcelain": (.92,.916,.883,1), "glass": (.57,.65,.646,1),
    "wood": (.671,.636,.575,1), "fabric": (.839,.826,.779,1),
    "rubber": (.422,.421,.391,1), "asphalt": (.51,.532,.517,1),
    "equipment": (.76,.779,.758,1), "collector": (.422,.474,.47,1),
}


class Form:
    def __init__(self):
        self.vertices=[]
        self.faces=[]
        self.materials=[]

    def geometry(self, verts, faces, material):
        offset=len(self.vertices)
        self.vertices.extend(tuple(p) for p in verts)
        self.faces.extend(tuple(offset+i for i in f) for f in faces)
        self.materials.extend([material]*len(faces))

    def box(self,x0,x1,y0,y1,z0,z1,mat):
        if min(x1-x0,y1-y0,z1-z0)<=1.e-7:
            return
        self.geometry(
            [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
             (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],
            [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)

    def prism(self,points,bottom,top,mat,axis="Z"):
        if axis == "Y":
            verts=[(x,bottom,z) for x,z in points]+[(x,top,z) for x,z in points]
            flip=True
        elif axis == "X":
            verts=[(bottom,y,z) for y,z in points]+[(top,y,z) for y,z in points]
            flip=False
        else:
            verts=[(x,y,bottom) for x,y in points]+[(x,y,top) for x,y in points]
            flip=False
        count=len(points)
        area=sum(x*points[(i+1)%count][1]-points[(i+1)%count][0]*y for i,(x,y) in enumerate(points))
        faces=[tuple(range(count-1,-1,-1)),tuple(range(count,2*count))]
        faces.extend((i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count))
        self.geometry(verts,[tuple(reversed(f)) if (area<0)!=flip else f for f in faces],mat)

    def beam(self,start,end,width,depth,mat):
        a,b=Vector(start),Vector(end)
        vector=(b-a)
        if vector.length<1.e-7:
            return
        unit=vector.normalized()
        side=unit.cross(Vector((0,0,1)))
        if side.length<1.e-7:
            side=unit.cross(Vector((0,1,0)))
        p=side.normalized()*width*.5
        q=unit.cross(p).normalized()*depth*.5
        self.geometry([a-p-q,a+p-q,a+p+q,a-p+q,b-p-q,b+p-q,b+p+q,b-p+q],
                      [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)

    def cylinder(self,start,end,r,mat,count=12):
        a,b=Vector(start),Vector(end)
        t=(b-a).normalized()
        p=t.cross(Vector((0,0,1)))
        if p.length<1.e-7:
            p=t.cross(Vector((0,1,0)))
        p.normalize()
        q=t.cross(p).normalized()
        rim=[r*(p*math.cos(i*math.tau/count)+q*math.sin(i*math.tau/count)) for i in range(count)]
        verts=[a+x for x in rim]+[b+x for x in rim]
        faces=[tuple(range(count-1,-1,-1)),tuple(range(count,2*count))]
        faces.extend((i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count))
        self.geometry(verts,faces,mat)

    def ring(self,center,axis,outer,inner,thickness,mat,count=20):
        c=Vector(center)
        t=Vector(axis).normalized()
        v=t.cross(Vector((0,1,0)))
        if v.length<.001:
            v=t.cross(Vector((0,0,1)))
        v.normalize()
        q=t.cross(v).normalized()
        offsets=[math.cos(i*math.tau/count)*v+math.sin(i*math.tau/count)*q for i in range(count)]
        verts=[c+delta*t+rad*unit for delta in (0.,thickness) for rad in (outer,inner) for unit in offsets]
        faces=[]
        for i in range(count):
            b=(i+1)%count
            faces.extend(((i,b,b+2*count,i+2*count),
                          (i+count,i+3*count,b+3*count,b+count),
                          (i+count,b+count,b,i),
                          (i+2*count,b+2*count,b+3*count,i+3*count)))
        self.geometry(verts,faces,mat)


def rect_grid(box,cutouts,low,high,orient,mat):
    """Create one thick boundary mesh, including the revealed sides of its apertures."""
    ax0,ax1,ay0,ay1=box
    cuts=[(max(ax0,x0),min(ax1,x1),max(ay0,y0),min(ay1,y1)) for x0,x1,y0,y1 in cutouts]
    cuts=[(x0,x1,y0,y1) for x0,x1,y0,y1 in cuts if x1-x0>1e-6 and y1-y0>1e-6]
    xs=sorted({ax0,ax1}|{x for x0,x1,_,_ in cuts for x in (x0,x1)})
    ys=sorted({ay0,ay1}|{y for _,_,y0,y1 in cuts for y in (y0,y1)})
    filled=set()
    for i,(a,b) in enumerate(zip(xs,xs[1:])):
        for j,(c,d) in enumerate(zip(ys,ys[1:])):
            if not any(x0<(a+b)/2<x1 and y0<(c+d)/2<y1 for x0,x1,y0,y1 in cuts):
                filled.add((i,j))

    def point(i,j,k):
        a,b,t=xs[i],ys[j],low if k==0 else high
        if orient=="XZ":
            return a,t,b
        if orient=="YZ":
            return t,a,b
        return a,b,t

    coords={}
    verts=[]
    faces=[]
    for i,j in sorted(filled):
        rim=((i,j),(i+1,j),(i+1,j+1),(i,j+1))
        def face(points):
            indices=[]
            for key in points:
                if key not in coords:
                    coords[key]=len(verts)
                    verts.append(point(*key))
                indices.append(coords[key])
            faces.append(tuple(reversed(indices)) if orient=="XZ" else tuple(indices))
        face([(*q,0) for q in reversed(rim)])
        face([(*q,1) for q in rim])
        for n,adj in enumerate(((i,j-1),(i+1,j),(i,j+1),(i-1,j))):
            if adj not in filled:
                a,b=rim[n],rim[(n+1)%4]
                face([(*a,0),(*b,0),(*b,1),(*a,1)])
    form=Form()
    form.geometry(verts,faces,mat)
    return form


class Assembly:
    def __init__(self,root):
        self.root=root
        self.campus=read(root/"campus_input.json")
        self.design=read(root/"骨架参数.json")
        self.parts={}
        self.rooms={}
        self.routes=[]
        self.contacts=[]
        self.apertures=[]
        self.features=defaultdict(list)
        self.levels=[]
        self.control=[]
        self.meta={}
        x,y=self.design["origin_xy_m"]
        ang=math.radians(self.design["axis_deg_east_to_north"])
        co,si=math.cos(ang),math.sin(ang)
        self.frame=Matrix(((co,-si,0,x),(si,co,0,y),(0,0,1,0),(0,0,0,1)))
        self.local=self.frame.inverted()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene=bpy.context.scene
        self.scene.name="SYSU South Campus - Dormitory 161"
        self.scene.unit_settings.system="METRIC"
        self.scene.unit_settings.scale_length=1.0
        self.scene.unit_settings.length_unit="METERS"
        self.scene["horizontal_crs"]="EPSG:32649"
        self.scene["vertical_reference"]="EGM2008 campus display"
        self.scene["display_geometry_revision"]=self.design["display_revision"]
        self.campus_collection=self.collection("Campus_Model",self.scene.collection)
        self.reference=self.collection("Context and inspection",self.scene.collection)
        self.render_collection=self.collection("Inspection cameras",self.scene.collection)
        self.collections={}
        self.style={}
        for name,rgba in STYLE.items():
            material=bpy.data.materials.new("161 "+name)
            material.diffuse_color=rgba
            self.style[name]=material
        self.scene.render.engine="BLENDER_WORKBENCH"
        self.scene.world=bpy.data.worlds.new("Neutral surround")
        self.scene.world.color=(.74,.75,.735)
        self.scene.view_settings.view_transform="Standard"
        sh=self.scene.display.shading
        sh.light="STUDIO"
        sh.studiolight_rotate_z=.48
        sh.studio_light="paint.sl"
        sh.color_type="MATERIAL"
        sh.background_type="WORLD"
        sh.show_shadows=True
        sh.show_cavity=True
        sh.cavity_type="BOTH"
        sh.cavity_ridge_factor=1.12
        sh.cavity_valley_factor=1.18
        sh.curvature_ridge_factor=1.15
        sh.curvature_valley_factor=1.12
        sh.show_specular_highlight=False
        sh.show_object_outline=False
        camdata=bpy.data.cameras.new("White model inspection")
        cam=bpy.data.objects.new("White model inspection",camdata)
        self.render_collection.objects.link(cam)
        w=self.xyz((148,-140,81))
        look=self.xyz((61,8,30))
        cam.location=w
        cam.rotation_euler=(look-w).to_track_quat("-Z","Y").to_euler()
        camdata.lens=51
        camdata.clip_end=770
        self.scene.camera=cam

    @staticmethod
    def collection(name,parent):
        coll=bpy.data.collections.new(name)
        parent.children.link(coll)
        return coll

    def xyz(self,p):
        return self.frame @ Vector(p)

    def add(self,cid,role,form,level="SITE",group="Structure",state="inferred",
            sources=("S161-fit",),room=None,walk=None,feature=None,render_context=False):
        if not form.faces:
            return None
        if cid in self.parts:
            raise ValueError(f"Duplicate component {cid}")
        mesh=bpy.data.meshes.new(cid)
        mesh.from_pydata(form.vertices,[],form.faces)
        used=list(dict.fromkeys(form.materials))
        slots={name:i for i,name in enumerate(used)}
        for name in used:
            mesh.materials.append(self.style[name])
        mesh.polygons.foreach_set("material_index",[slots[name] for name in form.materials])
        mesh.update()
        ob=bpy.data.objects.new(cid,mesh)
        ob.matrix_world=self.frame
        if render_context:
            self.reference.objects.link(ob)
            return ob
        if level not in self.collections:
            self.collections[level]={}
            self.collections[level]["root"]=self.collection(
                {"SITE":"Site and foundation","RF":"Roof and plant"}.get(level,level),
                self.campus_collection)
        collection=self.collections[level]
        if group not in collection:
            collection[group]=self.collection(f"{level} · {group}",collection["root"])
        collection[group].objects.link(ob)
        for key in ("part_id","entity_id","geometry_revision"):
            ob[key]=self.campus[key]
        ob["display_geometry_revision"]=self.design["display_revision"]
        ob["component_id"]=cid
        ob["role"]=role
        ob["evidence_state"]=state
        ob["source_ids_json"]=json.dumps(list(sources),ensure_ascii=False,separators=(",",":"))
        ob["level_id"]=level
        ob["authoring_group"]=group
        if feature:
            ob["feature"]=feature
            self.features[feature].append(cid)
        if walk:
            ob["walk_role"]=walk
        self.parts[cid]=ob
        if room:
            ob["room_id"]=room
            if role in {"furniture","equipment","fixture"}:
                self.rooms[room]["fixture_ids"].append(cid)
        return ob

    def box(self,cid,role,x0,x1,y0,y1,z0,z1,mat,**props):
        form=Form()
        form.box(x0,x1,y0,y1,z0,z1,mat)
        return self.add(cid,role,form,**props)

    def room(self,rid,level,name,use,bounds,state="inferred",sources=("S161-fit",)):
        if rid in self.rooms:
            raise ValueError(rid)
        self.rooms[rid]={"id":rid,"level":level,"name":name,"use":use,"state":state,
            "source_ids":list(sources),"candidate_bounds_uv_m":list(bounds),"fixture_ids":[]}

    def route(self,rid,level,points,width=.22,purpose=""):
        coords=[tuple(self.xyz(p)) for p in points]
        self.routes.append({"id":rid,"level":level,"points":coords,
                            "clearance_m":width,"purpose":purpose})

    def contact(self,cid,xyz,support=None):
        self.contacts.append({"id":cid,"xyz":tuple(self.xyz(xyz)),"support_component_id":support})

    def anchor(self,cid,index):
        o=self.parts[cid]
        p=tuple(self.xyz(o.data.vertices[index].co))
        self.control.append({"component_id":cid,"vertex_index":index,"expected_xyz":p})

    def aperture(self,name,ob,open_a,open_b,low_z,high_z):
        p0,p1=map(self.xyz,(open_a,open_b))
        self.apertures.append({"id":name,"component_id":ob,"points":[tuple(p0),tuple(p1)],
                               "verification_z_m":[low_z,high_z]})

    def finalize(self):
        model={k:self.campus[k] for k in ("part_id","entity_id","geometry_revision")}
        model.update({
            "display_name":"161栋博士宿舍","display_geometry_revision":self.design["display_revision"],
            "scene":self.scene.name,"collection":"Campus_Model","coordinates":self.campus["coordinates"],
            "levels":self.levels,"control_points":self.control,"site_contacts":self.contacts,
            "rooms":list(self.rooms.values()),"paths":self.routes,
            "features":dict(self.features),"apertures":self.apertures,
            "source_register":"evidence.json",
            "source_sha256":{n:digest(self.root/n) for n in ("campus_input.json","terrain_input.json.gz")},
            "scope":"6.08 degree ground outline candidate with 13 occupied floors and a roof maintenance level",
            **self.meta
        })
        self.scene.render.resolution_x=1460
        self.scene.render.resolution_y=900
        self.scene.render.resolution_percentage=100
        self.scene.render.image_settings.file_format="PNG"
        self.scene.render.image_settings.color_mode="RGB"
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type=="VIEW_3D":
                    reg=area.spaces.active.region_3d
                    reg.view_location=self.xyz((61,9.5,30))
                    reg.view_distance=163
                    reg.view_rotation=self.scene.camera.rotation_euler.to_quaternion()
                    area.spaces.active.clip_end=900
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(self.root/"model.blend"),compress=True)
        write(self.root/"model.json",model)
        print(f"Saved {len(self.parts)} editable components and {len(self.rooms)} spaces",flush=True)


def rail(form,points,level,mat="frame",bar_spacing=.16,leg_height=1.05,lower=.12):
    for a,b in zip(points,points[1:]):
        a,b=Vector(a),Vector(b)
        t=(b-a)
        count=max(1,math.ceil(t.length/bar_spacing))
        top=Vector((0,0,leg_height))
        base=Vector((0,0,lower))
        form.beam(a+top,b+top,.054,.052,mat)
        form.beam(a+base,b+base,.03,.033,mat)
        for i in range(count+1):
            loc=a+t*(i/count)
            if i in (0,count) or i%8==0:
                form.beam(loc,loc+top,.041,.041,mat)
                form.box(loc.x-.048,loc.x+.048,loc.y-.048,loc.y+.048,loc.z,loc.z+.019,"metal")
            else:
                form.beam(loc+base/2,loc+top,.018,.027,mat)

