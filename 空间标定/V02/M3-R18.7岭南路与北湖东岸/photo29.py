from seat29 import *
import requests,io
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
refs=ZONE/'私有取证';refs.mkdir(exist_ok=True)
def get_source(p):
 name,url=p
 try:
    r=requests.get(url,timeout=12)
    print(name,r.status_code,len(r.content),r.headers.get('Content-Type'),flush=True)
    if not r.ok:return
    img=Image.open(io.BytesIO(r.content));img.verify()
    tgt=refs/(name+'.'+img.format.lower());tgt.write_bytes(r.content)
    return dict(file=tgt.name,source=url,size=img.size,sha=digest(tgt))
 except Exception as err:print(name,str(err)[:86],flush=True)
if __name__=='__main__':
 jobs=[('学校2019','https://zwc.sysu.edu.cn/sites/default/files/inline-images/11_2.png'),
       ('南面2017','https://img.mp.itc.cn/upload/20170406/ad8230f4a1b842519e2b6a79e664e383_th.jpeg'),
       ('南厅2017','https://img.mp.itc.cn/upload/20170406/d3a89680f0a749b6932f54c22fc7658e_th.jpeg')]
 with ThreadPoolExecutor(3) as ex:rec=[r for r in ex.map(get_source,jobs) if r]
 write(OUT/'补图来源.json',rec);print(rec)
