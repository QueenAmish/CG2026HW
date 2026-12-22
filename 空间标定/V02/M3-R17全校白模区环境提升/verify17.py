"""Independent delivery-scene reader. Hash linked XYZ and polygon groups again for each saved district."""
from pathlib import Path
import sys,bpy,time,os,numpy as np,gc,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from director17 import *
from packs17 import objectsigs
def shell(s,side,live,deep):
    totals=dict(objects=0,parts=0,vertices=0,faces=0,source_meshes=0)
    errors=[]
    cols=[c for c in bpy.data.collections if c.name.startswith(('R17_Out_' if side=='outside'else'R17_In_')) and c.name.rsplit('_',1)[-1] in live]
    seen=set()
    for col in cols:
        b=col.name.rsplit('_',1)[-1]
        if b in seen:errors.append((b,'duplicate external owner'))
        seen.add(b)
        q=read(QA/'实网格分库'/(b+'.json'))
        item=q[side];totals['parts']+=1;totals['source_meshes']+=item['meshes']
        if not q['passed'] or not col.library or col.hide_render or col.hide_viewport or not col.get('geometry_revision','').endswith('R001')and not col.get('geometry_revision'):
            errors.append((b,'disabled group or metadata',col.name))
        idx={r['name']:r for r in item['merged']+item['retained']}
        for ob in col.objects:
            if ob.type!='MESH':continue
            if ob.name not in idx:errors.append((b,ob.name,'unexpected'));continue
            expected=idx.pop(ob.name);totals['objects']+=1;totals['vertices']+=len(ob.data.vertices);totals['faces']+=len(ob.data.polygons)
            if len(ob.data.vertices)!=expected['vertices']or len(ob.data.polygons)!=expected['faces']or ob.hide_render:
                errors.append((b,ob.name,'mesh size/visibility'))
            if deep and objectsigs(ob)!=expected['sha']:errors.append((b,ob.name,'XYZ/topology/slot sha'))
        if idx:errors.append((b,'missing objects',len(idx)))
    if set(live)!=seen:errors.append(('missing original parts',sorted(set(live)-seen)))
    return dict(count=totals,errors=errors,passed=not errors,complete_mesh_hash=bool(deep))
def reopen(k,deep=False):
    start=time.monotonic();f=filename(k);d=read(RUNTIME/(k+'.json'))
    assert digest(f)==d['sha256']
    print('check',k,'begin',mem(),flush=True)
    bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    print('read',k,s.name,len(s.objects),mem(),flush=True)
    sources={l.filepath.replace(chr(92),'/'):Path(bpy.path.abspath(l.filepath)).resolve() for l in bpy.data.libraries}
    missing=[x.name for q in [bpy.data.images,bpy.data.objects,bpy.data.meshes,bpy.data.collections,bpy.data.node_groups,bpy.data.worlds,bpy.data.materials]for x in q if getattr(x,'is_missing',False)]
    inputs={k:(p.is_file() and p.is_relative_to(ROOT) and p.stat().st_size==d['relative_sources'].get(k) and k.startswith('//'))for k,p in sources.items()}
    unlinked=sorted(set(d['relative_sources'])-set(sources))
    loose=[im.name for im in bpy.data.images if im.source=='FILE' and im.users and not im.packed_file]
    prefix='R17 · '
    names=read(QA/'连续环境重开.json')['site_collections']
    present=[q for q in names if any(o.name==q and not o.hide_render and not o.hide_viewport for o in s.collection.children)]
    print('links',len(sources),len(missing),'missing',missing[:4],'loose',loose,'absent',set(names)-set(present),flush=True)
    outer=shell(s,'outside',d['exteriors'],deep)
    inner=shell(s,'inside',d['interiors'],deep)
    registered=next(c for c in s.collection.children if c.name=='Building_Massing')
    masses=[o for o in registered.all_objects if o.type=='MESH' and not o.hide_render]
    full_mesh={b for b in d['exteriors']}
    double_owners=[cid(o)for o in masses if code(o) in full_mesh]
    ids=[o for o in s.objects if o.type=='CAMERA' and o.get('r17_anchor')]
    em=review_clock(s)
    counts=[]
    for stage in [0,1,2,0]:
        energy=sky17.look(s,stage)
        inside=indoor17.review(s)
        counts.append(dict(time=stage,sun=float(energy),indoor=inside,exposure=float(s.view_settings.exposure)))
    print('clocks',[q['sun']for q in counts],[a['on']for a in em['checks']], 'indoor', [q['indoor'].get('lights',0)for q in counts],flush=True)
    sky_ok=counts[0]['sun']>counts[1]['sun']>0 and counts[2]['sun']<.01
    emission=em['passed']and all(q['indoor']['passed']for q in counts)
    roomcheck={'passed':True}
    if d.get('room_objects'):
        from lecture17 import review
        roomcheck=review(s)
    no_comparison=not any('独立验收 · 建筑原件' in col.name for col in bpy.data.collections)
    parts_ok=outer['passed']and inner['passed']and no_comparison and not double_owners
    links_ok=len(sources)==len(d['relative_sources'])and all(inputs.values())and not unlinked and not loose and not missing
    site_ok=len(present)==len(names)and any(o.get('component_id')=='R15/CONTEXT/NORTH-LAKE'for o in s.objects)
    isok=parts_ok and links_ok and site_ok and sky_ok and emission and roomcheck['passed'] and len(masses)==198
    report=dict(passed=isok,scene=s.name,file=f.relative_to(ROOT).as_posix(),sha256=d['sha256'],objects=len(s.objects),linked_inputs=len(sources),
       links_passed=links_ok,source_errors=[k for k,v in inputs.items()if not v],missing_sources=unlinked,missing_data=missing,loose_images=loose,
       still_images=sum(bool(x.packed_file) for x in bpy.data.images),exterior=outer,interior=inner,massing=len(masses),owner_conflicts=double_owners,
       environment=present,environment_passed=site_ok,no_comparison_assets=no_comparison,clock=em,light_tests=counts,life=roomcheck,
       camera=s.camera.get('r17_anchor'),retained_cameras=len(ids),memory=mem(),elapsed=round(time.monotonic()-start,3),
       archived_state={'video':s.get('video_stage'),'profile':s.get('active_display_profile'),'clock':s.get(CLOCK)})
    write(INDEXED/(k+'.json'),report)
    print('result',k,isok,len(masses),parts_ok,site_ok,links_ok,emission,sky_ok,'rooms',roomcheck['passed'],'err',outer['errors'][:3],inner['errors'][:3],mem(),flush=True)
    assert isok
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    reopen(args[0] if args else 'full','deep'in args)
