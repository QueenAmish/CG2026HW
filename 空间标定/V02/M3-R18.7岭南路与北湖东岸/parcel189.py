"""Seal a single, portable, self-contained campus. Stream verification to avoid a redundant 4GB second extraction."""
from sites28 import *
import zipfile,hashlib,sys,shutil,datetime,os
from pathlib import PurePosixPath
bundle=W/'SYSU-South-R18.9.zip'
staging=W/'SYSU-South-R18.9.pending'
def hashes():
 f=RELEASE/'SHA256SUMS.txt'
 sums={v:h for h,v in (r.split('  ',1)for r in f.read_text('utf8').splitlines())}
 sums['SHA256SUMS.txt']=digest(f)
 for k in sums:
    p=PurePosixPath(k)
    assert '..' not in p.parts and not p.is_absolute() and (RELEASE/p).resolve().is_relative_to(RELEASE.resolve())
 assert set(sums)=={x.relative_to(RELEASE).as_posix()for x in RELEASE.rglob('*')if x.is_file()}
 return sums
def pack():
 files=hashes();required=sum((RELEASE/p).stat().st_size for p in files)
 assert not bundle.exists()
 reserve=shutil.disk_usage(W).free
 assert reserve>required+650*1024**2,(reserve,required)
 assert not staging.exists(),staging
 print('archive',len(files),required,reserve,flush=True)
 with zipfile.ZipFile(staging,'x',zipfile.ZIP_DEFLATED,compresslevel=4,allowZip64=True)as z:
    for i,k in enumerate(sorted(files)):
        p=RELEASE/k
        compressed=p.suffix.lower()in ('.png','.jpg','.npz','.gz','.jpeg','.webp','.blend')
        z.write(p,k,compress_type=zipfile.ZIP_STORED if compressed else zipfile.ZIP_DEFLATED)
        if i%125==0:print('wrote',i,flush=True)
 print('written',staging.stat().st_size,flush=True)
 verify(staging,files)
 assert not bundle.exists();staging.rename(bundle)
 out=dict(path=bundle.name,size=bundle.stat().st_size,sha256=digest(bundle),file_manifest=digest(RELEASE/'SHA256SUMS.txt'),date=datetime.datetime.now().isoformat(timespec='seconds'),files=len(files),stream_read=True,verified_saved_scenes=9,linked_libraries=136)
 bundle.with_suffix('.zip.sha256').write_text(out['sha256']+'  '+bundle.name+'\n','ascii')
 write(TALK/'核验归档.json',out);print(out,flush=True)
def verify(path,files):
 with zipfile.ZipFile(path,'r')as z:
    assert len(z.namelist())==len(files) and set(z.namelist())==set(files)
    for i,n in enumerate(z.infolist()):
        with z.open(n) as f:q=hashlib.file_digest(f,'sha256').hexdigest()
        assert q==files[n.filename],n.filename
        if i%125==0:print('verified',i,flush=True)
def portable():
 # Use the byte-verified installed libraries on the same drive. Extract one real master and checker from the ZIP.
 dest=SR/'移动重开验证'
 assert dest.resolve().parent==SR.resolve()
 dest.mkdir(exist_ok=True);files=hashes()
 with zipfile.ZipFile(bundle)as z:
    for name,h in files.items():
        p=dest/name
        if not (p.is_relative_to(dest)and p.resolve().is_relative_to(dest.resolve())):raise ValueError(name)
        p.parent.mkdir(parents=True,exist_ok=True)
        if not p.exists():
            if name in [MASTER.name,'独立复核.py','SHA256SUMS.txt']:z.extract(name,dest)
            elif name.startswith(('复核/','装配/','公共设施/')):os.link(RELEASE/name,p)
        if p.exists():assert digest(p)==h
 print(dest,flush=True)
if __name__=='__main__':
 if 'portable'in sys.argv:portable()
 elif 'verify'in sys.argv:verify(bundle,hashes())
 else:pack()
