from top20 import *
def broad_mask():
 d={};curves=[];pts=[];lengths=[];tags=[];widths=[]
 for k,name,hw,xy,w in routes():
    line=LineString(xy).simplify(.22)
    q=np.array(line.coords)
    for p,end in zip(q[:-1],q[1:]):
        length=np.linalg.norm(end-p)
        if length<.18:continue
        A=(end-p)/length
        n=len(curves)
        a=p+np.linspace(0.,length,max(2,round(length/.63)+1))[:,None]*A
        pts.extend(a);tags.extend([n]*len(a));widths.extend([w]*len(a))
        curves.append((k,name,hw,w,p,A))
 return cKDTree(pts),np.array(tags),curves,np.array(widths)
def part(t):
 return np.abs(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2])*.5
def splitpack(poly,base,labels,detail=0):
 # Index flag polygons and intersect them with the actual signed carrier triangles.
 ps=sh.polygons(base[:,:,:2])
 j,i=sh.STRtree(poly).query(ps,predicate='intersects')
 if not len(j):return np.empty((0,3,3)),np.empty((0,3),'i')
 a=sh.intersection(ps[j],poly[i])
 flat,index=sh.get_parts(a,return_index=True)
 good=(sh.get_type_id(flat)==3)&(sh.area(flat)>.000007)
 frag=flat[good];index=index[good]
 # Rectangle/triangle intersections are convex. Use a shared fan per fragment.
 counts=sh.get_num_coordinates(frag)-1
 xy=sh.get_coordinates(frag)
 starts=np.cumsum(counts+1)-counts-1
 triangles=[];meta=[]
 for b in range(2,int(counts.max(initial=2))+1):
    use=counts>b;ix=starts[use]
    coord=xy[np.c_[ix,ix+b-1,ix+b]]
    ids=index[use];T=base[j[ids]]
    N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0])
    Z=T[:,0,2,None]-np.sum((coord-T[:,0,None,:2])*N[:,None,:2],axis=2)/N[:,2,None]
    t=np.concatenate((coord,Z[:,:,None]),axis=-1)
    triangles.append(t);meta.append(labels[i[ids]])
 if not triangles:return np.empty((0,3,3)),np.empty((0,3),'i')
 t=np.concatenate(triangles);m=np.concatenate(meta);ok=part(t)>.000004
 return t[ok,::-1,:],m[ok]
def polygons_rect(c,a,b,half_l,half_w):
 return sh.polygons(c[:,None]+np.array([[-1,-1],[1,-1],[1,1],[-1,1]])[None,:,0,None]*a[:,None]*half_l[:,None,None]+np.array([-1,-1,1,1])[None,:,None]*b[:,None]*half_w[:,None,None])
def pack(i,t,meta,dz,folder):
 if not len(t):return 0.
 area=part(t)
 t=t.copy();v=t.astype('f')
 v[:,:,2]+=np.float32(dz)
 orient=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])[:,2];wrong=orient<0;v[wrong]=v[wrong,::-1]
 sel=(abs(orient)>1.e-6)
 folder.mkdir(exist_ok=True,parents=True)
 np.savez_compressed(folder/f'{i:04d}.npz',v=v[sel],a=meta[sel].astype('i'),rise=dz)
 return float(area[sel].sum())
def square():
 # Rebuild both earlier phases as a single coursing scheme on the unchanged substrate.
 dat=[];zone=[]
 for i in near(SQUARE.bounds):
    if F[i]['key'].startswith('CAMPUS/TERRAIN/')and F[i]['key'].endswith('/1'):
        a,_,_,_=mesh(i);t=a[sh.intersects(SQUARE,sh.polygons(a[:,:,:2]))&(part(a)>.000001)].astype(float)
        if len(t):dat.extend(t);zone.append(int(i))
 q=np.array(SQUARE.minimum_rotated_rectangle.exterior.coords[:-1]);p=np.roll(q,-1,axis=0)-q;u=p[np.argmax(np.linalg.norm(p,axis=1))];u/=np.linalg.norm(u)
 if u[0]<0:u*=-1
 v=u[::-1]*[-1.,1.]
 cent=np.array(QIN.coords[0])
 # 800 x 400 granite flags. A set-out border, subtle joint courses and wider dry separation seams.
 seeds=[];labels=[];rng=np.random.default_rng(6627)
 for r in range(-41,42):
    for c in range(-31,32):
        yy=(r+.5)*.40
        xx=(c+.5+.5*(r%2))*.80
        wc=abs(xx);wy=abs(yy)
        # preserve long runs with a double dark course at the changes of pace
        aspect=2 if (abs(wy-12.2)<.13 or abs(wc-19.6)<.17) else 1 if (r in (-2,1) or r in (-34,33)) else 0
        tone=rng.choice([0,1,2,3,4],p=[.24,.22,.31,.16,.07]) if aspect==0 else (5 if aspect==1 else 6)
        seeds.append(cent+u*xx+v*yy);labels.append([tone,len(labels),0])
 seeds=np.array(seeds)
 regs=polygons_rect(seeds,np.tile(u,(len(seeds),1)),np.tile(v,(len(seeds),1)),np.full(len(seeds),.397),np.full(len(seeds),.197))
 # keep curb profile on the old hard-side boundary clear
 active=SQUARE.buffer(-.19,join_style=2)
 j=sh.intersects(regs,active);regs=sh.intersection(regs[j],active);lab=np.array(labels)[j]
 t,m=splitpack(regs,np.array(dat),lab)
 sq=pack(1,t,m,.006,TMP/'square')
 # perimeter stretcher sits inside the inherited 123 mm edge units
 outer=SQUARE.buffer(-.132,join_style=2).difference(SQUARE.buffer(-.185,join_style=2))
 triangles=sh.get_parts(sh.constrained_delaunay_triangles(outer))
 t2,m2=splitpack(triangles,np.array(dat),np.tile([7,-2,0],(len(triangles),1)))
 narrow=pack(2,t2,m2,.005,TMP/'square')
 write(QC/'亲新广场.json',dict(id='way/262345156',plan=SQUARE.area,under=zone,mean_plane_m=.006,stones=int(len(np.unique(m[:,1]))),surface_m2=sq,edge=narrow,first=cent,axis=u,restored=['CAMPUS/OPEN/way/262345156/tiles','SYSU-SC/B3A-01/legacy-square','SYSU-SC/B3A-01/legacy-joint'],basis='original footprint / inferred joint pattern'))
 print('square',len(t),sq,len(np.unique(m[:,1])),flush=True)
