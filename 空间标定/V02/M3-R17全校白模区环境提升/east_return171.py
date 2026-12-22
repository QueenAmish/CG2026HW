"""Natural-grade transition, real individual hand-laid coping and a second, low wooded row at YD Lake.
The front retaining line is behind the current wet verge. All dimensions remain an inferred display solution.
"""
from pathlib import Path
import sys,math,json,hashlib,numpy as np
import bpy,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from north_io17 import get_xyz
from ground17 import pull
import sward171
import east_litter171 as grit
ZONE=ROOT/'道路/园东湖西北岸承托'
BOT=ROOT/'园林/园东湖对岸近水线'
sys.path.insert(0,str(BOT))
import east_farshore171 as plants
RECORD=ZONE/'园东湖岸顶转折与横断面.json'
FILE=ZONE/'园东湖后岸实面提取.npz'
INPUT=BOT/'对岸实面与树脚.json'
TAG='r171_yd_retreat_shoulder'
TITLE='R17.1 · 园东湖西北岸 · 低石堤与后坡'
ID='R171/YD/UPPER/'
LAYER='r171_east_far_shore_surface'
SOURCE='园东湖 2026 校方片段和 2021、2024 斜视对读 · 保留 R03 与先前实面'
ADD=ZONE/'低石肩与背坡独立回读.json'
TEST=ZONE/'园东湖西北岸小库.blend'
SHELL='园东湖 · 近湿石与露料'
def visible(s):return s.collection.children.get(TITLE)
def mesh(name,vertices,faces,slots,codes=None,smooth=0):
    m=bpy.data.meshes.new(name)
    m.from_pydata([tuple(x)for x in vertices],[],faces.tolist()if isinstance(faces,np.ndarray)else faces)
    for t in slots:m.materials.append(t)
    if codes is not None:m.polygons.foreach_set('material_index',np.ascontiguousarray(codes,'i'))
    m.update()
    assert not m.validate(),name
    if smooth:
        shade=(np.arange(len(m.polygons))<smooth)
        m.polygons.foreach_set('use_smooth',shade);m.update()
    return m
def seal(m):
    obj=bmesh.new();obj.from_mesh(m)
    assert not any(not e.is_manifold for e in obj.edges),m.name
    bmesh.ops.recalc_face_normals(obj,faces=list(obj.faces));obj.to_mesh(m);obj.free();m.update()
def stone(kind):
    name=SHELL+' · '+kind
    m=bpy.data.materials.get(name)
    if m:return m
    palette={'灰黄':(.311,.275,.218),'灰白':(.366,.346,.291),'潮灰':(.187,.171,.142),'退缝':(.126,.125,.099),'青砾':(.215,.231,.206)}
    c=np.array(palette[kind]);m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*c,1.)
    m['evidence_state']='inferred';m['source_display']='同址石岸轮廓，材料细部为推定'
    tree=m.node_tree;tree.nodes.clear()
    def node(t,x,y,label):
        v=tree.nodes.new(t);v.location=(x,y);v.label=label;return v
    def use(node,key,value):
        if isinstance(value,bpy.types.NodeSocket):tree.links.new(value,node.inputs[key])
        else:node.inputs[key].default_value=value
    def op(code,a,b,x,y,lab=''):
        t=node('ShaderNodeMath',x,y,lab);t.operation=code;use(t,0,a);use(t,1,b);return t.outputs[0]
    def mix(color,one,two,x,y,lab):
        t=node('ShaderNodeMixRGB',x,y,lab);use(t,0,color);use(t,1,one);use(t,2,two);return t.outputs[0]
    def noise(a,y):
        n=node('ShaderNodeTexNoise',-1060,y,'米制石面纹理');use(n,'Vector',p);use(n,'Scale',a);use(n,'Detail',4.2)
        use(n,'Roughness',.71);return n.outputs['Fac']
    def remap(a,minx,maxx,l,h,x,y):
        t=node('ShaderNodeMapRange',x,y,'近水潮痕与侵蚀');t.clamp=True;t.interpolation_type='SMOOTHERSTEP'
        for j,v in enumerate((a,minx,maxx,l,h)):use(t,j,v)
        return t.outputs[0]
    p=node('ShaderNodeNewGeometry',-1310,490,'世界米制坐标').outputs['Position']
    xyz=node('ShaderNodeSeparateXYZ',-1070,679,'高程');use(xyz,0,p)
    grain=noise(119.,-411);sand=noise(11.2,-87);moss=noise(.94,252)
    residual=op('SUBTRACT',sand,.52,-811,217)
    level=op('ADD',xyz.outputs[2],op('MULTIPLY',residual,.119,-578,257),-374,448)
    wet=remap(level,16.01,16.405,.96,.037,-148,390)
    pigment=mix(sand,tuple(c*.68)+(1.,),tuple(c*1.35)+(1.,),-704,-69,'沉积、花灰')
    variation=op('ADD',moss,op('MULTIPLY',residual,.38,-600,105),-378,153)
    patch=remap(variation,.53,.76,.0,.79,-131,130)
    stain=mix(op('MULTIPLY',wet,patch,89,215),pigment,(.061,.080,.036,1.),334,82,'苔土薄层')
    dark=op('MULTIPLY',wet,.42,97,-56)
    tone=mix(dark,stain,(.053,.050,.034,1.),549,118,'水汽暗带')
    bump=node('ShaderNodeBump',195,-183,'小骨料法线');use(bump,'Height',grain);use(bump,'Strength',.41);use(bump,'Distance',.0032)
    rough=node('ShaderNodeBump',411,-190,'表面凹陷');use(rough,'Normal',bump.outputs['Normal']);use(rough,'Height',sand);use(rough,'Strength',.20);use(rough,'Distance',.0092)
    shd=node('ShaderNodeBsdfPrincipled',790,150,'老岸石材')
    use(shd,'Base Color',tone);use(shd,'Normal',rough.outputs[0])
    use(shd,'Roughness',op('SUBTRACT',.82,op('MULTIPLY',wet,.26,190,440),510,406));use(shd,'Specular IOR Level',.249)
    output=node('ShaderNodeOutputMaterial',1080,171,'实面');use(output,0,shd.outputs[0])
    return m
