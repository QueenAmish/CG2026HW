"""Review positive and negative evidence directly on the unmodified library.
Scan primary masonry at eye height. Recessed sash pieces are deliberately separate.
"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reference import *
from verify import area_tree
import bpy
def read_part(n):
 h=root(n);s=Site(n);md=read(h/'model.json')
 bpy.ops.wm.open_mainfile(filepath=str(h/'scene.blend'),load_ui=False);bpy.context.view_layer.update()
 parts={v['component_id']:v for v in bpy.context.scene.objects}
 def part(k):return parts[md['scene']+'.'+k]
 z={l['id']:l['floor_z_m'] for l in md['levels']}
 scans=[];joints=[];faults=[]
 def scan(name,normal,d,x0,x1,height,want,merge=0):
  target=part(name);ray=area_tree([target])
  direction=(s.t if normal=='N'else-s.t if normal=='S'else s.e if normal=='E'else -s.e)
  axis=s.e if normal in 'NS' else s.t
  hits=[]
  for value in np.arange(x0+.001,x1,.002):
   p=s.o+axis*value+direction*(d+.433)
   hit,who,_=ray((*p,height),(*-direction,0),.841)
   if not hit:
    if hits and value-hits[-1][1]<merge+.003:hits[-1][1]=value+.001
    else:hits.append([value-.001,value+.001])
  spans=[dict(from_m=a,to_m=b,width_m=b-a,centre_m=(a+b)*.5)for a,b in hits if b-a>.054]
  scans.append(dict(component=target.name,normal=normal,plane_offset=d,height=height,
    span_limit=[x0,x1],increment=.002,merged_thin_bar_m=merge,masonry_voids=spans,expected=want))
  if len(spans)!=want:faults.append([name,len(spans),want])
 if n==100:
  scan('Site.Terrace.Airwell','N',7.049,1.143,9.126,15.006,2,.036)
  for k in ('L1','L2'):
   scan(k+'.Wall.East','E',9.527,-4.098,4.098,z[k]+1.561,1)
   scan(k+'.Wall.Front','N',5.201,1.515,5.378,z[k]+1.513,3)
  roof=area_tree([part('Roof.Penn.Roof')]);bed=area_tree([part('Roof.TrussBed')])
  for sign in (-1,1):
   name='Roof.Stack.'+str(sign);stack=area_tree([part(name)])
   x=sign*5.958
   uncovered=roof(s.w(x,0,32),(0,0,-1),10.)[0]
   base=stack(s.w(x,0,23.177),(0,0,1),6.)[0]
   head=bed(s.w(x,0,25),(0,0,-1),4.)[0]
   cap=stack(s.w(x,0,32),(0,0,-1),10.)[0]
   if uncovered or not base or not head or not cap or abs(base[2]-head[2])>.001:faults.append(name)
   joints.append(dict(element=name,ridge_intrusion=uncovered,foot=base,support=head,crown=cap))
  for j,x in enumerate([-3.349,3.349]):
   name='Roof.Dormer.'+str(j);box=area_tree([part(name)])
   vacant=roof(s.w(x,3.26,32),(0,0,-1),9.)[0]
   ledge=box(s.w(x,3.26,32),(0,0,-1),9.)[0]
   if vacant or not ledge:faults.append(name)
   joints.append(dict(element=name,original_slope_in_void=vacant,shed_cover=ledge))
 elif n==87:
  for k in ('L1','L2'):
   scan(k+'.Wall.EastPair','S',6.65,1.46,7.15,z[k]+1.808,2)
   scan(k+'.Wall.SideGallery','W',7.435,-6.56,-1.199,z[k]+1.927,2)
   scan(k+'.Wall.FrontGallery','S',6.675,-7.55,1.46,z[k]+1.927,4)
   panel=part(k+'.Window.FrontGallery.02')
   slots=[m.name.rsplit(' · ',1)[-1]for m in panel.data.materials]
   if 'glass'in slots or 'tint'in slots:faults.append(panel.name)
   joints.append(dict(element=panel.name,material_slots=slots,unfilled_central_screen=True))
  roof=area_tree([part('Roof.Hipped.Tiles')])
  for x in (-4.113,4.199):
   cap=roof(s.w(x,.145,33),(0,0,-1),5.)[0]
   joints.append(dict(element='Roof.Hipped.Tiles',at_x=x,upper_cap=cap))
   if cap is None or cap[2]<30:faults.append(['lantern',x])
  lamp=part('L1.A.Pendant');ceiling=area_tree([part('Roof.Low.Return')])
  contact=max((lamp.matrix_world@v.co for v in lamp.data.vertices),key=lambda p:p.z)
  support=ceiling((contact.x,contact.y,contact.z-.061),(0,0,1),.073)[0]
  if support is None or abs(contact.z-support[2])>.001:faults.append('annex')
  joints.append(dict(element=lamp.name,highest_point=list(contact),soffit=support))
 else:
  for k in ('L1','L2','L3','L4'):
   scan(k+'.Masonry.N','N',4.5305,-6.72,6.72,z[k]+1.682,7)
   scan(k+'.Masonry.S','S',4.5925,-6.72,6.72,z[k]+1.682,4)
   for ns,direction in [('N',1),('S',-1)]:
    for side in ['W','E']:
     body=part(k+'.Masonry.'+ns);wing=part(k+'.Masonry.'+side+('.North'if direction>0 else'.South'))
     def plane(ob):return max(direction*np.dot(np.array((ob.matrix_world@v.co)[:2])-s.o,s.t)for v in ob.data.vertices)
     diff=plane(body)-plane(wing)
     if abs(diff-(1.434 if direction>0 else 1.496))>.001:faults.append([k,ns,side,diff])
     joints.append(dict(main=body.name,wing=wing.name,shoulder_m=diff))
 save(h/'正立面与屋面实测.json',dict(scene_sha256=sha(h/'scene.blend'),primary_masonry=scans,nodes=joints,
  description='法线沿楼体局部轴。洞口从主砌体回读，玻璃与框扇在另件。329 栏廊底窗把厚度不超过 36 mm 的细格栅作为同一窗洞内部。',passed=not faults,issues=faults))
 print(n,len(scans),len(joints),faults,flush=True)
if __name__=='__main__':
 assert not bpy.context.preferences.filepaths.use_scripts_auto_execute
 for n in [87,100,112]:read_part(n)
