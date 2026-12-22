"""Download bounded CC0 lighting captures from Poly Haven's first-party asset list only."""
from project162 import *
from soil_assets162 import get,ThreadPoolExecutor,hashlib
F=ROOT/"天空";F.mkdir(exist_ok=True)
targets={"overcast_soil":"阴云明暗","qwantani_dusk_2_puresky":"日落天光","kiara_1_dawn":"低角度备选",
         "kloofendal_48d_partly_cloudy_puresky":"阴晴天光备选","satara_night":"夜间天顶"}
def get_one(k):
    fp=WORK/(k+".sky.json");api="https://api.polyhaven.com/files/"+k
    if not fp.exists():
        raw=get(api)
        json.loads(raw);fp.write_bytes(raw)
    idx=read(fp)
    for size in ('2k','1k'):
        if not (row:=idx['hdri'].get(size,{}).get('hdr')):continue
        assert row["url"].startswith("https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/"+size+"/")
        f=F/(k+"_"+size+".hdr")
        try:data=f.read_bytes() if f.exists() else get(row['url'])
        except RuntimeError:continue
        if len(data)<1e5 or not data.startswith(b'#?') or hashlib.md5(data).hexdigest()!=row['md5']:continue
        f.write_bytes(data)
        return dict(name=k,role=targets[k],path=f.name,license="CC0",terms="https://polyhaven.com/license",url=row['url'],
              source="https://polyhaven.com/a/"+k,sha256=digest(f))
    raise RuntimeError("Unavailable "+k)
if __name__=="__main__":
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs=[(k,pool.submit(get_one,k)) for k in targets];li=[]
        for k,f in jobs:
            try:
                o=f.result();li.append(o);print(k,o['path'],flush=True)
            except Exception as e:print(k,repr(e),flush=True)
    if li:write(DATA/"天光来源.json",li)
    if len(li)<2:raise SystemExit(1)
