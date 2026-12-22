import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sites28 import *
import runpy
import cam27 as c
routes=runpy.run_path(str(RELEASE/'校园巡览.py'))
def go(token):
 # use the exact original field for R187 so same-camera seam checks remain meaningful
 if token.startswith('B'):
    match={'BW':([414.0,297.71,14.14],[426.,308.,13.46],28.,117.),'BE':([439.73,306.73,12.84],[418.57,302.1,13.67],31.,126.),'BLE':([421.64,302.13,12.92],[424.48,308.45,13.35],26.,74.),'BME':([408.,297.96,14.64],[404.,302.11,15.02],23.,82.),'BARC':([415.,303.,46.],[407.,306.,13.],26.,141.)}
    title='松涛园南弧'+token;c.e.e.EXTRA[title]=match[token]
 elif token.startswith('R'):
    q=read(next((VIEW/'路线抽查').glob(token[1:]+'*步行*.json')))
    mat=np.array(q['camera']);p=mat[:3,3];d=-mat[:3,2]
    title=token+'路面复照'
    c.e.e.EXTRA[title]=(list(p),list(p+18*d),q['lens'],147.)
 else:
    i,station,heading=map(int,token.split('_'))
    road=routes['ROADS'][i];p,d=routes['pose'](road,station*.5,turn=math.radians(heading))
    title='%02d_%s_%04d_%d'%(i,road['title'],station,heading)
    c.e.e.EXTRA[title]=(list(p),list(p+21*d),27.9,101. if i>=23 else 122.)
 c.e.PRE=PR/('修后'if 'redo'in sys.argv else '原位')
 c.e.PRE.mkdir(exist_ok=True)
 print(title,'start',flush=True)
 c.e.shooting(title,'总图',822,7)
if __name__=='__main__':go(sys.argv[-1])
