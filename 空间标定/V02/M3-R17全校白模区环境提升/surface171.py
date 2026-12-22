"""R17.1 campus surface materials. One world-coordinate substrate for isolated verge pixels and
the understorey; a separate rendering rule for verified paving and tentative site transition strips."""
import sys,bpy,numpy as np,math,hashlib
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from audit_surface171 import graph_info
sys.path[:0]=[str(R16),str(V02/'M3-R15.2北湖岸线与草地精修'),str(R16/'随包工具')]
import earth162 as e
ASSET=V02/'M3-园北路北门滨江衔接R15/材质贴图'
FILE=PLAN/'连续生境.npz'
SURF_TAG='r171_surface'
AGE='场地 · 铺面湿润'
def labeled(tree,kind,label):
    n=tree.nodes.new(kind);n.label=label
    return n
def inputs(t):
    return [a for a in t.nodes if a.type=='OUTPUT_MATERIAL'and a.is_active_output][0].inputs['Surface']
def soil(candidates):
    return next(m for m in candidates if m.get('r17_soft_surface_source','').endswith('背景地表')and '· 缓岸'not in m.name and '· 补草坡'not in m.name)
def active(m):
    a=inputs(m.node_tree)
    return a.links[0].from_node if a.is_linked else None
def pack_image(name,channels):
    if bpy.data.images.get(name):return bpy.data.images[name]
    h,w=channels.shape[:2]
    im=bpy.data.images.new(name,width=w,height=h,alpha=True,float_buffer=False)
    im.alpha_mode='CHANNEL_PACKED';im.colorspace_settings.name='Non-Color'
    im.pixels.foreach_set(np.ascontiguousarray(channels[::-1],dtype='f').ravel()/255.)
    im.pack();im['r171_source']=digest(FILE)
    return im
def load_scan(label,kind):
    k='R17.1 · '+label+' / '+kind
    if result:=bpy.data.images.get(k):return result
    record=next(v for v in read(ASSET/'扫描资源署名及指纹.json') if v['asset']==label and v['role']==kind)
    assert digest(ASSET/record['file'])==record['sha256'] and record['license']=='CC0'
    im=bpy.data.images.load(str(ASSET/record['file']));im.name=k;im['license']='CC0'
    im['r171_source']=record['source_page'];im['r171_input_digest']=record['sha256']
    im.colorspace_settings.name=('sRGB'if kind=='diff'else'Non-Color')
    im.pack()
    return im
def sample(t,im,coord):
    q=labeled(t,'ShaderNodeTexImage',im.name)
    q.image=im;q.interpolation='Linear';q.extension='REPEAT'
    e.assign(t,q.inputs[0],coord)
    return q
def varying(t,x,lo,hi):return e.rv(t,x,hi-lo,lo)
def vector_lerp(t,fac,a,b):
    return e.vector(t,'ADD',e.scale(t,a,e.inv(t,fac)),e.scale(t,b,fac))
def controlled(t,prop):
    g=labeled(t,'ShaderNodeValue','地表试显湿润度')
    g.outputs[0].default_value=.13
    d=g.outputs[0].driver_add('default_value').driver;d.type='SCRIPTED'
    v=d.variables.new();v.name='wet';v.type='CONTEXT_PROP';q=v.targets[0]
    q.context_property='ACTIVE_SCENE';q.data_path='["'+prop+'"]';q.use_fallback_value=True;q.fallback_value=.13
    d.expression='min(max(wet,0.0),1.0)'
    return g.outputs[0]
