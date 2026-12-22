"""Create a ready-to-view delivery and a replay archive from a strict selection of project files."""
from pathlib import Path
import hashlib,sys,subprocess,tempfile,zipfile,json
from settings import ROOT,PRIOR,R11,FINAL,PIN,digest,load,save

V02=ROOT.parent
R10=V02/"M3-松园湖精修R10"
R09=V02/"M3-核心区步行接合R09"
BLENDER=Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
IGNORE={"__pycache__","工作","取证暂存","试渲","临时","private","private_evidence","图像取证","临时输出"}
TYPES={".py",".json",".md",".gz",".jpg",".png",".blend",".mp4",".npz",".cpp",".ps1"}
README="""# 松园湖场景交付

先进入 M3-松园湖短草R13，打开“松园湖_短草与林下R13.blend”。解压后可单独打开这个文件。默认 45 号机位，F12 渲染完整草面。

场景属性 → 自定义属性 可调整“草坪 · 01 叶色”“草坪 · 02 枯黄比例”和“草坪 · 03 草面明度”。“照明 · 00 时段”有 0 白天、1 傍晚、2 夜间。空间单位为米。使用 Blender 5.2.3 制作并独立验证。

建议先看 R13/预览/短草近景前后.jpg 和 草叶与草底联动.jpg，再看 65 号临湖面、38 号北拱、73 号雨箅。R12 目录另有临湖对照、分时照明、铺装与林下对照、东翼常规楼梯及 8 秒湖水视频。松园湖路网和校园建筑来自先前同坐标模型。草种、精确位置、材质色值和场地整平主要为照片估算或显示推定。

只在副本上执行重建。完整工程归档包括 R10 至 R13 场景、装配和复核脚本、必要的旧版输入、来源链接及校验文件。浏览包只收录最新独立模型、验收图与重点对照记录，重建及全部交叉链接用工程归档。原始影像和临时试渲留在工作站。请保留 OpenStreetMap 贡献者、FABDEM 与各专项的署名及使用限制。此为课程内审成果，不含第三方资料的再发布许可。
"""

def system_files(tree):
    for p in tree.rglob("*"):
        opt=p.relative_to(tree)
        if not p.is_file() or p.suffix.lower() not in TYPES or IGNORE.intersection(opt.parts):continue
        if p.name in {"交付位置.json","交付核验.json","R13交付位置.json"}:continue
        if tree==R11 and p.name=="58_五楼梯段.png" and "近景" in opt.parts:continue
        if p.is_symlink() or not p.resolve().is_relative_to(tree.resolve()):raise ValueError(str(p))
        yield p


def content(full):
    manifest={}
    def attach(p,name=None):
        assert p.is_file(),str(p)
        key=name or p.relative_to(V02).as_posix()
        assert key not in manifest
        manifest[key]=p
    for p in system_files(ROOT):
        if full or p.suffix not in {".py",".cpp",".npz"} or p.name=="open_test.py":attach(p)
    if full:
        for tree in (PRIOR,R11,R10):
            for p in system_files(tree):attach(p)
        attach(R10/"取证暂存/建筑与铺石原件.blend",R10.name+"/场地/建筑与铺石原件.blend")
        attach(R11/"工作/白模检查.json")
        for id_ in ("000277","000002"):
            attach(R09/"建筑库"/(id_+".blend"));attach(R09/"装配记录"/(id_+".json"))
        attach(R09/"冻结空间索引.json")
        for folder in ("批次19/000287_善思堂","批次02/000002_善衡堂","批次17/000278_松涛园",
                       "批次18/000277_新体育馆","批次20/000274_校友之家"):
            d=V02/"全校高精度白模"/folder
            for label in ("model.json","evidence.json","资料与建模依据.md","室内补证与复做预审.md"):
                if (d/label).is_file():attach(d/label)
        attach(V02.parents[1]/"AGENTS.md","项目制作要求.md")
    else:
        for p in (PRIOR/"预览").iterdir():
            if p.suffix in (".jpg",".mp4"):attach(p)
        for p in (PRIOR/"短草/实景").iterdir():
            if p.is_file() and p.suffix in (".json",".md"):attach(p)
        for p in (PRIOR/"R12技术与交接.md",R11/"片区白模预审.md",R11/"松涛园交通/松涛园四至五楼通行剖视.png",
                  R11/"道路/道路端点俯视标注.png",R11/"灯光/切换照明.md",PRIOR/"复核/保存母件验收.json"):attach(p)
    return manifest


