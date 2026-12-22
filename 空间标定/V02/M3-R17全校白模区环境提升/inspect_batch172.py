"""Independent primary inspection from the native saved collection and its direct link peer."""
from pathlib import Path
import bpy,sys,numpy as np,hashlib,json,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
sys.path.insert(0,str(HIGH/'共享'))
import check_model,check_link,update_review
from ground17 import pull
def named(paths):return {p.name[:6]:p for p in paths}
def frozen(q):
    checks=update_review.current_fingerprints(HIGH)
    assert len(checks)>=11
    write(VER/'只读冻结输入复验.json',checks)
def certify(objects):
    sigs={};verts=0;faces=0
    for o in objects:
        if o.type!='MESH':continue
        k=cid(o);assert o.get('component_id')and k not in sigs,(o.name,k)
        p=pull(o.data.vertices,'co','f',3)
        w=np.asarray(o.matrix_world);v=p@w[:3,:3].T+w[:3,3]
        assert np.isfinite(v).all()and np.max(abs(v[:,:2]))<1500 and v[:,2].min()>-20
        h=hashlib.sha256()
        for t in [o.get('part_id'),o.get('entity_id'),o.get('geometry_revision'),k]:
            assert t;h.update(str(t).encode())
        for a in [v.astype('f'),pull(o.data.loops,'vertex_index','i'),pull(o.data.polygons,'loop_start','i')]:
            h.update(a.tobytes())
        verts+=len(v);faces+=len(o.data.polygons)
        sigs[k]=h.hexdigest()
    assert sigs
    return sigs,verts,faces
def validate(folder):
    start=time.time();model=read(folder/'model.json');k=folder.name[:6]
    expected=digest(folder/'model.blend')
    r=check_model.validate(folder,False)
    assert r['passed'] and r['required_views_verified']
    assert not bpy.data.libraries
    inventory=list(bpy.data.collections['Campus_Model'].all_objects)
    excluded=[o for o in inventory if o.get('role')=='site' and cid(o)in {'surface.soil','surface.path'}]
    rejected=[cid(o)for o in excluded]
    assert not rejected or sorted(rejected)==['surface.path','surface.soil']
    pre,vertices,faces=certify([o for o in inventory if o not in excluded])
    native=folder/'scene.blend';stamp=digest(native)
    bpy.ops.wm.open_mainfile(filepath=str(native),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    assert not bpy.data.libraries
    col=[bpy.data.collections['R172_'+level+'_'+k]for level in ['Out','In']]
    placed,now,nfaces=certify([o for c in col for o in c.all_objects])
    missing=set(pre)-set(placed);extra=set(placed)-set(pre)
    changes=[j for j in pre if j in placed and pre[j]!=placed[j]]
    assert not missing and not extra and not changes,(k,len(missing),len(extra),len(changes),list(missing)[:2],changes[:2])
    assert (vertices,faces)==(now,nfaces)
    assert stamp==digest(native)and expected==digest(folder/'model.blend')
    image_dir=folder/'visual';seals={f.name:digest(f)for f in image_dir.iterdir()if f.suffix.lower()in ('.jpg','.png')}
    out=dict(executor='main_reopen_native_and_scene',white_sha=expected,in_map_sha=stamp,
       evidence_sha=digest(folder/'evidence.json'),manifest_sha=digest(folder/'model.json'),locked=True,
       surfaces=faces,positions=vertices,component_ids_matched=len(placed),vertex_and_face_identity=not changes,library_links=0,
       excluded_reference_ground_only=rejected,
       mesh_sha=hashlib.sha256(json.dumps(pre,sort_keys=True).encode()).hexdigest(),images=seals,work_s=round(time.time()-start,3))
    write(folder/'主审回读.json',r)
    r.update(out);write(folder/'主审几何比对.json',r)
    write(VER/'逐栋独立复核'/(k+'.json'),r)
    print('readback',k,r['control_point_count'],r['physical_room_fixtures'],r['required_views_verified'],len(pre),vertices,faces,flush=True)
if __name__=='__main__':
    batch,*which=sys.argv[sys.argv.index('--')+1:]
    roots={r['part_id'][-6:]:HIGH/r['directory']for r in read(LEDGER)['parts']if r.get('batch')==batch}
    if batch=='SC':roots={'SCX339':HIGH/'补录01/SCX339_一九一五原附小'}
    if 'frozen'in which:frozen(None)
    if 'links'in which:
        roots={k:p for k,p in roots.items()if (p/'主审回读.json').exists()}
        result=check_link.test(list(roots.values()))
        write(VER/('第'+batch+'批同坐标组合.json'),result)
        print('same-coordinate',len(roots),flush=True)
    else:
        for sel in which:
            if sel!='frozen':validate(roots[sel.zfill(6)])
