"""A metered, head-free lawn. Actual curved leaves are instanced only over captured dry terrain.
No camera-facing surfaces. Two complementary bands of blades share the soil's age and shade fields.
"""
from pathlib import Path
import sys,bpy,math,time,numpy as np
from mathutils import Vector
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from metrics17 import mem
from ground17 import pull
from surface171 import pack_image
sys.path[:0]=[str(R16),str(V02/'M3-R15.2北湖岸线与草地精修'),str(R16/'随包工具')]
import sward162
from ecology_r17 import use_r17_field
from tissue171 import leaf_floor
PREFIX='R171/TURF/'
GROUP='R17.1 · 道路林缘与短草层'
HOLDER='R17.1 · 矮茬实际承托'
BODY=PLAN/'原面地被生长域.npz'
INDEXFILE=VER/'低草实面与硬边遮罩.json'
MAP=PLAN/'矮茬控制场.npz'
AREA=PLAN/'连续生境.npz'
IMNAME='R17.1 · 草根通路退让与高矮分布'
# density per square metre, radius (m), complete area, taper range, segments switch
SCALES=[('近处茬尖',147.,.144,7.20,10.3,1),('中近短草',54.,.223,13.7,23.8,0)]
def scatter_library(level,body):
    key,radius,detail=level[0],level[2],level[5]
    group=bpy.data.collections.new('R17.1 · 原株 / '+key)
    mats=[]
    for i in range(6):
        m=sward162.grass_material(i)
        m.name='R17.1 · 短叶 / '+sward162.TYPES[i][0]+' / '+str(detail)
        use_r17_field(m.node_tree,body)
        m['r171_uses_habitat']=body.name
        mats.append(m)
    for herb in range(6):
        for var in range(4):
            # More, smaller seed packets. Spread individual roots without stretching their leaves.
            # This keeps an approximately constant leaf budget and removes visible circular clump edges.
            origin_size=radius*(.471 if detail else .493)
            g=sward162.mesh_kernel('D',origin_size,herb,var+17,detail,mats)
            v=pull(g.vertices,'co','f',3);v[:,2]-=.00240
            vertices=v.reshape(int(g['blades']),15 if detail else 9,3)
            prior=vertices[:,1,:2].copy()
            rng=np.random.default_rng(171661+var*41+herb*357+detail*13)
            seq=np.arange(len(prior))
            # Golden angle placement with independent radial and angular jitter; no central radial tuft.
            direction=seq*2.39996323+rng.uniform(-.45,.45,len(seq))+rng.uniform(0.,math.tau)
            extent=(seq+rng.uniform(.10,.98,len(seq)))/len(seq)
            loc=radius*np.sqrt(extent[:,None])*np.column_stack((np.cos(direction),np.sin(direction)))
            vertices[:,:,:2]+=np.asarray(loc-prior,dtype='f')[:,None,:]
            v[:,2]*=([1.45,1.33,1.09,.90,1.21,1.035]if detail else[1.37,1.26,1.035,.96,1.15,1.01])[herb]
            g["tip_z_p50_mm"]=float(np.median(vertices[:,-2,2])*1000.)
            # Thin out the low stubble and fold old tips back into the stand.
            old=pull(g.attributes['blade_dry'].data,'value','f')
            g.attributes['blade_dry'].data.foreach_set('value',np.minimum(old*.67,.795).astype('f'))
            v[:,:2]*=1.035 if var%2 else .98
            a=g.attributes['blade_colour'];values=pull(a.data,'value','f')
            a.data.foreach_set('value',np.minimum(.995,values*.875+.16).astype('f'))
            g.vertices.foreach_set('co',v.ravel())
            g.update()
            o=bpy.data.objects.new('R171_G%02d_'%(herb*4+var)+key+'_'+sward162.TYPES[herb][0],g)
            o['component_id']=PREFIX+'HABIT/'+str(detail)+'/'+str(herb)+'/'+str(var);o['display_state']='inferred'
            group.objects.link(o)
    return group
def driver():
    target=next(m for m in bpy.data.materials if m.get('r17_soft_surface_source','').endswith('背景地表')and m.get('r171_surface')=='verified_soft')
    top=next(node for node in target.node_tree.nodes if node.type=='OUTPUT_MATERIAL' and node.is_active_output)
    soil=top.inputs[0].links[0].from_node.node_tree
    habitat=next(n.node_tree for n in soil.nodes if n.type=='GROUP' and n.node_tree and '林荫土壤与草叶' in n.node_tree.name)
    return habitat
