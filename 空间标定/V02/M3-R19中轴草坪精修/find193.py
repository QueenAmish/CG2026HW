from base19 import *
import requests,concurrent.futures,io
from PIL import Image
A=D/'私有取证/全片193';A.mkdir(exist_ok=True,parents=True)
refs=read(A/'sources.json')
previous={x[0]:x for x in read(A/'index.json')}if(A/'index.json').exists()else {}
seen={v['src']for k,v in refs.items()if k in previous}
def store(item):
 k,obj=item
 out=A/(k+'.jpg')
 if k in previous:return previous[k]
 if obj['src'] in seen:return [k,'duplicate']
 seen.add(obj['src'])
 try:
    if not out.exists():
        res=requests.get(obj['src'],timeout=16)
        if res.status_code!=200:return [k,res.status_code]
        data=res.content
        img=Image.open(io.BytesIO(data))
        img.verify()
        if max(img.size)<230:return [k,'thumb']
        out.write_bytes(data)
    return [k,200,Image.open(out).size,sha(out)]
 except Exception as e:return [k,type(e).__name__]
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(5)as jobs:rows=list(jobs.map(store,refs.items()))
 print(collections.Counter(q[1]for q in rows),[q[0] for q in rows if q[1]==200]);dump(A/'index.json',rows)
