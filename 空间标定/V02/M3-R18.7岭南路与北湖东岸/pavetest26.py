from stone26 import *
def check():
 d=np.load(DATA/'bed.npz')
 t=d['v'][d['f'][:int(d['top'])]].astype(float)
 b=triindex(t);out=[]
 for p in ('court','paths','forecourt','kerb'):
    q=np.load(DATA/(p+'.npz'));t=q['v'][q['f'][:int(q['top'])]].astype(float)
    v=np.vstack([t.mean(1),t.reshape(-1,3)])
    z=trun(b,v[:,:2]);err=v[:,2]-z;ok=z>-10
    report=dict(part=p,points=len(v),missing=int((~ok).sum()),minimum=float(min(err)),maximum=float(max(err[ok])),through=int((err<0).sum()),position=v[np.argmin(err)].tolist())
    out.append(report);print(report,flush=True)
 write(CHECK/'承托表层抽测.json',out)
if __name__=='__main__':check()
