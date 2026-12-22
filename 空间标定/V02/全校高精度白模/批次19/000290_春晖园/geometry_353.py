"""Editable mesh building blocks for the spring hall's surveyed site and rooms."""
import json
import math
import site
import sys
from collections import defaultdict
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

try:
    import shapely
except ImportError:
    sys.path.append(site.getusersitepackages())
    import shapely
from shapely.geometry import Point, Polygon, LineString
from shapely.geometry.polygon import orient

PART='SYSU-SC-DRAFT-PART-000290'
DESIGN='CHUNHUI-353-R01'
FROZEN='CH353-FROZEN'
SITE='CH353-SITE25'
DOOR='CH353-SOUTH19'
AERIAL='CH353-AIR23'
DORM='CH353-DORM25'
INT='CH353-CANTEEN26'
INF='CH353-NEW-GEOMETRY'
SRC=(INF,SITE)
PALETTE={
    'wall':(.78,.79,.78,1), 'rib':(.69,.70,.72,1),'cream':(.87,.86,.82,1),
    'roof':(.46,.49,.49,1),'court':(.61,.66,.67,1),'floor':(.77,.78,.76,1),
    'dark':(.33,.36,.38,1),'frame':(.42,.46,.48,1),'glass':(.73,.84,.87,.33),
    'metal':(.58,.64,.65,1),'wood':(.68,.64,.56,1),'soft':(.77,.78,.76,1),
    'stone':(.56,.57,.56,1),'road':(.47,.51,.51,1),'site':(.60,.63,.56,1),
    'fixture':(.84,.86,.85,1),'terrace':(.76,.75,.71,1),'stair':(.66,.69,.68,1),
    'joints':(.49,.51,.51,1), 'leaf':(.61,.64,.65,1),
}


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def dump(path, data):
    Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n', encoding='utf-8')


def vector(p):
    return np.asarray(p,float)


def unit(p):
    p=vector(p); return p/np.linalg.norm(p)


def perp(p):
    return np.array([-p[1],p[0]])


def point_xyz(p,z):
    return [float(p[0]),float(p[1]),float(z)]


def polygons(geom):
    if geom.is_empty:
        return
    if geom.geom_type=='Polygon':
        yield orient(geom,sign=1.)
    elif hasattr(geom,'geoms'):
        for part in geom.geoms:
            yield from polygons(part)


def make_material(name, color):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=color
    mat.use_nodes=True
    bsdf=mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value=(*color[:3],1)
    bsdf.inputs['Roughness'].default_value=.60 if name!='glass' else .20
    if name=='metal': bsdf.inputs['Metallic'].default_value=.32
    if name=='glass':
        bsdf.inputs['Alpha'].default_value=.31
    return mat


class Geometry:
    def __init__(self):
        self.vertices=[]; self.faces=[]; self.mats=[]

    def new_points(self, vertices, faces, material):
        start=len(self.vertices)
        self.vertices.extend(tuple(v) for v in vertices)
        self.faces.extend(tuple(start+i for i in face) for face in faces)
        self.mats.extend([material]*len(faces))

    def box(self, xy, z, size, material='wall', tangent=(1,0)):
        x,y,h=size
        if min(x,y,h)<=.0001:
            return
        u=unit(tangent); v=perp(u); c=vector(xy)
        base=[c+sx*u*x*.5+sy*v*y*.5 for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1))]
        vs=[point_xyz(i,j) for j in (z,z+h) for i in base]
        self.new_points(vs,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],material)

    def between(self, a, b, z, width, height, material='wall'):
        a,b=vector(a),vector(b); d=b-a
        length=float(np.linalg.norm(d))
        if length>.002:
            self.box((a+b)*.5,z,(length,width,height),material,d)

    def beam3(self, a, b, width, material='metal'):
        a,b=Vector(a),Vector(b); direction=b-a
        if direction.length<.002:
            return
        u=direction.normalized()
        v=u.cross(Vector((0,0,1)))
        if v.length<.01:
            v=u.cross(Vector((1,0,0)))
        v.normalize(); w=u.cross(v).normalized()
        verts=[tuple(end+(v*i+w*j)*width*.5) for end in (a,b) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
        self.new_points(verts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],material)

    def cylinder(self, xy, z, radius, height, material='metal', n=20, top_radius=None):
        x,y=xy; tr=radius if top_radius is None else top_radius
        vs=[(x+r*math.cos(2*math.pi*k/n),y+r*math.sin(2*math.pi*k/n),h) for r,h in [(radius,z),(tr,z+height)] for k in range(n)]
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
        faces.extend((j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n))
        self.new_points(vs,faces,material)

    def prism(self, geom, z, high, material='wall'):
        for poly in polygons(geom):
            if poly.area<=.00005: continue
            vs=[]; register={}

            def vertex(q, top):
                x,y=q; key=(round(x,7),round(y,7),top)
                if key not in register:
                    register[key]=len(vs); vs.append((x,y,high if top else z))
                return register[key]
            faces=[]
            for tri in shapely.constrained_delaunay_triangles(poly).geoms:
                seq=list(orient(tri,sign=1).exterior.coords)[:-1]
                if tri.area<1e-7:continue
                faces.append(tuple(vertex(p,True) for p in seq))
                faces.append(tuple(vertex(p,False) for p in reversed(seq)))
            for ring in (poly.exterior,*poly.interiors):
                points=list(ring.coords)
                for a,b in zip(points,points[1:]):
                    if math.dist(a,b)>.00003:
                        faces.append((vertex(a,False),vertex(b,False),vertex(b,True),vertex(a,True)))
            self.new_points(vs,faces,material)


