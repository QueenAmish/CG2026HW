"""Small editable mesh operations and V01/Blender exchange. No building plans live here."""
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector
import json, math, hashlib, random
from math import atan2,cos,sin,pi

def read(p):
    return json.loads(p.read_text(encoding='utf8'))
def write(p,d):
    p.write_text(json.dumps(d,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def seq(a,b,n):
    return [a+(b-a)*i/n for i in range(n+1)]
def orient(a):
    return round(math.cos(a),12),round(math.sin(a),12)

# White-model greys, sRGB PBR swatch, perceptual roughness, metalness.
BASE={
 'wall':(.72,'e3dccc',.84,0),'board':(.81,'eee5d2',.65,0),
 'floor':(.64,'b8a38c',.61,0),'ceiling':(.84,'eee7db',.78,0),
 'mortar':(.59,'887264',.93,0),'base':(.52,'827e76',.86,0),
 'clay':(.68,'af6a51',.86,0),'ochre':(.68,'bd7860',.86,0),
 'fired':(.67,'a75e47',.84,0),'old':(.66,'9d5845',.91,0),
 'soldier':(.63,'985440',.89,0),'stone':(.76,'b8aba0',.79,0),
 'ashlar':(.66,'a49d92',.83,0),'flint':(.55,'746c5d',.76,0),
 'slate':(.60,'76685e',.74,0),'tile':(.63,'887769',.72,0),
 'ridge':(.57,'5e7068',.53,0),'glaze':(.55,'527166',.39,0),
 'wood':(.48,'524036',.58,0),'dark':(.38,'392e29',.48,0),
 'oak':(.58,'976542',.59,0),'maple':(.69,'bd946a',.53,0),
 'glazing':(.31,'52646b',.2,.13),'screen':(.30,'29363f',.27,.23),
 'brass':(.57,'b18b4e',.39,.69),'iron':(.42,'484a4a',.63,.54),
 'zinc':(.59,'82827e',.58,.52),'steel':(.65,'b4b9bd',.42,.68),
 'light':(.88,'f4efd6',.43,0),'ceramic':(.82,'e7ece6',.25,0),
 'linen':(.59,'466160',.86,0),'fabric':(.57,'716658',.84,0),
 'book1':(.69,'9f5c46',.71,0),'book2':(.57,'40656c',.73,0),
 'book3':(.68,'b38d57',.72,0),'book4':(.66,'6e6259',.76,0),
 'paper':(.8,'e6dace',.78,0),'kraft':(.64,'b5976e',.87,0),
 'soil':(.45,'71685a',.9,0),'path':(.61,'968776',.8,0)}
def linear(rgb):
    return tuple(((int(rgb[i:i+2],16)/255.+.055)/1.055)**2.4 for i in [0,2,4])
def colorize(mat,tag,custom):
    grey,rgb,r,m=BASE[tag]
    rgb=custom.get(tag,rgb)
    col=linear(rgb)
    mat.diffuse_color=(*col,1)
    mat.roughness=r;mat.metallic=m
    mat.use_nodes=True
    nt=mat.node_tree;nd=nt.nodes;join=nt.links.new
    bs=next(n for n in nd if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=(*col,1)
    bs.inputs['Roughness'].default_value=r;bs.inputs['Metallic'].default_value=m
    if tag=='glazing':
        bs.inputs['IOR'].default_value=1.48
        bs.inputs['Transmission Weight'].default_value=.37
        bs.inputs['Coat Weight'].default_value=.34
        return
    masonry=tag in {'clay','ochre','fired','old','soldier','mortar','slate','tile','flint','base','ashlar','stone','glaze','ridge'}
    grain=tag in {'wood','dark','oak','maple','wall','floor','walnut','inlay','quarry','quarry2'}
    if not (masonry or grain):return
    def node(k,x,y):
        n=nd.new('ShaderNode'+k);n.location=(x,y);return n
    co=node('TexCoord',-940,50)
    # Object-space metric texture, with local grain for the wood and fine grains for stone.
    src=co.outputs['Object']
    if tag in {'wood','dark','oak','maple','walnut','inlay'}:
        vec=node('VectorMath',-790,55);vec.operation='MULTIPLY';vec.inputs[1].default_value=(1.3,12,2.5)
        join(src,vec.inputs[0]);src=vec.outputs['Vector']
    val=node('TexNoise',-580,150);val.inputs['Scale'].default_value=1.4 if masonry else 3.3
    val.inputs['Detail'].default_value=4.0;val.inputs['Roughness'].default_value=.68
    join(src,val.inputs['Vector'])
    grad=node('ValToRGB',-320,210);join(val.outputs['Fac'],grad.inputs[0])
    low,high=grad.color_ramp.elements
    low.position=.20;high.position=.78
    low.color=(*(x*(.68 if masonry else .81) for x in col),1)
    high.color=(*(min(1,x*(1.21 if masonry else 1.09)) for x in col),1)
    join(grad.outputs[0],bs.inputs['Base Color'])
    micro=node('TexNoise',-558,-190)
    micro.inputs['Scale'].default_value=72 if masonry else 28
    micro.inputs['Detail'].default_value=2.5
    join(src,micro.inputs['Vector'])
    bump=node('Bump',-278,-196);bump.inputs['Distance'].default_value=.0031 if masonry else .0022
    bump.inputs['Strength'].default_value=.24 if masonry else .14
    join(micro.outputs['Fac'],bump.inputs['Height']);join(bump.outputs['Normal'],bs.inputs['Normal'])
    mat['finish']='metric procedural mottling and fine roughness, inferred'

BOX=((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))
class Piece:
    """Geometry of one individually selectable part. U,V corners transform by a planar
    rotation in the building frame. Facade operations have the exterior towards -V."""
    def __init__(self,d,key,role='detail',zone='out',source='DESIGN',room=None,level=None,walk='obstacle',at=(0,0),ang=0,why='inferred'):
        self.d=d;self.key=key;self.role=role;self.zone=zone;self.source=source;self.room=room
        self.level=level;self.walk=walk;self.at=at;self.ang=ang;self.why=why
        self.v=[];self.f=[];self.tag=[];self.smooth=[]
    def mesh(self,vs,fs,mat,soft=False):
        a=len(self.v)
        self.v.extend(vs)
        self.f.extend([tuple(a+i for i in face) for face in fs])
        self.tag.extend([mat]*len(fs));self.smooth.extend([soft]*len(fs))
        return self
    def block(self,x1,x2,y1,y2,z1,z2,m):
        assert x2>x1+.00001 and y2>y1+.00001 and z2>z1+.00001,(self.key,x1,x2,y1,y2,z1,z2)
        return self.mesh([(x1,y1,z1),(x2,y1,z1),(x2,y2,z1),(x1,y2,z1),
                          (x1,y1,z2),(x2,y1,z2),(x2,y2,z2),(x1,y2,z2)],BOX,m)
    def slab(self,x1,x2,y1,y2,bottom,top,m):
        corners=[(x1,y1),(x2,y1),(x2,y2),(x1,y2)]
        return self.mesh([(x,y,h(x,y) if callable(h) else h) for h in (bottom,top) for x,y in corners],BOX,m)
    def center(self,x,y,z,w,d,h,m):
        return self.block(x-w*.5,x+w*.5,y-d*.5,y+d*.5,z,z+h,m)
    def chamfer(self,x1,x2,y1,y2,z1,z2,s,m):
        a=[(x1+s,y1),(x2-s,y1),(x2,y1+s),(x2,y2-s),
           (x2-s,y2),(x1+s,y2),(x1,y2-s),(x1,y1+s)]
        return self.extrude(a,z1,z2,m)
    def extrude(self,pts,a,b,mat,plane='xy'):
        n=len(pts)
        def xyz(x,y,k):return (x,y,k) if plane=='xy' else ((x,-k,y) if plane=='xz' else (k,x,y))
        if plane=='xz':a,b=-b,-a
        signed=sum(x*v-y*u for (x,y),(u,v) in zip(pts,[*pts[1:],pts[0]]))
        if signed<0:pts=list(reversed(pts))
        vs=[xyz(x,y,k) for k in [a,b] for x,y in pts]
        faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
        faces+=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        return self.mesh(vs,faces,mat)
    def rod(self,a,b,r,m,n=10,end_radius=None):
        a=Vector(a);b=Vector(b);axis=(b-a).normalized()
        assert (b-a).length>.00015,(a,b)
        s=axis.orthogonal().normalized();t=axis.cross(s).normalized()
        vs=[]
        for ctr,rr in [(a,r),(b,r if end_radius is None else end_radius)]:
            for i in range(n):
                theta=2*pi*i/n
                vs.append(tuple(ctr+rr*(s*cos(theta)+t*sin(theta))))
        ff=[tuple(range(n-1,-1,-1)),tuple(range(n,n*2))]
        ff.extend((j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n))
        self.mesh(vs,ff,m)
        if n>6 and not (self.role=='roof_tile' and n==8):self.smooth[-n:]=[True]*n
        return self
    def beam(self,a,b,w,h,m):
        a=Vector(a);b=Vector(b)
        axis=(b-a).normalized()
        side=Vector((0,0,1)).cross(axis)
        if side.length<1e-6:side=Vector((1,0,0))
        side.normalize(); up=axis.cross(side)
        vs=[tuple(p+side*(w/2*i)+up*(h/2*j)) for p in (a,b) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
        return self.mesh(vs,BOX,m)
    def finish(self,anchor=None):
        assert self.v and self.key not in self.d.index,self.key
        tagmap={k:i for i,k in enumerate(dict.fromkeys(self.tag))}
        # Origin at the actual part, independently editable, no parent transforms.
        pos=np.asarray(self.v,dtype='d');cen=(pos.min(0)+pos.max(0))*.5
        co,si=orient(self.ang)
        def rel(pos):
            x,y,z=pos
            return self.at[0]+co*x-si*y,self.at[1]+si*x+co*y,z
        name=f'{self.d.n}.{self.key}'
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata((pos-cen).tolist(),[],self.f)
        for tag in tagmap:mesh.materials.append(self.d.material(tag))
        mesh.polygons.foreach_set('material_index',np.array([tagmap[t] for t in self.tag],dtype='i'))
        if any(self.smooth):mesh.polygons.foreach_set('use_smooth',np.array(self.smooth,dtype=bool))
        mesh.update()
        o=bpy.data.objects.new(name,mesh)
        o.location=self.d.world(*rel(cen));o.rotation_euler[2]=self.ang+self.d.theta
        self.d.groups[self.zone].objects.link(o)
        for field in ['part_id','entity_id','geometry_revision']:o[field]=self.d.meta[field]
        o['role']=self.role;o['component_id']=self.key;o['evidence_state']=self.why
        o['source_ids_json']=json.dumps(self.source.split(),ensure_ascii=False)
        o['walk_role']=self.walk;o['library_scope']=self.zone
        if self.level:o['level']=self.level
        if self.room:
            o['room_id']=self.room;self.d.rooms[self.room]['fixture_ids'].append(self.key)
        if hasattr(self,'tests'):o['joint_vertex_groups']=json.dumps(self.tests)
        if hasattr(self,'tubes'):o['sweep_indices_json']=json.dumps(self.tubes)
        self.d.index[self.key]=o
        if anchor is not None:
            k=int(anchor)%len(pos);self.d.model['control_points'].append(dict(component_id=self.key,vertex_index=k,expected_xyz=self.d.world(*rel(pos[k]))))
        return o

class Site:
    def __init__(self,root,colors=None):
        self.root=Path(root);self.b=read(self.root/'骨架.json');self.meta=read(self.root/'campus_input.json')
        self.site=read(self.root/'R17原位设计.json')
        self.colours=colors or {}
        self.code=self.meta['part_id'][-6:];self.n=str(self.b['number'])
        self.a=np.array(self.site['basis']);self.c=np.array(self.site['center']);self.theta=atan2(*self.a[0,::-1])
        self.x,self.y=self.site['half'];self.t=self.b['thick'];self.z=self.b['levels'];self.rng=random.Random(int(self.n))
        self.rooms={};self.index={};self.mats={};self.portals=[];self.furniture={}
        self.model={k:self.meta[k] for k in ['part_id','entity_id','geometry_revision','coordinates']}
        self.model.update(display_name='东北区'+self.n+' · '+self.b['historic'],
             collection='Campus_Model',scene='V01_'+self.code,design_revision='R17.2-'+self.n+'-01',
             design_source='骨架.json',survey='R17原位设计.json',construction='围护墙厚、内装、门阶、地下室现况与房间布置为推定',
             levels=[dict(id=k,floor_z_m=z,state='inferred') for k,z in self.z.items()],rooms=[],
             paths=[],control_points=[],site_contacts=[dict(id=i,xyz=xyz) for i,xyz in self.site['contacts']])
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.preferences.filepaths.save_version=0
        sc=bpy.context.scene;sc.name=self.model['scene']
        sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1.
        self.sc=sc
        sc['part_id']=self.meta['part_id'];sc['georeference']='EPSG:32649 V01 origin / EGM2008 project display'
        sc['R17_ground_sha256']=self.site['source']
        self.root_collection=bpy.data.collections.new('Campus_Model');sc.collection.children.link(self.root_collection)
        self.groups={}
        for zone,name in [('out','R172_Out_'+self.code),('in','R172_In_'+self.code),('ref','R17_Surface_Review_'+self.code)]:
            c=bpy.data.collections.new(name);self.root_collection.children.link(c);self.groups[zone]=c
            c['part_id']=self.meta['part_id']
        self.ground()
    def piece(self,key,*args,**kwargs):return Piece(self,getattr(self,'scope','')+key,*args,**kwargs)
    def material(self,k):
        if k not in self.mats:
            m=bpy.data.materials.new('R172 '+self.n+' '+k)
            v=BASE[k][0];m.diffuse_color=(v,v,v,1);m.roughness=.83
            self.mats[k]=m
        return self.mats[k]
    def world(self,x,y,z):
        return [float(self.c[0]+self.a[0,0]*x+self.a[1,0]*y),float(self.c[1]+self.a[0,1]*x+self.a[1,1]*y),float(z)]
    def local(self,xyz):
        x,y,z=xyz;return [*((np.array([x,y])-self.c)@self.a.T),z]
    def ground(self):
        path=self.root/'R17场地窗口.npz'
        assert digest(path)==self.site['window_sha']
        with np.load(path) as f:
            world=f['tri'];self.gtri=world.copy()
            self.gtri[:,:,:2]=(world[:,:,:2]-self.c)@self.a.T;ids=f['ids']
        self.min_ground=self.gtri[:,:,:2].min(1);self.max_ground=self.gtri[:,:,:2].max(1)
        a=self.gtri[:,1]-self.gtri[:,0];b=self.gtri[:,2]-self.gtri[:,0]
        norm=np.cross(a,b);self.nor=norm[:,:2]/norm[:,2:]
        for i,name in [(0,'soil'),(1,'path')]:
            p=self.piece('surface.'+name,'site','ref','SITE',walk='support',why='documented')
            for t in self.gtri[ids[:,0]==i]:
                p.mesh(t,[(0,1,2)],name)
            if p.v:p.finish()
    def terrain(self,x,y):
        p=np.array([x,y]);sel=np.flatnonzero((self.min_ground<=p+1.e-6).all(1)&(self.max_ground>=p-1.e-6).all(1))
        vals=[]
        for i in sel:
            a=self.gtri[i,:,:2];b=a[[1,2,0]]-a;d=p-a
            if np.min(b[:,0]*d[:,1]-b[:,1]*d[:,0])>=-1.e-7:
                vals.append(self.gtri[i,0,2]-self.nor[i]@d[0])
        if not vals:raise ValueError(f'Ground opening {x,y}')
        return float(max(vals))
    def path(self,key,level,points,clear=.26):
        self.model['paths'].append(dict(id=key,level=level,points=[self.world(*v) for v in points],clearance_m=clear))
    def room(self,level,code,name,use,rect,door=None):
        rid=level+'.'+code
        assert rid not in self.rooms
        self.rooms[rid]=dict(id=rid,name=name,level=level,use=use,state='inferred',
                     local_bounds=rect,door=door,fixture_ids=[])
        return rid
    def fixture(self,rid,suffix,point=(0,0),angle=0,role='furniture'):
        return self.piece(rid+'.'+suffix,role,'in','USE DESIGN' if role!='equipment' else 'DESIGN',rid,rid.split('.')[0],at=point,ang=angle)
    def finish(self):
        self.model['rooms']=list(self.rooms.values())
        self.model['openings']=self.portals
        write(self.root/'model.json',self.model)
        sc=self.sc
        sc.render.engine='BLENDER_WORKBENCH'
        sc.world=bpy.data.worlds.new('White studio');sc.world.color=(.86,.86,.86)
        sh=sc.display.shading;sh.light='STUDIO';sh.color_type='MATERIAL';sh.show_cavity=True
        sh.cavity_type='BOTH';sh.show_object_outline=False;sh.show_specular_highlight=False
        sc.view_settings.view_transform='Standard'
        c=bpy.data.cameras.new('Review');cam=bpy.data.objects.new('Review',c);sc.collection.objects.link(cam)
        sc.camera=cam;c.lens=40
        focus=Vector(self.world(0,0,self.z['L1']+1.55));eye=Vector(self.world(26,-30,self.z['L1']+16))
        cam.location=eye;cam.rotation_euler=(focus-eye).to_track_quat('-Z','Y').to_euler()
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type!='VIEW_3D':continue
                view=area.spaces.active;reg=view.region_3d
                reg.view_distance=33;reg.view_location=focus;reg.view_rotation=cam.rotation_euler.to_quaternion()
                view.overlay.show_overlays=False
                view.shading.color_type='MATERIAL';view.shading.show_cavity=True
        bpy.context.view_layer.update()
        bpy.ops.wm.save_as_mainfile(filepath=str(self.root/'model.blend'),compress=True,copy=True,check_existing=False)
        # Save the same object data into two directly linkable PBR collections.
        sc.camera=None
        bpy.data.objects.remove(cam,do_unlink=True)
        for o in list(self.groups['ref'].objects):bpy.data.objects.remove(o,do_unlink=True)
        for k in ('out','in'):sc.collection.children.link(self.groups[k])
        bpy.data.collections.remove(self.groups['ref'])
        bpy.data.collections.remove(self.root_collection)
        for key,mat in self.mats.items():
            if mat.users>0:colorize(mat,key,self.colours)
        sc.name='R172_'+self.code;sc.render.engine='CYCLES';sc.view_settings.view_transform='AgX'
        bpy.context.view_layer.update()
        bpy.ops.wm.save_as_mainfile(filepath=str(self.root/'scene.blend'),compress=True,check_existing=False)
        print(self.code,'objects',len(self.index),'fixtures',sum(len(x['fixture_ids']) for x in self.rooms.values()),
             'paths',len(self.model['paths']),digest(self.root/'scene.blend'),flush=True)
