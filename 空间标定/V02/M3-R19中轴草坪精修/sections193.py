from pathlib import Path
import sys,math,bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from touch193 import *
sections=[
 ('05d','马丁堂南阶下口横剖',(110.2,15.947),(118.6,14.24)),
 ('07d','永芳堂东坪至原校道',(-93.7,-63.95),(-70.5,-68.61)),
 ('11d','黑石屋西门外石径横剖',(139.48,-105.08),(140.37,-99.15)),
 ('12d','陈寅恪故居两种路面',(159,-36),(159,-23.1))]
s=openfile(dest)
check=rec('主审回读.json');assert check['sha']==sha(dest)
h=Surface(s);known=set(check['paving'])
res=[]
for k,label,a,b in sections:
 length=math.dist(a,b);n=math.ceil(length/.018)
 points=[];names=set()
 for i in range(n+1):
    xy=[x+(y-x)*i/n for x,y in zip(a,b)]
    hits=h.hits(*xy,28.,10.)
    old=next((f for f in hits if f[2]not in known),None)
    new=next((f for f in hits if f[2]in known),None)
    if new:names.add(new[2])
    points.append([round(length*i/n,4),None if old is None else round(old[0],6),None if new is None else round(new[0],6)])
 note(k,len(points),len(names),sum(p[1]is None for p in points))
 res.append(dict(view=k,title=label,a=a,b=b,names=sorted(names),samples=points))
log('交接剖面.json',dict(sha=check['sha'],columns=['distance_m','base_xyz_z_m','added_paving_z_m'],sections=res))
