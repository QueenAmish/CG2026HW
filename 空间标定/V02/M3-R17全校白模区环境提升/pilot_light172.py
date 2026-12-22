"""Day-lit glazing and timed practical lamps from the *in-map* physical fittings.
Window material overrides are local. All mesh datablocks still refer to their signed source library."""
from pathlib import Path
import sys,bpy,numpy as np,hashlib,math
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library172 import *
from public17 import CLOCK
from north_io17 import get_xyz
import link_land172 as land
from collections import Counter,defaultdict
G='R17.2 · 楼内灯具及门厅值守'
REPORT_PATH=VER/'补建采光与分时灯.json'
PROP='R172/NEW/LIGHT/'
FLAG='r172_native_glass_pair'
def glazing(mode):
    label='入户透光 · '+mode
    if mat:=bpy.data.materials.get(label):return mat
    m=bpy.data.materials.new(label);m.use_nodes=True;m['state']='inferred_optical_preview'
    m['source']='室内外通光复核 · 视口使用反射灰蓝'
    m.diffuse_color=(*sRGB('627b84'if mode=='浅蓝'else '526469'),.67)
    nt=m.node_tree;bs=nt.nodes.get('Principled BSDF');out=nt.nodes.get('Material Output')
    out.location=(770,57);bs.location=(-162,20);bs.label='窗面弱反射'
    bs.inputs['Base Color'].default_value=(.92,.959,.948,1.)
    bs.inputs['Roughness'].default_value=.084;bs.inputs['Transmission Weight'].default_value=.98
    bs.inputs['IOR'].default_value=1.47
    trans=nt.nodes.new('ShaderNodeBsdfTransparent');trans.location=(-50,275);trans.label='按薄片保留自然采光'
    trans.inputs[0].default_value=(.88,.925,.94,1.) if mode=='浅蓝'else (.938,.96,.949,1.)
    trace=nt.nodes.new('ShaderNodeLightPath');trace.location=(-720,214)
    def mth(op,a,b,x,y):
        m=nt.nodes.new('ShaderNodeMath');m.operation=op;m.location=(x,y)
        for j,k in enumerate([a,b]):
            if hasattr(k,'bl_idname'):nt.links.new(k,m.inputs[j])
            else:m.inputs[j].default_value=k
        return m.outputs[0]
    fac=mth('MULTIPLY',mth('SUBTRACT',1.,trace.outputs['Is Shadow Ray'],-487,268),.81 if mode=='浅蓝'else .76,138,286)
    mix=nt.nodes.new('ShaderNodeMixShader');mix.location=(468,60)
    nt.links.new(fac,mix.inputs[0]);nt.links.new(trans.outputs[0],mix.inputs[1]);nt.links.new(bs.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],out.inputs['Surface'])
    return m
def aperture_slot(m):
    return m and m.name.split(' ')[-1].lower().split('.')[0]in ('glazing','tint','glass','clear','glasspane')
def ring(c,pos,n,key,k):
    # Retrofitted small opal stair light fixture directly bearing on a traced soffit.
    theta=np.arange(24)*math.tau/24.
    direction=np.column_stack([np.cos(theta),np.sin(theta)])
    v=[];f=[];mi=[]
    q=[(.008,.002),(.125,.002),(.128,-.023),(.145,-.027),(.146,-.044),(.134,-.048),(.130,-.052),(.119,-.076),(.078,-.091),(.001,-.094)]
    for a,(radius,dz) in enumerate(q):
        v.extend(np.c_[pos[:2]+radius*direction,np.full(len(theta),pos[2]+dz)])
        if a:
            for i in range(len(theta)):
                s=(a-1)*24;h=(i+1)%24
                f.append([s+i,s+i+24,s+h+24,s+h]);mi.append(1 if a>5 else 0)
    for j in range(1,23):
        f.extend([[0,j,j+1,-1],[216,217+j,216+j,-1]]);mi.extend([0,1])
    m=mesh('入户灯座 · '+k,v,f,mi,[shader('入户金属灰环','635e51',.47,.025,.3,.62),shader('旧楼梯间 · 乳光罩','eee4c9',.35,.0)])
    o=bpy.data.objects.new('楼梯间吸顶灯 · '+k,m);c.objects.link(o)
    fill_attributes(o,dict(component_id=key,part_id='SYSU-SC-DRAFT-PART-'+k,evidence='inferred',role='nonhistoric_light_fixture',
                 source='入户净空与真实楼板内侧 · 未确证灯型',version='R17.2',receipt_normal=n,point=pos))
    return o
