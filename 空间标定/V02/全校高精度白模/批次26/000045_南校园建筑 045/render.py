"""Render from the saved mesh only. Run Blender -b --disable-autoexec -t 2 -P render.py -- white [view ...]."""
import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from position import *
import bpy,bmesh,views,cad,finishes
from mathutils import Vector
FACADE=(1440,800)
FULL=(1392,904)
CLOSE=(1216,862)
ROOM=(1344,832)
spec={}
def cam(name,eye,at,lens=36,orth=0,size=FULL,cut=None,inside=False,az=None,mode='wb'):
    spec[name]=dict(eye=eye,at=at,lens=lens,orth=orth,size=size,cut=cut,inside=inside,az=az,mode=mode)
def clip(s,axis,uv,direction):
    # Cut the actual opened objects. Duplicated desks get a temporary local mesh only if intersected.
    n0=[Vector((CS,SN,0)),Vector((-SN,CS,0)),Vector((0,0,1))][axis]*direction
    origin=Vector(xyz(0,0,0))+n0*(uv*direction)
    for o in list(s.objects):
        if o.type!='MESH':continue
        points=[(o.matrix_world@Vector(q)-origin).dot(n0)for q in o.bound_box]
        if min(points)>.00001:o.hide_render=True;continue
        if max(points)<=.00001:continue
        if o.data.users>1:o.data=o.data.copy()
        invm=o.matrix_world.inverted_safe()
        localp=invm@origin;localn=invm.to_3x3()@n0
        m=bmesh.new();m.from_mesh(o.data)
        cut=bmesh.ops.bisect_plane(m,geom=list(m.verts)+list(m.edges)+list(m.faces),plane_co=localp,plane_no=localn,clear_outer=True,dist=.00001)
        es=[e for e in cut['geom_cut']if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
        if es and 'read_only'not in o:
            cap=bmesh.ops.holes_fill(m,edges=es,sides=0)
            if cap.get('faces'):
                mat=bpy.data.materials.get('Section')or bpy.data.materials.new('Section')
                mat.diffuse_color=(.24,.26,.26,1)
                o.data.materials.append(mat)
                for p in cap['faces']:p.material_index=len(o.data.materials)-1
        m.to_mesh(o.data);m.free();o.data.update()
def window_terrain(s,cut_y=-4.12,low_x=-1.32,high_x=31.96):
    # Only the read-only context is cropped for the orthographic plates. The E hillside otherwise obstructs the plinth.
    # Downward closure shows the edge of the cut. None of this inspection geometry is saved or linked into the campus.
    ref=next(ob for ob in s.objects if ob.get('read_only'))
    m=bmesh.new();m.from_mesh(ref.data)
    planes=[(0,1,high_x),(0,-1,low_x),(1,1,14.79),(1,-1,cut_y)]
    baseline=Vector(xyz(0,0,0))
    for axis,sign,v in planes:
        n=[Vector((CS,SN,0)),Vector((-SN,CS,0))][axis]*sign
        origin=baseline+n*sign*v
        bmesh.ops.bisect_plane(m,geom=list(m.verts)+list(m.edges)+list(m.faces),plane_co=origin,plane_no=n,clear_outer=True,dist=.000001)
    bmesh.ops.remove_doubles(m,verts=list(m.verts),dist=.000002)
    mat=bpy.data.materials.new('Survey cut');mat.diffuse_color=(.34,.31,.27,1.)
    ref.data.materials.append(mat)
    ex=[e for e in m.edges if e.is_boundary]
    low={}
    for e in ex:
        a,b=e.verts
        vals=[inv(*q.co)for q in [a,b]]
        if not any(max(abs(q[k]-v)for q in vals)<.00015 for k,sig,v in planes):continue
        for q in (a,b):
            if q not in low:low[q]=m.verts.new((q.co.x,q.co.y,FLOOR-.97))
        f=m.faces.new((a,b,low[b],low[a]));f.material_index=len(ref.data.materials)-1
    m.to_mesh(ref.data);m.free();ref.data.update()
def bench(s,az,ambient=False):
    s.render.engine='BLENDER_WORKBENCH'
    sh=s.display.shading;sh.light='STUDIO';sh.studio_light='paint.sl'if not ambient else'studio.sl'
    sh.color_type='MATERIAL';sh.show_cavity=True;sh.cavity_type='BOTH';sh.show_shadows=not ambient
    sh.show_specular_highlight=False;sh.cavity_ridge_factor=.72;sh.cavity_valley_factor=1.47
    sh.curvature_ridge_factor=.91;sh.curvature_valley_factor=1.24;sh.shadow_intensity=.42
    s.display.render_aa='16';s.display.matcap_ssao_distance=.4
    s.view_settings.view_transform='Standard';s.view_settings.look='None'
    s.view_settings.exposure=.19 if ambient else -.03
    # Studio uses a direction from the specimen toward the source, transformed into world coordinates.
    sun=az or (-26,-24,39)
    s.display.light_direction=Vector((CS*sun[0]-SN*sun[1],SN*sun[0]+CS*sun[1],sun[2])).normalized()
    s.world.color=(.695,.718,.74)
for n,p,a,scale,sun in [('north',(15.37,70,5.22),(15.37,5.,5.22),37.,(-14,30,23)),
 ('south',(15.37,-62,5.22),(15.37,5,5.22),37.,(19,-34,25)),
 ('west',(-53,5.28,5.15),(15.37,5.28,5.15),26.,(-28,14,26)),
 ('east',(71,5.28,5.2),(15.37,5.28,5.2),26.,(28,16,26))]:
    cam(n,p,a,orth=scale,size=(1456,822),az=sun)
cam('exterior',(-10.1,26.12,7.89),(12.9,4.21,4.421),30,mode='cycles')
cam('photo_2010',(-8.14,10.80,1.26),(7.52,7.943,2.002),39.5,size=(1280,960),az=(-23,-11,19),mode='cycles')
cam('corner_nw',(-4.32,14.04,2.12),(5.84,6.73,3.04),34,size=CLOSE)
cam('corner_se',(36.84,-9.91,3.0),(25.42,.81,4.02),27,size=CLOSE,az=(28,-16,23))
cam('corner_ne',(39.13,21.80,4.61),(24.32,6.541,4.851),28,size=CLOSE,az=(28,25,24))
cam('wall_site',(5.2,12.83,.88),(10.18,9.1,.43),30,size=CLOSE)
cam('entry',(8.042,15.68,1.741),(13.057,8.11,1.963),28,size=CLOSE)
cam('rebate',(3.72,11.52,2.876),(7.8,7.12,3.274),32,size=CLOSE)
cam('awning',(8.641,10.79,2.366),(11.537,8.597,3.777),30,size=CLOSE)
cam('ironwork',(3.402,9.022,1.302),(2.208,6.82,1.742),31,size=CLOSE)
cam('section',(15.37,-57.,5.381),(15.37,0,5.381),orth=35.7,size=(1612,779),cut=(1,2.153,-1),inside=True)
cam('stairs_section',(57.0,3.276,5.329),(28.,3.276,5.329),orth=17.24,size=(1322,1019),cut=(0,29.722,1),inside=True)
cam('entry_section',(-36.2,9.31,2.497),(13.9,9.31,2.497),orth=9.13,size=(1288,907),cut=(0,12.725,-1))
cam('roof',(-7.6,24.7,37.6),(15.366,4.835,5.),orth=40.5,size=(1476,1092))
cam('roof_top',(15.36,5.249,45),(15.36,5.249,0),orth=36.91,size=(1544,916))
cam('roof_step',(11.01,13.447,11.223),(18.82,5.27,8.015),40,size=CLOSE)
cam('roof_detail',(1.80,9.849,9.13),(3.626,5.13,8.232),37,size=CLOSE)
cam('floor_L1',(15.36,5.266,47.),(15.36,5.266,0),orth=35.012,size=(1796,1040),cut=(2,1.233,1),inside=True)
cam('floor_L2',(15.36,5.252,45.),(15.36,5.252,0),orth=34.66,size=(1714,940),cut=(2,4.81,1),inside=True)
cam('floor_L3',(24.8,3.351,45.),(24.8,3.351,0),orth=15.42,size=(1384,881),cut=(2,8.17,1),inside=True)
cam('stairs',(27.287,6.151,1.557),(28.287,1.479,2.033),20,size=CLOSE,inside=True)
cam('landing',(29.988,.825,3.146),(28.52,5.736,3.783),21,size=CLOSE,inside=True)
cam('upper',(29.674,5.549,8.547),(25.166,4.910,8.257),23,size=CLOSE,inside=True)
cam('interior',(17.876,5.383,1.604),(10.936,6.28,1.523),22,size=ROOM,inside=True,mode='cycles')
cam('lecture',(19.945,8.523,1.583),(27.449,10.563,1.422),23,size=ROOM,inside=True,mode='cycles')
cam('office',(6.731,5.215,1.565),(2.967,2.255,1.095),22,size=ROOM,inside=True)
cam('meeting',(6.534,5.581,5.232),(3.281,2.681,4.702),22,size=ROOM,inside=True)
cam('equipment',(26.434,3.611,8.51),(24.962,1.458,8.026),23,size=ROOM,inside=True)
cam('archive',(22.782,3.210,8.426),(20.779,1.812,8.077),24,size=CLOSE,inside=True)
cam('aerial',(44.9,-26.401,20.188),(15.66,4.29,4.33),32,size=FULL,az=(23,-27,23))
cam('link_347',(-3.291,30.467,12.97),(14.255,17.546,4.826),23,size=FULL)
cam('east_return',(17.52,5.416,1.54),(27.767,5.31,1.33),25,size=CLOSE,inside=True)
spec['floor_L3_isolated']=dict(spec['floor_L3'])
def opened(name,col):
    fn='scene.blend'if col else 'model.blend'
    bpy.ops.wm.open_mainfile(filepath=str(HERE/fn),load_ui=False)
    s=bpy.context.scene
    if col:
        with bpy.data.libraries.load(str(HERE/'model.blend'),link=False)as (d,refs):refs.collections=['R171_original_context']
        ctx=refs.collections[0];s.collection.children.link(ctx)
        for ob in ctx.objects:
            for m in set(ob.data.materials):finishes.install(m,'source.grade'if 'grade'in m.name else'source.path',True)
    if name=='link_347':
        from neighbour import attach
        attach(s.collection,whole=True)
    views.remove_lights_and_camera(s);bpy.context.view_layer.update()
    return s
def go(mode,keys):
    col='color'in mode
    test='test'in mode
    target=HERE/('取证暂存'if test else'visual');target.mkdir(exist_ok=True)
    prefix=('彩色_'if col else'')+('test_'if test else'')
    use=keys or (['photo_2010','exterior','interior','lecture','aerial']if col else [k for k in spec if k!='aerial'])
    for name in use:
        q=spec[name];scene=opened(name,col)
        if col or(q['mode']=='cycles'and not test):
            views.settings(scene,4 if test else(9 if col else 5),col);views.lights(scene,q['inside'],col,q['az'])
            if not col and not q['inside']:
                scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.435;scene.view_settings.exposure=-.315
                for m in bpy.data.materials:
                    if 'source.grade'in m.name:m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.264,.264,.264,1.)
        else:bench(scene,q['az'],q['inside'])
        views.seteye(scene,name,q['eye'],q['at'],q['lens'],q['orth'],q['size'],up=True if name.startswith('floor_')or name=='roof_top'else None)
        if name in ('north','south','east','west','section','entry_section','stairs_section','floor_L1','roof_top'):
            window_terrain(scene,2.154 if name=='section'else -4.12,12.7255 if name=='entry_section'else -1.32,29.7215 if name=='stairs_section'else 31.96)
        if name in ('floor_L2','floor_L3','floor_L3_isolated'):
            zcut=3.33 if name=='floor_L2'else 6.67
            for o in scene.objects:
                if o.type!='MESH':continue
                if o.get('read_only')or max((o.matrix_world@Vector(p))[2] for p in o.bound_box)<zcut+FLOOR:
                    o.hide_render=True
                if name=='floor_L3' and o.get('component_id','').startswith(('eave.west','roof.skin.west','roof.skin.counter','pan.west','pan.counter','crest.west','lid.west','lid.portal','abutment','collector.SW','collector.NW','collector.NC')):o.hide_render=True
                if name=='floor_L3_isolated':
                    # Keep only the occupied third storey and the preceding real flight. Omit the surviving lower-storey projection.
                    cid=o.get('component_id','')
                    if cid.startswith(('eave.west','roof.skin.west','roof.skin.counter','pan.west','pan.counter','crest.west','lid.west','lid.portal','abutment','collector.SW','collector.NW','collector.NC','rainpipe.NW','rainpipe.SW','rainpipe.NC','base.north.counter','base.rebate','base.west.end','base.return','base.north.west','body.north.counter','body.rebate','body.west.end','body.return','body.north.west','body.south.west','bond.north.counter','bond.rebate','bond.west.end','bond.return','bond.north.west','bond.south.west','base.south.west.2')):o.hide_render=True
        if q['cut']:clip(scene,*q['cut'])
        if test:scene.render.resolution_percentage=60
        print(name,mode,flush=True);views.paint(scene,target/(prefix+name+'.png'))
    if not test:write('相机参数.json',dict(white_sha256=sha(HERE/'model.blend'),color_sha256=sha(HERE/'scene.blend'),views=spec))
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:];go(args[0],args[1:])

