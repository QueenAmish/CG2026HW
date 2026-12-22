from sector25 import *
import requests,html.parser,concurrent.futures
from urllib.parse import urljoin,urlparse
class Document(html.parser.HTMLParser):
 def __init__(self):
    super().__init__();self.urls=[];self.labels=[]
 def handle_starttag(self,tag,attrs):
    at=dict(attrs)
    if tag=='img'and at.get('src'):self.urls.append(at['src'])
 def handle_data(self,text):
    if text.strip()and len(text.strip())<180:self.labels.append(text.strip())
pages={'alumni':'https://lingnan.sysu.edu.cn/node/3724','year':'https://lingnan.sysu.edu.cn/node/3674','news':'https://lingnan.sysu.edu.cn/article/3237','architect':'https://lingnan.sysu.edu.cn/article/3081','forum':'https://lingnan.sysu.edu.cn/node/948'}
def get(item):
 k,url=item
 try:
    r=requests.get(url,timeout=17)
    if r.status_code!=200:return dict(key=k,url=url,error=r.status_code)
    p=Document();p.feed(r.content.decode('utf8',errors='replace'))
    return dict(key=k,url=url,links=[urljoin(url,u)for u in p.urls if u.startswith(('/','https:')) and not ('logo'in u.lower()or u.startswith('//'))],mentions=[s for s in p.labels if any(q in s for q in ['葆定','林护','黄传','黄铭'])])
 except Exception as e:return dict(key=k,url=url,error=str(e)[:120])
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(max_workers=3)as pool:q=list(pool.map(get,pages.items()))
 write(SCR/'sources286.json',q)
 for d in q:print(d['key'],d.get('error'),len(d.get('links',[])),str(d.get('links',[]))[:140],flush=True)
