from views import *
import shutil
for key,title in [('球场东门_定版','06 园东湖对岸球场'),('南区路肩_柱脚复核','08 生命科学学院与南区路肩')]:
 p=VIEWS/(key+'.png');meta=read(p.with_suffix('.json'))
 assert digest(p)==meta['image'] and meta['input_sha']==digest(HOST)
 output=ROOTC/'实景机位'/(title+'.png')
 shutil.copyfile(p,output)
 write(ROOTC/'记录'/(title+'.json'),dict(model=HOST.name,hash=meta['input_sha'],hash_image=meta['image'],camera=meta['camera'],lens=meta['lens'],mode='R18.4 交付实拍机位的 Cycles 模型截图',source=key))
print('OK')
