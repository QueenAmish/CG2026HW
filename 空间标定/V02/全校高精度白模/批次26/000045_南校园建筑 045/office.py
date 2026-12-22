"""Editable individual furniture pieces for the 346 allocation. One room id is attached to each occupied component."""
from position import *
from cad import Kit,IN,OUT,instance
import math,random
def piece(id,room,kind='furniture',refs=('DESIGN','OCE')):
    return Kit(room+'.'+id,kind,IN,room,walk='obstacle',refs=refs)
def chair(k,x,y,ang=0.,z=0.,cloth='fabric'):
    co,si=math.cos(ang),math.sin(ang)
    def q(a,b,h):return [x+a*co-b*si,y+b*co+a*si,z+h]
    for u in [-.207,.207]:
        for v in [-.18,.18]:
            k.tube(q(u,v,0),q(.873*u,.83*v,.408),.019,'steel',8)
            k.tube(q(u,v,0),q(.98*u,.98*v,.03),.022,'ink',8)
        k.bar(q(u,-.19,.372),q(u,-.25,.824),.022,.031,'steel')
    for v in [-.153,.153]:k.bar(q(-.2,v,.395),q(.2,v,.395),.026,.034,'steel')
    k.prism([q(a,b,.408)for a,b in [(-.237,-.22),(.237,-.22),(.237,.190),(.194,.222),(-.196,.222),(-.237,.190)]],(0,0,.058),cloth)
    k.prism([q(a,b,h)for a,b,h in [(-.241,-.19,.557),(.241,-.19,.557),(.241,-.227,.819),(.191,-.23,.862),(-.198,-.23,.862),(-.241,-.227,.819)]],(si*.047,-co*.047,.004),cloth)
def desk(id,room,x,y,z,theta=0.,width=1.48):
    k=piece(id,room)
    n=.5*width
    k.box(-n,n,-.353,.353,.702,.749,'beech')
    k.box(-n+.033,n-.033,.278,.308,.257,.702,'oak')
    for side in (-1,1):
        k.box(side*(n-.068)-.021,side*(n-.068)+.021,-.29,.307,.029,.702,'oak')
        k.box(side*(n-.068)-.034,side*(n-.068)+.034,-.319,.319,0,.029,'steel')
    k.box(n-.469,n-.104,-.278,.258,.087,.694,'case')
    for i in range(3):
        k.box(n-.46,n-.111,-.298,-.278,.095+.2*i,.289+.2*i,'oak')
        k.cub(n-.285,-.312,.228+.2*i,.116,.029,.021,'nickel')
    k.cub(-.117,.151,.763,.271,.153,.028,'steel')
    k.cub(-.117,.168,.889,.065,.058,.26,'steel')
    k.box(-.39,.156,.106,.162,.869,1.179,'ink')
    k.box(-.383,.149,.101,.106,.899,1.169,'display')
    k.cub(-.102,-.12,.758,.443,.152,.018,'ink')
    for i in range(4):
        for j in range(11):k.cub(-.293+.038*j,-.165+.03*i,.772,.034,.025,.010,'steel')
    k.cub(.258,-.106,.763,.063,.092,.028,'panel')
    for i in range(3):
        u=-n+.146+.015*i
        k.cub(u,-.045,.768+.037*i,.218,.296,.037,['paper.blue','enamel','case'][i])
        k.cub(u,-.197,.768+.037*i,.202,.009,.027,'canvas')
    k.tube((n-.204,.116,.749),(n-.204,.116,.89),.053,'panel')
    for j in (-1,0,1):k.tube((n-.204+j*.021,.115,.889),(n-.193+j*.026,.107,.972+.013*j),.005,'ink',6)
    chair(k,-.079,-.719)
    k.finish((x,y,z),rotation=theta)
