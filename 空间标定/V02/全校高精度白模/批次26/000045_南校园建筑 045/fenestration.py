"""Survey-specific exposed headers, framed glazing and the northern step-back."""
from position import *
from cad import Kit,IN,OUT,labels
from fabric import FRONT,pierced
import math
def grille(k,a,b,z,h):
    # Paired scrolls use their own polylines in front of the casement stops.
    xlo,xhi=a+.038,b-.038
    for x in [xlo,xhi]:
        k.box(x-.022,x+.022,-.036,.012,z+.016,h-.016,'steel')
    for zz in [z+.035,z+.317,h-.322,h-.035]:
        k.box(xlo,xhi,-.034,-.010,zz-.013,zz+.013,'steel')
    n=12;pitch=(xhi-xlo)/n
    for i in range(1,n):
        x=xlo+i*pitch
        k.tube((x,-.008,z+.027),(x,-.008,h-.027),.0105,'steel',8)
        if i%2==1:
            for du,dz in [(-1,1),(1,-1)]:
                r=(z+h)*.5
                pts=[(x,-.010,r+dz*.53),(x+du*.037,-.010,r+dz*.435),(x+du*.065,-.01,r+dz*.376)]
                pts += [(x+du*(.045+.051*math.cos(t)),-.010,r+dz*(.302+.079*math.sin(t)))for t in [1.2,.74,.33,-.21,-.72,-1.23,-1.93,-2.52,-3.05]]
                k.rod(pts,.008,'steel',6)
                k.rod([(x,-.01,r+dz*.23),(x-du*.053,-.01,r+dz*.164),(x,-.01,r+dz*.078),(x+du*.053,-.01,r+dz*.164),(x,-.01,r+dz*.23)],.009,'steel',6)
def window(id,wall,rect,iron,light):
    a,b,z,h=rect
    k=Kit('window.'+id,'window',wall=wall,refs=FRONT)
    g=Kit('windowglass.'+id,'window',wall=wall,refs=FRONT)
    width=b-a;mid=(a+b)*.5
    frame='steel'if light else 'case'
    # The ends show a course of soldier bricks above and below the opening in the photograph.
    for start,jump in [(z-.177,-1),(h,1)]:
        n=math.ceil((width+.14)/.069)
        for j in range(n):
            x=a-.07+(width+.14)*j/n
            k.box(x+.002,x+(width+.14)/n-.002,.011,.028,start,start+.177,'ochre' if light else 'stone.brick.'+str((j+2)%4))
    k.side([(-.316,z),(-.09,z),(.058,z-.025),(.058,z-.066),(-.316,z-.066)],a,b,'range' if not light else'sill')
    for sx in [a,b-.063]:
        k.box(sx,sx+.063,-.169,-.086,z,h,frame)
        k.box(sx,sx+.063,-.088,-.079,z+.011,h-.009,'range'if not light else'joinery')
    k.box(a+.063,b-.063,-.176,-.085,z,z+.059,frame)
    k.box(a+.063,b-.063,-.176,-.085,h-.061,h,frame)
    ncol=3 if width>1.45 else 2
    bot=z+.059;top=h-.061
    nrow=4 if h-z>1.67 else (3 if h-z>1.18 else 2)
    w=(width-.126)/ncol;dh=(top-bot)/nrow
    for j in range(1,ncol):
        x=a+.063+j*w
        k.cub(x,-.135,(top+bot)/2,.052,.068,top-bot,frame)
    for j in range(ncol):
        l=a+.063+j*w+(.026 if j else 0.)
        r=a+.063+(j+1)*w-(.026 if j<ncol-1 else 0.)
        for i in range(nrow):
            s=bot+i*dh
            if i:k.box(l,r,-.143,-.102,s-.018,s+.018,frame)
            g.box(l,r,-.132,-.124,s+(.018 if i else 0),s+dh-(.018 if i<nrow-1 else 0),'glass')
        if j!=1 or ncol==2:
            for p in [l,r-.017]:k.box(p,p+.017,-.152,-.13,bot,top-dh-.021,frame)
            k.cub(r-.024,-.17,bot+.65*(top-bot-dh),.026,.045,.064,'brass')
            k.cub(r-.057,-.19,bot+.65*(top-bot-dh)-.008,.098,.011,.023,'nickel')
    if iron:grille(k,a,b,z,h)
    k.finish(attrs={'n_narrow_lights':ncol,'iron_grille':iron});g.finish()
