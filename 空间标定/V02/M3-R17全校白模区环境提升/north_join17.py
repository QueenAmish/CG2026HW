"""Independent white and material passes on the same inspected lake/road contact arrays."""
from pathlib import Path
import sys,bpy,numpy as np,hashlib,gc
from mathutils.bvhtree import BVHTree
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from north_io17 import *
from ground17 import slopes
sys.path.insert(0,str(P152));sys.path.insert(0,str(ROOT/'道路/北门接回'))
import terrain152 as tl,site152 as constants,north_gate17
from white_views17 import cam
CORNER='R17 · 北湖实景岸线与新旧地表接合'
MID=np.array([154.,545.,0.])
PROOF=ROOT/'园林/接地复筛/全校园林环境保存回读.json'
def gsig(o):
    m=o.data
    h=hashlib.sha256()
    for q in (get_xyz(o),pull(m.polygons,'loop_start','i'),pull(m.loops,'vertex_index','i'),pull(m.polygons,'material_index','i')):
        h.update(np.ascontiguousarray(q).tobytes())
    return h.hexdigest()
def triangles(name,v,f,materials,ids,smooth=False):
    m=bpy.data.meshes.new(name)
    m.vertices.add(len(v));m.vertices.foreach_set('co',np.ascontiguousarray(v,dtype='f').ravel())
    m.loops.add(3*len(f));m.loops.foreach_set('vertex_index',np.ascontiguousarray(f,dtype='i').ravel())
    m.polygons.add(len(f));m.polygons.foreach_set('loop_start',np.arange(len(f),dtype='i')*3)
    for mat in materials:m.materials.append(mat)
    m.polygons.foreach_set('material_index',np.ascontiguousarray(ids,dtype='i'))
    if not isinstance(smooth,bool):m.polygons.foreach_set('use_smooth',np.ascontiguousarray(smooth,dtype=bool))
    else:m.polygons.foreach_set('use_smooth',np.full(len(f),smooth,dtype=bool))
    m.update(calc_edges=True)
    return m
def retain(o,keep):
    if not np.any(keep):
        o.hide_render=True;o.hide_viewport=True;o['r17_archived_north_water']=True
        return
    if np.all(keep):return
    m=o.data
    assert len(m.polygons)==len(keep)
    co=pull(m.vertices,'co','f',3)
    fi=pull(m.loops,'vertex_index','i').reshape(-1,3)[keep]
    ids=pull(m.polygons,'material_index','i')[keep]
    smooth=pull(m.polygons,'use_smooth',bool)[keep]
    mlist=[mat.material for mat in o.material_slots]
    used,parent=np.unique(fi.ravel(),return_inverse=True)
    mnew=triangles('保留原面 · '+o.name,co[used],parent.reshape(-1,3),mlist,ids,smooth)
    if m.has_custom_normals:
        normals=pull(m.corner_normals,'vector','f',3).reshape(-1,3,3)[keep]
        mnew.normals_split_custom_set(normals.reshape(-1,3).tolist());mnew.update()
    o.data=mnew
    assert len(o.data.polygons)==keep.sum()
    assert all(x.material==mat for x,mat in zip(o.material_slots,mlist))
    assert np.array_equal(co[fi],pull(mnew.vertices,'co','f',3)[pull(mnew.loops,'vertex_index','i').reshape(-1,3)])
def put(scene,container,name,k,kind,v,f,mats,ids,origin):
    m=triangles(name,v-MID,f,mats,ids,kind=='soil')
    obj=bpy.data.objects.new(name,m);obj.location=MID;container.objects.link(obj)
    obj['feature_id']=k;obj['component_id']=k;obj['r17_bank_surface']=kind
    obj['height_status']='unmeasured_display';obj['source_feature']=origin;obj['evidence']='way/291549766 + registered R15.2 / R09 contact'
    obj['revision']='R17 · 1';obj['r17_north_display']=True
    if kind=='soil':
        # Proportional to projected area. A tiny clipped sliver near a step must not
        # invert the shading of its large neighbour. No further movement in XYZ.
        slopes(obj,True)
        vi=pull(m.vertices,'co','f',3).astype('d');tri=pull(m.loops,'vertex_index','i').reshape(-1,3)
        a=vi[tri];n=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])
        n[n[:,2]<1.e-7]=0.
        accum=np.zeros_like(vi)
        for j in range(3):np.add.at(accum,tri[:,j],n)
        accum[accum[:,2]<1.e-9]=[0.,0.,1.]
        accum=accum/np.linalg.norm(accum,axis=1)[:,None]
        m.normals_split_custom_set_from_vertices(accum.tolist())
        m.update()
    return obj
