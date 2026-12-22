from axis24 import *
import re,json,subprocess,csv
from html.parser import HTMLParser
class Check(HTMLParser):
 def __init__(self):super().__init__();self.files=set();self.ids=[];self.data=[];self.paths=0
 def handle_starttag(self,t,a):
    values=dict(a)
    for key in ['href','src']:
        h=values.get(key)
        if h and not any(s in h for s in ['#',':','{','+','http']):self.files.add(h)
    if 'id'in values:self.ids.append(values['id'])
    if t=='path'and 'data-id'in values:self.data.append(values['data-id'])
    if t=='path'and values.get('class')=='route':self.paths+=1
if __name__=='__main__':
 for p in OUT24.glob('*.html'):
    t=p.read_text('utf8')
    chk=Check();chk.feed(t)
    missing=[q for q in chk.files if not (OUT24/q).is_file()]
    if missing:print(p.name,missing[:8])
    if p.stem not in ['体量优先级','沿路看校园']:continue
    assert len(chk.ids)==len(set(chk.ids));assert not re.findall(r'__[A-Z_]+__',t)
    if p.stem=='体量优先级':assert len(set(chk.data))==181
    else:assert chk.paths==23
    s=t.split('<script>')[1].split('</script>')[0]
    subprocess.run(['node','--check'],input=s.encode(),check=True)
    print('checked',p.name,len(chk.files),len(chk.ids),flush=True)
 for k in ['嵌花截线','群落落位','三线核查','实地表复核','校界接边']:
    assert (CHECK24/(k+'.json')).read_bytes()==(OUT24/'复核/中轴步行'/(k+'.json')).read_bytes(),k
 assert read(CHECK24/'校界接边.json')['degenerate']==0
 assert read(CHECK24/'实地表复核.json')['root_over3mm']==0
 for q in ['铜像北望台','惺亭南阶','双塔嵌花','松园路西望']:
    a=read(PIC/(q+'_更新.json'));b=read(PIC/(q+('_首轮.json'if q=='松园路西望'else '_原版.json')))
    assert np.max(abs(np.array(a['camera'])-b['camera']))<.00001 and a['lens']==b['lens']
 print('passed')
