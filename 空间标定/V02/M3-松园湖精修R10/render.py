"""Reopen and render a selection of locked cameras without altering any geometry."""
import argparse
from pathlib import Path
import sys
from time import perf_counter

import bpy
sys.path.insert(0, str(Path(__file__).resolve().parent))
from scene_io import CONFIG, DATA, PILOT, PREVIEW, SCENE, WORK, digest, read, write


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--test", type=str)
    cli.add_argument("--views",nargs="+")
    cli.add_argument("--width",type=int,default=1104)
    cli.add_argument("--samples",type=int,default=22)
    cli.add_argument("--frame",type=int,default=1)
    cli.add_argument("--exposure",type=float)
    cli.add_argument("--draft-source",action="store_true")
    cli.add_argument("--delivery",action="store_true")
    cli.add_argument("--court-test",action="store_true")
    args=cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    source=PILOT/"复拟整合.blend" if args.draft_source else SCENE
    if args.court_test:
        source=WORK/"院景核对"/SCENE.name
    folder=WORK/args.test if args.test else PREVIEW
    folder.mkdir(parents=True,exist_ok=True)
    metadata=read((PILOT if args.draft_source else DATA)/"集成记录.json")
    if args.court_test:
        metadata=read(WORK/"院景核对"/"集成记录.json")
    if metadata["sha256"]!=digest(source):
        raise ValueError("场景与装配指纹不一致")
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(args.frame)
    scene.render.use_persistent_data=True
    scene.cycles.samples=args.samples
    scene.cycles.adaptive_threshold=.055 if args.samples<20 else .025
    scene.cycles.adaptive_min_samples=min(6,args.samples)
    scene.render.resolution_x=args.width
    scene.render.resolution_y=round(args.width*.625)
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_depth="8"
    base_exposure=scene.view_settings.exposure
    scheduled={c["key"][:2]:c for c in metadata["cameras"]}
    lookup=args.views or list(scheduled)
    index=folder/"出图记录.json"
    report=read(index) if index.exists() else {}
    if report.get("scene_sha256")!=metadata["sha256"]:
        report={"scene_sha256":metadata["sha256"],"images":{}}
    for i in lookup:
        key=scheduled[i]["key"]
        scene.camera=bpy.data.objects[key]
        if args.delivery:
            size,quality = {
                "01":(1536,32), "02":(1344,24), "03":(1152,20), "04":(1152,22),
                "05":(1152,25), "06":(1152,24), "08":(1568,18), "10":(1152,26),
                "13":(1152,24), "14":(1280,26), "16":(1344,25), "21":(1152,22),
                "23":(1440,30), "24":(1280,26)
            }.get(i,(1024,19))
            scene.render.resolution_x=size
            scene.render.resolution_y=round(size*.625)
            scene.cycles.samples=quality
            scene.cycles.adaptive_threshold=.034
        exposure=scheduled[i].get("exposure",base_exposure)
        scene.view_settings.exposure=exposure if args.exposure is None else args.exposure
        start=perf_counter()
        name=key if args.frame==1 else f"{key}_F{args.frame:03d}"
        output=folder/f"{name}.png"
        scene.render.filepath=str(output)
        print("LENS",key,"render",scene.render.resolution_x,scene.cycles.samples,flush=True)
        bpy.ops.render.render(write_still=True)
        report["images"][name]={"sha256":digest(output),"camera":key,"frame":scene.frame_current,
                              "samples":scene.cycles.samples,"width":scene.render.resolution_x,"engine":scene.render.engine,
                              "exposure":scene.view_settings.exposure,"seconds":round(perf_counter()-start,2)}
        write(index,report)
        print("SHOT",name,round(perf_counter()-start,1),flush=True)


if __name__=="__main__":
    main()
