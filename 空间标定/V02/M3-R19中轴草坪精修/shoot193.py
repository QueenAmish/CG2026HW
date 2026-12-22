import sys,math,bpy,time,numpy as np,bmesh
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base193 import *
from probe19 import *
from mathutils import Vector,Matrix
def reseat(s):
    survey=Surface(s);jobs=rec('初选相机.json');audit={}
    for arg in jobs:
        k,_,p,q,f,mode=arg
        z,kind,m,*_=survey.hit(*p[:2],top=38.,low=5.)
        if z<0:note('outside',k);continue
        if mode=='eye':p[2]=z+1.63
        elif z+1.4>p[2]:p[2]=z+1.63
        audit[k]=dict(station=p,support=m,level=z,height=p[2]-z)
    log('地面机位记录.json',audit);log('锁定相机.json',jobs)
def trim(s,which,shots,clay=False):
    active={int(i) for z,n,values in zones if z in which for i in values}
    treehosts=[];drop=[];g=groups(s)
    anchors=np.array([q[2][:2]for q in shots]);aims=np.array([q[3][:2]for q in shots])-anchors
    aims/=np.linalg.norm(aims,axis=1)[:,None]
    def seen(v,radius,limit=120):
        p=v[:,None,:]-anchors;dist=np.linalg.norm(p,axis=2);dot=(p*aims).sum(2)
        return ((dist<limit+radius)&((dist<25+radius)|(dot>dist*.50-1.45*radius))).any(1)
    # Cull unobserved geometry for stills only. The model remains intact.
    for c in s.collection.children:
        if c.get('r19_borrow'):c.hide_viewport=False;c.hide_render=False
    s.view_layers[0].update()
    for o in list(s.objects):
        if o.type=='LIGHT' and o.data.type!='SUN'and o.data.energy<.002:drop.append(o);continue
        if o.type=='CAMERA' and o!=s.camera:drop.append(o);continue
        if o.type!='MESH':continue
        num=pid(o)
        if num in (5,14)and o.name.startswith(('537.L1.','537.L2.','537.L3.','537.B1.','005.L1-','005.L2-','005.L3-','005.L4-')):
            drop.append(o);continue
        if o.name.startswith('R17_In_'):drop.append(o);continue
        if o.get('r193_role')=='twigs' and not seen(np.array([np.array(bounds(o))[:2]+(np.array(bounds(o))[3:5]-np.array(bounds(o))[:2])*.5]),5.,53)[0]:
            drop.append(o);continue
        if num and num not in active:
            if num in [14,5]and num not in active and not (which&{'01','02','06','14','03','13'}):drop.append(o);continue
            v=bounds(o);x,y=(v[0]+v[3])/2,(v[1]+v[4])/2
            size=math.hypot((v[0]-v[3])/2,(v[1]-v[4])/2)
            if not seen(np.array([[x,y]]),size,111)[0]:drop.append(o);continue
        if clay and any(k in g.get(o,'') for k in ['乔木','鲜叶','林缘','林木','根系','大树','低篱','设施','借景']):drop.append(o);continue
        if not o.data.polygons and len(o.data.vertices):
            v=xyz(o);far=(105 if len(v)<=800 else 55)
            if o.get('r193_role')=='anchor'and '林下' in o.name:far=44
            if o.get('r192_role')in ('spray','epiphytes') or o.get('r191_role')=='shoots':far=77
            near=seen(v[:,:2],9,far)
            if not near.any():drop.append(o)
            elif not near.all():treehosts.append((o,near))
        elif o.get('r191_role') or o.get('r192_role') or o.get('r192_connected'):
            b=bounds(o);p=np.array([[(b[0]+b[3])/2,(b[1]+b[4])/2]])
            if not seen(p,math.hypot(b[3]-b[0],b[4]-b[1])*.6,101)[0]:drop.append(o)
    if drop:bpy.data.batch_remove(ids=drop)
    for o,near in treehosts:
        if o.data.users>1:o.data=o.data.copy()
        m=o.data;bm=bmesh.new();bm.from_mesh(m);bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=[bm.verts[i]for i in np.flatnonzero(~near)],context='VERTS')
        bm.to_mesh(m);bm.free();m.update()
    gc()
    note('view set',len(s.objects),len(drop),len(treehosts))
def shoot():
    args=sys.argv[sys.argv.index('--')+1:]
    stage,w,samples=args[:3];p=prev if stage in ['before','clay','pilot']else dest
    s=openfile(p);note('opened',stage,len(s.objects))
    if stage=='pilot':
        from assemble193 import build
        build(s)
    if not (qdir/'锁定相机.json').exists():reseat(s)
    shots=[v for v in rec('锁定相机.json')if v[0] in args[3:]or v[0][:2]in args[3:]]
    assert shots
    out=qdir/stage;out.mkdir(exist_ok=True)
    trim(s,set(x[0][:2]for x in shots),shots,stage.startswith('clay'))
    if stage.startswith('clay'):
        m=bpy.data.materials.new('neutral');m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF')
        bs.inputs[0].default_value=(.51,.54,.52,1);bs.inputs['Roughness'].default_value=.87;s.view_layers[0].material_override=m
    cam=s.camera;cam.data.type='PERSP';cam.data.clip_end=1300;cam.data.clip_start=.06
    s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=int(samples);s.cycles.use_denoising=True
    s.cycles.max_bounces=4;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2;s.cycles.transparent_max_bounces=6;s.cycles.transmission_bounces=4;s.cycles.sample_clamp_indirect=5.
    s.render.threads_mode='FIXED';s.render.threads=11;s.render.use_persistent_data=True
    s.render.resolution_x=int(w);s.render.resolution_y=round(int(w)*.625);s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
    s.render.use_compositing=False;s.view_settings.exposure=.34
    for k,name,pos,aim,l,mode in shots:
        cam.location=pos;cam.rotation_euler=(Vector(aim)-Vector(pos)).to_track_quat('-Z','Y').to_euler();cam.data.lens=l
        s.view_layers[0].update();path=out/(k+'.png');s.render.filepath=str(path)
        note('start',k)
        bpy.ops.render.render(write_still=True)
        dump(path.with_suffix('.json'),dict(name=name,camera=np.array(cam.matrix_world),lens=l,source=p.name,stage=stage,mode=mode,width=w,samples=samples,hash=sha(path)))
        if stage in ('after','meter'):
            # Ask Blender's own film output for a second exposure from the same linear render.
            # This does not alter either of the paired controls or the saved edition.
            table={'03b':2.35,'03c':1.56,'04a':1.62,'06d':1.12,'08a':1.46,'10d':1.38,'11b':1.32,'11d':1.95,'12a':2.49,'12b':1.96,'12d':1.82,'12e':1.64,'13b':1.48,'13c':1.06,'14b':1.13}
            extra=table.get(k,.82)
            bright=qdir/'exposure';bright.mkdir(exist_ok=True)
            initial=s.view_settings.exposure
            s.view_settings.exposure=initial+extra
            bpy.data.images['Render Result'].save_render(str(bright/(k+'.png')),scene=s)
            dump(bright/(k+'.json'),dict(shot=k,ev=extra,original_ev=initial,effective=s.view_settings.exposure,lens=l,matrix=np.array(cam.matrix_world)))
            s.view_settings.exposure=initial
        note('ok',k)
if __name__=='__main__':shoot()
