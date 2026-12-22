from package192 import *
pkg=Path.home()/'Documents/SYSU-R19.2'
zpath=pkg/'SYSU-Central-Lawn-R19.2.zip'
def archive():
 pkg.mkdir(exist_ok=True)
 require=shutil.disk_usage(pkg).free
 assert require>2_800_000_000,require
 with zipfile.ZipFile(zpath,'w',allowZip64=True)as z:
    for p in sorted(new.rglob('*')):
        if not p.is_file():continue
        assert '私有取证'not in p.parts and p.suffix.lower()not in ('.jpg','.webp','.jpeg','.blend1','.tmp')
        z.write(p,new.name+'/'+p.relative_to(new).as_posix(),compress_type=zipfile.ZIP_STORED if p.suffix in ('.png','.blend')else zipfile.ZIP_DEFLATED)
 with zipfile.ZipFile(zpath)as z:
    ls=z.namelist();assert len([n for n in ls if n.endswith('.blend')])==1
    assert len(ls)==len(set(ls))
    check=z.read(new.name+'/SHA256SUMS.txt').decode('utf8')
    assert len(ls)==len(check.splitlines())+1
    for line in check.splitlines():
        h,n=line.split('  ',1)
        with z.open(new.name+'/'+n)as src:assert hashlib.file_digest(src,'sha256').hexdigest()==h,n
    print('zip ok',len(ls),zpath.stat().st_size,flush=True)
    isolated=pkg/'recheck-r192.blend'
    if not isolated.exists():
        with z.open(next(n for n in ls if n.endswith('.blend')))as src,isolated.open('xb')as dest:shutil.copyfileobj(src,dest,2**20)
    assert sha(isolated)==read(g/'独立回读.json')['saved']
 zpath.with_suffix('.zip.sha256').write_text(sha(zpath)+'  '+zpath.name+'\n','ascii')
if __name__=='__main__':build();archive()
