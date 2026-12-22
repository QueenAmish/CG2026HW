"""Reconstruct only the neighbouring reference surfaces needed by the group readback.
The additions are read from R17.2 at V01 coordinates. Never write to the shared scene.
"""
from reference import *
from shapely.geometry import Polygon,shape
import shapely as sh
from scipy.spatial import cKDTree
from prepare import triangles
import sys
PLAN=R17/'工作/精修/显示计算'
work=HERE/'private'
def main():
 grade=PLAN/'329坡脚连续过渡.npz';ribbon=PLAN/'入户全图接合172.npz'
 report=ribbon.with_suffix('.json')
 ann=read(report)
 d=np.load(HERE/'context.npz');tri=d['tri'].astype('d');road=d['road']
 g=np.load(grade);orig=g['raw'];orig=orig[orig[:,0,0]>360]
 patch=g['new'];patch=patch[patch[:,0,0]>360]
 assert len(orig)==4 and len(patch)==7280
 # Preserve a small, independently replayable excerpt with its parent IDs.
 parent=g['source_triangle'][g['new'][:,0,0]>360]
 oldids=np.flatnonzero(g['raw'][:,0,0]>360)
 assert np.array_equal(np.unique(parent),oldids)
 loc=np.searchsorted(oldids,parent)
 np.savez_compressed(HERE/'329原位坡脚.npz',raw=orig,new=patch,parent=loc)
 dist,indices=cKDTree(tri.mean(1)).query(orig.mean(1))
 assert np.max(abs(tri[indices]-orig))<.0001
 keep=np.ones(len(tri),bool);keep[indices]=False
 tri=np.concatenate([tri[keep],patch]);road=np.r_[road[keep],np.repeat(False,len(patch))]
 contact=read(PLAN/'入户地下室让位172.json');assert ann['base']==contact['base']==read(HERE/'context.json')['source_sha256']
 checks={}
 for n in (87,100,112):
  key=f'{n:06}';home=root(n)
  assert ann['contact_sha'][key]==sha(home/'contacts_R172.json')
  checks[key]=dict(contact=ann['contact_sha'][key],outline=sha(home/'原位有效占地.geojson'))
  if n==112:continue
  cut=home/'地下层墙芯裁地.geojson';r=contact['parts'][key]
  assert r['source_sha']==sha(cut)
  c=shape(r['outline']);shell=shape(read(cut)['features'][0]['geometry']);assert c.hausdorff_distance(shell)<.002
  idx=np.where((tri[:,:,:2].min(1)<c.bounds[2:]).all(1)&(tri[:,:,:2].max(1)>c.bounds[:2]).all(1))[0]
  keep=np.ones(len(tri),bool);v=[];rds=[]
  for i in idx:
   q=tri[i];p=Polygon(q[:,:2])
   if not c.intersects(p) or p.area<1e-9:continue
   keep[i]=False
   u=np.cross(q[1]-q[0],q[2]-q[0])
   for piece in triangles(p.difference(c)):
    if not Polygon(piece).exterior.is_ccw:piece=piece[::-1]
    v.append([[x,y,q[0,2]-((x-q[0,0])*u[0]+(y-q[0,1])*u[1])/u[2]] for x,y in piece])
    rds.append(road[i])
  tri=np.concatenate([tri[keep],v]);road=np.r_[road[keep],rds]
  checks[key].update(cut=sha(cut),area_m2=c.area,replaced=int((~keep).sum()),subdivided=len(v))
 bins=dict(tri=tri.astype('f'),road=road)
 panels=np.load(ribbon);metadata={}
 for k in ['000087','000100','000053','000054','000055','000058']:
  for end in 'vfm':bins[k+end]=panels[k+end]
  for row in ann['paths'][k]['paths']:
   if row['label'][:6]in checks:metadata[row['label']]={key:v for key,v in row.items() if key!='profile'}
 np.savez_compressed(work/'site172.npz',**bins)
 summ=read(R17/'实景精修/复核/338庭院与329转角复验.json')['notes'][1]
 assert summ['key']=='329'
 save(HERE/'原位公面依据.json',dict(sha256={str(p.name):sha(p) for p in [HERE/'context.npz',grade,ribbon,report,PLAN/'入户地下室让位172.json']},
   public_source=ann['base'],checks=checks,route_metadata=metadata,
   grade329={k:v for k,v in summ.items() if k not in ['sections','domain','protected_faces']},
   bend329={k:v for k,v in summ['sections'][0].items() if k!='paired'},
   note='校内米制原坐标。共用南路随 000087 入户组加载。329 新面逐三角替换原来四面，地下裁地限于已定的两栋墙芯。原始母面和两库未改写。'))
 print('context',len(tri),checks,metadata.keys())
if __name__=='__main__':main()
