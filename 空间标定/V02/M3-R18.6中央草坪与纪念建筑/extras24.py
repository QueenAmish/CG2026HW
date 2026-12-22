from axis24 import *
import zipfile, json
import onsite24
from pathlib import Path
import re
page=ROOT24/'四处现场视线.html'
html=page.read_text('utf8')
first=(PIC/'P000005_实观.json')
if (PIC/'P000005_试放.json').exists():
 a=read(first);b=read(PIC/'P000005_试放.json')
 assert np.max(abs(np.array(a['camera'])-b['camera']))<1.e-5 and a['lens']==b['lens']
 html=html.replace('<section><article><a href="对照/P000005_试放.png">','''<p>将此处图片与前文 P000005 对照，两次使用相同焦距和相机世界矩阵。</p><section><article><a href="对照/P000005_试放.png">''')
for path in re.findall(r'src="([^"]+)"',html):assert (ROOT24/path).is_file(),path
for heading,url,name in [
 ('先确认哪些楼翼','https://graduate.sysu.edu.cn/sites/default/files/2019-01/南校园黄传经堂（黄铭衍堂、林护堂）考场分布图.pdf','旧课室图'),
 ('处在岭南路','https://ce.sysu.edu.cn/zh-hans/SchoolIntro/LuDaHall','史达理堂'),
 ('林冠间仍能','https://zwc.sysu.edu.cn/node/761','351 栋地下层')]:
 html=html.replace('<p>'+heading,'<p><a href="'+url+'">'+name+'</a>　'+heading)
page.write_text(html,'utf8')
files=[page,*PIC.glob('P*.png'),*PIC.glob('P*.json'),CHECK24/'第28批全域预查.json',WD24/'look.json',ROOT24/'probe28.py',ROOT24/'look24.py',ROOT24/'lookcam24.py']
z=ROOT24/'R18.6_体量路侧补查.zip'
with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED)as zz:
 for f in files:
    if f==page:zz.writestr(page.name,html.replace('交付/体量优先级.html','体量优先级.png').replace('<a href="交付/沿路看校园.html">路线导览</a>',''))
    else:zz.write(f,f.relative_to(ROOT24).as_posix())
 zz.write(OUT24/'体量优先级.png','体量优先级.png')
 zz.write(OUT24/'未高模部件优先级.csv','未高模部件优先级.csv')
with zipfile.ZipFile(z)as zz:assert zz.testzip()is None
print(len(files),digest(z))
