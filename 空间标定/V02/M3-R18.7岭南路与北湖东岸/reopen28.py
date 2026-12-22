from night25 import *
from sites28 import *
def batch():
 limit=time.time()+730
 while read(state)['worker']==19408 and read(state)['job']!='门前定稿反馈'and time.time()<limit:time.sleep(10)
 score=read(RELEASE/'复核/重开/0.json')
 if score.get('play',{}).get('foot359',0)<370 or score.get('sha256')!=digest(MASTER):
    note('主图 359 未过，先核定');return
 ok=[0]
 for i in [1,2,3,4,5,6,7,8]:
    f=NEXT[i];prev=read(RELEASE/'复核/重开'/f'{i}.json')
    if prev.get('play',{}).get('foot359',0)>370 and prev['sha256']==digest(f):
        ok.append(i);continue
    if not task('entry27',[i],'seal-build%d'%i,680):note('区域制作退回',index=i);break
    if not task('check27',[i],'seal-check%d'%i,740):note('区域保存回读退回',index=i);break
    ok.append(i)
 note('九入口复验结束',indices=ok,free=shutil.disk_usage(W).free)
if __name__=='__main__':batch()
