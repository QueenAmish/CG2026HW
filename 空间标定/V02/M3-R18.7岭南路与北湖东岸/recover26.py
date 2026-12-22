from edition26base import *
from night25 import working,note,seconds,task
import os,sys,time,subprocess
def active(pid):
 r=subprocess.run(['tasklist.exe','/fi','PID eq '+str(pid),'/fo','csv','/nh'],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
 return b'python.exe'in r.stdout.lower()
if __name__=='__main__':
 pid=int(sys.argv[-1])
 while active(pid) and seconds()>4000:time.sleep(12)
 if seconds()<4000:raise SystemExit(0)
 note('补验湖东及分区')
 todo=['湖东岸首轮对照','院内水池','北门落客区','北湖低空','537北阶','536岭南路转角','榕荫与临湖入口','课程楼内望','组团屋顶','北楼石阶','东侧庭路']
 for i,name in enumerate(todo):
    p=PICS/(name+'_第二轮.json')
    if p.exists() and p.stat().st_mtime>(EXTG/'新增入图库/SCX000286.blend').stat().st_mtime and digest(p.with_suffix('.png'))==read(p)['hash_image']:continue
    if not task('cam26',['第二轮',864,7,name],'补拍%d'%i):note('需单独补核',camera=name)
 missing=[]
 for i,f in enumerate(FILES):
    p=CHECK/('复验%d.json'%i)
    if f.exists() and p.exists()and read(p)['assembly']==digest(f)and not read(p)['over3mm']:continue
    if not f.exists()and not task('entry26',[i],'重装%d'%i):missing.append(i);continue
    if not task('reviewsite26',[i],'重开%d'%i,700):missing.append(i)
 note('补核完毕',pending=missing)