def attach(c,k,key,pos,tgt,levels,scope,record,sz=.49,mired='warm'):
    d=bpy.data.lights.new('补建灯 · '+str(len(record)),'AREA')
    d.color=(1.,.809,.627)if mired=='warm'else (1.,.923,.816)
    d.shape='DISK';d.size=sz;d.energy=0.;d.use_shadow=True
    o=bpy.data.objects.new('照明 · '+k+' · '+key[:32],d)
    c.objects.link(o);o.location=pos;o.rotation_euler=Vector(tgt).to_track_quat('-Z','Y').to_euler()
    ident=PROP+k+'/'+key
    fill_attributes(o,dict(role='r172_practical',component_id=ident,building_code=k,source_fixture=key,location_status='inferred',
                  source='按同一模型已落位灯罩推定电光分组',scope=scope,electrical_approval=False,preview_watts=levels,version='R17.2'))
    driver=d.driver_add('energy').driver;driver.type='SCRIPTED'
    var=driver.variables.new();var.name='p';var.type='SINGLE_PROP';v=var.targets[0];v.id_type='SCENE';v.id=bpy.context.scene;v.data_path='["'+CLOCK+'"]'
    driver.expression=f'{levels[0]} if p<0.5 else ({levels[1]} if p<1.5 else {levels[2]})'
    record.append(dict(component=ident,fixture=key,place=pos,scale=sz,mode=scope,energy_W=levels))
def weighted_centres(o,slot):
    m=o.data
    mat=pull(m.polygons,'material_index','i');use=(mat==slot)
    if not use.any():return []
    idx=np.repeat(use,pull(m.polygons,'loop_total','i'))
    v=np.unique(pull(m.loops,'vertex_index','i')[idx])
    p=get_xyz(o)[v]
    result=[]
    # One object can contain a whole gallery, or the paired tubes of one source.
    def solve(p):
        lo=p.min(0);hi=p.max(0)
        span=hi-lo
        if span[2]>.48:return
        if max(span)<1.75:
            if max(span)>.10:result.append((np.r_[.5*(hi+lo)[:2],lo[2]-.029],max(span[:2])))
            return
        ax=int(np.argmax(span));s=np.sort(p[:,ax]);j=np.diff(s).argmax();mid=np.average(s[j:j+2])
        if s[j+1]-s[j]>.095:
            solve(p[p[:,ax]<mid]);solve(p[p[:,ax]>mid])
    solve(p);return result
def add_landing(c,allobs,k,register):
    d=read(EXPORT/'新增构件'/(k+'.json.gz'))['contact']
    if not d.get('toe_left_center_right_xyz'):return
    p=np.asarray(d['threshold_xyz']);step=np.asarray(d['toe_left_center_right_xyz'][1])
    forward=p[:2]-step[:2];forward/=np.linalg.norm(forward)
    xy=p[:2]+forward*.69
    origin=Vector((*xy,p[2]+1.88));best=None
    dg=bpy.context.evaluated_depsgraph_get()
    for o in allobs:
        if o.type!='MESH'or o.hide_render:continue
        if o.get('role')not in ('slab','floor','stair','stairs','ceiling','landing'):continue
        ev=o.evaluated_get(dg);mi=ev.matrix_world.inverted()
        success,pos,normal,face=ev.ray_cast(mi@origin,mi.to_3x3()@Vector((0.,0.,1.)),distance=2.08)
        if not success or abs(normal.z)<.994:continue
        w=ev.matrix_world@pos;z=w.z
        if best==None or z<best[0]:best=(z,list(normal),cid(o))
    if best is None or best[0]<p[2]+2.23:return
    pos=np.r_[xy,best[0]];key='L1.entrance.ceiling.'+k
    fixture=ring(c,pos,best[1],key,k);fixture['soffit_id']=best[2]
    attach(c,k,key,pos-[0.,0.,.125],[*forward*.32,-1.],[12.6,17.2,6.5],'楼内入口感应试显',register,.265)
