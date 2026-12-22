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
base=root=here.parent
dest=root/'visual';dest.mkdir(exist_ok=True)
def data(f):return json.loads((root/f).read_text(encoding='utf8'))
b=data('骨架.json');m=data('model.json');site=data('R17原位设计.json')
views=json.loads((base/'机位.json').read_text('utf8'))
surface={'sha256':site['window_sha'],'scene':site['source']}
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def map_context(sc,pbr=False):
    if pbr:
        with bpy.data.libraries.load(str(root/'model.blend'),link=False) as (src,dst):
            dst.collections=['R17_Surface_Review_000014']
        sc.collection.children.link(dst.collections[0])
    for o in sc.objects:
        if o.get("role")!="site":continue
        o['role']='map_context'
        if pbr:
            for mat in o.data.materials:
                mat.diffuse_color=(.24,.32,.133,1) if o['component_id'].endswith('soil') else (.34,.316,.294,1)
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
def clip(sc,anchor,normal,exclude_land=False,soil_section=False):
    plane=world(anchor);normal=direction(*normal)
    for o in list(sc.objects):
        if o.type!='MESH':continue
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
        res=bmesh.ops.bisect_plane(bm,geom=(*bm.verts,*bm.edges,*bm.faces),dist=.000005,
                   plane_co=pt,plane_no=n,clear_outer=True,clear_inner=False)
        boundary=[e for e in res['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
        if boundary and o.get('role')=='map_context' and soil_section:
            # Only the public context is cut, outside the entire 537 envelope. Trace
            # the cut edge down to a neutral section face to make a finite elevation.
            # No new walking terrain is emitted. The cut face only belongs to this temporary section.
            section_mat=bpy.data.materials.new('Diagnostic soil section')
            section_mat.diffuse_color=(.621,.621,.621,1)
            mesh.materials.append(section_mat)
            for e in boundary:
                a,b=e.verts
                if (a.co-b.co).xy.length<.00003:continue
                low=(o.matrix_world.inverted()@Vector((0,0,13.55))).z
                c1=bm.verts.new((b.co.x,b.co.y,low))
                c2=bm.verts.new((a.co.x,a.co.y,low))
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
    # Directly reopen the PBR library, with the separate R17 reference window.
    bpy.ops.wm.open_mainfile(filepath=str(root/'scene.blend'),load_ui=False)
    sc=bpy.context.scene
    map_context(sc,True)
    sc.render.engine='CYCLES';sc.cycles.samples=12;sc.cycles.use_denoising=True
    sc.cycles.device='CPU';sc.cycles.max_bounces=5
    sc.world.use_nodes=True;ambient=sc.world.node_tree.nodes.get('Background')
    ambient.inputs['Color'].default_value=(.7,.819,1.,1);ambient.inputs['Strength'].default_value=.66
    sun=bpy.data.lights.new('Day','SUN');sun.energy=2.6;sun.angle=.114;sun.color=(1.,.902,.778)
    o=bpy.data.objects.new('Day',sun);sc.collection.objects.link(o)
    o.rotation_euler=direction(.594,-.897,-.813).to_track_quat('-Z','Y').to_euler()
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=.32
    if name.startswith('PBR_inside'):
        for p in [[-9,-4.35,21.786],[-5,-4.35,21.786],[-1,-4.35,21.786]]:
            l=bpy.data.lights.new('Interior area','AREA');l.size=2.45;l.energy=272
            o=bpy.data.objects.new('Interior',l);sc.collection.objects.link(o);o.location=world(p)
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
        if color:sc=beauty(name);active=True
        elif sc is None or active:sc=studio();active=False
        if not color:
            detail=name.startswith(('mic_','joint_'))
            sc.display.matcap_ssao_distance=.035 if detail else .425
            sc.display.matcap_ssao_samples=36 if detail else 20
            sc.display.render_aa='16' if detail else '8'
        if section:clip(sc,*section);active=True
        camera(sc,**p);file=dest/(name+'.png');sc.render.filepath=str(file)
        bpy.ops.render.render(write_still=True)
        report[name]=dict(model_sha256=color_sha if color else model_sha,source='scene.blend' if color else 'model.blend',
             surface_sha256=surface['sha256'],map_scene_sha256=surface['scene'],
             png_sha256=digest(file),location=list(world(p['eye'])),target=list(world(p['focus'])),settings=shots[name])
        report_path.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
        print('wrote',name,flush=True)

run()