def as_map():
    v=np.load(MAP)
    image=np.empty((*v['dist'].shape,4),'uint8')
    image[:,:,0]=v['dist'];image[:,:,1:]=v['levels']
    im=pack_image(IMNAME,image);im['r171_source']=digest(MAP)
    h,w=image.shape[:2];x0,y1=v['upper'];step=float(v['px'])
    return im,(float(x0),float(y1-h*step),0.),(1./(w*step),1./(h*step),0.)
def wild_library():
    group=bpy.data.collections.new('R17.1 · 草下腐殖与低生叶实物')
    for kind,label in enumerate(['枯叶','土粒','圆叶','短枝']):
        for i in range(6):
            g=leaf_floor(i,kind)
            o=g.object('R171_F%02d_'%(kind*6+i)+label,None)
            o['component_id']=PREFIX+'DUFF/'+str(kind)+'/'+str(i)
            o.data['blades']=0;o.data['tip_z_p50_mm']=0.
            group.objects.link(o)
    return group
def create_graph(atlas,lib):
    g=bpy.data.node_groups.new('R17.1 · 连续矮茬 / 草皮边缘退让','GeometryNodeTree')
    for mode in ('INPUT','OUTPUT'):g.interface.new_socket(name='Geometry',in_out=mode,socket_type='NodeSocketGeometry')
    def node(kind,label=''):
        n=g.nodes.new(kind);n.label=label;return n
    def link(n,key,s):
        if isinstance(s,bpy.types.NodeSocket):g.links.new(s,n.inputs[key])
        else:n.inputs[key].default_value=s
    def scalar(op,x,y,label=''):
        n=node('ShaderNodeMath',label);n.operation=op;link(n,0,x);link(n,1,y);return n.outputs[0]
    def vec(op,x,y,index=0):
        n=node('ShaderNodeVectorMath');n.operation=op;link(n,0,x);link(n,1,y);return n.outputs[index]
    def attr(name,kind='FLOAT'):
        a=node('GeometryNodeInputNamedAttribute',name);a.data_type=kind;a.inputs['Name'].default_value=name
        return a.outputs['Attribute']
    def smooth(x,a,b,c,d,label=''):
        m=node('ShaderNodeMapRange',label);m.interpolation_type='SMOOTHSTEP';m.clamp=True
        for i,v in enumerate([x,a,b,c,d]):link(m,i,v)
        return m.outputs[0]
    def random(seed,a=0.,b=1.):
        n=node('FunctionNodeRandomValue');n.data_type='FLOAT'
        n.inputs[0].default_value=a;n.inputs[1].default_value=b
        n.inputs['Seed'].default_value=seed
        return n.outputs[0]
    def choose(cond,a,b):
        n=node('GeometryNodeSwitch');n.input_type='FLOAT';link(n,'Switch',cond);link(n,'True',a);link(n,'False',b)
        return n.outputs[0]
    def triple(a,b,c):
        k=node('ShaderNodeCombineXYZ')
        for i,v in enumerate((a,b,c)):link(k,i,v)
        return k.outputs[0]
    def plus(a,b):return scalar('ADD',a,b)
    def times(a,b):return scalar('MULTIPLY',a,b)
    def lt(a,b):return scalar('LESS_THAN',a,b)
    def gt(a,b):return scalar('GREATER_THAN',a,b)
    source=node('NodeGroupInput');out=node('NodeGroupOutput')
    cam=node('GeometryNodeInputActiveCamera');caminfo=node('GeometryNodeObjectInfo','活动相机 · 切换机位自动更新')
    caminfo.transform_space='RELATIVE';link(caminfo,'Object',cam.outputs[0])
    p=node('GeometryNodeInputPosition').outputs[0]
    d=vec('DISTANCE',p,caminfo.outputs['Location'],1)
    join=node('GeometryNodeJoinGeometry');link(out,0,join.outputs[0])
    image,origin,divisor=atlas
    tex=node('GeometryNodeImageTexture','有效承托 / 植物偏好 / 细部斑块');tex.interpolation='Linear'
    tex.extension='EXTEND';link(tex,'Image',image)
    link(tex,'Vector',vec('MULTIPLY',vec('SUBTRACT',p,origin),divisor))
    sep=node('ShaderNodeSeparateXYZ');link(sep,0,tex.outputs[0]);clr,shoot,habit=sep.outputs
    width=times(clr,1.6)
    litter=tex.outputs[1]
    radius=attr('plot_radius_m');chance=attr('plot_growth')
    shore=attr('plot_wetness')
    ident=node('GeometryNodeSetID','每块原三角固定随机种子');link(ident,0,source.outputs[0]);link(ident,'ID',node('GeometryNodeInputIndex').outputs[0])
    # Keep the face index stable. Filtering topology before scattering changes leaf seeds
    # even when a pedestrian advances a few cm. Use only the scatter node's selection field.
    for j,(level,catalog)in enumerate(zip(SCALES,lib)):
        label,density,size,near,far,detail=level
        scatter=node('GeometryNodeDistributePointsOnFaces','独立分布 · '+label)
        link(scatter,'Mesh',ident.outputs[0]);link(scatter,'Selection',lt(d,plus(radius,far+.58)))
        link(scatter,'Density',times(density,chance));scatter.inputs['Seed'].default_value=10317+81*j
        use=node('GeometryNodeInstanceOnPoints','弯曲叶簇 / 六种生境 '+label)
        link(use,'Points',scatter.outputs['Points'])
        taper=smooth(d,near,far,1.,.015,'跨距离平滑过渡')
        vigour=times(plus(.26,times(shoot,1.07)),smooth(litter,.22,.89,1.,.63))
        chance2=times(vigour,smooth(width,.034,size+.082,0.,1.))
        eligible=times(lt(random(1591+j),chance2),lt(d,far))
        link(use,'Selection',eligible)
        proto=node('GeometryNodeCollectionInfo',label+' · 24组共同网格')
        link(proto,'Collection',catalog);link(proto,'Separate Children',True);link(proto,'Reset Children',True)
        link(use,'Instance',proto.outputs['Instances']);link(use,'Pick Instance',True)
        # Choose a habit on micro-site evidence. Do not force an even canopy-free lawn under a tree.
        family=choose(gt(habit,random(318+j,.255,.558)),2.,choose(lt(random(888+j),.31),1.,0.))
        family=choose(gt(shore,.4),3.,family)
        family=choose(lt(width,random(5542+j,.27,.65)),4.,family)
        family=choose(lt(shoot,random(82+j,.025,.26)),5.,family)
        index=scalar('FLOOR',plus(times(family,4.),random(256+j,0.,3.9999)),0.)
        link(use,'Instance Index',index)
        rotation=node('FunctionNodeRotateRotation','贴合原台面方向')
        rotation.rotation_space='LOCAL';link(rotation,"Rotation",scatter.outputs["Rotation"])
        spin=node('FunctionNodeEulerToRotation');link(spin,0,triple(0.,0.,random(777+j,-math.pi,math.pi)))
        link(rotation,'Rotate By',spin.outputs[0]);link(use,'Rotation',rotation.outputs[0])
        near_scale=times(times(smooth(width,.039,size+.115,.18,.99),random(991+j,.81,1.12)),smooth(d,far-1.8,far,1.,.015))
        scale=triple(near_scale,times(near_scale,random(901+j,.86,1.15)),
           times(times(taper,smooth(width,.045,.27,.40,1.)),times(random(304+j,.72,1.28),plus(.65,times(shoot,.52)))))
        link(use,'Scale',scale);link(join,0,use.outputs[0])
    chips=wild_library()
    mul=node('GeometryNodeDistributePointsOnFaces','林下枯枝腐叶离散取样')
    link(mul,'Mesh',ident.outputs[0]);link(mul,'Selection',lt(d,plus(radius,16.2)))
    link(mul,'Density',times(35.2,chance));mul.inputs['Seed'].default_value=22027
    form=node('GeometryNodeInstanceOnPoints','落叶、伏生叶、碎屑与细枝')
    link(form,'Points',mul.outputs['Points'])
    proto=node('GeometryNodeCollectionInfo','不使用画片')
    link(proto,'Collection',chips);link(proto,'Separate Children',True);link(proto,'Reset Children',True)
    link(form,'Instance',proto.outputs['Instances']);link(form,'Pick Instance',True)
    sensor=node('ShaderNodeTexNoise','雨滴和养护造成的斑块')
    link(sensor,'Vector',p);sensor.inputs['Scale'].default_value=2.09;sensor.inputs['Detail'].default_value=3.05
    decay=plus(times(.68,litter),times(.39,habit))
    density=times(plus(.027,times(decay,1.35)),smooth(sensor.outputs[0],.23,.70,.075,1.15))
    live=times(times(lt(d,15.65),gt(width,.117)),lt(random(2185),density))
    link(form,'Selection',live)
    var=random(842)
    kind=choose(lt(var,.41),0.,choose(lt(var,.66),1.,choose(lt(var,.91),2.,3.)))
    group=scalar('FLOOR',plus(times(kind,6.),random(645,0.,5.9999)),0.)
    link(form,'Instance Index',group)
    rot=node('FunctionNodeRotateRotation','顺坡随机朝向');rot.rotation_space='LOCAL'
    spin=node('FunctionNodeEulerToRotation')
    link(spin,0,triple(0.,0.,random(610,-math.pi,math.pi)))
    link(rot,'Rotation',mul.outputs['Rotation']);link(rot,'Rotate By',spin.outputs[0])
    link(form,'Rotation',rot.outputs[0])
    decay_taper=smooth(d,10.,15.65,1.,.002)
    sz=times(times(random(727,.565,1.307),decay_taper),smooth(width,.071,.302,.33,1.))
    link(form,'Scale',triple(sz,times(sz,random(666,.84,1.11)),sz))
    link(join,0,form.outputs[0])
    # Deterministic layout by longest dependency path; separate the two bands visibly in the editor.
    depths={}
    def place(n):
        if n in depths:return depths[n]
        inputs_=[ln.from_node for s in n.inputs for ln in s.links]
        depths[n]=max([place(p)+1 for p in inputs_]or[0]);return depths[n]
    per=Counter()
    for nd in list(g.nodes):
        level=place(nd);nd.location=(level*225,-per[level]*268);nd.width=178;per[level]+=1
    return g
