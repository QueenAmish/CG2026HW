"""Build the new, fully editable library, then its exact joined display cache. Never edit the parent."""
from pathlib import Path
import numpy as np
import sys,bpy,hashlib,time,gc,traceback
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from ground17 import pull
from north_io17 import get_xyz
from libraries17 import sig
from north_join17 import triangles
import packs17
FINISH=ROOT/'建筑/饰面复查'
sys.path[:0]=[str(FINISH),str(FINISH/'门前接缝'),str(FINISH/'实景观感')]
import finish_review17 as glass
import entrance_overlap17 as overlap
import appearance17 as weather
sys.path.insert(0,str(ROOT/'建筑/岭南堂环境接回'))
import sign_lingnan171 as sign
sys.path.insert(0,str(ROOT/'建筑/一教实景核准'))
import porch161_171 as east161,teaching348
sys.path.insert(0,str(ROOT/'建筑/活动中心湖侧'))
import xiong301
sys.path.insert(0,str(ROOT/'建筑/一教实景核准/西廊补图复核'))
import west_photo348
sys.path.insert(0,str(ROOT/'建筑/一教西门近看复核'))
import west_near348
sys.path.insert(0,str(ROOT/'道路/一教西门收口'))
import l02_finish
sys.path.insert(0,str(ROOT/'建筑/康乐园餐厅实景核准'))
import dining609
sys.path.insert(0,str(ROOT/'建筑/161南侧接近'))
import south161
sys.path.insert(0,str(ROOT/'建筑/学一饭堂照明接地'))
import light496
sys.path.insert(0,str(ROOT/'道路/同舟轩复核运动面'))
import editable371
sys.path.insert(0,str(ROOT/'建筑/408会议厅吊装复核'))
import hall408_mounts as hall408
sys.path.insert(0,str(ROOT/'道路/黑石屋西阶净面'))
import westfinish091
sys.path.insert(0,str(ROOT/'道路/科技园地下坡口侧壁'))
import garage_marks113
AUDIT=OBJECTS/'回读'
PAGED=VER/'实网格分库'
PREVIOUS=ROOT/'建筑/材质库'
EDIT=PRE/'校门阶'
OTHER_SRC=ROOT/'道路/西门下沉空间/000102西门净空派生材质库.blend'
for p in [PAGED,AUDIT]:p.mkdir(exist_ok=True,parents=True)
def configure():
    packs17.CACHE=LIBS;packs17.REPORT=PAGED;packs17.LOOKUP=SHAPES;packs17.LIB=OBJECTS;packs17.WORK=TEMP
def allcodes():return sorted(x['part_id'][-6:]for x in read(INDEX)['detailed'])
def needs(b):
    if b in ('000284','000091','000113'):return True
    return b in set(glass.GLAZING)|set(glass.RULES)|set(glass.DOCUMENTED_MASONRY)|set(weather.PROJECTS)|{'000038','000102','000135','000220','000273','000290','000283','000291','000295','000218','000272','000274'}
def groups(b):
    return [bpy.data.collections[w+b]for w in ['Exterior_','Interior_']]
def original(b):
    fp=PREVIOUS/(b+'.blend')
    assert digest(fp)==read(PREVIOUS/'回读'/(b+'.json'))['library_sha256']
    if b=='000102':
        assert digest(OTHER_SRC)=='dd0079ed594292b560819ae3eeb671ab0cc9f91998cfe2cc8b81bfae918c81c1'
        return OTHER_SRC
    return fp
def geo_state(b):
    data={}
    for g in groups(b):
        for o in g.all_objects:
            if o.type!='MESH':continue
            k=g.name+'/'+cid(o)
            if k in data:raise ValueError(('non-unique registered component',k))
            data[k]=sig(o)
    return data
def physical_state(b):
    binding=[]
    for g in groups(b):
        for ob in g.all_objects:
            if ob.type!='MESH':continue
            names=[slot.material.name if slot.material else ''for slot in ob.material_slots]
            binding.append([g.name,cid(ob),ob.hide_render,ob.hide_viewport,names,hashlib.sha256(pull(ob.data.polygons,'material_index','i').tobytes()).hexdigest()])
    return hashlib.sha256(json.dumps(sorted(binding),ensure_ascii=False).encode()).hexdigest()
