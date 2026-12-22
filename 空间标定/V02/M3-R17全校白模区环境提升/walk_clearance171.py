"""Intersect the ruled walking band along each registered centreline with *all* public grade triangles.
A point grid can miss centimeter-wide wedges across a door. Use line/triangle clipping with linear heights instead.
"""
from route_real171 import *
from shapely import linestrings
import warnings
def cross(u,v):return u[...,0]*v[...,1]-u[...,1]*v[...,0]
def corridor(start,end,arr,g,thresh=.21):
    # Each native triangle has an affine z. Clip segment parameter to the three oriented halfplanes.
    segment,roi=g.space.query(linestrings(np.stack([start[:,:2],end[:,:2]],axis=1)))
    a=start[segment];b=end[segment];p=g.xyz[roi]
    if not len(p):return []
    q0=np.zeros(len(p));q1=np.ones(len(p))
    for j in range(3):
        d=p[:,(j+1)%3,:2]-p[:,j,:2]
        left=cross(d,a[:,:2]-p[:,j,:2])
        right=cross(d,b[:,:2]-p[:,j,:2])
        k=right-left
        w=np.divide(-left,k,out=np.zeros_like(k),where=abs(k)>1.e-12)
        q0=np.where(k>1.e-12,np.maximum(q0,w),q0)
        q1=np.where(k<-1.e-12,np.minimum(q1,w),q1)
        q1[(abs(k)<=1.e-12)&(left<-1.e-10)]=-1.
    def difference(t):
        r=a+t[:,None]*(b-a)
        return p[:,0,2]-np.sum((r[:,:2]-p[:,0,:2])*g.n[roi,:2],axis=1)-r[:,2]
    z0=difference(q0);z1=difference(q1)
    lo=np.minimum(z0,z1);hi=np.maximum(z0,z1)
    meet=(hi>thresh)&(lo<1.83)&(q1>=q0)
    hit=[]
    for j in np.flatnonzero(meet):
        band=abs(z0[j]-z1[j])
        pos=int(segment[j]);s=roi[j]
        length=np.linalg.norm(a[j,:2]-b[j,:2])
        age=probe.INDEXED['objects'][g.obj[s]]
        if band>.00001:
            width=max(0,min(1.83,hi[j])-max(thresh,lo[j]))/band
        else:width=1.
        hit.append([int(arr[pos]),float(length),float(lo[j]),float(hi[j]),float((q1[j]-q0[j])*width*length),age['key'],int(g.face[s]),
            (a[j]+(b[j]-a[j])*(q0[j]+q1[j])*.5).tolist()])
    return hit
def run():
    assert 'final'in sys.argv
    set_mode(False)
    revised=read(VER/'现行入口路线复读.json')
    assert revised['passed']
    results=[];active=[];counts=Counter()
    for r in SOURCE:
        b=r['part_id'][-6:]
        if b=='000003':info=[(p['id'],'原导览',p['points'])for p in read(VER/'格兰堂原路径与实模配准.json')['routes']]
        else:_,_,_,info,pts,code=itinerary(b)
        starts=[];ends=[];keys=[];indices=[]
        for id,level,seq in info:
            basis=np.asarray(seq,dtype='d')
            if b in revised['updated_approaches']and id==revised['updated_approaches'][b]['source_path']:
                entry=revised['updated_approaches'][b]['world_path_local_xyz']
                basis=np.vstack([np.asarray(entry),basis[18:]])if b=='000011'else np.asarray(entry)
                counts['reprofiled_entrances']+=1
            starts.extend(basis[:-1]);ends.extend(basis[1:]);keys.extend([[id,level,j]for j in range(len(basis)-1)])
        a=np.asarray(starts);d=np.asarray(ends)
        if not len(a):continue
        lo=np.minimum(a[:,:2].min(0),d[:,:2].min(0))-.02;hi=np.maximum(a[:,:2].max(0),d[:,:2].max(0))+.02
        g=Ground([lo,hi]);ix=np.flatnonzero((np.minimum(a[:,2],d[:,2])<g.h.max()+.01)&(np.linalg.norm(a[:,:2]-d[:,:2],axis=1)>.00001))
        shown=defaultdict(list);over=defaultdict(list)
        if len(ix):
            hits=corridor(a[ix],d[ix],ix,g)
            for row in hits:
                i=row[0];tag=keys[i][0]
                row[0]=keys[i][2]
                shown[tag].append(row)
        tally=0
        for k,events in shown.items():
            seg={t[0]for t in events};count=len(seg);tally+=count
            alerts=sorted(events,key=lambda x:-min(1.83,x[3]))
            candidates=dict(building=b,name=r['name'],route=k,segments=count,supports=len(events),
                  total_intersect_length_m=sum(t[4]for t in events),nearest_positions=alerts[:5])
            active.append(candidates)
            print('test',b,k[:34],count,round(candidates['total_intersect_length_m'],3),str(alerts[0][5]),np.round(alerts[0][-1],3),round(float(alerts[0][3]),3),flush=True)
        results.append(dict(code=b,paths=len(info),segments=len(a),height_eligible=len(ix),alert_count=tally))
    counts.update(parts=len(results),routes=sum(r['paths']for r in results),segments=sum(r['segments']for r in results),eligible=sum(r['height_eligible']for r in results),alerts=len(active))
    print('profile',counts)
    write(VER/'现行路线连续公共面交叉筛查.json',dict(source=probe.INDEXED['parent'],bounds=[.21,1.83],counts=counts,cases=active,per_building=results,
        scope='只对地表进行连续线段与三角面裁切。用离脚面0.21米至1.83米的行走带排除单级踏步，非通行规范判定。折点线段按原登记顺序，不推定图中同行路线连通。'))
if __name__=='__main__':run()
