from context196 import *
import requests,urllib.parse as up
from lxml import html
session=requests.Session()
session.headers['User-Agent']='SYSU-CG2026HW/1.0 (student architecture visual documentation; https://github.com/QueenAmish/CG2026HW) python-requests/'+requests.__version__
def page(url):
 r=session.get(url,timeout=20);r.raise_for_status();return html.fromstring(r.content.decode('utf-8'))
def listing():
 u='https://commons.wikimedia.org/wiki/Category:Guangzhou_South_Campus_of_Sun_Yat-sen_University';out={}
 for i in range(5):
    doc=page(u)
    for el in doc.xpath('//a[starts-with(@href,"/wiki/File:")]'):
        dest=up.unquote(el.get('href'))
        if '中山大学' in dest and not dest.endswith('svg'):
            out[dest.split('File:')[-1]]=up.urljoin(u,el.get('href'))
    nxt=doc.xpath('//a[contains(@href,"filefrom=")]/@href')
    if not nxt:break
    u=up.urljoin(u,nxt[-1])
 dump(private196/'category.json',out)
 print(len(out),[a.replace('中山大学南校园_-_','').split('_-_')[0]for a in out if '2026' in a][:112])
if __name__=='__main__':listing()
