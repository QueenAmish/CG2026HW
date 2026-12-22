"""Open the saved file independently, create white views and ground sections without resaving it.
Usage: blender -b -t 2 --factory-startup --disable-autoexec -P render.py -- 42 [shot names]
"""
from pathlib import Path
import bpy,bmesh,sys,json,math,hashlib,time
import numpy as np
from mathutils import Vector,Matrix
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
args=sys.argv[sys.argv.index('--')+1:]
base=here.parent
root=base/'封存/01首版' if '--before' in args else (base/'封存/02门挡版' if '--joints-before' in args else base)
if '--before' in args:args.remove('--before')
if '--joints-before' in args:args.remove('--joints-before')
dest=root/'visual';dest.mkdir(exist_ok=True)
def data(f):return json.loads((root/f).read_text(encoding='utf8'))
b=data('骨架.json');m=data('model.json');site=data('R17原位设计.json')
views=json.loads((base/'机位.json').read_text('utf8'))
surface=json.loads((base/'总图实面_R172.json').read_text('utf8'))
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert digest(base/'总图实面_R172.npz')==surface['sha256']
def map_context(sc,pbr=False):
    """Independent, temporary copy of the actual public triangles. No resave."""
    for o in sc.objects:
        if o.get('role')=='site':o.hide_render=True
    g=np.load(base/'总图实面_R172.npz')
    for i,src in enumerate(surface['inputs']):
        select=np.flatnonzero(g['source']==i)
        vals=g['tri'][select];slots=g['mat'][select]
        mesh=bpy.data.meshes.new(src['key'])
        mesh.from_pydata(vals.reshape(-1,3).tolist(),[],np.arange(vals.shape[0]*3).reshape(-1,3).tolist())
        for j,tag in enumerate(src['slots']):
            m=bpy.data.materials.new('Context'+tag)
            paved='路水' in tag or '入户' in tag
            if not pbr:color=(.59,.59,.59) if paved else (.523,.523,.523)
            elif '红砖' in tag:color=(.34,.177,.106)
            elif '花岗石' in tag:color=(.398,.331,.246)
            elif paved:color=(.254,.231,.209)
            else:color=(.151,.221,.087)
            m.diffuse_color=(*color,1)
            if pbr:
                m.use_nodes=True;nt=m.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
                bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=.87
                co=nt.nodes.new('ShaderNodeTexCoord');noise=nt.nodes.new('ShaderNodeTexNoise')
                noise.inputs['Scale'].default_value=1.231 if not paved else 7
                noise.inputs['Detail'].default_value=5
                ramp=nt.nodes.new('ShaderNodeValToRGB');a,b=ramp.color_ramp.elements
                a.color=(*(v*.49 for v in color),1);b.color=(*(v*1.49 for v in color),1)
                nt.links.new(co.outputs['Object'],noise.inputs['Vector']);nt.links.new(noise.outputs['Fac'],ramp.inputs[0])
                nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
            mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index',np.asarray(slots,dtype=np.int32))
        mesh.update();o=bpy.data.objects.new('Map '+src['key'],mesh)
        o['role']='map_context';sc.collection.objects.link(o)
    bpy.context.view_layer.update()
M=Vector((*site['center'],0));E,N=(Vector((*r,0)) for r in site['basis'])
def direction(x,y,z):return E*x+N*y+Vector((0,0,z))
def world(p):return M+direction(*p)
def camera(sc,eye,focus,ortho,lens=38,dims=(1196,760)):
    cam=sc.camera
    if not cam:
        cam=bpy.data.objects.new('Local diagnostics',bpy.data.cameras.new('Local diagnostics'))
        sc.collection.objects.link(cam);sc.camera=cam
    cam.location=world(eye);cam.data.type='PERSP' if not ortho else 'ORTHO'
    cam.data.clip_start=.038;cam.data.clip_end=280
    if abs(eye[0]-focus[0])+abs(eye[1]-focus[1])<1.e-7:
        cam.rotation_euler=(0,0,math.atan2(E.y,E.x))
    else:
        cam.rotation_euler=(world(focus)-cam.location).to_track_quat('-Z','Y').to_euler()
    if ortho:cam.data.ortho_scale=ortho
    cam.data.lens=lens
    sc.render.resolution_x,sc.render.resolution_y=dims
    sc.render.resolution_percentage=100;sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.compression=25
    sc.render.film_transparent=False
