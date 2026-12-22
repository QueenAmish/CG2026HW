"""Plan over actual solids before export; Blender validates the resulting individual paths after reopen."""
from objects335 import *
from wings335 import STAIRS,KS
from scipy.ndimage import distance_transform_edt
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from PIL import Image,ImageDraw
step=.154
areas={}
def obstacle_boxes():
    rows=[]
    for code,g in groups.items():
        if not g.v or g.meta['walk_role'] not in ['both','obstacle']:continue
        if code.startswith('GROUND') or code.endswith('-SLAB') or code.endswith('-PLATE') or code.startswith('R-'): continue
        v=np.asarray(g.v);s=np.asarray(g.splits)
        low=np.minimum.reduceat(v,s,axis=0);high=np.maximum.reduceat(v,s,axis=0)
        if code=='SCH-BRICK-ENCLOSURE':
            low=np.vstack([low[:2],[[9.34,9.09,F],[17.07,9.09,F],[9.34,-.2,F]]])
            high=np.vstack([high[:2],[[15.11,9.3,F+4.345],[25.75,9.3,F+4.345],[26.05,.01,F+4.345]]])
        if code=='SG-UPPER-GALLERY':continue
        rows.append(np.hstack((low,high)))
    return np.vstack(rows)
class Net:
    def __init__(self,l,boxes,start):
        self.z=z=Z[l];self.l=l
        pp=BBASE if l=='B1' else (KBOX if l.startswith('K') else BASE)
        self.ox,self.oy,xh,yh=pp.bounds;self.ox-=.6;self.oy-=.6
        self.nx=int((xh-self.ox+.61)/step);self.ny=int((yh-self.oy+.61)/step)
        img=Image.new('L',(self.nx,self.ny),1);d=ImageDraw.Draw(img)
        for p in polys(pp):
            d.polygon([self.pix(q) for q in p.exterior.coords],0)
            for ring in p.interiors:d.polygon([self.pix(q) for q in ring.coords],1)
        for r in boxes[(boxes[:,5]>z+.057)&(boxes[:,2]<z+1.78)&(boxes[:,3]>=self.ox)&(boxes[:,4]>=self.oy)&(boxes[:,0]<=xh)&(boxes[:,1]<=yh)]:
            d.rectangle([self.pix(r),self.pix(r[3:])],fill=1)
        for code,x,y,w,lo,hi in __import__('wings335').CORE:
            j=int(l[-1]) if l.startswith('L') else 0
            if lo<j<=hi:d.rectangle([self.pix((x,y)),self.pix((x+5.48,y+2*w+.17))],1)
        if l!='B1' and l!='L1':d.rectangle([self.pix((14.5,60)),self.pix((18.4,63.45))],1)
        if l=='L2':d.rectangle([self.pix((17.20,.63)),self.pix((25.47,10.10))],1)
        if l=='L5':
            for area in [rect(0,0,79,47.59),rect(0,47.59,34.22,68.31),rect(57.54,110,63.0,138.2),rect(0,127.63,57.54,138.2),rect(0,105,17.8,128)]:
                a,b,c,d0=area.bounds;d.rectangle([self.pix((a,b)),self.pix((c,d0))],1)
        self.clear=distance_transform_edt(1-np.asarray(img))*step
        self.available=ok=self.clear>=.35
        self.counts=np.full(ok.shape,-1,np.int32);self.counts[ok]=np.arange(np.count_nonzero(ok))
        self.coords=np.column_stack(np.where(ok))
        src=[];tg=[];weights=[]
        for dy,dx,dist0 in [(0,1,1.),(1,0,1.),(1,1,1.41421),(1,-1,1.41421)]:
            q=np.roll(self.counts,(-dy,-dx),(0,1));cond=(q>=0)&ok;src.append(self.counts[cond]);tg.append(q[cond])
            weights.append(dist0*(1+.06/(self.clear[cond]+.02)))
        M=csr_matrix((np.concatenate(weights),(np.concatenate(src),np.concatenate(tg))),shape=(len(self.coords),len(self.coords)))
        n0=self.pick(start,False,1.1)
        self.dist,self.prev=dijkstra(M,directed=False,indices=n0,return_predecessors=True)
        self.start=start
    def pix(self,q):return (int(round((q[0]-self.ox)/step)),int(round((q[1]-self.oy)/step)))
    def world(self,x,y):return (self.ox+x*step,self.oy+y*step,self.z)
    def pick(self,t,reachable=True,tol=.72):
        x,y=self.pix(t);r=ceil(tol/step);jj=[]
        for j in range(max(0,y-r),min(y+r+1,self.ny)):
            for i in range(max(0,x-r),min(x+r+1,self.nx)):
                w=self.counts[j,i]
                if w>=0 and (not reachable or np.isfinite(self.dist[w])):
                    d=dist(self.world(i,j)[:2],t[:2])
                    if d<tol:jj.append((d,w))
        if not jj:raise ValueError(f'no connected landing {self.l} at {t} within {tol}m')
        return int(min(jj)[1])
    def sight(self,a,b):
        i,j=self.coords[a];I,J=self.coords[b]
        r=max(2,int(max(abs(i-I),abs(j-J))*2.22))
        y=np.linspace(i,I,r).round().astype(int);x=np.linspace(j,J,r).round().astype(int)
        return np.all(self.available[y,x])
    def route(self,t,exact=False,tol=.72):
        i=self.pick(t,True,tol);ids=[]
        while i>=0:ids.append(i);i=int(self.prev[i])
        ids.reverse();ans=[self.start]
        a=0
        while a<len(ids)-1:
            b=min(a+96,len(ids)-1)
            while b>a+1 and not self.sight(ids[a],ids[b]):b=max(a+1,int(a+(b-a)*.70))
            while b<len(ids)-1 and self.sight(ids[a],ids[b+1]):b+=1
            a=b;y,x=self.coords[ids[a]];ans.append(self.world(x,y))
        if len(ans)==1:ans.append(self.world(*self.pix(t)))
        if exact:ans.append((t[0],t[1],self.z))
        return ans
