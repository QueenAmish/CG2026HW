"""Read the same two saved worlds for the white certificate and the 2:1 film keyframes."""
from pathlib import Path
import sys,time,math
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
import bpy,bmesh
from mathutils import Vector
from align536 import *
import surface536,lens536 as view
rig=load('宣传片机位与对焦.json')
shots={}
def add(name,e,a,lens=34,sz=(1072,660),ortho=0.,indoor=False,cut=None,sun=None,colour=False,spp=6,area=''):
    shots[name]=dict(eye=e,aim=a,lens=lens,size=sz,ortho=ortho,indoor=indoor,cut=cut,sun=sun,colour=colour,samples=spp,area=area)
def key(name,row,area):
    add(name,uv(*row['eye']),uv(*row['aim']),row['lens_mm'],(1280,640),indoor=True,colour=True,spp=10,area=area)
for i,frames in enumerate(([1,67,144],[1,144])):
    for frame in frames:key(('optics'if not i else'stairs')+'_%03d'%frame,rig['shots'][i]['frames'][frame-1],'optics'if not i else'hall')
key('slit_close',rig['insert_mask'],'optics')
add('optics_room',(6.52,-2.823,20.59),(11.591,-5.886,20.239),30,(1280,640),indoor=True,colour=True,spp=10,area='optics')
add('north',(0,16,26.917),(0,0,26.917),sz=(1504,656),ortho=63.82,sun=(13.,38.,28.))
add('south',(0,-19,26.917),(0,0,26.917),sz=(1504,656),ortho=63.82,sun=(-16.,-36.,28.))
add('east',(34,0,26.917),(0,0,26.917),sz=(1036,904),ortho=25.87,sun=(35.,15.,31.))
add('west',(-34,0,26.917),(0,0,26.917),sz=(1036,904),ortho=25.87,sun=(-35.,-12.,28.))
add('top',(0,0,91.),(0,0,20.),sz=(1568,665),ortho=63.6,sun=(-17.,-12.,34.))
add('exterior',(21.,65.36,28.7),(-.73,.03,25.811),33,(1512,840),sun=(24.,35.,21.))
add('south_fit',(0.,-75.11,34.008),(0.,0.,28.028),36,(1476,738),sun=(-9.,-27.,28.),colour=True,spp=7)
add('north_fit',(-.31,43.85,25.77),(.0,.0,26.01),19.93,(1384,692),sun=(-22.,32.,21.),colour=True,spp=7)
add('roof',(-28.,-53.,65.),(-1.,-.8,28.943),32,(1436,820),sun=(-21.,-28.,37.))
add('corner_SE',(33.58,-16.63,28.852),(20.717,-6.99,26.286),28,sun=(21.,-30.,26.))
add('corner_NW',(-33.17,19.63,24.478),(-21.39,7.353,25.494),29,sun=(-24.,21.,28.))
add('wall_site',(-28.53,13.76,18.721),(-23.34,7.649,18.944),35,sun=(-19.,29.,21.))
add('wall_site_east',(30.23,-11.02,18.82),(24.38,-7.558,19.093),36,sun=(18.,-21.,22.))
add('entry',(-3.69,20.077,18.738),(.008,8.448,20.356),34,sun=(-21.,26.,18.))
add('entry_east',(36.117,5.53,19.609),(27.23,0.,19.681),34,sun=(22.,24.,29.))
add('entry_west',(-36.829,-5.957,19.142),(-27.462,.113,19.237),34,sun=(-23.,-16.,18.))
add('gable',(4.113,-20.846,33.439),(0.,-6.324,32.067),36,sun=(19.,-25.,14.))
add('eaves',(-8.243,-11.537,21.216),(-12.953,-8.468,22.643),31,sun=(-12.,-32.,18.))
add('section',(0.,-52.,34.216),(0.,1.525,25.76),sz=(1624,785),ortho=61.874,indoor=True,cut=(1,.211,-1),sun=(3.,-22.,21.))
add('stair_section',(-48.,.0,32.171),(-.79,.0,25.357),sz=(1094,920),ortho=27.569,indoor=True,cut=(0,-.428,-1),sun=(-34.,8.,21.))
for level,z in LEVELS.items():
    add('floor_'+level,(0.,0.,96.),(.0,0.,z),sz=(1668,698),ortho=62.761,indoor=True,cut=(2,z+1.738,1),sun=(-6.,-10.,34.))
