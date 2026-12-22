"""Ceramic roof of No. 338. The hips, inside valleys and returned wings share actual points,
not superposed complete roof objects. Octagonal barrel tiles and six-sided drip tiles are solid."""
import math
from math import sin,cos,pi,sqrt
from fabric import seq,BOX
from courtyard338 import X,Y,I,J,K,O

Outer=13.378;Inner=5.239;Width=(Outer-Inner)/2;Rx=(Outer+Inner)/2
Back=8.56;Courtyard=.417;Height=(Back-Courtyard)/2;Ry=(Back+Courtyard)/2
End=-6.352
def clamp(q):return min(1.,max(q,0.))
def base(t):return 28.266+1.75*t-.726*t*(1-t)
def crown(x,y):
    corner=clamp((abs(x)-11.177)/2.201)**2*clamp((y-6.42)/2.14)**2
    inner=clamp(1-abs(abs(x)-Inner)/1.2)**2*clamp(1-abs(y-Courtyard)/1.2)**2
    tips=clamp((End+1.913-y)/1.913)**2
    return .284*corner+.056*inner+tips*(.109+.233*clamp(abs(abs(x)-Rx)/Width)**4)
def interpolant(x,y):
    i=1-abs(abs(x)-Rx)/Width;j=1-abs(y-Ry)/Height
    if y>=Ry:
        return min(i,j) if abs(x)>=Rx else j
    return max(i,j) if abs(x)<=Rx else i
def level(x,y):return base(interpolant(x,y))+crown(x,y)
def lowlevel(x,y):return 27.32+(y+8.208)*.269+.039*((abs(x)-10.48)/2.37)**2
def panel(p,ring,surface,t=.142,m='slate'):
    if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(ring,ring[1:]+ring[:1]))<0:ring=ring[::-1]
    p.mesh([(x,y,surface(x,y)+dz)for dz in (-t,0)for x,y in ring],BOX,m)
def polygon_tile(p,center,vector):
    x,y,z=center;dx,dy=vector;u,v=dy,-dx
    def point(a,b,c):return (x+u*a+dx*c,y+v*a+dy*c,z+b)
    # Elongated hexagonal drip beneath each trough, visible beside the octagonal eave heads.
    xy=[(-.068,.008),(.068,.008),(.076,-.051),(.046,-.085),(-.046,-.085),(-.076,-.051)]
    pts=[point(a,b,c)for c in (-.074,.009)for a,b in xy]
    fs=[tuple(range(5,-1,-1)),tuple(range(6,12))]
    for j in range(6):fs.append((j,(j+1)%6,(j+1)%6+6,j+6))
    p.mesh(pts,fs,'glaze')
    p.rod(point(-.042,-.049,.009),point(.042,-.049,.009),.006,'ridge',6)

def eight(p,pts,direction,ends=True):
    """Lane in ridge-to-eaves order, formed by a row of discrete, straight, octagonal rolls."""
    for i,(a,b)in enumerate(zip(pts,pts[1:])):
        p.rod(a,b,.065,'tile' if i%5 else 'ridge',8)
        if i%2==1:
            collar=tuple(v+.044*(u-v)for u,v in zip(a,b))
            p.rod(collar,b,.067,'glaze',8)
    if ends:
        x,y,z=pts[-1];dx,dy=direction
        def point(n):return x+dx*n,y+dy*n,z-.007
        p.rod(point(-.037),point(.029),.08,'glaze',8)
        p.rod(point(.029),point(.041),.063,'ridge',8)
        p.rod(point(.041),point(.045),.038,'glaze',8)
        p.rod(point(.045),point(.05),.014,'slate',8)