def install(s,extra):
    collection=bpy.data.collections.new(G);s.collection.children.link(collection)
    overrides={};rays=[];mats=Counter();entries=[]
    targets=sorted(list(extra))
    for k in targets:
        objects=[o for g in ['In','Out']for o in bpy.data.collections['R172_'+g+'_'+k].all_objects]
        for o in objects:
            if o.type!='MESH' or o.hide_render:continue
            key=cid(o);role=o.get('role','')
            for j,slot in enumerate(o.material_slots):
                src=slot.material
                if not src:continue
                if aperture_slot(src)and role in ('window','casement','door','door_leaf','frame','fanlight','skylight','glazing','vent'):
                    if not np.any(pull(o.data.polygons,'material_index','i')==j):continue
                    q=overrides.get(o)
                    if q is None:q=o.copy();q.name=o.name;q[FLAG]=True;overrides[o]=q
                    sp=q.material_slots[j];sp.link='OBJECT';sp.material=glazing('浅蓝'if 'tint'in src.name.lower()else '透明')
                    mats[k]+=1
                tag=src.name.lower().split(' ')[-1].split('.')[0]
                if tag not in ('lamp','light'):continue
                n=key.lower()
                if role not in ('equipment','luminaire','canopy','soffit','light','lighting','fixture'):continue
                if not any(t in n for t in ['.lamp','.light','strip','shelter','porch.ceiling','wall_light','room_light']):continue
                for seq,(pos,width)in enumerate(weighted_centres(o,j)):
                    seed=int(hashlib.sha256((k+key+str(seq)).encode()).hexdigest()[:5],16)
                    lamp=key+'@'+str(seq)
                    if 'shelter'in n or 'porch.'in n or 'wall_light'in n or n.startswith('w.lamp'):
                        period=[0.,9.67,3.48];purpose='檐下'
                    elif n.startswith('mg'):
                        if seed%5<2:continue
                        period=[0.,8.44 if seed%8<5 else 0.,4.66 if seed%15==6 else 0.]
                        purpose='住户推定'
                    elif 'ceiling.lamp'in n and k=='000050':
                        period=[11.8,10.6,0.];purpose='整厅上课'
                    elif 'gallery'in n or 'stair'in n:
                        period=[11.15,13.52,4.55 if seq%2==0 else 0.];purpose='内走廊'
                    elif 'b1'in n:period=[10.3 if seed%3 else 0.,8.17 if seed%4 else 0.,0.];purpose='下层活动区'
                    else:period=[9.87 if seed%6<2 else 0.,11.6 if seed%5<3 else 0.,3.1 if seed%17==1 else 0.];purpose='楼内工作'
                    if max(period)==0:continue
                    attach(collection,k,lamp,pos,[0.,0.,-1.],period,purpose,rays,min(.73,max(.13,width*.68)),mired='warm'if n.startswith('mg')else 'white')
        add_landing(collection,objects,k,rays)
    land.swap(s,overrides)
    for k in targets:
        layer=bpy.data.collections.get('R172_Out_'+k)
        assert layer is not None
    s.frame_set(s.frame_current);s.view_layers[0].update()
    rec=dict(practicals=rays,ready=len(rays),glazing_objects=len(overrides),glazing_slots=mats,
      note='薄玻璃及灯罩参数为显示推定。外灯昼灭。公共楼内、课堂和楼梯可按推定使用条件补光。未模拟人员，不作真实配电或使用记录。')
    rec['checks']=check(s,rec);write(REPORT_PATH,rec)
    print('day and night',rec['checks'],flush=True)
    return dict(sha=digest(REPORT_PATH),checks=rec['checks'])
def check(s,rec):
    actual={cid(t):t for t in s.objects if t.get('role')=='r172_practical'}
    assert len(actual)==rec['ready']and len(actual)>15
    values=[o for o in s.objects if o.type=='MESH'and o.get(FLAG)]
    assert len(values)==rec['glazing_objects']and all(o.data.library for o in values)
    old=s[CLOCK];samples=[]
    for time in (0,1,2):
        s[CLOCK]=time;s.update_tag();s.frame_set(s.frame_current);s.view_layers[0].update()
        lit=0
        for row in rec['practicals']:
            ob=actual[row['component']];energy=ob.data.energy
            assert abs(energy-row['energy_W'][time])<.003,(energy,row)
            lit+=int(energy>.0005)
            if time==0 and row['mode']=='檐下':assert energy==0.
        samples.append(lit)
    s[CLOCK]=old;s.update_tag();s.frame_set(s.frame_current);s.view_layers[0].update()
    assert 0<samples[2]<samples[1] and 0<samples[0]<len(actual)
    return dict(passed=True,windows=len(values),emitters=len(actual),on_day_dusk_late=samples,stair_fittings=sum(t['mode']=='楼内入口感应试显' for t in rec['practicals']))
def verify(s,receipt):
    f=REPORT_PATH
    assert digest(f)==receipt['sha']
    r=check(s,read(f));assert r==receipt['checks']
    return r
if __name__=='__main__':
    from director17 import import_groups
    from intake172 import PLANIN
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s[CLOCK]=0
    keys=list(read(PLANIN)['placements'])
    for k in keys:
        import_groups(s,PILOT/(k+'.blend'),['R172_Out_'+k,'R172_In_'+k])
    s.view_layers[0].update();receipt=install(s,keys)
    out=TEMP/'试显单灯与内廊.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(out),load_ui=False,use_scripts=False)
    print('lighting',verify(bpy.context.scene,receipt))