def put(g,m,k,mode):
    ob=bpy.data.objects.new(m.name,m);g.objects.link(ob)
    ob['component_id']=ID+k;ob['display_state']='inferred_shoreline_test'
    ob['geometry_revision']='R171-YD-03';ob['source_record_id']=SOURCE
    if mode:ob[LAYER]=mode
    ob['role']='vegetation_emitter'if not mode else 'shore_surface'
    return ob
def stretch(count):
    faces=[tuple(reversed(range(4)))]
    for j in range(count-1):
        for i in range(4):
            a=j*4+i;b=j*4+(i+1)%4
            faces.append((a,b,b+4,a+4))
    faces.append(tuple(range(4*(count-1),4*count)))
    return faces
def segment(data,ruler,x):
    vals=np.asarray(data)
    if vals.ndim==1:return np.interp(x,ruler,vals)
    return np.stack([np.interp(x,ruler,v)for v in vals.T],axis=-1)
def blocks(g,d):
    rng=np.random.default_rng(291177)
    r=d['ruler'];lo=float(r[int(d['left'])]);hi=float(r[int(d['right'])])
    pts=d['path'];n=d['norm'];v=d['wall_top'];foot=d['foot']
    total=0
    for level,name in enumerate(['潮湿条石','旧岸上排','磨圆压顶']):
        a=lo;vs=[];fs=[];mats=[];count=0
        while a<hi-1.e-5:
            span=rng.uniform(.326,.946) if level<2 else rng.uniform(.62,1.441)
            b=min(a+span,hi)
            if hi-b<.255:b=hi
            reach=.5*rng.uniform(.0068,.0162)
            x=np.linspace(a+reach,b-reach,max(3,math.ceil((b-a)/.234)+1))
            normal=segment(n,r,x);normal/=np.linalg.norm(normal,axis=1)[:,None]
            core=segment(pts,r,x);top=segment(v,r,x)
            z=segment(foot,r,x)
            sep=top-.23+.011*np.sin(x*1.96)+.006*np.cos(x*.61)
            if level==0:
                front=-.150+rng.uniform(-.016,.011);back=-.04
                upper=sep-.0036;lower=np.minimum(z+.034,upper-.07)
            elif level==1:
                front=-.157+rng.uniform(-.009,.009);back=-.049
                upper=top-.092;lower=sep+.0033
            else:
                front=-.183+rng.uniform(-.009,.008);back=.193+rng.uniform(-.009,.013)
                upper=top+rng.uniform(-.002,.003);lower=top-.083
            # Six-sided volumes, following the surveyed plan and the common backing.
            offset=front+.003*np.cos(x*4.81)+.0013*np.sin(x*10.7)
            fa=core+normal*offset[:,None];rear=core+normal*back
            elements=np.stack([np.c_[fa,lower],np.c_[rear,lower],np.c_[rear,upper-.002],np.c_[fa,upper]],axis=1)
            old=len(vs);vs.extend(elements.reshape(-1,3).tolist())
            chunk=[tuple(i+old for i in f)for f in stretch(len(x))];fs.extend(chunk)
            pick=rng.choice([[0,2,3,2,0],[0,1,3,0,0],[0,1,1,3,1]][level])
            mats.extend([int(pick)]*len(chunk));count+=1;a=b
        obj=mesh('园东湖西北岸 · '+name,vs,fs,[stone(t)for t in ['灰黄','灰白','潮灰','青砾']],mats)
        seal(obj);o=put(g,obj,'STONE/'+str(level),'stone')
        bevel=o.modifiers.new('磨损倒角 · 实体留缝','BEVEL')
        bevel.width=.0059 if level<2 else .0104;bevel.segments=3;bevel.limit_method='ANGLE';bevel.angle_limit=.41
        bevel.harden_normals=True
        o['pieces']=count;total+=count
    return total
