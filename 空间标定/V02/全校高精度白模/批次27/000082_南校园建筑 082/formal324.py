"""Background Blender inspection renderer. Only saved worlds are used. No rebuilt assets."""
from pathlib import Path
import sys,math,json,time
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
import bpy,bmesh
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import views,finishes
from position import HERE,ALPHA,xyz,load,write,sha

P={}
def shot(name,eye,at,lens=35,ortho=0,size=(1300,864),sun=None,inside=False,cut=None,color=False,n=9):
    P[name]=dict(eye=eye,aim=at,lens=lens,ortho=ortho,size=size,sun=sun,inside=inside,cut=cut,color=color,samples=n)

shot('south',(-3.02,-11.8,4.86),(-3.02,0,4.86),ortho=23.41,size=(1620,880),sun=(-12,-27,20))
shot('north',(-3.02,10.,4.86),(-3.02,0,4.86),ortho=23.41,size=(1620,880),sun=(12,24,18))
shot('west',(-17.,.12,4.86),(0.,.12,4.86),ortho=13.25,size=(1230,1140),sun=(-27,-12,20))
shot('east',(12.,.12,4.86),(0.,.12,4.86),ortho=13.25,size=(1230,1140),sun=(27,11,20))
shot('top',(-3.02,0.,28.),(-3.02,0.,0.),ortho=23.78,size=(1660,950),sun=(-23,9,36))
shot('exterior',(-15.2,-25.88,7.54),(-2.36,.0,3.45),37.45,size=(1660,1000),sun=(-20,-23,25),n=12)
shot('roof',(-17.62,-15.04,19.63),(-2.84,.02,4.506),34.52,size=(1536,1008),n=12)
shot('corner_SW',(-16.71,-8.22,4.02),(-10.45,-.92,2.776),35,sun=(-23,-13,17))
shot('corner_NE',(13.46,10.11,6.626),(5.815,2.734,4.55),31,sun=(23,13,19))
shot('wall_site',(-15.72,-4.03,1.36),(-10.46,-1.878,1.039),32,sun=(-12,-25,16))
shot('wall_site_east',(9.678,-7.01,.964),(5.393,-3.55,1.139),34,sun=(16,-24,22))
shot('entry',(2.64,-10.39,1.526),(.0,-3.488,1.885),34,sun=(-9,-24,18))
shot('entry_steps',(-3.956,-12.148,1.318),(-.041,-4.195,1.226),38,sun=(-16,-30,22))
shot('service_entry',(-8.269,10.972,2.21),(-11.621,4.144,1.884),34,sun=(19,28,21))
shot('eaves',(3.132,-9.562,3.055),(-1.075,-3.823,4.534),29,sun=(-20,-20,19))
shot('flue',(-11.545,-5.251,11.581),(-6.32,-.912,8.661),40,sun=(-13,-18,25))
shot('link_roof',(-8.86,6.47,6.71),(-8.082,.714,3.236),33,sun=(-13,25,20))
shot('section',(-2.885,-24.69,9.116),(-2.885,2.535,3.989),ortho=23.45,size=(1728,1024),
    sun=(-6.2,-24.1,22),inside=True,cut=(1,.924,-1),n=12)
shot('section_cross',(-24.87,.0,7.02),(-2.15,.0,4.438),ortho=13.23,size=(1260,1140),
    sun=(-18,-11,21),inside=True,cut=(0,-4.229,-1),n=12)