def prior_bands(install=False):
    # Overlapping old packets cast dark, repeated circular shadows. Keep the archived scatter
    # and the two accent bands intact. Gate only the old short-lawn selections on this derivative.
    result=[]
    for tree in list(bpy.data.node_groups):
        if tree.bl_idname!='GeometryNodeTree' or tree.library:continue
        for n in list(tree.nodes):
            if n.bl_idname!='GeometryNodeInstanceOnPoints':continue
            sock=n.inputs['Instance']
            if not sock.is_linked:continue
            src=sock.links[0].from_node
            if src.bl_idname!='GeometryNodeCollectionInfo':continue
            obj=src.inputs['Collection'].default_value
            if not obj or ' · 地被层 'not in obj.name:continue
            tag=obj.name.rsplit(' ',1)[-1].split('.')[0]
            live=tag in ('close','middle')
            sel=n.inputs['Selection']
            assert sel.is_linked
            out=sel.links[0].from_socket
            if install and not live and not out.node.get('r171_sward_switch'):
                gate=tree.nodes.new('FunctionNodeBooleanMath');gate.operation='AND'
                gate.inputs[1].default_value=False;gate['r171_sward_switch']=True
                gate.label='旧短草已由实面覆盖 · 复查可开'
                gate.location=(n.location.x-220,n.location.y-120.)
                tree.links.new(out,gate.inputs[0]);tree.links.new(gate.outputs[0],sel)
                out=gate.outputs[0]
            b=out.node
            active=not (b.get('r171_sward_switch') and b.operation=='AND' and not b.inputs[1].default_value and b.inputs[0].is_linked)
            result.append(dict(layer=tag,group=tree.name,live=active,passed=bool(live==active)))
    return result
