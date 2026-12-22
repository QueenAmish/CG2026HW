from series193 import *
from base193 import *
if __name__=='__main__':
 for k in range(90):
    if 'R19 saved' in (D/'assemble193.log').read_text('utf8'):break
    time.sleep(2)
 assert dest.is_file()and 'R19 saved' in (D/'assemble193.log').read_text('utf8')
 for tag,areas in [('E','10 11 12'),('W','06 07 08'),('L','04 05'),('N','01 02 03'),('C','09 13 14')]:
    keys=[r[0]for r in rec('锁定相机.json')if r[0][:2] in areas.split()]
    n=task('shoot193','after 816 6 '+areas,'after'+tag+'193')
    if n:
        for sub in areas.split():
            remain=[r for r in keys if r.startswith(sub)and not (qdir/'after'/(r+'.json')).is_file()]
            if remain:task('shoot193','after 784 6 '+' '.join(remain),'retry'+sub+'193')
    print('complete',tag,len(list((qdir/'after').glob('*.png'))),flush=True)
    if (D/'stop193.flag').exists():break