shot('floor_L1',(-3.02,0.,28.),(-3.02,0.,0.),ortho=23.57,size=(1810,995),sun=(-11,8,38),inside=True,cut=(2,1.802,1),n=12)
shot('floor_L2',(-3.02,0.,28.),(-3.02,0.,0.),ortho=23.57,size=(1810,995),sun=(-11,8,38),inside=True,cut=(2,5.16,1),n=12)
shot('interior',(-2.11,-.195,1.527),(-4.942,-1.513,1.137),22,inside=True,n=18)
shot('room_upstairs',(-2.059,.064,4.821),(-4.78,-1.593,4.384),21,inside=True,n=18)
shot('study',(2.142,.023,1.521),(4.76,-1.628,1.134),22,inside=True,n=18)
shot('stair',(1.153,1.953,1.498),(4.232,2.992,1.878),19,inside=True,n=18)
shot('landing',(1.392,3.128,4.846),(4.376,2.594,2.326),21,inside=True,n=18)
shot('link',(-5.809,1.319,1.402),(-9.276,.742,1.398),21,inside=True,n=18)
shot('kitchen',(-11.842,1.476,2.202),(-9.765,-.377,1.802),21,inside=True,n=18)
shot('dining',(-2.268,2.151,1.426),(-5.106,3.045,1.076),23,inside=True,n=18)
C=load('校史复拍相机.json')
shot('match_1927',C['eye_local'],C['aim_local'],C['lens'],size=C['frame'],color=True,sun=(-33,-8,23),n=16)
shot('PBR_front',(-15.2,-25.88,7.54),(-2.36,.0,3.45),37.45,size=(1660,1000),sun=(-20,-23,25),color=True,n=13)
shot('PBR_parlour',P['interior']['eye'],P['interior']['aim'],22,inside=True,color=True,n=25)
shot('PBR_bedroom',P['room_upstairs']['eye'],P['room_upstairs']['aim'],21,inside=True,color=True,n=25)
shot('washroom',(-.898,2.128,1.482),(-.368,3.408,.91),18,inside=True,n=12)
shot('washhouse',(-12.074,2.158,2.226),(-10.735,3.317,1.758),21,inside=True,n=12)
shot('clock',(-4.371,-1.562,1.525),(-6.645,-.557,1.379),31,inside=True,color=True,n=14)
# Sampling is set per camera. Keep the longer side above 1000 pixels even for details.
for name,p in P.items():
    if name in ('match_1927','exterior','west','floor_L1'):continue
    if name in ('north','south','east','top'):
        p['samples']=7
    elif p['cut']:
        p['size']=tuple(round(.92*x)for x in p['size']);p['samples']=8
    elif p['color']:
        p['size']=tuple(round(.88*x)for x in p['size']);p['samples']=13
    elif p['inside']:
        p['size']=(1160,770);p['samples']=10
    else:
        p['size']=tuple(round(.86*x)for x in p['size']);p['samples']=7

# R2.1 rerenders the whole set. Keep the historical and paired views at their
# original framing and resolution. Use shorter exposures on neutral details.
for name,p in P.items():
    if name in ('match_1927','exterior','interior','floor_L1'):
        p['samples']={'match_1927':12,'exterior':8,'interior':9,'floor_L1':8}[name]
    elif name in ('east','west','north','south','top'):
        p['size']=tuple(round(.863*x)for x in p['size']);p['samples']=6
    elif p['cut']:
        p['size']=tuple(round(.93*x)for x in p['size']);p['samples']=7
    elif p['color']:
        p['samples']=10
    elif p['inside']:
        p['size']=(1056,702);p['samples']=7
    else:p['samples']=6

from spots324 import add as add_joinery_cameras
add_joinery_cameras(shot)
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
        if o.type!='MESH' or not o.get('component_id'):continue
        mat=o.matrix_world;coords=[normal.dot(mat@Vector(x)-plane) for x in o.bound_box]
        if max(coords)<=.000001:continue
        if min(coords)>=-.000001:o.hide_render=True;continue
        bm=bmesh.new();bm.from_mesh(o.data)
        co=mat.inverted()@plane;no=mat.to_3x3().transposed()@normal
        res=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],dist=.000005,
                                 plane_co=co,plane_no=no,clear_outer=True)
        edges=[e for e in res['geom_cut']if isinstance(e,bmesh.types.BMEdge)and e.is_valid and e.is_boundary]
        if edges:
            idx=len(o.data.materials);o.data.materials.append(graphite)
            f=bmesh.ops.holes_fill(bm,edges=edges,sides=0)
            for face in f['faces']:face.material_index=idx
        bm.to_mesh(o.data);bm.free();o.data.update()

def cut_grade(s,name):
    # A side-on orthographic camera otherwise sees beneath the one-sided terrain mesh.
    # Show the vertical soil section sampled on that mesh, well outside each front toe.
    from mathutils.bvhtree import BVHTree
    g=next(o for o in bpy.data.collections['R171_original_context'].all_objects if o.type=='MESH')
    t=BVHTree.FromPolygons([g.matrix_world@v.co for v in g.data.vertices],[p.vertices[:]for p in g.data.polygons])
    along_x=name in ('south','north')
    at={'south':-5.95,'north':5.84,'west':-13.665,'east':7.754}[name]
    vv=[];ff=[]
    for i in range(701):
        j=i*.05-19.
        co=xyz(j,at,2.2) if along_x else xyz(at,j,2.2)
        hit=t.ray_cast(co,(0,0,-1),5.)[0]
        assert hit is not None
        vv.extend([tuple(hit),(hit.x,hit.y,hit.z-3.)])
        if i:
            k=2*i;face=[k-2,k-1,k+1,k]
            ff.append(face[::-1]if name in ('north','east')else face)
    mesh=bpy.data.meshes.new('soil section');mesh.from_pydata(vv,[],ff);mesh.update()
    ob=bpy.data.objects.new('diagnostic vertical section at public grade',mesh);s.collection.objects.link(ob)
    mat=bpy.data.materials.new('section clay');mat.use_nodes=True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.336,.34,.35,1.)
    mesh.materials.append(mat)

