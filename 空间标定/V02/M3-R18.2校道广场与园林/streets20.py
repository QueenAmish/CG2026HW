from top20 import *
records=read(QC/'支路与车道.json')['by_way']
fixtures=read(QC/'校道设施落位.json');checks=read(QC/'端头复核.json')
samp=np.load(TMP/'stations.npz')
data=[]
for k,v in ROUTES.items():
 near=samp['route']==k
 xy=samp['xy'][near];hit=samp['hit'][near]
 w=np.linalg.norm(xy[:,0]-xy[:,2],axis=1)/.78
 med=float(np.median(w))if len(w)else 0.
 missing=np.isnan(hit[:,1,0])
 nm=v['name'] or ''
 klass={'逸仙路':'花岗岩主线','岭南路':'石材及接续','松园路':'花岗岩','园东路':'沥青','园北路':'沥青','康乐路':'混凝土'}.get(nm,'承袭与局部推定')
 data.append([k,nm,v['highway'],klass,len(xy),round(med,2),int(missing.sum()),round(records.get(k,0),2),sum(q['way']==k for q in fixtures),sum(q['osm']==k for q in checks)])
assert len(data)==165 and sum(r[4]for r in data)==28502
with (REL/'道路逐线清单.csv').open('w',encoding='utf-8-sig',newline='')as f:
 writer=csv.writer(f);writer.writerow(['osm_id','原名','原道路类别','用料判读','横断位置数','原模型采样宽中位数m','原中心未命中含裁切边界','本轮分板设计面积m²','新增设施','保留复核点']);writer.writerows(data)
print('corridors',len(data),sum(q[-1]for q in data),sum(q[-2]for q in data))