def physical(color,tx,im,origin,dim):
    name='R17.1 · 场地使用与修缮 / '+tx
    if t:=bpy.data.node_groups.get(name):return t
    t=e.group(name,[('实际表层','NodeSocketShader'),('土草范围','NodeSocketFloat')],[('现底色','NodeSocketColor'),('原粗糙','NodeSocketFloat'),('原凹凸','NodeSocketVector')])
    inputs=labeled(t,'NodeGroupInput','已核对原铺装')
    p=e.pos(t)
    uv=e.vector(t,'MULTIPLY',e.vector(t,'SUBTRACT',p,(*origin,0.)),(1./dim[0],1./dim[1],0.))
    cell=sample(t,im,uv);cell.extension='EXTEND'
    green,shadow,litter=e.rgb(t,cell.outputs[0]);repair=cell.outputs['Alpha']
    local=e.noise(t,p,.48,4.5);aggregate=e.noise(t,p,36.,4.1);grains=e.noise(t,p,118.5,2.1)
    mantle=e.fade(t,e.plus(t,e.rv(t,litter,.77),e.rv(t,local,.53)),.38,.93)
    # Patch frequencies in metres. Rotate a second sampling of the same CC0 material
    # so streaks do not tile alongside the long avenue.
    kind='asphalt_01'if tx=='bitumen'else'concrete_floor_03'
    factor=1./(2.47 if kind=='asphalt_01'else 3.18)
    local_axis=e.scale(t,p,factor)
    rot=labeled(t,'ShaderNodeVectorRotate','第二方向细骨料');rot.rotation_type='Z_AXIS'
    e.assign(t,rot.inputs[0],e.scale(t,local_axis,.653));rot.inputs['Angle'].default_value=.719
    imd=load_scan(kind,'diff')
    old=sample(t,imd,local_axis).outputs[0];alt=sample(t,imd,rot.outputs[0]).outputs[0]
    tonal=e.mix(t,e.fade(t,local,.24,.76),old,alt)
    mean=(.102,.081,.063) if tx=='bitumen'else(.279,.204,.148)
    powers={'granitic':.27,'weathered':.38,'bitumen':.67,'clay':.38,'unassigned':.43,'binder':.42}
    absorb=powers[tx]
    balanced=e.vector(t,'MULTIPLY',tonal,tuple(1./v for v in mean))
    balanced=e.vector(t,'MINIMUM',balanced,(1.53,1.53,1.53))
    base=e.vector(t,'MULTIPLY',inputs.outputs[0],e.mix(t,absorb,(1.,1.,1.,1.),balanced))
    damp=controlled(t,AGE)
    wet=e.clamp(t,e.plus(t,e.times(t,damp,varying(t,shadow,.72,1.43)),e.rv(t,mantle,.24)))
    # Limit the apparent wetness when under trees. Clay joints can darken more than dense stone.
    weather=e.plus(t,e.rv(t,mantle,-.13,1.018),e.rv(t,wet,-.35 if tx=='bitumen' else -.24))
    scuff=e.rv(t,repair,.102,.938)
    base=e.scale(t,base,e.times(t,weather,scuff))
    # Fine albedo variation, not noise painted over the input maps.
    color=e.scale(t,base,e.rv(t,aggregate,.138,.935))
    texture_rough=sample(t,load_scan(kind,'rough'),local_axis).outputs[0]
    rough=e.plus(t,e.rv(t,inputs.outputs[1],.78),e.rv(t,texture_rough,.22))
    rough=e.clamp(t,e.plus(t,rough,e.rv(t,wet,-.286,.016)))
    nm=labeled(t,'ShaderNodeNormalMap','实物细纹 · OpenGL')
    nm.space='WORLD';nm.inputs['Strength'].default_value=.44 if tx=='bitumen'else .255
    e.assign(t,nm.inputs['Color'],sample(t,load_scan(kind,'nor_gl'),local_axis).outputs[0])
    normal=e.vector(t,'NORMALIZE',vector_lerp(t,.265,inputs.outputs[2],nm.outputs[0]))
    bump=labeled(t,'ShaderNodeBump','磨耗骨料和水迹边线')
    e.assign(t,bump.inputs['Normal'],normal);e.assign(t,bump.inputs['Height'],e.plus(t,grains,e.rv(t,aggregate,.38)))
    bump.inputs['Strength'].default_value=.23;bump.inputs['Distance'].default_value=.0018 if tx!='bitumen'else .0031
    bs=e.bsdf(t,color,rough,bump.outputs['Normal'])
    bs.inputs['Specular IOR Level'].default_value=.213;bs.inputs['Coat Weight'].default_value=.0
    e.assign(t,bs.inputs['Coat Weight'],e.times(t,e.rv(t,wet,.125),e.fade(t,local,.34,.62)))
    bs.inputs['Coat Roughness'].default_value=.32
    patch=e.fade(t,e.plus(t,green,e.plus(t,e.rv(t,aggregate,.23,-.115),e.rv(t,local,.25,-.125))),.25,.72)
    end=labeled(t,'NodeGroupOutput','分配')
    e.assign(t,end.inputs[0],bs.outputs[0]);e.assign(t,end.inputs[1],patch)
    e.tidy(t)
    return t