def create(s):
    existing=visible(s)
    if existing:return verify(s)
    d=np.load(FILE)
    spec=read(RECORD);assert spec['geometry']==digest(FILE)
    g=bpy.data.collections.new(TITLE);s.collection.children.link(g);g[TAG]=spec['geometry']
    top=d['top'];bot=d['bottom'];n=len(top);tri=d['faces'];rim=d['rim']
    # Weld the real top and blind underside around the entire outer ring.
    side=[[int(a),int(a+n),int(b+n),int(b)]for a,b in zip(rim,np.roll(rim,-1))]
    body=np.vstack([top,bot]);faces=tri.tolist()+(tri[:,::-1]+n).tolist()+side
    earth=next(o for o in s.objects if cid(o)=='CAMPUS/TERRAIN/2/-1/0')
    mat=next(slot.material for slot in earth.material_slots if slot.material and '土草过渡'in slot.material.name and '背景地表'in slot.material.name)
    coat=mesh('园东湖 · 原坡内隐收边',body,faces,[mat],smooth=len(tri))
    seal(coat);soil=put(g,coat,'BAY','soil')
    soil['contact_sha']=spec['raw_mesh'];soil['slope_identity']='实际米制承托，保留既有石脚，两端与后沿隐入原草地'
    back=d['backing'];seat=mesh('园东湖 · 堤内垫层与阴缝',back.reshape(-1,3),stretch(len(back)),[stone('退缝')]);seal(seat)
    put(g,seat,'MORTAR','stone')
    g['bonded_stones']=blocks(g,d)
    grit.build(g)
    # Sling the existing blade/duff graph over the actual slope only where it has replaced the old support.
    origin=next((o for o in s.objects if cid(o)==sward171.PREFIX+'DISPERSION'),None)
    if origin:
        ix=tri[d['emission']]
        h=top[ix]
        suitable=(np.min(np.arange(len(top))[ix]%spec['cross'],axis=1)>=3)
        ix=ix[suitable];h=h[suitable]
        cc,lookup=np.unique(ix.ravel(),return_inverse=True)
        cover=mesh('园东湖 · 贴坡低茬与腐叶投点',top[cc],lookup.reshape(-1,3),[])
        rc=np.max(np.linalg.norm(h-h.mean(1,keepdims=True),axis=2),axis=1)
        for tag,vals in [('plot_radius_m',rc),('plot_growth',np.full(len(rc),.734)),('plot_wetness',np.full(len(rc),.73))]:
            attr=cover.attributes.new(tag,'FLOAT','FACE')
            attr.data.foreach_set('value',np.asarray(vals,'f').ravel())
        cover.update()
        field=put(g,cover,'TURF',None)
        field.modifiers.new('调用原场地叶片和腐殖层','NODES').node_group=origin.modifiers[0].node_group
        # Short blades leave the masonry edge clear. This shoulder is dry beyond the original wet toe.
        along=cc//spec['cross']
        clear=np.linalg.norm(top[cc,:2]-d['path'][along],axis=1)-.223
        clear=np.maximum(0,clear-.048*np.sin(.72*d['ruler'][along])-.023*np.cos(2.51*d['ruler'][along]))
        grit.graph(field,cover,clear)
        field['surface_guides']=ID+'BAY'
    s.view_layers[0].update()
    return verify(s)
def rays(obj,dg):
    live=obj.evaluated_get(dg);m=live.data;m.calc_loop_triangles()
    return BVHTree.FromPolygons(get_xyz(live),pull(m.loop_triangles,'vertices','i',3),all_triangles=True)
