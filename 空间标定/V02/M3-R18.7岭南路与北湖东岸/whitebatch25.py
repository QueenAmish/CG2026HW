from sector25 import *
from pathlib import Path
from datetime import datetime as dt
import time,subprocess,os
folder=next((SCHOOLS/'批次29').glob('000286*'))
blender=Path('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe')
def main():
 valid=False
 for i in range(194):
    try:valid=read(W/'日志/连续处理.json')['job']=='队列本段完毕'
    except Exception:pass
    if valid:break
    time.sleep(5)
 if not valid:raise RuntimeError('other job not yet finished')
 env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONIOENCODING='utf-8')
 for script,label,argv in [('inspect286','neutral286',[]),('white286','finishlib',['pbr'])]:
    with (W/'日志'/(label+'.log')).open('w',encoding='utf8')as h:
        print('start',label,dt.now().isoformat(),flush=True)
        subprocess.run([str(blender),'--background','--factory-startup','--disable-autoexec','--threads','9','--python-exit-code','1','--python',str(W/(script+'.py')),'--',*argv],stdout=h,stderr=subprocess.STDOUT,cwd=W,env=env,creationflags=subprocess.CREATE_NO_WINDOW,check=True,timeout=1300)
    print('finished',label,dt.now().isoformat(),flush=True)
    if script=='inspect286':
        with (W/'日志/confirm286.log').open('w',encoding='utf8')as h:
            subprocess.run([str(blender),'-b','--factory-startup','--disable-autoexec','-t','6','--python-exit-code','1','-P',str(SCHOOLS/'共享/check_model.py'),'--',str(folder),'--output',str(REPORT/'286独立复核.json')],stdout=h,stderr=subprocess.STDOUT,env=env,creationflags=subprocess.CREATE_NO_WINDOW,check=True,timeout=220)
if __name__=='__main__':main()
