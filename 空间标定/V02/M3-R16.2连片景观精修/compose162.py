"""Versioned local assembly from a verified contact patch and a read-only R16.1 save."""
from pathlib import Path
import sys,time,json,bpy,traceback
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
sys.path[:0]=[str(ROOT/k) for k in ("建筑年代","路面水景","生活细节")]
import site162,earth162,duff162,lamina162,sward162,architecture162,surfaces162,props162
from mathutils import Vector
from capture162 import key,fields
CACHE=WORK/"接地与材质.blend"
P1=WORK/"样板初稿.blend"
P2=WORK/"样板二修.blend"
P3=WORK/"样板三修.blend"
def checkpoint(scene,path,record,label):
    bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
    for lib in list(bpy.data.libraries):
        print("Library",lib.name,lib.users,len(lib.users_id),flush=True)
        if not lib.users_id:bpy.data.libraries.remove(lib)
    assert not bpy.data.libraries
    for im in bpy.data.images:
        if im.users and im.source=="FILE" and im.type=="IMAGE" and not im.packed_file:
            raise RuntimeError('Unpacked image '+im.name)
    scene["r162_base"]=BASE_HASH
    scene["edition"]=label
    scene["项目 · 调整说明"]="原始单栋与测绘只读。当前树形、土壤、照明与风化为展示推定。"
    scene.render.engine='CYCLES'
    scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100
    scene.cycles.denoising_use_gpu=False;scene.cycles.use_denoising=True
    scene.cycles.samples=64;scene.cycles.use_auto_tile=True;scene.cycles.tile_size=512
    scene.render.filepath="//renders/SC_"
    scene.view_settings.exposure=.20;scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    record.update(file=path.name,sha=digest(path),bytes=path.stat().st_size,objects=len(scene.objects),
                  packed=sum(bool(i.packed_file) for i in bpy.data.images),base=BASE_HASH)
    write(CHECK/(label+".json"),record)
    print("Saved",path.name,record["sha"],flush=True)
def reload(path,report):
    assert path.exists() and digest(path)==read(CHECK/(report+".json"))["sha"]
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    return bpy.context.scene
def execute(tag,record,fn):
    print("Start",tag,flush=True);t=time.time()
    try:
        record[tag]=fn()
    except Exception:
        print(traceback.format_exc(),flush=True);raise
    record[tag+"_s"]=round(time.time()-t,3)
    print("End",tag,record[tag+"_s"],flush=True)
def core():
    white=read(CHECK/"接地白模预审.json")
    assert white["passed"] and white["white_patch"]==digest(site162.PATCH) and white["scene"]==digest(BASE)==BASE_HASH
    s=site162.open_white()
    audit={"contact":white["white_patch"]}
    execute("root",audit,lambda:site162.adjust_roots(s))
    execute("arch",audit,lambda:architecture162.apply(s))
    execute("road",audit,lambda:surfaces162.apply(s))
    execute("prop",audit,lambda:props162.apply(s))
    s.frame_set(1);s.view_layers[0].update()
    for name,mod in (("road",surfaces162),("arch",architecture162),("prop",props162)):
        m=mod.review(s);print("first check",name,m["passed"],str(m.get("faults",m.get("errors",[])))[:530],flush=True)
        write(CHECK/(name+"装配检查.json"),m)
        assert m["passed"],m.get("faults",m.get("errors",[]))
    checkpoint(s,CACHE,audit,"整区结构与材质")
def prelight(scene):
    scene.camera=next(o for o in scene.objects if o.name.startswith('C02_') and o.type=="CAMERA")
    scene["照明 · 00 时段"]=0
    scene.frame_set(1);bpy.context.view_layer.update()
def green():
    s=reload(CACHE,"整区结构与材质");report={}
    prelight(s)
    floor,hard=duff162.grounds(s)
    execute("earth",report,lambda:earth162.apply(s))
    execute("grass",report,lambda:sward162.apply(s,lambda x,y:duff162.sample(floor,x,y)))
    execute("scatter",report,lambda:duff162.apply(s,floor,hard))
    execute("leaves",report,lambda:lamina162.apply(s))
    # Clean only orphaned prototype banks in this in-memory branch.
    bpy.data.orphans_purge(do_recursive=True)
    print("Trees and understory",report["scatter"],report["leaves"]["leaves"],flush=True)
    checkpoint(s,P1,report,"样板初稿")
def revise():
    import landing162,weather162,bark162,herb162
    s=reload(P1,"样板初稿")
    gate=read(CHECK/"松园湖踏步预审.json")
    assert gate["script_sha256"]==digest(Path(landing162.__file__))
    rep={}
    execute("landing",rep,lambda:landing162.apply(s))
    execute("bark",rep,lambda:bark162.apply(s))
    execute("herb",rep,lambda:herb162.apply(s))
    execute("lighting",rep,lambda:weather162.apply(s))
    for i,c in ((0,0.),(0,1.),(1,0.),(2,0.),(0,0.)):
        weather162.set_state(s,i,c)
    checkpoint(s,P2,rep,"样板二修")
def far():
    import depth162
    s=reload(P2,"样板二修")
    rep={}
    execute("depth",rep,lambda:depth162.apply(s))
    checkpoint(s,WORK/"连片远景.blend",rep,"连片远景")
def third():
    import third162
    s=reload(WORK/'连片远景.blend','连片远景');rep={}
    execute("third",rep,lambda:third162.execute(s))
    checkpoint(s,P3,rep,"样板三修")
if __name__=="__main__":
    if "--third" in sys.argv:third()
    elif "--depth" in sys.argv:far()
    elif "--green" in sys.argv:green()
    elif "--revise" in sys.argv:revise()
    else:core()
