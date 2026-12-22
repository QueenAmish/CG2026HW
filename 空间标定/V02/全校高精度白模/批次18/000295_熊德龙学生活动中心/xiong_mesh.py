
"""Editable mesh construction in the 301 building's orthonormal working frame."""
from __future__ import annotations

import json
from math import atan2, cos, pi, sin, sqrt
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT/'layout_xiong.json').read_text(encoding='utf-8'))
CAMPUS = json.loads((ROOT/'campus_input.json').read_text(encoding='utf-8'))
PLAN = json.loads((ROOT/'骨架与通行草图.json').read_text(encoding='utf-8'))
EVIDENCE = json.loads((ROOT/'evidence.json').read_text(encoding='utf-8'))
AX = DATA['transform']
ORG = AX['origin_local_xy_m']
EAST = AX['u_axis_east']
SOUTH = AX['s_axis_south']
LEVEL = DATA['level_z']
DEFAULT = ('A-07',)
EXTERIOR = ('A-03','A-04','A-05','A-06','A-08','A-11')
ROOF = ('A-05','A-06','A-11')
INTERIOR = ('A-01','I-01')
MATERIALS={}
COLLECTIONS={}
FIXTURES={}
CONTROLS=[]
PROOFS={}
PATHS=[]
CONTACTS=[]
DOORS=[]
SCENE=None

def world(p):
    u,s,z = p
    return (ORG[0]+EAST[0]*u+SOUTH[0]*s,ORG[1]+EAST[1]*u+SOUTH[1]*s,z)

def local(p):
    x,y,z=p
    dx,dy=x-ORG[0],y-ORG[1]
    return (dx*EAST[0]+dy*EAST[1],dx*SOUTH[0]+dy*SOUTH[1],z)

def material(name, rgb, roughness=.68, alpha=1.):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*rgb,alpha)
    m.use_nodes=True
    b=m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value=(*rgb,1)
    b.inputs['Roughness'].default_value=roughness
    if alpha<1:
        b.inputs['Alpha'].default_value=alpha
        b.inputs['Transmission Weight'].default_value=.26
        if hasattr(m,'surface_render_method'):
            m.surface_render_method='DITHERED'
    MATERIALS[name]=m
    return m

def setup():
    global SCENE
    bpy.ops.wm.read_factory_settings(use_empty=True)
    SCENE=bpy.context.scene
    SCENE.name='Xiongdelong_301_White_Model'
    SCENE.unit_settings.system='METRIC'
    SCENE.unit_settings.scale_length=1.
    SCENE.world=bpy.data.worlds.new('Neutral studio')
    SCENE.world.color=(.42,.45,.47)
    SCENE['part_id']=CAMPUS['part_id']
    SCENE['entity_id']=CAMPUS['entity_id']
    SCENE['geometry_revision']=CAMPUS['geometry_revision']
    SCENE['design_geometry_revision']='white_model_301_R01'
    SCENE['coordinate_reference']='V01 EPSG:32649, EGM2008 display'
    main=bpy.data.collections.new('Campus_Model')
    SCENE.collection.children.link(main)
    COLLECTIONS['Campus_Model']=main
    for cat in ('Site','Outer walls','Entrance','Roof','Tower','Stairs','L1','L2','L3','L4','L5','Hall 205','Lecture 105'):
        col=bpy.data.collections.new(cat)
        main.children.link(col)
        COLLECTIONS[cat]=col
    for cat in ('Context only','Cameras and diagnostics'):
        col=bpy.data.collections.new(cat)
        SCENE.collection.children.link(col)
        COLLECTIONS[cat]=col
    for name, rgb in {
        'tile':(.78,.76,.715),'plaster':(.82,.80,.75),'sill':(.69,.68,.65),'concrete':(.67,.67,.645),
        'beam':(.75,.738,.695),'coping':(.81,.80,.77),'column':(.68,.595,.56),'column_base':(.61,.535,.502),
        'joint':(.46,.445,.412),'letter':(.38,.268,.235),'steel':(.395,.413,.418),
        'roof':(.57,.59,.590),'roof_south':(.61,.635,.612),'membrane':(.53,.56,.54),'tower_tile':(.56,.46,.416),
        'floor':(.69,.690,.658),'paving':(.54,.555,.535),'pathlight':(.64,.635,.585),
        'terrazzo':(.545,.565,.553),'clearwater':(.46,.54,.535),'ground':(.54,.562,.521),
        'border_ground':(.505,.535,.49),'soil':(.445,.447,.406),'leaf':(.48,.54,.46),
        'shadow':(.255,.275,.276),'wall_i':(.80,.789,.738),'wood':(.65,.615,.559),'wood_dark':(.53,.48,.422),
        'seat':(.404,.422,.417),'seat_back':(.57,.52,.456),'screen':(.48,.505,.509),
        'light':(.875,.863,.816),'rubber':(.35,.37,.375),'white_keys':(.865,.854,.81),
        'black_keys':(.27,.287,.29),'band':(.46,.452,.415),'acoustic':(.72,.688,.632),
    }.items():
        material(name,rgb)
    material('glass',(.54,.617,.626),.36,.38)

