"""Reopen untrusted scripts disabled; clip a throwaway mesh copy only for diagnostic sections."""
import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from position import *
import bpy,bmesh,views,cad,finishes
from mathutils import Vector
FACADE=(1400,794);FULL=(1320,878);CLOSE=(1140,814);ROOM=(1278,811)
spec={}
def cam(name,eye,at,lens=36,orth=0,size=FULL,cut=None,inside=False,az=None,mode='wb',context=False):
    spec[name]=dict(eye=eye,at=at,lens=lens,orth=orth,size=size,cut=cut,inside=inside,az=az,mode=mode,link336=context)
for name,eye,at,scale,lit in [
 ('south',(.24,-54,3.22),(.24,-1,3.22),26.8,(-22,-29,33)),
 ('north',(.24,54,3.22),(.24,-1,3.22),26.8,(18,34,32)),
 ('east',(54,-1.1,3.22),(0,-1.1,3.22),28.8,(32,-11,29)),
 ('west',(-54,-1.1,3.22),(0,-1.1,3.22),28.8,(-35,-9,29))]:
    cam(name,eye,at,orth=scale,size=FACADE,az=lit)
cam('exterior',(-31,22,9.2),(.34,.04,2.81),36,az=(-30,22,30),mode='cycles')
cam('roof',(-22,-20,34),(0,0,3.2),orth=38.5,size=(1352,1044))
cam('roof_joint',(-13,-13.861,8.19),(-8.9,-10.59,4.91),36,size=CLOSE)
cam('entry',(-16.891,-4.695,1.755),(-9.975,.847,1.436),30,size=CLOSE,mode='cycles')
cam('east_entry',(16.955,-4.128,1.392),(10.166,.691,1.406),29,size=CLOSE,az=(28,-22,34))
cam('wall_site',(-13.184,-5.542,.887),(-10.407,-.184,-.048),32,size=CLOSE)
cam('corner_sw',(-15.291,-12.761,2.818),(-7.55,-8.768,2.797),32,size=CLOSE,context=True)
cam('corner_ne',(17.646,14.62,3.381),(7.844,6.517,2.586),29,size=CLOSE,az=(28,22,32))
cam('gutter',(-12.719,9.873,3.752),(-9.739,7.938,4.057),48,size=CLOSE,az=(-30,21,30))
cam('fallpipe',(-11.503,-5.587,.134),(-9.454,-6.879,-.378),42,size=CLOSE)
cam('section',(43,-1.13,3.15),(0,-1.13,3.15),orth=28.661,size=(1528,803),cut=(0,1.233,1),inside=True)
cam('stairs_section',(-36,.013,.862),(-10,.013,.862),orth=9.111,size=(1224,790),cut=(0,-10.386,-1))
cam('east_section',(34,-.173,.724),(10,-.173,.724),orth=9.19,size=(1224,790),cut=(0,11.142,1),az=(22,-15,29))
cam('floor_L1',(.38,-1.02,43),(.38,-1.02,0),orth=28.46,size=(1480,1436),cut=(2,1.175,1),inside=True)
cam('interior',(-2.831,-8.972,1.869),(.411,4.415,1.241),21,size=ROOM,inside=True,mode='cycles')
cam('reverse',(-3.689,8.676,2.112),(.382,-3.977,1.191),22,size=ROOM,inside=True)
cam('front',(-1.285,.013,1.477),(.136,8.343,1.769),25,size=ROOM,inside=True)
cam('stage',(-3.812,6.555,1.51),(.90,8.81,1.845),20,size=CLOSE,inside=True)
cam('seat',(-3.601,-3.905,1.477),(-1.651,-2.039,.483),32,size=CLOSE,inside=True)
cam('console',(3.716,9.183,1.955),(2.263,7.813,1.307),29,size=CLOSE,inside=True,mode='cycles')
cam('rafters',(-6.22,-5.352,4.918),(1.453,-.641,5.443),21,size=CLOSE,inside=True)
cam('cross_corridor',(-8.416,.777,1.512),(8.701,.714,1.265),23,size=CLOSE,inside=True)
cam('entrance_to_room',(-10.553,.947,1.473),(3.793,.787,1.34),24,size=ROOM,inside=True)
cam('above',(-30.59,20.989,24.357),(-.043,-.51,2.97),35,az=(-32,24,29),context=True)
cam('eastern',(26.126,18.37,6.015),(1.166,.12,3.026),29,az=(30,18,23),context=True)
cam('lane_336',(-11.324,-12.025,1.131),(-1.067,-11.994,1.913),32,size=FULL,az=(-29,-17,28),context=True)
cam('gallery',(5.514,-12.135,1.178),(-.491,-11.935,1.488),24,size=CLOSE,az=(29,-8,28),context=True)
cam('gallery_columns',(-4.12,-12.52,.716),(.67,-11.981,1.369),20,size=CLOSE,context=True)
cam('gallery_roof',(4.176,-11.367,5.518),(.294,-12.544,3.491),33,size=CLOSE,context=True)
cam('gallery_section',(24,-11.53,1.965),(0,-11.53,1.965),orth=9.947,size=(1328,844),context=True,cut=(0,.537,1),inside=True)
cam('gallery_postcut',(24,-11.995,1.768),(0,-11.995,1.768),orth=8.025,size=(1248,862),context=True,cut=(0,1.252,1),inside=True)
cam('rear_pier',(-.055,-11.062,1.742),(.019,-13.608,2.267),18,size=CLOSE,context=True)
cam('roof_top',(.37,-1.08,45),(.37,-1.08,0),orth=30.912,size=(1378,1240),context=True)
cam('ceiling_services',(-5.34,-5.815,1.382),(-1.236,.525,3.793),29,size=CLOSE,inside=True)
cam('last_row',(-4.119,-9.377,1.555),(-1.27,-4.744,.794),27,size=CLOSE,inside=True)
cam('scupper',(-10.652,7.816,5.077),(-10.062,7.926,4.47),42,size=CLOSE)
cam('eye_front',(5.684,5.686,1.174),(.0,9.052,2.427),18,size=ROOM,inside=True)
cam('compare_entry',(-19.2,-8.343,2.348),(-9.246,1.429,1.566),33,size=CLOSE)
cam('compare_inside',(-6.1,-4.736,1.82),(0.,1.65,1.22),21,size=ROOM,inside=True)
cam('compare_east',(18.932,-4.521,2.234),(9.244,.765,1.716),34,size=CLOSE)
cam('compare_north',(4.711,23.294,2.215),(4.647,7.456,1.976),31,size=CLOSE)
cam('compare_link',(-8.555,-11.98,1.595),(-.153,-12.051,2.127),33,size=ROOM,context=True)
colors=['exterior','interior','entry','eastern','above','gallery']
whites=[k for k in spec if k not in ('above','eastern')]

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
def window_terrain(s,cut_y=-14.05):
    # Only the read-only context is cropped for the orthographic plates. The E hillside otherwise obstructs the plinth.
    # Downward closure shows the edge of the cut. None of this inspection geometry is saved or linked into the campus.
    ref=next(ob for ob in s.objects if ob.get('read_only'))
    m=bmesh.new();m.from_mesh(ref.data)
    planes=[(0,1,12.24),(0,-1,-11.80),(1,1,11.61),(1,-1,cut_y)]
    baseline=Vector((OX,OY,FLOOR))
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
            if q not in low:low[q]=m.verts.new((q.co.x,q.co.y,FLOOR-1.882))
        f=m.faces.new((a,b,low[b],low[a]));f.material_index=len(ref.data.materials)-1
    m.to_mesh(ref.data);m.free();ref.data.update()
