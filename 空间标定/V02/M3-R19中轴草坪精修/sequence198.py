import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from checkrun19 import task
from context198 import *
def execute():
 for job in sys.argv[1:]:
    if job=='model':
        if task('apply198','','build198'):raise RuntimeError('model')
        from panel198 import deploy
        deploy()
    elif job=='check':
        if task('read198','','read198'):raise RuntimeError(job)
    elif job=='base':
        for j,q in enumerate(['T01 T02 T03 T04 T05 T06','T07 T08 T09 T10']):
            if task('photos198','prior 840 8 '+q,'base198_'+str(j)):raise RuntimeError(job)
    elif job=='routes':
        if task('scene198','','rt198'):raise RuntimeError('routes')
    else:
        q={'west':'T02 T05 T10 T08','east':'T01 T03 T04','hall':'T06 T07 T09','dailyA':'L06 L07 L01 L12','dailyB':'L04 L10 L05 L09','dailyC':'L03 L08 L02 L11'}[job]
        settings='930 8 ' if job.startswith('daily')else '840 8 '
        if task('photos198','final '+settings+q,'look198_'+job):raise RuntimeError(job)
if __name__=='__main__':execute()