class Mesh:
    def __init__(self):
        self.v=[]
        self.f=[]
        self.materials=[]
        self.smooth=[]

    def append(self, vertices, faces, material='plaster', smooth=None):
        off=len(self.v)
        self.v.extend([tuple(p) for p in vertices])
        self.f.extend([tuple(off+i for i in f) for f in faces])
        if isinstance(material,str):
            self.materials.extend([material]*len(faces))
        else:
            self.materials.extend(material)
        self.smooth.extend(smooth if smooth is not None else [False]*len(faces))
        return self

    def block(self, u0,s0,z0,u1,s1,z1,mat='plaster'):
        if min(u1-u0,s1-s0,z1-z0)<=.00003:
            return self
        return self.append([
            (u0,s0,z0),(u1,s0,z0),(u1,s1,z0),(u0,s1,z0),
            (u0,s0,z1),(u1,s0,z1),(u1,s1,z1),(u0,s1,z1),
        ],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)

    def wedge(self, ring, lower, upper, mat='plaster'):
        if len(ring)<3:
            return self
        ring=[tuple(p) for p in ring]
        a=sum(ring[j][0]*ring[(j+1)%len(ring)][1]-ring[(j+1)%len(ring)][0]*ring[j][1] for j in range(len(ring)))
        if a<0:
            ring.reverse()
        n=len(ring)
        zz1=[lower]*n if isinstance(lower,(int,float)) else list(lower if a>=0 else reversed(lower))
        zz2=[upper]*n if isinstance(upper,(int,float)) else list(upper if a>=0 else reversed(upper))
        verts=[(*p,v) for p,v in zip(ring,zz1)]+[(*p,v) for p,v in zip(ring,zz2)]
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
        faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
        return self.append(verts,faces,mat)

    def panel(self,a,b,z0,z1,thick,mat='plaster',off=0.0):
        au,av=a; bu,bv=b; dx,dy=bu-au,bv-av
        norm=sqrt(dx*dx+dy*dy)
        if norm<.0003 or z1-z0<.0003:
            return self
        nx,ny=-dy/norm,dx/norm
        q0,q1=off-thick/2,off+thick/2
        return self.wedge([(au+nx*q0,av+ny*q0),(bu+nx*q0,bv+ny*q0),(bu+nx*q1,bv+ny*q1),(au+nx*q1,av+ny*q1)],z0,z1,mat)

    def prism(self, item,z0,z1,mat='plaster'):
        # Reuse the explicit outer/inner edges in the individually constrained triangles.
        colors=[]
        verts=[]
        ids={}
        faces=[]
        def idx(p,z):
            val=(round(p[0],6),round(p[1],6),round(z,6))
            if val not in ids:
                ids[val]=len(verts)
                verts.append(val)
            return ids[val]
        for triangle in item['triangles']:
            a,b,c=triangle
            if (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])<0:
                triangle=[a,c,b]
            faces.append(tuple(idx(p,z1) for p in triangle))
            faces.append(tuple(idx(p,z0) for p in reversed(triangle)))
        for ring in item['rings']:
            for a,b in zip(ring,ring[1:]+ring[:1]):
                faces.append((idx(a,z0),idx(b,z0),idx(b,z1),idx(a,z1)))
        return self.append(verts,faces,mat)

    def rod(self,a,b,r,mat='steel',n=12,tip=None):
        start,end=Vector(a),Vector(b)
        d=end-start
        if d.length<.0001:
            return self
        axis=d.normalized()
        first=axis.cross(Vector((0,0,1)))
        if first.length<.05:
            first=axis.cross(Vector((0,1,0)))
        first.normalize()
        second=axis.cross(first).normalized()
        rr=r if tip is None else tip
        radial=[cos(2*pi*i/n)*first+sin(2*pi*i/n)*second for i in range(n)]
        verts=[tuple(start+r*v) for v in radial]+[tuple(end+rr*v) for v in radial]
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
        faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
        return self.append(verts,faces,mat,[False,False]+[True]*n)

    def torus_strip(self, center, r0, r1, z0,z1,a0=0.,a1=2*pi,n=48,mat='roof'):
        u,s=center
        verts=[]
        closed=abs(abs(a1-a0)-2*pi)<.0001
        count=n if closed else n+1
        for i in range(count):
            q=a0+(a1-a0)*i/n
            verts.extend([(u+cos(q)*r0,s+sin(q)*r0,z0),(u+cos(q)*r1,s+sin(q)*r1,z0),
                          (u+cos(q)*r1,s+sin(q)*r1,z1),(u+cos(q)*r0,s+sin(q)*r0,z1)])
        faces=[]
        for i in range(n):
            a=i*4;b=((i+1)%count)*4
            faces.extend([(a,b,b+1,a+1),(a+1,b+1,b+2,a+2),(a+2,b+2,b+3,a+3),(a+3,b+3,b,a)])
        if not closed:
            faces.extend([(0,1,2,3),(n*4+3,n*4+2,n*4+1,n*4)])
        return self.append(verts,faces,mat)

    def lathe(self,center,profile,mat='roof',n=48):
        u,s=center
        verts=[(u+r*cos(2*pi*i/n),s+r*sin(2*pi*i/n),z) for r,z in profile for i in range(n)]
        faces=[tuple(reversed(range(n)))]
        for ring in range(len(profile)-1):
            h=ring*n
            for i in range(n):
                j=(i+1)%n
                faces.append((h+i,h+j,h+n+j,h+n+i))
        faces.append(tuple(range((len(profile)-1)*n,len(profile)*n)))
        return self.append(verts,faces,mat,[False]+[True]*(len(faces)-2)+[False])

    def skin(self,triangles,mat):
        ids,verts,faces={},[],[]
        for triangle in triangles:
            ids_here=[]
            for p in triangle:
                v=tuple(round(i,6) for i in p)
                if v not in ids:
                    ids[v]=len(verts)
                    verts.append(v)
                ids_here.append(ids[v])
            p,q,r=triangle
            if (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])<0:
                ids_here.reverse()
            if len(set(ids_here))==3:
                faces.append(ids_here)
        return self.append(verts,faces,mat)

    def build(self, name, comp, cat, role, source=DEFAULT, state='inferred', walk=None, lv=None, room=None, anchor=False, **extras):
        if not self.f:
            return None
        if bpy.data.objects.get(comp):
            raise ValueError(f'duplicate object ID {comp}')
        local_pts=[(EAST[0]*u+SOUTH[0]*s,EAST[1]*u+SOUTH[1]*s,z) for u,s,z in self.v]
        mm=bpy.data.meshes.new(comp)
        mm.from_pydata(local_pts,[],[tuple(reversed(p)) for p in self.f])
        mm.update()
        palette={m:j for j,m in enumerate(dict.fromkeys(self.materials))}
        for mat in palette:
            mm.materials.append(MATERIALS[mat])
        mm.polygons.foreach_set('material_index',[palette[m] for m in self.materials])
        mm.polygons.foreach_set('use_smooth',self.smooth)
        obj=bpy.data.objects.new(comp,mm)
        obj.location=(*ORG,0.)
        COLLECTIONS[cat].objects.link(obj)
        tag(obj,name,comp,role,source,state,walk,lv,room,extras)
        if anchor:
            for i in ([0] if anchor is True else anchor):
                CONTROLS.append({'component_id':comp,'vertex_index':i,'expected_xyz':world(self.v[i])})
        return obj

