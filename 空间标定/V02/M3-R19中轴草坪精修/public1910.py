"""Create release-only copies, preserving Blender's original seek table layout and data block sizes."""
from context1910 import *
import struct,zstandard as zstd,hashlib,zipfile,io,tempfile,json,os
dist=T10/'dist';dist.mkdir(exist_ok=True)
name=(os.environ.get('USERNAME')or Path.home().name).encode('utf8')
def aliases():
 pairs=[]
 for root in [b'C:\\Users\\'+name,b'D:\\UserData\\'+name]:
    for s in [root,root.replace(b'\\',b'/')]:
        clean=b'//archive'+b'_'*(len(s)-9)
        assert len(clean)==len(s)
        pairs.append((s,clean))
 return pairs
def clean_stream(r,w):
 r.seek(-9,2);n,desc,magic=struct.unpack('<IBI',r.read(9))
 assert magic==0x8f92eab1 and desc==0 and 0<n<100000
 r.seek(-17-n*8,2);tag,width=struct.unpack('<II',r.read(8));assert tag==0x184d2a5e and width==n*8+9
 table=list(struct.iter_unpack('<II',r.read(n*8)));r.seek(0)
 de=zstd.ZstdDecompressor();en=zstd.ZstdCompressor(level=5)
 pairs=aliases();records=[];edits=0;changed=0;tail=b''
 for stored,unpacked in table:
    raw=r.read(stored);data=de.decompress(raw,max_output_size=unpacked);assert len(data)==unpacked
    initial=data
    for marker,replacement in pairs:
        if marker in data:edits+=data.count(marker);data=data.replace(marker,replacement)
    assert len(data)==unpacked
    for bad in [u[0] for u in pairs]+[b'github_pat_',b'PRIVATE KEY-----']:
        assert bad not in tail+data[:96]and bad not in data
    tail=data[-96:]
    if data!=initial:raw=en.compress(data);changed+=1;assert de.decompress(raw)==data
    w.write(raw);records.append((len(raw),unpacked))
 w.write(struct.pack('<II',tag,width))
 for a,b in records:w.write(struct.pack('<II',a,b))
 w.write(struct.pack('<IBI',n,desc,magic))
 return dict(frames=n,remapped=edits,recompressed=changed)
def clean_file(p,d):
 assert p.resolve()!=d.resolve() and (T10.resolve() in d.resolve().parents or d==M10 and d.resolve().parent==R10.resolve())
 if d.exists():assert d.is_file() and not d.is_symlink() and d.stat().st_nlink==1
 with p.open('rb')as a,d.open('wb')as out:r=clean_stream(a,out)
 return dict(r,source=sha(p),output=sha(d))
def history():
 records=read(T10/'archive-screen.json');result={}
 names=['SYSU-Axis-R19.1','SYSU-Axis-R19.3-review','SYSU-White-31-R19.4','SYSU-Axis-R19.5-review','SYSU-White-32-R19.6','SYSU-Axis-R19.6-review','SYSU-Axis-R19.7-review','SYSU-Axis-R19.8-review','SYSU-Axis-R19.9-review']
 assert len(names)==len(records)
 for (local,info),title in zip(records.items(),names):
    source=D/local
    assert sha(source)==info['sha256']
    if not info['bad']:
        result[title+'.zip']=dict(original=local,sha256=info['sha256'],length=info['bytes'],unchanged=True);continue
    assert all(k.endswith('.blend')for k in info['bad'])
    dst=dist/(title+'-public.zip');changes={}
    with zipfile.ZipFile(source)as a,zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED,compresslevel=4)as out:
        for z in a.infolist():
            if z.filename not in info['bad']:out.writestr(z,a.read(z));continue
            with a.open(z) as f, tempfile.TemporaryFile(dir=T10)as raw, tempfile.TemporaryFile(dir=T10)as clean:
                import shutil
                shutil.copyfileobj(f,raw,2**20)
                raw.seek(0);s=hashlib.file_digest(raw,'sha256').hexdigest()
                q=clean_stream(raw,clean);clean.seek(0);h=hashlib.file_digest(clean,'sha256').hexdigest()
                clean.seek(0)
                with out.open(zipfile.ZipInfo(z.filename,z.date_time),'w',force_zip64=True)as target:shutil.copyfileobj(clean,target,2**20)
                changes[z.filename]=dict(q,original=s,public=h)
        out.writestr('RELEASE-PATHS.json',json.dumps(changes,ensure_ascii=False,indent=2))
        out.writestr('公开副本说明.md','# 历史交付的公开副本\n\n只将 Blender 中这台工作站的目录前缀换为等长匿名占位。原版记录、生成文件和哈希按验收时状态保留。校验本副本的模型请使用 RELEASE-PATHS.json 的 public 值。\n')
    with zipfile.ZipFile(dst)as z:assert z.testzip()is None
    result[dst.name]=dict(original=local,sha256=sha(dst),length=dst.stat().st_size,unchanged=False,blends=len(changes))
    print(dst.name,len(changes),flush=True)
 dump(T10/'history.json',result)
if __name__=='__main__':history()
