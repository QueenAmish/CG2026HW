from land20 import *
def replicate():
 src=OUT19
 for line in (src/'SHA256SUMS.txt').read_text('utf8').splitlines():
    sha,key=line.split('  ',1);p=src/key;assert p.resolve().is_relative_to(src)and digest(p)==sha,key
    if key.startswith('复现/') or key in ['技术报告.md','打开说明.md','独立复核.py']:continue
    dst=REL/(MASTER20.name if key==CAMPUS.name else key);dst.parent.mkdir(exist_ok=True,parents=True)
    if not dst.exists():shutil.copyfile(p,dst)
    assert digest(dst)==sha,key
 assert digest(MASTER20)==digest(CAMPUS)==LOCK['master']
 assert all((OUT19/rel).stat().st_size==(REL/rel).stat().st_size for rel in LOCK['libraries'])
 write(QC/'原版签名.json',dict(master=LOCK['master'],libraries=LOCK['libraries'],apron=digest(D/'emitted.npz'),controls=read(QA19/'预审.json')['active_parts'],scene_layers=len(LOCK['libraries']),sha=digest(OUT19/'SHA256SUMS.txt')))
 print(len(LOCK['libraries']),flush=True)
if __name__=='__main__':replicate()
