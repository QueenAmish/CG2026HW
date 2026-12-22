import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from axis24 import *
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from collections import Counter
import math,time
hulls=read(WD24/'hulls.json.gz')
v=[];f=[];label=[]
for h in hulls:
 if h['kind']=='D':continue
 ix=len(v);v.extend(h['v']);f.extend([[ix+i for i in row]for row in h['f']]);label.extend([h['code']]*len(h['f']))
tree=BVHTree.FromPolygons(v,f)
routes=read(WD24/'finaltour.json')
rows={h['code']:dict(hits=0,close=0,walk=0,air=0,at=None,by={},near=1.e4)for h in hulls if h['kind']!='H'}
def directions(pitches):
 return [(math.cos(a)*math.cos(math.radians(b)),math.sin(a)*math.cos(math.radians(b)),math.sin(math.radians(b)))for a in np.arange(72)*math.tau/72 for b in pitches]
dirs=[directions([-3,3,11,23,37]),directions([-15,-24,-34,-45,-57,-70,-83])]
cnt=0
for ir,r in enumerate(routes):
 for j,(x,y,z) in enumerate(r['pts'][::10]):
    for mode in (0,1):
        ori=(x,y,z+(43 if mode else 1.63))
        count=Counter();near={}
        for direction in dirs[mode]:
            hit,normal,face,d=tree.ray_cast(ori,direction,125. if mode else 56.)
            cnt+=1
            if hit is None:continue
            n=label[face]
            if n not in rows:continue
            count[n]+=1;near[n]=min(d,near.get(n,1.e4))
        for n,num in count.items():
            row=rows[n];row['hits']+=num;d=near[n]
            title=r['title']
            if num>=3:
                row['air'if mode else 'walk']+=1
                if not mode and d<=27:row['close']+=1
                by=row['by'].setdefault(title,[0,0]);by[mode]+=1
            if row['near']>d:
                row['near']=round(d,2);row['at']=[ir,j*10,round(j*1000/(len(r['pts'])-1),1),mode]
for t in rows.values():
 if t['at'] is None:t['near']=None
write(CHECK24/'体量视线取样.json',dict(rays=cnt,stations=cnt//864,rows=rows))
print('rays',cnt,len(rows),flush=True)
