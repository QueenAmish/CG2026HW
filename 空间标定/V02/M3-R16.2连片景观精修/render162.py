"""Reopen the requested stage and render a reproducible view. Does not save changes to the file."""
from pathlib import Path
import sys,argparse,bpy,time
import mathutils
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
def run():
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=("base","white","seam","final","trial","p2","p3","p4","p5","micro","core","far","lip"))
    p.add_argument("name");p.add_argument("width",type=int);p.add_argument("spp",type=int)
    p.add_argument("keys",nargs="+");p.add_argument("--time",type=int,default=0)
    p.add_argument("--full",action="store_true")
    p.add_argument("--cloud",type=float,default=0.)
    p.add_argument("--rain",type=float,default=0.)
    p.add_argument("--spray",action="store_true")
    p.add_argument("--shot-frame",type=int,default=1)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.stage in ("white","seam"):
        import site162
        scene=site162.open_white();source=site162.PATCH
        if args.stage=="seam":
            import landing162
            before=landing162.measure(scene);after=landing162.apply(scene)
            write(CHECK/"松园湖踏步预审.json",{"before":before,"after":after,"script_sha256":digest(Path(landing162.__file__))})
    else:
        source={"base":BASE,"final":OUT,"trial":WORK/"样板初稿.blend","p2":WORK/"样板二修.blend","p3":WORK/"样板三修.blend","p4":WORK/"样板四修.blend","p5":WORK/"样板五修.blend","micro":WORK/"林下细叶.blend","core":WORK/"接地与材质.blend","far":WORK/"连片远景.blend","lip":WORK/"压边修订.blend"}[args.stage]
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
        scene=bpy.context.scene
    stamp=digest(source)
    white=args.stage in ("white","seam")
    if white:
        for o in scene.objects:
            if o.type!="MESH":continue
            k=key(o)
            if any(m.type=="NODES" for m in o.modifiers) or k.startswith(("R15/GREEN/","R151/LANDSCAPE/","R152/","R16/TREES/","R161/HABITAT/","R12/PLANT/","R10-T-","R10-U-")) and not k.startswith(("R152/SHORE/MORTAR","R152/SHORE/CAP","R152/NORTH/FOREGROUND-PIER")):
                o.hide_viewport=True;o.hide_render=True
            tone=.47 if k=="R15/CONTEXT/GROUND" or o.data.attributes.get("source_surface_code") else .72
            o.color=(tone,tone,tone*.975,1)
        scene.render.engine="BLENDER_WORKBENCH"
        shade=scene.display.shading
        shade.type="SOLID";shade.color_type="OBJECT";shade.light="STUDIO"
        shade.show_shadows=False;shade.show_cavity=True;shade.cavity_type="BOTH"
        scene.display.render_aa="5";scene.view_settings.view_transform="Standard";scene.view_settings.look="None"
        scene.view_settings.exposure=0.
    else:
        scene.render.engine="CYCLES"
        scene.cycles.device="CPU";scene.cycles.debug_use_compact_bvh=True
        scene.cycles.samples=args.spp;scene.cycles.use_denoising=True
        scene.cycles.denoising_use_gpu=False;scene.cycles.use_auto_tile=True;scene.cycles.tile_size=512
        scene.render.use_persistent_data=True;scene.cycles.adaptive_threshold=.033
        scene.cycles.adaptive_min_samples=5
        scene.view_settings.exposure=.20
    scene["照明 · 00 时段"]=args.time;scene.frame_set(1);scene.update_tag()
    if "R16.2 · 云量" in scene and not white:
        import weather162
        weather162.set_state(scene,args.time,args.cloud,args.rain)
    if args.spray:
        scene['超泉 · 水柱演示']=True
        scene.update_tag()
        scene.frame_set(args.shot_frame);scene.view_layers[0].update()
    scene.render.resolution_percentage=100;scene.render.resolution_x=args.width;scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_depth="8"
    scene.view_layers[0].update()
    if not white and not args.full:
        from stream16 import prepare
        budget=prepare(scene,args.keys)
    else:budget={}
    d=VIS/args.name;d.mkdir(exist_ok=True)
    rec=d/"出图记录.json"
    info=read(rec) if rec.exists() else {}
    if info.get("sha")!=stamp:info={"sha":stamp,"base":BASE_HASH,"stage":args.stage,"views":{}}
    for cam in args.keys:
        o=next(i for i in scene.objects if i.type=="CAMERA" and i.name.startswith(cam+"_"))
        ratio=.79 if o.data.type=="ORTHO" else 2/3 if cam=='J01' else .667 if cam=='F01' and args.name in ('定稿大幅','北湖匹配原图') else .625
        scene.camera=o;scene.render.resolution_y=round(args.width*ratio)
        scene.frame_set(args.shot_frame);scene.view_layers[0].update()
        out=d/(o.name+".png");scene.render.filepath=str(out)
        start=time.time();print("render",cam,flush=True)
        bpy.ops.render.render(write_still=True)
        info["views"][cam]={"file":out.name,"view":[v for r in o.matrix_world for v in r],"lens":o.data.lens,
                          "width":args.width,"height":scene.render.resolution_y,"seconds":round(time.time()-start,3),
                          "hash":digest(out),"spp":args.spp,"phase":args.time,"working_set":budget,
                          "cloud":args.cloud,"rain":args.rain,"exposure":scene.view_settings.exposure,"spray":args.spray,"frame":args.shot_frame}
        write(rec,info)
if __name__=="__main__":run()
