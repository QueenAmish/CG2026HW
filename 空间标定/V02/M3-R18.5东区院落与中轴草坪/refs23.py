from base23 import *
import requests,concurrent.futures
from PIL import Image
def get(d):
 url=d['direct_url'];fp=WORK/(d['id']+'.jpg')
 try:
    x=requests.get(url,timeout=13);x.raise_for_status()
    fp.write_bytes(x.content)
    size=Image.open(fp).size
    print(d['id'],size,digest(fp)==d.get('sha256_viewed'),flush=True)
 except Exception as e:print(d['id'],str(e)[:80])
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(5)as pool:
    list(pool.map(get,[im for d in read(HALL/'evidence.json')['records'] if d['id']in ('HS-02','HS-05','HS-08','HS-06') for im in d['media']]))
