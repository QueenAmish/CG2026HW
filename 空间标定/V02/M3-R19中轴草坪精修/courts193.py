from plan193 import *
import gzip,math,random
def oriented(p,axis,lo,hi,left,right,bevel=.0):
 a=np.asarray(axis,float);a=a/np.linalg.norm(a);v=np.array([-a[1],a[0]])
 g=box(lo,left,hi,right)
 if bevel:g=g.buffer(-bevel).buffer(bevel,quad_segs=4)
 return sh.transform(g,lambda x:x@np.stack((a,v))+p)
def strip(pts,w):return LineString(pts).buffer(w*.5,cap_style='flat',join_style='round')
sites=[]
def reg(tag,code,title,g,axis,stone,sz=(.64,.40),status='inferred',src=''):
 if g.area>.1:sites.append((tag,code,title,g,np.array(axis,float)/np.linalg.norm(axis),stone,sz,status,src))
def design():
 # Each line ends against the actual street triangles. No blanket expansion of a model's own original ground.
 yfe=(-93.44,-63.8);yf=(.9808,-.195)
 yf0=oriented(yfe,yf,-.16,13.,-12.55,12.55,.82)
 link=oriented(yfe,yf,11,18.68,-4.25,4.25,.32)
 reg('07',136,'永芳堂东门 · 五券前坪与校道咽口',yf0.union(link),yf,'granite',(.82,.52),'photo_estimated','YF-TOUR0 / YF-FIELD21')
 reg('07',136,'永芳堂南门 · 横道衔接',strip([(-131.16,-69.12),(-132.7,-77.4),(-135.8,-84.7)],3.72),yf,'heritage',(.55,.36),'photo_estimated','YF-PLAN18')
 reg('06',98,'505 北门 · 砖步道至林间横路',strip([(-92.43,-20.37),(-91.35,-14.6),(-87.16,11.86)],2.26),(.986,-.164),'brick',(.44,.262),'inferred','LW-FRONT / north-court route')
 reg('06',67,'507 南门 · 压条与接坡',oriented((-44.32,-22.19),(.985,-.173),-2.6,2.6,-2.6,2.7,.1),(.985,-.173),'heritage',(.54,.36),'inferred','507-S26')
 reg('08',135,'梁銶琚堂北廊 · 入口石路',strip([(-70.97,-181.86),(-72.42,-181.56),(-78.45,-176.4),(-80.0,-166.65),(-78.1,-150.9)],2.65),(.982,-.18),'granite',(.65,.42),'inferred','487 north route, end at 301016480')
 reg('08',135,'礼堂东阶至北侧 · 台外连接',strip([(-27.4,-206.92),(-24.3,-207.51),(-21.59,-192.24),(-23.75,-179.63),(-34.0,-167.5),(-36.1,-159.)],2.65),(.983,-.18),'granite',(.67,.43),'inferred','487 eastern stair, no new internal layout')
 reg('08',135,'梁銶琚堂南侧落脚',oriented((-64.27,-219.9),(.98,-.187),-3.22,3.22,-2.9,.54,.28),(.98,-.187),'granite',(.6,.42))
 reg('05',4,'马丁堂 · 南阶脚与引道',oriented((114.63,16.55),(.980,-.199),-2.77,2.77,-6.10,.392,.12),(.980,-.199),'heritage',(.548,.324),'photo_estimated','MT-S1 / 两侧砖扶墙')
 reg('05',4,'马丁堂 · 北门至横路',strip([(117.93,36.),(120.2,44.3)],2.62),(.98,-.199),'heritage',(.49,.33),'inferred','MT-N1')
 reg('03',7,'550 南门 · 阶下石铺',oriented((16.2,120),(.983,-.181),-2.74,2.74,-4.02,2.05,.15),(.983,-.181),'heritage',(.572,.367),'photo_estimated','550-front')
 reg('03',43,'数学楼 · 南向踏步肩',oriented((126.08,101.4),(.986,-.165),-3.7,3.7,-1.97,1.52,.17),(.986,-.165),'granite',(.64,.41),'inferred','336 测线路径')
 reg('10',96,'校工会 · 入口铺面',oriented((78.24,-126.05),(.988,-.154),-1.78,1.78,-1.8,3.85,.16),(.988,-.154),'brick',(.407,.258),'inferred','UN280-GROUND')
 reg('10',80,'南侧体量至康乐路',strip([(137.,-145.15),(135.,-133.66)],1.48),(.98,-.2),'brick',(.355,.236))
 reg('10',124,'124 北侧短引路',strip([(111.,-198.),(111.35,-173.),(111.,-171.)],1.57),(.99,.058),'brick',(.374,.244))
 reg('11',91,'黑石屋西门 · 榕下石铺',oriented((145.8,-103.04),(.986,-.16),-4.65,.96,-2.24,2.42,.42).union(strip([(141.83,-102.396),(129.4,-100.57)],2.34)),(.987,-.159),'ash',(.493,.332),'photo_estimated','BS-COMMONS-W')
 reg('11',91,'黑石屋北阶 · 前坪连接',strip([(155.3,-90.35),(156.18,-85.31)],2.4),(.982,-.16),'ash',(.486,.32),'inferred','BS-WGB-N')
 reg('11',115,'115 北侧小径',strip([(90.21,-80.),(91.49,-72.1)],1.38),(.988,-.15),'brick',(.355,.22))
 reg('11',89,'089 侧面步道',strip([(202.58,-86.),(196.83,-85.41)],1.46),(.988,-.18),'brick',(.387,.23))
 # Current forecourt and side pavement only. Do not cover the raised monument slab.
 reg('12',139,'陈寅恪故居 · 西侧红砖路',strip([(142.73,-29.04),(165.1,-33.51)],1.57),(.979,-.202),'brick',(.322,.21),'documented','总务部 2022 /node/438，材料有据，规格推定')
 reg('12',139,'铜像广场至西园路 · 方砖',strip([(143.5,-24.35),(165.3,-28.68),(166.35,-29.1)],1.29),(.98,-.199),'perforated',(.328,.328),'documented','总务部公告，孔型与尺寸推定')
 reg('12',139,'故居北门 · 阶前与岔路',strip([(165.2,-33.52),(173.86,-35.3),(187.74,-38.15),(191.5,-39.0)],1.53).union(oriented((173.65,-35.25),(.979,-.205),-2.55,2.64,-2.45,1.08,.315)),(.979,-.205),'heritage',(.54,.354),'photo_estimated','CY-03')
 reg('12',139,'铜像与北门间 · 弧形短接',strip([(169.7,-29.63),(172.7,-31.5),(173.8,-34.98)],1.34),(.979,-.205),'perforated',(.335,.335),'photo_estimated','CY-03')