def surface(d):
    # North bar. West and east corners use the same endpoints as the wings.
    times=seq(0.,1.,21)
    for outside in (False,True):
        p=d.piece('pan.north.'+str(outside),'roof','out','COURT DETAIL DESIGN')
        def xy(t,u):return ((Outer-t*Width if outside else Inner+t*Width)*u,Back-t*Height if outside else Courtyard+t*Height)
        for t0,t1 in zip(times,times[1:]):
            axis=seq(-1,1,46 if outside else 36)
            for a,b in zip(axis,axis[1:]):
                panel(p,[xy(t0,a),xy(t0,b),xy(t1,b),xy(t1,a)],level)
        p.finish(0)
    for s in [-1,1]:
        for outside in (False,True):
            p=d.piece('pan.return.'+str(s)+'.'+str(outside),'roof','out','COURT DETAIL DESIGN')
            def xy(t,r):
                end=Back-t*Height if outside else Courtyard+t*Height
                return (s*(Outer-t*Width if outside else Inner+t*Width),End+(end-End)*r)
            for t0,t1 in zip(times,times[1:]):
                axis=seq(0,1,31 if outside else 24)
                for a,b in zip(axis,axis[1:]):panel(p,[xy(t0,a),xy(t0,b),xy(t1,b),xy(t1,a)],level)
            p.finish(4)
        p=d.piece('pan.small.'+str(s),'roof','out','COURT DESIGN')
        # At the two short shoulders the small lean-to runs into the face of the gable.
        for u,v in zip(seq(8.115,12.864,18),seq(8.115,12.864,18)[1:]):
            ring=[(s*u,-8.208),(s*v,-8.208),(s*v,-5.189),(s*u,-5.189)]
            panel(p,ring,lowlevel,.113)
        p.finish()
    # A separate roof lane ends at a corner ridge or a valley. It may never extend across it.
    for outside in [False,True]:
        extent=Outer if outside else Rx
        xs=seq(-extent+.085,extent-.085,130 if outside else 91)
        p=d.piece('clay.north.'+str(outside),'roof_tile','out','PHOTO DETAIL COURT DESIGN')
        for j,x in enumerate(xs):
            if outside:
                low=0.;high=min(1.,(Outer-abs(x))/Width)
            else:
                low=max(0.,(abs(x)-Inner)/Width);high=1.
            def tv(t):
                y=Back-t*Height if outside else Courtyard+t*Height
                return (x,y,level(x,y)+.008)
            stations=seq(high,low,max(1,round((high-low)*18)))
            eight(p,[tv(t)for t in stations],(0,1 if outside else -1),outside or low==0)
            if j and (outside or low==0):
                cx=.5*(x+xs[j-1]);cy=Back if outside else Courtyard
                polygon_tile(p,(cx,cy,level(cx,cy)-.019),(0,1 if outside else -1))
        p.finish()
    for s in (-1,1):
        for outside in [False,True]:
            p=d.piece(f'clay.{s}.{outside}','roof_tile','out','PHOTO DETAIL COURT DESIGN')
            ys=seq(End+.093,(Back if outside else Ry)-.089,73 if outside else 52)
            for j,y in enumerate(ys):
                if outside:low=0.;high=min(1.,(Back-y)/Height)
                else:low=max(0.,(y-Courtyard)/Height);high=1.
                def tv(t):
                    x=s*(Outer-t*Width if outside else Inner+t*Width)
                    return (x,y,level(x,y)+.008)
                ts=seq(high,low,max(1,round((high-low)*18)))
                eight(p,[tv(t)for t in ts],(s if outside else -s,0),outside or low==0)
                if j and (outside or low==0):
                    cx=s*(Outer if outside else Inner);cy=(y+ys[j-1])*.5
                    polygon_tile(p,(cx,cy,level(cx,cy)-.019),(s if outside else -s,0))
            p.finish()
        p=d.piece('clay.short.'+str(s),'roof_tile','out','COURT DESIGN')
        xx=seq(8.194,12.789,23)
        for j,x in enumerate(xx):
            pts=[(s*x,y,lowlevel(x,y)+.008)for y in seq(-5.192,-8.208,13)]
            eight(p,pts,(0,-1))
            if j:
                cx=s*(xx[j-1]+x)*.5
                polygon_tile(p,(cx,-8.208,lowlevel(cx,-8.208)-.019),(0,-1))
        p.finish()