def ground_plates(b):
    spec=read(EDIT/'原独立铺装随坡.json');path=EDIT/'原独立铺装随坡.npz'
    assert digest(path)==spec['assets'] and digest(EDIT/'调坡片.npz')==spec['source']
    data=np.load(path);changed=[]
    for token,q in spec['objects'].items():
        if b!=q['code']:continue
        o=next(x for x in groups(b)[0].all_objects if cid(x)==q['component_id'])
        me=o.data;me.calc_loop_triangles()
        f=pull(me.loop_triangles,'vertices','i',3)
        raw=get_xyz(o)[f]
        ini=data[token+'src']
        assert raw.shape==ini.shape and np.max(abs(raw-ini))<.0002,(b,token,'raw geometry guard')
        mat=pull(me.loop_triangles,'material_index','i')
        pts=data[token+'v'];idx=data[token+'f'];anc=data[token+'m']
        mats=[x.material for x in o.material_slots]
        mapping=[(x.material,x.link)for x in o.material_slots]
        assert all(mats)
        M=np.asarray(o.matrix_world.inverted(),dtype=float)
        local=pts@M[:3,:3].T+M[:3,3]
        new=triangles(me.name+' · R17.1贴合',local,idx,list(me.materials),mat[anc],False)
        if len(me.uv_layers):
            # Interpolate UV, including individual seams, in the plane of each source face.
            loops=pull(me.loop_triangles,'loops','i',3)
            pa=ini[anc];p=pts[idx]
            r1=pa[:,1]-pa[:,0];r2=pa[:,2]-pa[:,0]
            tt=np.cross(r1,r2);axes=np.argsort(abs(tt),axis=1)[:,:2]
            val=p-pa[:,:1]
            val[:,:,2]=0.
            det=r1[:,0]*r2[:,1]-r1[:,1]*r2[:,0]
            active=abs(det)>1.e-10
            u=np.zeros((len(pa),3));v=np.zeros_like(u)
            u[active]=((val[:,:,0]*r2[:,None,1]-val[:,:,1]*r2[:,None,0])[active]/det[active,None])
            v[active]=((r1[:,None,0]*val[:,:,1]-r1[:,None,1]*val[:,:,0])[active]/det[active,None])
            for layer in me.uv_layers:
                source=pull(layer.uv,'vector','f',2)[loops[anc]]
                uv=source[:,:1]+u[:,:,None]*(source[:,1:2]-source[:,:1])+v[:,:,None]*(source[:,2:3]-source[:,:1])
                uv[~active]=source[~active]
                new.uv_layers.new(name=layer.name,do_init=False).uv.foreach_set('vector',uv.astype('f').ravel())
        o.data=new
        for slot,(old,link)in zip(o.material_slots,mapping):
            if slot.link!=link:slot.link=link
            if slot.material!=old:slot.material=old
        assert [x.material for x in o.material_slots]==mats
        o['r171_contact_source']=q['candidate_source']
        o['r171_intent']='原入口石板顺接公共地面；原高程与基底事实不写回'
        err=float(np.max(abs(get_xyz(o)-pts)))
        assert err<.00015
        changed.append(dict(token=token,component=cid(o),input_triangles=len(f),output_faces=len(idx),xy_area_delta_m2=q['projection_area_error_m2'],worst_error=err))
    return changed
def correct_zijing(b):
    if b!='000273':return []
    ext=groups(b)[0];obs={cid(o):o for o in ext.all_objects}
    pts=[]
    for prefix,base,runs in [('east-front-supply',15.775,3),('east-supply',15.231,6)]:
        upper,mid,low=[obs[prefix+'-step-'+x]for x in 'abc']
        a0=get_xyz(upper);a1=get_xyz(mid);a2=get_xyz(low)
        top=float(a0[:,2].max());n=(a2-a1).mean(0)[:2];n/=np.linalg.norm(n)
        width=np.ptp(a2[:,:2]@n);step=(top-base)/runs
        assert .365<width<.375 and .153<step<.177
        for i in range(1,runs):
            if i<3:ob=mid if i==1 else low
            else:
                ob=low.copy();ob.name='紫荆园东侧 · 续阶 '+str(i)
                ob['component_id']=prefix+'-step-'+chr(ord('a')+i)
                ext.objects.link(ob)
            v=(a1 if i==1 else a2).copy()
            topmask=v[:,2]>v[:,2].mean()
            v[topmask,2]=top-i*step
            if i>2:v[:,:2]+=n*(i-2)*width
            d=ob.data.copy();mi=np.asarray(low.matrix_world.inverted() if i>=2 else mid.matrix_world.inverted(),dtype=float)
            local=v@mi[:3,:3].T+mi[:3,3]
            d.vertices.foreach_set('co',local.astype('f').ravel());d.update();ob.data=d
            ob['role']='stair';ob['evidence_state']='inferred'
            ob['r171_intent']='独立服务口踏级试显，以门槛和现场显示地面分段，不主张实物级数'
            ob['r171_source_id']=prefix+' / 259 楼原服务门与现状显示高程'
            pts.append(dict(component=cid(ob),run=i,top=top-i*step,riser=step,low=float(v[:,2].min()),
                            xy=v[topmask,:2].mean(0),added=i>=3))
    bpy.context.view_layer.update()
    return pts
