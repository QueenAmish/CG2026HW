"""Read only the selected CC0 Park Dirt and lawn scans from Poly Haven's public catalogue."""
from phase171 import *
import requests,hashlib,time
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from PIL import Image
BASE=ROOT/'材质/地表补查'
BASE.mkdir(exist_ok=True,parents=True)
ASSETS=['sparse_grass','leafy_grass','park_dirt']
def fetch(url):
    with requests.get(url,headers={'User-Agent':'SYSU-Campus-Visual-Study/1.0 (noncommercial architectural visualisation)'},timeout=(9,35),stream=True)as r:
        r.raise_for_status()
        assert r.url.startswith(('https://api.polyhaven.com/','https://dl.polyhaven.org/'))
        data=b''
        for chunk in r.iter_content(262144):
            data+=chunk;assert len(data)<=14000000
        return data
def scan(label):
    assert label in ASSETS
    endpoint='https://api.polyhaven.com/files/'+label
    raw=TEMP/(label+'_files.json')
    if not raw.exists():
        s=fetch(endpoint);json.loads(s);raw.write_bytes(s)
    index=read(raw);result=[]
    for role in ('Diffuse','Rough','nor_gl','Displacement','AO'):
        for size in (('2k','1k') if role in ('Diffuse','nor_gl')else('1k','2k')):
            opts=index.get(role,{}).get(size,{}).get('jpg')
            if not opts:continue
            url=opts['url']
            assert url.startswith('https://dl.polyhaven.org/file/ph-assets/Textures/jpg/'+size+'/'+label+'/')
            out=BASE/(label+'_'+role+'.jpg')
            try:
                data=out.read_bytes() if out.is_file()else fetch(url)
                if hashlib.md5(data).hexdigest()!=opts['md5']:continue
                with Image.open(BytesIO(data)) as im:
                    assert im.format=='JPEG'
                    size_px=list(im.size)
                    im.verify()
                if not out.exists():out.write_bytes(data)
                result.append(dict(channel=role,filename=out.name,width=size_px[0],height=size_px[1],origin=url,
                    sha256=digest(out),upstream_md5=opts['md5']))
                break
            except requests.RequestException as e:print('check',label,role,size,str(e)[:182],flush=True)
    return dict(name=label,license='CC0-1.0',license_page='https://polyhaven.com/license',page='https://polyhaven.com/a/'+label,channels=result)
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs=[pool.submit(scan,name)for name in ASSETS];data=[f.result()for f in jobs]
    for r in data:print(r['name'],[v['channel']for v in r['channels']],flush=True)
    assert all({'Diffuse','nor_gl','Rough'}<={v['channel']for v in q['channels']}for q in data)
    write(BASE/'来源与校验.json',data)