def mats(pbr):
    c=[(.105,.104,.084),(.221,.215,.172),(.194,.184,.145),(.204,.208,.179)]
    if not pbr:
        def flat(name,rgb):
            m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);return m
        return flat('北湖水面 · 试显',(.116,.244,.29)),flat('湖底支承着色',(.08,.066,.045)),[flat('石驳岸 '+str(i),col)for i,col in enumerate(c)]
    from materials152 import detail_stone,wet_stone,water_material
    stones=[detail_stone("水线湿石",c[0],(.185,.178,.139),False),detail_stone("浅灰石压顶",c[1],(.363,.352,.284),False),
        detail_stone("自然暖灰压顶",c[2],(.318,.304,.242),False),detail_stone("斑驳花岗石",c[3],(.322,.324,.268),False)]
    mud=detail_stone("光学底泥",(.040,.058,.031),(.105,.123,.066),True)
    wet_stone(stones[0]);water=water_material()
    # Still diagnostic only. Use the existing spectrum at a fixed phase.
    if water.node_tree.animation_data:
        for driver in list(water.node_tree.animation_data.drivers):
            if driver.driver.expression=='frame/24.0':
                water.node_tree.driver_remove(driver.data_path)
    return water,mud,stones
def lake(scene,g,pbr):
    old=bpy.data.objects.new('R17 · 隔离占位句柄',None)
    surface=bpy.data.objects.new('北湖 · 实景长岸水体',bpy.data.meshes.new('R17 · 临时新场句柄'))
    g.objects.link(surface);surface['component_id']=constants.LAKE
    world={constants.LAKE:surface,tl.RIM_OLD:old}
    with np.load(PLAN)as a:result=tl.shoreline(scene,world,a,*mats(pbr))
    bpy.data.objects.remove(old,do_unlink=True)
    for o in list(scene.objects):
        if cid(o) in [constants.LAKE,'R152/LAKE/OPTICAL-BED','R152/SHORE/MORTAR','R152/SHORE/CAP']:
            o['r17_bank_surface']='water' if 'LAKE' in cid(o)else 'stone'
            o['r17_north_display']=True;o['vertical_datum']='EGM2008 display'
    return result
def F01():
    a=read(P152/'场地数据/校方北湖照片机位.json')
    return dict(name='北湖南端沿校方角度望向牌坊',eye=a['eye_xyz'],aim=a['aim_xyz'],lens=a['lens_36mm_sensor_mm'],source='校方照片+旧版 R15.2 拟合，未经实测')