def clip(sc,anchor,normal,exclude_land=False,soil_section=False,tube=False):
    plane=world(anchor);normal=direction(*normal)
    for o in list(sc.objects):
        if o.type!='MESH':continue
        if tube and o.get('component_id')!='L1.meeting.microphones':
            o.hide_render=True
            continue
        if o.get('role')=='site':continue
        if o.get('role')=='map_context' and exclude_land:o.hide_render=True;continue
        if o.get('role')=='map_context' and normal.z>.9:continue
        dist=[(o.matrix_world@Vector(v)-plane).dot(normal) for v in o.bound_box]
        if min(dist)>-1.e-5:o.hide_render=True;continue
        if max(dist)<1.e-4:continue
        pt=o.matrix_world.inverted()@plane
        n=o.matrix_world.to_3x3().transposed()@normal
        mesh=o.data.copy()
        bm=bmesh.new();bm.from_mesh(mesh)
        if tube:
            # Isolate the selected microphone by complete disconnected shells.
            # Only the section cut below removes geometry within this assembly.
            focus=world([-2.046,4.004,25.56])
            target=o.matrix_world.inverted()@focus
            outside=[v for v in bm.verts if abs(v.co.x-target.x)>.091 or
                     not (-.267<v.co.y-target.y<.109)]
            bmesh.ops.delete(bm,geom=outside,context='VERTS')
            for val in (.414,.149):
                m=bpy.data.materials.new('Neutral cut face')
                m.diffuse_color=(val,val,val,1);mesh.materials.append(m)
        res=bmesh.ops.bisect_plane(bm,geom=(*bm.verts,*bm.edges,*bm.faces),dist=.000005,
                   plane_co=pt,plane_no=n,clear_outer=True,clear_inner=False)
        boundary=[e for e in res['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
        if boundary and o.get('role')=='map_context' and soil_section:
            # Only the public context is cut, outside the entire 338 envelope. Trace
            # the cut edge down to a neutral section face to make a finite elevation.
            # No new walking terrain is emitted. Both raw and sectioned views are retained.
            section_mat=bpy.data.materials.new('Diagnostic soil section')
            section_mat.diffuse_color=(.621,.621,.621,1)
            mesh.materials.append(section_mat)
            for e in boundary:
                a,b=e.verts
                if (a.co-b.co).xy.length<.00003:continue
                c1=bm.verts.new((b.co.x,b.co.y,13.55))
                c2=bm.verts.new((a.co.x,a.co.y,13.55))
                f=bm.faces.new([a,b,c1,c2]);f.material_index=len(mesh.materials)-1
                f.normal_update()
                if f.normal.dot(n)<0:f.normal_flip()
        if boundary and o.get('role')!='map_context':
            # Some compound meshes have multiple disconnected boundary loops. Cap only clean ones.
            incident={}
            for e in boundary:
                for v in e.verts:incident.setdefault(v,[]).append(e)
            remaining=set(boundary)
            for first in boundary:
                if first not in remaining:continue
                a,b=first.verts;remaining.remove(first);loop=[a,b]
                while b!=a and len(incident.get(b,[]))==2:
                    fresh=[e for e in incident[b] if e in remaining]
                    if not fresh:break
                    edge=fresh[0];remaining.remove(edge);b=edge.other_vert(b)
                    if b!=a:loop.append(b)
                if b==a and len(loop)>=3:
                    try:
                        face=bm.faces.new(loop);face.normal_update()
                        if tube:
                            is_tube=any(v.co.z>target.z+.012 for v in loop)
                            face.material_index=len(mesh.materials)-(1 if is_tube else 2)
                            if is_tube:
                                for v in loop:v.co+=n*.00006
                        if face.normal.dot(n)<0:face.normal_flip()
                    except ValueError:pass
        bm.to_mesh(mesh);bm.free();mesh.update();o.data=mesh
    bpy.context.view_layer.update()

def studio():
    bpy.ops.wm.open_mainfile(filepath=str(root/'model.blend'),load_ui=False)
    sc=bpy.context.scene;sc.render.engine='BLENDER_WORKBENCH'
    sh=sc.display.shading;sh.light='STUDIO';sh.color_type='MATERIAL'
    lights=bpy.context.preferences.studio_lights
    if lights.get('EastRedNeutral.sl') is None:lights.load(str(here/'EastRedNeutral.sl'),'STUDIO')
    sh.studio_light='EastRedNeutral.sl'
    sh.cavity_type='BOTH';sh.show_cavity=True
    sh.curvature_ridge_factor=.54;sh.curvature_valley_factor=.81
    sh.cavity_ridge_factor=.48;sh.cavity_valley_factor=1.19
    sh.show_shadows=False;sh.show_specular_highlight=False;sh.show_object_outline=False
    sh.background_type='WORLD';sc.world.color=(.86,.86,.86)
    sc.display.matcap_ssao_distance=.425;sc.display.matcap_ssao_samples=20
    sc.display.render_aa='8';sc.view_settings.view_transform='Standard'
    map_context(sc)
    return sc
def beauty(name):
    # Directly reopen the PBR library, with the separate signed R17.2 terrain.
    bpy.ops.wm.open_mainfile(filepath=str(root/'scene.blend'),load_ui=False)
    sc=bpy.context.scene
    map_context(sc,True)
    sc.render.engine='CYCLES';sc.cycles.samples=12;sc.cycles.use_denoising=True
    sc.cycles.device='CPU';sc.cycles.max_bounces=5
    sc.world.use_nodes=True;ambient=sc.world.node_tree.nodes.get('Background')
    ambient.inputs['Color'].default_value=(.7,.819,1.,1);ambient.inputs['Strength'].default_value=.66
    sun=bpy.data.lights.new('Day','SUN');sun.energy=2.6;sun.angle=.114;sun.color=(1.,.902,.778)
    o=bpy.data.objects.new('Day',sun);sc.collection.objects.link(o)
    o.rotation_euler=direction(-.906,.561,-.891).to_track_quat('-Z','Y').to_euler()
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=.32
    if name in ('PBR_meeting','PBR_mic'):
        sc.cycles.samples=14 if name=='PBR_meeting' else 10
        sc.view_settings.exposure=.72
        for x in [-5.02,-1.71,1.71,5.02]:
            lamp=bpy.data.lights.new('吊灯色温示意','POINT');lamp.energy=117
            lamp.shadow_soft_size=.49;lamp.color=(1.,.84,.659)
            o=bpy.data.objects.new('gallery-light',lamp);sc.collection.objects.link(o)
            o.location=world([x,4.49,27.921])
        for x in [-3,3]:
            for y in (2.389,6.576):
                lamp=bpy.data.lights.new('窗边补光','AREA');lamp.energy=114
                lamp.shape='RECTANGLE';lamp.size=3.9;lamp.size_y=.313
                lamp.color=(.872,.926,1.)
                o=bpy.data.objects.new('wall-light',lamp);sc.collection.objects.link(o)
                o.location=world([x,y,27.507])
                o.rotation_euler=direction(0,4.49-y,-1.683).to_track_quat('-Z','Y').to_euler()
    return sc
def run():
    z=b['levels'];x,y=site['half'];a=b['entrance']['axis']
    low=site['edge_minmax_m'][0]
    mid=.5*(low+b['ridge']+.16)
    span=b['ridge']-low+.27
    shots={}
    for name,s,t in [('south',0,-1),('north',0,1),('west',-1,0),('east',1,0)]:
        length=(x if t else y)*2+2.92
        if s:length+=3.26
        c=-1.51 if s else 0
        shots[name]=dict(eye=[45*s,45*t+c,mid],focus=[0,c,mid],ortho=max(length,1.53*span+2.17),
                         dims=[1280,862] if t else [1072,831])
    shots['roof']=dict(eye=[0,-1.35,b['ridge']+28],focus=[0,-1.35,mid],ortho=2*x+4.6,dims=[1264,892])
    shots['exterior']=dict(eye=[-16.9,-24.6,mid+4.8],focus=[0,-.5,mid],ortho=0,lens=36,dims=[1328,866])
    for level,h in z.items():
        shots['floor_'+level]=dict(eye=[0,0,h+19],focus=[0,0,h],ortho=x*2+1.95,dims=[1352,783],
                                   slice=([0,0,h+1.61],[0,0,1],True))
    shots.update(views)
    select=args[1:] or list(shots)
    report_path=dest/'回读视图.json'
    report=json.loads(report_path.read_text('utf8')) if report_path.exists() else {}
    model_sha=digest(root/'model.blend'); color_sha=digest(root/'scene.blend')
    sc=None;active=False
    for name in select:
        p=shots[name].copy();section=p.pop('slice',None);color=p.pop('pbr',False)
        shut=p.pop('shut',False)
        if color:sc=beauty(name);active=True
        elif sc is None or active:sc=studio();active=False
        if not color:
            detail=name.startswith(('mic_','joint_'))
            sc.display.matcap_ssao_distance=.035 if detail else .425
            sc.display.matcap_ssao_samples=36 if detail else 20
            sc.display.render_aa='16' if detail else '8'
        if section:clip(sc,*section);active=True
        if shut:
            # Diagnostic only, with each original leaf rotated on its own actual pivot.
            # Reopen before the next view. Neither of the two source libraries is saved.
            for o in sc.objects:
                if o.get('component_id') not in ('east.leaf0','east.leaf1'):continue
                pivot=Vector(o['swivel_point_xyz'])
                o.matrix_world=Matrix.Translation(pivot)@Matrix.Rotation(o['sweep_to_closed'],4,'Z')@Matrix.Translation(-pivot)@o.matrix_world
            active=True;bpy.context.view_layer.update()
        camera(sc,**p);file=dest/(name+'.png');sc.render.filepath=str(file)
        bpy.ops.render.render(write_still=True)
        report[name]=dict(model_sha256=color_sha if color else model_sha,source='scene.blend' if color else 'model.blend',
             surface_sha256=surface['sha256'],map_scene_sha256=surface['scene'],
             png_sha256=digest(file),location=list(world(p['eye'])),target=list(world(p['focus'])),settings=shots[name])
        report_path.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
        print('wrote',name,flush=True)

run()
