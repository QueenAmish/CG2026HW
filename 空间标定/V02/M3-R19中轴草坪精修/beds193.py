from courts193 import *
from scipy.spatial import cKDTree
d0=D.parent/'M3-R17全校白模区环境提升/园林/布局草案'
f=np.load(d0/'layout_fields.npz');can=f['chm_height_m'];origin=f['upper_left_xy_m']
from scipy.ndimage import maximum_filter
ch=maximum_filter(can,size=7)
def sample(p):
 x,y=np.floor((p-origin)/[.85,-.85]).astype(int).T
 return ch[y,x]
rng=np.random.default_rng(193035)
U=rng.uniform
model=read(D.parent/'M2-全校园体量/校内空间数据.json')
parts=unary_union([sh.geometry.shape(x['shape'])for x in ids.values()])
arteries=unary_union([sh.geometry.shape(x['geometry_local'])for x in model['roads']if x['geometry_local']['type']=='LineString']).buffer(.84)
paths=unary_union([LineString(np.array(r['pts'])[:,:2])for r in read(TMP/'R192/routes192.json')]).buffer(1.01)
aprons=unary_union([sh.from_wkt(r['coverage'])for r in rec('场地分区.json')])
obstacles=unary_union([parts,arteries,paths,aprons,box(161,-40,181,-26),box(141,-108,151,-98),box(-38,-224,-13,-181),box(144,57,174,72),box(245,78,279,101),box(-50,-25,-38,-10)])
survey=unary_union([box(*g)for g in regions])
def allowed(a,d):
 blocked=obstacles.buffer(d);sh.prepare(blocked)
 return ~sh.contains_xy(blocked,*a.T)&sh.contains_xy(survey.buffer(-.36),*a.T)
# Design constraints by precinct. Primitive count and final choice follow the existing canopy, not a fixed spacing.
palette=[
 ('01',(-96,44,-35,119),9,5,1.02),('02',(-32,26,35,121),8,6,1.01),
 ('03',(-21,112,60,155),15,5,1.13),('03',(92,95,166,140),9,6,1.05),
 ('04',(135,38,286,184),35,6,1.23),('05',(81,-25,220,43),31,6,1.14),
 ('06',(-118,-52,-10,27),31,5,1.10),('07',(-173,-92,-68,-33),26,5,1.11),
 ('07',(-94,-119,14,-39),23,6,1.05),('08',(-104,-230,-17,-154),21,5,1.13),
 ('09',(-2,-173,51,-109),9,6,1.05),('10',(63,-176,164,-116),18,6,1.05),
 ('10',(85,-216,159,-173),9,6,1.10),('11',(133,-124,221,-65),21,6,1.03),
 ('11',(68,-117,133,-74),7,7,.99),('12',(78,-76,205,-7),44,6,1.18),
 ('13',(-5,-114,25,-25),5,8,.95),('14',(35,57,105,121),4,9,1.04)]
