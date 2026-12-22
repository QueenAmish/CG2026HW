import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base23 import *
from mathutils import Vector
def readscene(p,tag):
 s=op(p);s.view_layers[0].update();dg=bpy.context.evaluated_depsgraph_get()
 print('open',len(s.objects),len(bpy.data.libraries),flush=True)
 data=[];mats={};keys=[];grass=[]
 for ob in s.objects:
    if ob.hide_render or ob.type!='MESH':continue
    k=str(cid(ob));box=np.array([ob.matrix_world@Vector(c)for c in ob.bound_box])
    if ob.get('r17_garden_role') or ob.get('role')=='landscape_clump' or k.startswith(('R182/PLANT/','R172/PLANT/')):
        if ob.get('r17_garden_role') in ('ground_point_instances','tree_point_instances')or k.startswith(('R182/PLANT/','R172/PLANT/')):
            v=xyz(ob);good=(v[:,0]>505)&(v[:,0]<763)&(v[:,1]>5)&(v[:,1]<395)
            if good.any():
                keys.append((k,ob.name,len(v),list(ob.keys())[:5]))
                grass.extend([list(p)+[len(keys)-1]for p in v[good]])
        continue
    lo=box.min(0);hi=box.max(0)
    if not any((lo<mx).all()and(hi>mn).all()for mn,mx in [((-10,-178,10),(78,-20,41)),((527,15,5),(751,389,45))]):continue
    if k.startswith(('R183/','R171/TURF/')):continue
    e=ob.evaluated_get(dg);g=e.data
    if g is None or not len(g.polygons):continue
    v=xyz(e);g.calc_loop_triangles();f=np.empty((len(g.loop_triangles),3),'i');g.loop_triangles.foreach_get('vertices',f.ravel())
    m=np.empty(len(f),'i');g.loop_triangles.foreach_get('material_index',m)
    links=[]
    for sl in e.material_slots:
        mat=sl.material;links.append(mat.name if mat else '-')
        if not mat or mat.name in mats:continue
        tr=mat.node_tree
        mats[mat.name]=dict(color=colorstr(mat.diffuse_color),source=mat.library.filepath if mat.library else '',attrs=list(mat.keys()),groups=[n.node_tree.name for n in tr.nodes if n.type=='GROUP' and n.node_tree]if tr else [])
    row=dict(key=k,name=ob.name,lib=ob.library.filepath if ob.library else 'local',slots=links,bounds=[lo,hi],tri=len(f))
    # Keep the actual upward envelope and original triangle IDs in the review windows.
    if k.startswith(('CAMPUS/TERRAIN','CAMPUS/PAVE','CAMPUS/R06','R18/NETWORK','R182/FLAGS','R184/EDGE','R17/DISPLAY/R17_Out_')) or len(f)>240:
        t=v[f];q=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);z=t[:,:,2].min(1)
        ab=t[:,:,:2].max(1);cd=t[:,:,:2].min(1)
        ok=(((cd[:,0]<76)&(ab[:,0]>-8)&(cd[:,1]<-21)&(ab[:,1]>-179)&(z<21))|((cd[:,0]<736)&(ab[:,0]>539)&(cd[:,1]<393)&(ab[:,1]>19)&(z<19.6)))&(np.abs(q[:,2])>.000001)
        if ok.any():
            row['file']=f'{tag}-{len(data)}.npz'
            np.savez_compressed(WORK/row['file'],t=t[ok].astype('f'),m=m[ok],ix=np.flatnonzero(ok))
    data.append(row)
 write(WORK/(tag+'.json.gz'),dict(surfaces=data,mats=mats,keys=keys))
 np.save(WORK/(tag+'-points.npy'),np.array(grass));print('surface',len(data),len(mats),len(keys),len(grass),flush=True)
if __name__=='__main__':
 for tag in sys.argv[sys.argv.index('--')+1:]:readscene(SOURCE if tag=='old'else MAIN,tag)
