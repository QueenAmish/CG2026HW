"""Build, hash and independently reopen the local R16.2 distribution, including the animation."""
from project162 import *
import html,json,os,zipfile,hashlib,subprocess,tempfile,time,shutil,re
from pathlib import PurePosixPath
from spool162 import BLENDER
from film_check162 import VIDEO
from rebuild162 import ingredients
ZIP=ROOT/'R16.2_北湖至松园湖_完整交付.zip'
STAMP=ROOT/'R16.2_压缩包校验.json'
FOLDER="R16.2_南校园"
BASE_REL=FOLDER+"/空间标定/V02/"
def files():
    s=set(ingredients())
    for f in ROOT.iterdir():
        if f.is_file() and f.suffix.lower() in ('.md','.html','.json','.py','.csv','.blend','.mp4') and f not in [STAMP,ROOT/'lookbook162.html']:
            s.add(f)
    for d in (VIS,CHECK,ROOT/'光照缓存',ROOT/'建筑年代',ROOT/'生活细节',ROOT/'路面水景'):
        for p in d.rglob('*'):
            if (not p.is_file() or '工作' in p.relative_to(ROOT).parts or '__pycache__' in p.parts
                or '局部复验'in p.parts or '试跑' in p.name or '试件' in p.name):continue
            if p.suffix.lower() in ('.md','.png','.jpg','.geojson','.json','.csv','.exr','.py','.npz','.html'):
                s.add(p)
    s.add(ROOT/'lookbook162.html')
    for q in ['全景索引.json','日照与着色器回读.json']:
        s.add(WORK/q)
    for p in [ROOT/'旧检查指纹.json',CHECK/'临时试读.json']:s.discard(p)
    return sorted(s,key=lambda p:p.relative_to(V02).as_posix())
def scan(paths):
    bad=[];out=[]
    credentials=re.compile(rb'(?i)(?:tcli_[0-9a-f]{20,}|gh[pousr]_[a-z0-9]{32,}|github_pat_\w{30,}|sk-(?:proj-)?[a-z0-9_-]{35,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)')
    for p in paths:
        rel=p.relative_to(V02).as_posix()
        assert p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(V02.resolve()),p
        assert not (p.is_relative_to(ROOT/'实景对读_本机') or '取证暂存' in rel or p.suffix in ['.blend1','.log','.pyc'])
        if p.suffix.lower() in ('.md','.json','.geojson','.html','.py','.csv'):
            b=p.read_bytes()
            if credentials.search(b) and p.name!='pack162.py':bad.append(rel)
        if (p.suffix.lower() in ('.jpg','.jpeg','.png','.exr','.hdr') and not
            (p.is_relative_to(VIS) or p.is_relative_to(DATA) or p.is_relative_to(ROOT/'路面水景/参数') or
             p.is_relative_to(ROOT/'光照缓存') or p.is_relative_to(ROOT/'天空') or p.is_relative_to(ROOT/'地表扫描')
             or p.is_relative_to(R16/'材质/树皮') or p.is_relative_to(R152/'材质') or p.is_relative_to(R16/'西廊近景R16.1/参数'))):
            bad.append(rel)
        out.append(dict(path=rel,size=p.stat().st_size,sha256=digest(p)))
    assert not bad,bad
    return out