class Project:
    def __init__(self, root):
        self.root=Path(root)
        self.campus=load(self.root/'campus_input.json')
        self.sketch=load(self.root/'开工草图坐标.json')
        self.raw=load(self.root/'草图量读输入.json')
        self.evidence=load(self.root/'evidence.json')
        self.forms={k:Polygon(v['outer'],v['holes']) for k,v in self.sketch['polygons'].items()}
        self.levels={e['id']:e['floor_z_m'] for e in self.sketch['levels']}
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene=bpy.context.scene; self.scene.name='Chunhui_353_White_Model'
        self.scene.unit_settings.system='METRIC'; self.scene.unit_settings.scale_length=1.0
        self.master=bpy.data.collections.new('Campus_Model'); self.scene.collection.children.link(self.master)
        self.reference=bpy.data.collections.new('Reference_353'); self.scene.collection.children.link(self.reference)
        self.reference.hide_render=True
        self.groups={}; self.materials={k:make_material(k,v) for k,v in PALETTE.items()}
        self.ids=set(); self.controls=[]; self.paths=[]; self.contacts=[]; self.room_rows={}
        self.room_openings=[]; self.seats=defaultdict(int); self.layout={}
        self.site_object=None

    def group(self, name):
        if name not in self.groups:
            col=bpy.data.collections.new(name); self.master.children.link(col); self.groups[name]=col
        return self.groups[name]

    def add(self, identifier, geometry, role, group, *, source=SRC, state='inferred', walk=None, room=None):
        if identifier in self.ids: raise ValueError(f'duplicate identifier {identifier}')
        if not geometry.faces: raise ValueError(f'empty mesh {identifier}')
        self.ids.add(identifier)
        mesh=bpy.data.meshes.new(identifier); mesh.from_pydata(geometry.vertices,[],geometry.faces); mesh.update()
        obj=bpy.data.objects.new(identifier,mesh); self.group(group).objects.link(obj)
        obj['part_id']=PART; obj['entity_id']=self.campus['entity_id']; obj['geometry_revision']=self.campus['geometry_revision']
        obj['component_id']=identifier; obj['role']=role; obj['evidence_state']=state
        obj['source_ids_json']=json.dumps(source,ensure_ascii=False)
        if walk: obj['walk_role']=walk
        if room:
            obj['room_id']=room
            if role in ('fixture','equipment','furniture'):
                self.room_rows[room]['fixture_ids'].append(identifier)
        order=list(dict.fromkeys(geometry.mats))
        for name in order:mesh.materials.append(self.materials[name])
        indexes={name:index for index,name in enumerate(order)}
        mesh.polygons.foreach_set('material_index',[indexes[key] for key in geometry.mats])
        return obj

    def anchor(self, obj, geometry, index=0):
        self.controls.append({'component_id':obj['component_id'],'vertex_index':index,
                              'expected_xyz':[float(x) for x in geometry.vertices[index]]})

    def room(self, identifier, level, name, use, *, source=SRC, state='inferred', area=None):
        if identifier in self.room_rows: raise ValueError(f'duplicate room {identifier}')
        row={'id':identifier,'level':level,'name':name,'use':use,'state':state,
             'source_ids':list(source),'fixture_ids':[]}
        if area is not None: row['basis_area_m2']=round(float(area),3)
        self.room_rows[identifier]=row
        return identifier

    def working_xy(self, name):
        return vector(self.sketch['features'][name]['xy'])

    def cad(self, coords):
        a,b,x,y=self.sketch['pdf_registration']['coefficients']
        return vector(coords) @ np.array([[a,b],[b,-a]]).T+[x,y]

    def route(self, identifier, level, points, clearance=.18, kind='visitor'):
        cleaned=[]
        for p in points:
            fix=[round(float(i),6) for i in p]
            if not cleaned or math.dist(cleaned[-1],fix)>1e-5:
                cleaned.append(fix)
        self.paths.append({'id':identifier,'level':level,'clearance_m':clearance,
                           'audience':kind,'points':cleaned})

    def opening(self, room, identifier, center, tangent, width, z, **more):
        self.room_openings.append({'room_id':room,'id':identifier,'center_xyz':point_xyz(center,z),
                                   'tangent_xy':unit(tangent).tolist(),'clear_width_m':float(width),**more})

    def save(self, additional):
        self.scene['building_revision']=DESIGN
        self.scene['coordinates']='EPSG:32649; V01 XY offset; EGM2008 project display Z; metres'
        self.scene['part_id']=PART
        self.scene['evidence_epoch']='2025 fit-out; 2026 operation reviewed'
        save_path=self.root/'model.blend'; bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(save_path),compress=True)
        rooms=list(self.room_rows.values())
        manifest={k:self.campus[k] for k in ('part_id','entity_id','geometry_revision')}
        manifest.update({'design_revision':DESIGN,'scene':self.scene.name,'collection':'Campus_Model',
                         'coordinate_system':self.campus['coordinates'],'levels':self.sketch['levels'],
                         'rooms':rooms,'control_points':self.controls,'paths':self.paths,'site_contacts':self.contacts,
                         'openings':self.room_openings,'fixture_counts':dict(self.seats),'layout':self.layout,
                         **additional})
        dump(self.root/'model.json',manifest)


