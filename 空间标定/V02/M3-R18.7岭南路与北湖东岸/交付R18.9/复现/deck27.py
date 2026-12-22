from street27 import *
from west27 import raw
import shapely as sh
from shapely import affinity
def datum(k):
 r=forms[k]
 poly=shape(bodies[k]['shape'])
 line=max(r['side_counts'],key=lambda q:q['metres'])
 theta=math.atan2(*(np.diff(np.array(line['edge']),axis=0)[0,::-1]))
 origin=np.array(r['centre'])[:2]
 def local(g):return affinity.translate(affinity.rotate(g,-theta,tuple(origin),use_radians=True),-origin[0],-origin[1])
 q=r['face_starts'][2]
 me=raw[k+'v'][raw[k+'f'][q['first_face']:q['last_face']]];h=r['tops']['shaped_eave']
 keep=me[me[:,:,2].max(1)>h+.23,:,:2].reshape(-1,2)
 machine=sh.convex_hull(sh.multipoints(keep))
 return local(poly),local(machine),origin,theta,h
if __name__=='__main__':
 for k in arr:
    if k=='000275':continue
    p,m,o,t,h=datum(k)
    print(k[3:],np.round(p.bounds,1),np.round(m.centroid.coords[0],1),*([np.round(t,2)]if len(p.exterior.coords)<7 else [sh.to_wkt(p.simplify(.45),rounding_precision=0)]))

