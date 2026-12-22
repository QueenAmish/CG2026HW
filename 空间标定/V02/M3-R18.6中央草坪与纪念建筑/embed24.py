from axis24 import *
import zlib,base64
def export():
 source=read(WD24/'tour.json')
 if (WD24/'supports.npz').exists():
    from scipy.ndimage import maximum_filter1d
    x=np.load(WD24/'supports.npz')
    info=read(CHECK24/'实地表复核.json')
    ban={j for row,j,k,z in info['obstructions']}
    lengths=[]
    for i,r in enumerate(source):
        here=np.flatnonzero(x['row']==i)
        p=x['q'][here].copy()
        road=x['road'][here];valid=(road>0)&(abs(p[:,2]-road)<.067)&(~np.isin(here,list(ban)))&(x['sky'][here]<p[:,2]+28.)
        v=np.flatnonzero(valid)
        if not len(v):r['pts']=[];continue
        k=np.flatnonzero((np.diff(v)>1)|(abs(np.diff(road[v]))>.16))+1
        section=max(np.split(v,k),key=len)
        p[:,2]=road
        r['pts']=p[section].round(5).tolist()
        lengths.append([r['title'],int(len(here)),int(len(section)),round(float(abs(np.diff(p[section,2])).max()),4)if len(section)>1 else 0.])
    source=[q for q in source if len(q['pts'])>10]
    write(CHECK24/'沿途步行.json',dict(routes=lengths,km=sum((len(q['pts'])-1)*.5 for q in source)/1000,lines=len(source)))
    with (OUT24/'漫游路径.csv').open('w',encoding='utf-8-sig')as f:
        f.write('沿途,候选点,保留点,半米间最大高差m,长度m\n')
        for t,n,k,h in lengths:
            if k>10:f.write(f'{t},{n},{k},{h},{(k-1)/2:.1f}\n')
 write(WD24/'finaltour.json',source)
 token=base64.b85encode(zlib.compress(json.dumps(source,separators=(',',':')).encode('utf8'),9)).decode('ascii')
 (OUT24/'校园巡览.py').write_text((ROOT24/'tourcore24.py').read_text('utf8').replace('__PACK__',token),'utf8')
 print(len(source),len(token),flush=True)
if __name__=='__main__':export()
