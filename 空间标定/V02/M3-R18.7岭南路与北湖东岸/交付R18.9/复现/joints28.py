from pave275 import *
def close():
 # Match the individual exposed ends of each apron. At a real step, keep the 113 mm riser.
 acc=[];slots=[];checks=[]
 rows=rsite['entry_aprons']
 for ix,(r,s)in enumerate(zip(rows,rows[1:])):
    x=np.array(r['surface_local'])[:,-1];y=np.array(s['surface_local'])[:,0]
    ends=[-.82,.02]
    if len(x)>2:ends.insert(1,x[1,1])
    if len(y)>2:ends.insert(1,y[1,1])
    def point(p,t,is_lower):
        m=0 if len(p)==2 or t<p[1,1]-.0001 or abs(t-p[1,1])<.0001 and is_lower else 2
        z=p[m,2]+(p[m+1,2]-p[m,2])*(t-p[m,1])/(p[m+1,1]-p[m,1])
        return [*loc(p[0,0],t),z]
    def add_face(a,b,c,d,slot):
        if np.linalg.norm(np.cross(np.array(b)-a,np.array(c)-a))>1.e-9:
            acc.append([a,b,c]);slots.append(slot)
        if np.linalg.norm(np.cross(np.array(c)-a,np.array(d)-a))>1.e-9:
            acc.append([a,c,d]);slots.append(slot)
    pitch=np.unique(ends)
    for t0,t1 in zip(pitch,pitch[1:]):
        a,b,c,d=point(x,t0,False),point(y,t0,False),point(y,t1,True),point(x,t1,True)
        add_face(a,b,c,d,2 if ix%3 else 4)
        if t0>-.81:
            add_face(a,point(x,t0,True),point(y,t0,True),b,2)
        checks.append([r['id'],s['id'],a,b,c,d])
    print(r['id'],s['id'],y[0,0]-x[0,0],flush=True)
 t=np.array(acc);v,f=np.unique(t.reshape(-1,3).astype('f'),axis=0,return_inverse=True)
 f=f.reshape(-1,3)
 assert not np.any(np.roll(f,1,1)==f)
 np.savez_compressed(TEMP/'STONE275_return.npz',v=v,f=f.astype('i'),mi=np.array(slots,'i'))
 write(TRACE/'园东店面柱间接缝.json',dict(joins=checks,triangles=len(f)))
if __name__=='__main__':close()
