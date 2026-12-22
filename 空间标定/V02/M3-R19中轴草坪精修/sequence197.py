from context197 import *
from checkrun19 import task
import time,subprocess
def jobs():
 for key in sys.argv[1:]:
    if key=='follow':
        for j in range(40):
            if 'Blender quit' in (D/'priorB197.log').read_text('utf8',errors='replace'):break
            time.sleep(2)
    elif key in ('all','audit'):
        for script in ('audit197','validate197','walktest197','runtime197'):
            if task(script,'',script):raise RuntimeError(script)
    elif key in ('final','neutral'):
        setting='final 930 8' if key=='final'else 'neutral 510 2'
        for j,group in enumerate(['L01 L12 L08 L03','L04 L10 L05 L09','L02 L11 L06 L07'] if key=='final'else ['L01 L02 L03 L04 L05 L06 L07 L08 L09']):
            if task('photos197',setting+' '+group,key+'197_'+str(j)):raise RuntimeError(str(j))
    elif key=='build':
        if task('build197','','build197'):raise RuntimeError(key)
if __name__=='__main__':jobs()
