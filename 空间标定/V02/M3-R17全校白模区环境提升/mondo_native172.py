"""The Magang Hall bed, in metres. Real tapered leaf meshes, no cards, no hand-painted ground.
Each patch derives from a family of shoots on short rhizomes, growing along the actual grade."""
import sys,math,numpy as np,bpy,time,json,hashlib
from pathlib import Path
from mathutils import Matrix,Vector,Euler
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library172 import *
from verge172 import nodes as point_nodes
from north_io17 import get_xyz
from ground17 import pull
from collections import Counter
CROP=PLAN/'马岗堂南庭/地生层.npz'
SLED=VER/'南庭麦冬形态与植床.json'
ASSET=EXPORT/'马岗堂南庭麦冬.blend'
BANK='R17.2 · 马岗堂南庭 · 细带形麦冬'
PROOF2=VER/'麦冬原位实网复验.json'
META=EXPORT/'构件定位/麦冬根点.npz'
TEX='R172 · 马岗庭地被关联场'
TONE='sysu_mondo_color'
FLAG='R172/MAGANG/OPHIOPOGON'
TIME=VER/'南庭实网生长档案.json'
if 'nursery'in sys.argv:
    CROP=PLAN/'马岗堂南庭/丛生对照.npz';SLED=CROP.with_suffix('.json')
    ASSET=EXPORT/'庭前叶片内部试验.blend';TIME=CROP.with_name('丛生档案.json')
    META=CROP.with_name('丛生锚点.npz')
def source_shaders():
    m=bpy.data.materials.new('南院麦冬 · 宽窄叶脉和柔透叶背')
    m.use_nodes=True;m.diffuse_color=(*sRGB('718760'),1.);m.roughness=.772
    tree=m.node_tree;link=tree.links.new
    princ=tree.nodes.get('Principled BSDF');princ.location=(272,236)
    out=tree.nodes.get('Material Output');out.location=(861,149)
    def node(k,x,y,title):
        n=tree.nodes.new('ShaderNode'+k);n.location=(x,y);n.label=title;return n
    c=node('Attribute',-779,113,'每片叶从基部到叶尖的色阶');c.attribute_name=TONE
    link(c.outputs['Color'],princ.inputs['Base Color'])
    princ.inputs['Roughness'].default_value=.727;princ.inputs['Specular IOR Level'].default_value=.194
    princ.inputs['IOR'].default_value=1.38;princ.inputs['Sheen Weight'].default_value=.061
    b=node('BsdfTranslucent',303,-436,'逆光时叶缘轻透')
    link(c.outputs['Color'],b.inputs['Color'])
    mix=node('MixShader',625,98,'薄叶两面')
    mix.inputs[0].default_value=.231
    link(princ.outputs[0],mix.inputs[1]);link(b.outputs[0],mix.inputs[2]);link(mix.outputs[0],out.inputs[0])
    return m