def stage():
    art=read(CHECK/"完整母版.json");scn=art['sha'];assert digest(OUT)==scn
    for n,k in (('成品几何复查','scene'),('路线与细件','sha'),('主审回读','input')):
        r=read(CHECK/(n+".json"));assert r['passed'] and r[k]==scn
    assert read(CHECK/"漫游成片回读.json")['sha256']==digest(VIDEO)
    assert len((CHECK/'定稿图索引.csv').read_text('utf-8-sig').splitlines())>20
    paths=files();manifest=scan(paths)
    assert len({q['path'].lower() for q in manifest})==len(paths)
    out=ZIP.with_suffix('.zip.partial')
    base=ROOT.name
    entries={"version":"R16.2","files":manifest,"master":OUT.relative_to(V02).as_posix(),"archive_base":"空间标定/V02/",
       "private_raw_photographs":False,"leaf_camera":read(CHECK/'镜头曲线逐帧.json')['camera'],
       "note":"仅包含环境渲染、程序、基础模型和再建输入。实拍来源见实景索引。原图和本机对照页不在发行包中。"}
    intro=f"""<!doctype html><html lang="zh-CN"><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>南校园 · R16.2</title>
<style>body{{margin:8vh auto;padding:0 5%;max-width:1050px;background:#f6f3ec;font:17px/1.8 'Microsoft YaHei',sans-serif;color:#153930}}h1{{font:600 clamp(38px,5vw,70px) SimSun,serif}}a{{color:#a44f33;text-underline-offset:5px;display:inline-block;margin-right:22px;padding:.4em 0}}img{{width:100%;max-height:58vh;object-fit:cover}}small{{color:#566b5f}}</style>
<small>中山大学广州校区　/　南校园　　R16.2</small><h1>从堂前到湖边</h1>
<img alt="北湖" src="空间标定/V02/{base}/预览/定稿首组/F01_北湖校方实景方向.png">
<p><a href="空间标定/V02/{base}/校园影像册.html">打开影像册与地图</a><a href="空间标定/V02/{base}/{VIDEO.name}">观看 4K 漫游</a>
<a href="空间标定/V02/{base}/{OUT.name}">Blender 母版</a><a href="空间标定/V02/{base}/技术报告.md">技术报告</a><a href="空间标定/V02/{base}/复验与恢复.md">复验与恢复</a></p>
请完整解压到较短的本地路径后打开本页。场景内的全部模型均为可编辑数据，图片已打包。模型与地表均用于视觉展示。<br>
<small>© OpenStreetMap contributors · ODbL　 /　 素材来源及适用边界详见资料索引。</small></html>"""
    with zipfile.ZipFile(out,'w',allowZip64=True,compresslevel=5) as z:
        z.writestr(FOLDER+'/从这里开始.html',intro.encode('utf-8'))
        z.writestr(FOLDER+'/文件清单.json',json.dumps(entries,ensure_ascii=False,indent=1).encode('utf8'),compress_type=zipfile.ZIP_DEFLATED)
        for src,ent in zip(paths,manifest):
            compress=zipfile.ZIP_DEFLATED if src.suffix in ('.json','.md','.py','.csv','.geojson','.svg','.html') else zipfile.ZIP_STORED
            z.write(src,BASE_REL+ent['path'],compress_type=compress)
    os.replace(out,ZIP)
    print("created",len(manifest),'size',ZIP.stat().st_size,flush=True)
def test():
    # Extract the whole package including tools and original seed. Check every file against its
    # manifest as bytes, then reopen the extracted (not original) .blend in a fresh process.
    with tempfile.TemporaryDirectory(dir=WORK,prefix="ZipCheck_") as tmp:
        temp=Path(tmp);assert temp.name.startswith('ZipCheck_') and temp.resolve().parent==WORK.resolve()
        with zipfile.ZipFile(ZIP) as z:
            entries=json.loads(z.read(FOLDER+'/文件清单.json'))
            assert len(z.infolist())==len(entries["files"])+2
            for row in entries['files']:
                label=PurePosixPath(row["path"]);assert not label.is_absolute() and '..' not in label.parts and ':' not in str(label)
                p=temp/label;assert p.resolve().is_relative_to(temp.resolve())
                p.parent.mkdir(parents=True,exist_ok=True)
                # zipfile checks the CRC when the source reaches EOF.
                with z.open(BASE_REL+row['path']) as src,p.open('wb') as dst:shutil.copyfileobj(src,dst,1024*1024)
                assert digest(p)==row['sha256'] and p.stat().st_size==row['size'],str(label)
        folder=temp/ROOT.name;log=WORK/'归档独立重开.log'
        with log.open('wb') as f:
            v=subprocess.run([str(BLENDER),'--background','--factory-startup','--disable-autoexec','--threads','12',
                '--python-exit-code','1','--python',str(folder/'portable162.py')],cwd=folder,stdout=f,stderr=subprocess.STDOUT)
        result=log.read_text(encoding='utf8',errors='replace')
        if v.returncode:raise RuntimeError(result[-1600:])
        archived=json.loads(next(i[len("R162_ARCHIVE_RECORD "):]for i in result.splitlines() if i.startswith("R162_ARCHIVE_RECORD ")))
        assert archived['passed'] and archived['sha256']==digest(OUT)
        record=dict(file=ZIP.name,sha256=digest(ZIP),size=ZIP.stat().st_size,files_verified=len(entries["files"]),
          passed=True,crc_and_sha256=True,opened_from_archive=archived,
          film=read(CHECK/'漫游成片回读.json')['sha256'])
        write(STAMP,record)
        print('VERIFIED',record['file'],record['sha256'],record['size'],record['files_verified'],flush=True)
if __name__=='__main__':
    if '--inventory' in sys.argv:
        listing=scan(files());print('scan',len(listing),sum(t['size']for t in listing))
    else:
        if '--test' not in sys.argv:stage()
        test()
