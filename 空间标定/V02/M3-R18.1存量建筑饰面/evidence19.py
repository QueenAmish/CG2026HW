from scope19 import *
import requests,concurrent.futures as cf,io
from PIL import Image
import hashlib
private=DATA/'工作站参考';private.mkdir(exist_ok=True)
def project(d):
 k=d.name[:6];z=(d/'evidence.json').read_text('utf-8-sig')
 urls=re.findall(r'https?://[^"\s]+',z)
 return urls
pairs={'220':[6,13,32,33],'284':[10,13,18],'296':[15,17],'135':[6,13,20],'113':[7,10],'282':[9],'295':[1,5,7],'065':[4],'102':[1,9],'066':[4],'291':[3]}
def request(item):
 k,n=item
 path=next(HIGH.glob('批次*/000'+k+'*'))
 u=project(path)[n]
 result=dict(code='000'+k,record=n,url=u)
 try:
    assert u.startswith(('https://','http://')) and not '?' in u.replace('?e=.jpg','')
    p=private/(k+'_'+str(n)+'.jpg')
    if not p.exists():
        r=requests.get(u,timeout=11)
        r.raise_for_status()
        im=Image.open(io.BytesIO(r.content));im.verify()
        p.write_bytes(r.content)
    image=Image.open(p);result.update(sha256=digest(p),size=image.size);print(p.name,image.size,flush=True)
 except Exception as e:result['unable']=str(e)[:29]
 return result
if __name__=='__main__':
 with cf.ThreadPoolExecutor(5)as pool:rec=list(pool.map(request,[(k,i)for k,indices in pairs.items()for i in indices]))
 write(DATA/'取证.json',rec)