def blade_bank(seed,shade):
    # Endpoint and tangent directions are interpolated in angle space, giving continuous arclength.
    rng=np.random.default_rng(271991+31*seed)
    parts=int(rng.integers(3,5));n=int(rng.integers(38,54));levels=15
    shape=np.arange(n);t=np.linspace(0,1,levels)[None,:]
    offset=rng.uniform(-math.pi,math.pi,parts)
    radius=rng.uniform(.006,.035,parts);centres=np.c_[np.cos(offset),np.sin(offset)]*radius[:,None]
    heads=rng.uniform(-math.pi,math.pi,parts)
    using=rng.integers(0,parts,n)
    rosettes=centres[using]+rng.normal(0,.0062,(n,2))
    young=rng.beta(1.81,2.23,n)[:,None]
    old=(rng.random(n)[:,None]<(0.026+shade*.005))
    dry=old |(rng.random(n)[:,None]<.069)
    # Different leaf ages. Inner leaves are short and steep. Outer blades arc to the ground.
    baseangle=rng.uniform(1.16,1.449,(n,1))+.082*young
    baseangle=np.where(old,baseangle*.72,baseangle)
    tipangle=-1.59+young*1.88+rng.uniform(-.26,.125,(n,1))
    tipangle=np.where(old,-1.055+rng.uniform(-.21,.17,(n,1)),tipangle)
    length=np.clip(rng.uniform(.276,.441,(n,1))*(1.12-.41*young),.187,.439)
    curve=(.94+.64*young)+rng.uniform(-.165,.21,(n,1))
    theta=baseangle+(tipangle-baseangle)*np.power(t,curve)
    az=(heads[using]+(shape%2)*math.pi+rng.normal(.0,.89,n))[:,None]
    yaw=az+t*rng.uniform(-.46,.46,(n,1))+np.sin(2*math.pi*t)*rng.uniform(-.055,.055,(n,1))
    tan=np.stack((np.cos(yaw)*np.cos(theta),np.sin(yaw)*np.cos(theta),np.sin(theta)),axis=-1)
    vel=(tan[:,1:]+tan[:,:-1])*(.5/(levels-1))*length[:,:,None]
    p=np.concatenate([np.zeros((n,1,3)),np.cumsum(vel,axis=1)],axis=1)
    p[:,:,:2]+=rosettes[:,None,:];p[:,:,2]-=.0085
    # No corkscrew flips along the arch. Both halves meet on the midrib.
    p[:,:,2]+=np.maximum(.012-p[:,-1:,2],0.)*t**2
    x=np.stack((-np.sin(yaw),np.cos(yaw),np.zeros_like(yaw)),axis=2)
    normal=np.cross(tan,x)
    beta=rng.uniform(-.22,.22,(n,1))+t*rng.uniform(-.94,.94,(n,1))
    cos=np.cos(beta)[:,:,None];sin=np.sin(beta)[:,:,None]
    side=x*cos+normal*sin;up=normal*cos-x*sin
    widths=rng.uniform(.00203,.00349,(n,1))
    w=.5*widths*(.84+.16*np.sin(math.pi*t**.59))*(1.-.988*t**7.3)
    dw=w[:,:,None]
    vein=up*dw*(.11+.106*np.sin(math.pi*t)[:,:,None])
    xy=np.stack([p-side*dw+vein,p,p+side*dw+vein],axis=2).reshape(-1,3)
    off=np.arange(n*levels*3).reshape(n,levels,3)[:,:-1,:2].reshape(-1)
    faces=np.stack([off,off+3,off+4,off+1],1)
    # Pale blueish leaf edges in shade, bleached tips on a few older leaves.
    colors=['536543','6d7d56','86946a','a7b483']
    base=np.asarray(sRGB(colors[shade]))
    col=base[None,:]*rng.uniform(.65,1.23,(n,1))*rng.uniform([.89,.93,.94],[1.12,1.08,1.13],(n,3))
    # A few ageing sheaths and drought-coloured margins among the deep-green foliage.
    bright=(rng.random((n,1))<.128)&~old
    col=np.where(bright,col*.58+.42*np.asarray(sRGB('b4bf95')),col)
    col=np.where(old,np.array(sRGB('937d53'))*rng.uniform(.65,1.18,(n,1)),col)
    height=np.clip((t*5.5)**.86,0.,1.)
    value=(.355+.605*height+.135*t)
    leaf=col[:,None,:]*value[:,:,None]
    changed=np.clip((t-rng.uniform(.65,1.095,(n,1)))*5.,.0,1.)*dry
    leaf=leaf*(1.-changed[:,:,None])+np.array(sRGB('b79962'))[None,None,:]*changed[:,:,None]
    leaf=leaf[:,:,None,:]*np.array([1.23,.823,1.104])[None,None,:,None]
    count=len(xy);rgba=np.ones((count,4),'f');rgba[:,:3]=leaf.reshape(-1,3)
    return xy.astype('f'),faces.astype('i'),rgba,dict(leaves=n,arc=length[:,0].tolist(),width=widths[:,0].tolist(),
            radius=np.linalg.norm(xy[:,:2],axis=1).max(),minimum_tip=float(p[:,-1,2].min()),high=float(p[:,:,2].max()))