def socket(s):
    return s.links[0].from_socket if s.is_linked else None
def yard(m,group,basecolor,rough=None,grass=None,preserve=False):
    tree=m.node_tree
    if tree is None:m.use_nodes=True;tree=m.node_tree
    terminal=inputs(tree);p=active(m)
    if preserve and p.type!='BSDF_PRINCIPLED':return False
    s=labeled(tree,'ShaderNodeGroup','PBR · 实物纹理与使用变化');s.node_tree=group
    s.location=(625.,85.)
    geo=labeled(tree,'ShaderNodeNewGeometry','世界法线');geo.location=(430.,-135.)
    if preserve:
        for idx,target in enumerate(('Base Color','Roughness','Normal')):
            feed=socket(p.inputs[target])
            if feed is not None:e.assign(tree,s.inputs[idx],feed)
            elif idx==2:e.assign(tree,s.inputs[idx],geo.outputs['Normal'])
            else:s.inputs[idx].default_value=p.inputs[target].default_value
    else:
        s.inputs[0].default_value=(*basecolor,1.)
        s.inputs[1].default_value=rough;e.assign(tree,s.inputs[2],geo.outputs['Normal'])
        m.diffuse_color=(*basecolor,1.)
    result=s.outputs[0]
    if grass:
        gr=labeled(tree,'ShaderNodeGroup','场地软接边');gr.node_tree=grass;gr.location=(633.,-100.)
        bt=labeled(tree,'ShaderNodeMixShader','生境场控制脚边过渡');bt.location=(898.,66.)
        for t,i in zip([s.outputs[1],s.outputs[0],gr.outputs[0]],(0,1,2)):e.assign(tree,bt.inputs[i],t)
        result=bt.outputs[0]
    e.assign(tree,terminal,result)
    terminal.node.location=(1125.,68.)
    return True
def block(mat,roof):
    # Existing 198 contextual masses retain their geometry; no fake openings or claimed storeys.
    mat.use_nodes=True;t=mat.node_tree;t.nodes.clear()
    pos=e.pos(t);noise=e.noise(t,pos,.75,3.5);grain=e.noise(t,pos,17.,2.8)
    pick=labeled(t,'ShaderNodeObjectInfo','周边体量逐座明度').outputs['Random']
    dark=(.10,.15,.143,1.)if roof else(.245,.165,.127,1.)
    pale=(.28,.276,.256,1.)if roof else(.466,.416,.343,1.)
    base=e.mix(t,pick,dark,pale)
    col=e.scale(t,base,e.plus(t,e.rv(t,noise,.158,.87),e.rv(t,grain,.097)))
    surface=e.bsdf(t,col,.78);surface.inputs['Specular IOR Level'].default_value=.23
    end=labeled(t,'ShaderNodeOutputMaterial','低对比参考');e.assign(t,end.inputs[0],surface.outputs[0])
    mat.diffuse_color=tuple((x+y)*.5 for x,y in zip(dark,pale));e.tidy(t)
def soil_link(m):
    surf=next(n for n in m.node_tree.nodes if n.type=='GROUP' and n.node_tree and '土、腐叶与草底' in n.node_tree.name)
    e.assign(m.node_tree,inputs(m.node_tree),surf.outputs[0])
    return surf.node_tree
