"""Acquire only CC0 surfaces from the official download list."""
from project162 import *
from concurrent.futures import ThreadPoolExecutor
import hashlib,subprocess
from io import BytesIO
from PIL import Image
F=ROOT/"地表扫描";F.mkdir(exist_ok=True)
def get(url):
    from urllib.request import urlopen,Request
    for i in range(3):
        try:
            with urlopen(Request(url,headers={"User-Agent":"SYSU-Visual-study/1.0"}),timeout=13) as r:
                data=r.read(16500001)
                if 0<len(data)<16500001:return data
        except OSError:pass
    q=subprocess.run(["curl.exe","-sSfL","--connect-timeout","9","--max-time","38","--retry","2","--retry-all-errors","--max-filesize","16500000",url],capture_output=True)
    if q.returncode:raise RuntimeError(q.stderr.decode(errors="replace")[-130:])
    return q.stdout
def acquire(name):
    f=WORK/(name+".json");base="https://api.polyhaven.com/files/"+name
    if not f.exists():
        try:data=get(base)
        except Exception:data=get(base+"?v=1")
        json.loads(data)
        f.write_bytes(data)
    index=read(f);out=[]
    for key in ("Diffuse","Rough","nor_gl","Displacement","AO"):
        for size in ("2k","1k"):
            if not (row:=index.get(key,{}).get(size,{}).get("jpg")):continue
            assert row["url"].startswith("https://dl.polyhaven.org/file/ph-assets/Textures/jpg/"+size+"/"+name+"/")
            p=F/(name+"_"+key+".jpg")
            try:raw=p.read_bytes() if p.exists() else get(row["url"])
            except RuntimeError:continue
            if hashlib.md5(raw).hexdigest()!=row["md5"]:continue
            with Image.open(BytesIO(raw)) as im:assert im.format=="JPEG";im.verify()
            p.write_bytes(raw)
            out.append({"role":key,"resolution":size,"path":p.name,"sha256":digest(p),"url":row["url"]})
            break
    return {"name":name,"source":"https://polyhaven.com/a/"+name,"license":"CC0 1.0","terms":"https://polyhaven.com/license","files":out}
if __name__=="__main__":
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs=[pool.submit(acquire,k) for k in ("brown_mud_leaves_01","brown_mud")]
        a=[]
        for f in jobs:
            try:r=f.result();a.append(r);print(r["name"],len(r["files"]),flush=True)
            except Exception as exc:print(repr(exc))
    if a:write(DATA/"地表扫描来源.json",a)
    if not a or not all(len(r["files"])>=3 for r in a):raise SystemExit(1)