def case(id,room,x,y,z,width,theta=0.,rows=4,glass=False,files=False):
    k=piece(id,room)
    n=width/2;high=.066+.369*rows
    k.box(-n,n,-.206,.206,0,.068,'case')
    k.box(-n,n,.162,.191,.068,high,'case')
    k.box(-n-.021,n+.021,-.224,.222,high,high+.034,'oak')
    segs=math.ceil(width/1.13)
    for j in range(segs+1):
        t=-n+j*width/segs;k.box(t-.016,t+.016,-.206,.17,.068,high,'oak')
    rng=random.Random(room+id)
    for j in range(segs):
        l=-n+j*width/segs+.016;r=-n+(j+1)*width/segs-.016
        for u in range(rows):
            t=.068+.369*u
            if u:k.box(l,r,-.203,.157,t-.024,t,'oak')
            if files:
                k.box(l+.005,r-.005,-.224,-.195,t+.005,t+.335,'panel')
                k.cub((l+r)/2,-.239,t+.254,.148,.03,.024,'nickel')
                k.cub((l+r)/2,-.228,t+.139,.19,.008,.063,'trim')
            else:
                a=l+.02
                while a<r-.097:
                    size=rng.uniform(.048,.093);h=rng.uniform(.237,.324);depth=rng.uniform(-.172,-.106)
                    co=rng.choice(['case','paper.blue','enamel','jade','canvas','awning','lead','panel'])
                    k.box(a,a+size,depth,.149,t,t+h,co)
                    k.box(a+.008,a+size-.008,depth-.002,depth,t+.056,t+.073,'trim')
                    a+=size+.007
        if glass:
            k.box(l+.017,r-.017,-.222,-.215,.104,high-.052,'glass')
            for c in (l+.011,r-.011):k.cub(c,-.215,(high+.074)*.5,.021,.027,high-.074,'case')
            k.cub(r-.059,-.235,.886,.016,.036,.181,'brass')
    k.finish((x,y,z),rotation=theta)
def bench(id,room,x,y,z,theta=0.,num=3):
    k=piece(id,room)
    w=num*.545
    k.cub(0,0,.335,w,.059,.069,'nickel')
    for t in [-w*.41,w*.41]:
        k.cub(t,0,.024,.074,.64,.048,'steel')
        k.cub(t,0,.19,.053,.071,.284,'steel')
    for i in range(num):
        t=-w/2+.545*(i+.5)
        k.cub(t,0,.378,.059,.453,.059,'steel');k.cub(t,0,.442,.503,.481,.069,'fabric')
        k.bar((t,-.215,.334),(t,-.278,.894),.026,.037,'steel',up=(1,0,0))
        k.cub(t,-.254,.693,.50,.064,.341,'fabric')
    for side in [-1.,1.]:
        u=side*w*.5
        k.elbow([(u,.0,.33),(u,-.101,.423),(u,-.142,.68),(u,.16,.68),(u,.153,.378),(u,.0,.33)],.017,'nickel',(1,0,0),12)
    k.finish((x,y,z),rotation=theta)
def lowtable(id,room,x,y,z,width=1.74,d=.85):
    k=piece(id,room)
    k.cub(0,0,.456,width,d,.054,'oak')
    for s in (-1.,1.):
        a=s*(width/2-.217)
        k.cub(a,0,.215,.058,d-.144,.43,'case')
    for i in range(3):
        k.cub(.24+i*.014,.004,.50+i*.034,.241,.306,.034,['canvas','paper.blue','enamel'][i])
    k.finish((x,y,z))
def conf(room,x,y,z,width,d,n,tag):
    k=piece(tag,room)
    k.cub(0,0,.740,width,d,.068,'oak')
    k.cub(0,0,.780,width-.146,.176,.012,'case')
    for t in (-.312,.312):
        k.cub(width*t,0,.059,.442,d*.74,.118,'case')
        k.cub(width*t,0,.397,.244,d*.573,.638,'oak')
    for i in range(n):
        p=(i-(n-1)*.5)*width/n
        for s in [-1,1]:
            k.cub(p,s*(d*.342),.785,.217,.253,.023,'canvas')
            k.cub(p+.141,s*(d*.342),.786,.009,.16,.012,'ink')
            chair(k,p,s*(.5*d+.363),math.pi if s>0 else 0)
        k.cub(p,0,.787,.118,.113,.021,'steel')
        k.rod([(p,0,.795),(p,0,.906),(p-.071,0,.957)],.009,'steel',8)
    k.finish((x,y,z))
