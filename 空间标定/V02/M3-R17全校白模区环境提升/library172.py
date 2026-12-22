"""Signed parent, metric origin and native floor vertices retained in terrain coordinates.
Flat and sloped silhouettes are explicitly reversible display alternatives, never new white models."""
import bpy,sys,time,numpy as np,hashlib,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from ground17 import pull
import math
from collections import Counter
CTX=EXPORT/'原位体量与屋面.blend'
PILOT=EXPORT/'新增入图库'
PILOT.mkdir(parents=True,exist_ok=True)
DOMAIN=ROOT/'全图推进'
REF=DOMAIN/'体量与公共面接合/198体量保存网格.json'
CONTEXT=PLAN/'原位远景量体.npz'
RECORD=PLAN/'原位远景量体.json'
PROOF=VER/'原位体量外部复核.json'
DETAIL=EXPORT/'构件定位/连续体量.json.gz'
MASTER=REV/'南校园_核心连续总图R17.2.blend'
RECEIPT=VER/'总图原位装配.json'
BASE_SHA172='c4b94579b9784eac37472f2b892675225e6c5847e12c434da4463656b55af8cd'
def id2(code):return 'R172_Far_'+code
def sRGB(hexcode):
    a=[v/255. for v in bytes.fromhex(hexcode.lstrip('#'))]
    return tuple((x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4)for x in a)
def shader(label,tint,rough=.79,wear=.14,spec=.3,metal=0.,amplitude=.00041,grain=43.):
    m=bpy.data.materials.get(label)
    if m:return m
    m=bpy.data.materials.new(label);m.use_nodes=True
    color=sRGB(tint)
    m.diffuse_color=(*color,1);m.roughness=rough;m.metallic=metal
    m['source']='R17.2/independent_inferred_visual_material';m['calibrated_survey']=False
    tree=m.node_tree;ns=tree.nodes;link=tree.links.new
    bs=ns.get('Principled BSDF');bs.location=(330,30)
    bs.inputs['Base Color'].default_value=(*color,1.)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    bs.inputs['Specular IOR Level'].default_value=spec
    ns.get('Material Output').location=(680,80)
    if wear<.005:return m
    def node(t,x,y,tag):
        n=ns.new(t);n.location=(x,y);n.label=tag;return n
    c=node('ShaderNodeNewGeometry',-1100,-60,'整图统一米制坐标')
    mapping=node('ShaderNodeVectorMath',-890,240,'轻微纵向雨痕')
    mapping.operation='MULTIPLY';mapping.inputs[1].default_value=(1.48,1.48,.47)
    link(c.outputs['Position'],mapping.inputs[0])
    spread=node('ShaderNodeTexNoise',-661,260,'受光与维护差别');spread.inputs['Scale'].default_value=.444
    spread.inputs['Detail'].default_value=3.5;spread.inputs['Roughness'].default_value=.58
    link(mapping.outputs[0],spread.inputs['Vector'])
    tint=node('ShaderNodeValToRGB',-389,220,'同一材料内的明暗')
    tint.color_ramp.elements[0].position=.25;tint.color_ramp.elements[0].color=(*[x*(1-wear)for x in color],1.)
    tint.color_ramp.elements[1].position=.77;tint.color_ramp.elements[1].color=(*[min(.99,x*(1+wear*.46))for x in color],1.)
    link(spread.outputs[0],tint.inputs[0]);link(tint.outputs[0],bs.inputs['Base Color'])
    slope=node('ShaderNodeMapRange',-366,-43,'微表面粗糙度')
    slope.inputs['To Min'].default_value=max(.1,rough-wear*.8);slope.inputs['To Max'].default_value=min(.96,rough+wear*.61)
    link(spread.outputs[0],slope.inputs[0]);link(slope.outputs['Result'],bs.inputs['Roughness'])
    if amplitude>.0:
        sand=node('ShaderNodeTexNoise',-630,-238,'砂粒与矿面')
        link(c.outputs['Position'],sand.inputs['Vector']);sand.inputs['Scale'].default_value=grain;sand.inputs['Detail'].default_value=2.
        b=node('ShaderNodeBump',-116,-249,'细粒高度 · 米')
        b.inputs['Distance'].default_value=amplitude;b.inputs['Strength'].default_value=.46
        link(sand.outputs[0],b.inputs['Height']);link(b.outputs[0],bs.inputs['Normal'])
    return m
