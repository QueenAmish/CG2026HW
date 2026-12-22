from plan29 import *
def run():
 f=bedzone()
 raw1=read(OUT/'walk.json')
 sources=np.asarray(read(hall353/'model.json')['paths'][0]['points'])[:23,:2]
 paths0={'spring':sources[::-1],'arc':np.array(f['centre']),'step':np.array([[444.344,294.58],[444.62,294.22],[444.77,293.74],[444.78,293.32],[444.72,292.47],[444.479,292.236]])}
 nearby=[]
 for k in [7,8]:
    points=np.asarray(paths[k]['pts'])
    for j,pt in enumerate(points):
        if 399<pt[0]<452 and 273<pt[1]<309:
            nearby.append(dict(id=k,n=j,p=pt.tolist()))
 for k,seq in paths0.items():
    r=LineString(seq)
    pts=sh.get_coordinates(sh.line_interpolate_point(r,np.linspace(0,r.length,int(np.ceil(r.length/.074))+1)))
    dirs=np.gradient(pts,axis=0);dirs/=np.linalg.norm(dirs,axis=1)[:,None]
    paths0[k]=(pts[None]+np.array([-.23,0,.23])[:,None,None]*dirs[None,:,::-1]*[-1.,1.]).tolist()
 # Samples on each side of the seam. Path edges bordering earth or the door are separate from road contact checks.
 tests=[]
 for q in sh.get_parts(f['near']):
    edge=q.exterior;ss=np.arange(.033,edge.length,.082);a=sh.get_coordinates(sh.line_interpolate_point(edge,ss));t=sh.get_coordinates(sh.line_interpolate_point(edge,ss+.019))-a
    t=t/np.linalg.norm(t,axis=1)[:,None];n=t[:,::-1]*[-1.,1.]
    inward=np.where(sh.contains_xy(q,*(a+n*.019).T),1.,-1.)
    a0=a+n*inward[:,None]*.019;b0=a-n*inward[:,None]*.019
    for b0j,a0j in zip(b0,a0):
        left,right=Point(a0j),Point(b0j)
        if not q.covers(left)or q.covers(right):continue
        own=next((k for k in ['public','front']if f[k].covers(right)),None)
        if own:tests.append([own,a0j,b0j])
 print('pairs',len(tests))
 write(IN/'probe.json',dict(seams=tests,paths=paths0,existing=nearby))
if __name__=='__main__':run()
