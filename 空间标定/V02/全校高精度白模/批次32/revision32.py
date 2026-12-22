"""Shared survey-coordinate tools and single construction elements, batch 32."""
from pathlib import Path
import json,sys,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from detail31 import *
class Rev(Part):
 def __init__(self,d,n):
    seed=d/'原位输入'
    bpy.ops.wm.open_mainfile(filepath=str(seed/'model.blend'),load_ui=False,use_scripts=False)
    self.s=bpy.context.scene;self.s.name='R19.6 · '+n;self.path=d;self.r=read(d/'campus_input.json');self.code=self.r['part_id'][-3:]
    self.C=bpy.data.collections['Campus_Model']
    self.prior={o['component_id']:o for o in self.C.all_objects if o.type=='MESH'}
    self.prefix='R194/'+self.code+'/'
    self.removed=[];self.ids={}
    p=np.array(self.r['frozen_plan']['coordinates'][0][:-1]);self.o=p.mean(0)
    e=p[1]-p[0];e/=np.linalg.norm(e);self.m=np.array([e,[-e[1],e[0]]])
    self.mat={};self.meta=read(seed/'model.json')
    self.meta.update(scene=self.s.name,display_geometry_revision='R19.6-'+self.code,display_name=n)
    self.F=np.load(d/'地表.npz')
    t=self.F['tri'].copy();t[:,:,:2]=(t[:,:,:2]-self.o)@self.m.T
    self.org=t[:,0];self.a=t[:,1]-t[:,0];self.b=t[:,2]-t[:,0];self.det=self.a[:,0]*self.b[:,1]-self.a[:,1]*self.b[:,0]
 def remove(self,*names):
    for name in names:
        k=self.prefix+name;ob=self.prior[k];self.removed.append(k)
        bpy.data.objects.remove(ob,do_unlink=True)
    self.meta['control_points']=[a for a in self.meta['control_points']if a['component_id']not in self.removed]
 def start(self,name,role='wall',walk='obstacle',room='',basis='R196-BASIS'):
    super().start(name,role,walk,room,basis)
 def end(self,bev=0):
    old=super().end(bev);ob=self.ids.pop(old);k=old.replace('R194/','R196/')
    ob['component_id']=k;ob['display_revision']='R19.6';ob['evidence_state']='photo_estimated' if self.basis.startswith('CC-')else 'inferred';ob.name=k;self.ids[k]=ob
    for a in self.meta['control_points']:
        if a['component_id']==old:a['component_id']=k
    return k
 def save(self):
    self.meta.update(deleted_for_revision=self.removed,added_for_revision=list(self.ids))
    super().save()
 def band(self,x,y,z,w,d,h,angle,mt):
    self.box(x,y,z,w,d,h,mt,angle)
 def tube(self,path,r,mat,n=10):
    # parallel-transported local cross sections on the bend, shared by adjacent spans
    pts=[Vector(p)for p in path];v=[];f=[];u=None
    for i,p in enumerate(pts):
        d=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
        u=d.orthogonal().normalized()if u is None else (u-u.dot(d)*d).normalized()
        b=d.cross(u)
        v.extend([tuple(p+r*(u*cos(t*2*pi/n)+b*sin(t*2*pi/n)))for t in range(n)])
        if i>0:
            for j in range(n):
                a=(i-1)*n+j;c=(i-1)*n+(j+1)%n;f.append([a,c,c+n,a+n])
    f.append(list(range(n))[::-1]);f.append(list(range(len(v)-n,len(v))))
    self.poly(v,f,mat)
 def script(self,name,body,x,y,z,H,ink='bronze',thick=.004):
    from mathutils import Vector
    curve=bpy.data.curves.new('牌字','FONT');curve.body=body;curve.align_x='CENTER';curve.align_y='CENTER';curve.size=1;curve.resolution_u=4;curve.extrude=.008
    face=Path('C:/Windows/Fonts/simkai.ttf')
    if not face.is_file():face=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    fs=bpy.data.fonts.load(str(face));curve.font=fs
    ob=bpy.data.objects.new('题字网格化',curve);self.C.objects.link(ob)
    m=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob,do_unlink=True);bpy.data.curves.remove(curve);bpy.data.fonts.remove(fs)
    pt=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',pt.ravel())
    pt-=(pt.max(0)+pt.min(0))/2;sc=H/np.ptp(pt[:,1])
    self.start(name,'sign','',basis='CC-'+str(int(self.code))+'-1')
    self.poly([(x-a*sc,y+(b/.016+.5)*thick,z+v*sc)for a,v,b in pt],[tuple(f.vertices)for f in m.polygons],ink)
    bpy.data.meshes.remove(m);self.end()
 def blade(self,base,ang,r,w,h,z,mat):
    X,Y=base
    self.box(X+r*cos(ang),Y+r*sin(ang),z,w,.054,h,mat,ang)
 def condenser(self,x,y,z):
    self.box(x,y+.269,z,.736,.352,.541,'equipment')
    for u in [-.27,.27]:
        self.box(x+u,y+.205,z-.299,.053,.46,.059,'metal')
        self.box(x+u,y+.016,z-.182,.054,.063,.586,'metal')
        self.rod((x+u,y+.01,z-.441),(x+u,y+.342,z-.298),.019,'metal')
    for v in np.linspace(z-.195,z+.2,14):self.box(x-.064,y+.452,v,.526,.019,.013,'stone')
    self.box(x+.288,y+.448,z+.12,.092,.018,.149,'paper')
    self.tube([(x+.302,y+.304,z),(x+.486,y+.293,z-.066),(x+.533,y+.263,z-.16),(x+.527,y+.154,z-.273),(x+.491,y-.041,z-.3)],.025,'stone')
 def axis_porch(self,x,y,z,width,mt):
    self.box(x,y,z,width,.157,.096,mt)
