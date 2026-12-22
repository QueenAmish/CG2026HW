from kit197 import *
def bag(P,x,y,z,cloth):
 # Pleated canvas, piping, handles, adjustable cross strap and front pocket.
 p=V((x,y,z));c='皮'if cloth=='帆布'else '革'
 def b(a,v,h):return p+V((a,v,h))
 def rim(h,w,d,fold,corner):
    q=[]
    for j in range(72):
        a=tau*j/72;u=cos(a);v=sin(a);sx=1 if u>=0 else -1;sy=1 if v>=0 else -1
        q.append(b(w*sx*abs(u)**.42+.008*h/.31,sy*d*(abs(v)**.45)*(1-.09*sin(6*a+2*h)**2)-.011*fold*sin(5*a),h+corner*.014*cos(2*a)))
    return q
 rows=[rim(*args)for args in [(-.0008,.157,.067,0,0),(.003,.163,.070,0,0),(.015,.181,.087,0,0),(.133,.18,.087,.61,0),(.237,.182,.073,.8,.44),(.286,.191,.060,1,1),(.293,.19,.059,1,1)]]
 edge=len(P.verts)
 P.loft(rows,cloth,True,False)
 P.face(list(range(edge,edge+len(rows[0])))[::-1],c)
 P.tube(rows[-1],.0034,c,8,True)
 inner=[b(.006+(v.x-x-.006)*.96,(v.y-y)*.95,v.z-z-.003)for v in rows[-1]]
 for i in range(len(inner)):
    j=(i+1)%len(inner)
    P.face([P.poly(v)for v in [rows[-1][i],rows[-1][j],inner[j],inner[i]]],c)
 P.loft([inner,[b(.006+(v.x-x-.006)*.76,(v.y-y)*.79,.044)for v in inner]],'车座',True,False)
 P.box(b(0,0,.041),(.294,.129,.008),'车座',r=.021)
 # A tucked notebook projects past one end.
 P.box(b(-.042,0,.188),(.171,.029,.277),'书脊',basis(.07,0,-.09),.003)
 P.box(b(-.042,.002,.192),(.162,.024,.274),'纸',basis(.07,0,-.09),.002)
 for j in [-1,1]:
    P.tube([row[9 if j==1 else 45]for row in rows],.0026,c,6)
 for e in [-1,1]:
    for f in [-1,1]:
        P.box(b(.093*f,.078*e,.213),(.025,.009,.098),c,basis(0,e*.17),.002)
        P.rod(b(.093*f,.075*e,.221),b(.093*f,.088*e,.221),.004,'铜')
    P.tube(curve(b(-.093,e*.074,.251),b(-.117,.107*e,.477),b(.134,.091*e,.511),b(.093,e*.074,.251),30),.009,c,13)
 P.box(b(0,-.089,.119),(.203,.016,.115),cloth,r=.006)
 P.box(b(0,-.101,.161),(.21,.014,.042),'青布'if cloth=='帆布'else '烟蓝',r=.005)
 P.box(b(.007,-.11,.141),(.046,.007,.038),c,r=.003);P.rod(b(.007,-.11,.139),b(.007,-.117,.139),.005,'铜')
 for i in range(19):
    a=(i-9)*.0103;P.rod(b(a,-.098,.073),b(a+.0063,-.098,.073),.00068,'米白',5)
 for a in [-.175,.175]:P.ring(b(a,-.016,.236),.022,.003,'铜',(1,0,0))
 P.test(x,y,0,'袋底')
def book(P,x,y):
 # Separate signatures, turned page and a cotton marker hanging from the gutter.
 a=-.113;R=basis(a);pt=lambda u,v,h:V((x,y,0))+R@V((u,v,h))
 P.box(pt(0,0,.003),(.345,.24,.006),'书脊',R,.003);P.test(x,y,0,'书脊')
 for e in (-1,1):
    for j in range(7):
        P.box(pt(e*.083,0,.0069+j*.00168),(.158,.229,.0017),'旧白'if j in (1,4)else '纸',R,.0008)
    def surf(u,v):return pt(e*(.001+.162*u),.114*v,.018+.013*sin(pi*u)**.76+.002*u*v+.004*abs(v)**6*(u**3))
    prev=None
    for j in range(33):
        row=[P.poly(surf(j/32,i/8-1))for i in range(17)]
        if prev:P.bridge(prev,row,'纸',True,False)
        prev=row
    for j in range(20):
        if j in (3,15):continue
        y0=.795-j*.0825;u1=.85 if j not in (2,14,19)else .57
        P.tube([surf(u,y0)+V((0,0,.00042))for u in np.linspace(.129,u1,14)],.00059 if j else .0012,'灰线'if j else'栗',5)
    for j in range(2):
        a0=surf(.72+j*.02,.92);P.rod(a0,a0+V((.004,0,0)),.00073,'字')
 P.tube([pt(.001,.094,.021),pt(.001,-.07,.021),pt(-.004,-.114,.02),pt(-.015,-.125,.004),pt(-.018,-.148,.0017)],.0025,'枣红',8)
 P.rod(pt(.046,-.081,.036),pt(.132,.046,.034),.0043,'米黄',8)
 P.rod(pt(.107,.01,.035),pt(.136,.052,.034),.0047,'墨绿',9)