def packed_mask(img):
    h,w=img.shape[:2]
    m=bpy.data.images.new(TEX,width=w,height=h,alpha=True,float_buffer=False)
    m.colorspace_settings.name='Non-Color';m.alpha_mode='CHANNEL_PACKED'
    m.pixels.foreach_set(np.ascontiguousarray(img,'f').ravel());m.update();m.pack()
    m['metric_field']=True
    return m
def soil(maps,ref):
    g=bpy.data.node_groups.new('R172 · 麦冬、卷叶与表土','ShaderNodeTree')
    g.interface.new_socket(name='Surface',in_out='OUTPUT',socket_type='NodeSocketShader')
    g.interface.new_socket(name='Coverage',in_out='OUTPUT',socket_type='NodeSocketFloat')
    def node(t,x,y,title):
        m=g.nodes.new(t);m.location=(x,y);m.label=title;return m
    link=g.links.new
    def connect(a,b):
        if hasattr(a,'bl_idname'):link(a,b)
        else:b.default_value=a
    def mf(k,a,b,x,y):
        m=node('ShaderNodeMath',x,y,'冠层共用密度');m.operation=k
        connect(a,m.inputs[0]);connect(b,m.inputs[1]);return m.outputs[0]
    def tint(k,t,a,b,x,y,name):
        m=node('ShaderNodeMixRGB',x,y,name);m.blend_type=k
        connect(t,m.inputs[0]);connect(a,m.inputs[1]);connect(b,m.inputs[2]);return m.outputs['Color']
    dst=node('NodeGroupOutput',1467,298,'场地渐变和有效范围')
    pos=node('ShaderNodeNewGeometry',-2000,120,'校园实面坐标').outputs['Position']
    combine=node('ShaderNodeCombineXYZ',-955,421,'与植株的分布场对齐')
    xy=ref['basis'];c=np.array(xy['ground_basis']);axis=np.asarray(xy['axis'])
    for i,(q,v,length)in enumerate(zip(axis,(16.,2.),(32.,30.))):
        proj=node('ShaderNodeVectorMath',-1734,499-215*i,'原位正交投影 '+str(i+1));proj.operation='DOT_PRODUCT'
        link(pos,proj.inputs[0]);proj.inputs[1].default_value=(*q/length,0.)
        uv=mf('ADD',proj.outputs['Value'],(v-q@c)/length,-1398,499-215*i)
        link(uv,combine.inputs[i])
    img=node('ShaderNodeTexImage',-680,477,'草土统一遮罩');img.image=maps;img.extension='CLIP';img.interpolation='Linear'
    link(combine.outputs[0],img.inputs[0])
    rgb=node('ShaderNodeSeparateColor',-398,440,'范围、鲜活覆盖、季相')
    link(img.outputs[0],rgb.inputs[0])
    nodule=node('ShaderNodeTexNoise',-808,-47,'腐殖与碎土起伏');nodule.inputs['Scale'].default_value=42.;nodule.inputs['Detail'].default_value=3.3
    link(pos,nodule.inputs['Vector'])
    sc=node('ShaderNodeVectorMath',-1478,-71,'米制土样');sc.operation='SCALE'
    sc.inputs['Scale'].default_value=.704;link(pos,sc.inputs[0])
    tex={}
    for j,(key,space)in enumerate([('Diffuse','sRGB'),('Displacement','Non-Color'),('Rough','Non-Color')]):
        path=ROOT/'材质/地表补查'/('park_dirt_'+key+'.jpg')
        m=bpy.data.images.load(str(path),check_existing=True);m.colorspace_settings.name=space;m.pack()
        t=node('ShaderNodeTexImage',-1139,-401-333*j,'土层扫描 · '+key);t.image=m;t.projection='FLAT';t.extension='REPEAT'
        link(sc.outputs[0],t.inputs[0]);tex[key]=t.outputs[0]
    mk=lambda h:(*sRGB(h),1.)
    brown=tint('MIX',img.outputs['Alpha'],mk('524937'),mk('af8976'),-128,-245,'湿土到落叶干土')
    dirt=tint('MULTIPLY',.64,brown,tex['Diffuse'],146,-231,'细沙与根际颗粒')
    base=tint('MIX',rgb.outputs[2],mk('3e4931'),mk('6c6d46'),14,108,'底层草色')
    sec=tint('MULTIPLY',.53,base,tex['Diffuse'],259,180,'枯草与针叶下的表土')
    density=mf('MULTIPLY',rgb.outputs[1],.902,4,456)
    merged=tint('MIX',density,dirt,sec,566,196,'根与叶之间的腐殖过渡')
    relief=tint('MIX',.156,tex['Displacement'],nodule.outputs[0],183,-646,'土壤压实程度')
    bump=node('ShaderNodeBump',524,-407,'不抬升地表的微观起伏')
    bump.inputs['Strength'].default_value=.76;bump.inputs['Distance'].default_value=.0075;link(relief,bump.inputs['Height'])
    bs=node('ShaderNodeBsdfPrincipled',934,117,'低反射壤土')
    bs.inputs['Specular IOR Level'].default_value=.168
    rough=mf('MULTIPLY',tex['Rough'],.245,300,-896);value=mf('ADD',rough,.69,591,-883)
    link(value,bs.inputs['Roughness']);link(merged,bs.inputs['Base Color']);link(bump.outputs[0],bs.inputs['Normal'])
    link(bs.outputs[0],dst.inputs[0]);link(rgb.outputs[0],dst.inputs[1])
    return g
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;properties(s)
    plant=source_shaders()
    record=read(SLED);assert digest(CROP)==record['source']
    data=np.load(CROP);r=packed_mask(data['glass']);g=soil(r,record)
    c=bpy.data.collections.new(BANK);s.collection.children.link(c)
    bank=bpy.data.collections.new('南庭麦冬 · 26 类长势与 4 个叶色层级')
    profiles=[]
    for j in range(26):
        for shade in range(4):
            v,f,co,stats=blade_bank(j,shade)
            label=f'麦冬 · {j:02d} · {shade+1}'
            m=mesh(label,v,f,np.zeros(len(f),'i'),[plant])
            a=m.color_attributes.new(name=TONE,type='FLOAT_COLOR',domain='POINT');a.data.foreach_set('color',co.ravel())
            m.polygons.foreach_set('use_smooth',np.ones(len(f),'?'))
            ob=bpy.data.objects.new(label,m);bank.objects.link(ob)
            ob['role']='botanical_form';ob['sample_key']=4*j+shade;ob['forms']=stats['leaves']
            profiles.append(stats)
    pos=data['world'];size=data['gain'];count=len(pos)
    slope=data['slope'];turn=data['angle']
    # Align to the local ground, retain a small upright tropism.
    rot=np.empty((count,3),'f')
    for i,((x,y),ang)in enumerate(zip(slope,turn)):
        tilt=Vector((0.,0.,1.)).rotation_difference(Vector((-x*.88,-y*.88,1.)).normalized())
        rot[i]=(tilt@Euler((0.,0.,float(ang))).to_quaternion()).to_euler('XYZ')[:]
    scale=np.column_stack([size,size,data['height']]).astype('f')
    m=bpy.data.meshes.new('南庭单株锚点 · 原生坐标与母面')
    m.vertices.add(count);m.vertices.foreach_set('co',pos.ravel())
    for nm,typ,arr in [('r172_form','INT',data['tag']),('r172_pose','FLOAT_VECTOR',rot),('r172_size','FLOAT_VECTOR',scale),('r172_tin','INT',data['source'][:,0]),('r172_tin_face','INT',data['source'][:,1])]:
        m.attributes.new(nm,typ,'POINT').data.foreach_set('value' if typ=='INT'else'vector',np.ascontiguousarray(arr,dtype='i'if typ=='INT'else'f').ravel())
    m.update()
    o=bpy.data.objects.new('马岗堂庭前 · 麦冬根丛',m);c.objects.link(o)
    node=point_nodes(bank);o.modifiers.new('基生窄叶与折光','NODES').node_group=node
    o['r172_soil_group']=g
    fill_attributes(o,dict(component_id=FLAG,role='landscape_clump',controls='ophiopogon',evidence='inferred_by_same_site_image',
          source=record['source'],version='R17.2',origin_guard=BASE_SHA172,tree_inventory=False,real_leaf_scale_m=True))
    data_profile={k:data[k]for k in ['world','tag','gain','height','source','angle','slope','extent']}
    np.savez_compressed(META,**data_profile)
    s.view_layers[0].update()
    source_names=[b.name for b in bank.objects]
    assert len(source_names)==104
    save(s,ASSET)
    width=np.array([[np.min(q['width']),np.max(q['width'])]for q in profiles])
    ref=dict(shoots=count,root_map=digest(META),source=digest(CROP),asset_sha=digest(ASSET),families=len(profiles),
        above_count=int(np.sum([profiles[i]['leaves']for i in data['tag']])),anchor_order=hashlib.sha256(pos.tobytes()).hexdigest(),
        narrow_leaf_range_mm=(np.array([width.min(),width.max()])*1000).tolist(),shape='按弧长分段的实网窄叶，两侧叶面共用中脉，横向尺寸随成丛长势缩放。生境共用同一张米制密度与地表遮罩。')
    write(PROOF2,ref);print('ready',ref['shoots'],ref['above_count'],ASSET.stat().st_size,flush=True)
