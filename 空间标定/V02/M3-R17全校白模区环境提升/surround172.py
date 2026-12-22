"""Distance-only, per-edge transition from the signed mass geometry to its neighbours.
No white-model acceptance, door designation or registration changes are made by this module.
Grid/relief is derived per edge on the actual compound rings. No complete building kit."""
from rim172 import *
from contact_exact172 import SKIRT,META
from shapely.geometry.polygon import orient
from scipy.spatial import cKDTree
from PIL import Image
from collections import Counter
from functools import lru_cache
TASK=DEV/'体量与公共面接合'
MODEL=PLAN/'原位远景量体.npz'
ANALYSIS=PLAN/'原位远景量体.json'
SRC=TASK/'198体量保存网格.json'
RAW=read(SRC)
SCOPEMAP=read(SCOPE2)
ARCH={q['code']:q for q in SCOPEMAP['parts']}
RGB=read(DEV/'邻栋色谱与用途/签名高模室外色谱抽样.json')['samples']
ROOMS=read(DEV/'实际建筑与母地形.json')['buildings']
ORIENTATION=read(R09/'冻结空间索引.json')
BODIES={k:shape(r['shape'])for k,r in ROOMS.items()}
NO=tuple(BODIES)
OCC=sh.STRtree(list(BODIES.values()))
CARRIAGE=[shape(q['geometry_local'])for q in ORIENTATION['roads']if q.get('osm_id')!='way/262345156']
STREETS=sh.STRtree(CARRIAGE)
HUES=list(RGB)
HUE_TREE=cKDTree([ARCH[z]['displayed_xy_m']for z in HUES])
ORTHO=ROOT/'园林/本机正射取证/正射_工作站.png'
OINFO=read(ROOT/'园林/本机正射取证/正射拼接索引.json')
BASE=np.asarray(Image.open(ORTHO).convert('RGBA'))
OXY=np.array(OINFO['bounds_local_xy_m'])
PENDING={62,83,92,120,279,285,286}
PILOTS={41,42,44,50,53,54,55,56,57,58}
# Different documented school numbers, same utility zone where supported. No name guessing in the ledger.
NUMBER={41:'345',42:'342',44:'344',50:'旧二教',53:'331',54:'327',55:'330',56:'326',57:'325',58:'323',
      82:'324',87:'332',100:'329',131:'213',132:'217',133:'351',134:'356',293:'364'}
# Scope of decisions: inferred distant reading based on side spans and roof traces, no attached room model.
SLOPE={39:('gable',.8),41:('gable',1.53),42:('gable',1.67),44:('gable',1.49),45:('hip',1.84),46:('hip',1.18),50:('gable',1.39),
    80:('hip',1.66),82:('gable',1.54),84:('hip',1.0),86:('hip',1.28),87:('hip',1.69),88:('hip',1.12),
    89:('hip',1.35),90:('gable',1.4),93:('gable',1.37),95:('hip',.77),97:('hip',1.65),99:('hip',.92),100:('gable',1.38),
    104:('hip',1.64),107:('gable',1.4),109:('hip',1.34),110:('hip',1.12),111:('hip',1.54),112:('hip',1.57),
    115:('hip',1.53),116:('gable',1.29),118:('hip',1.28),119:('gable',1.21),132:('gable',1.16),150:('hip',1.28),
    196:('gable',1.47),198:('gable',1.31),227:('hip',1.28),233:('hip',1.15),241:('hip',1.5),246:('gable',1.12),
    250:('hip',1.34),256:('gable',1.14)}
# by site. Uncertain small houses at Magang keep the same roof / building assignments as their evidence files.
SEASONS={'aged_red':['9e6454','ad6956','ac6a51','93594a','b67b65','a55d47'],
          'light_clay':['c19280','ce9b85','b07b68','c19179','b6816f'],
          'sand':['d7c5ab','c7b49b','cfb7a0','d0bbad','d8c9b5'],
          'ivory':['e1d8c9','d8d5cd','d2c9bc','dfd8cb','c7c4bc'],
          'cool':['b9beb9','aeb4ae','c5c6bb','d2cfc6','bdb8aa']}
