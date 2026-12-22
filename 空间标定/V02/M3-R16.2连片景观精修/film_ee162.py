"""Projection and real-camera streaming for EEVEE on the integrated Intel graphics.
Only material and visibility changes on the current process. All saved master optics stay live in Cycles."""
import bpy,sys,math,os,json,time,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
from movie162 import track,release,raster,memory
import numpy as np
from mathutils import Vector
from earth162 import scalar,create,assign,times,plus,vector,scale,tint,pos,fade,rv,mix,clamp,inv
from reflect162 import DIR
def lake(s):
    water=next((o for o in s.objects if key(o)=='R15/CONTEXT/NORTH-LAKE'),None)
    if water is None:return
    m=water.material_slots[0].material
    if not m.name.startswith('R162/'):return
    t=m.node_tree
    out=next(z for z in t.nodes if z.type=='OUTPUT_MATERIAL')
    old=next(z for z in t.nodes if z.type=='BSDF_PRINCIPLED')
    # Keep time-varying wave normals and the identical world-space phase in all frames.
    normal=old.inputs["Normal"].links[0].from_socket
    camera=create(t,'ShaderNodeNewGeometry')
    x=vector(t,'REFLECT',scale(t,camera.outputs["Incoming"],-1.),normal)
    p=camera.outputs['Position']
    # Limit intersections to a finite lake-size envelope. Rectangular influence extends to
    # the visible mature tree trunks, beyond the coping by several metres.
    delta=vector(t,'SUBTRACT',p,(156.28,557.3,2.535))
    streams=[]
    for v,d in [((.9826,-.1858,0.),22.3),((.1858,.9826,0.),78.0)]:
        u=vector(t,'DOT_PRODUCT',delta,v)
        toward=vector(t,'DOT_PRODUCT',x,v)
        sign=scalar(t,'SIGN',toward)
        q=scalar(t,'DIVIDE',plus(t,d,times(t,rv(t,sign,-1.),u)),scalar(t,'MAXIMUM',.004,scalar(t,"ABSOLUTE",toward)))
        streams.append(q)
    hit=scalar(t,'MINIMUM',*streams)
    target=vector(t,"ADD",p,scale(t,x,hit))
    probe=read(DIR/'北湖光场.json');combined=None
    for i in range(4):
        a=probe["maps"][str(i)]
        probe_pos=a["origin"];name=DIR/a['file'];assert digest(name)==a['hash']
        im=bpy.data.images.load(str(name),check_existing=True)
        tmap=create(t,"ShaderNodeTexEnvironment")
        tmap.image=im;tmap.interpolation='Linear'
        axis=vector(t,'NORMALIZE',vector(t,"SUBTRACT",target,tuple(probe_pos)))
        # The upper hemisphere contains the actual campus geometry. Reflections aimed below
        # the local horizon are clamped to grazing, not allowed to sample the EXR border.
        axis=vector(t,"MAXIMUM",axis,(-1.,-1.,.0015))
        assign(t,tmap.inputs[0],axis);lookup=tmap.outputs[0]
        if combined is None:combined=lookup
        else:
            y=vector(t,'DOT_PRODUCT',p,(0.,1.,0.))
            a0=probe["maps"][str(i-1)]["origin"][1]
            blend=fade(t,y,a0-1.,probe_pos[1]+.9)
            combined=mix(t,blend,combined,lookup)
    f=create(t,"ShaderNodeFresnel");f.inputs["IOR"].default_value=1.333;assign(t,f.inputs["Normal"],normal)
    fac=clamp(t,rv(t,f.outputs[0],.919,.031))
    # Low-albedo base is lit by the actual sun and reflects the same HDR upper hemisphere.
    for a in list(out.inputs['Volume'].links):t.links.remove(a)
    old.inputs["Transmission Weight"].default_value=0.
    old.inputs["Base Color"].default_value=(.012,.038,.021,1.)
    old.inputs['Specular IOR Level'].default_value=.08
    mref=create(t,'ShaderNodeEmission');assign(t,mref.inputs[0],combined)
    a=create(t,'ShaderNodeMixShader')
    assign(t,a.inputs[0],fac);assign(t,a.inputs[1],old.outputs[0]);assign(t,a.inputs[2],mref.outputs[0])
    assign(t,out.inputs[0],a.outputs[0])