def link(first,second):
    if dist(first[-1],second[0])<1e-6:return first+second[1:]
    return first+second
def make():
    boxes=obstacle_boxes();print('Navigation occupancy primitives',len(boxes),flush=True)
    trunk={'L1':bands['west']};nets={}
    def layer(l):
        if l not in nets:nets[l]=Net(l,boxes,trunk[l][-1])
        return nets[l]
    for i in [1,2,3,4]:
        l='L'+str(i);s=STAIRS[('M',l)]
        trunk['L'+str(i+1)]=link(link(trunk[l],layer(l).route(s[0],True)),s)
    s=list(reversed(STAIRS[('M','B1')]))
    trunk['B1']=link(link(trunk['L1'],layer('L1').route(s[0],True)),s)
    for i in [0,2,4,6]:
        l=KS[i];s=STAIRS[('K',l)]
        trunk[KS[i+1]]=link(link(trunk[l],layer(l).route(s[0],True)),s)
    s=bands['sg'];trunk['SG']=link(link(trunk['L1'],layer('L1').route(s[0],True,1.10)),s)
    path('READERS-WEST-TO-EAST','L1',link(link(trunk['L1'],layer('L1').route(bands['east'][-1],True)),list(reversed(bands['east']))),.20)
    for key,rs in trunk.items():
        path('WEST-LANDING-'+key,key,rs,.18 if key=='SG' else .20)
    notes=[];failed=[]
    for rid,room0 in rooms.items():
        l=room0['level']
        if rid not in R:raise ValueError('missing destination '+rid)
        tgt=R[rid]
        if l=='SG':ps=trunk[l]
        else:
            try:tail=layer(l).route(tgt,tol=.92)
            except ValueError:
                try:tail=layer(l).route(tgt,tol=2.44)
                except ValueError:
                    failed.append([rid,l,tgt]);continue
            ps=link(trunk[l],tail)
        room0['target_uv_m']=list(ps[-1][:2])
        notes.append({'id':rid,'design':tgt,'actual':ps[-1][:2],'shift_m':dist(tgt,ps[-1][:2])})
        path('TO-'+rid,l,ps,.175 if l=='SG' else .20,room_id=rid)
    write_json(P/'navigation_targets.json',{'failed':failed,'targets':notes})
    print('unreachable',failed,flush=True)
    if failed:raise ValueError('unreachable rooms '+str(failed))