def apply(scene,pbr):
    note=read(D/'地表转接记录.json');tab=note['registry'];hold=np.load(D/'地表转接.npz')
    pavement=read(D/'原石板随坡.json');pv=np.load(D/'原石板随坡.npz')
    assert digest(D/'地表转接.npz')==note['asset_sha']==pavement['source']
    assert digest(D/'原石板随坡.npz')==pavement['asset'] and digest(PLAN)==note['input_sha']
    assert all((r['overhang']==r['recessed']==r['unpaired']==0)for r in pavement['changes'].values())
    assert max(abs(v['area_loss_m2']) for v in note['changes'].values() if 'area_loss_m2'in v)<.001
    extras=read(D/'两处门坪接砖.json');stones=np.load(D/'两处门坪接砖.npz')
    assert digest(D/'两处门坪接砖.npz')==extras['sha'] and extras['source']==note['asset_sha']
    entry=read(D/'三栋门坪与墙脚复验.json')
    assert entry['passed'] and entry['source']==note['asset_sha']
    before=scene_objects(scene)
    fields=np.load(H/'源面.npz')
    g=bpy.data.collections.new(CORNER);scene.collection.children.link(g)
    changes={}
    for k,r in tab.items():
        origin=r['cid'];o=before[origin];m=o.data
        if k in ['P08','P09','P10']:continue
        assert np.array_equal(get_xyz(o),fields[k+'v']),(k,'coordinate mismatch')
        assert np.array_equal(pull(m.polygons,'material_index','i'),fields[k+'mi']),(k,'face-slot mismatch')
        materials=[s.material for s in o.material_slots]
        active=None
        if r['top']:
            keep=hold[k+'keep'].copy()
            # Omit zero-area descendants entirely contained in the retired water basin.
            if k=='P16':keep[:]=False
            if k=='P13':
                v=fields[k+'v'];f=fields[k+'f'];keep&=(v[f,1].max(1)<440)
            retain(o,keep)
            if k+'w' in hold:
                kind='soil' if origin.endswith('/0')else'paving'
                name='北湖 · '+('随坡葱茏草地' if kind=='soil'else'铺面基层')+' '+k
                slots=stones[k+'mat'] if k+'mat' in stones else hold[k+'mat']
                active=put(scene,g,name,origin+'/R17-LAKE',kind,hold[k+'w'],hold[k+'g'],materials,slots,origin)
        else:
            # Direct replacement in this derived scene keeps original material slots and feature IDs.
            new=triangles('R17 · 逐块复位 '+k,pv[k+'v']-MID,pv[k+'f'],materials,pv[k+'m'])
            o.data=new;o.location=MID;o['r17_relevel']=pavement['asset']
            o['r17_bank_surface']='paving';o['r17_north_display']=True
            active=o
        changes[k]=dict(original=origin,updated=cid(active) if active else None,retained=len(o.data.polygons)if not o.hide_render else 0)
    for code,source in [('049','P02'),('289','P05')]:
        base=before[tab[source]['cid']]
        mats0=[a.material for a in base.material_slots];m0=[mats0[i%len(mats0)]for i in range(3)]
        m0.append(before[tab['P07']['cid']].material_slots[0].material)
        k='R17/NORTH/JOIN/'+code
        label='学人馆至西道窄带接砖' if code=='049'else'第二教学楼西阶与校道接砖'
        ob=put(scene,g,label,k,'paving',stones[code+'v'],stones[code+'f'],m0,stones[code+'m'],extras['controls'][code]['source'])
        ob['position_state']='inferred';ob['contact_tiles']=extras['controls'][code]['count']
    info=lake(scene,g,pbr)
    scene.view_layers[0].update()
    mask={cid(o):gsig(o)for o in scene.objects if o.get('r17_north_display')and o.type=='MESH'}
    scene['r17_north_state']='R15.2 absolute shore and R17 route-fitted skin'
    scene['r17_north_plan']=note['asset_sha']
    if not pbr:
        c=cam(scene,'F01',F01())
        scene.render.resolution_x=1000;scene.render.resolution_y=667;scene.render.resolution_percentage=100
    return dict(changes=changes,water=info,geometry=mask)
def cast_for(o):
    me=o.data;me.calc_loop_triangles()
    pts=get_xyz(o)
    f=pull(me.loop_triangles,'vertices','i',3)
    bvh=BVHTree.FromPolygons(pts.tolist(),f.tolist(),all_triangles=True)
    return (bvh,pts[f],pts[f].min(axis=(0,1)),pts[f].max(axis=(0,1)))
def at(item,xy,upper=17.):
    tree,_,lo,hi=item
    x,y=xy
    if x<lo[0]-.0001 or y<lo[1]-.0001 or x>hi[0]+.0001 or y>hi[1]+.0001:return None
    h=tree.ray_cast((x,y,upper),(0,0,-1.),35.)[0]
    if h is not None:return float(h.z)
def highest(tables,xy):
    return max([a for table in tables if (a:=at(table,xy)) is not None]or[-100.])