USAGE={'校园楼宇':{5,14,48,61,69,81,103,123,128,174,200,201,221,224,245,275,281,293},'有院落的学生公寓':{133,134},
       '教工住宅尺度':{53,54,55,56,57,58,82,87,100,112},'中轴低层建筑群':{39,41,42,44,45,46,50,80,86,88,89,104,109,110,115,116,124,125},
       '坡地组团':{31,73,85,99,101,107,108,117,119,121,131,132}}
def unit(v):return v/max(1e-12,np.linalg.norm(v))
def rgb(s):return np.array(list(bytes.fromhex(s.lstrip('#'))),'d')
def hx(v):return bytes(np.rint(np.clip(v,0,255)).astype('u1')).hex()
def blend(a,b,t):return hx(rgb(a)*(1-t)+rgb(b)*t)
def choose(seq,m):return seq[m%len(seq)]
def swatch(k,g,top,kind):
    x,y=g.centroid.coords[0]
    seed=int(k)*607+int(x*3.1+y*2.7)
    near=HUE_TREE.query([x,y],k=4)
    anchors=[HUES[j]for j in near[1]]
    dist=1./(near[0]+16.)**1.84
    central=hx(np.average([rgb(RGB[j]['wall'][0]['srgb'])for j in anchors],axis=0,weights=dist))
    # Sample only roof-interior pixels with nonzero coverage. Vegetation-coloured pixels are rejected.
    p=sh.get_coordinates(g)
    x0,y0,x1,y1=g.bounds
    X=np.arange(math.floor(x0),math.ceil(x1))+.5
    Y=np.arange(math.floor(y0),math.ceil(y1))+.5
    mx,my=np.meshgrid(X,Y);ij=sh.contains_xy(g.buffer(-1.15),mx,my)
    u=(mx[ij]-OXY[0]).astype(int);v=(OXY[3]-my[ij]).astype(int)
    keep=(u>=0)&(v>=0)&(u<BASE.shape[1])&(v<BASE.shape[0])
    a=BASE[v[keep],u[keep]].astype('d')
    useful=a[(a[:,3]>224)&(a[:,0]>53)&(a[:,1]<a[:,0]*1.16+4)&(a[:,1]<a[:,2]*1.31+4)]
    frac=len(useful)/max(len(u),1)
    i=int(k)
    if i in PENDING:m='sand'
    elif kind=='中轴低层建筑群' or i in [82,87,100,112,123]:m='aged_red'
    elif i in [5,14,48,61,69,81,93,111,131,132,200,201,224]:m='light_clay'
    elif i in [293,133,134]:m='ivory'
    elif kind=='坡地组团':m=choose(['light_clay','ivory','sand','ivory'],seed//2)
    elif x< -480 and y>-170:m=choose(['ivory','sand','sand','light_clay'],int(.08*y)+seed%2)
    elif x< -295:m=choose(['light_clay','sand','ivory','sand','cool'],seed)
    else:m=choose(['ivory','sand','light_clay','cool'],seed)
    wall=blend(choose(SEASONS[m],seed//3),central,.075 if m=='aged_red'else .16)
    roof=choose(['9d9c92','b2ada2','a5a294','9f9e94','aca99f','b7b4a6'],seed//7)
    if top!='terrace':
        roof=choose(['5f776d','53685d','60776f','5e6860','5b6d6b','72736a'],seed//7)
        if i in [93,95,132,39,45,111,198,233,241]:roof=choose(['756d65','68685f','6b6c63','777368'],seed)
    if frac>.40 and len(useful)>=15:
        mid=np.percentile(useful[:,:3],55,axis=0)
        roof=blend(roof,hx(mid*.84+42.),.41)
    if i in PENDING:roof=blend(roof,'a19582',.29)
    if i in [41,42,44,50]:roof='95745d'if i==50 else '62675e'
    return dict(anchors=anchors,neighbours_m=np.round(near[0],3),source_pixels=len(useful),ratio=round(frac,4),
        wall=wall,roof=roof,tone=m,band=blend(wall,'f7eedd',.61),pale=blend(wall,'d6c9b6',.46),
        shade=blend(wall,'392e26',.36),gutter=blend(roof,'504e43',.37))
def rect(g):
    c=orient(g.minimum_rotated_rectangle,1.)
    p=np.array(c.exterior.coords[:-1]);d=np.roll(p,-1,axis=0)-p
    a=np.linalg.norm(d,axis=1)
    u=unit(d[np.argmax(a)])
    if u[0]<-.05 or abs(u[0])<.05 and u[1]<0:u=-u
    v=np.array([-u[1],u[0]])
    return p.mean(0),np.array([u,v]),a.max(),a.min(),g.area/c.area
def parts(g):
    if g.geom_type=='Polygon':yield orient(g,1)
    elif hasattr(g,'geoms'):
        for o in g.geoms:yield from parts(o)
class Builder:
    def __init__(self,key):
        self.faces=[];self.v=[];self.slots={};self.li=[];self.records=[];self.key=key
    def face(self,row,m):
        assert 3<=len(row)<=4
        self.faces.append([*row,*([-1]*(4-len(row)))])
        self.li.append(self.slots.setdefault(m,len(self.slots)))
    def prism(self,pts,lo,hi,m):
        if not np.isscalar(lo):lo=list(lo)
        if not np.isscalar(hi):hi=list(hi)
        i=len(self.v);n=len(pts)
        for vals in [lo,hi]:
            scalar=np.isscalar(vals)
            for a,xy in enumerate(pts):self.v.append((xy[0],xy[1],vals if scalar else vals[a]))
        self.face(list(range(i+n-1,i-1,-1)),m);self.face(list(range(i+n,i+2*n)),m)
        for k in range(n):
            b=(k+1)%n
            self.face([i+k,i+b,i+b+n,i+k+n],m)
    def start(self,label):
        if self.records:self.records[-1]['last_face']=len(self.faces)
        self.records.append(dict(label=label,first_face=len(self.faces)))
    def bar(self,a,b,lower,upper,off1,off2,m):
        v=unit(b-a);d=np.array([v[1],-v[0]])
        self.prism([a+d*off2,b+d*off2,b+d*off1,a+d*off1],lower,upper,m)
    def tube(self,a,b,r,mat,ns=6):
        a=np.asarray(a);b=np.asarray(b);d=unit(b-a)
        v=unit(np.cross(d,np.array([0.,0.,1.]) if abs(d[2])<.87 else np.array([.35,.7,0.])))
        w=np.cross(d,v);i=len(self.v)
        for p in [a,b]:
            for j in range(ns):
                t=j*2*math.pi/ns
                self.v.append(p+r*(math.cos(t)*v+math.sin(t)*w))
        for j in range(ns):self.face([i+j,i+(j+1)%ns,i+ns+(j+1)%ns,i+j+ns],mat)
        if ns==4:
            self.face([i+3,i+2,i+1,i],mat);self.face([i+4,i+5,i+6,i+7],mat)
    def finish(self,data):
        if self.records:self.records[-1]['last_face']=len(self.faces)
        for suffix,x,dtype in [('v',self.v,'f'),('f',self.faces,'i'),('m',self.li,'H')]:data[self.key+suffix]=np.asarray(x,dtype=dtype)
def edge_context(k,a,b,yaw):
    delta=b-a;L=np.linalg.norm(delta);u=delta/L;out=np.array([u[1],-u[0]])
    samples=np.array([a+delta*t+out*.25 for t in [.21,.5,.79]])
    test=sh.linestrings(np.stack([samples,samples+out*13.],axis=1))
    s,t=OCC.query(test,predicate='intersects')
    gaps=np.full(3,13.)
    for i,j in zip(s,t):
        if NO[j]!=k:gaps[i]=min(gaps[i],BODIES[NO[j]].distance(Point(samples[i])))
    rid=STREETS.nearest(Point(samples[1]))
    dist=CARRIAGE[rid].distance(Point(samples[1]))
    return u,out,L,float(np.min(gaps)),float(dist)
def pitched(b,c,axis,U,V,drop,high,typ,mats,seed):
    b.start('推定分坡体与封檐')
    # Custom eave corners derived from this footprint's original long/short axes.
    h=high-drop-.08;w=U*.5+.34;d=V*.5+.33
    def xy(x,y):return c+np.asarray([x,y])@axis
    def v(x,y,s):return [*xy(x,y),s]
    ridge=w-(min(.86*d,w*.72)if typ=='hip'else 0.)
    edge=[(-w,-d),(w,-d),(w,d),(-w,d)]
    b.prism([xy(*p)for p in edge],h-.074,h+.003,'band')
    f=[v(*p,h)for p in edge]+[v(ridge,0,high-.08),v(-ridge,0,high-.08)]
    j=len(b.v);b.v.extend(f)
    b.face([j+3,j+2,j+1,j],'gutter')
    b.face([j,j+1,j+4,j+5],'roof');b.face([j+2,j+3,j+5,j+4],'roof')
    b.face([j+1,j+2,j+4],'roof'if typ=='hip'else 'wall')
    b.face([j+3,j,j+5],'roof'if typ=='hip'else 'wall')
    b.tube(f[4],f[5],.081,'gutter',8)
    if typ=='hip':
        for p,q in [(0,5),(1,4),(2,4),(3,5)]:b.tube(f[p],f[q],.064,'gutter')
    for a,bb in zip(edge,edge[1:]+edge[:1]):
        b.bar(xy(*a),xy(*bb),h-.152,h+.012,-.065,.025,'gutter')
    for sg in (-1.,1.):
        for x in np.linspace(-w+.17,w-.17,int(2*w/.46)+1):
            to=min(1.,(w-abs(x))/(w-ridge))if ridge<w else 1.
            if to<.06:continue
            b.tube(v(x,sg*d,h+.002),v(x,sg*d*(1.-to),h+drop*to+.002),.019,'gutter',4)
    return h
def terrace(b,g,c,axis,U,V,high,seed):
    b.start('原顶面女儿墙及压顶')
    top=high
    lines=0
    for ring in [g.exterior,*g.interiors]:
        pts=np.array(ring.coords)
        for a,p in zip(pts,pts[1:]):
            if np.linalg.norm(p-a)<.14:continue
            b.bar(a,p,top-.036,top+.354,-.145,.004,'pale')
            b.bar(a,p,top+.348,top+.404,-.169,.025,'band');lines+=1
    if not lines:return
    b.start('平顶内侧雨水与检修体')
    if g.area<125 or V<6.8:return
    sg=1 if seed%2 else -1
    origin=np.array(g.representative_point().coords[0])
    for q in [c+axis[0]*U*sg*.235+axis[1]*V*.07,c,origin]:
        w=min(2.07,.12*U);h=min(1.505,.16*V)
        zone=np.array([[-w,-h],[w,-h],[w,h],[-w,h]])@axis+q
        if not g.buffer(-1.35).covers(Polygon(zone)):continue
        sup=.72+.24*(seed%4)
        b.prism(zone,top-.014,top+sup,'pale')
        b.prism(q+(zone-q)*1.052,top+sup,top+sup+.10,'band')
        b.prism(q+(zone-q)*1.032,top+sup+.10,top+sup+.124,'roof')
        for j in range(3):
            aa=q+axis[1]*h+axis[0]*(w-.35);cc=q+axis[1]*h-axis[0]*(w-.35)
            b.bar(aa,cc,top+sup-.22-j*.086,top+sup-.173-j*.086,0.,.043,'gutter')
        break
    if g.area>420:
        # Rainwater lines run *inside* the parapet, not over a courtyard.
        for x in np.linspace(-U*.37,U*.37,math.ceil(U/12)):
            ls=LineString([c+axis[0]*x-axis[1]*V,c+axis[0]*x+axis[1]*V]).intersection(g.buffer(-.26))
            for l in sh.get_parts(ls):
                if l.geom_type!='LineString'or l.length<2.5:continue
                a,p=map(np.asarray,(l.coords[0],l.coords[-1]));b.bar(a,p,top+.001,top+.017,-.036,.036,'gutter')
def model(row,store):
    k=row['part_id'][-6:];i=int(k);g=BODIES[k]
    props=row['source_properties']
    c,axis,U,V,rectitude=rect(g)
    typ,drop=SLOPE.get(i,('terrace',0.))
    if rectitude<.985 or g.geom_type!='Polygon'or len(g.interiors)or i in PENDING:typ,drop='terrace',0.
    xy=ARCH[k]['displayed_xy_m']
    prep=next((d for d,ids in USAGE.items()if i in ids),'西片生活组团'if xy[0]<-285. else '其他院落尺度')
    seed=(int(xy[0]*1.14+xy[1]*.85)+i*743)%109997
    a=swatch(k,g,typ,prep)
    v=np.asarray(row['vertices_world'],'d');tri=np.asarray(row['triangles'],'i')
    high=v[:,2].max();low=v[:,2].min()
    h=high-drop-.08 if drop else high
    is_top=np.abs(v[:,2]-high)<.003
    if drop:v[is_top,2]=h-.016
    ground=v[~is_top,2]
    z0=min(float(ground.max())+.08,np.median(ground)+.46)
    nominal=props['nominal_relative_display_height_m'];res=prep in ['西片生活组团','教工住宅尺度','有院落的学生公寓']
    hinted={133:9,134:9,53:4,54:4,55:4,56:4,57:3,58:4,50:1,42:2,44:2,41:2}.get(i)
    levels=(hinted if hinted and i not in PILOTS else max(1,int(round((h-z0)/(3.06 if res else 3.51)))))
    levels=max(1,min(levels,int(max(1,(h-z0)/2.51))))
    dz=(h-z0)/levels;stats=[];b=Builder(k);b.start('签名量体底网')
    b.v.extend(v)
    for f in tri:b.face(list(f),'roof'if all(is_top[f]) and typ=='terrace'else 'wall')
    side=0;windows=0;shared=0
    for g1 in parts(g.simplify(.02,preserve_topology=True)):
        if i in PENDING or i in PILOTS:continue
        if drop:pitched(b,c,axis,U,V,drop,high,typ,a,seed)
        else:terrace(b,g1,c,axis,U,V,high,seed)
        for ring in [g1.exterior,*g1.interiors]:
            pp=np.array(ring.coords)
            for p,q in zip(pp,pp[1:]):
                if np.linalg.norm(q-p)<1.31:continue
                u,n,L,gap,road=edge_context(k,p,q,axis[0])
                edge=len(stats);side+=1
                expose=(road<12.5 or abs(n[1])>.77)and gap>3.
                alpha=abs(float(np.dot(u,axis[0])))
                width=(3.7 if res else 3.38)+(.31 if alpha<.37 else -.04)+((seed>>3)%5)*.064
                if dz<2.5 or (L<3.8 and not expose):expose=False
                bays=max(0,int(round((L-.49)/width)))if gap>1.80 and L>2.80 and dz>1.85 else 0
                if alpha<.36 and res:bays=min(bays,max(0,math.floor((L-2.4)/3.6)))
                if alpha<.3 and res and (edge+seed)%7<2:bays=0
                if gap<.54:shared+=1;continue
                b.start('边段%02d · 侧%02d'%(edge,side))
                b.bar(p,q,h-.273,h-.122,-.08,.108,'band')
                pl=max(z0+.12,ground.max()+.052)
                if h-pl>2.1 and pl-ground.min()<1.38:b.bar(p,q,pl-.121,pl+.012,-.057,.062,'pale')
                if L>6.2 and levels>=2:
                    for run in range(1,levels):
                        if run not in [1,levels-1]and not (res and expose):continue
                        hh=z0+dz*run
                        b.bar(p,q,hh-.091,hh+.006,-.04,.044,'pale')
                if bays and dz>1.97:
                    span=(L-min(.9,L*.16))/bays
                    shaft=int(np.clip(round((seed%21)*bays/21),0,bays-1))if res and L>19 and n[1]>.36 else -1
                    for l in range(levels):
                        z1=z0+l*dz
                        for j in range(bays):
                            axis_p=p+u*(L*.5+(j-(bays-1)*.5)*span)
                            near=Point(axis_p+n*.39)
                            guard=OCC.query(near,predicate='dwithin',distance=.43)
                            if any(NO[x]!=k for x in guard):continue
                            dim=span*(.26 if j==shaft else (.62 if expose else .49))
                            dim=min(dim,3.06 if not res else 2.28)
                            ll=axis_p-u*dim*.5;rr=axis_p+u*dim*.5
                            lo=z1+min(.85,dz*.275);hi=z1+min(dz-.4,dz*.78)
                            if l==0 and ground.max()>=lo-.06:lo=max(lo,ground.max()+.11)
                            if hi-lo<.67:continue
                            if j==shaft:lo-=.14 if l else 0.;hi+=.12
                            b.bar(ll,rr,lo,hi,-.026,.031,'shadow')
                            b.bar(ll+u*.071,rr-u*.071,lo+.062,hi-.055,.026,.047,'mirror'+str((j*3+l*19+edge+seed)%4))
                            b.bar(ll-u*.079,rr+u*.079,lo-.075,lo+.012,-.02,.125,'band')
                            if dim>1.46:b.bar(axis_p-u*.023,axis_p+u*.023,lo+.01,hi-.012,.045,.083,'sash')
                            if expose:b.bar(ll-u*.06,rr+u*.06,hi-.004,hi+.069,-.017,.203 if n[1]<.14 else .125,'band')
                            windows+=1
                    if L>11 and gap>2.5 and abs(float(n[1]))>.45:
                        x=p+u*.31+n*.057
                        # terminate the down pipe at the wall socket rather than below grade
                        if h>pl+.37:b.tube([*x,pl],[*x,h-.23],.058,'pipe',6)
                stats.append(dict(edge=[p,q],metres=round(L,4),to_road_m=round(road,3),free_front_m=round(gap,3),bays=bays,outer=bool(expose)))
    if i in PILOTS:typ='保留原量体待单栋接替';v[is_top,2]=high
    if i in PENDING:typ='身份待核保留原分件'
    if i==117:
        b.start('接地填隙显示体');req=read(META)
        assert digest(SKIRT)==req['contact']['sha']
        with np.load(SKIRT)as ks:
            off=len(b.v);b.v.extend(ks['v'])
            for f in ks['f']:b.face([int(u+off)for u in f],'foundation')
    b.finish(store)
    return dict(code=k,part_id=row['part_id'],entity_id=props['entity_id'],geometry_revision=props['geometry_revision'],
                body_source_fingerprint=row['geometry_fingerprint'],source_properties=props,label=NUMBER.get(i,''),
                area_m2=g.area,centre=c,form=typ,seed=seed,level_rhythm=levels if i not in PENDING|PILOTS else None,
                role='inferred_context_only',status=ARCH[k]['relation'],use=prep,source='已签量体原位取边，色相参考邻楼，开间及屋面细部仅作推定远景，不作白模。',style=a,
                face_starts=b.records,slots=list(b.slots),body_vertices=len(v),body_faces=len(tri),side_counts=stats,blocked=shared,
                tops=dict(original_peak=high,shaped_eave=h if i not in PENDING|PILOTS else high),hints=windows,triangles_or_quads=len(b.faces))
def main():
    assert RAW['source_sha256']==digest(SURF)
    records={};cache={}
    for row in RAW['objects']:
        record=model(row,cache)
        records[record['code']]=record
    assert len(records)==198
    np.savez_compressed(MODEL,**cache)
    sign=digest(MODEL)
    write(ANALYSIS,dict(records=records,signature=sign,ground_sha=RAW['source_sha256'],source=digest(SRC),context='仅远景，无室内/门位推断，不改变登记状态。'))
    print('mass',len(records),'caps',Counter(r['form'] for r in records.values()),'Mb',MODEL.stat().st_size/1e6)
    print('hints',sum(q['hints']for q in records.values()),sum(q['triangles_or_quads']for q in records.values()))
if __name__=='__main__':main()