def tag(obj,name,comp,role,source,state,walk,lv,room,extras):
    obj['part_id']=CAMPUS['part_id']
    obj['entity_id']=CAMPUS['entity_id']
    obj['geometry_revision']=CAMPUS['geometry_revision']
    obj['component_id']=comp
    obj['label']=name
    obj['role']=role
    obj['evidence_state']=state
    obj['source_ids_json']=json.dumps(list(source),ensure_ascii=False)
    if walk:
        obj['walk_role']=walk
    if lv:
        obj['level_id']=lv
    if room:
        obj['room_id']=room
        if role in {'equipment','furniture','fixture','exhibit'}:
            FIXTURES.setdefault(room,[]).append(comp)
    for k,v in extras.items():
        obj[k]=v

def text_mesh(body, center, char_size, comp, category, normal, sources, mat='letter', room=None):
    if not hasattr(text_mesh,'font'):
        text_mesh.font=bpy.data.fonts.load('C:/Windows/Fonts/simkai.ttf')
    curve=bpy.data.curves.new(f'text-{comp}','FONT')
    curve.body=body
    curve.font=text_mesh.font
    curve.size=char_size
    curve.align_x='CENTER'
    curve.align_y='CENTER'
    curve.resolution_u=6
    curve.extrude=.012 if char_size<.55 else .020
    curve.bevel_depth=.0064
    curve.bevel_resolution=1
    ob=bpy.data.objects.new(comp,curve)
    COLLECTIONS[category].objects.link(ob)
    if normal=='east':
        xx=(SOUTH[0]*-1,SOUTH[1]*-1,0)
        zz=(*EAST,0)
    elif normal=='north':
        xx=(*EAST,0)
        zz=(-SOUTH[0],-SOUTH[1],0)
    else:
        xx=(*EAST,0)
        zz=(*SOUTH,0)
    yy=(0,0,1)
    ob.matrix_world=Matrix((xx,yy,zz)).transposed().to_4x4()
    ob.location=world(center)
    bpy.context.view_layer.update()
    mesh=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    transform=ob.matrix_world.copy()
    bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.curves.remove(curve)
    ob=bpy.data.objects.new(comp,mesh)
    COLLECTIONS[category].objects.link(ob)
    ob.matrix_world=transform
    mesh.materials.append(MATERIALS[mat])
    tag(ob,body,comp,'sign',sources,'photo_estimated',None,None,room,{})
    return ob

