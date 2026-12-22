"""Verify the serialized assembly. Test the nodes and UV sets and compare every mesh to the frozen source."""
from pathlib import Path
import sys,bpy,hashlib,json,numpy as np,collections,gc
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context198 import *
from inspect198 import geom
from origin196 import camlog
from pointing198 import profile
from collar198 import label,compare
from base19 import note
def verify(s):
 sig=sha(M8);assert s['source197']==s197==sha(target197)
 check=camlog(s)
 assert not check['old_labels'] and check['unique']==108
 cams={a[0]:a for a in check['catalog']};prior=load197('最终相机核验')
 for k,_,p,m,lens,*_ in prior['catalog']:
    assert np.max(np.abs(np.array(cams[k][3])-np.array(m)))<1e-6 and abs(cams[k][4]-lens)<.00001
 assert not bpy.data.libraries
 issues=[i.name for i in bpy.data.images if i.source=='FILE'and not i.packed_file]
 assert not issues,issues
 check['sha']=sig;record('初读相机',check)
 arm=read8('材质分组');changes=[];coord=read8('局部坐标')['results']
 imgs={};points=0;short=[]
 for name,t,ct in arm['entries']:
    mat=bpy.data.materials[name];g=mat.node_tree
    inserts=[n for n in g.nodes if n.type=='GROUP'and n.node_tree and n.node_tree.name=='R198 · '+t]
    assert len(inserts)==ct,(name,ct)
    for n in inserts:
        assert all(n.outputs[j].is_linked and n.outputs[j].links[0].to_node.type=='BSDF_PRINCIPLED' for j in range(3))
        for a in n.node_tree.nodes:
            if a.type!='TEX_IMAGE':continue
            img=a.image;assert img and img.packed_file and a.inputs[0].is_linked
            if img.name not in imgs:
                p='sRGB'if 'Diffuse'in img.name else 'Non-Color';assert img.colorspace_settings.name==p
                imgs[img.name]=dict(space=p,size=list(img.size),sha=hashlib.sha256(img.packed_file.data).hexdigest())
        changes.append([name,t])
 for name,mode,count in coord:
    mesh=s.objects[name].data
    assert mesh.uv_layers.get('R198_detail')and not mesh.is_missing
    uv=np.empty(len(mesh.loops)*2,'f');mesh.uv_layers['R198_detail'].data.foreach_get('uv',uv);assert np.isfinite(uv).all()
    if mode=='brick':
        a=mesh.attributes['R198_unit'];data=np.empty(len(mesh.loops)*4,'f');a.data.foreach_get('color',data)
        n=int(np.count_nonzero(data[3::4]>.99));assert n==count*4
        points+=count
 assert points==read8('局部坐标')['counts']['faces']
 backup=np.load(T8/'deltas.npz');old={k:backup[k]for k in backup.files}
 assert len(old)==25
 expected=read8('基线与几何')['geometry']
 actual=geom(s,old)
 record('几何指纹回验',dict(sha=sig,restored_for_digest=sorted(old),expected=expected,actual=actual))
 assert expected==actual,(expected,actual)
 rep=read8('501灰缝实面');moved=0
 for rec in rep:
    o=s.objects[rec['object']];p,i,d,sign,z=profile(o);delta=p-old[o.name]
    mask=np.linalg.norm(delta,axis=1)>.000001;assert mask.sum()==rec['vertices']
    assert np.all(np.abs(delta[mask,d]*sign+.00946)<2e-6)and np.all(np.delete(delta,d,axis=1)==0.)
    before=(old[o.name][i,d]*sign)-rec['base'];after=z-rec['base']
    assert np.max(after)<.006 and np.min(after[before>.009])>.0029
    moved+=int(mask.sum())
 m=s.objects[label].data;v=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',v.ravel())
 st=np.empty(len(m.polygons),'i');m.polygons.foreach_get('loop_start',st);ix=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',ix)
 pr=compare(old[label],v,ix,st)
 assert pr['reversed']==0 and pr['jump']<.013
 record('榕树独立剖面',pr)
 results=dict(sha=sig,base=s197,cameras=len(cams),old_poses_same=True,verified_layers=len(changes),groups=arm['families'],packed=sum(bool(i.packed_file)for i in bpy.data.images),
 images=imgs,mapped_meshes=len(coord),mapped_faces=points,trunk_points=pr['affected'],repointed=moved,other_meshes_unchanged=actual['mesh_instances']-len(old),polygon_count=actual['faces'])
 record('材质与网格重开',results);note('checked',sig,len(changes),len(imgs),points,moved,pr['jump'])
if __name__=='__main__':verify(openfile(M8))