# Access hatches, light shelters, water plant and paired vents. Their individual positions on existing slabs are inferred.
schedule={
 181:[('p',-37,1,4.5,3.3),('s',-28,-1,7.7,3.9),('d',-19,-1,.73,1.9),('h',-6.1,2.1,4.1,3.5),('v',.8,-2.3,3,1),('s',10.7,.4,5.2,3.2),('d',28.3,-.8,.81,1.82),('p',36.35,-1.,5.7,3.6)],
 166:[('s',-22,.45,8.81,4.17),('h',-11.7,-.43,4.6,3.54),('d',-6.,-1.2,.85,1.87),('v',1.7,2.27,3,1),('p',6.,-1.52,4.5,2.7),('s',23.4,-.7,5.5,4.15)],
 170:[('d',-15.5,-2,.73,1.95),('s',-2.,1.,6.2,2.9),('p',6.8,1.,5.8,3.3),('v',15.3,-.9,3,1)],
 34:[('h',12.13,-.29,4.9,5.08),('p',19.34,-.41,5.87,3.38),('v',-20.,3.1,4,1),('s',-4.,.42,4.7,3.41)],
 232:[('p',1.21,2.,6.4,3.28),('d',6.45,2.21,.63,1.56),('s',10.26,-1.23,5.94,2.84)],
 188:[('v',-1.9,1.2,2,1),('h',6.4,-.71,3.4,3.3),('d',11.,-.49,.71,1.5)],
 239:[('p',-9.,-6.,11.5,4.51),('h',-6.5,2.8,4.3,4.71),('d',-1.9,2.2,.84,1.94),('d',.76,2.2,.84,1.94),('s',8.7,10.,8.4,5.3),('v',-11.46,10.2,4,1)],
 77:[('h',15.,1.2,6.22,5.5),('d',10.27,2.26,.8,1.5),('d',-17.5,1.31,.83,1.52),('p',-14.,-8.4,7.83,4.21),('s',14.2,-7.1,5.71,4.4),('v',-4.,8.,4,1),('v',22.11,8.1,3,1)],
 79:[('p',-16.,-9.79,6.34,3.96),('h',16.,-.21,5.07,4.07),('v',-24.,5.,3,1),('d',21.,.4,.76,1.97),('s',23.,-10.,6.63,4.39),('s',1.13,4.7,4.34,3.7)],
 225:[('h',-20.,-1.42,6.1,5.1),('h',19.3,.22,5.85,4.9),('d',18.1,-5.04,1.,2.31),('d',-21.,-6.17,.94,2.31),('p',-9.,-9.52,9.57,5.67),('v',-2.3,9.63,4,1),('p',10.,-10.28,6.67,4.47)],
 219:[('h',-41.1,-.6,6.3,5.7),('d',-41.,5.1,.84,1.7),('s',-23.,10.,9.6,4.7),('h',-14.,-19.21,5.6,4.73),('v',-10.26,11.,5,1),('s',5.,-18.77,6.1,4.18),('s',16.1,10.,8.1,4.56),('p',34.,-19.,8.2,5.8),('v',25.,-15.4,3,1)],
 174:[('v',-.7,-1.3,3,1),('p',7.1,.17,7.45,4.23)],
 177:[('v',-21.,1.3,2,1),('h',-13.7,-.41,3.76,3.37),('s',-.12,-.28,7.35,3.61),('d',20.,-.36,.61,1.59)],
 257:[('s',-18.,-13.41,6.15,5.4),('d',-11.,-13,.9,2.14),('v',5.,-11.,3,1),('h',19.63,6.48,3.98,4.6),('s',20.,-8.5,6.12,3.8)],
 134:[('h',-6.1,-37.,5.67,4.27),('p',-20.,-36.1,6.68,4.22),('v',10.,-37.5,4,1),('d',22.2,18.65,.81,1.84),('h',17.,27.,3.23,4.48),('v',22.,37.,4,1)],
 293:[('h',-10.2,10.47,4.21,4.47),('h',1.24,-7.11,4.98,4.67),('v',30.,-14.,4,1),('p',-19.,-13.,8.42,4.18),('d',12.,12.,.8,1.74),('v',-40.,8.,3,1)]
}
def cap(k):
 p,old,origin,theta,h=datum(k)
 b=Accents('r'+k);b.orient([*origin,h],[cos(theta),sin(theta)],[-sin(theta),cos(theta)])
 edges=old.buffer(.32);records=[];rng=random.Random(int(k)*876+3)
 def bar(ma,x,y,w,d,z,r):b.bar(ma,x,w,y,d,z,r)
 def cyl(ma,x,y,pairs,segments=30):
    b.put(ma,kit.shift(kit.revolve(x,y,pairs,segments),*origin,h,theta))
 for kind,x,y,w,d in schedule[int(k)]:
    start=len(b.v)
    if kind in ['p','s','h']:
        if kind=='h':
            H=rng.uniform(2.53,3.1)
            bar('lime',x,y,w,d,-.012,H)
            bar('edge',x,y,w+.21,d+.19,H-.022,.12)
            bar('chalk',x,y,w+.29,d+.26,H+.091,.06)
            bar('frame',x-w*.18,y-d/2,1.05,.09,0,2.17)
            bar('sea',x-w*.18,y-d/2-.05,.93,.043,.03,2.047)
            for j in range(8):bar('shadow',x-w*.18,y-d/2-.07,.751,.019,.35+.051*j,.018)
            for j in range(2):
                bar('grille',x+w*.23,y+(-1)**j*d/2,.94,.031,1.69,.491)
                for m in range(5):bar('alu',x+w*.23,y+(-1)**j*(d*.5+.019),.944,.037,1.7+.106*m,.027)
            bar('edge',x,y,w+.037,d+.038,-.009,.25)
        else:
            H=rng.uniform(1.18,2.08)if kind=='p'else rng.uniform(1.88,2.48)
            for i in np.linspace(x-w/2+.19,x+w/2-.19,max(2,int(w/2.45)+1)):
                for j in [-1,1]:
                    yy=y+j*(d/2-.144)
                    bar('edge',i,yy,.24,.234,-.012,.225);bar('metal',i,yy,.069,.073,.13,H-.168)
                bar('metal',i,y,.074,d-.1,H-.125,.132)
            for j in [-1,1]:bar('alu',x,y+j*(d/2-.144),w-.27,.086,H-.129,.124)
            bar(rng.choice(['faded','sea','edge','cream','smoke']),x,y,w,d,H,.068)
            for i in np.arange(x-w/2+.094,x+w/2-.06,.224):bar('alu',i,y,.027,d-.017,H+.055,.037)
            if kind=='s':
                for sign in [-1,1]:
                    bar('faded',x+sign*(w/2-.153),y,.057,d-.29,.025,H-.033)
                bar('cream',x,y+d/2-.131,w-.24,.052,-.02,H+.014)
                bar('shadow',x,y+d/2-.085,w*.63,.037,H*.44,.57)
                for u in np.arange(-w*.32,w*.32,.77):bar('alu',x+u,y+d/2-.052,.034,.033,H*.44-.01,.599)
    elif kind=='d':
        for i in [-1,1]:bar('edge',x+i*w*.49,y,w*.33,w*1.64,-.012,.227)
        cyl('alu',x,y,[(.174,w*.86),(.228,w*.98),(.3,w),(d+.044,w),(d+.14,w*.91),(d+.221,w*.42),(d+.23,w*.24)])
        for z in np.linspace(.31,d,6):
            cyl('frame',x,y,[(z-.024,w*.996),(z-.011,w+.021),(z+.012,w+.021),(z+.03,w*.996)])
        cyl('faded',x,y,[(d+.213,w*.314),(d+.29,w*.32),(d+.32,w*.29)])
        b.pipe('pipe',[(x+w*.93,y,.5),(x+w+.159,y,.5),(x+w+.241,y,.463),(x+w+.27,y,.39),(x+w+.27,y,-.019)],.038)
    elif kind=='v':
        for i in range(int(w)):
            u=x+i*.893-.447*(w-1);a=rng.uniform(.53,.97)
            bar('edge',u,y,.552,.526,-.01,.21)
            cyl('cream',u,y,[(.16,.158),(.257,.162),(a,.162),(a+.03,.207),(a+.094,.194)],22)
            cyl('shadow',u,y,[(a+.088,.138),(a+.21,.134)],18)
            cyl('faded',u,y,[(a+.188,.217),(a+.241,.214),(a+.31,.069)],22)
    uv=(np.array(b.v[start:])[:,:2]-origin)@np.array([[cos(theta),-sin(theta)],[sin(theta),cos(theta)]])
    shape0=sh.convex_hull(sh.multipoints(uv))
    assert p.buffer(-.208).covers(shape0)and not shape0.intersects(edges),(k,kind,x,y,shape0.bounds)
    edges=edges.union(shape0.buffer(.1));b.counts[kind]+=1
    records.append([kind,start,len(b.v)])
 rec=b.save();rec.update(dict(code=k,features=records,eave=h))
 return rec
def flags():
 out=[];seams={}
 for k in arr:
    if k!='000275':out.append(cap(k))
 for k,r in forms.items():
    if r['form']!='terrace' or k in ['000133','000103','000286','000005','000014','000275']:continue
    g=shape(bodies[k]['shape']);f=raw[k+'f'];v=raw[k+'v']
    z=r['face_starts'][1];start=z['first_face'];end=z['last_face']
    drop=[]
    if '压顶'not in z['label']or (end-start)%6:continue
    for j in range(start,end,6):
        cloud=v[f[j:j+6],:2].reshape(-1,2);mid=Point(cloud.mean(0))
        if not g.covers(mid) or g.boundary.distance(mid)<.45:continue
        segment=sh.convex_hull(sh.multipoints(cloud))
        if segment.intersection(g.buffer(-.3)).area<.6*segment.area:continue
        drop.extend(range(j,j+6))
    if drop:
        seams[k]=dict(faces=drop,original=len(f),extent=[start,end],deleted=len(drop))
        print('interior rail',k,len(drop),flush=True)
 write(TRACE/'屋面补件.json',out);write(TRACE/'体量屋面内部缝.json',seams)
if __name__=='__main__':flags()

