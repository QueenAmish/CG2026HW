"""No. 340 has a distinct raised gable, dark triangular air grilles and green glazed tile caps.
The eave profile is shared geometrically by each hip ridge and the adjoining slopes.
"""
from fabric import seq,BOX
from roofcraft import vault,drip,cloud_ridge
from math import pi,sin,cos

def turned_roof(d):
    X=9.431;Y=4.623;U=6.354;V=Y-X+U
    def Z(x,y):
        q=abs(y) if abs(x)<=U+1e-8 else max(abs(y),Y-X+abs(x))
        s=q/Y
        return 28.618-2.05*s-.32*s*(1-s)+.19*(x/X)**8*(y/Y)**6
    def Zhip(x,y):
        s=(Y-X+abs(x))/Y
        return 28.618-2.05*s-.32*s*(1-s)+.19*(x/X)**8*(y/Y)**6
    def patch(p,verts,fn):
        if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(verts,verts[1:]+verts[:1]))<0:verts=verts[::-1]
        p.mesh([(x,y,fn(x,y)+dz)for dz in [-.137,0] for x,y in verts],BOX,'slate')
    p=d.piece('top.floor_closure','ceiling','out','DESIGN')
    p.block(-8.066,8.066,-3.366,3.366,26.494,26.694,'ceiling')
    p.finish(0)
    rise=seq(0,V,7)+seq(V,Y,13)[1:]
    for si,side in [(-1,'south'),(1,'north')]:
        pp=d.piece('roof.'+side,'roof','out','PHOTO DESIGN')
        spread=lambda v:max(U,X-Y+v)
        f=seq(-1,1,40)
        for a,b in zip(rise,rise[1:]):
            for l,r in zip(f,f[1:]):
                patch(pp,[(l*spread(a),si*a),(r*spread(a),si*a),(r*spread(b),si*b),(l*spread(b),si*b)],Z)
        pp.finish(-1)
        p=d.piece('tiles.'+side,'roof_tile','out','PHOTO DESIGN')
        for j,x in enumerate(seq(-X+.082,X-.082,107)):
            a=0 if abs(x)<=U else Y-X+abs(x)
            vals=[a]+[v for v in rise if v>a+.007]
            for i,(lo,hi) in enumerate(zip(vals,vals[1:])):
                start=(x,si*lo,Z(x,lo)-.005);end=(x,si*hi,Z(x,hi)-.005)
                vault(p,start,end,.061,'tile' if (i+j)%5 else 'ridge',7)
                vault(p,(x,si*(hi-.01),Z(x,hi-.01)-.005),end,.064,'glaze',6)
            drip(p,(x,si*Y,Z(x,Y)-.004),(0,si),.073,'glaze')
        p.finish()
        p=d.piece('wallplate.'+side,'wall','out','PHOTO DESIGN')
        for a,b in zip(f,f[1:]):
            ring=[(u*dep,si*wd) for u,dep,wd in [(a,8.435,3.735),(b,8.435,3.735),(b,8.066,3.366),(a,8.066,3.366)]]
            if si>0:ring=ring[::-1]
            p.mesh([(x,y,26.683)for x,y in ring]+[(x,y,Z(x,y)-.12)for x,y in ring],BOX,'wood')
        p.finish()
    xx=seq(U,X,13)
    for si,side in [(-1,'west'),(1,'east')]:
        pp=d.piece('roof.'+side,'roof','out','PHOTO DESIGN')
        fr=seq(-1,1,22)
        for l,r in zip(xx,xx[1:]):
            for s,t in zip(fr,fr[1:]):
                ring=[(si*x,k*(Y-X+x)) for x,k in [(l,s),(l,t),(r,t),(r,s)]]
                patch(pp,ring,Zhip)
        pp.finish()
        p=d.piece('tiles.'+side,'roof_tile','out','PHOTO DESIGN')
        for j,y in enumerate(seq(-Y+.082,Y-.082,52)):
            a=max(U,X-Y+abs(y))
            vals=[a]+[v for v in xx if v>a+.01]
            for i,(lo,hi) in enumerate(zip(vals,vals[1:])):
                start=(si*lo,y,Zhip(lo,y)-.005);end=(si*hi,y,Zhip(hi,y)-.005)
                vault(p,start,end,.061,'tile' if (i+j)%5 else 'ridge',7)
                vault(p,(si*(hi-.012),y,Zhip(hi-.012,y)-.005),end,.064,'glaze',6)
            drip(p,(si*X,y,Zhip(X,y)-.004),(si,0),.073,'glaze')
        p.finish()
        p=d.piece('wallplate.'+side,'wall','out','PHOTO DESIGN')
        for a,b in zip(fr,fr[1:]):
            ring=[(si*dep,u*wd) for u,dep,wd in [(a,8.435,3.735),(b,8.435,3.735),(b,8.066,3.366),(a,8.066,3.366)]]
            if si<0:ring=ring[::-1]
            p.mesh([(x,y,26.683)for x,y in ring]+[(x,y,Zhip(x,y)-.12)for x,y in ring],BOX,'wood')
        p.finish()
        # Gable vent of the photographed west end. Each slat has a canted section.
        p=d.piece('gable.'+side,'louver','out','PHOTO DESIGN')
        low=Zhip(U,0)-.127;top=Z(U,0)-.118
        lim=sorted((si*U,si*(U-.124)))
        ys=seq(-V,V,16)
        for a,b in zip(ys,ys[1:]):
            p.extrude([(a,low-.021),(b,low-.021),(b,Z(U,b)-.114),(a,Z(U,a)-.114)],
                      *lim,'dark','yz')
            p.beam((si*(U+.011),a,Z(U,a)-.039),(si*(U+.011),b,Z(U,b)-.039),.076,.122,'wood')
            p.rod((si*U,a,Z(U,a)+.012),(si*U,b,Z(U,b)+.012),.054,'glaze',12)
        for h in seq(low+.201,top-.062,5):
            ext=(top-h)*V/(top-low)-.127
            if ext>.034:p.beam((si*(U+.038),-ext,h),(si*(U+.038),ext,h),.086,.048,'wood')
        p.beam((si*(U+.031),-V,low+.117),(si*(U+.031),V,low+.117),.073,.074,'wood')
        p.finish()
        for sign in [-1,1]:
            p=d.piece(side+'.hip.'+str(sign),'ridge','out','PHOTO DESIGN')
            for a,b in zip(xx,xx[1:]):
                pa=(si*a,sign*(Y-X+a),Zhip(a,Y-X+a)+.038)
                pb=(si*b,sign*(Y-X+b),Zhip(b,Y-X+b)+.038)
                p.rod(pa,pb,.099,'ridge',14)
                p.rod((*pa[:2],pa[2]+.068),(*pb[:2],pb[2]+.068),.047,'glaze',10)
            p.finish()
    cloud_ridge(d,'green.coping',-U,U,28.693,seq(-U,U,54),lambda u:.053*(u/U)**8,.113,'glaze')
    for name,pt,ang,half,reach in [('S',(0,-d.y),0,X,.913),('N',(0,d.y),pi,X,.913),
                      ('W',(-d.x,0),-pi/2,Y,1.021),('E',(d.x,0),pi/2,Y,1.021)]:
        p=d.piece('eaves.'+name,'timber','out','PHOTO DESIGN',at=pt,ang=ang)
        def edge(u):return Z(u,Y) if half==X else Zhip(X,u)
        def inner(u):return Z(u,3.725) if half==X else Zhip(8.421,u)
        for u in seq(-half+.152,half-.152,47 if half==X else 23):
            p.beam((u,-.02,min(26.779,inner(u)-.185)),(u,-reach+.058,edge(u)-.17),.075,.11,'wood')
        stops=seq(-half,half,32)
        for u,v in zip(stops,stops[1:]):
            p.beam((u,-reach+.054,edge(u)-.152),(v,-reach+.054,edge(v)-.152),.076,.156,'dark')
        for u in ([-8.16,-6.204,-.91,.91,6.204,8.16] if half==X else [-3.456,-1.269,1.269,3.456]):
            p.block(u-.079,u+.079,-.174,0,26.141,26.659,'dark')
            p.beam((u,-.055,26.649),(u,-reach+.09,edge(u)-.195),.166,.181,'wood')
            p.beam((u,-.096,26.164),(u,-reach+.208,edge(u)-.229),.121,.12,'wood')
            p.rod((u,-.193,26.218),(u,-.123,26.218),.022,'iron',10)
        p.finish()