def waiting_desk(room):
    k=piece('counter',room)
    k.box(8.0,10.585,6.731,7.279,.02,.992,'oak')
    k.box(7.961,10.623,6.666,7.33,.992,1.047,'sill')
    k.box(8.05,10.525,6.645,6.666,.14,.842,'case')
    for j in range(19):k.cub(8.121+.128*j,6.626,.49,.043,.038,.684,'beech')
    k.box(8.05,10.545,6.789,7.205,0,.042,'steel')
    k.cub(9.12,7.005,1.067,.347,.18,.04,'joinery')
    k.cub(9.12,7.06,1.145,.055,.059,.122,'steel')
    k.cub(9.12,7.023,1.355,.51,.06,.317,'ink')
    k.cub(9.12,7.057,1.355,.47,.008,.276,'display')
    k.cub(10.11,6.913,1.068,.264,.253,.042,'paper.blue')
    k.cub(10.02,7.10,1.119,.052,.063,.144,'nickel')
    k.cub(10.02,7.084,1.244,.315,.051,.136,'enamel')
    chair(k,9.13,7.647,math.pi)
    k.finish()
def wc(room):
    k=piece('ceramic',room,'equipment')
    for y in (-.755,-2.113):
        k.cub(30.243,y,.46,.285,.421,.92,'panel')
        k.cub(30.244,y,.926,.297,.437,.033,'trim')
        k.tube((29.91,y,0),(29.91,y,.39),.164,'trim',16,.206)
        k.ring((29.91,y,.39),(29.91,y,.439),.229,.153,'panel',24)
        k.cub(29.652,y,.201,.098,.115,.403,'trim')
        k.cub(29.712,y,.412,.336,.27,.056,'panel')
    k.cub(29.553,-1.445,1.138,1.81,.079,2.048,'dado')
    for y in [-2.744,-1.445,-.203]:
        k.cub(28.73,y,1.11,.096,.14,2.218,'panel')
        k.cub(28.757,y,.044,.161,.201,.088,'steel')
    k.cub(28.749,-1.465,2.197,.153,2.735,.116,'nickel')
    for y in (-2.698,-1.375):
        k.cub(29.184,y+.095,1.095,.936,.055,1.877,'dado')
        k.tube((29.534,y+.062,1.087),(29.534,y+.17,1.087),.039,'nickel')
    k.cub(26.89,-2.575,.83,2.437,.583,.136,'sill')
    k.cub(26.886,-2.745,.381,2.18,.177,.762,'panel')
    k.cub(26.361,-2.833,1.53,.91,.038,.924,'glass')
    k.cub(27.457,-2.833,1.53,.91,.038,.924,'glass')
    for xx in [26.361,27.457]:
        k.ring((xx,-2.517,.897),(xx,-2.517,1.006),.197,.156,'trim',22)
        k.elbow([(xx,-2.765,.892),(xx,-2.765,1.149),(xx,-2.59,1.149),(xx,-2.59,1.103)],.014,'nickel',(1,0,0),10)
        k.cub(xx,-2.868,1.533,.96,.03,.987,'steel')
    k.finish()
def electrical(room):
    k=piece('tallcases',room,'equipment')
    for j,y in enumerate([1.03,1.994,2.959]):
        k.cub(24.082,y,.056,.781,.769,.112,'steel')
        k.cub(24.082,y,1.083,.786,.795,1.946,'joinery')
        k.cub(24.481,y,1.073,.024,.697,1.804,'ink')
        for i in range(13):
            h=.267+.117*i
            k.cub(24.513,y,h,.041,.65,.089,'steel')
            k.cub(24.537,y-.221,h,.008,.134,.032,'panel')
            k.cub(24.537,y+.187,h,.011,.085,.018,'safety')
    k.finish((0,0,L3))
