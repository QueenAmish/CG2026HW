"""R17.1 grade transfer for six site groups. The compiled source is the as-installed R17 site.
Preserve exact upstream materials and domain-specific face attributes for all unrelated patches.
"""
from pathlib import Path
import sys,bpy,numpy as np,hashlib
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from north_io17 import get_xyz
from ground17 import pull
from north_join17 import cast_for,at,highest
DST=PRE/'校门阶'
GEO=DST/'调坡片.npz'
NOTE=DST/'门前弧坡与平接.json'
TAG='r171_step_grade'
def stable(s,key):
    obs=[o for o in s.objects if o.type=='MESH' and cid(o)==key and not o.hide_render]
    assert len(obs)==1,(key,len(obs))
    return obs[0]
def attrs(m):
    return {a.name:pull(a.data,'value','i')for a in m.attributes if a.domain=='FACE'and a.data_type=='INT'and a.name!='material_index'}
def apply(s):
    if TAG in s:
        assert s[TAG]==digest(GEO)
        return {'passed':True,'already':True}
    master=read(NOTE);assert master['file']==digest(GEO)
    nf=np.load(GEO)
    receipt={}
    for token,r in master['tiles'].items():
        o=stable(s,r['source'])
        m=o.data;id=nf[token+'_indices'];f=pull(m.loops,'vertex_index','i').reshape(-1,3)
        vertices=pull(m.vertices,'co','f',3)
        world=get_xyz(o)
        slots=pull(m.polygons,'material_index','i')
        orig=nf[token+'_replaced'];q=world[f[id]]
        assert np.allclose(q,orig,rtol=0,atol=.0000001),(token,o.name,'not raw tile',abs(q-orig).max())
        assert np.array_equal(slots[id],nf[token+'_source_slot']),(token,'material order')
        keep=np.ones(len(f),bool);keep[id]=False
        addition=nf[token+'_new']
        M=np.asarray(o.matrix_world.inverted(),dtype=float)
        local=(addition.reshape(-1,3)@M[:3,:3].T+M[:3,3]).astype('f')
        # Only weld revised faces. The rest of the source topology and all old XYZs stay exact.
        unique,idx=np.unique(local,axis=0,return_inverse=True)
        order=idx.reshape(-1,3)
        tris=unique[order].astype(float)
        cross=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
        valid=abs(cross[:,2])>1.e-10
        rev=cross[:,2]<0;order[rev]=order[rev][:,[0,2,1]]
        newverts=np.vstack((vertices,unique)).astype('f')
        newfaces=np.vstack((f[keep],order[valid]+len(vertices))).astype('i')
        slot=np.r_[slots[keep],nf[token+'_slot'][valid]].astype('i')
        # Retrieve source indices by a barycentric query on just the retired faces for custom labels.
        from mathutils.bvhtree import BVHTree
        oldtree=BVHTree.FromPolygons(orig.reshape(-1,3).tolist(),np.arange(len(id)*3).reshape(-1,3).tolist(),all_triangles=True)
        original_attrs=attrs(m)
        replacements=[]
        if original_attrs:
            for x,y,h in addition[valid].mean(1):
                pos,n,ix,d=oldtree.ray_cast((x,y,80.),(0.,0.,-1.),90.)
                if ix is None:ix=oldtree.find_nearest((x,y,h))[2]
                replacements.append(id[ix])
        new=bpy.data.meshes.new(m.name+' · 局部步带接合')
        new.vertices.add(len(newverts));new.vertices.foreach_set('co',newverts.ravel())
        new.loops.add(newfaces.size);new.loops.foreach_set('vertex_index',newfaces.ravel())
        new.polygons.add(len(newfaces));new.polygons.foreach_set('loop_start',np.arange(len(newfaces),dtype='i')*3)
        for a in m.materials:new.materials.append(a)
        new.polygons.foreach_set('material_index',slot)
        soft=not r['source'].endswith('/1')
        shading=np.r_[pull(m.polygons,'use_smooth',bool)[keep],np.full(valid.sum(),soft,dtype=bool)]
        new.polygons.foreach_set('use_smooth',shading)
        for name,values in original_attrs.items():
            data=new.attributes.new(name,'INT','FACE')
            data.data.foreach_set('value',np.r_[values[keep],values[replacements]].astype('i'))
        new.update(calc_edges=True)
        # Area-weighted normals in the correction, original loop normals in all retained polygons.
        normal=pull(m.corner_normals,'vector','f',3).reshape(-1,3,3)[keep]
        sr=newverts[len(vertices):][order[valid]].astype(float)
        face=np.cross(sr[:,1]-sr[:,0],sr[:,2]-sr[:,0])
        vertex=np.zeros((len(unique),3),float)
        for j in range(3):np.add.at(vertex,order[valid,j],face)
        vertex[vertex[:,2]<1.e-10]=[0.,0.,1.]
        vertex/=np.linalg.norm(vertex,axis=1)[:,None]
        add=vertex[order[valid]] if soft else np.repeat((face/np.linalg.norm(face,axis=1)[:,None])[:,None,:],3,axis=1)
        mapping=[(q.link,q.material)for q in o.material_slots]
        new.normals_split_custom_set(np.concatenate([normal,add]).reshape(-1,3).tolist())
        new.update()
        o.data=new
        for q,(typ,material)in zip(o.material_slots,mapping):
            if q.link!=typ:q.link=typ
            if q.material!=material:q.material=material
        assert all(q.material==a[1]for a,q in zip(mapping,o.material_slots))
        o[TAG]=master['file'];o['r171_repaired_entry_count']=len(r['interventions'])
        current=get_xyz(o);crop=world[f[keep]];corrected=current[newfaces[:len(crop)]]
        assert np.array_equal(crop,corrected)
        x=current[newfaces[len(crop):]]
        compare=addition.copy();compare[rev]=compare[rev][:,[0,2,1]]
        affected=np.max(abs(x-compare[valid])) if len(x)else 0.
        assert affected<.00008
        receipt[token]=dict(owner=cid(o),source_faces=len(f),preserved=int(keep.sum()),changed=len(id),replaced=len(x),max_error_m=affected,
          recalculated_field=bool(original_attrs),removed_zero_slivers=int(sum(~valid)))
    s[TAG]=master['file'];s.view_layers[0].update()
    return dict(passed=True,receipt=receipt)