def clean(s):
    # Fixed film LOD. Keep real branches, ribbed leaves, the same grass type and soil at each site.
    # Subpixel dry litter, hair and grass are sampled closer to the travelling camera.
    changed=[]
    for o in s.objects:
        if not o.modifiers or o.type!='MESH':continue
        g=o.modifiers[0].node_group if o.modifiers[0].type=='NODES' else None
        if not g or g.name in changed:continue
        if key(o).startswith(('R16/PLANTING/TURF/','R152/TURF/','R13/TURF/','R162/SOIL/')):
            for n in g.nodes:
                if n.type=="MAP_RANGE" and n.inputs[1].default_value>3.:
                    n.inputs[1].default_value*=.61;n.inputs[2].default_value*=.61
                if n.type=='MATH' and n.operation=='LESS_THAN' and n.inputs[1].default_value>8.:
                    n.inputs[1].default_value*=.62
            changed.append(g.name)
    # Eliminate double shading of the far side of a closed leaf in rasterisation, not of thin grass.
    for m in bpy.data.materials:
        if m.get('r162_tissue') and not any(k in m.name for k in ('蕨','羽','麦冬','草本')):
            m.use_backface_culling=True
    for o in s.objects:
        if o.type=='LIGHT' and o.data.type!='SUN':
            if o.data.type=='AREA':
                o.data.use_custom_distance=True;o.data.cutoff_distance=9.8
                # Room radiosity: retain lamp color. This applies only to the real-time approximation.
                if 460<=o.location.y<=474. and 84<o.location.x<96.:
                    for f in list(o.data.animation_data.drivers) if o.data.animation_data else []:
                        if f.data_path=='energy':f.driver.expression='1.27*('+f.driver.expression+')'
    return len(changed)
def edit(s,spp,width,scale=.44):
    raster(s,False,spp)
    s.eevee.indirect_light_intensity=scale
    s.eevee.shadow_resolution_scale=.70;s.eevee.shadow_step_count=4
    s.eevee.shadow_pool_size='1024'
    s.render.image_settings.quality=97
    s.render.resolution_x=width;s.render.resolution_y=int(width*9/16)
    s.render.use_file_extension=True
    lake(s);clean(s)
    s.update_tag();s.view_layers[0].update();memory()
def render(first,last,spp,width,target,s,cam):
    path=read(track.TRACK)['points']
    target.mkdir(parents=True,exist_ok=True)
    s.frame_start=first;s.frame_end=last;s.frame_step=1
    s.camera=cam;s.render.filepath=str(target/"####")
    s.render.use_overwrite=True;s.frame_set(first)
    print('Animation',first,last,spp,width,flush=True)
    start=[time.time()]
    def finish(s,*args):
        i=s.frame_current;now=time.time();seconds=round(now-start[0],3)
        path_f=target/("%04d.jpg"%i)
        tick={"frame":i,"width":width,"spp":spp,"s":seconds,"utc":int(now),"sha256":digest(path_f),
            "camera":list(map(float,s.camera.matrix_world.translation)),"lens":float(s.camera.data.lens)}
        with (target/'帧记录.jsonl').open("a",encoding="utf-8") as f:
            f.write(json.dumps(tick,ensure_ascii=False)+'\n')
        print("frame",i,"elapsed",seconds,flush=True)
        start[0]=now
    bpy.app.handlers.render_write.append(finish)
    try:bpy.ops.render.render(animation=True)
    finally:bpy.app.handlers.render_write.remove(finish)
def run():
    p=argparse.ArgumentParser();p.add_argument('--master',default='样板三修')
    p.add_argument('--range',nargs=2,type=int);p.add_argument('--sector',nargs=2,type=int)
    p.add_argument('--width',type=int,default=3840);p.add_argument('--spp',type=int,default=2);p.add_argument('--indirect',type=float,default=.44)
    p.add_argument('--name',default='GPU')
    opt=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    first,last=opt.range;sectors=opt.sector or (first,last)
    which=OUT if opt.master=='final' else WORK/(opt.master+'.blend')
    bpy.context.preferences.edit.use_global_undo=False
    bpy.ops.wm.open_mainfile(filepath=str(which),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    path=read(track.TRACK)['points'];cam=track.camera(s,animate=opt.master!='final')
    s.frame_set(first);s.view_layers[0].update()
    calc=sectors
    if opt.master=='final' and first>=600:calc=(592,972) if first<959 else (948,1488)
    rec=release(s,cam,path[calc[0]-1:calc[1]:14]+[path[calc[1]-1]])
    if opt.master=='final' and first>=600:
        from lean162 import release_north
        rec["spatial"]=release_north(s,2 if first<959 else 3)
        rec['effective_sector']=calc
    edit(s,opt.spp,opt.width,opt.indirect)
    if opt.master=='final' and first>=600:
        s.eevee.shadow_pool_size='512'
        s.eevee.shadow_resolution_scale=.63
    target=WORK/opt.name
    target.mkdir(exist_ok=True)
    rec.update(base=digest(which),sector=sectors,first=first,last=last,track=digest(track.TRACK),
               spp=opt.spp,width=opt.width,indirect=opt.indirect,engine=s.render.engine,lod="RNA visibility and camera distance")
    write(target/("执行记录_%04d.json"%first),rec)
    render(first,last,opt.spp,opt.width,target,s,cam)
if __name__=="__main__":run()
