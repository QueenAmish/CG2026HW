from views import *
import json,shutil,numpy as np
def makeindex():
 p=VIEWS/'R184_校园总览.png';d=read(p.with_suffix('.json'))
 assert d['scene_sha']==digest(HOST)and d['image_sha']==digest(p)
 shutil.copyfile(p,ROOTC/'全校总图.png')
 ss=d['ss'];w,h=d['projection'][-2:]
 mat=np.asarray(d['view_matrix'])
 def uv(pt):return np.round((mat[:2]@np.asarray(pt)+mat[3,:2])/[ss*w,ss*h]*100,3).tolist()
 rows=[]
 for n,center,eye,span in AREAS:
    x,y=uv(center)
    rows.append([n[:2],n[3:],x,y])
 write(ROOTC/'记录/索引.json',rows)
 return rows
if __name__=='__main__':print(makeindex())