def ridge(d):
    # The capped ridge is a stepped course, not a circular wire. Stone bedding projects into the pan.
    def run(key,values):
        p=d.piece(key,'ridge','out','PHOTO DETAIL COURT DESIGN')
        for last,new in zip(values,values[1:]):
            a=(last[0],last[1],level(*last));b=(new[0],new[1],level(*new))
            for lo,hi,w,m in [(-.095,.083,.268,'pale'),(.083,.174,.239,'ridge'),(.174,.202,.256,'glaze'),
                                (.202,.313,.227,'ridge'),(.313,.351,.251,'glaze')]:
                p.beam((a[0],a[1],a[2]+(lo+hi)/2),(b[0],b[1],b[2]+(lo+hi)/2),w,hi-lo,m)
            p.rod((*a[:2],a[2]+.351),(*b[:2],b[2]+.351),.047,'glaze',8)
        p.finish()
    run('ridge.north',[(u,Ry)for u in seq(-Rx,Rx,61)])
    for sign in (-1,1):
        run('ridge.arm.'+str(sign),[(sign*Rx,u)for u in seq(End,Ry,38)])
        for outside in (True,False):
            p=d.piece('hip.'+str(sign)+str(outside),'ridge' if outside else 'valley','out','PHOTO COURT DESIGN')
            pts=[]
            for t in seq(0,1,21):
                x=sign*(Outer-t*Width if outside else Inner+t*Width)
                y=Back-t*Height if outside else Courtyard+t*Height
                pts.append((x,y,level(x,y)))
            for a,b in zip(pts,pts[1:]):
                if outside:
                    p.rod((*a[:2],a[2]+.042),(*b[:2],b[2]+.042),.119,'glaze',10)
                    p.rod((*a[:2],a[2]+.137),(*b[:2],b[2]+.137),.066,'ridge',8)
                else:
                    p.beam((*a[:2],a[2]+.021),(*b[:2],b[2]+.021),.309,.053,'zinc')
                    p.rod((*a[:2],a[2]+.058),(*b[:2],b[2]+.058),.04,'glaze',8)
            p.finish()
        # Scroll finials at the ends of the two parallel ridges. The double coils follow photo 058.
        for end in [End,Ry]:
            x=sign*Rx;y=end;h=level(x,y)
            p=d.piece('scroll.'+str(sign)+'.'+str(end),'ridge_ornament','out','DETAIL COURT DESIGN',at=(x,y))
            s=1 if end==Ry else -1
            p.block(-.127,.127,-.127,.127,h+.175,h+.472,'ridge')
            p.rod((0,.053*s,h+.386),(0,.053*s,h+.593),.084,'glaze',8,.061)
            p.rod((0,.053*s,h+.586),(0,.053*s,h+.632),.073,'ridge',8,.046)
            for side in (-1,1):
                for j,center in enumerate((.214,.473)):
                    def xy(t):
                        r=.156*(1-.779*t/(2.76*math.pi))
                        return side*.125,s*(r*math.cos(t)-.163),h+center+r*math.sin(t)*(1 if j else -1)
                    ts=seq(0,2.76*math.pi,31)
                    for u,v in zip(ts,ts[1:]):p.rod(xy(u),xy(v),.035 if side==sign else .03,'glaze',9)
                p.beam((side*.092,-s*.248,h+.173),(side*.097,-s*.176,h+.526),.051,.063,'ridge')
            p.finish()

