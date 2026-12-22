from views import *
from zipfile import ZipFile,ZIP_DEFLATED,ZIP_STORED
import json,hashlib,shutil,re
from struct import unpack
def export():
 for file,title in [('all','八区鸟瞰总览'),('map','八区位置索引'),('close','八区场景近景')]:
    src=ROOTC/('output/playwright/'+file+'.png')
    assert src.is_file()
    shutil.copyfile(src,ROOTC/(title+'.png'))
 files=[ROOTC/'分区截图.html']+[p for p in ROOTC.glob('*.png')]
 page=files[0].read_text('utf8')
 rows=json.loads(page.split('const reg=')[1].split(', find=id')[0])
 assert len(rows)==8
 src=read(OUT/'复核/近景/保存版.json')
 assert digest(HOST)==src['master']
 for k in src['libraries']:
    assert digest(OUT/k)==src['libraries'][k],k
 def readsize(p):return unpack('>II',p.read_bytes()[16:24])
 for no,name,t1,t2,_,_,extra in rows:
    assert t1 and t2
    for rel in [t1,t2,extra]:
        if not rel:continue
        image=ROOTC/rel
        meta=ROOTC/'记录'/(image.stem+'.json')
        record=read(meta)
        assert record['hash']==src['master'] and record['hash_image']==digest(image)
        w,h=readsize(image)
        if rel==t1:assert w==2160 and h==1440
        if rel==t2:assert (w,h)==(1296,810)
        files.extend([image,meta])
 print('images',len([p for p in files if p.suffix=='.png']),[readsize(ROOTC/(q+'.png'))for q in ('八区鸟瞰总览','八区场景近景','八区位置索引')])
 assert len(set(files))==len(files)
 files.append(ROOTC/'记录/索引.json')
 checksum=ROOTC/'截图校验.txt'
 checksum.write_text(''.join(f'{digest(f)}  {f.relative_to(ROOTC).as_posix()}\n' for f in files),'utf8')
 files.append(checksum)
 target=ROOTC/'南校园_R18.4_八区截图.zip'
 with ZipFile(target,'w') as z:
    for p in files:
        z.write(p,'南校园 R18.4 八区截图/'+p.relative_to(ROOTC).as_posix(),compress_type=ZIP_STORED if p.suffix=='.png'else ZIP_DEFLATED)
 with ZipFile(target) as z:
    assert not z.testzip() and len(z.namelist())==len(files)
    for p in files:
        with z.open('南校园 R18.4 八区截图/'+p.relative_to(ROOTC).as_posix()) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==digest(p)
 print(target.name,target.stat().st_size,digest(target),'OK')
if __name__=='__main__':export()
