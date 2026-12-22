"""Render groups for the final edit. A new process reopens the signed master for each frustum."""
from project162 import *
from spool162 import BLENDER
import subprocess,os,sys,time,shutil
from PIL import Image
GROUPS=[
 ('定稿首组',2400,28,'F01',''),
 ('定稿首组',2240,27,'J03 45',''),
 ('定稿日间',2112,28,'C02 J04 B12',''),
 ('定稿日间',2080,27,'J01 J05','--cloud .31'),
 ('定稿日间',1920,26,'J15 H11',''),
 ('定稿日间',2016,26,'B05 B04','--spray --shot-frame 46'),
 ('定稿日间',1968,26,'65 90',''),
 ('定稿黄昏',1984,26,'06 45','--time 1'),
 ('定稿夜间',1920,29,'06 45','--time 2'),
 ('定稿夜间',2016,27,'B03','--time 2'),
 ('定稿阴天',1920,26,'N06 N05','--cloud .94 --rain .48'),
 ('定稿日间',2016,27,'N10 N04',''),
 ('定稿室内',2016,27,'H10 I10',''),
 ('定稿室内',2080,29,'14 15',''),
 ('定稿室内',1984,26,'H37 I37',''),
 ('定稿日间',1984,26,'Q01 Q02',''),
 ('定稿日间',1984,26,'71 73',''),
 ('定稿日间',1944,26,'60 98',''),
 ('定稿阴天',2048,28,'B03','--cloud 1 --rain .33'),
 ('定稿黄昏',2048,29,'B03','--time 1'),
 ('定稿日间',2048,28,'B03',''),
 ('定稿日间',2224,26,'J08',''),
 ('定稿日间',2016,25,'J10',''),
 ('定稿日间',1984,24,'B02',''),
 ('定稿日间',1984,26,'B13',''),
 ('定稿室内',2016,27,'I38 H38',''),
 ('定稿黄昏',2160,30,'F01','--time 1'),
 ('定稿日间',2096,27,'25 30',''),
 ('定稿日间',2240,26,'J12',''),
 ('定稿阴天',2032,29,'C02 B12','--cloud 1 --rain .22'),
 ('定稿室内',2016,27,'11 13',''),
 ('定稿日间',2112,26,'K09',''),
 ('定稿室内',2016,28,'I11',''),
 ('定稿日间',2048,27,'N09 J11',''),
 ('定稿日间',2080,28,'J13',''),
 ('定稿夜间',2048,30,'B12','--time 2'),
 ('定稿日间',1984,26,'57 58',''),
 ('定稿大幅',3840,35,'F01',''),
 ('定稿大幅',3840,36,'B12',''),
 ('定稿大幅',3840,36,'65',''),
 ('定稿大幅',3840,34,'J01','--cloud .28')]
def valid(name,record,width,spp):
    if not record:return False
    p=VIS/name/record['file']
    if p.is_file() and record['width']>=width and record['spp']>=spp and digest(p)==record["hash"]:
        with Image.open(p) as im:im.verify()
        return True
    return False
def run(groups=None,width=None,spp=None):
    stamp=digest(OUT)
    assert stamp==read(CHECK/"完整母版.json")['sha']
    for n in (groups if groups is not None else range(len(GROUPS))):
        name,w,s,cams,flags=GROUPS[n]
        if width:w=width
        if spp:s=spp
        p=VIS/name/'出图记录.json';got=read(p) if p.is_file() else {}
        if got.get('sha')!=stamp:got={}
        needed=[k for k in cams.split() if not valid(name,got.get('views',{}).get(k),w,s)]
        if not needed:continue
        t0=time.time()
        log=WORK/(f"照片_组{n:02d}_{int(t0)}.log")
        cmd=[str(BLENDER),'--background','--factory-startup','--disable-autoexec','--threads','14','--python-exit-code','1',
             '--python',str(ROOT/'render162.py'),'--','final',name,str(w),str(s),*needed,*flags.split()]
        print('CYCLES',n,name,needed,w,s,log.name,flush=True)
        with log.open('wb') as f:
            v=subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONIOENCODING':'utf-8'})
        if v.returncode:
            print(log.read_text(encoding='utf8',errors='replace')[-880:],flush=True)
            if len(needed)>1:
                # Retry one at a time if an unusually wide mixed working set is too large.
                for k in needed:
                    q=(name,w,s,k,flags)
                    GROUPS.append(q)
                    try:run([len(GROUPS)-1])
                    finally:GROUPS.pop()
            else:
                with (WORK/'需重试组.txt').open('a',encoding='utf8') as err:err.write(f'{n} {cams} {log.name}\n')
            continue
        z=read(p)
        assert all(valid(name,z['views'].get(k),w,s) for k in needed)
        print('verified',n,needed,'time',round(time.time()-t0,1),flush=True)
def main():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--groups',nargs='*',type=int)
    p.add_argument('--range',nargs=2,type=int)
    p.add_argument('--width',type=int);p.add_argument('--spp',type=int)
    opt=p.parse_args()
    write(DATA/'定稿机位设置.json',[dict(index=i,name=a,width=b,samples=c,cameras=d,flags=e) for i,(a,b,c,d,e) in enumerate(GROUPS)])
    run(range(opt.range[0],opt.range[1]+1) if opt.range else opt.groups,opt.width,opt.spp)
if __name__=="__main__":main()
