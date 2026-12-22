from commons24 import *
import hashlib
def acquire(item):
 k,name=item
 path=PHOTO/(k+'.jpg')
 actual=name.replace(' ','_')
 token=hashlib.md5(actual.encode(),usedforsecurity=False).hexdigest()
 loc='https://upload.wikimedia.org/wikipedia/commons/'+token[0]+'/'+token[:2]+'/'+quote(actual)
 print(k,loc,flush=True)
 try:
    res=requests.get(loc,timeout=45,headers={'User-Agent':'CampusReconstruction/1.0 (https://openai.com; educational geometry study) python-requests/2.x'})
    res.raise_for_status();path.write_bytes(res.content)
    i=Image.open(path);print(k,i.size,flush=True)
    return dict(code=k,filename=name,size=i.size,sha=digest(path),url='https://commons.wikimedia.org/wiki/File:'+quote(actual),original=loc)
 except Exception as e:print(k,str(e)[-210:])
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(2) as t:items=list(t.map(acquire,files.items()))
 write(CHECK24/'原图来源.json',[q for q in items if q])