def rect(xy,tangent,width,depth):
    center=vector(xy); u=unit(tangent); v=perp(u)
    return Polygon([center + i*u*width*.5+j*v*depth*.5 for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))])


def panels(a,b,z,h,thickness,g, openings=(), material='wall'):
    a,b=vector(a),vector(b); length=float(np.linalg.norm(b-a)); u=unit(b-a)
    previous=0.
    for mid,width,bottom,top in sorted(openings):
        lo=max(0.,mid-width*.5); hi=min(length,mid+width*.5)
        if lo<previous-.006 or hi<lo+.075:raise ValueError(f'overlapping panel cut on {a}, {b}: {openings}')
        if lo-previous>.003:
            g.between(a+u*previous,a+u*lo,z,thickness,h,material)
        if bottom>.002:
            g.between(a+u*lo,a+u*hi,z,thickness,bottom,material)
        if h-top>.002:
            g.between(a+u*lo,a+u*hi,z+top,thickness,h-top,material)
        previous=hi
    if length-previous>.003:
        g.between(a+u*previous,b,z,thickness,h,material)


def frame(g, xy, tangent, z, width, height, kind, *, depth=.07, glazed=True, sections=2, base=.0):
    u=unit(tangent); xy=vector(xy); left=xy-u*width*.5; right=xy+u*width*.5; r=.035
    g.box(left+u*r*.5,z,(r,depth,height),'frame',u)
    g.box(right-u*r*.5,z,(r,depth,height),'frame',u)
    g.between(left+u*r,right-u*r,z+height-r,depth,r,'frame')
    if kind!='door':
        g.between(left+u*r,right-u*r,z,depth,r,'frame')
    if kind=='window':
        if glazed:
            g.box(xy,z+r,(width-2*r,.010,height-2*r),'glass',u)
        for i in range(1,sections):
            g.box(left+u*(i*width/sections),z+r,(r,.080,height-2*r),'frame',u)
        g.between(left+u*r,right-u*r,z+height*.58,.070,.035,'frame')
    elif kind=='serving':
        rail_z=z+height*.55
        g.between(left+u*r,right-u*r,rail_z,.075,.04,'frame')
        if glazed: g.box(xy,rail_z+.04,(width-2*r,.012,height*.45-.07),'glass',u)
        for i in range(1,sections):
            g.box(left+u*(i*width/sections),rail_z,(r,.08,height*.45),'frame',u)


def open_leaf(g, center, tangent, z, width=.88, height=2.02, side=-1, opening_side=1, material='leaf', glazed=False):
    u=unit(tangent); v=perp(u)*opening_side
    pole=vector(center)+side*u*(width*.5-.05)
    direction=unit(v+.07*(-side)*u)
    leaf_width=width-.10; mid=pole+direction*leaf_width*.5
    if glazed:
        g.box(mid,z+.03,(leaf_width,.055,.30),'frame',direction)
        g.box(mid,z+.33,(leaf_width-.06,.012,height-.39),'glass',direction)
        g.box(mid,z+height-.065,(leaf_width,.055,.065),'frame',direction)
        for end in (-1,1):g.box(mid+direction*end*(leaf_width*.5-.026),z+.33,(.055,.055,height-.36),'frame',direction)
    else:
        g.box(mid,z+.018,(leaf_width,.044,height-.04),material,direction)
    endpoint=pole+direction*(leaf_width-.10)
    g.between(endpoint-perp(direction)*.073,endpoint+perp(direction)*.073,z+.99,.035,.043,'metal')


def generate_bvh(obj):
    verts=[obj.matrix_world @ v.co for v in obj.data.vertices]
    faces=[list(p.vertices) for p in obj.data.polygons]
    return BVHTree.FromPolygons(verts,faces)


def sample_bvh(tree, xy, start=90.):
    hit=tree.ray_cast(Vector((xy[0],xy[1],start)),Vector((0,0,-1)),100.)[0]
    if hit is None:
        raise ValueError(f'No support at {xy}')
    return round(float(hit.z),6)