def lecture(room):
    z=0.
    proto=None
    for r in range(7):
        x=27.371-r*.922
        for s in (-1,1):
            for j in range(3):
                y=10.099+s*(.862+.576*j)
                tag='aud.%02d.%+d.%d'%(r+1,s,j+1)
                if proto is None:
                    k=piece(tag,room,'furniture',('HALL21','DESIGN'))
                    for t in (-.227,.227):
                        k.cub(0,t,.018,.431,.063,.036,'steel')
                        k.bar((-.039,t,.036),(-.15,t,.791),.041,.041,'steel')
                        k.cub(.035,t,.383,.393,.039,.034,'steel')
                        k.bar((.185,t,.033),(.185,t,.641),.034,.034,'steel')
                        k.cub(.014,t,.637,.423,.066,.056,'beech')
                    k.cub(.019,0,.439,.463,.451,.084,'awning')
                    k.prism([(-.166,-.227,.526),(-.123,-.227,.526),(-.185,-.227,.914),(-.214,-.227,.947),(-.257,-.227,.912),(-.255,-.227,.806)],(0,.454,0),'awning')
                    k.cub(-.20,.0,.738,.028,.404,.281,'case')
                    k.cub(.216,-.222,.68,.057,.057,.123,'nickel')
                    k.cub(.248,-.046,.75,.223,.429,.03,'beech')
                    k.finish((x,y,0.));proto=k.name
                else:instance(proto,room+'.'+tag,(x,y,0.),fix=room)
    k=Kit('hall.dais','stage',IN,room,walk='both',refs=('HALL21','DESIGN'))
    k.box(28.86,30.45,7.749,12.527,.0,.129,'case')
    k.box(28.816,30.45,7.734,12.542,.129,.158,'oak')
    k.finish()
    k=piece('speaker',room,'equipment',('HALL21','DESIGN'))
    k.cub(29.195,9.253,.217,.501,.767,.119,'case')
    k.cub(29.168,9.253,.745,.368,.654,1.018,'oak')
    k.cub(29.18,9.253,1.266,.554,.846,.065,'beech')
    k.rod([(29.105,9.552,1.295),(29.105,9.552,1.488),(29.355,9.47,1.597)],.011,'ink')
    k.tube((29.329,9.476,1.581),(29.414,9.456,1.627),.025,'steel',10)
    k.cub(29.18,9.205,1.328,.19,.314,.051,'steel')
    k.cub(29.21,9.204,1.421,.031,.071,.165,'steel')
    k.cub(29.16,9.205,1.56,.053,.401,.265,'ink')
    k.cub(29.189,9.204,1.561,.004,.377,.223,'display')
    k.cub(30.399,10.143,1.874,.102,3.456,1.952,'case')
    k.cub(30.329,10.143,1.874,.037,3.382,1.884,'board')
    k.cub(30.219,10.143,2.936,.132,2.939,.137,'panel')
    k.cub(30.314,10.143,2.99,.285,2.84,.087,'steel')
    k.cub(30.194,10.143,2.112,.014,2.839,1.54,'canvas')
    k.tube((30.194,8.716,1.343),(30.194,11.569,1.343),.029,'steel')
    k.cub(25.1,10.14,3.416,.206,.182,.028,'steel')
    k.tube((25.10,10.14,3.116),(25.1,10.14,3.412),.027,'nickel')
    k.cub(25.10,10.14,3.046,.33,.412,.157,'panel')
    k.tube((25.263,10.14,3.046),(25.293,10.14,3.046),.064,'display',16)
    for u in [8.167,12.133]:
        k.cub(30.369,u,2.576,.163,.106,.081,'steel')
        k.cub(30.204,u,2.50,.22,.276,.407,'ink')
        k.tube((30.081,u,2.501),(30.095,u,2.501),.102,'steel',16)
    k.finish()