def triangles(g):
    for p in sh.get_parts(g):
        if p.area>2.e-6 and p.geom_type=='Polygon':
            if p.interiors or not p.is_valid:yield from sh.get_parts(sh.constrained_delaunay_triangles(sh.make_valid(p)))
            else:yield p
def fit():
 design()
 report=[];new=[];rng=random.Random(19303)
 for tag,num,name,g,axis,finish,pitch,state,evidence in sites:
    if num in (80,89,115,124):continue  # No documented door in a background volume.
    rot=np.stack([axis,[-axis[1],axis[0]]]);origin=np.array(g.centroid.coords[0]);p=origin
    inside=lambda a:(a-p)@rot.T
    world=lambda q:sh.transform(q,lambda a:a@rot+p)
    src=region(g.bounds,groups=['soil'],idsfilter=groundids)
    if not src:continue
    t,m,j,f=src
    # Prevent any newly designed paths from covering earlier venue pavers.
    selector=np.array([not ((q==22 and k in [4,5,15])or(q==26 and k in [9,10,12,13,14])or(q==29 and k in [6,15,17,18]))for q,k in zip(j,m)])
    t=t[selector]
    if not len(t):continue
    base=sh.polygons(t[:,:,:2].astype(float));idx=sh.STRtree(base);cells=[]
    if new:g=g.difference(unary_union(new).buffer(.003))
    # Internal slabs are excluded by the approach design. Ground clipping is in original EPSG-local space.
    if num!=139:
        for other,r in ids.items():
            poly=sh.geometry.shape(r['shape'])
            if other!=num and poly.intersects(g):g=g.difference(poly.buffer(.13))
    footprint=sh.set_precision(sh.union_all(base[idx.query(g,predicate='intersects')]),.0001)
    a=sh.make_valid(g.intersection(footprint)).buffer(0)
    if a.area<.04:continue
    work=sh.transform(a,inside)
    inner=work.buffer(-(.109 if finish!='perforated'else .054),join_style='mitre')
    rim=work.difference(inner.buffer(.004))
    def lay(area,style,z,height):
        if area.is_empty:return
        ge=world(area)
        for k in idx.query(ge,predicate='intersects'):
            tri=t[k].astype(float);n=np.cross(tri[1]-tri[0],tri[2]-tri[0])
            if abs(n[2])<1.e-7:continue
            for r in triangles(ge.intersection(base[k])):
                xy=np.array(r.exterior.coords,dtype=float)[:-1,:]
                if not r.exterior.is_ccw:xy=xy[::-1]
                heights=tri[0,2]-(xy-tri[0,:2])@n[:2]/n[2]+z
                cells.append([style,height,np.c_[xy,heights].round(6).tolist()])
    for part in sh.get_parts(sh.constrained_delaunay_triangles(work.simplify(.00018))):
        lay(part,'bed',.0032,.052)
    u,v,w,h=work.bounds;dx,dy=pitch
    for row,y in enumerate(np.arange(v-.015,h,dy)):
        shift=dx*.5 if row%2 and finish in ('brick','heritage','ash') else 0
        for x in np.arange(u-shift,w,dx):
            sq=box(x+.00225,y+.00225,x+dx-.00225,y+dy-.00225)
            if not sq.intersects(work):continue
            lay(sq.intersection(inner),finish+str(rng.choice([0,1,1,1,2])),rng.uniform(.0116,.0125),.029)
            lay(sq.intersection(rim),'border',.0123,.031)
    new.append(a)
    file=cache/('court-%02d.json.gz'%len(new))
    with gzip.open(file,'wt',encoding='utf8')as fp:json.dump(cells,fp,separators=(',',':'))
    report.append(dict(code=num,zone=tag,title=name,basis=evidence,confidence=state,design_area=g.area,area=a.area,coverage=sh.to_wkt(a,rounding_precision=5),cells=len(cells),file=file.name,material=finish))
    print(tag,name,round(g.area,2),round(a.area,2),len(cells),flush=True)
 protect=unary_union(new)
 for i,delta in enumerate((.035,.205)):
    p=protect.buffer(delta,quad_segs=4).simplify(.0028)
    v=sh.get_coordinates(sh.get_parts(sh.constrained_delaunay_triangles(p))).reshape(-1,4,2)[:,:3].reshape(-1,2)
    np.savez(cache/f'exclude{i}.npz',v=np.c_[v,np.full(len(v),-4.)],f=np.arange(len(v)).reshape(-1,3)[:,::-1])
 log('场地分区.json',report)
if __name__=='__main__':fit()
