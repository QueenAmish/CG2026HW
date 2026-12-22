from axis24 import *
from zipfile import ZipFile,ZIP_STORED,ZIP_DEFLATED
import hashlib
def carry():
 assert shutil.disk_usage(HOME).free>10400000000
 manifest=DELIVERY/'SHA256SUMS.txt'
 paths=sorted(q for q in DELIVERY.rglob('*')if q.is_file()and q!=manifest)
 sums={p.relative_to(DELIVERY).as_posix():digest(p) for p in paths}
 if not manifest.exists():manifest.write_text(''.join(x+'  '+p+'\n'for p,x in sums.items()),'utf8')
 assert {t.split('  ',1)[1]:t.split('  ',1)[0]for t in manifest.read_text('utf8').splitlines()}==sums
 paths.append(manifest);sums[manifest.name]=digest(manifest)
 if not (HOME/'SYSU-R18.5.zip').exists():
    path=HOME/'SYSU-R18.5.zip.part'
    with ZipFile(path,'w',allowZip64=True)as z:
        for k in sums:z.write(DELIVERY/k,'SYSU-R18.5/'+k,compress_type=ZIP_STORED if Path(k).suffix in ('.jpg','.png','.gz','.blend','.npz')else ZIP_DEFLATED)
    with ZipFile(path)as z:
        assert len(z.namelist())==len(sums)
        for k,v in sums.items():
            with z.open('SYSU-R18.5/'+k)as f:assert hashlib.file_digest(f,'sha256').hexdigest()==v
    final=HOME/'SYSU-R18.5.zip';path.replace(final)
    (HOME/'SYSU-R18.5.zip.sha256').write_text(digest(final)+'  '+final.name+'\n','ascii')
    print('frozen',final.stat().st_size,flush=True)
 for k in sums:
    if k in ['技术报告.md','打开说明.md','SHA256SUMS.txt']:continue
    x=DELIVERY/k;y=active24(x);y.parent.mkdir(exist_ok=True,parents=True)
    if not y.exists():shutil.copyfile(x,y)
    assert digest(y)==sums[k],k
 write(CHECK24/'原始场景.json',dict(input=digest(MAIN),manifest=digest(manifest),baseline='R18.5'))
 print('files verified',len(sums))
if __name__=='__main__':carry()
