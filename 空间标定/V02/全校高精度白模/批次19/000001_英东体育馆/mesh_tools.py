"""Mesh primitives and editable wall, frame and stair construction."""
from __future__ import annotations

from collections import defaultdict
import json
import math

import bpy
from mathutils import Vector

PALETTE = {
    "wall": (.69,.665,.616,1.0),
    "brick": (.677,.652,.607,1.0),
    "trim": (.78,.752,.690,1.0),
    "stone": (.63,.615,.580,1.0),
    "coping": (.745,.740,.724,1.0),
    "roof": (.785,.790,.769,1.0),
    "roof_fold": (.638,.657,.650,1.0),
    "steel": (.451,.495,.509,1.0),
    "frame": (.412,.451,.445,1.0),
    "glass": (.55,.64,.625,.29),
    "light": (.895,.900,.864,1.0),
    "paving": (.623,.623,.601,1.0),
    "site": (.485,.515,.476,1.0),
    "lawn": (.511,.552,.484,1.0),
    "plaster": (.87,.855,.799,1.0),
    "base": (.725,.715,.667,1.0),
    "court": (.675,.692,.677,1.0),
    "playing": (.757,.739,.697,1.0),
    "line": (.938,.927,.86,1.0),
    "wood": (.747,.702,.627,1.0),
    "textile": (.582,.600,.579,1.0),
    "equipment": (.530,.574,.562,1.0),
    "cushion": (.59,.603,.554,1.0),
    "black": (.301,.333,.323,1.0),
}


class Geometry:
    def __init__(self):
        self.vertices = []
        self.faces = []

    def add(self, vertices, faces):
        i = len(self.vertices)
        self.vertices.extend(tuple(k) for k in vertices)
        self.faces.extend(tuple(j+i for j in face) for face in faces)

    def box(self, a, b, c, d, e, f):
        if min(b-a,d-c,f-e)<1e-5:
            return
        self.add(
            [(a,c,e),(b,c,e),(b,d,e),(a,d,e),(a,c,f),(b,c,f),(b,d,f),(a,d,f)],
            [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],
        )

    def extrude(self, first, last):
        n = len(first)
        if n < 3:
            return
        verts = list(first)+list(last)
        faces = [tuple(range(n-1,-1,-1)), tuple(range(n,n*2))]
        faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
        self.add(verts,faces)

    def slab(self, points, z0, z1):
        p=list(points)
        area=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(p,p[1:]+p[:1]))
        if area<0:
            p.reverse()
        self.extrude([(x,y,z0) for x,y in p],[(x,y,z1) for x,y in p])

    def tube(self, start, end, radius, sides=10):
        a,b = Vector(start),Vector(end)
        length = b-a
        if length.length < 1e-6:
            return
        tangent = length.normalized()
        ref = Vector((1,0,0)) if abs(tangent.x)<.85 else Vector((0,1,0))
        p = tangent.cross(ref).normalized()
        q = tangent.cross(p)
        ring = [p*(math.cos(math.tau*k/sides)*radius)+q*(math.sin(math.tau*k/sides)*radius)
                for k in range(sides)]
        self.extrude([a+d for d in ring],[b+d for d in ring])

    def ball(self, center, radius, segments=12, bands=6):
        u,v,z = center
        points=[(u,v,z-radius)]
        for j in range(1,bands):
            altitude=-math.pi*.5+math.pi*j/bands
            c,s=math.cos(altitude)*radius,math.sin(altitude)*radius
            points.extend((u+c*math.cos(math.tau*k/segments),v+c*math.sin(math.tau*k/segments),z+s)
                          for k in range(segments))
        points.append((u,v,z+radius))
        faces=[]
        for k in range(segments):
            n=(k+1)%segments
            faces.append((0,1+n,1+k))
            for j in range(bands-2):
                low=1+segments*j
                high=low+segments
                faces.append((low+k,low+n,high+n,high+k))
            last=1+segments*(bands-2)
            faces.append((last+k,last+n,len(points)-1))
        self.add(points,faces)

    def oriented_box(self, center, size, angle):
        t=math.radians(angle)
        c,s=math.cos(t),math.sin(t)
        u,v,z=center
        x,y,w=(n/2 for n in size)
        a=[(u+c*e-s*f,v+s*e+c*f) for e,f in [(-x,-y),(x,-y),(x,y),(-x,y)]]
        self.slab(a,z-w,z+w)

    def wall_prism(self, axis, near, far, pairs):
        points=list(pairs)
        sign=1 if axis=="v" else -1
        area=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(points,points[1:]+points[:1]))
        if area*sign<0:
            points.reverse()
        if axis=="u":
            first=[(a,near,z) for a,z in points]
            last=[(a,far,z) for a,z in points]
        else:
            first=[(near,a,z) for a,z in points]
            last=[(far,a,z) for a,z in points]
        self.extrude(first,last)


