from layout192 import *
import gzip
a=np.array([6.92692,57.344032]);b=np.array([18.96,120.45])
V=(b-a)/np.linalg.norm(b-a);M=np.stack(([V[1],-V[0]],V))
soil=np.concatenate([np.load(p)['t']for p in d.glob('western-*gr.npz')])
soil=soil[abs(np.cross(soil[:,1]-soil[:,0],soil[:,2]-soil[:,0])[:,2])>1.e-7]
poly=sh.polygons(soil[:,:,:2]);tree=STRtree(poly)
line=LineString([a,b]);walk=line.buffer(.477,cap_style='flat')
records=[]
def put(q,slot):
 for i in tree.query(q,predicate='intersects'):
    for face in sh.get_parts(poly[i].intersection(q)):
        if face.area<.000002 or face.geom_type!='Polygon':continue
        c=np.array(face.exterior.coords)[:-1]
        if not face.exterior.is_ccw:c=c[::-1]
        first,w,h=soil[i];norm=np.cross(w-first,h-first)
        z=first[2]-(c-first[:2])@norm[:2]/norm[2]
        dy=.0038 if slot=='joint'else rng.uniform(.0107,.0119)
        records.append([slot,.036,np.c_[c,z+dy].round(6).tolist()])
put(walk,'joint')
for along in np.arange(0.,line.length,.56):
 for j in [-.477,0]:
    q=box(j+.0025,along+.0025,j+.4745,along+.5575)
    q=sh.transform(q,lambda s:s@M+a)
    put(q.intersection(walk),rng.choice(['path2','path2','path3','path1']))
with gzip.open(d/'westwalk.json.gz','wt',encoding='utf8')as f:json.dump(records,f)
dump(qa/'史达理堂石径.json',dict(a=a,b=b,width=.954,file='m209',source='https://www.beyondvision.cn/show/195.html',length=line.length,faces=len(records),status='photo_estimated / transverse road to transverse road from registered north step, current post-repair detail unknown'))
print(len(records))