add('interior',(-.004,1.764,20.567),(0.,-5.227,21.424),21,indoor=True,area='hall',spp=8)
add('landing',(2.654,-6.879,22.369),(.945,-3.863,21.888),24,indoor=True,area='hall',spp=8)
add('attic',(-.13,1.728,32.826),(.0,-5.287,31.978),19,indoor=True,area='attic',spp=8)
add('microscope',(8.149,-3.928,20.688),(9.562,-5.943,20.248),36,indoor=True,area='optics',spp=9)
add('208',(-24.564,-2.614,24.659),(-16.491,-5.288,24.451),25,indoor=True,area='208')
add('312',(16.572,-3.036,28.862),(5.145,-5.092,28.577),27,indoor=True,area='312')
add('joint_turn',(2.393,-6.364,22.552),(1.586,-5.379,21.867),42,indoor=True,area='hall')
add('joint_back',(.398,-4.617,22.511),(1.557,-5.241,21.879),43,indoor=True,area='hall')
add('joint_rail',(2.048,-.726,32.551),(1.254,-1.561,32.068),41,indoor=True,area='attic')
add('joint_mic',(-17.991,-4.221,24.348),(-18.832,-4.615,23.985),39,indoor=True,area='208')
add('joint_side',(29.746,-2.827,19.344),(28.523,-1.119,19.329),42,sun=(29.,-17.,23.))
add('joint_turn_back',(.441,-4.524,22.493),(1.574,-5.281,21.898),46,indoor=True,area='hall')
add('joint_mic_back',(-19.433,-5.795,24.317),(-18.827,-4.874,24.039),45,indoor=True,area='208')
add('window_lock',(.732,-5.944,21.96),(0.,-7.976,21.696),57,indoor=True,area='hall')
add('instrument_side',(12.377,-5.246,20.449),(11.836,-5.895,20.238),42,sz=(1088,544),indoor=True,area='optics',colour=True)
for name,settings in shots.items():
    if name.startswith(('optics','stairs_','slit_','instrument_')):
        settings['samples']=6
    elif name.startswith(('joint_', 'window_', 'landing','208','312')):
        settings['size']=(912,568);settings['samples']=5
    elif name in ('north','south','top','west','east','exterior','section','stair_section')or name.startswith('floor_'):
        settings['size']=[round(x*.902)for x in settings['size']];settings['samples']=5
    elif name not in ('south_fit','north_fit'):
        settings['samples']=5

def lights(s,name,opt):
    indoor=opt['indoor'];clr=opt['colour'];area=opt['area']
    sun=opt['sun']or(9.,-29.,26.)
    view.lamp(s,(sun[0],sun[1],sun[2]+18.),(0.,0.,18.),2.817 if clr else 2.396,.119,
              (1.,.902,.786)if clr else(1.,.979,.956),'SUN')
    if indoor and not opt['cut']:
        if area=='optics':
            box=[(10.138,-4.11,22.404,191,2.723),(13.452,-6.421,22.476,108,1.962),(5.977,-3.506,21.92,116,2.14)]
        elif area=='hall':
            box=[(-.556,.432,22.403,156,2.163),(1.729,-4.303,25.179,152,2.911),(-2.211,-6.391,24.769,121,2.446),(0.,-2.199,29.026,87,2.867)]
        elif area=='attic':
            box=[(0.,-1.212,33.764,112,2.266),(1.31,-4.953,32.317,107,1.852),(-1.861,-6.228,31.662,52,1.51)]
        elif area=='208':box=[(x,-4.831,26.436,189,2.61)for x in [-23.,-19.,-15.]]
        elif area=='312':box=[(x,-5.048,30.544,182,2.459)for x in [5.4,9.8,14.3]]
        else:box=[]
        for x,y,z,e,w in box:view.lamp(s,(x,y,z),(x,y,z-1.),e,w,(1.,.954,.874)if clr else(1.,.996,.989))
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=(.096 if clr else -.13)+(.298 if indoor and not opt['cut']else 0.)
    s.world.node_tree.nodes['Background'].inputs[1].default_value=.548 if clr else .466
    if clr and indoor:
        s.cycles.max_bounces=6;s.cycles.diffuse_bounces=3;s.cycles.transmission_bounces=5
        s.cycles.glossy_bounces=3
    elif indoor:s.cycles.max_bounces=4;s.cycles.diffuse_bounces=3