def apply(s,bounds=None):
    if s.collection.children.get(GROUP):return {'passed':True,'existing':True}
    note=read(INDEXFILE)
    assert note['habitat']==digest(MAP) and note['support']==digest(BODY)
    inherited=prior_bands(True)
    assert inherited and all(item['passed'] for item in inherited),inherited
    im=as_map();common=driver();libraries=[scatter_library(level,common)for level in SCALES]
    ng=create_graph(im,libraries)
    src=np.load(BODY);v=src['vertices'];f=src['faces'];r=src['radius'];w=src['weight'];c=src['classification']
    if bounds is not None:
        p0=v[f].mean(1)
        mask=(p0[:,0]+r>=bounds[0])&(p0[:,0]-r<=bounds[2])&(p0[:,1]+r>=bounds[1])&(p0[:,1]-r<=bounds[3])
        keep,ff=np.unique(f[mask].ravel(),return_inverse=True);f=ff.reshape(-1,3);v=v[keep];r=r[mask];w=w[mask];c=c[mask]
    data=bpy.data.meshes.new('R17.1临种采样域 · 不输出底面')
    data.vertices.add(len(v));data.vertices.foreach_set('co',np.ascontiguousarray(v,dtype='f').ravel())
    data.loops.add(f.size);data.loops.foreach_set('vertex_index',np.ascontiguousarray(f,dtype='i').ravel())
    data.polygons.add(len(f));data.polygons.foreach_set('loop_start',np.arange(len(f),dtype='i')*3);data.update(calc_edges=True)
    for label,vals in [('plot_radius_m',r),('plot_growth',w),('plot_wetness',c==1)]:
        data.attributes.new(label,'FLOAT','FACE').data.foreach_set('value',np.array(vals,'f'))
    data.update()
    o=bpy.data.objects.new(HOLDER,data);o['component_id']=PREFIX+'DISPERSION';o['role']='vegetation_emitter'
    o['r171_actual_soil_sha256']=note['support'];o['r171_source_sha256']=note['scene']
    o['r171_output']='只显示从本地表长出的草茬。采样体与原 TIN 同坐标；无可见覆盖薄面。'
    group=bpy.data.collections.new(GROUP);s.collection.children.link(group);group.objects.link(o)
    o.modifiers.new('实面种植和视距控制','NODES').node_group=ng
    s.view_layers[0].update()
    return {'passed':True,'host_faces':len(f),'host_vertices':len(v),'atlas':im[0].name,'layers':SCALES,'inherited':inherited,
          'prototypes':[dict(name=o.name,vertices=len(o.data.vertices),leaves=o.data.get('blades'))for col in libraries for o in col.objects]}
