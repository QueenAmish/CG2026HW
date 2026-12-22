from axis24 import *
from shapely.geometry import shape,Point,LineString
from shapely.ops import nearest_points
import shapely as sh
r=read(WD24/'finaltour.json')
h=read(WD24/'hulls.json.gz')
tree=sh.STRtree([shape(t['shape'])for t in h]);out={}
for k in ['000005','000133','000286','000103']:
 b=next(q for q in h if q['code']==k);g=shape(b['shape']);center=np.array(b['xy'])
 choices=[]
 for i,road in enumerate(r):
    q=np.array(road['pts']);dist=sh.distance(g,sh.points(q[:,:2]));idx=np.where((dist>14)&(dist<42))[0]
    for j in idx[::5]:
        p=q[j];p0=Point(*p[:2]);foot=nearest_points(g,p0)[0];d=np.array(foot.coords[0]);delta=d-p[:2]
        line=LineString([p[:2],d-.05*delta])
        if len(tree.query(line,predicate='intersects'))>0:continue
        drift=(d-center);view=center-p[:2]
        u=view/np.linalg.norm(view);side=u[::-1]*[-1,1];ring=np.array(g.exterior.coords)[:-1,:2]
        wide=np.ptp((ring-p[:2])@side)
        # Side steps give a framed exterior rather than a close-up of a single window.
        penalty=abs(dist[j]-min(35,max(21.,wide*.53)))+.39*abs(drift@side)+.14*abs(b['height']*.6-dist[j])
        choices.append((penalty,i,j,d.tolist()))
 if not choices:print('none',k);continue
 val,i,j,d=min(choices)
 pos=np.array(r[i]['pts'][j]);pos[2]+=1.63
 focus=.64*np.array(d)+.36*center
 target=np.r_[focus,pos[2]+min(8.9,b['height']*.322)]
 out['P'+k]=dict(angle=[pos.tolist(),target.tolist(),28.,121.],where=r[i]['title'],station=float(j*.5),percent=j*100/(len(r[i]['pts'])-1),code=k)
write(WD24/'look.json',out)
print(out)