def linepoint(a,b,dist):
    length=sqrt((b[0]-a[0])**2+(b[1]-a[1])**2)
    q=dist/length
    return (a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q)

def poly_axis_mesh(points,z0,z1,mat='plaster'):
    vecs=[Vector((a,b,0.)) for a,b in points]
    indices={tuple(v):i for i,v in enumerate(vecs)}
    tri=[[v if isinstance(v,int) else indices[tuple(v)] for v in ff] for ff in tessellate_polygon([vecs])]
    face_data={'rings':[points],'triangles':[[points[i] for i in face] for face in tri]}
    # Tessellation uses integer positions on Blender 5.2.
    return Mesh().prism(face_data,z0,z1,mat)

def add_path(id,level,stations,clearance=.23):
    PATHS.append({'id':id,'level':level,'points':[world(p) for p in stations],
                  'clearance_m':clearance,'architecture_points':stations})

def add_contact(id,p):
    CONTACTS.append({'id':id,'xyz':world(p)})

def grade_top(u,s):
    for t in DATA['terrain_patch']:
        a,b,c=t
        den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(den)<1e-10:
            continue
        wa=((b[1]-c[1])*(u-c[0])+(c[0]-b[0])*(s-c[1]))/den
        wb=((c[1]-a[1])*(u-c[0])+(a[0]-c[0])*(s-c[1]))/den
        wc=1-wa-wb
        if min(wa,wb,wc)>=-1e-6:
            return wa*a[2]+wb*b[2]+wc*c[2]
    raise ValueError(f'point outside adjusted grade: {(u,s)}')