def recheck(scene,state):
    scene.view_layers[0].update()
    items={cid(o):o for o in scene.objects if o.get('r17_north_display')and o.type=='MESH'}
    assert set(items)==set(state['geometry'])
    assert all(gsig(o)==state['geometry'][k] for k,o in items.items())
    note=read(D/'地表转接记录.json');pave=read(D/'原石板随坡.json')
    by={k:cast_for(o) for k,o in items.items()}
    actual={k:by[spec['updated']] for k,spec in state['changes'].items()if spec['updated']}
    ground=[a for k,a in actual.items()if k>='P11']
    dry=by['R152/SHORE/CAP'];slab=by['R152/SHORE/MORTAR'];water=by[constants.LAKE]
    atbank=np.load(PLAN);center=atbank['rim_center'];n=atbank['rim_normal']
    through=[]
    for i,(p,q)in enumerate(zip(center,n)):
        j=(i+1)%len(center)
        land=highest(ground,p+.355*q)
        # Centre on a real block, clear of the 6 mm saw cut.
        mid=(p+center[j])/2;no=(n[j]+q)/2
        up=at(dry,mid);base=at(slab,mid);wet=at(water,p-.65*q)
        if None in [up,base,wet]:raise ValueError((i,land,up,base,wet))
        through.append([wet-constants.DISPLAY_Z,base-constants.DISPLAY_Z,up-constants.DISPLAY_Z,land-note['spts'][i],land-up])
    through=np.array(through)
    terrain=[];pavers=[]
    for v in note['checks']:
        if v['kind']!='land':continue
        k=v['k'];xyz=v['xyz'];actual_xyz=actual[k][1][v['ix']].mean(0)
        terrain.append(float(np.linalg.norm(actual_xyz-xyz)))
    for row in pave['controls']:
        a=at(actual[row['key']],row['xyz'][:2])
        if a is None:raise ValueError(('paving_control',row))
        pavers.append(abs(a-row['xyz'][2]))
    # Confirm there is no old water, old grass, or soil cap in the corrected lake.
    links=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and cid(o).startswith('CAMPUS/TERRAIN/') and o not in items.values()]
    old={}
    for o in links:
        b=np.array([o.matrix_world @ Vector(p)for p in o.bound_box])
        lo,hi=b.min(0),b.max(0)
        if lo[0]<213 and hi[0]>92 and lo[1]<635 and hi[1]>456:old[cid(o)]=cast_for(o)
    all_ground=ground+list(old.values())
    ice=[]
    for d in [.55,1.5,2.25,5.6]:
        for xy in center-d*n:
            if at(water,xy) is not None:
                h=highest(all_ground,xy)
                ice.append(h)
    msk={'liquid_probes':len(ice),'relict_terrain_above_water':sum(x>constants.DISPLAY_Z-.02 for x in ice)}
    edge=np.abs(through[:,3])
    site_joint={}
    for k,v in read(D/'两处门坪接砖.json')['controls'].items():
        tab=by['R17/NORTH/JOIN/'+k]
        table=actual[v['sheet']]
        jz=[];cover=[]
        for x,y,s,h in v['contact']:
            step=at(tab,(x,y));soil=at(table,(x,y))
            if None in (step,soil):raise ValueError(('joint verification',k,x,y))
            jz.append(abs(step-h));cover.append(step-soil)
        site_joint[k]=dict(test_n=len(jz),max_error_m=max(jz),exposure=[min(cover),max(cover)])
    result=dict(site_joint=site_joint,whole=dict(north=msk,controls=len(through),max_water_error=float(abs(through[:,0]).max()),
          base=through[:,1].min(),face=through[:,2].min(),max_soil_error=float(edge.max()),soil_to_cap=[through[:,4].min(),through[:,4].max()]),
          pavement=dict(points=len(pavers),maximum_error_m=float(max(pavers)),p95=float(np.quantile(pavers,.95))),
          terrain=dict(points=len(terrain),maximum_error_m=float(max(terrain))))
    ok=msk['relict_terrain_above_water']==0 and max(edge)<.0004 and max(terrain)<.00015 and max(pavers)<.006 and abs(through[:,0]).max()<.0001 and through[:,2].min()>.27
    ok=ok and all(abs(v['max_error_m'])<.001 and v['exposure'][0]>.004 and v['exposure'][1]<.009 for v in site_joint.values())
    result['passed']=bool(ok)
    return result
def build(pbr=False):
    stage='材质'if pbr else'白模'
    out=PBR if pbr else WHITE;src=WHOLE if pbr else PROJ
    if pbr:
        assert read(D/'岸石与水面白模复验.json')['checks']['passed']
        assert digest(src)==read(PROOF)['sha256']
    else:assert digest(src)==read(PRE/'接合地表重开.json')['ground_white_sha256']
    print(stage,'before',mem(),flush=True)
    bpy.context.preferences.edit.use_global_undo=False
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    state=apply(s,pbr);print('installed',mem(),len(state['geometry']),flush=True)
    if pbr:
        assert state['geometry']==read(D/'岸石与水面白模复验.json')['installation']['geometry']
        s['r17_north_plants_status']='requires north replacement'
    bpy.context.preferences.filepaths.save_version=0
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(out),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    result=recheck(s,state);print('checked',result,mem(),flush=True)
    assert not bpy.data.libraries
    write(D/('岸石与水面'+stage+'复验.json'),dict(baseline=digest(src),sha256=digest(out),installation=state,checks=result))
    assert result['passed']
if __name__=='__main__':build('pbr' in sys.argv)
