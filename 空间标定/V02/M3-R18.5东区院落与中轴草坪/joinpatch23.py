from stage23 import *
from stones23 import plate23
def fill():
 p=geo('path472');original=p.area
 pts=next(p for k,_,_,p,w in routes()if k.endswith('301016472'))
 edge=pts[0];u=pts[0]-pts[1];u/=np.linalg.norm(u);v=np.array([u[1],-u[0]])
 a=edge-.073*u
 # The TIN had a 5 cm wedge on the inside of the first tangent. Clip to the real straight lip and keep the inner splay.
 z=Polygon([a-.908*v,a+.899*v,edge+.322*u+.897*v,edge+.245*u-.675*v])
 t=field(297)
 sel=(np.linalg.norm(t.mean(1)[:,:2]-edge,axis=1)<25)
 extra=z.difference(unionfast(t[sel]))
 b=max(polygonal(p.union(extra)),key=lambda g:g.area)
 savegeo('path472',b)
 a=read(QA/'广场与短路方案.json');a['links'][0]['area']=b.area;a['first_tangent_fill_m2']=b.area-original
 write(QA/'广场与短路方案.json',a);print('wedge',b.area-original,flush=True)
 plate23()
if __name__=='__main__':fill()
