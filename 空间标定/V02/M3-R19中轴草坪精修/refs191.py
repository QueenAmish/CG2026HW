from base19 import *
from html.parser import HTMLParser
class Source(HTMLParser):
 def __init__(self):
    super().__init__();self.img=[];self.links=[]
 def handle_starttag(self,t,attrs):
    d=dict(attrs)
    if t=='img':self.img.append(d)
    if t=='a'and d.get('href'):self.links.append(d)
import requests,urllib.parse,concurrent.futures
private=D/'私有取证';private.mkdir(exist_ok=True)
urls={'sysu':'https://wgb.sysu.edu.cn/article/194','eda':'https://edf-edaao.sysu.edu.cn/article/517','dream':'https://www.sysu.edu.cn/news/info/1971/247041.htm','sohu':'https://www.sohu.com/a/334614295_407309','lawn':'https://www.sohu.com/a/779893064_161794','commons':'https://commons.wikimedia.org/wiki/Category:Honglok_Campus','photos':'https://commons.wikimedia.org/wiki/Category:Standing_statues_of_Sun_Yat-sen_in_Sun_Yat-sen_University'}
def check(t):
 k,u=t
 try:
    r=requests.get(u,timeout=12);r.raise_for_status()
    soup=Source();soup.feed(r.content.decode('utf8','replace'))
    rows=[]
    for img in soup.img:
        src=img.get('data-src')or img.get('src')or''
        if not src or src.startswith('data:'):continue
        if not any(e in src.lower()for e in ('.jpg','.png','.jpeg','/files/','/images/','/download.jsp','/system/')):continue
        rows.append([urllib.parse.urljoin(u,src),img.get('alt','')[:60]])
    a=[urllib.parse.unquote(q['href'])for q in soup.links if '/wiki/File:'in q['href'] or '/wiki/Category:'in q['href']]
    dump(private/(k+'.json'),dict(url=u,images=rows,links=list(dict.fromkeys(a))))
    print(k,r.status_code,len(rows),len(a),flush=True)
 except Exception as e:print(k,str(e)[:88],flush=True)
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(5)as th:list(th.map(check,urls.items()))
