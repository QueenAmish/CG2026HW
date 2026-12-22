from basis23 import *
def findparts():
 catalog=read(HALL/'geometry.json.gz')
 rows=[np.load(WORK/f'hallold-R17_Out_000129_{i:03d}.npz')['v']for i in range(3)]
 lookup=[cKDTree(t)for t in rows];summary={};bounds={}
 for c in catalog:
    if c['group']not in ('Exterior','Roof'):continue
    v=np.asarray(c['vertices']);p=np.c_[local(v),v[:,2]];found=False
    for j,g in enumerate(lookup):
        for start in g.query_ball_point(v[0],.0001):
            stop=start+len(v)
            if stop>len(rows[j])or abs(rows[j][start:stop]-v).max()>.00005:continue
            summary[c['id']]=[j,start,stop];found=True;break
        if found:break
    if not found:print('unmatched',c['id'])
    bounds[c['id']]=dict(lo=p.min(0),hi=p.max(0))
 write(WORK/'hallmap.json',summary);write(WORK/'bounds129.json',bounds)
 print(len(summary))
 for k in ['north-tower-w-relief','north-tower-e-relief','portico-columns','roof-tower-west','tiles-tower-west','north-tower-e-openings','portico-balustrades','entry-door','historic-downpipes']:
    print(k,summary.get(k),bounds[k])
if __name__=='__main__':findparts()