def swatch(s,role):
    if role in ('wall','roof','band','pale','gutter'):
        color=s[role]
        # Quantisation is limited to approximately 2 sRGB levels per coordinate.
        color=bytes(min(253,((q+2)//5)*5)for q in bytes.fromhex(color)).hex()
        ans=shader('远景 · '+dict(wall='墙身',roof='屋面',band='檐缘',pale='砂浆',gutter='阴槽')[role]+' '+color,
                   color,rough=.82 if role=='wall'else .73,wear=.25 if role in ('roof','wall')else .154,
                   amplitude=.00086 if role=='roof'else .00054)
    elif role.startswith('mirror'):
        shade=['58696d','506163','6a7876','485758'][int(role[-1])]
        ans=shader('远景 · 退暗窗区 '+shade,shade,.34,.085,.43,.21,0)
    elif role=='sash':ans=shader('远景 · 窗间铝灰','9c9d93',.49,.06,.39,.54)
    elif role=='shadow':ans=shader('远景 · 窗边压暗','463e37',.72,.0)
    elif role=='pipe':ans=shader('远景 · 落水管','bcb6a9',.64,.083,.29,.08)
    elif role=='foundation':ans=shader('显示接合 · 深灰粗矿面','867b6c',.9,.28,.21,0,.002)
    else:raise KeyError(role)
    return ans
def mesh(name,v,f,mi,slots):
    m=bpy.data.meshes.new(name);v=np.ascontiguousarray(v,'f');f=np.ascontiguousarray(f,'i')
    m.vertices.add(len(v));m.vertices.foreach_set('co',v.ravel())
    counts=np.sum(f>=0,axis=1);idx=f[f>=0]
    starts=np.r_[0,np.cumsum(counts[:-1])].astype('i')
    m.loops.add(len(idx));m.loops.foreach_set('vertex_index',np.ascontiguousarray(idx,'i'))
    m.polygons.add(len(f));m.polygons.foreach_set('loop_start',starts)
    for x in slots:m.materials.append(x)
    m.polygons.foreach_set('material_index',np.ascontiguousarray(mi,'i'));m.update(calc_edges=True)
    assert len(m.polygons)==len(f) and len(m.vertices)==len(v)
    return m
def digest_m(m):
    h=hashlib.sha256()
    for seq,attr,dt,z in [(m.vertices,'co','f',3),(m.loops,'vertex_index','i',1),(m.polygons,'loop_start','i',1),(m.polygons,'material_index','i',1)]:
        h.update(pull(seq,attr,dt,z).tobytes())
    h.update('|'.join(x.name for x in m.materials).encode())
    return h.hexdigest()
def save(s,path):
    assert path.resolve().is_relative_to(REV)
    bpy.context.preferences.filepaths.save_version=0
    for lib in bpy.data.libraries:
        if lib.parent:continue
        absolute=Path(bpy.path.abspath(lib.filepath)).resolve()
        assert absolute.is_relative_to(REV)and absolute.is_file(),(lib.filepath,absolute)
        lib.filepath='//'+os.path.relpath(absolute,path.parent).replace(chr(92),'/')
    s.render.engine='CYCLES'
    s.unit_settings.system='METRIC';s.unit_settings.scale_length=1.
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
def properties(s):
    s['active_display_profile']='null';s['origin_east_m']=734809.8384190148;s['origin_north_m']=2556389.1946327644
    s['reference_frame']='EPSG:32649 / V01 X East, Y North / EGM2008 display';s['h0_display_m']=0.
    s['origin_guard']=BASE_SHA172;s['video_stage']='paused';s.frame_start=1;s.frame_end=1
def fill_attributes(o,details):
    for k,v in details.items():
        if v is None:continue
        if isinstance(v,(dict,list,tuple)):v=json.dumps(v,ensure_ascii=False)
        o[k]=v
def make():
    start=time.time();bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;properties(s)
    rec=read(RECORD)
    assert digest(CONTEXT)==rec['signature'] and rec['ground_sha']==BASE_SHA172 and digest(REF)==rec['source']
    with np.load(CONTEXT)as shapes:
        for k,it in rec['records'].items():
            c=bpy.data.collections.new(id2(k));s.collection.children.link(c)
            props=it['source_properties']
            fill_attributes(c,{field:props[field]for field in ['part_id','entity_id','geometry_revision']})
            c['visual_stage']='massing_only';c['prestige']='unapproved';c['replace_by_part_id']=k
            p=shapes[k+'v'];f=shapes[k+'f'];mi=shapes[k+'m'];slots=[swatch(it['style'],v)for v in it['slots']]
            split=(it['face_starts'][-1]['first_face']if k=='000117'else len(f))
            cut=int(f[:split].max()+1)
            for pre in range(1+int(k=='000117')):
                if not pre:
                    m=mesh('远景原位 · '+k,p[:cut],f[:split],mi[:split],slots)
                    label='体量 · '+k+' · '+it['use'];role='visual_massing_unapproved';tag='body'
                    it['signature_reopen']=digest_m(m)
                else:
                    m=mesh('接地填隙显示体 · '+k,p[cut:],np.where(f[split:]>=0,f[split:]-cut,-1),np.zeros(len(f)-split,'i'),[slots[-1]])
                    label='接地填隙显示体 · '+k;role='unmeasured_terrain_contact_preview';tag='contact'
                    it['contact_reopen']=digest_m(m)
                o=bpy.data.objects.new(label,m);c.objects.link(o);fill_attributes(o,props)
                o['role']=role;o['component_id']='SYSU/R172/'+k+'/'+tag;o['evidence']='inferred'
                o['source_mass_fingerprint']=it['body_source_fingerprint'];o['ground_sha']=BASE_SHA172
                o['visual_class']='context_non_enterable';o['assembly_transform']='world_native'
                o['provenance']='R17.1 保存量体原位接续。屋面及边段节奏为距离试显，不登记为高模、不推定入口及房间。'
                if pre:o['status']='reversible_contact_preview_not_measured'
                if k in ['000062','000279']:o['stack_relation']='unknown';o['same_entity']='pending'
                if k=='000286':o['identity_status']='unresolved_courtyard_group'
    write(DETAIL,rec)
    save(s,CTX);print('ready',len(rec['records']),len(bpy.data.materials),CTX.stat().st_size,round(time.time()-start,2))
def check():
    bpy.ops.wm.open_mainfile(filepath=str(CTX),load_ui=False,use_scripts=False)
    s=bpy.context.scene;rec=read(DETAIL);mold=read(REF);d={v['part_id'][-6:]:v for v in mold['objects']};words=Counter()
    s.view_layers[0].update();rows=[];bound=0.;base_tests=0
    for k,q in rec['records'].items():
        c=s.collection.children[id2(k)];assert c['part_id']==q['part_id']
        b=next(o for o in c.objects if o['role']=='visual_massing_unapproved')
        assert digest_m(b.data)==q['signature_reopen'] and np.array_equal(np.array(b.matrix_world),np.eye(4))
        assert b['part_id']==q['part_id'] and not b.get('profile_approved',True)
        p=pull(b.data.vertices,'co','f',3)
        body=p[:q['body_vertices']]
        f=np.asarray(d[k]['vertices_world'])
        bottom=f[:,2]<f[:,2].max()-.003
        dd=np.max(np.linalg.norm(f[bottom]-body[bottom],axis=1))
        xy=np.max(np.abs(f[:,:2]-body[:,:2]))
        base_tests+=int(bottom.sum())
        err=float(max(xy,dd));bound=max(err,bound)
        if k=='000117':
            patch=next(o for o in c.objects if o!=b)
            assert patch['role']=='unmeasured_terrain_contact_preview' and digest_m(patch.data)==q['contact_reopen']
            assert patch.data.materials[0].name.startswith('显示接合')
        if q['form'] not in ('hip','gable'):assert np.max(abs(body[:,2]-f[:,2]))<.0001
        assert err<.00015 and np.all(np.isfinite(p))
        words[q['form']]+=1
        rows.append(dict(code=k,identity=q['part_id'],shape=q['form'],baseline=d[k]['geometry_fingerprint'],body_sha=digest_m(b.data),
          bottom_samples=int(bottom.sum()),xyz_bottom_max_m=round(float(dd),7),body_xy_max_m=round(float(xy),7),
          centre=list(q['centre']),origin='V01 native',status='context_only',massing_approval=False))
    assert len(rows)==len(d)==198 and not bpy.data.libraries
    write(PROOF,dict(passed=True,source=BASE_SHA172,library_sha=digest(CTX),record_sha=digest(DETAIL),input=digest(REF),
       context_count=len(rows),max_original_bottom_and_plan_m=bound,bottom_vertices_tested=base_tests,shapes=words,rows=rows))
    print('checked',len(rows),base_tests,bound,words)
if __name__=='__main__':
    if 'make'in sys.argv:make()
    else:check()