def main_entry():
    mid=PORTAL
    wall=('N',8.25)
    k=Kit('entry.frame','door',wall=wall,refs=FRONT)
    l=mid-1.23;r=mid+1.23
    for x in [l,r-.106]:
        k.box(x,x+.106,-.27,.018,0,3.025,'joinery')
        k.box(x,x+.106,.018,.046,.035,2.914,'nickel')
    k.box(l+.106,r-.106,-.269,.018,2.445,2.562,'joinery')
    k.box(l+.106,r-.106,-.269,.018,2.947,3.025,'joinery')
    for i in range(4):
        x=l+.106+i*.562
        k.box(x+.014,x+.548,-.138,-.129,2.562,2.947,'glass')
        if i:k.box(x-.018,x+.018,-.162,-.086,2.562,2.947,'steel')
    for s in (-1,1):
        x=mid+s*1.359
        k.box(x-.115,x+.115,0,.108,.03,2.96,'stone')
        k.box(x-.136,x+.136,.0,.152,.0,.22,'basalt')
    k.box(l-.289,r+.289,0,.136,2.96,3.12,'sill')
    k.finish(check=[0,7])
    for s in [-1,1]:
        x=mid+s*1.122;h=2.425
        k=Kit('entry.glazed.%+d'%s,'door',wall=wall,refs=FRONT)
        for a in [.051,1.071]:k.cub(x,.03+a,(h+.022)*.5,.077,.102,h-.022,'joinery')
        for z,b in [(.146,.247),(.987,.115),(2.363,.124)]:k.cub(x,.591,z,.077,.918,b,'joinery')
        k.cub(x,.591,.6,.012,.918,.658,'glass')
        k.cub(x,.591,1.673,.012,.918,1.256,'glass')
        for q in [-1,1]:
            k.cub(x+q*.04,.591,.155,.007,.915,.13,'nickel')
            for z in [.764,1.254]:k.tube((x,1.097,z),(x+q*.135,1.097,z),.018,'nickel',12)
            k.tube((x+q*.135,1.097,.764),(x+q*.135,1.097,1.254),.021,'nickel',12)
        for z in [.27,1.179,2.15]:
            k.tube((x,.036,z),(x,.036,z+.11),.019,'steel')
        k.finish()
    k=Kit('entry.runner','finish',refs=FRONT,walk='both')
    k.box(mid-1.635,mid+1.635,8.416,9.44,0,.008,'awning')
    k.finish()
    sign=labels('entry.oldname',[(ch,7.451,.009,4.48-i*.790,.388,.432,.024,'ink',1) for i,ch in enumerate('通訊樓')],('W',7.52))
    sign['appearance_epoch']='2010-12-01. 文字延续待核'
    # Pawls anchor a scalloped, shallow catenary canvas to the reveal.
    k=Kit('entry.awning','canopy',refs=FRONT,wall=wall)
    k.box(9.387,16.865,.0,.167,4.161,4.322,'case')
    k.tube((9.43,.191,4.226),(16.811,.191,4.226),.085,'awning',14)
    for x in [9.53,16.71]:
        k.box(x-.087,x+.087,0,.201,3.91,4.38,'steel')
        for z in [3.963,4.324]:
            for u in [-.055,.055]:k.tube((x+u,.188,z),(x+u,.219,z),.016,'nickel',6)
        j=[(x,.128,4.027),(x,1.06,3.683),(x,1.68,3.576),(x,2.102,3.384)]
        k.rod(j,.036,'nickel',12)
        k.bar((x,.152,4.117),(x,1.22,3.99),.056,.056,'awning')
        k.bar((x,1.22,3.99),(x,2.103,3.384),.062,.063,'awning')
        k.tube((x-.053,1.22,3.99),(x+.053,1.22,3.99),.058,'nickel',12)
    for j in range(14):
        a=9.397+j*.532;b=a+.532
        k.sweep([[(a,.19+1.94*t,4.28-.864*t-.052*math.sin(math.pi*t)),(b,.19+1.94*t,4.28-.864*t-.052*math.sin(math.pi*t)),
            (b,.19+1.94*t,4.308-.864*t-.052*math.sin(math.pi*t)),(a,.19+1.94*t,4.308-.864*t-.052*math.sin(math.pi*t))]for t in [i/8 for i in range(9)]],'awning')
        k.front([(a,3.419),(b,3.419),(b,3.245),((a+b)/2,3.21),(a,3.245)],2.106,2.133,'awning')
        k.box(a-.005,a+.005,2.105,2.138,3.244,3.415,'door.edge')
    k.tube((9.32,2.093,3.391),(16.94,2.093,3.391),.037,'nickel',14)
    k.box(9.46,16.83,0,.09,3.135,3.575,'range')
    k.box(9.52,16.77,.09,.104,3.16,3.533,'case')
    k.v=[(x,y,z-.216*max(0.,z-3.66))for x,y,z in k.v]
    k.finish()
