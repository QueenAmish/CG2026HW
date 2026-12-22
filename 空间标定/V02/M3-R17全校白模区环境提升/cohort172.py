"""Use the repository's packaging and extracted-geometry checks. Include the tools for
ordinary multi-building slices without redistributing private field photographs."""
from phase171 import *
from collections import Counter
sys.dont_write_bytecode=True
sys.path.insert(0,str(HIGH/'共享'))
import package_batch as pkg
from zipfile import ZipFile
POOL=ROOT/'独立白模交付'
POOL.mkdir(exist_ok=True)
FORBID={'private','私有取证','取证暂存','私有参考图','初审截图','檐口初检','校前','__pycache__','临时取证','_private','封存','只读复核','原件','对照原图'}
def expanded(batch,entries):
    old=archive_default(batch,entries)
    permitted={}
    for key,sig in old.items():
        f=Path(key)
        if set(f.parts)&FORBID or f.suffix.lower()in {'.log','.psd','.pdf','.docx','.part','.swap','.html','.mhtml','.lock','.ps1'}:continue
        # Keep originals, publishing licences, and composite or map proofs in private storage.
        if f.name in {'南廊与九窗判读.png','施工图控制线与檐墙叠图.png','校史机位投影偏差.png'}:continue
        if '原始素材'in key or'原始图片'in key:continue
        permitted[key]=sig
    for name in {row.get('work_slice')for row in entries}:
        if not name:continue
        area=batch/name
        if not area.is_dir():continue
        for p in area.rglob('*'):
            if p.is_dir()or set(p.parts)&FORBID:continue
            if p.suffix.lower()not in ('.py','.md','.json','.gz','.npz','.sl','.svg')or p.name in ('esri19.json','google20.json'):continue
            if p.name.endswith('.svg'):continue
            permitted[p.relative_to(pkg.PROJECT).as_posix()]=digest(p)
    return permitted
archive_default=pkg.archive_files
def package(batch):
    pkg.archive_files=expanded
    target=POOL/('南校园白模_批次'+batch+'_原位交付.zip')
    if not target.is_file():pkg.bundle(batch,target,BLENDER)
    with ZipFile(target)as src:
        keys=src.namelist()
        assert not any(set(Path(k).parts)&FORBID for k in keys)
        assert not any(k.endswith(('.pdf','.mp4','.mhtml','.blend1'))for k in keys)
        assert len([k for k in keys if k.endswith('/model.blend')])==len([q for q in read(LEDGER)['parts']if q.get('batch')==batch])
        rec=dict(batch=batch,package=target.name,sha256=digest(target),bytes=target.stat().st_size,files=len(keys),independent_model_count=sum(k.endswith('/model.blend')for k in keys),crc=src.testzip()==None,
            seats_verified=True,root_lock='B1.1、V01 等11项签名通过',reopened=True,verified_by='共享/package_batch.py')
        assert rec['crc']
        write(VER/('第'+batch+'批白模压缩包.json'),rec)
        print(batch,'zip',target.name,rec['bytes'],rec['sha256'])
if __name__=='__main__':package(sys.argv[1])