def check_media():
    scene=digest(FINAL)
    assert digest(PRIOR/"松园湖_实景深化R12.blend")==PIN
    assert load(ROOT/"复核/装配记录.json")["scene"]==scene
    assert not load(ROOT/"复核/草层实际回读.json")["irregular"]
    for rec in load(ROOT/"复核/验收图片清单.json"):
        assert digest(ROOT/rec["file"])==rec["sha256"]
        if rec['file'].startswith('预览/'):assert rec["source"]==scene
    for variant in load(ROOT/"复核/共色测试/交叉回读.json")["trials"]:
        for d in variant["shots"].values():
            assert digest(ROOT/"复核/共色测试"/d["file"])==d["sha256"]
    for rec in load(PRIOR/"复核/机位交接.json"):
        assert digest(PRIOR/rec['file'])==rec["sha256"]
    clip=load(PRIOR/"预览/水面回读.json")
    assert clip["sha256"]==PIN and digest(PRIOR/"预览/松园湖水面_8秒.mp4")==clip["mp4"]
    return scene


def renderer(path,mark):
    res=subprocess.run([str(BLENDER),"-b","--factory-startup","--disable-autoexec","-t","5",
               "--python-exit-code","1","--python",str(path)],cwd=path.parent,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
               encoding="utf8",errors="replace",timeout=700)
    if res.returncode or mark not in res.stdout:raise RuntimeError(res.stdout[-2300:])
    print("OPEN VERIFIED",path.name,mark,flush=True)


def pack(full,scene):
    target=V02/("中山大学南校园_松园湖R10-R13_工程归档.zip" if full else "中山大学南校园_松园湖R13_模型与验收.zip")
    selected=content(full)
    entry=README.encode("utf8")
    hashes={"先读我.md":hashlib.sha256(entry).hexdigest()}
    with tempfile.TemporaryDirectory(prefix="R13Q_",dir=V02) as tmp:
        home=Path(tmp).resolve()
        if home.parent!=V02.resolve() or not home.name.startswith('R13Q_'):raise RuntimeError("Invalid unpack root")
        fresh=home/target.name
        with zipfile.ZipFile(fresh,"x",allowZip64=True) as z:
            z.writestr("先读我.md",entry)
            for key,path in sorted(selected.items()):
                hashes[key]=digest(path)
                fmt=zipfile.ZIP_DEFLATED if path.suffix in {".py",".md",".json",".ps1",".cpp"} else zipfile.ZIP_STORED
                z.write(path,key,compress_type=fmt,compresslevel=6 if fmt==zipfile.ZIP_DEFLATED else None)
            z.writestr("指纹.sha256","".join(f"{h}  {k}\n" for k,h in sorted(hashes.items())))
        with zipfile.ZipFile(fresh) as z:
            assert len(z.namelist())==len(set(z.namelist()))==len(hashes)+1
            for name in z.namelist():
                assert (home/name).resolve().is_relative_to(home)
                z.extract(name,home)
            for name,h in hashes.items():
                if digest(home/name)!=h:raise RuntimeError("解压指纹不符 "+name)
        renderer(home/ROOT.name/"open_test.py","PORTABLE R13 VERIFIED")
        if full:
            renderer(home/ROOT.name/"verify_turf.py","TURF REOPENED")
            renderer(home/PRIOR.name/"review.py","R12 VERIFIED")
        if target.exists():
            if digest(fresh)!=digest(target):raise RuntimeError(f"保留已有交付，请指定新版本 {target}")
        else:fresh.rename(target)
    result={"zip":str(target),"bytes":target.stat().st_size,"files_in_zip":len(hashes)+1,"sha256":digest(target),
            "verified_payload_entries":len(hashes),"reopened_R13":True,"reopened_R12_and_checked":full,"model":scene}
    target.with_suffix(".zip.sha256.txt").write_text(result["sha256"]+"  "+target.name+"\n",encoding="utf8")
    print("PACKED",result,flush=True)
    return result


if __name__=="__main__":
    scene=check_media()
    result=[]
    for full in ([True] if "--full-only" in sys.argv else [False,True]):
        result.append(pack(full,scene))
        dest=ROOT/"R13交付位置.json"
        if "--full-only" in sys.argv and dest.is_file():result=[a for a in load(dest) if not a["reopened_R12_and_checked"]]+result
        save(dest,result)