def bench(s,az,ambient=False):
    s.render.engine='BLENDER_WORKBENCH'
    sh=s.display.shading;sh.light='STUDIO';sh.studio_light='paint.sl'if not ambient else'studio.sl'
    sh.color_type='MATERIAL';sh.show_cavity=True;sh.cavity_type='BOTH';sh.show_shadows=not ambient
    sh.show_specular_highlight=False;sh.cavity_ridge_factor=.72;sh.cavity_valley_factor=1.47
    sh.curvature_ridge_factor=.91;sh.curvature_valley_factor=1.24;sh.shadow_intensity=.42
    s.display.render_aa='8';s.display.matcap_ssao_distance=.4
    s.view_settings.view_transform='Standard';s.view_settings.look='None';s.render.image_settings.color_mode='BW'
    s.view_settings.exposure=.19 if ambient else -.03
    # Studio uses a direction from the specimen toward the source, transformed into world coordinates.
    sun=az or (-26,-24,39)
    s.display.light_direction=Vector((CS*sun[0]-SN*sun[1],SN*sun[0]+CS*sun[1],sun[2])).normalized()
    s.world.color=(.695,.718,.74)
def open_for(key,c,old=False):
    p=(OLD if old else HERE)/('scene.blend'if c else'model.blend')
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False)
    s=bpy.context.scene
    if c:
        with bpy.data.libraries.load(str(HERE/'model.blend'),link=False)as (d,r):r.collections=['R171_original_context']
        ctx=r.collections[0];s.collection.children.link(ctx)
        for mat in set(m for ob in ctx.objects for m in ob.data.materials):
            finishes.install(mat,'source.grade' if 'grade'in mat.name else 'source.path',True)
    if spec[key]['link336']:
        from neighbour import attach
        attach(s.collection)
    views.remove_lights_and_camera(s)
    bpy.context.view_layer.update()
    return s