def verify_adjusted(b,action):
    out={};ext=groups(b)[0];items={cid(o):o for o in ext.all_objects}
    for z in action.get('service',[]):
        mesh=items[z['component']];high=float(get_xyz(mesh)[:,2].max())
        assert abs(high-z['top'])<.00004 and mesh.get('evidence_state')=='inferred'
        out[z['component']]=abs(high-z['top'])
    if action.get('plates'):
        data=np.load(EDIT/'原独立铺装随坡.npz')
        for it in action['plates']:
            k=it['token'];ob=items[it['component']]
            delta=float(abs(get_xyz(ob)-data[k+'v']).max())
            assert delta<.00015 and np.array_equal(pull(ob.data.loops,'vertex_index','i'),data[k+'f'].ravel())
            out[it['component']]=delta
    for module in (overlap,weather):
        q=module.review(bpy.context.scene,b)
        assert q['passed'],(module.__name__,b,str(q)[:213])
    assert not bpy.data.libraries
    if b=='000038':assert sign.review(bpy.context.scene)['passed']
    if b=='000091':out['west_paving']=westfinish091.review(bpy.context.scene)
    if b=='000113':out['garage']=garage_marks113.review(bpy.context.scene)
    if b=='000283':
        out['porch']=east161.review(bpy.context.scene)
        out['south_materials']=south161.review(bpy.context.scene,b)
    if b=='000291':
        out['near_review']=west_near348.review(bpy.context.scene,b)
        assert out['near_review']['applicable']and len(out['near_review']['openings'])==12
        out['landing']=l02_finish.review_building(bpy.context.scene)
    if b=='000295':out['lake_response']=xiong301.review(bpy.context.scene,b)
    if b=='000218':out['west_response']=dining609.review(bpy.context.scene,b)
    if b=='000272':out['fittings']=light496.review_geometry(bpy.context.scene,b)
    if b=='000284':
        out['hall408']=hall408.review(bpy.context.scene,b)
        assert out['hall408']['applicable'] and sum(out['hall408']['material_faces'].values())>3500
    if b=='000274':out['west_walk']=editable371.review(bpy.context.scene)
    assert all(r['passed'] for r in out.values() if isinstance(r,dict))
    return out
def key_for(b):
    sources=[Path(__file__),Path(weather.__file__),Path(glass.__file__),FINISH/'玻璃用途.json',Path(overlap.__file__)]
    if b in ['000135','000220','000290']:sources.append(EDIT/'原独立铺装随坡.json')
    if b=='000038':sources.append(Path(sign.__file__))
    if b=='000283':sources.extend([Path(east161.__file__),east161.SRC,Path(south161.__file__)])
    if b=='000291':sources.extend([Path(teaching348.__file__),Path(west_photo348.__file__),Path(l02_finish.__file__),Path(west_near348.__file__)])
    if b=='000295':sources.append(Path(xiong301.__file__))
    if b=='000218':sources.append(Path(dining609.__file__))
    if b=='000272':sources.extend([Path(light496.mounts.__file__),Path(light496.__file__)])
    if b=='000274':sources.append(Path(editable371.__file__))
    if b=='000284':sources.append(Path(hall408.__file__))
    if b=='000091':sources.append(Path(westfinish091.__file__))
    if b=='000113':sources.append(Path(garage_marks113.__file__))
    h=hashlib.sha256()
    for f in sources:h.update(f.read_bytes())
    return h.hexdigest()