def paving():
 nearroad,tags,curves,widths=broad_mask()
 used=[];counts=collections.Counter();rng=np.random.default_rng(386686)
 for i,r in enumerate(F):
    key=r['key'];link=key.startswith('R18/NETWORK/LINK/')
    if not (key.startswith('CAMPUS/TERRAIN/') or link or 'legacy-walk'in key):continue
    classes=np.array([code20(key,x)for x in r['slots']])
    if 3 not in classes and 4 not in classes:continue
    tri,mi,_,_=mesh(i);N=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);valid=np.isin(classes[mi],[3,4])&(abs(N[:,2])>.00003)&(np.linalg.norm(N[:,:2],axis=1)<.275*abs(N[:,2]))
    ix=np.where(valid)[0];tri=tri[ix].astype(float);mi=mi[ix]
    if not len(tri):continue
    pt=tri[:,:,:2].mean(1);d,idx=nearroad.query(pt)
    shape_ok=(d<widths[idx]*.5+.63)&(~sh.intersects(sh.polygons(tri[:,:,:2]),SQUARE))
    if i in (276,309,277,379,364):
        uv=(pt-[149.45562780485488,3.489284561481327])@np.array([[.98538357,.1703503],[-.1703503,.98538357]])
        shape_ok&=~((uv[:,0]>-.2)&(uv[:,0]<55.6)&(uv[:,1]>-12.25)&(uv[:,1]<8.22))
    if not shape_ok.any():continue
    chunks=[];attrs=[];number=0
    for j in np.unique(tags[idx[shape_ok]]):
        k,n,kind,w,start,A=curves[j]
        # Exclude asphalt, image-supported historic courses, courts, tunnel and plazas.
        if n in ('园东路','园北路','逸仙路'):continue
        if n in ('岭南路','松园路'):L,Y,base=.97,.50,8
        elif n=='康乐路':L,Y,base=3.65,3.55,13
        elif kind in ['footway','pedestrian','path','living_street']:L,Y,base=.71,.355,17
        else:continue
        take=np.where(shape_ok&(tags[idx]==j))[0]
        if not len(take):continue
        B=np.array([-A[1],A[0]])
        T=tri[take]
        rel=(T[:,:,:2]-start)@np.array([A,B]).T
        lo=rel.min((0,1));hi=rel.max((0,1))
        if max(hi-lo)>530:continue
        x,y=np.meshgrid(np.arange(np.floor(lo[0]/L)-1,np.ceil(hi[0]/L)+1),np.arange(np.floor(lo[1]/Y)-1,np.ceil(hi[1]/Y)+1))
        y=y.ravel();x=x.ravel()
        u=(x+.5+(0 if base==13 else .5*(y%2)))*L;v=(y+.5*(base!=13))*Y
        use=(abs(v)<w*.5+Y*1.3);u=u[use];v=v[use]
        if not len(u):continue
        c=start+u[:,None]*A+v[:,None]*B
        g=.004 if base==13 else .0035
        a=polygons_rect(c,np.tile(A,(len(c),1)),np.tile(B,(len(c),1)),np.full(len(c),L*.5-g),np.full(len(c),Y*.5-g))
        lookup=np.c_[base+rng.integers(0,4,len(c)),np.arange(len(c))+number,np.full(len(c),j)]
        number+=len(c)
        cut,tag=splitpack(a,T,lookup)
        if len(cut):chunks.append(cut);attrs.append(tag);counts[k]+=float(part(cut).sum())
    if not chunks:continue
    result=np.concatenate(chunks);ids=np.concatenate(attrs)
    # keep the existing chamfered edges higher than the wearing course
    t=pack(i,result,ids,.00215,TMP/'paths')
    used.append(dict(source=key,table=i,course_m2=t,flags=len(np.unique(ids[:,1])),faces=len(result)))
    if len(used)%8==0:print('tiles',len(used),flush=True)
 write(QC/'支路与车道.json',dict(tiles=used,m2=sum(u['course_m2']for u in used),stones=sum(u['flags']for u in used),by_way=counts))
 print('new courses',len(used),sum(counts.values()),sum(u['flags']for u in used),flush=True)
if __name__=='__main__':
 square();paving()