def confirm(live):
    q=read(PROOF2);assert digest(META)==q['root_map'] and digest(ASSET)==q['asset_sha']
    o=next(t for t in live.collection.children[BANK].all_objects if cid(t)==FLAG)
    p=get_xyz(o);expected=np.load(META)
    assert np.array_equal(p.astype('f'),expected['world'])
    assert len(p)==q['shoots']and o['r172_soil_group']
    dn=o.modifiers[0].node_group
    variants=next(n.inputs['Collection'].default_value for n in dn.nodes if n.bl_idname=='GeometryNodeCollectionInfo')
    assert len(variants.objects)==104
    checks=[]
    for j,ob in enumerate(variants.objects):
        assert ob['sample_key']==j
        assert len(ob.data.vertices)==45*ob['forms'] and len(ob.data.polygons)==28*ob['forms']
        if j%4==0:
            v=pull(ob.data.vertices,'co','f',3).reshape(-1,15,3,3)
            checks.append(np.linalg.norm(v[:,5,0]-v[:,5,2],axis=1))
    return dict(passed=True,instances=len(p),leaf_count=q['above_count'],bank=len(variants.objects),native_median_mm=float(np.median(np.concatenate(checks))*1000),id=q['asset_sha'])
def install(s):
    from director17 import import_groups
    import_groups(s,ASSET,[BANK])
    o=next(t for t in s.collection.children[BANK].all_objects if cid(t)==FLAG)
    soilgroup=o['r172_soil_group']
    applied={}
    for item in list(s.objects):
        if not cid(item)in ('CAMPUS/TERRAIN/0/0/0','CAMPUS/TERRAIN/1/0/0'):continue
        assert not item.library and item.data
        for i,slot in enumerate(item.material_slots):
            base=slot.material
            if not base or not any(key in base.name for key in ('校园土草过渡','背景地表','草坪和绿地')):continue
            if base.name not in applied:
                m=base.copy();m.name='南庭土草 · '+base.name[-28:]
                tree=m.node_tree;out=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL'and n.is_active_output)
                prior=out.inputs['Surface'].links[0].from_socket
                n=tree.nodes.new('ShaderNodeGroup');n.node_tree=soilgroup;n.location=(out.location.x+65,out.location.y-338)
                mix=tree.nodes.new('ShaderNodeMixShader');mix.location=(out.location.x+355,out.location.y)
                out.location.x+=647
                tree.links.new(prior,mix.inputs[1]);tree.links.new(n.outputs[0],mix.inputs[2]);tree.links.new(n.outputs[1],mix.inputs[0])
                tree.links.new(mix.outputs[0],out.inputs['Surface'])
                m['r172_mondo']=True;m['base_signature']=base.name
                applied[base.name]=m
            slot.link='OBJECT';slot.material=applied[base.name]
    assert applied
    # A real surface field also fades the previous mowing layer, including the worn patch.
    import sward_edges171
    grass=sward_edges171.host(s)
    graph=grass.modifiers[0].node_group
    assert not graph.library
    pos=graph.nodes.new('GeometryNodeInputPosition');pos.location=(-4060,-4120)
    split=graph.nodes.new('ShaderNodeCombineXYZ');split.location=(-3360,-4100)
    for j,(dx,dy,length,off)in enumerate([(.9824485992570304,-.18653350856588402,32.,16.),(-.18653350856588402,-.9824485992570304,30.,2.)]):
        comp=graph.nodes.new('ShaderNodeVectorMath');comp.operation='DOT_PRODUCT'
        comp.location=(-3910,-4100-j*193)
        graph.links.new(pos.outputs[0],comp.inputs[0])
        comp.inputs[1].default_value=(dx/length,dy/length,0)
        bias=graph.nodes.new('ShaderNodeMath');bias.operation='ADD';bias.location=(-3625,-4100-j*193)
        graph.links.new(comp.outputs['Value'],bias.inputs[0]);bias.inputs[1].default_value=(off-dx*269.65981820359-dy*186.52760125598)/length
        graph.links.new(bias.outputs[0],split.inputs[j])
    tex=graph.nodes.new('GeometryNodeImageTexture');tex.extension='CLIP';tex.location=(-3092,-4100)
    tex.inputs['Image'].default_value=next(n.image for n in soilgroup.nodes if n.type=='TEX_IMAGE'and n.image and n.image.name.startswith(TEX))
    graph.links.new(split.outputs[0],tex.inputs['Vector'])
    rgb=graph.nodes.new('ShaderNodeSeparateXYZ');rgb.location=(-2826,-4100)
    graph.links.new(tex.outputs['Color'],rgb.inputs[0])
    use=graph.nodes.new('ShaderNodeMath');use.operation='LESS_THAN';use.inputs[1].default_value=.82;use.location=(-2562,-4100)
    graph.links.new(rgb.outputs[0],use.inputs[0])
    for j,inst in enumerate([n for n in graph.nodes if n.bl_idname=='GeometryNodeInstanceOnPoints']):
        slot=inst.inputs['Selection']
        mul=graph.nodes.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.location=(-2315,-4100-j*180)
        graph.links.new(slot.links[0].from_socket,mul.inputs[0]);graph.links.new(use.outputs[0],mul.inputs[1])
        graph.links.new(mul.outputs[0],slot)
    graph['r172_mondo_bed']=digest(CROP)
    return verify(s)
def verify(s):
    stamp=confirm(s)
    hits=[cid(o)for o in s.objects if o.type=='MESH'and cid(o).startswith('CAMPUS/TERRAIN/') and any(t.material and t.material.get('r172_mondo')for t in o.material_slots)]
    assert 'CAMPUS/TERRAIN/1/0/0'in hits
    stamp['linked_soil']=sorted(hits)
    return stamp
if __name__=='__main__':
    if 'make'in sys.argv:build()
    elif 'stage'in sys.argv:
        bpy.ops.wm.open_mainfile(filepath=str(TEMP/'学校接合172试验.blend'),load_ui=False,use_scripts=False)
        print('linked controls',install(bpy.context.scene))
    else:
        bpy.ops.wm.open_mainfile(filepath=str(ASSET),load_ui=False,use_scripts=False)
        report=confirm(bpy.context.scene);print('verified',report)
