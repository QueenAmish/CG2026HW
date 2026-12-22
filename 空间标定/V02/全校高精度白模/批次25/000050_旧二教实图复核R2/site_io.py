"""Build bottom faces over the *unaltered* active upper triangles including irregular public edges."""
from plan import *
from collections import Counter
def mat(s):return matidx(int(s))
def model():
 reg=load('contacts_R172.json')
 assert reg['ground_sha256']==site.probe.INDEXED['parent']==SURFACE
 reach={p['id']:p for p in reg['paths']}
 rects={}
 def rect(name,x,u,y,v,top,facetype):
  x,u=sorted((x,u));y,v=sorted((y,v))
  assert min(u-x,v-y)>.015,(name,x,u,y,v)
  rects[name]=(x,u,y,v,top,facetype)
 # Two distinct flight directions in plan; the two higher platforms turn into the hall.
 for k,d in STAIRS.items():
  sign=1 if k=='E'else -1
  x=d['x'];r=d['clear']/2;dep=(d['upper']-d['lower'])/(d['n']-1)
  for j,m in enumerate(reach[k]['flight']):
   key=m['source_component'];z=m['top_z'];v=d['lower']+j*dep
   if j<d['n']-1:
    rect(key,x-r,x+r,v,v+dep,z,'step')
    for side in [-1,1]:rect(key+'.C'+str(side),x+side*r,x+side*(r+.117),v,v+dep,z+.087,'cheek')
   else:
    rect(key,sign*X,x+sign*r,d['upper'],d['end'],z,'landing')
    rect(key+'.out',x+sign*r,x+sign*(r+.117),d['upper'],d['end'],z+.087,'cheek')
 for k,(x,sign,n,width)in GATES.items():
  going=(abs(x)-G_WIDTH)/n
  for j,m in enumerate(reach[k]['flight']):
   key=m['source_component'];z=m['top_z'];u=x-sign*j*going
   rect(key,u,u-sign*going,CROSS-width*.5,CROSS+width*.5,z,'side_step')
   for s in [-1,1]:rect(key+'.C'+str(s),u,u-sign*going,CROSS+s*width*.5,CROSS+s*(width*.5+.066),z+.066,'cheek')
 rect('gallery.pavement',-G_WIDTH,G_WIDTH,-G_EDGE,-YS,FLOOR,'gallery')
 # Structural base blocks; these extend below grade and carry a continuous floor plate in the real room.
 rect('bearing.bed',-X,X,-Y,Y,FLOOR-.042,'footing')
 rect('bearing.south',-S_LENGTH,S_LENGTH,-YS,-Y,FLOOR-.042,'footing')
 support={}
 for key,(x1,x2,y1,y2,Z,role)in rects.items():
  spacing=.187 if role=='footing'else .116
  xx=np.linspace(x1,x2,math.ceil((x2-x1)/spacing)+1)
  yy=np.linspace(y1,y2,math.ceil((y2-y1)/spacing)+1)
  pts=np.array([(x,y)for x in xx for y in yy]);zs,_=query(pts)
  ny=len(yy);idx=np.array([i*ny+j for i in range(len(xx)-1)for j in range(len(yy)-1)])
  tri=np.vstack([np.c_[idx,idx+ny,idx+1],np.c_[idx+ny,idx+ny+1,idx+1]])
  embed=.148 if role=='footing'else .013
  assert min(Z-zs)>.021,(key,Z,float(max(zs)))
  v=np.c_[pts,zs-FLOOR-embed];cent=v[tri].mean(axis=1);error=query(cent[:,:2])[0]-cent[:,2]-FLOOR
  assert min(error)>.0003 and (max(error)<.03 or role=='footing'),(key,min(error),max(error))
  support[key]=dict(vertices=np.round(v,7).tolist(),triangles=tri.tolist(),local_xy=[x1,y1,x2,y2],top=Z-FLOOR,embed_m=[float(min(error)),float(max(error))],kind=role)
 # Masons' toe courses have scribed bottoms and an upstand just 16 mm above the terrain.
 toes={}
 for side,c,low,high,gap in [('N',Y,-X-.087,X+.087,[]),('S',-YS,-S_LENGTH-.087,S_LENGTH+.087,[(-G_WIDTH,G_WIDTH)]),
  ('E',X,-Y,Y,[(STAIRS['E']['upper'],STAIRS['E']['end'])]),('W',-X,-Y,Y,[(STAIRS['W']['upper'],STAIRS['W']['end'])]),
  ('SW',-Y,-X-.087,-S_LENGTH-.087,[]),('SE',-Y,S_LENGTH+.087,X+.087,[]),
  ('RW',-S_LENGTH,-YS,-Y,[]),('RE',S_LENGTH,-YS,-Y,[])]:
  def row(u,v):
   if side.startswith('S'):return (u,c-v)
   if side=='N':return (u,c+v)
   return (c+v*(1 if side.endswith('E')else -1),u)
  spans=[(low,high)] if not gap else [(low,gap[0][0]),(gap[0][1],high)]
  for i,(l,r)in enumerate(spans):
   d=np.linspace(l,r,math.ceil((r-l)/.17)+1)
   p=np.array([row(t,off)for t in d for off in [0,.087]])
   h,_=query(p)
   toes[side+str(i)]=np.round(np.c_[p,h-FLOOR],7).reshape(-1,2,3).tolist()
 body=sh.Polygon(world(live_body()));r=sh.Polygon(world([[-37,-24],[29,-24],[29,22],[-37,22]]))
 ids=G.space.query(r,predicate='intersects')
 mats=[mat(y)for y in ids];labels=sorted(set(mats))
 d=dict(ground_sha256=SURFACE,ground_tri=G.xyz[ids].tolist(),materials=labels,materials_idx=[labels.index(c)for c in mats],contact=support,toes=toes)
 out=HERE/'R171.window.json.gz'
 with gzip.GzipFile(filename=str(out),mode='wb',mtime=0)as fp:fp.write(json.dumps(d,separators=(',',':'),ensure_ascii=False).encode())
 write('R17原位测录.json',dict(surface_sha256=SURFACE,window_file=out.name,window_sha256=sha(out),anchor_sha256=reg['placement_sha256'],
  support_mesh_count=len(support),toe_sections=sum(len(u)for u in toes.values()),approach_tree_candidates=surface_trees(),public_regrading_m3={'cut':0,'fill':0}))
 print('Ground window',len(ids),'supports',len(support),'zip kb',out.stat().st_size//1000)
if __name__=='__main__':model()

