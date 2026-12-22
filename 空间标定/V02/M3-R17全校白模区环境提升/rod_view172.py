"""Neutral-light micro-inspection from the same saved mesh. Each pair changes only
the display modifier state. Curves and caps shown are measured from the solid object."""
from pathlib import Path
import sys,bpy,numpy as np,math,os
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rod_install172 import *
OUTDIR=STATIC/'细杆近核';OUTDIR.mkdir(exist_ok=True)
VIEWS={
    'lecture':('000050_x0000',0,None,.61,'body'),
    'collar':('000050_x0000',0,None,.143,'elbow'),
    'seminar':('000289_x0000',0,None,.368,'body'),
    'cradle':('000289_x0000',0,None,.139,'foot'),
    'chair':('000287_x0000',0,None,.399,'body'),
    'post':('000067_x0001',0,None,.376,'body'),
    'stair':('000039_x0004',0,(-.89,.65,.75),.72,'elbow'),
    'lobby':('000015_x0000',0,(.96,.81,.62),.583,'elbow'),
    'rail':('000053_x0023',0,(.82,-.63,.54),.73,'elbow'),
    'gallery':('000288_x0001',0,(-1,-.53,.31),.618,'elbow'),
    'grille':('000045_x0000',0,(.41,1,.62),.378,'elbow'),
    'mid':('000074_x0000',0,(.44,.8,.85),.737,'elbow')
}
def norm(v):return v/np.linalg.norm(v)
def show(k,d,a,back=False):
    ident,j,v,span,mode=VIEWS[k];pair=d[ident];r=pair['piece_order'][j]
    p=np.array(r['origin']);q=np.array(r['finish']);b=np.array(r['near'])
    if v is None:
        f=norm((q-p)*[1,1,0])
        v=norm(np.cross(f,[0,0,1]))+.33*f+np.array([0,0,.318])
    v=np.array(v,dtype=float)
    if back:v[:2]*=-1;v[2]=.18
    if mode=='body':
        addr=p*.481+q*.519
        if k in ('seminar','lecture'):addr[2]=p[2]*.537+q[2]*.463
    elif mode=='foot':addr=p+np.array([0,0,.017])
    else:addr=b
    if k=='collar':addr+=.016*norm(q-p)
    if k=='gallery':addr[2]-=.089
    return ident,addr,norm(v),span,r
def lighting(s):
    s.world=bpy.data.worlds.new('中性世界');w=s.world;w.use_nodes=True
    bg=w.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value=(.76,.806,.85,1);bg.inputs['Strength'].default_value=.56
    lum=[]
    for name,color in [('主',(1.,.934,.838)),('辅',(.743,.868,1.)),('高光',(1.,.985,.962))]:
        d=bpy.data.lights.new(name,'AREA');o=bpy.data.objects.new(name,d)
        d.color=color;d.shape='RECTANGLE';s.collection.objects.link(o);lum.append(o)
    cam=bpy.data.objects.new('杆件检验',bpy.data.cameras.new('等比微距'))
    cam.data.type='ORTHO';s.collection.objects.link(cam);s.camera=cam
    m=bpy.data.materials.new('暖白陶土');m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(.55,.538,.515,1.)
    bs.inputs['Specular IOR Level'].default_value=.351;bs.inputs['Roughness'].default_value=.428
    s.view_layers[0].material_override=m
    return cam,lum
def point(o,focus,location):
    o.location=location;o.rotation_euler=Vector(focus-location).to_track_quat('-Z','Y').to_euler()
def set_cam(cam,lights,addr,v,span,source):
    p=addr+v*3.*span
    cam.data.ortho_scale=span
    cam.data.clip_start=span*2.39;cam.data.clip_end=span*4.60
    point(cam,addr,p)
    r=norm(np.cross([0,0,1.],v));up=norm(np.cross(v,r))
    for obj,(energy,sx,sy,x,y,z)in zip(lights,[(26.,1.2,.58,.76,-.73,1.23),(9.,1.6,1.28,1.02,1.4,.02),(22.,.38,1.,-.56,.63,.828)]):
        point(obj,addr,addr+(v*x+r*y+up*z)*span)
        obj.data.energy=energy*span**2;obj.data.size=sx*span;obj.data.size_y=sy*span
def main():
    args=sys.argv[sys.argv.index('--')+1:]
    width=int(args[0]);n=int(args[1]);viewnames=[q for q in args[2:]if q in VIEWS]or list(VIEWS)
    reverse='back'in args;record=read(TRIALLOG)
    src=TRIAL;details=record['details'];stamp=record['sha']
    district=next((x.split('=',1)[1]for x in args if x.startswith('district=')),None)
    if district:
        rr=read(VER/'全图原位重开.json' if district=='full' else VER/'连片实核'/(district+'.json'))
        src=REV/rr['relative_file'];stamp=rr['scene'];details=read(SHAPES/'细杆与弯接'/(district+'.json.gz'))
    assert digest(src)==stamp
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    items={o[KEY]:o for o in s.objects if o.get(KEY)}
    assert {VIEWS[k][0]for k in viewnames}<=set(items)
    root={items[VIEWS[k][0]]for k in viewnames}
    for col in list(s.collection.children):s.collection.children.unlink(col)
    for q in list(s.collection.objects):s.collection.objects.unlink(q)
    for o in root:s.collection.objects.link(o);o.hide_render=True
    bpy.data.orphans_purge(do_recursive=True);s.view_layers[0].update()
    s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=n;s.cycles.max_bounces=4
    s.cycles.diffuse_bounces=3;s.cycles.use_denoising=True;s.cycles.adaptive_threshold=.041
    s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_min_samples=min(8,n)
    s.render.threads_mode='FIXED';s.render.threads=3;s.render.resolution_x=width;s.render.resolution_y=round(width*.795)
    s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=-.43
    s.render.film_transparent=False;s.render.use_persistent_data=False
    cam,lum=lighting(s)
    for k in viewnames:
        ident,addr,d,span,r=show(k,details,items,reverse)
        o=items[ident];o.hide_render=False;md=o.modifiers[MOD]
        set_cam(cam,lum,addr,d,span,o.name)
        for live in ([True]if reverse else[False,True]):
            md.show_render=md.show_viewport=live
            s.view_layers[0].update();dg=bpy.context.evaluated_depsgraph_get()
            m=o.evaluated_get(dg).data;assert bool(m.attributes.get(FACE))==live
            label=k+'_'+('back'if reverse else 'after'if live else 'before')
            if district:label+='_map'
            path=OUTDIR/(label+'.png');s.render.filepath=str(path)
            bpy.ops.render.render(write_still=True)
            write(path.with_suffix('.json'),dict(file=src.relative_to(REV).as_posix(),input_sha=stamp,image_sha=digest(path),id=ident,
                component=r['raw_source'],old=o['r172_rod_source'],focus=addr,cam=np.array(cam.matrix_world),span_m=span,
                use_revision=live,diagnostic='原构件与同网格其余实物，取统一白模表面和正交检查光，按镜头裁剪。'))
            print('rod view',label,flush=True)
        o.hide_render=True
if __name__=='__main__':main()
