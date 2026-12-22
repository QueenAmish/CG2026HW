"""Standalone offline review. No collection of reader data; no remote fonts or CDNs."""
from project162 import *
import shutil,html
from urllib.parse import quote
from collections import defaultdict,Counter
NAME='校园影像册.html'
FILM="伍沾德堂至北湖_连续漫游_4K.mp4"
PAGES=['定稿首组','定稿日间','定稿黄昏','定稿夜间','定稿阴天','定稿室内','定稿大幅']
LABEL=['日间','日间','黄昏','夜间','阴雨','室内','大幅']
ALT={"Q01":"松园路近坡","Q02":"沿松园路西望","Q03":"伍沾德堂门廊","Q04":"北门石铺与草坪","Q05":"岭南堂讲学厅"}
ORDER="F01 J01 45 B12 J08 65 06 14 15 B05 J03 J04 C02 H10 J15 B03 90 73 71 I37 H37 N06 N05 B13 B02 B04 25 30 60 98 57 58 J05 N10 N04 Q01 Q02 J12 J10 I10 I11 I38 H38 11 13 J13 H11 N09 J11 K09".split()
def url(path):
    return quote(path.relative_to(ROOT).as_posix(),safe='/_.-')
def plates(complete=False):
    versions=defaultdict(list)
    scene=digest(OUT)
    items=[]
    for phase,label in zip(PAGES,LABEL):
        f=VIS/phase/'出图记录.json'
        if not f.exists():continue
        shot=read(f)
        if shot['sha']!=scene:raise ValueError((f,'master version'))
        for id,data in shot['views'].items():
            p=f.parent/data['file']
            if not p.exists() or digest(p)!=data['hash']:raise IOError(p)
            title=ALT.get(id,p.stem.split('_',1)[1])
            mode='薄云' if label=='日间' and data.get('cloud',0)>0 else label
            rec=dict(id=id,title=title,src=url(p),mode=mode,w=data['width'],h=data['height'],mm=round(data['lens'],1),spp=data['spp'],
                spray=data.get("spray",False),family="interior" if label=='室内' or id in ("14","15","57","58","J15","J02","J13","H11") else
                "details" if id in ("J03","J04","J05","J10","J12","73","90","30","C02","Q01") else "field")
            versions[id].append((data,rec));items.append(rec)
    items.sort(key=lambda v:(ORDER.index(v['id']) if v['id'] in ORDER else 999,v['mode']=='大幅'))
    comparisons=[]
    for k,label in [('C02','树干与叶面'),('45','林径与树穴'),('90','石岸端部'),('J03','伏根与接边'),('J04','叶缘与叶脉'),('B12','西廊坡脚'),('H10','馆内人流与陈设'),('J15','接待台'),('Q01','松园路压边')]:
        base=VIS/'原场'
        prior='R16.1'
        if k in ('C02','B12'):
            p=next((R16/'西廊近景R16.1/预览/交付').glob(k+'_*.png'))
            dest=base/p.name
            if not dest.exists():shutil.copyfile(p,dest)
            pose=next(v['mat'] for m,v in read(WORK/'日照与着色器回读.json')['cameras'].items() if m.startswith(k+'_'))
        else:
            if k in ('J03','J04'):base=VIS/'四修近看';prior='第四轮'
            if k=='J15':continue
            if k=='Q01':base=VIS/'盲验';prior='盲检初拍'
            if k=='H10':base=VIS/'四修室内';prior='第四轮'
            if not (base/'出图记录.json').exists():continue
            raw=read(base/'出图记录.json')['views'].get(k)
            if not raw:continue
            pose=raw['view'];dest=base/raw['file']
        if not versions.get(k):continue
        target=next(((d,v) for d,v in versions[k] if v['mode'] in ('室内','日间')),None)
        if not target:continue
        d,v=target
        deviation=max(abs(u-z)for u,z in zip(pose,d['view']))
        if deviation>.0001:raise ValueError(('camera change',k,deviation))
        comparisons.append(dict(id=k,name=label,right=v['src'],left=url(dest),delta=deviation,prior=prior,source_sha=digest(dest),master_sha=d["hash"]))
    write(CHECK/"同镜头对比索引.json",comparisons)
    if complete:assert len(items)>=20 and len(comparisons)>=5 and (ROOT/FILM).exists()
    return items,comparisons
def run(complete=False):
    photos,compare=plates(complete)
    m=read(DATA/'片区导览.json')
    m.update(images=photos,pairs=compare,video=quote(FILM),master=quote(OUT.name),
     sha=digest(OUT),description=" | ".join(k['name'] for k in m['places']))
    r=next((k['src'] for k in photos if k['id']=='F01' and k['mode']=='大幅'),photos[0]['src'])
    menu=(ROOT/'lookbook162.html').read_text('utf8')
    rendered=menu.replace('%%INFO%%',json.dumps(m,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')).replace('%%MAP%%',(DATA/'片区导览.svg').read_text('utf8')).replace('%%HERO%%',r)
    (ROOT/NAME).write_text(rendered,'utf8')
    print(NAME,len(photos),len(compare),Counter(u['mode'] for u in photos))
if __name__=='__main__':run('--complete' in sys.argv)