def finish(d):
    # Continuous crown around the U. This closes the junction even where ceiling height
    # is lower than the surface swept out by the two curving wings.
    def close(key,along,l,r,lo,hi,z0,fn):
        spans=seq(l,r,max(9,int((r-l)/.157)))
        spans=sorted(set(spans+[v for v in ((-Rx,Rx)if along else (Ry,))if l+.001<v<r-.001]))
        p=d.piece('head.'+key,'wall','out','COURT DETAIL DESIGN')
        for a,b in zip(spans,spans[1:]):
            corners=[(a,lo),(b,lo),(b,hi),(a,hi)]if along else[(lo,a),(hi,a),(hi,b),(lo,b)]
            p.mesh([(x,y,z0-.008)for x,y in corners]+[(x,y,fn(x,y)-.116)for x,y in corners],
                   BOX,'pale' if max(fn(x,y)-z0 for x,y in corners)<.885 else 'clay')
        p.finish()
    close('north',True,-X,X,Y-.356,Y,28.132,level)
    close('court',True,-I,I,J,J+.356,28.132,level)
    p=d.piece('ceilings','ceiling','out','DESIGN')
    for s in (-1,1):
        # The central assembly hall opens to the visible trusses. Only the offices
        # on the two flanks keep their horizontal ceilings.
        p.block(*sorted([s*6.649,s*(X-.356)]),J+.356,Y-.356,27.932,28.132,'ceiling')
        p.block(*sorted([s*6.649,s*(I+.356)]),J,J+.356,27.932,28.132,'ceiling')
        close('wall.'+str(s),False,-K,Y-.356,*sorted([s*X,s*(X-.356)]),28.132,level)
        close('gallery.'+str(s),False,-K,J,*sorted([s*I,s*(I+.356)]),28.132,level)
        close('end.'+str(s),True,*sorted([s*(I+.356),s*(X-.356)]),-K,-K+.356,28.132,level)
        close('low.'+str(s),True,*sorted([s*O,s*X]),-Y,-Y+.356,27.186,lowlevel)
        close('inside.'+str(s),False,-Y+.356,-K,*sorted([s*O,s*(O+.356)]),27.186,lowlevel)
        close('flank.'+str(s),False,-Y+.356,-K,*sorted([s*X,s*(X-.356)]),27.186,lowlevel)
        p.block(*sorted([s*(I+.356),s*(X-.356)]),-K+.356,J+.356,27.932,28.132,'ceiling')
        p.block(*sorted([s*(O+.356),s*(X-.356)]),-Y+.356,-K,26.986,27.186,'ceiling')
    p.finish()
    # Main white cornice, inner braces, blue fascia and folded bargeboard.
    for key,at,theta,l,r,reach,poses in [
      ('east',(X,0),pi/2,-K,Y,Outer-X,[-5.132,-.961,3.117,7.277]),
      ('west',(-X,0),-pi/2,-Y,K,Outer-X,[-7.239,-3.044,1.067,5.032]),
      ('rear',(0,Y),pi,-X,X,Back-Y,[-11.8,-9.118,-6.309,-3.091,0,3.041,6.317,9.112,11.801]),
      ('court',(0,J),0,-I,I,J-Courtyard,[-5.41,-1.865,1.865,5.41]),
      ('eastCourt',(I,0),-pi/2,-J,K,I-Inner,[-1.271,1.113,4.83]),
      ('westCourt',(-I,0),pi/2,-K,J,I-Inner,[-4.931,-1.116,1.271])]:
        p=d.piece('cornice.'+key,'eave','out','DETAIL COURT DESIGN',at=at,ang=theta)
        p.block(l,r,-reach+.064,.026,28.093,28.199,'pale')
        p.block(l,r,-reach+.072,-reach+.138,27.991,28.102,'pale')
        p.block(l,r,-reach+.002,-reach+.071,28.089,28.197,'blackwood')
        for u in poses:
            p.block(u-.126,u+.126,-reach-.118,.086,27.96,28.147,'pale')
            p.block(u-.109,u+.109,-reach+.167,-.015,27.879,27.96,'pale')
            p.block(u-.096,u+.096,-.43,-.016,27.782,27.879,'pale')
        p.finish()
    for sign in(-1,1):
        p=d.piece('rake.'+str(sign),'eave','out','COURT DESIGN')
        v=seq(Inner,Outer,36)
        for a,b in zip(v,v[1:]):
            ua=sign*a;ub=sign*b
            p.beam((ua,End,level(ua,End)-.092),(ub,End,level(ub,End)-.092),.09,.197,'blackwood')
            p.rod((ua,End,level(ua,End)+.043),(ub,End,level(ub,End)+.043),.058,'glaze',8)
        for u in seq(8.201,12.748,12):
            p.beam((sign*u,-8.1,lowlevel(u,-8.1)-.128),(sign*u,-7.361,lowlevel(u,-7.361)-.151),.076,.102,'wood')
        p.finish()
def roofs(d):surface(d);ridge(d);finish(d)
