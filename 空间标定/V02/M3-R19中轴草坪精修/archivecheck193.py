from space193 import *
import zipfile,hashlib,stat,time
V=D.parent;home=Path.home();results=D/'存储整理';results.mkdir(exist_ok=True)
v17=V/'M3-R17全校白模区环境提升';v18=V/'M3-R18校园实景合版'
sets=[('18.5',V/'M3-R18.5东区院落与中轴草坪/SYSU-R18.5.zip',bases[1]/'交付','release'),
 ('17.2-test',v17/'独立白模交付/南校园R17.2_总图与八区.zip',v17/'工作/解包试验172','test'),
 ('18-test',v18/'SYSU-R18.zip',v18/'工作/独立解压/SYSU-R18','test'),
 ('18.0',v18/'SYSU-R18.zip',v18/'交付','release')]
for j in [1,2,3,4,6]:
 p=next(V.glob('M3-R18.'+str(j)+'*'));sets.append(('18.'+str(j),p/('SYSU-R18.'+str(j)+'.zip'),p/'交付','release'))
def plain(p,root):
 try:
    if not p.is_file() or p.is_symlink() or p.stat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT:return False
    if not p.resolve().is_relative_to(root.resolve())or p.resolve()!=p.absolute():return False
    for d in p.parents:
        if d.is_symlink()or d.is_junction()or d.stat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT:return False
        if d==root:break
    return True
 except OSError:return False
def tracked():
 a=subprocess.run(['git','ls-files','-z','--cached','--others','--exclude-standard','--directory','--','.never-match193'],cwd=repo,capture_output=True)
 t=subprocess.run(['git','ls-files','-z'],cwd=repo,capture_output=True,check=True)
 return set((repo/name).as_posix().casefold()for name in t.stdout.decode().split(chr(0))if name)
def verify():
 known=tracked();zips={}
 for k,z,folder,mode in sets:
    start=time.time()
    try:
        assert folder.is_dir()and folder.resolve()==folder and plain(z,z.parent)
        if z not in zips:
            stamp=z.stat()
            actual=sha(z)
            if k!='17.2-test':assert actual==z.with_suffix('.zip.sha256').read_text('utf-8-sig').split()[0].lower()
            hashes={}
            with zipfile.ZipFile(z)as arc:
                assert len(arc.namelist())==len(set(arc.namelist()))
                sig=next(n for n in arc.namelist()if n.endswith('SHA256SUMS.txt')and n.count('/')<2)
                prefix=sig[:-len('SHA256SUMS.txt')]
                doc=arc.read(sig).decode('utf-8-sig')
                sign={s[:64].lower():s[64:].strip()for s in doc.splitlines()if s.strip()}
                if k=='17.2-test':
                    external=(z.parent/'R172签名.txt').read_text('utf-8-sig')
                    assert external.splitlines()==doc.splitlines()
                for info in arc.infolist():
                    if info.is_dir():continue
                    name=info.filename
                    assert name.startswith(prefix) and '..'not in Path(name).parts and not Path(name).is_absolute()
                    with arc.open(info)as fp:h=hashlib.file_digest(fp,'sha256').hexdigest()
                    if k=='17.2-test' and name!=sig:assert h in sign
                    hashes[name[len(prefix):]]=[info.file_size,h,name]
            assert z.stat().st_mtime_ns==stamp.st_mtime_ns
            zips[z]=(actual,hashes,stamp)
        actual,hashes,stamp=zips[z]
        keep=[];rem=[]
        for rel,(size,h,name)in hashes.items():
            p=folder/rel
            if mode=='release' and p.suffix.lower()!='.blend':continue
            if not p.exists():continue
            if p.as_posix().casefold()in known or not plain(p,folder):keep.append([rel,'tracked or protected']);continue
            t=p.stat()
            if t.st_nlink!=1:keep.append([rel,'shared']);continue
            if size!=t.st_size or sha(p)!=h:keep.append([rel,'modified']);continue
            rem.append(dict(rel=rel,name=name,bytes=size,sha=h))
        report=dict(key=k,kind=mode,zip=str(z),zip_bytes=stamp.st_size,zip_sha=actual,zip_mtime=stamp.st_mtime_ns,folder=str(folder),members=len(hashes),files=rem,skipped=keep)
        dump(results/(k+'.json'),report)
        print(k,'passed',len(hashes),'remove',len(rem),sum(x['bytes']for x in rem),'keep',len(keep),round(time.time()-start),flush=True)
    except Exception as e:print('skip',k,type(e).__name__,str(e)[:140],flush=True)
if __name__=='__main__':verify()