def run(mode,keys):
    col=mode in ('color','testcolor')
    testing=mode.startswith('test')
    before=mode=='before'
    folder=HERE/('取证暂存' if testing else'visual')
    folder.mkdir(exist_ok=True)
    prefix=('首版_'if before else'')+('彩色_'if col else'')+('test_'if testing else'')
    for name in keys or ([k for k in spec if k.startswith('compare_')]if before else colors if col else whites):
        q=spec[name]
        s=open_for(name,col,before)
        if col or (q['mode']=='cycles'and not testing):
            views.settings(s,4 if testing else (12 if name in ('interior','exterior') else 7) if col else 6,col)
            views.lights(s,q['inside'],col,q['az'])
            if not col and name=='exterior':
                s.view_settings.exposure=-.31
                env=s.world.node_tree.nodes.get('Background')
                env.inputs[1].default_value=.37
                sun=bpy.data.objects.get('review sun')
                sun.rotation_euler=(Vector(xyz(0,0,0))-Vector(xyz(-17,-35,21))).to_track_quat('-Z','Y').to_euler()
                sun.data.energy=2.79;sun.data.angle=.043
                for mat in bpy.data.materials:
                    if 'source.grade'in mat.name:
                        mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.26,.26,.26,1.)
        else:bench(s,q['az'],q['inside'])
        views.seteye(s,name,q['eye'],q['at'],q['lens'],q['orth'],q['size'],up=True if name in ('floor_L1','roof_top')else None)
        if name in ('north','south','west','east','floor_L1','section','stairs_section','east_section','gallery_section'):window_terrain(s)
        if q['cut']:clip(s,*q['cut'])
        if testing:s.render.resolution_percentage=68
        print(name,'color'if col else 'white',s.render.engine,flush=True)
        views.paint(s,folder/(prefix+name+'.png'))
    if not testing and not before:write('相机参数.json',dict(source_white_sha256=sha(HERE/'model.blend'),source_color_sha256=sha(HERE/'scene.blend'),views=spec))
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    run(args[0],args[1:])

