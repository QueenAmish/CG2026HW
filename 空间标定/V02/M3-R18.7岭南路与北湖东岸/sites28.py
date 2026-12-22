from sector27 import *
import ast,re,zlib,base64
SR=W/'工作/路口';PR=W/'对照/路口';TALK=W/'复核/路口'
for d in (SR,PR,TALK):d.mkdir(exist_ok=True,parents=True)
l=(PREV/'校园巡览.py').read_text('utf8')
paths=json.loads(zlib.decompress(base64.b85decode(ast.literal_eval(re.search(r'^PACK=(.*)$',l,flags=re.M).group(1)))))
hall353=next((SCHOOLS/'批次19').glob('000290*'))
u=np.array([.58264,-.81273]);u/=np.linalg.norm(u);v=np.array([-u[1],u[0]])
axes=np.stack([u,v]);cent=np.array([448.96,261.276])
def tolocal(x):return (x-cent)@axes.T
def world(q):return q@axes+cent
def slope():
 rows=[]
 for i,r in enumerate(paths):
    x=np.array(r['pts']);g=np.gradient(x[:,2])/.50
    if not (abs(g)>.1).any():continue
    p=np.where(abs(g)>.10)[0]
    for ids in np.split(p,np.where(np.diff(p)>6)[0]+1):
        if not len(ids):continue
        j=ids[np.argmax(abs(g[ids]))]
        rows.append(dict(id=i,key=r['title'],station=int(j),idx=ids.tolist(),xy=x[j,:2],z=x[j,2],g=g[j]))
        print(i,j,x[j].round(2),len(ids),round(g[j],3))
 write(TALK/'较陡段.json',rows)
if __name__=='__main__':slope()