def survey(s):
    holder=next(o for o in s.objects if o.get('component_id')==PREFIX+'DISPERSION')
    ev=holder.evaluated_get(bpy.context.evaluated_depsgraph_get())
    props=Counter();samples=[];points=[]
    for inst in bpy.context.evaluated_depsgraph_get().object_instances:
        if not inst.is_instance or inst.parent is None or inst.parent.original!=holder:continue
        origin=inst.matrix_world.translation
        points.append(tuple(origin));props[inst.object.original.name]+=1
        if len(samples)<24:samples.append((inst.object.original.name,tuple(origin)))
    xy=np.array(points)
    return dict(geometry_faces=len(ev.data.polygons),counts=props,instances=len(points),sample=samples,
       farthest=float(np.linalg.norm(xy-np.array(s.camera.matrix_world.translation),axis=1).max())if len(xy)else None),xy
def test():
    from white_views17 import cam
    from views17 import steps as raw_views
    from eyes171 import field
    def steps():return field(raw_views())
    sfile=TEMP/read(PLAN/'原地被控制.json')['source_file']
    assert digest(sfile)==read(INDEXFILE)['scene']
    bpy.ops.wm.open_mainfile(filepath=str(sfile),load_ui=False,use_scripts=False)
    s=bpy.context.scene;group=s.collection.children
    body=driver()
    # Keep the actual original mesh and sensor; other layers are only hidden in this private performance fixture.
    for x in list(group):x.hide_viewport=True;x.hide_render=True
    q=steps()['E07'];c=cam(s,'turf-test',q)
    info=apply(s)
    print('built, preview',mem(),flush=True)
    before,xyz=survey(s)
    print('instances before',before['instances'],before['geometry_faces'],before['farthest'],flush=True)
    for co in list(s.collection.children):
        if co.name!=GROUP:s.collection.children.unlink(co)
    for ob in list(s.collection.objects):
        if ob!=c:s.collection.objects.unlink(ob)
    bpy.data.orphans_purge(do_recursive=True);bpy.context.preferences.filepaths.save_version=0
    target=TEMP/'草皮地被测量.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    checks={};cache={};pts={}
    for key in ['E07','W01','H06','L02','C01','H04','L05','E06','D05','S03']:
        if key not in steps():continue
        it=steps()[key];s.camera.location=it['eye'];s.view_layers[0].update()
        echo,xy=survey(s);checks[key]=echo;pts[key]=xy
        print('probe',key,echo['instances'],echo['geometry_faces'],echo['farthest'],mem(),flush=True)
    s.camera.location=steps()['E07']['eye'];s.camera.location.x+=.10;s.view_layers[0].update();_,xy=survey(s)
    def matching(v,eye):
        return set(map(tuple,np.round(v[np.linalg.norm(v-np.array(eye),axis=1)<6.],3)))if len(v)else set()
    a=matching(pts['E07'],q['eye']);b=matching(xy,q['eye']);overlap=len(a&b)/max(1,len(a))
    print('stability',len(a),len(b),round(overlap,4),flush=True)
    report=dict(assembled=info,original=before,from_save=checks,stable_fraction=overlap,control_camera='E07',anchor_shift=.10,sha=digest(target))
    np.savez_compressed(PLAN/'分区低草实根.npz',**pts)
    write(VER/'草茬层实根初查.json',report)
    assert before['instances']>0 and all(x['geometry_faces']==0 for x in checks.values()) and overlap==1.
if __name__=='__main__':test()