cachefile=None
def render(name,draft=False):
    global cachefile
    begin=time.monotonic();opt=shots[name];clr=opt['colour'];file='scene.blend'if clr else'model.blend'
    source=sha(HERE/file)
    reload=cachefile!=source or bool(opt['cut'])
    if reload:bpy.ops.wm.open_mainfile(filepath=str(HERE/file),load_ui=False)
    s=bpy.context.scene;view.remove_lights_and_camera(s)
    for o in list(s.objects):
        if o.name.startswith('diagnostic vertical section at public grade'):bpy.data.objects.remove(o,do_unlink=True)
    cachefile=None if opt['cut']else source
    if clr and reload:
        with bpy.data.libraries.load(str(HERE/'model.blend'),link=False)as (raw,target):target.collections=['536_public_reference']
        ref=target.collections[0];s.collection.children.link(ref)
        for o in ref.all_objects:
            for m in set(o.data.materials):
                if m:surface536.install(m,m.name[6:].split('.00')[0],True)
    bpy.context.view_layer.update()
    if opt['cut']:clip(s,opt['cut'])
    if name in ('west','east','south','north'):side_grade(s,name)
    view.settings(s,3 if draft else opt['samples'],clr);lights(s,name,opt)
    s.render.use_persistent_data=not bool(opt['cut'])
    size=tuple(round(v*.51)for v in opt['size'])if draft else opt['size']
    eye=view.seteye(s,name,opt['eye'],opt['aim'],opt['lens'],opt['ortho'],size,up=True if name=='top'or name.startswith('floor_')else None)
    eye.data.clip_start=.012;eye.data.sensor_fit='HORIZONTAL'
    folder=HERE/('私有取证/试视' if draft else'visual');folder.mkdir(parents=True,exist_ok=True)
    out=folder/(name+'.png');view.paint(s,out)
    if not draft:
        doc=HERE/'保存版视图.json'
        index=load(doc)if doc.exists()else{}
        assert source==sha(HERE/file)
        index[name]=dict(**opt,eye_world=xyz(*opt['eye']),target_world=xyz(*opt['aim']),source=file,mesh_file_sha256=source,
             image_sha256=sha(out),duration_s=round(time.monotonic()-begin,2))
        write(doc,index)
    print('rendered',name,round(time.monotonic()-begin,2),flush=True)
def run():
    args=sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else[]
    keys=[v for v in args if v in shots]or list(shots)
    for k in keys:render(k,'--draft'in args)

def clip(s,opts):
    axis,at,sign=opts
    # True cut of the read-back mesh, with cap faces on the section line. Private, never saved.
    u=Vector((math.cos(ALPHA),math.sin(ALPHA),0.));v=Vector((-math.sin(ALPHA),math.cos(ALPHA),0.))
    normal=[u,v,Vector((0,0,1))][axis]*sign
    plane=Vector(xyz(0.,0.,0.))+normal*at*sign
    graphite=bpy.data.materials.new('cut');graphite.diffuse_color=(.153,.161,.171,1)
    graphite.use_nodes=True
    graphite.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=graphite.diffuse_color
    for o in list(s.objects):
        if o.type!='MESH' or (not o.get('component_id')and (axis==2 or not o.get('source_sha256'))):continue
        mat=o.matrix_world;coords=[normal.dot(mat@Vector(x)-plane) for x in o.bound_box]
        if max(coords)<=.000001:continue
        if min(coords)>=-.000001:o.hide_render=True;continue
        bm=bmesh.new();bm.from_mesh(o.data)
        co=mat.inverted()@plane;no=mat.to_3x3().transposed()@normal
        res=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],dist=.000005,
                                 plane_co=co,plane_no=no,clear_outer=True)
        edges=[e for e in res['geom_cut']if isinstance(e,bmesh.types.BMEdge)and e.is_valid and e.is_boundary]
        if edges and o.get('component_id'):
            idx=len(o.data.materials);o.data.materials.append(graphite)
            f=bmesh.ops.holes_fill(bm,edges=edges,sides=0)
            for face in f['faces']:face.material_index=idx
        bm.to_mesh(o.data);bm.free();o.data.update()

def side_grade(s,name):
    # A side-on orthographic camera otherwise sees beneath the one-sided terrain mesh.
    # Show the vertical soil section sampled on that mesh, well outside each front toe.
    from mathutils.bvhtree import BVHTree
    g=next(o for o in bpy.data.collections['536_public_reference'].all_objects if o.type=='MESH'and o.get('source_sha256'))
    t=BVHTree.FromPolygons([g.matrix_world@v.co for v in g.data.vertices],[p.vertices[:]for p in g.data.polygons])
    along_x=name in ('south','north')
    at={'south':-10.27,'north':10.15,'west':-30.429,'east':29.732}[name]
    vv=[];ff=[]
    for i in range(1251):
        j=(i-625)*(.054 if along_x else .024)
        co=xyz(j,at,21.55) if along_x else xyz(at,j,21.55)
        hit=t.ray_cast(co,(0,0,-1),8.)[0]
        assert hit is not None
        vv.extend([tuple(hit),(hit.x,hit.y,hit.z-6.)])
        if i:
            k=2*i;face=[k-2,k-1,k+1,k]
            ff.append(face[::-1]if name in ('north','east')else face)
    mesh=bpy.data.meshes.new('soil section');mesh.from_pydata(vv,[],ff);mesh.update()
    ob=bpy.data.objects.new('diagnostic vertical section at public grade',mesh);s.collection.objects.link(ob)
    mat=bpy.data.materials.new('section clay');mat.use_nodes=True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.336,.34,.35,1.)
    mesh.materials.append(mat)


if __name__=='__main__':run()