class Model:
    def __init__(self, inputs, design):
        self.inputs=inputs
        self.design=design
        self.angle=math.radians(design["axis_rotation_from_east_deg"])
        self.cos=math.cos(self.angle)
        self.sin=math.sin(self.angle)
        self.origin=design["axis_anchor_xy_m"]
        self.scene=bpy.context.scene
        self.scene.name="302 英东体育馆"
        self.scene.unit_settings.system="METRIC"
        self.scene.unit_settings.scale_length=1.0
        self.scene.unit_settings.length_unit="METERS"
        self.scene["coordinate_system"]="EPSG:32649 / V01 / EGM2008 project display"
        self.scene["part_id"]=inputs["part_id"]
        self.scene["model_design_revision"]=design["proposal_geometry_revision"]
        self.root=bpy.data.collections.new("Campus_Model")
        self.scene.collection.children.link(self.root)
        self.root["part_id"]=inputs["part_id"]
        self.root["entity_id"]=inputs["entity_id"]
        self.root["geometry_revision"]=inputs["geometry_revision"]
        self.root["design_revision"]=design["proposal_geometry_revision"]
        self.layers={}
        groups=[
            ("site","场地与墙脚"),("outer","外墙与外窗"),("roof","屋面与空间网架"),
            ("stairs","室外楼梯及入口"),("L1","一层结构与门窗"),("L2","二层结构与门窗"),
            ("hall_high","主厅高位构造"),("L1_fittings","一层功能陈设"),("L2_fittings","二层功能陈设"),
        ]
        for k,title in groups:
            self.layers[k]=bpy.data.collections.new(f"302 {title}")
            self.root.children.link(self.layers[k])
        self.materials={}
        for key,color in PALETTE.items():
            mat=bpy.data.materials.new(f"302 {key}")
            mat.diffuse_color=color
            mat.use_nodes=True
            bsdf=mat.node_tree.nodes.get("Principled BSDF")
            bsdf.inputs["Base Color"].default_value=(*color[:3],1.0)
            bsdf.inputs["Roughness"].default_value=.53
            if key=="glass":
                bsdf.inputs["Alpha"].default_value=.29
                bsdf.inputs["Roughness"].default_value=.24
                bsdf.inputs["Transmission Weight"].default_value=.46
            self.materials[key]=mat
        self.objects={}
        self.expected={}
        self.fixture_ids=defaultdict(list)
        self.walk_profiles={}
        self.window_openings={}
        self.controls=[]

    def wp(self,q):
        u,v,z=q
        return self.origin[0]+self.cos*u-self.sin*v,self.origin[1]+self.sin*u+self.cos*v,z

    def save_mesh(self, ident, shape, role, material, layer, sources, *, state="inferred", room=None,
                  walk=None, props=None, fixture=False):
        if not shape.faces:
            return None
        if ident in self.objects:
            raise RuntimeError(f"duplicate component {ident}")
        world=[self.wp(p) for p in shape.vertices]
        shift=tuple((min(p[k] for p in world)+max(p[k] for p in world))*.5 for k in range(3))
        points=[tuple(p[k]-shift[k] for k in range(3)) for p in world]
        mesh=bpy.data.meshes.new(ident)
        mesh.from_pydata(points,(),shape.faces)
        mesh.update(calc_edges=True)
        ob=bpy.data.objects.new(ident,mesh)
        self.layers[layer].objects.link(ob)
        ob.location=shift
        ob.data.materials.append(self.materials[material])
        ob["component_id"]=ident
        ob["part_id"]=self.inputs["part_id"]
        ob["entity_id"]=self.inputs["entity_id"]
        ob["geometry_revision"]=self.inputs["geometry_revision"]
        ob["role"]=role
        ob["evidence_state"]=state
        ob["source_ids_json"]=json.dumps(tuple(dict.fromkeys(sources)),ensure_ascii=False)
        ob["acceptance_layer"]=layer
        if room:
            ob["room_id"]=room
        if walk:
            ob["walk_role"]=walk
        if material=="glass":
            ob["is_glass"]=True
        for k,v in (props or {}).items():
            ob[k]=v
        self.objects[ident]=ob
        self.expected[ident]=world
        if fixture:
            self.fixture_ids[room].append(ident)
        return ob

    def box(self, ident, bounds, role, material, layer, sources, **kw):
        shape=Geometry()
        shape.box(*bounds)
        return self.save_mesh(ident,shape,role,material,layer,sources,**kw)

    def control(self, ident, vertex):
        self.controls.append({"component_id":ident,"vertex_index":vertex,
                              "expected_xyz":[round(n,8) for n in self.expected[ident][vertex]]})

    def wall(self, ident, axis, center, length, elevation, depth, cuts, layer, sources, *, material="wall", state="inferred"):
        x0,x1=length
        z0,z1=elevation
        wall_cuts=[]
        for left,right,bottom,top in cuts:
            ll,rr=max(left,x0),min(right,x1)
            bb,tt=max(bottom,z0),min(top,z1)
            if rr>ll+.0001 and tt>bb+.0001:
                wall_cuts.append((ll,rr,bb,tt))
        xs=sorted(set(round(v,5) for v in [x0,x1]+[v for l,r,b,t in wall_cuts for v in (l,r)]))
        zs=sorted(set(round(v,5) for v in [z0,z1]+[v for l,r,b,t in wall_cuts for v in (b,t)]))
        solid=set()
        for i,(left,right) in enumerate(zip(xs,xs[1:])):
            for j,(bottom,top) in enumerate(zip(zs,zs[1:])):
                cx,cz=(left+right)*.5,(bottom+top)*.5
                if not any(l<cx<r and b<cz<t for l,r,b,t in wall_cuts):
                    solid.add((i,j))
        near,far=center-depth*.5,center+depth*.5
        shape=Geometry()
        table={}
        for i,j in sorted(solid):
            for a,b in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]:
                for side, n in [(0,near),(1,far)]:
                    k=(a,b,side)
                    if k not in table:
                        table[k]=len(shape.vertices)
                        shape.vertices.append((xs[a],n,zs[b]) if axis=="u" else (n,xs[a],zs[b]))
            a,b,c,d=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
            q0=[table[(*p,0)] for p in (a,b,c,d)]
            q1=[table[(*p,1)] for p in (a,b,c,d)]
            faces=[q0, q1[::-1]]
            for ii,jj,e in [(i,j-1,0),(i+1,j,1),(i,j+1,2),(i-1,j,3)]:
                if (ii,jj) not in solid:
                    ee=(e+1)%4
                    faces.append([q0[ee],q0[e],q1[e],q1[ee]])
            if axis=="v":
                faces=[f[::-1] for f in faces]
            shape.faces.extend(faces)
        self.window_openings[ident]=tuple(wall_cuts)
        return self.save_mesh(ident,shape,"wall",material,layer,sources,state=state,walk="obstacle",
                              props={"voids_json":json.dumps(wall_cuts),"wall_axis":axis,"wall_thickness_m":depth})

    @staticmethod
    def bar(shape,axis,left,right,near,far,bottom,top):
        if axis=="u":
            shape.box(left,right,near,far,bottom,top)
        else:
            shape.box(near,far,left,right,bottom,top)

    def window(self, ident, axis, center, cut, mullions, layer, sources, *, sill=None, state="photo_estimated",room=None):
        a,b,z0,z1=cut
        frame=Geometry()
        pane=Geometry()
        n0,n1=center-.048,center+.048
        bars=[a+.041,*[a+(b-a)*i/mullions for i in range(1,mullions)],b-.041]
        for i,p in enumerate(bars):
            w=.037 if i in (0,len(bars)-1) else .025
            self.bar(frame,axis,p-w,p+w,n0,n1,z0+.011,z1-.011)
        self.bar(frame,axis,a+.013,b-.013,n0,n1,z0+.014,z0+.087)
        self.bar(frame,axis,a+.013,b-.013,n0,n1,z1-.084,z1-.013)
        if z1-z0>1.35:
            middle=z0+(z1-z0)*.70
            self.bar(frame,axis,a+.013,b-.013,n0,n1,middle-.015,middle+.015)
        for a1,b1 in zip(bars,bars[1:]):
            self.bar(pane,axis,a1+.031,b1-.031,center-.005,center+.008,z0+.075,z1-.075)
        self.save_mesh(ident+"-F",frame,"window","frame",layer,sources,state=state,room=room)
        self.save_mesh(ident+"-P",pane,"glazing","glass",layer,sources,state=state,room=room)
        if sill is not None:
            surf,face=sill
            step=Geometry()
            low=min(center, surf+face*.12)
            high=max(center, surf+face*.12)
            self.bar(step,axis,a-.044,b+.044,low,high,z0-.098,z0-.013)
            self.save_mesh(ident+"-SILL",step,"window_sill","trim",layer,sources,state=state,room=room)

    def door(self, ident,axis,center,cut,layer,sources,*, leaves=1,into=1,state="inferred", shade="glass", hinge=0,room=None):
        left,right,z0,z1=cut
        frame=Geometry()
        for a,b in [(left+.006,left+.067),(right-.067,right-.006)]:
            self.bar(frame,axis,a,b,center-.075,center+.075,z0,z1-.01)
        self.bar(frame,axis,left+.006,right-.006,center-.075,center+.075,z1-.098,z1-.006)
        self.save_mesh(ident+"-FRAME",frame,"door_frame","frame",layer,sources,state=state,room=room,walk="obstacle")
        openings=max(1,leaves)
        if openings==1:
            sides=(left+.089,) if hinge==0 else (right-.089,)
        else:
            sides=(left+.089,right-.089)
        width=(right-left-.18)/len(sides)
        body=Geometry()
        glass=Geometry()
        hardware=Geometry()
        h=z1-z0-.11
        for p in sides:
            # Leaves are held nearly perpendicular to the wall, with a clear passage between jambs.
            normal=center+into*(.13+width*.50)
            if axis=="u":
                body.box(p-.036,p+.036,normal-width*.5,normal-width*.42,z0+.015,z0+h)
                body.box(p-.036,p+.036,normal+width*.42,normal+width*.50,z0+.015,z0+h)
                body.box(p-.038,p+.038,normal-width*.50,normal+width*.50,z0+.015,z0+.22)
                body.box(p-.038,p+.038,normal-width*.50,normal+width*.50,z0+h-.123,z0+h)
                glass.box(p-.015,p+.015,normal-width*.43,normal+width*.43,z0+.2,z0+h-.10)
                hardware.tube((p-.073,normal+into*(width*.37),z0+1.0),(p+.073,normal+into*(width*.37),z0+1.0),.018)
            else:
                body.box(normal-width*.5,normal-width*.42,p-.036,p+.036,z0+.015,z0+h)
                body.box(normal+width*.42,normal+width*.50,p-.036,p+.036,z0+.015,z0+h)
                body.box(normal-width*.5,normal+width*.50,p-.038,p+.038,z0+.015,z0+.22)
                body.box(normal-width*.5,normal+width*.50,p-.038,p+.038,z0+h-.123,z0+h)
                glass.box(normal-width*.43,normal+width*.43,p-.015,p+.015,z0+.2,z0+h-.10)
                hardware.tube((normal+into*(width*.37),p-.073,z0+1.0),(normal+into*(width*.37),p+.073,z0+1.0),.018)
        self.save_mesh(ident+"-LEAFS",body,"door_leaf","frame",layer,sources,state=state,room=room,walk="obstacle")
        self.save_mesh(ident+"-PANE",glass,"door_glazing",shade,layer,sources,state=state,room=room,walk="obstacle")
        self.save_mesh(ident+"-PULL",hardware,"door_hardware","steel",layer,sources,state=state,room=room)

    def stair_flight(self, ident, axis, start, end, span, z0,z1, count, layer, sources, *, room=None, rails=True):
        far0,far1=span
        sign=1 if end>start else -1
        length=abs(end-start)
        rise=(z1-z0)/count
        tread=length/count
        step_profile=[(0,z0-.14),(0,z0+rise)]
        sample=[]
        for k in range(count):
            s=(k+1)*tread
            z=z0+(k+1)*rise
            step_profile.append((s,z))
            path=(start+sign*(s-tread*.5),(far0+far1)*.5,z)
            sample.append(path if axis=="u" else (path[1],path[0],path[2]))
            if k<count-1:
                step_profile.append((s,z+rise))
        step_profile.extend([(length,z1-.24),(.0,z0-.24)])
        shape=Geometry()
        shape.wall_prism(axis,far0,far1,[(start+sign*s,z) for s,z in step_profile])
        self.save_mesh(ident,shape,"stair","stone",layer,sources,room=room,walk="support",
                       props={"steps":count,"rise_m":round(rise,6),"tread_m":round(tread,6)} )
        self.walk_profiles[ident]=sample
        if not rails:
            return
        bal=Geometry()
        metal=Geometry()
        for edge in (far0+.075,far1-.075):
            def xyz(p,h):
                return (p,edge,h) if axis=="u" else (edge,p,h)
            metal.tube(xyz(start,z0+rise+1.03),xyz(end,z1+1.03),.033)
            for j in range(0,count,2):
                t=(j+.5)/count
                pos=start+(end-start)*t
                base=z0+(j+1)*rise
                bal.tube(xyz(pos,base),xyz(pos,base+1.0),.018,8)
        self.save_mesh(ident+"-RAILS",metal,"rail","steel",layer,sources,room=room,walk="obstacle")
        self.save_mesh(ident+"-BALUSTERS",bal,"rail","steel",layer,sources,room=room,walk="obstacle")