def apply(scene,include_roads=True):
    if scene.get(SURF_TAG):
        return {'passed':True,'operation':'retained'}
    # Image values at the margin come from the closest supported soils and canopy context.
    src=read(VER/'生境与地表材质判据.json')
    assert src['map']==digest(FILE) and src['pixels_after_zero_fallback']==0
    d=np.load(FILE);h,w=d['habitat'].shape[:2];px=float(d['px'])
    ori=(float(d['upper'][0]),float(d['upper'][1])-h*px)
    habitat=pack_image('R17.1 · 校园软地连续场',d['habitat'])
    wear=pack_image('R17.1 · 出入口与铺面接边',d['context'])
    inputs0=[];rewired=0
    for n in list(bpy.data.node_groups):
        if n.type!='SHADER':continue
        for node in n.nodes:
            if node.type=='TEX_IMAGE'and node.image and node.image.name.startswith('R17 · 地表水分和树荫'):
                node.image=habitat;node.extension='EXTEND';rewired+=1
    assert rewired>0,'no habitat image'
    candidates=set()
    for obj in scene.objects:
        if obj.type=='MESH' and not obj.hide_render:
            for slot in obj.material_slots:
                if slot.material:candidates.add(slot.material)
    primary=soil(candidates);ground=soil_link(primary)
    fixed=[];skip=[];usage=Counter();groups={}
    all_white=read(VER/'现有地面材料审计.json')['mat']
    def stock(family):
        if family not in groups:groups[family]=physical(None,family,wear,ori,(w*px,h*px))
        return groups[family]
    for m in sorted(candidates,key=lambda a:a.name):
        if m.library or m.get(SURF_TAG):continue
        name=m.name;kind=m.get('r17_road_family','')
        if m.get('r17_soft_surface_source'):
            soil_link(m);purpose='verified_soft'
        elif name in all_white and all_white[name]['status']=='unpainted':
            if name in ('白模体量','白模屋面'):
                block(m,name=='白模屋面');purpose='massing_support'
            elif name=='全校 · 运动场':skip.append(name);continue
            elif any(x in name for x in ['R02 · #a3af90','岸边白模','参考岸线','地表过渡','干侧地形过渡']):
                m.use_nodes=True;tree=m.node_tree
                g=labeled(tree,'ShaderNodeGroup','保留真实软岸');g.node_tree=ground
                e.assign(tree,inputs(tree),g.outputs[0]);purpose='soft_bank'
            elif any(x in name for x in ('paving',' court')):
                yard(m,stock('granitic'),(.285,.26,.219),.66);purpose='apron'
            else:
                hsh=hashlib.sha256(name.encode('utf-8')).digest()
                tone=(hsh[2]/255.-.50)*.05
                yard(m,stock('unassigned'),(.235+tone,.224+tone,.196+tone),.717,ground)
                purpose='mixed_ground_inferred'
        elif include_roads and kind and not kind.startswith(('water','bank','slab','edge')) and kind not in ['drain_metal','stone_joint','landing_joint','math_walk']:
            role='bitumen' if kind in ('asphalt','vehicle','vehicle_partition') else 'granitic' if 'granite'in kind or 'stone' in kind else 'clay'if 'brick'in kind else 'weathered'
            if not yard(m,stock(role),None,preserve=True):continue
            purpose='road_'+role
        else:continue
        m[SURF_TAG]=purpose
        usage[purpose]+=1;fixed.append([name,purpose])
    scene[SURF_TAG]=src['map']
    return dict(passed=True,usage=usage,matched=fixed,external_specialists=skip,graph_image_replacements=rewired,field_hash=src['map'])
def review(scene):
    mat=set(slot.material for o in scene.objects if o.type=='MESH' and not o.hide_render for slot in o.material_slots if slot.material)
    names=read(VER/'现有地面材料审计.json')['mat'];problems=[];registered=Counter();other=[]
    for m in mat:
        field=m.get(SURF_TAG)
        if m.get('r17_soft_surface_source') and (field!='verified_soft'or active(m).type!='GROUP'):problems.append([m.name,'fallback branch active'])
        if field:
            registered[field]+=1
            if not inputs(m.node_tree).is_linked:problems.append([m.name,'empty output'])
        elif m.name in names and names[m.name]['status']=='unpainted'and m.name!='全校 · 运动场':
            if graph_info(m)['status']=='unpainted':problems.append([m.name,'unpainted support'])
    im=[i.name for i in bpy.data.images if i.name.startswith('R17.1 · ') and i.packed_file]
    return dict(passed=not problems and registered['verified_soft']>=1 and len(im)>=2,usage=registered,problems=problems,packed=im)
if __name__=='__main__':
    p=ROOT/'道路/园东湖东岸/工作/园东湖E07实际地表小范围.blend'
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    c=apply(bpy.context.scene)
    bpy.context.preferences.filepaths.save_version=0
    out=TEMP/'园东湖地面改进.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(out),load_ui=False,use_scripts=False)
    result=review(bpy.context.scene);write(VER/'东湖地表小核.json',dict(pass1=c,reopen=result))
    print('check',result,flush=True)
    assert result['passed']