def indoor(id,axis,p,a,b,z,h,xc=None,w=.98):
    wall=(axis,p+.085) if axis in ('N','E')else(axis,p-.085)
    k=Kit('partition.'+id,'wall',IN,refs=('DESIGN',),wall=wall)
    if xc is None:
        k.box(a,b,-.17,0,z,z+h,'plaster')
        k.finish();return
    l,r=xc-w/2,xc+w/2
    pierced(k,a,b,z,z+h,[(l,r,z,z+2.321)],.17,'plaster','plaster')
    for x,v in [(a,l),(r,b)]:
        if v-x>.10:
            k.box(x,v,.0,.015,z,z+.10,'terra.border')
            k.box(x,v,-.187,-.17,z,z+.10,'terra.border')
    k.finish()
    t=Kit('door.'+id,'door',IN,refs=('DESIGN',),wall=wall)
    for u in [l,r-.053]:
        t.box(u,u+.053,-.171,.001,z,z+2.321,'case')
        t.box(u-.013,u+.066,.001,.026,z,z+2.32,'oak')
    t.box(l+.053,r-.053,-.17,0,z+2.225,z+2.321,'case')
    t.box(l-.015,r+.015,0,.034,z+2.222,z+2.332,'oak')
    # Leaf opens into the room, kept free of the passage.
    for side in [-1.,1.]if w>1.35 else[-1.]:
        pivot=xc+side*(w/2-.069)
        d=(w-.123)*(.5 if w>1.35 else 1.)
        t.box(pivot-.024,pivot+.024,-.148-d,-.145,z+.022,z+1.174,'oak')
        for f in [-.145-.068,-.145-d]:t.box(pivot-.024,pivot+.024,f,f+.068,z+1.174,z+2.079,'oak')
        t.box(pivot-.024,pivot+.024,-.145-d,-.145,z+2.079,z+2.206,'oak')
        t.box(pivot-.009,pivot+.009,-.146-d+.069,-.213,z+1.174,z+2.079,'glass')
        for off in [.241,1.028,1.94]:t.tube((pivot,-.156,z+off),(pivot,-.156,z+off+.094),.015,'brass')
        t.tube((pivot-.075,-.05-d,z+.983),(pivot+.075,-.05-d,z+.983),.015,'nickel',10)
        for off in [-.075,.075]:
            t.tube((pivot+off,-.05-d,z+.983),(pivot+off,.066-d,z+.983),.016,'nickel',10)
    t.finish()
def divisions():
    for level,z,h in [('L1',0.,3.43),('L2',3.62,3.13)]:
        indoor(level+'.west','E',7.52,.30,6.40,z,h,5.08,1.19)
        mid=13.12 if z==0 else 14.36
        indoor(level+'.divide','E',mid,.30,3.83,z,h)
        indoor(level+'.eastwest','E',18.85,.30,3.83,z,h)
        indoor(level+'.centre','N',3.915,7.605,mid-.085,z,h,11.957 if z==0 else 13.18,1.045)
        indoor(level+'.east','N',3.915,mid+.085,18.765,z,h,17.675 if z==0 else 17.73,1.03)
    indoor('L1.lecture','S',6.70,18.85,30.45,0,3.43,20.443,1.75)
    indoor('L1.store','N',0.,19.15,25.415,0,3.43,19.975,1.08)
    indoor('L1.wash','N',0.,25.585,30.45,0,3.43,26.369,1.08)
    indoor('L1.records.divide','E',25.5,-2.88,-.085,0,3.43)
    indoor('L2.read','N',4.07,18.935,26.915,L2,3.13,25.834,1.11)
    indoor('L3.west','N',4.10,19.15,23.315,L3,2.76,22.325,1.10)
    indoor('L3.screen','E',23.40,.30,4.015,L3,2.76)
    indoor('L3.east','N',4.10,23.485,26.915,L3,2.76,25.926,1.04)
    for level,z,h in [('L1',0.,3.43),('L2',L2,3.13),('L3',L3,2.76)]:
        indoor(level+'.stair','E',26.972,.3,4.86,z,h)
    main_entry()

