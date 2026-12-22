from pathlib import Path
import sys,base64,zlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from hedge192 import *
from lane192 import paint
from views192 import C as cams,v
def deliver(s):
 data=read(buf/'routes192.json')
 code=(A/'中央草坪巡览.py').read_text('utf8')
 pack=base64.b85encode(zlib.compress(json.dumps(data,ensure_ascii=False,separators=(',',':')).encode(),9)).decode()
 code=code.replace(next(l for l in code.splitlines()if l.startswith('PACK=')),'PACK='+repr(pack))
 code=code.replace('中央草坪 · 实走与俯览','中轴草坪 R19.2 · 九条路线')
 compile(code,'中央草坪巡览.py','exec')
 text=bpy.data.texts['中央草坪巡览.py'];text.clear();text.write(code)
 (NEW/'中央草坪巡览.py').write_text(code,'utf8')
 (NEW/'去中轴漫游.cmd').write_text((A/'去中轴漫游.cmd').read_text('utf8').replace(updated.name,target.name),'utf8')
 with (NEW/'漫游路线.csv').open('w',encoding='utf-8-sig',newline='')as f:
    w=csv.writer(f);w.writerow(['路线','三维折线长度 m','采样站'])
    for t in data:w.writerow([t['title'],round(t['cum'][-1],2),len(t['pts'])])
 col=bpy.data.collections.new('核对 · R19.2 取景');s.collection.children.link(col)
 for k in cams:
    c=bpy.data.cameras.new(k);o=bpy.data.objects.new('原位 · '+k,c);col.objects.link(o);v.frame(o,k)
 s['R19_stage']='R19.2 / 多视角核对 · 花坛与东道';s.name='中央草坪 · R19.2'
if __name__=='__main__':
 report=read(proof/'west-三线.json')
 assert len(report)==9 and all(t['gaps']==0 and t['peak']<.18 for row in report.values()for t in row)
 s=openfile(buf/'轴线白审.blend')
 west(s);h=Surface(s)
 avenue(s,h);shape_gardens(s,h);paint(s)
 deliver(s);s.view_layers[0].update()
 save(target);note('done',sha(target),target.stat().st_size)
