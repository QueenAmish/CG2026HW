from axis24 import *
from urllib.parse import quote
import re,html
import requests,concurrent.futures
from PIL import Image
files={'old':'中山大学孙中山铜像.jpg','front':'中山大学南校园 - 孙中山铜像 - 2026-05-12 01.jpg','angle':'中山大学南校园 - 孙中山铜像 - 2026-05-12 02.jpg','pavilion':'Xingting Bower.jpg'}
def get(item):
 code,name=item
 url='https://commons.wikimedia.org/wiki/File:'+quote(name.replace(' ','_'))
 try:
    p=requests.get(url,timeout=17);p.raise_for_status();doc=p.content.decode("utf8","replace")
    direct=html.unescape(re.search(r'class="fullImageLink".*?<a href="([^"]+)"',doc,re.S)[1])
    cred=re.search(r'id="fileinfotpl_aut".*?</td>.*?<td[^>]*>(.*?)</td>',doc,re.S)
    creator=html.unescape(re.sub('<[^>]*>', '',cred[1]).strip())if cred else 'not supplied'
    license=re.findall(r'href="(https?://creativecommons.org/(?:licenses|publicdomain)/[^"]+)"',doc)
    path=PHOTO/(code+'.jpg')
    img=requests.get(direct,timeout=25);img.raise_for_status()
    path.write_bytes(img.content)
    im=Image.open(path)
    print(code,im.size,creator[:42],license[:2],flush=True)
    return dict(code=code,name=name,url=url,direct=direct,author=creator,license=license[:2],sha=digest(path))
 except Exception as e:print(code,str(e)[:148],flush=True)
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(3)as p:ls=list(p.map(get,files.items()))
 write(CHECK24/'实景出处.json',[x for x in ls if x])
