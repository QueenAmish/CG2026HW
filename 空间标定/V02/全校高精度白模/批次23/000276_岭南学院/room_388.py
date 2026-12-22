"""Habitable spaces in the 388 guest-house conversion."""
from math import cos,pi,sin
from metric_geometry import MeshBuffer
from plan_388 import label


def leg(q,x,y,z,dx,dy,h,r=.023):
    q.tube([(x,y,z+.026),(x+dx,y+dy,z+h)],r,"metal",12)
    q.circle(x,y,z,z+.042,r*1.21,"frame",14)


def chair(x,y,z,sign):
    q=MeshBuffer()
    q.cushion(x,y,z+.431,z+.482,.458,.435,.051,"fabric")
    for k in (-1,1):
        for j in (-1,1):
            leg(q,x+k*.203,y+j*.183,z,-k*.035,-j*.024,.432,.017)
        q.tube([(x+k*.173,y-.180*sign,z+.438),(x+k*.172,y-.225*sign,z+.924)],.023,"metal",12)
    def point(a,b,c): return (x+a,y+sign*c,z+b)
    q.prism([(-.195,.612),(.195,.612),(.211,.66),(.216,.852),(.183,.904),(-.176,.904),(-.213,.876),(-.213,.666)],
            -.239,-.207,"wood_panel",matrix=point,flip=sign<0)
    for j in range(4):
        q.tube([(x-.176,y-.243*sign,z+.663+j*.048),(x+.176,y-.243*sign,z+.688+j*.048)],.012,"linen",9)
    return q


def table(x,y,z,length,depth):
    q=MeshBuffer()
    q.cushion(x,y,z+.723,z+.766,length,depth,.067,"wood_panel")
    q.cushion(x,y,z+.692,z+.723,length-.018,depth-.018,.058,"wood_frame")
    for k in (-1,1):
        for j in (-1,1):
            leg(q,x+k*(length/2-.123),y+j*(depth/2-.122),z,-k*.024,-j*.021,.711,.029)
    for k in (-1,1):
        q.box(x-length/2+.103,x+length/2-.103,y+k*depth*.325-.028,y+k*depth*.325+.028,z+.577,z+.690,"wood_frame")
    return q


def laptop(x,y,z,sign):
    q=MeshBuffer()
    q.cushion(x,y,z,z+.017,.315,.225,.009,"equipment")
    q.box(x-.143,x+.143,y-.071,y+.072,z+.017,z+.023,"frame")
    for i in range(10):
        for j in range(4):
            q.box(x-.133+i*.026,x-.114+i*.026,y-.066+j*.032,y-.048+j*.032,z+.023,z+.027,"linen")
    q.box(x-.041,x+.042,y+.072,y+.107,z+.018,z+.022,"metal")
    def axes(a,b,c):
        return x+a,y+sign*(.091+b*.257+c),z+.018+b*.966
    q.prism([(-.153,0),(.153,0),(.153,.204),(-.153,.204)],-.005,.004,"frame",matrix=axes,flip=sign<0)
    q.prism([(-.141,.014),(.141,.014),(.141,.192),(-.141,.192)],-.006,-.004,"glass_light",matrix=axes,flip=sign<0)
    return q


def cabinet(x,y,z,width,depth,height,display=False):
    q=MeshBuffer()
    q.cushion(x,y,z+.03,z+.087,width-.038,depth-.033,.022,"wood_frame")
    for k in (-1,1):
        q.box(x+k*width*.5-(.03 if k>0 else 0),x+k*width*.5+(.03 if k<0 else 0),
              y-depth*.5,y+depth*.5,z+.086,z+height-.035,"wood_panel")
    q.box(x-width*.5,x+width*.5,y-depth*.5,y-depth*.5+.047,z+.083,z+height,"wood_frame")
    for j in range(5):
        h=z+.089+(height-.09)*j/4
        q.cushion(x,y,h,h+.032,width-.033,depth,.019,"wood_panel")
        if j<4 and display:
            for i in range(max(1,int(width/.127))):
                a=x-width/2+.057+.116*i
                if a+.071>x+width*.5: break
                e=.212+.078*((i*3+j)%5)/4
                q.box(a,a+.061,y-.084,y+.054,h+.041,h+e,"panelling" if i%3 else "fabric_shadow")
                q.box(a+.009,a+.051,y+.054,y+.061,h+.059,h+e-.016,"linen")
    return q


