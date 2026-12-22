from notes193 import *
from pathlib import Path
import csv,math,shutil,html,hashlib,zipfile,os,sys
import numpy as np
from PIL import Image,ImageStat
import shapely as sh
from shapely.geometry import box
from shapely.ops import unary_union
def distance(x,y):
 return ((x[0]-y[0])**2+(x[1]-y[1])**2)**.5
def copy(p,q):
 if q.is_file()and sha(p)==sha(q):return
 q.parent.mkdir(parents=True,exist_ok=True)
 shutil.copyfile(p,q)
def evidence():
 links=refs();scenes=rec('锁定相机.json')
 assert len(scenes)==50
 reg=rec('新增原位植被.json')
 allsites=rec('场地分区.json')
 index=[]
 for (k,z,parts),loc in zip(zones,pins):
    group=[row[1]for row in scenes if row[0][:2]==k]
    feature=sum(o['area']for o in allsites if o['zone']==k)
    txt=[str(len(group))+' 个取景方向']
    if feature>0:txt.append('铺装约 '+str(round(feature))+' 平方米')
    if parts:txt.append('部件 '+' · '.join(str(x).zfill(3)for x in parts))
    index.append(dict(id=k,name=z,pin=loc,links=links[k],note=notes[k],counts='　'.join(txt),parts=parts))
 data=dict(model=dest.name,base=prev.name,source=sha(prev),mode='region R19.3, model review, not surveyed locations',zones=index,views=[])
 data['area']=[[round(x,2),round(y,2)]for x,y in unary_union([box(*r)for r in regions]).exterior.coords]
 data['blocks']=[r['shape']['coordinates'][0]for r in ids.values()]
 data['lines']=[[r[:2]for r in t['pts'][::8]]for t in read(TMP/'R192/routes192.json')]
 root=NEW/'照片';root.mkdir(exist_ok=True)
 camera_meta={}
 for code,name,pos,aim,lens,kind in sorted(scenes):
    old,now=[rec(f'{tag}/{code}.json') for tag in ['before','after']]
    assert now['camera']==old['camera']and now['lens']==old['lens']and now['source']==dest.name
    a=now['camera'];dx=-a[0][2];dy=-a[1][2];turn=math.degrees(math.atan2(-dy,dx));deg=math.degrees(math.atan2(dx,dy))%360
    text=['北','东北','东','东南','南','西南','西','西北'][int((deg+22.5)//45)%8]
    files={};camera_meta[code]=dict(before=old,after=now)
    for tag,key in [('before','before'),('after','after'),('exposure','light')]:
        p=qdir/tag/(code+'.png')
        if not p.is_file() and tag=='exposure':continue
        if tag!='exposure':assert sha(p)==camera_meta[code][key]['hash']
        else:
            exposure=rec('exposure/'+code+'.json');camera_meta[code]['exposure']=exposure
            assert exposure['lens']==lens and np.allclose(exposure['matrix'],a,atol=.00001)
        t=root/key/(code+'.png');copy(p,t);files[key]=t.relative_to(NEW).as_posix()
    with Image.open(root/'after'/(code+'.png'))as im:mean=ImageStat.Stat(im.convert('L')).mean[0]
    row=dict(id=code,name=name,detail=detail[code],x=round(pos[0],2),y=round(pos[1],2),z=round(pos[2],2),turn=round(turn,3),beam=round(49*18/lens,2),orientation='朝'+text,lens=lens,kind='抬高观察'if kind=='raised'else '平视',highlight=bool(mean<63 and files.get('light')),ev=exposure['ev']if 'light'in files else 0.,**files)
    data['views'].append(row)
 with (NEW/'拍摄清单.csv').open('w',encoding='utf-8-sig',newline='')as fp:
    w=csv.writer(fp);w.writerow(['机位','区域','位置','相机 X','相机 Y','相机 Z','方向','焦距 mm','类型','修订前','修订后','可选曝光','复核重点'])
    for v in data['views']:w.writerow([v['id'],zones[int(v['id'][:2])-1][1],v['name'],v['x'],v['y'],v['z'],v['orientation'],v['lens'],v['kind'],v['before'],v['after'],v.get('light',''),v['detail']])
 dock=NEW/'核对';dock.mkdir(exist_ok=True)
 dump(dock/'分区资料与机位.json',data);dump(dock/'同机位回读.json',camera_meta)
 page=(D/'atlas193.tpl').read_text('utf8').replace('MODEL_DATA',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/'))
 (NEW/'全区照片.html').write_text(page,'utf8')
 print('plate',len(index),len(data['views']),sum('light'in q for q in data['views']))
def extra():
 for n in ['中央草坪巡览.py','漫游路线.csv']:copy(OLD/n,NEW/n)
 (NEW/'去中轴漫游.cmd').write_text((OLD/'去中轴漫游.cmd').read_text('utf8').replace(prev.name,dest.name).replace('--python "中央草坪巡览.py"','--python "中央草坪巡览.py" --python "全区取景.py"'),'utf8')
 for p in qdir.glob('*.json'):copy(p,NEW/'核对'/p.name)
 for p in (qdir/'clay').glob('*.png'):copy(p,NEW/'照片'/'white'/p.name)
 for name in ['base193','poses193','raw193','surfaces193','measure193','foot193','plan193','courts193','beds193','windows193','place193','touch193','skin193','trim193','flora193','groundcoat193','assemble193','camera193','shoot193','check193','seams193','notes193']:
    copy(D/(name+'.py'),NEW/'复现脚本'/(name+'.py'))
 for name in ['base19','probe19','shoot191','sites191','finish19','clip19','visual19','paths19','trees191','refine192','hedge192','collars192','avenue192','grounds192','work192','survey192','verify19']:
    copy(D/(name+'.py'),NEW/'复现脚本'/(name+'.py'))
def sign():
 files=sorted(p for p in NEW.rglob('*') if p.is_file()and p.name!='SHA256SUMS.txt')
 digest=rec('主审回读.json');assert sha(dest)==digest['sha']
 (NEW/'SHA256SUMS.txt').write_text(''.join(sha(p)+'  '+p.relative_to(NEW).as_posix()+'\n'for p in files),'utf8')
 print('manifest',len(files),sum(q.stat().st_size for q in files))
def zipout(with_model=False):
 z=D/('SYSU-Central-Lawn-R19.3.zip'if with_model else 'SYSU-R19.3-Photos.zip')
 with zipfile.ZipFile(z,'w',allowZip64=True)as fp:
    for p in sorted(NEW.rglob('*')):
        if not p.is_file():continue
        n=p.relative_to(NEW).as_posix()
        if not with_model and not(n.startswith('照片/')or n.startswith('核对/')or n in ['全区照片.html','白模与接地.html','十四区速览.png','拍摄清单.csv','打开说明.md','资料与建模依据.md','evidence.json']):continue
        assert '私有取证'not in n
        fp.write(p,NEW.name+'/'+n,compress_type=zipfile.ZIP_STORED if p.suffix in ['.blend','.png']else zipfile.ZIP_DEFLATED)
 with zipfile.ZipFile(z)as arc:
    for n in arc.namelist():
        with arc.open(n)as s:assert hashlib.file_digest(s,'sha256').hexdigest()==sha(NEW/Path(*Path(n).parts[1:]))
    print('zip',len(arc.namelist()),z.stat().st_size)
 z.with_suffix('.zip.sha256').write_text(sha(z)+'  '+z.name+'\n','ascii')
if __name__=='__main__':evidence();extra()
