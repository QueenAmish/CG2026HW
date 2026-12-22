"""Offline checks for this R17.1 distribution. Needs Python 3.10+ or the Blender Python supplied with 5.2."""
from pathlib import Path
import hashlib,sys,json,os,zipfile,collections,math,subprocess
HOME=Path(__file__).resolve().parent
def read(file):
    return json.loads(Path(file).read_text('utf-8-sig'))
def sha(f):
    h=hashlib.sha256()
    with Path(f).open('rb')as s:
        for data in iter(lambda:s.read(1024**2),b''):h.update(data)
    return h.hexdigest()
def table(root):
    txt=(root/'SHA256SUMS.txt').read_text('utf8')
    m={}
    for row in txt.splitlines():
        if not row.strip():continue
        content,key=row.split('  ',1)
        if key in m or len(content)!=64:raise ValueError(key)
        path=(root/key).resolve()
        if not path.is_relative_to(root.resolve()):raise ValueError(key)
        m[key]=content
    return m
def confirm(ok,label):
    if not ok:raise RuntimeError(label)
def required(root,mode='full'):
    data=read(root/'复核/装配复验'/(mode+'.json'));rec=read(root/'复核/装配记录'/(mode+'.json'))
    confirm(data['passed']and data['links_passed']and data['environment_passed'],mode+' missing signed receipt')
    path=root/data['file']
    confirm(path.resolve().is_relative_to(root.resolve()) and path.is_file() and sha(path)==data['sha256']==rec['sha256'],data['file'])
    return data,rec,path
def bundle(root):
    expected=table(root);missing=[]
    for name,hash_ in expected.items():
        f=root/name
        if not f.is_file() or sha(f)!=hash_:missing.append(name)
    confirm(not missing,'Changed or missing files '+str(missing))
    ledger=read(root/'台账/单栋来源和组装签名.json')
    zones=read(root/'台账/片区覆盖汇总.json')
    appearances={p['code']:p['joined']for p in ledger}
    confirm(len(ledger)==len(appearances)==98,'Unexpected detailed parts')
    for row in ledger:
        b=row['code']
        confirm(row['verified'] and expected.get('装配/实网格/'+b+'.blend')==row['joined']and
            expected.get('建筑/材质库/'+b+'.blend')==row['pbr']and expected.get('装配/构件定位/'+b+'.json.gz')==row['lookup'],b+' provenance')
    used=[]
    for k in ['full']+[p['group']for p in zones['zones']]:
        check,rec,path=required(root,k)
        confirm(len(rec['relative_sources'])==101 and rec['inputs']==appearances,k+' incomplete relative set')
        confirm(check['massing']==198 and not check['owner_conflicts'] and check['archived_state']['video']=='paused',k+' unexpected status')
        for url,n in rec['relative_sources'].items():
            p=(path.parent/url[2:]).resolve()
            confirm(url.startswith('//') and p.is_relative_to(root.resolve()) and p.stat().st_size==n,k+' '+url)
        used.extend(rec['interiors'])
    confirm(len(used)==98 and set(used)==set(appearances),'Incomplete or repeated interior')
    return dict(passed=True,hashes=len(expected),detailed=len(appearances),active_interiors=len(used),regional_scenes=8,referenced_libraries=101)
def reopen(root,mode='full'):
    import bpy
    check,rec,scene=required(root,mode)
    bpy.ops.wm.open_mainfile(filepath=str(scene),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    broken=[]
    for lib in bpy.data.libraries:
        physical=Path(bpy.path.abspath(lib.filepath)).resolve()
        link=lib.filepath.replace(chr(92),'/')
        if not link.startswith('//')or not physical.is_relative_to(root.resolve())or not physical.is_file() or physical.stat().st_size!=rec['relative_sources'].get(link):broken.append(lib.name)
    for item in [bpy.data.objects,bpy.data.meshes,bpy.data.collections,bpy.data.images,bpy.data.worlds,bpy.data.materials,bpy.data.node_groups]:
        broken.extend(x.name for x in item if getattr(x,'is_missing',False))
    broken.extend(i.name for i in bpy.data.images if i.source=='FILE' and i.users and not i.packed_file)
    confirm(not broken and len(bpy.data.libraries)==101,'Relative-link failures '+str(broken[:12]))
    parents=s.collection.children_recursive
    out={c.get('part_id','')[-6:]for c in parents if c.name.startswith('R17_Out_')}
    inside={c.get('part_id','')[-6:]for c in parents if c.name.startswith('R17_In_')}
    confirm(out==set(rec['exteriors']) and inside==set(rec['interiors']),'Group mismatch')
    standard=sum(obj.type=='MESH'and not obj.hide_render for obj in s.collection.children['Building_Massing'].all_objects)
    confirm(s.camera.get('r17_anchor')==check['camera'] and standard==198,'Camera or massing changed')
    confirm(s.get('video_stage')=='paused'and s.frame_start==s.frame_end and s.get('active_display_profile')=='null','Unexpected active profile')
    confirm(abs(s.unit_settings.scale_length-1.)<.00001,'Not metric')
    confirm(not check['owner_conflicts'] and check['sward']['passed'] and check['site_beds']['beds']==16,'Check stage mismatch')
    confirm(s.get('花池 · 可见植株数')==282,'Planting layer')
    fixture=[o for o in s.objects if o.type=='LIGHT'and o.get('role')=='r17_area_lamp']
    confirm(len(fixture)==492 and not any(o.data.energy>.001 for o in fixture),'Unexpected exterior lighting')
    meshes={}
    for side,collection_prefix in [('exterior','R17_Out_'),('interior','R17_In_')]:
        faces=sum(len(o.data.polygons)for x in parents if x.name.startswith(collection_prefix) for o in x.objects if o.type=='MESH')
        confirm(faces==check[side]['count']['faces'],'Face count mismatch '+side)
        meshes[side]=faces
    return dict(passed=True,bpy=bpy.app.version_string,mode=mode,relative_libraries=len(bpy.data.libraries),unresolved=broken,
        exteriors=len(out),interiors=len(inside),context=standard,face_counts=meshes,exterior_lamps=len(fixture),
        switched_on_day=sum(o.data.energy>.001 for o in fixture),camera=s.camera.get('r17_anchor'),video=s.get('video_stage'),scene_sha256=sha(scene))
def run():
    args=sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else sys.argv[1:]
    result=reopen(HOME,args[1]if len(args)>1 else 'full')if args and args[0]=='open' else bundle(HOME)
    print('SYSU_R171_OFFLINE_CHECK '+json.dumps(result,ensure_ascii=False,sort_keys=True),flush=True)
if __name__=='__main__':run()
