import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from axis24 import *
from verify23 import bvh
def replace():
 p=active24(RD);s=op(p);s.view_layers[0].update()
 by={str(cid(o)):o for o in s.objects}
 k='R182/FLAGS/paths/0382'
 ob=by[k];m=ob.data
 print('palette',len(m.materials),[mat.name[:21]for mat in m.materials],flush=True)
 assert len(m.materials)==9
 d=np.load(WD24/'junction.npz');v=d['v'];f=d['f'];lab=d['mat'];unit=d['unit']
 data=read(CHECK24/'松园路交口.json')
 m.clear_geometry()
 m.vertices.add(len(v));m.vertices.foreach_set('co',v.astype('f').ravel());m.loops.add(f.size)
 m.loops.foreach_set('vertex_index',f.ravel());m.polygons.add(len(f));m.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i'))
 m.polygons.foreach_set('material_index',lab)
 attr=m.attributes.get('r182_flag_id')or m.attributes.new('r182_flag_id','INT','FACE')
 attr.data.foreach_set('value',unit)
 m.update(calc_edges=True);m.polygons.foreach_set('use_smooth',np.zeros(len(f),dtype='?'));m.update();assert not m.validate()
 ob['r186_site_joint']='松园路与支径 · 按承托面同向割接';ob['top_count']=data['tops']
 s.view_layers[0].update()
 p=active24(RD)
 bpy.context.preferences.filepaths.save_version=0
 assert 'FINISHED'in bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True,relative_remap=False)
 s=op(p);s.view_layers[0].update()
 ob=next(o for o in s.objects if cid(o)==k);v2=xyz(ob);mx=np.abs(v2-v).max();assert mx<.0001
 b=bvh(ob,bpy.context.evaluated_depsgraph_get())
 samples=v[f[:data['tops']]].mean(1)
 subset=samples[np.linalg.norm(samples[:,:2]-data['location'],axis=1)<5.6]
 dif=[]
 for x,y,z in subset:
    h=b.ray_cast((x,y,z+.08),(0,0,-1),.121)[0]
    dif.append(float(abs(h.z-z)) if h else 9.)
 print('measured',len(subset),max(dif),np.percentile(dif,[50,90,99]),sum(v>.001 for v in dif),flush=True)
 write(CHECK24/'交口回读.json',dict(samples=len(dif),zmax=max(dif),point_max=float(mx),over_1mm=sum(q>.001 for q in dif)))
replace()
