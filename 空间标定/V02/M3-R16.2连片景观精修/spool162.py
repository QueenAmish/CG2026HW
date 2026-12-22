"""Recoverable local animation runner. Consecutive film batches overlap on purpose.
Startup and frames are logged separately. A verified image is never redrawn on a routine resume."""
from project162 import *
import argparse,os,subprocess,time,shutil
from datetime import datetime,timezone
from PIL import Image
import cinema162
BLENDER=Path(os.environ.get("BLENDER_PATH",r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"))
# Inclusive first/last, then the padded range used to decide film residency.
SECTORS=[(1,601,1,720),(600,960,505,1062),(959,1488,824,1488)]
PR=WORK/'漫游逐帧'
FPS=24
def load_done(d,verify=True):
    try:lines=(d/'帧记录.jsonl').read_text(encoding='utf8').splitlines()
    except OSError:return {}
    out={}
    for line in lines:
        try:r=json.loads(line)
        except Exception:continue
        f=d/("%04d.jpg"%r["frame"])
        if not f.is_file() or f.stat().st_size<30000:continue
        if verify:
            if digest(f)!=r["sha256"]:continue
            try:
                with Image.open(f) as im:
                    if im.size!=(r['width'],int(r['width']*9/16)):continue
                    im.verify()
            except Exception:continue
        out[r['frame']]=r
    return out
def intervals(seq):
    if not seq:return
    a=b=seq[0]
    for v in seq[1:]:
        if v>b+1:yield (a,b);a=v
        b=v
    yield (a,b)
def folder(i):return PR/("段%02d"%(i+1))
def locate(idx):
    if idx<=600:return folder(0)/('%04d.jpg'%idx)
    elif idx<=959:return folder(1)/('%04d.jpg'%idx)
    else:return folder(2)/('%04d.jpg'%idx)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--index",type=int,nargs='+',default=[1,2,3])
    parser.add_argument("--spp",type=int,nargs=3,default=[4,4,4])
    parser.add_argument("--width",default=3840,type=int)
    parser.add_argument("--until",default=1488,type=int)
    parser.add_argument("--from-frame",default=1,type=int)
    parser.add_argument("--indirect",default=.446,type=float)
    opt=parser.parse_args()
    assert BLENDER.exists() and 1<=opt.until<=1488 and 1<=opt.from_frame<=opt.until
    assert digest(OUT)==read(CHECK/"完整母版.json")['sha']==read(CHECK/"路线与细件.json")['sha']
    assert read(CHECK/"主审回读.json")['passed'] and read(CHECK/"路线与细件.json")["passed"]
    assert read(ROOT/"光照缓存/北湖光场.json")["sha"]==digest(OUT)
    PR.mkdir(exist_ok=True)
    manifest=PR/'镜头来源.json'
    state=dict(sha=digest(OUT),motion=digest(cinema162.TRACK),probes=digest(ROOT/"光照缓存/北湖光场.json"),
        sectors=[list(v) for v in SECTORS],width=opt.width,engine="Blender EEVEE",fps=FPS,indirect=opt.indirect)
    if manifest.exists():assert read(manifest)==state, "Refuse to mix master revisions or stream settings."
    else:write(manifest,state)
    for j in opt.index:
        i=j-1;start,end,ga,gb=SECTORS[i]
        d=folder(i);d.mkdir(exist_ok=True)
        done=load_done(d)
        need=[f for f in range(max(start,opt.from_frame),min(end,opt.until)+1) if f not in done]
        if not need:continue
        for a,b in intervals(need):
            num=opt.spp[i]
            assert shutil.disk_usage(WORK).free>max(3.75*2**30,8500000*(b-a+1)),"Not enough D: space."
            cmd=[str(BLENDER),'--background','--factory-startup','--disable-autoexec','--threads','14','--python-exit-code','1',
                 '--python',str(ROOT/'film_ee162.py'),'--','--master','final','--sector',str(ga),str(gb),'--range',str(a),str(b),
                 '--spp',str(num),'--width',str(opt.width),'--name',str(d.relative_to(WORK)),'--indirect',str(opt.indirect)]
            log=d/("合成_%04d_%d.log"%(a,int(time.time())))
            print("sector",j,"from",a,"to",b,"spp",num,datetime.now(timezone.utc).isoformat(timespec='seconds'),str(log),flush=True)
            with log.open("wb") as f:
                result=subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,env={**os.environ,"PYTHONIOENCODING":"utf-8","PYTHONDONTWRITEBYTECODE":"1"})
            if result.returncode:
                print(log.read_text(encoding="utf8",errors="replace")[-1300:],flush=True);raise SystemExit(result.returncode)
            arrived=load_done(d)
            assert all(idx in arrived for idx in range(a,b+1)),(a,b,'incomplete frame interval')
            print("verified",j,a,b,datetime.now(timezone.utc).isoformat(timespec='seconds'),flush=True)
if __name__=="__main__":main()