def render(name,draft=False,before=False):
    t=time.monotonic()
    opt=P[name];color=opt['color']
    root=HERE/'取证暂存'/'原版R2' if before else HERE
    file='scene.blend' if color else 'model.blend'
    src=root/file;digest=sha(src)
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    s=bpy.context.scene
    views.remove_lights_and_camera(s)
    if color:
        # The final link library intentionally has no terrain. Link only the measured
        # R17.1 neighbourhood copied into the white-model reference collection.
        with bpy.data.libraries.load(str(root/'model.blend'),link=False) as (data,dst):
            dst.collections=['R171_original_context']
        g=dst.collections[0];s.collection.children.link(g)
        for o in g.all_objects:
            for m in set(o.data.materials):
                if m:finishes.install(m,m.name[6:].split('.00')[0],True)
    bpy.context.view_layer.update()
    if opt['cut']:clip(s,opt['cut'])
    if name in ('south','north','west','east'):cut_grade(s,name)
    views.settings(s,3 if draft else opt['samples'],color)
    views.lights(s,opt['inside'],color,opt['sun'])
    s.view_settings.exposure=(.238 if color else -.216)+(.49 if opt['inside'] and not opt['cut']else 0)
    if not color:
        s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.401
        for ob in s.objects:
            if ob.type=='LIGHT' and ob.data.type=='AREA':
                ob.data.energy*=.24 if name in ('joint_faucet','joint_faucet_back','joint_pendant')else .49 if opt['cut']else .68
                if name=='joint_pendant' and abs(ob.location.z-(16.63+2.82))<.021:
                    ob.location=xyz(-3.314,-1.82,3.039)
                    ob.data.size=1.167
            if ob.type=='LIGHT' and ob.data.type=='SUN':ob.data.energy=2.19
        s.view_settings.look='AgX - High Contrast'
    if opt['inside']and not opt['cut']:
        s.cycles.max_bounces=4;s.cycles.diffuse_bounces=3
    size=[round(v*.44)for v in opt['size']]if draft else opt['size']
    cam=views.seteye(s,name,opt['eye'],opt['aim'],opt['lens'],opt['ortho'],size,up=True if name in ('top','floor_L1','floor_L2')else None)
    cam.data.sensor_fit='HORIZONTAL'
    if name=='match_1927':
        cam.data.shift_x=C.get('shift_x',0.);cam.data.shift_y=C.get('shift_y',0.)
        bpy.context.view_layer.update()
        values=[]
        for pt in C['landmarks_local_m']:
            px=world_to_camera_view(s,cam,Vector(xyz(*pt)))
            values.append([180+542*px.x,111+374*(1-px.y)])
        fit=max(math.dist(a,b)for a,b in zip(C['estimated'],values))
        print('Saved view vs camera fit, maximum difference in source pixels',fit,flush=True)
        if not draft:assert fit<.05,fit
    folder=HERE/('取证暂存/检查图' if draft else 'visual')
    folder.mkdir(parents=True,exist_ok=True)
    base=('before_'if before else '')+name
    out=folder/(base+'.png')
    views.paint(s,out)
    if not draft:
        assert digest==sha(src)
        registry=HERE/'保存版视图.json'
        notes=load('保存版视图.json') if registry.exists()else {}
        notes[base]=dict(**opt,eye_world=xyz(*opt['eye']),aim_world=xyz(*opt['aim']),source=str(src.relative_to(HERE)),
                         mesh_file_sha256=digest,render_sha256=sha(out),time_s=round(time.monotonic()-t,2),
                         shift=[cam.data.shift_x,cam.data.shift_y],background='R171_original_context',threads=2)
        write('保存版视图.json',notes)
    print('finished',base,round(time.monotonic()-t,2),flush=True)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else []
    names=[a for a in args if a in P]or list(P)
    for name in names:render(name,'--draft'in args,'--before'in args)