def furnish(b,n,record,name,use,rect,z,source):
    a,c,l,r=rect
    cx,cy=(a+c)/2,(l+r)/2
    seq=0
    def fixture(title,q):
        nonlocal seq
        seq+=1
        return b.emit(f"{record}-fixture-{seq:03d}",title,q,"fixture",(source,),"inferred",label(n),"obstacle",record)

    if use in {"meeting","seminar"}:
        span=min(4.12,c-a-1.02)
        for j in range(1 if use=="meeting" else 2):
            x=cx-.22
            y=cy if use=="meeting" else l+.78+j*1.36
            depth=1.08 if use=="meeting" else .56
            fixture("388 solid frame seminar table",table(x,y,z,span,depth))
            seats=max(2,int(span/.73))
            for i in range(seats):
                xx=x+(i-(seats-1)/2)*.718
                fixture("388 chair, upholstered seat, curved legs and back panel",chair(xx,y-depth*.5-.302,z,1))
                if use=="meeting":
                    fixture("388 meeting chair facing centre",chair(xx,y+depth*.5+.317,z,-1))
                if i%2==0:
                    fixture("388 laptop with recessed keyboard and hinge",laptop(xx,y,z+.766,1))
                else:
                    q=MeshBuffer();q.cushion(xx,y,z+.768,z+.785,.23,.28,.016,"linen")
                    q.tube([(xx+.142,y-.06,z+.797),(xx+.127,y+.063,z+.797)],.006,"equipment",10)
                    fixture("388 seminar notes and pen",q)
        if n==1:
            fixture("388 speaker base and top",table(3.93,4.18,z,.67,.62))
            q=MeshBuffer()
            q.box(2.71,5.16,4.57,4.665,z+1.015,z+2.33,"frame")
            q.box(2.76,5.11,4.548,4.57,z+1.066,z+2.276,"glass_light")
            q.box(3.48,4.34,4.66,4.72,z+1.17,z+1.26,"metal")
            q.box(3.48,4.34,4.66,4.72,z+2.04,z+2.14,"metal")
            fixture("388 seminar monitor and two wall mounting rails",q)
    elif use=="office":
        for k in (1,-1):
            x,y=cx+k*min(1.47,(c-a)*.28),l+.88
            fixture("388 office desk and apron",table(x,y,z,min(1.52,(c-a)*.39),.63))
            fixture("388 desk chair",chair(x,y+.475,z,-1))
            fixture("388 office-work monitor and keyboard",laptop(x+.21,y,z+.766,-1))
            fixture("388 open cabinet and books",cabinet(x,r-.22,z,.76,.39,1.86,True))
    elif use=="archive":
        for k in (1,-1):
            fixture("388 spaced archive shelves and volumes",cabinet(cx+k*(c-a)*.22,r-.29 if n==1 else l+.26,z,min((c-a)*.4,2.25),.43,2.05,True))
        fixture("388 horizontal document bench",table(cx,l+.87,z,min(2,(c-a)*.61),.64))
    elif use=="reception":
        fixture("388 narrow reception desk",table(a+.94,r-.45,z,1.64,.52))
        fixture("388 waiting bench with broad armrests",chair(a+1.72,cy,z,1))
        for i in range(2):
            fixture("388 visitor seat",chair(c-.56-i*.72,r-.41,z,-1))
        q=MeshBuffer()
        q.cushion(cx-.15,cy,z+.437,z+.489,1.14,.54,.085,"wood_panel")
        for k in (-1,1):
            for j in (-1,1):
                leg(q,cx-.15+k*.421,cy+j*.201,z,-k*.016,-j*.018,.438,.023)
        q.circle(cx+.08,cy,z+.493,z+.519,.097,"ceramic",28)
        fixture("388 visitor tea table and ceramic tray",q)
    elif use=="wash":
        q=MeshBuffer()
        x,y=a+.46,l+.47
        q.lathe(x,y,[(z,.152),(z+.18,.11),(z+.61,.128),(z+.698,.226),(z+.758,.249),(z+.77,.199),(z+.683,.132),(z+.666,.045)],"ceramic",42)
        q.tube([(x,y-.18,z+.753),(x,y-.18,z+.887),(x,y-.09,z+.906),(x,y-.047,z+.86)],.014,"metal",13)
        fixture("388 wash basin with recessed bowl and bent faucet",q)
        q=MeshBuffer()
        x,y=c-.44,l+.58
        q.lathe(x,y,[(z,.125),(z+.139,.132),(z+.246,.153),(z+.325,.207),(z+.398,.206),(z+.413,.158),
          (z+.300,.125),(z+.236,.058),(z+.222,.034)],"ceramic",42)
        q.cushion(x,y-.233,z+.25,z+.684,.328,.181,.058,"ceramic")
        q.circle(x,y-.25,z+.685,z+.708,.018,"metal",16)
        fixture("388 service WC with bowl, cistern and flush control",q)
    else:
        raise ValueError(use)