fields=read(TMP/'field.json')
def plan():
 p0=pts()[:,:2];trees=[];landscape=[];groves=[]
 old=cKDTree(p0)
 # Occupied bole, principal approach and observed open lawn checks.
 named=[('11',142.63,-106.84,1.17,'fork'),('11',143.,-99.74,.94,'split'),('12',160.19,-29.43,1.12,'fork'),('12',183.78,-23.91,1.04,'split'),('06',-103.52,-39.59,.85,'split'),('07',-84.8,-48.62,1.,'fork'),('08',-28.,-179.9,.89,'split'),('03',26.67,113.,.79,'split')]
 for zone,x,y,scale,form in named:groves.append([zone,x,y,scale,form])
 for i,(zone,(a,b,c,d),count,low,factor)in enumerate(palette):
    p=rng.uniform([a,b],[c,d],size=(int(count*38),2))
    r=sample(p);md=old.query(p)[0]
    chosen=allowed(p,2.75)&(r>=low)&(md>4.32)
    score=np.minimum(md,7.4)*.64+np.minimum(19,r)*.67+U(-2.8,2.9,len(p))
    accept=[]
    for ix in np.argsort(-score):
        if not chosen[ix]:continue
        x,y=p[ix]
        if 1.<x<86 and -116<y<111 and abs(x-53-.16*y)<22:continue
        if -83<x<-6 and -115<y<-30 and r[ix]<8:continue
        if any((x-t[1])**2+(y-t[2])**2<24.5 for t in trees+groves):continue
        tall=float(r[ix]);form=int(rng.choice([2,7,9,10,8,3,4])if tall>10 else rng.choice([11,17,19,21,20,28]))
        scale=min(1.54,max(.63,tall/12.6))*factor*U(.86,1.14)
        trees.append([zone,x,y,form,scale,U(.80,1.16),U(0.,6.28),int(rng.integers(4)),tall])
        accept.append(ix)
        if len(accept)>=count:break
 anchors=cKDTree(np.vstack([p0,np.array([q[1:3]for q in trees+groves])]))
 # Nest low communities at real shaded margins and near existing crowns.
 shrubzones=[
 ('01',(-93,74,-42,93),16),('02',(-32,58,34,103),15),('03',(-17,115,54,139),22),
 ('03',(97,94,160,111),11),('04',(138,42,174,143),28),('04',(252,48,283,171),25),
 ('05',(84,-17,207,38),31),('06',(-119,-38,-22,9),37),('07',(-160,-86,-78,-32),31),
 ('07',(-90,-121,-25,-79),17),('08',(-99,-221,-17,-160),29),('09',(-2,-166,57,-116),15),
 ('10',(65,-167,166,-122),29),('10',(88,-210,161,-175),16),('11',(91,-116,224,-65),33),
 ('12',(95,-68,202,-20),41),('13',(3,-102,80,-24),16),('14',(32,58,104,112),9)]
 for zone,(a,b,c,d),n in shrubzones:
    p=rng.uniform([a,b],[c,d],size=(n*25,2))
    h=sample(p);clear=allowed(p,.72);distance=anchors.query(p)[0]
    seen=[]
    for ix in np.argsort(abs(distance-2.1)+U(0,2.,len(p))):
        x,y=p[ix]
        if not clear[ix] or distance[ix]>5. or h[ix]<3:continue
        if (-72<x<1 and -117<y<-41 and h[ix]<7) or (abs(x-53-.16*y)<15 and -115<y<109):continue
        if any((x-a0)**2+(y-b0)**2<8 for a0,b0 in seen):continue
        seen.append([x,y]);gro=U(0.,math.pi*2)
        size=U(1.6,3.66);plants=[int(rng.choice(t))for t in ([41,42,32],[44,47,48,46],[45,46,49,50])]
        for k in range(int(18*size)):
            u=U(-1,1);v=rng.normal(0.,.37)
            dx=u*size;dy=v*size*.84+.36*math.cos(4*u)
            X=x+dx*math.cos(gro)-dy*math.sin(gro);Y=y+dx*math.sin(gro)+dy*math.cos(gro)
            d2=u*u+v*v+U(-.1,.14)
            j=plants[0]if d2<.20 else plants[1]if d2<.72 else plants[2]
            scale=U(.60,1.14)if j in (41,42,32)else U(.47,1.04)
            landscape.append([zone,X,Y,j,scale,U(.85,1.21),U(0,6.28),int(rng.integers(3)),d2])
        if len(seen)>=n:break
 a=np.array([x[1:3]for x in landscape]);good=allowed(a,.4)&(anchors.query(a)[0]>.35)
 data=[p for i,p in enumerate(landscape)if good[i]]
 dump(cache/'candidates.json',dict(trees=trees,groves=groves,low=data))
 print(len(trees),len(groves),len(data),collections.Counter(r[0]for r in trees))
if __name__=='__main__':plan()