def verify(s):
    g=visible(s);data=np.load(FILE)
    assert g and g.get(TAG)==digest(FILE)
    objs={cid(o)[len(ID):]:o for o in g.objects}
    soil=objs['BAY']
    s.view_layers[0].update();dg=bpy.context.evaluated_depsgraph_get()
    earth=rays(soil,dg);crest=rays(objs['STONE/2'],dg);base=rays(objs['MORTAR'],dg)
    h=read(RECORD);probe=0;errors=[];foot=0
    exact=float(np.max(abs(get_xyz(soil)[:len(data['top'])]-data['top'])))
    assert exact<.000055
    # Use triangle interiors for ray tests. The entire boundary is checked by 1:1 vertex identity.
    top=data['top'];f=data['faces'];cross_count=h['cross']-1
    count=(len(top)//h['cross']-1)*cross_count
    for q in h['transverse_sections']:
        j=min(q['near_station'],len(top)//h['cross']-2)
        for block in (0,count):
            for tri in f[block+j*cross_count:block+(j+1)*cross_count]:
                x,y,z=top[tri].mean(0)
                a=earth.ray_cast((x,y,23.),(0.,0.,-1.),14.)[0]
                assert a is not None
                errors.append(abs(a.z-z));probe+=1
    assert probe==len(h['transverse_sections'])*cross_count*2
    # Confirm actual, separately bevelled stones sit against their continuous support.
    cap=objs['STONE/2'];tt=get_xyz(cap).reshape(-1,4,3)
    start=tt.mean(1)
    spacing=np.linalg.norm(np.diff(start[:,:2],axis=0),axis=1)
    join_at=np.flatnonzero(spacing>.035)
    # Every segment between two real sections is supported, including the first and last of each block.
    for pos in (start[join_at]+start[join_at+1])*.5:
        hit=base.ray_cast((*pos[:2],19.),(0.,0.,-1.),7.)[0]
        front=crest.ray_cast((*pos[:2],19.),(0.,0.,-1.),7.)[0]
        if hit is None or front is None or not .027<front.z-hit.z<.080:
            if sum(q>.01 for q in errors)<3:print('CAP at',pos,'top',front,'seat',hit,flush=True)
            errors.append(1.);continue
        foot+=1
    tip=objs.get('TURF');hidden=None
    if tip: hidden=len(tip.evaluated_get(dg).data.polygons)
    soil_source=any(num.get('r171_surface')=='verified_soft' for num in soil.data.materials)
    count=sum(o.get('pieces',0)for o in g.objects)
    passed=max(errors,default=1.)<.00035 and count==g['bonded_stones'] and foot>90 and hidden in [0,None]and soil_source
    natural=grit.checks(s,g)
    return dict(passed=bool(passed and natural['passed']),clear_ground=natural,width_checks=probe,profile_max_error_m=max(errors,default=0.),support_hits=foot,
        cap_samples=len(join_at),boundary_vertex_delta_m=exact,attached_pieces=count,actual_soil_shared=soil_source,visible_support_polygons=hidden,
        original_water_z_m=h['water_level_m'],unchanged_plan_source=h['reference'])
def joined(s,check=False):
    bank=verify(s)if check else create(s)
    assert bank['passed'],bank
    fauna=plants.review(s)if check else plants.apply(s)
    assert fauna['passed'],str(fauna)[:567]
    return dict(passed=True,bank=bank,growth=fauna)
def unit():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    src=read(INPUT);raw=sorted({m['object']for k,m in src['sources'].items()})
    with bpy.data.libraries.load(str(SURF),link=True)as(a,load):
        load.objects=raw
        load.collections=[sward171.GROUP]
    for o in load.objects:
        if o:s.collection.objects.link(o)
    s.collection.children.link(load.collections[0])
    cam=bpy.data.objects.new('非渲染 · 近岸实测机位',bpy.data.cameras.new('横断面'));cam.location=(510.,-67.,17.95);s.collection.objects.link(cam);s.camera=cam
    s.view_layers[0].update()
    bank=create(s);print('ramp',bank,flush=True)
    assert bank['passed'],bank
    join=joined(s);print('plants',str(join['growth'])[:255],flush=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(TEST),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(TEST),load_ui=False,use_scripts=False)
    after=joined(bpy.context.scene,True)
    write(ADD,dict(passed=True,initial=join,reopened=after,sha256=digest(TEST),source=digest(SURF),plan=digest(FILE)))
    print('verified',after,flush=True)
if __name__=='__main__':unit()
