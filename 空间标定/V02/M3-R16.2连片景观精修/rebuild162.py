"""Rebuild in a NEW directory only. The shipped final master stays immutable."""
from project162 import *
import os,sys,shutil,subprocess,argparse,datetime
from pathlib import Path
from spool162 import BLENDER
def duplicate(src,dst):
    dst.parent.mkdir(exist_ok=True,parents=True)
    if dst.exists():raise FileExistsError(dst)
    shutil.copyfile(src,dst)
def ingredients():
    for p in ROOT.glob('*.py'):yield p
    for key in ('随包工具','参数','地表扫描','天空','建筑年代','路面水景','生活细节'):
        for p in (ROOT/key).rglob('*'):
            if not p.is_file() or any(q in p.relative_to(ROOT).parts for q in ('__pycache__','工作','局部复验')):continue
            if p.suffix.lower() in ('.py','.json','.geojson','.jpg','.npz','.png','.hdr','.csv','.exr') and ('逐栋' not in p.parts or p.suffix=='.json'):yield p
    for q in ('草簇索引.json','草簇.npz','地表索引.json','乔木索引.json'):
        yield WORK/q
    for q in ('接地白模预审.json','白模补件记录.json','松园湖踏步预审.json','远景数据.json','白模跟随预审.json'):
        yield CHECK/q
    yield ROOT/'北湖岸坡与两区收边_白模补件.blend'
    yield BASE
    yield R16/'西廊近景R16.1/参数/根冠与路侧保留域.png'
    yield R16/'材质/树皮纹理与许可.json'
    for p in (R16/'材质/树皮').glob('*'):
        if p.is_file():yield p
    for n in ('grass_Color.jpg','grass_NormalGL.jpg'):yield R152/'材质'/n
def create_target(folder,verify=False):
    target=Path(folder).resolve()
    if target.exists():raise FileExistsError("请选择尚不存在的空目录。 "+str(folder))
    if not BLENDER.exists():raise FileNotFoundError('请通过环境变量 BLENDER_PATH 指定 Blender 5.2。')
    if not verify and shutil.disk_usage(target.parent).free<13_900_000_000:raise OSError('完整分步重建约需 14 GB 可用空间。')
    src=list(ingredients())
    unseen=[str(f) for f in src if not f.is_file()]
    if unseen:raise FileNotFoundError(unseen)
    assert digest(BASE)==BASE_HASH
    target.mkdir()
    for f in src:duplicate(f,target/f.relative_to(V02))
    dest=target/ROOT.name
    print('Staged',len(src),'files at',dest,flush=True)
    return dest
def rebuild(dest,probe_only=False):
    steps=[("portable162.py",["--modules"])] if probe_only else [
        ("compose162.py",[]),("compose162.py",["--green"]),("compose162.py",["--revise"]),
        ("compose162.py",["--depth"]),("compose162.py",["--third"]),("optical162.py",[]),
        ("fourth162.py",[]),("micro162.py",[]),("fifth162.py",[]),("seal162.py",[]),("edge_seal162.py",[]),
        ("promote162.py",[]),("proof162.py",[]),("routeproof162.py",[]),("portable162.py",[])]
    logs=dest/'工作';logs.mkdir(exist_ok=True)
    cases=[]
    for j,(script,args) in enumerate(steps):
        log=logs/('重算%02d_%s.log'%(j,script.split('.')[0]))
        cmd=([sys.executable,'-B',str(dest/script)]+args if script=='promote162.py' else
             [str(BLENDER),'--background','--factory-startup','--disable-autoexec','--threads','13','--python-exit-code','1',
              '--python',str(dest/script),'--',*args])
        now=datetime.datetime.now(datetime.timezone.utc)
        print(now.isoformat(timespec="seconds"),script,args,flush=True)
        with log.open('wb') as f:
            v=subprocess.run(cmd,cwd=dest,stdout=f,stderr=subprocess.STDOUT,env={**os.environ,"PYTHONIOENCODING":"utf-8","PYTHONDONTWRITEBYTECODE":"1"})
        status=v.returncode;cases.append([j,script,args,status,(datetime.datetime.now(datetime.timezone.utc)-now).total_seconds()])
        write(dest/'分步再建.json',cases)
        if status:
            print(log.read_text(encoding="utf8",errors="replace")[-1200:],flush=True);raise SystemExit(status)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('new_directory');ap.add_argument('--probe-only',action='store_true')
    a=ap.parse_args()
    dest=create_target(a.new_directory,a.probe_only);rebuild(dest,a.probe_only)
    print("Output",str(dest),flush=True)