def local_build(b,force=False):
    src=original(b);entry=digest(src);dst=OBJECTS/(b+'.blend');doc=AUDIT/(b+'.json')
    while not force and dst.exists() and doc.is_file():
        old=read(doc)
        if old.get('passed') and old.get('library_sha256')==digest(dst) and old.get('parent_sha')==entry and old.get('recipe')==key_for(b):return
        break
    if not needs(b):
        c=copy_verified(src,dst)
        write(doc,dict(code=b,passed=True,origin='R17 audited unchanged',library_sha256=c,parent_sha=entry,recipe=key_for(b)))
        return
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    bpy.context.preferences.edit.use_global_undo=False
    bpy.context.preferences.filepaths.save_version=0
    s=bpy.context.scene;s.view_layers[0].update()
    before=geo_state(b)
    changes=dict(plates=ground_plates(b),service=correct_zijing(b))
    ri=overlap.apply(s,b)
    assert ri['passed'],(b,'overlap',ri)
    if not ri.get('unrelated'):changes['overlap']=ri
    if b=='000283':changes['porch_return']=east161.apply(s)
    s.view_layers[0].update()
    fixed=geo_state(b)
    edit=[k for k,v in fixed.items()if v!=before.get(k)]
    assert not (set(before)-set(fixed)),(b,'unexpected disappearance')
    if b not in ['000273','000290','000220','000135','000291','000283']:assert not edit
    op=glass.apply(s,b)
    assert op['passed'],(b,'optics',str(op)[:233])
    if b=='000038':
        changes['letters']=sign.apply(s)
        assert changes['letters']['passed']
    age=weather.apply(s,b)
    assert age['passed'],(b,'age',str(age)[:233])
    if b=='000283':
        changes['south_glass_and_brick']=south161.apply(s,b)
        assert changes['south_glass_and_brick']['passed']
    if b=='000291':
        assert digest(Path(west_photo348.__file__))=='8e87e12559fedfa6d4a12568a93fe6419383cebbcfb7660948d7ab74df43a7f6'
        changes['west_pillars']=west_photo348.apply(s,b)
        s.view_layers[0].update()
        assert changes['west_pillars']['passed']
        extended=geo_state(b)
        assert len(extended)==len(fixed)+54 and all(v==extended[k] for k,v in fixed.items())
        changes['west_step']=l02_finish.apply_building(s)
        s.view_layers[0].update()
        assert l02_finish.review_building(s)['passed']
        fixed=geo_state(b)
        assert all(k.endswith(l02_finish.PARTS) for k in fixed if extended.get(k)!=fixed[k])
        changes['first_wall']=west_photo348.review(s,b)
        assert changes['first_wall']['passed']
        changes['near']=west_near348.apply(s,b)
        assert changes['near']['passed'] and changes['near']['applicable']
        s.view_layers[0].update()
        near_shape=geo_state(b)
        audited=[i for i in fixed if near_shape.get(i)!=fixed[i]]
        assert len(audited)==37 and all(west_near348.PREFIX in i or i.endswith('/'+west_near348.LAMP)for i in audited),(len(audited),audited[:2])
        fixed=near_shape
        edit=[k for k,v in fixed.items() if v!=before.get(k)]
    if b=='000295':
        changes['arcade']=xiong301.apply(s,b)
        assert changes['arcade']['passed']
    if b=='000218':
        changes['dining_window']=dining609.apply(s,b)
        assert changes['dining_window']['passed']
        s.view_layers[0].update()
        extended=geo_state(b)
        assert all(v==extended[k] for k,v in fixed.items()) and len(extended)==len(fixed)+1
        fixed=extended
        edit=[k for k,v in fixed.items() if v!=before.get(k)]
    if b=='000274':
        changes['west_walk']=editable371.apply(s)
        assert changes['west_walk']['passed'],str(changes['west_walk'])[:342]
        s.view_layers[0].update()
        fixed=geo_state(b);edit=[k for k,v in fixed.items() if v!=before.get(k)]
        assert {k.rsplit('/',1)[1]for k in edit}=={'west-walk','west-walk-joints'}
    if b=='000272':
        changes['fittings']=light496.apply_geometry(s,b)
        assert changes['fittings']['passed']
        s.view_layers[0].update()
        edited=geo_state(b)
        assert set(edited)==set(fixed)
        fixed=edited
        edit=[k for k,v in fixed.items()if v!=before.get(k)]
        cover=light496.mounts._patch_group(s)
        lids=[o for o in cover.objects if o.get('room_id')==light496.mounts.NORTH]
        assert len(lids)==6 and len(cover.objects)==56
        canopy=TEMP/'学一北雨棚原圆罩.blend'
        bpy.data.libraries.write(str(canopy),set(lids),fake_user=True,compress=True)
        write(VER/'496室外盘面.json',dict(sha=digest(canopy),names=[o.name for o in lids],identities=[cid(o)for o in lids]))
    s.view_layers[0].update()
    assert geo_state(b)==fixed
    if b=='000284':
        changes['conference']=hall408.apply_finishes(s,b)
        assert changes['conference']['passed'] and changes['conference']['applicable']
        assert geo_state(b)==fixed
    if b=='000091':
        changes['porch_paving']=westfinish091.apply(s)
        assert changes['porch_paving']['passed'],changes['porch_paving']
        assert geo_state(b)==fixed
    if b=='000113':
        changes['paint']=garage_marks113.apply(s)
        assert changes['paint']['passed'],str(changes['paint'])[:415]
        s.view_layers[0].update()
        next_geo=geo_state(b)
        items=[i for i in fixed if next_geo.get(i)!=fixed[i]]
        assert len(items)==1 and items[0].endswith('/B1-PARK-FIXTURES'),items
        fixed=next_geo
        edit=[k for k,v in fixed.items()if v!=before.get(k)]
    optical=physical_state(b)
    s['r171_optical_source']=entry
    s['r171_inferred_geometry']=len(edit)
    s['r171_materials']=op.get('patched_slots',0)+age.get('patched_slots',0)
    bpy.data.orphans_purge(do_recursive=True)
    stage=TEMP/('building_'+b+'.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(stage),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(stage),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    actual=geo_state(b)
    assert fixed==actual and physical_state(b)==optical,(b,'data changed on save')
    tested=verify_adjusted(b,changes)
    tags=sorted([m.name for m in bpy.data.materials if m.get('r17_finish_review_code')==b or m.get('r17_appearance_case')==b])
    assert not [m for m in bpy.data.images if m.source=='FILE'and m.users and not m.packed_file]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert digest(src)==entry
    stage.replace(dst)
    write(doc,dict(passed=True,code=b,library_sha256=digest(dst),parent_sha=entry,recipe=key_for(b),source=src.relative_to(ROOT).as_posix(),
          surface_signature=optical,exterior_interior_count=len(actual),change_ids=edit,changes=changes,
          reopened=should_record(tested),optical_slots=op.get('patched_slots',0),individual_styling=age.get('patched_slots',0),
          material_variants=tags))
    print('REGISTERED',b,len(edit),op.get('patched_slots',0),age.get('patched_slots',0),flush=True)
    gc.collect()
def should_record(s):return {'valid':True,'special_controls':s}
def cache(b,force=False):
    entry=read(AUDIT/(b+'.json'))
    if not needs(b):
        parent=read(QA/'实网格分库'/(b+'.json'))
        assert parent['passed'] and parent['source']==entry['library_sha256']
        for file,dst,field in [(ROOT/'装配/实网格'/(b+'.blend'),LIBS,'sha256'),(ROOT/'装配/构件定位'/(b+'.json.gz'),SHAPES,'lookup_sha')]:
            assert copy_verified(file,dst/file.name)==parent[field]
        write(PAGED/(b+'.json'),parent)
    else:packs17.one(b,force)
def main(args):
    configure();force='force'in args
    cases=allcodes()if 'all'in args else [b for b in args if b in allcodes()]
    failures=[]
    for b in cases:
        try:
            local_build(b,force)
            cache(b,force)
        except Exception:
            err=traceback.format_exc()
            failures.append((b,err))
            write(TEMP/('异常'+b+'.json'),dict(code=b,exception=err))
            print('FAILED',b,err[-470:],flush=True)
    print('completed',len(cases),'errors',[r[0]for r in failures],flush=True)
    assert not failures
if __name__=='__main__':main(sys.argv[sys.argv.index('--')+1:])
