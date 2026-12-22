from pathlib import Path
import sys,bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base19 import *
from mathutils import Vector,Matrix
cams={'north':((56.15,14.2,19.84),(53.63,-1.35,20.48),35),'hall':((36.2,-90,19.7),(29,-140,25.7),39),'pavilion':((64.16,63.5,19.65),(66.86,80.35,21.3),32),'walk':((58.85,30.85,20.15),(64.6,66.4,19.7),32),'edge':((58.64,29.55,19.31),(60.7,36,18.5),35),'entry':((43.35,40.23,19.7),(28.2,43.1,20.85),32),'axis':((100,-165,98),(45,0,17),32),'top':((54,-29,455),(54,-29,15),-328),'wide':((234,-427,541),(56,-24,16),-557),'join':((52.6,23.7,19.85),(58.8,20.1,18.15),30)}
cams.update({'photo':((57.03,19.62,19.83),(53.63,-1.35,20.90),34),'stone':((65.03,71.14,18.90),(66.22,74.95,18.48),42),'vista':((90,-114,70),(51,0,17),35)})
cams.update({'eastwalk':((84.46,35.83,20.64),(89.33,73.77,21.73),29),'lowfork':((33.9,-109.4,18.86),(14.2,-124.3,20.76),31),'viewbell':((61.2,67.3,19.59),(67,80.3,20.47),29)})
cams.update({'facade':((37.64,-73.94,19.74),(29.1,-132.,25.53),40),'corner':((79.92,21.53,20.73),(102.,25.42,23.46),31)})
def frame(o,k):
 p,q,l=cams[k]
 if k=='wide':p=(280,-427,475);q=(98,-29,16);l=-578
 o.location=p;o.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler()
 o.data.type='ORTHO'if l<0 else 'PERSP'
 if l<0:o.data.ortho_scale=-l
 else:o.data.lens=l
 o.data.clip_start=.045;o.data.clip_end=1400
def main():
 args=sys.argv[sys.argv.index('--')+1:];kind,ver,width,samples=args[:4];names=args[4:]
 f=local if ver=='before'else TMP/'白模修正.blend'if ver=='repair'else final
 if ver.startswith('v191'):
    from sites191 import updated
    f=updated
 if ver.startswith('v192'):
    from survey192 import target
    f=target
    if ver=='v192white':f=TMP/'R192/轴线白审.blend'
 s=openfile(f);note('reopened',len(bpy.data.libraries),len(s.objects))
 white=kind=='white'
 out=QA/(ver+'_'+kind);out.mkdir(exist_ok=True)
 if white:
    for c in s.collection.children:
        if any(q in c.name for q in ['根系','林木','设施','光源','林缘','植被','对景大树','低篱','行道乔木','榕荫','鲜叶']):c.hide_render=True
    for o in s.objects:
        if key(o)in ['R186/AXIS/leaf','R186/AXIS/branches']:o.hide_render=True
    mat=bpy.data.materials.new('中性灰');mat.use_nodes=True;bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs[0].default_value=(.60,.61,.59,1);bs.inputs['Roughness'].default_value=.84
    s.view_layers[0].material_override=mat
    env=bpy.data.worlds.new('漫射');env.use_nodes=True;env.node_tree.nodes.get('Background').inputs[0].default_value=(.72,.765,.84,1);s.world=env
    light=bpy.data.lights.new('西北','SUN');light.energy=2.6;light.angle=.17
    sun=bpy.data.objects.new('西北',light);s.collection.objects.link(sun);sun.rotation_euler=(-.78,-.56,.39)
    s.view_settings.exposure=-.25
 else:
    s.view_settings.exposure=.30
    if not any(k in names for k in ('wide','axis','top')):
        for c in s.collection.children:
            if c.get('r19_borrow'):c.hide_render=False;c.hide_viewport=False
 cam=s.camera
 if not cam:raise RuntimeError('no cam')
 s.render.engine='CYCLES';s.cycles.samples=int(samples);s.cycles.device='CPU';s.cycles.use_denoising=True;s.cycles.max_bounces=2 if white else 5
 s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2;s.cycles.transparent_max_bounces=7;s.cycles.transmission_bounces=4;s.cycles.sample_clamp_indirect=6
 s.render.resolution_x=int(width);s.render.resolution_percentage=100
 s.render.threads_mode='FIXED';s.render.threads=10
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.film_transparent=False;s.render.use_compositing=False
 s.render.use_persistent_data=white and len(names)>1
 if not white:
    # Only carry nearby vegetation emitters into a human-scale inspection render.
    from clip19 import points
    import bmesh
    if any(k in names for k in ('wide','axis','top','overhead')):
        omit=[o for o in s.objects if o.name.startswith('R17_In_') or o.get('r192_role') in ('fine','epiphytes') or key(o)=='R190/AXIS/FRINGE' or o.get('r191_role')=='fine']
        if omit:bpy.data.batch_remove(ids=omit)
        gc()
    if all(cams[x][2]>0 and x!='axis' for x in names):
        omit=[]
        for o in s.objects:
            if o.type!='MESH':continue
            i=pid(o)
            if i is not None:
                if o.name.startswith('R17_In_') or i in [7,14,98,135,136,139,288]:omit.append(o);continue
                if i==5 and not any(k=='entry' for k in names) and not any(s in o.name.lower() for s in ('out','roof','wall','window','entry','brick','arch','door','slab','terr','柱','瓦','墙','外','窗')):omit.append(o)
        # Keep 005 whole. Restrict the memory cut to interiors and parts beyond the inspected view.
        omit=[o for o in omit if pid(o)!=5 and not (any(n in names for n in ('hall','lowfork','facade','eSouth')) and pid(o)in (135,136)) and not (('westHall'in names or 'westLawn'in names)and pid(o)in (14,7))]
        if ver.startswith('v192') and 'westHall' in names:
            # Keep both western halls and the eastern corner. Exclude the far southern edge in close checks.
            omit+= [o for o in s.objects if o.type=='MESH' and (pid(o) in (91,96,129,80) or (o.get('r192_role') in ('wood','fine','spray','epiphytes') and bounds(o)[4]<-66.))]
        if omit:bpy.data.batch_remove(ids=list(set(omit)))
        gc()
        for o in list(s.objects):
            if o.type!='MESH' or o.data.polygons or not o.data.vertices or o.get('r19_borrow') or o.get('r191_role')or o.get('r192_role'):continue
            a=points(o)
            test=np.zeros(len(a),bool)
            for x in names:test|=np.linalg.norm(a[:,:2]-np.asarray(cams[x][0][:2]),axis=1)<(185 if x=='photo'and len(a)<500 else 108 if x in ('walk','photo','north','hall')else 76)
            if not test.any():o.hide_render=True;continue
            if not test.all():
                bm=bmesh.new();bm.from_mesh(o.data);bm.verts.ensure_lookup_table()
                bmesh.ops.delete(bm,geom=[bm.verts[i]for i in np.flatnonzero(~test)],context='VERTS');bm.to_mesh(o.data);bm.free();o.data.update()
 for k in names:
    frame(cam,k);s.view_layers[0].update()
    s.render.resolution_y=round(int(width)*(1. if k=='top' else .86 if k=='wide' else .64))
    s.render.filepath=str(out/(k+'.png'))
    note('render',k)
    bpy.ops.render.render(write_still=True)
    dump(out/(k+'.json'),dict(source=f.name,camera=np.array(cam.matrix_world),lens=cams[k][-1],engine=s.render.engine,samples=int(samples),white=white))
    note('saved',k)
if __name__=='__main__':main()