def flask(P,x,y):
 p=(x,y,.0004)
 P.lathe(p,[(0,.028),(.002,.032),(.011,.035),(.176,.035),(.194,.032),(.197,.03)],'珐琅',48)
 P.lathe(p,[(.19,.031),(.191,.034),(.203,.034),(.208,.031)],'银',42)
 P.lathe(p,[(.205,.033),(.24,.033),(.247,.031),(.248,.026)],'栗',36)
 P.ring((x,y,.018),.0349,.0008,'铜');P.test(x,y,.0004,'杯底')
def umbrella(P,x,y):
 # Rib tips and folded alternating fabric ridges. Handle has one continuous crook.
 p=lambda u,v,w:V((x+u,y+v,w));L=.529
 rows=[]
 for u,r in [(0,.007),(.035,.01),(.128,.028),(.352,.037),(.385,.028),(.462,.041),(L,.038)]:
    row=[]
    for j in range(64):
        a=tau*j/64;f=r*(.865+.14*sin(8*a+u*5))
        row.append(p(u+.004*sin(8*a)*u/L,f*cos(a),.013+u*.055+f*sin(a)))
    rows.append(row)
 floorheight=min(pt.z for row in rows for pt in row)
 rows=[[V(q)-V((0,0,floorheight))for q in row] for row in rows]
 P.loft(rows,'青布',True)
 for j in range(0,64,8):
    P.tube([row[j]for row in rows],.0016,'藏青',6)
 for j in range(2):
    P.tube([V(v).lerp(V(w),.58+j*.2)for v,w in zip(rows[-2],rows[-1])],.0014,'米白',6,True)
 P.lathe(p(.355,0,.036),[(0,.0365),(.006,.036),(.041,.035)],'皮',32,(1,0,0))
 P.rod(p(-.034,0,.013),p(.024,0,.013),.006,'银')
 P.tube([p(.526,0,.043),p(.594,0,.044)]+[p(.596+.047*sin(a),-.047+.047*cos(a),.044)for a in np.linspace(0,pi*1.06,24)]+[p(.551,-.092,.043)],.012,'革',15)
 P.test(x+.364,y,.0,'收伞绑带')
def hat(P,x,y):
 # Soft cotton brim with irregular overhang, stitched channels and six crown gores.
 def ring(rx,ry,z,warp=0):
    def q(a):
        s=1+.014*sin(6*a)+.009*cos(3*a)
        return (x+rx*s*cos(a),y+ry*s*sin(a),z+warp*(.52*sin(3*a)+.41*cos(a)+.25*cos(6*a)))
    return [q(j*tau/96)for j in range(96)]
 rows=[ring(.181,.158,.010,.009),ring(.18,.157,.014,.009),ring(.145,.127,.030,.007),ring(.108,.094,.052,.003),ring(.105,.092,.077,.002),ring(.101,.084,.119,.002),ring(.091,.078,.135,.003),ring(.075,.061,.143,.003),ring(.047,.039,.142,.003),ring(.008,.008,.139)]
 P.loft(rows,'帆布',True,False)
 P.tube(rows[0],.003,'革',8,True)
 for f in (.19,.43,.69,.9):
    P.tube([V(a).lerp(V(b),f)+V((0,0,.0008))for a,b in zip(rows[1],rows[2])],.0007,'灰线',5,True)
 P.loft([ring(.109,.095,.053,.003),ring(.106,.093,.074,.002)],'藏青',True,False)
 for n in range(0,96,16):P.tube([row[n]for row in rows[4:]],.0011,'帆布')
 P.rod((x,y,.136),(x,y,.147),.009,'革')
 P.test(x-.157,y-.079,0,'帽檐')
def study(env):
 # The slats have a small tilt. Fit the plane to the five saved seat slats in survey197.
 for j,(item,title,x,y,z,a)in enumerate([('R01','长凳上的书页','134.916536',92.517231,21.3225,2.97299),('R02','林间长凳与折伞','121.490332',-81.374362,20.7803,2.95019)]):
    P=Kit(env,item,title,'lib',float(x),y,a,'阅读与雨具','reading',z)
    P.R=P.R@basis(0,-.024,0)
    if j==0:
        bag(P,-.444,.054,0,'帆布');P.end('帆布手袋与随身册')
        book(P,.041,-.035);P.end('摊开的书与铅笔')
        flask(P,.453,.034);P.end('随行杯')
    else:
        hat(P,.324,.009);P.end('软檐布帽')
        umbrella(P,-.586,.052);P.end('收拢的伞')
    P.finish()