def review(s):
    spec=read(NOTE)
    assert s[TAG]==digest(GEO)==spec['file']
    owners={q['source']:stable(s,q['source'])for q in spec['tiles'].values()}
    area={k:cast_for(o)for k,o in owners.items()}
    summary={};bad=[]
    for it in spec['checks']:
        b=it['part'];k=it['idx'];c,n,t,w,d,h=it['frame'];c,n,t=map(np.array,(c,n,t))
        labels=[k for k,v in spec['tiles'].items()if any(a['b']==b and a['i']==it['idx']for a in v['interventions'])]
        xfer=[area[spec['tiles'][kk]['source']]for kk in labels]
        # Full contact check, including shoulders and bridge across tile boundaries.
        pos=np.linspace(-d+.015,-.01,11)
        pts=[c+n*a+t*u for u in np.linspace(-w+.02,w-.02,101)for a in pos]
        actual=np.array([max((hit for layer in xfer if (hit:=at(layer,z,29.)) is not None),default=-100.)for z in pts])
        gaps=h-actual;valid=actual>-30
        over=valid&(gaps<-.002)
        row=dict(examined=len(actual),ok=int(sum(valid)),covered=int(sum(over)),no_hit=int(sum(~valid)),
            original_covered=it['before_covered'],visibility_range_m=[min(gaps[valid]),max(gaps[valid])])
        key=b+'/'+str(k)
        if over.any()or not valid.all():bad.append(key)
        summary[key]=row
    return dict(passed=not bad,source=s[TAG],sites=summary,bad=bad)
def unit():
    s0=read(NOTE);names=read(DST/'地域与母件.json')['objects']
    selected=[names[z['source']]['name']for z in s0['tiles'].values()]
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    with bpy.data.libraries.load(str(SITE17),link=False)as(a,d):d.objects=selected
    for o in d.objects:s.collection.objects.link(o)
    s.view_layers[0].update();receipt=apply(s);assert apply(s)['already']
    bpy.context.preferences.filepaths.save_version=0
    f=TEMP/'梯口校核.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(f),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    proof=review(bpy.context.scene)
    write(VER/'六组楼外地面接合.json',dict(file=digest(f),proposal=receipt,audit=proof))
    print('entry',proof['passed'],proof['bad'],flush=True)
    assert proof['passed']
if __name__=='__main__':unit()
