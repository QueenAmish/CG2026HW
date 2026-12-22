from inspect21 import *
ZONE=z
def go():
 split=np.load(WORK21/'grow.npz')
 v=split['v'];f=split['f'];refmat=split['ref'];owners=refmat[:,0]
 # Round XY to a millimetre only to match independently serialized tile vertices. Check Z separately.
 q=np.rint(v[:,:2].astype(float)*1000.).astype('int64')
 _,lookup=np.unique(q[:,0]*2000000+q[:,1],return_inverse=True)
 edge=f[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
 ids=lookup[edge];mi=ids.min(1);ma=ids.max(1);pairs=mi.astype('int64')*len(v)+ma
 rank=np.argsort(pairs,kind='stable');i,j=rank[:-1],rank[1:]
 use=(pairs[i]==pairs[j])&(mi[i]!=ma[i])&(owners[i//3]!=owners[j//3])
 i,j=i[use],j[use]
 table=collections.defaultdict(list)
 for a,b in zip(i,j):
    ia=int(owners[a//3]);ib=int(owners[b//3])
    A,B=ZONE['land'][ia],ZONE['land'][ib]
    if not all(inside(t['key'])for t in (A,B)):continue
    p=v[edge[a]];t=v[edge[b]]
    length=float(np.linalg.norm(p[0,:2]-p[1,:2]));dz=abs(np.sort(p[:,2])-np.sort(t[:,2]))
    if length>.002:table[tuple(sorted((ia,ib)))].append([p,t,length,float(np.max(dz)),a//3,b//3])
 refs={n:np.load(WORK21/('base%03d.npz'%n))['m'] for n in set(owners)}
 def tint(a):
    i=owners[a];r=ZONE['land'][i];m=refs[i][refmat[a,1]];return r['actual'][m]['diff'],r['ids'][m][2]['diff']
 samples=[];stat=[]
 for (ia,ib),ls in table.items():
    sa=ZONE['land'][ia];sb=ZONE['land'][ib]
    wrong=active=0;lw=0.
    for p,t,l,dz,ai,bi in ls:
        a,b=tint(ai),tint(bi)
        wrong+=a[0]!=b[0];active+=a[1]!=b[1]
        if a[0]!=b[0]:
            lw+=l;samples.append([*p.mean(0),l,dz,ia,ib])
    stat.append(dict(a=sa['key'],b=sb['key'],edges=len(ls),length=sum(i[2]for i in ls),different_mesh=wrong,affected_length=lw,different_object=active,dz_max=max(i[3]for i in ls)))
 write(QC21/'地块边界核查.json',stat)
 print(len(stat),len(samples),sum(t['affected_length']for t in stat),sum(x['different_object']for x in stat),max(x['dz_max']for x in stat))
 print(sorted(stat,key=lambda q:-q['different_mesh'])[:2])
 np.save(WORK21/'breaks.npy',np.array(samples))
if __name__=='__main__':go()
