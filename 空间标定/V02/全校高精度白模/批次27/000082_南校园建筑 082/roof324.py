"""The paired straight gables, open chimney caps, lower tiled eaves and west return of Bradley House."""
from position import *
from cad import Kit,IN,OUT
import math,random
SRC=('PHOTO','G20','DESIGN')
EAVE=6.548;PEAK=9.347
def north(y):return PEAK-(PEAK-EAVE)*y/4.956
def south(y):return PEAK+(PEAK-EAVE)*y/4.774
def wing(y):return 4.977-(4.977-3.658)*abs(y)/2.329
def plane(id,x0,x1,y0,y1,z0,z1,t=.129,tiles_x=None):
    k=Kit('roof.'+id,'roof',refs=SRC,state='photo_estimated')
    p=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z1),(x0,y1,z1)]
    k.prism(p,(0,0,-t),'roof.bed')
    k.finish(check=[0,2])
    nc=max(1,round((x1-x0)/.205));nr=max(1,round(math.dist((y0,z0),(y1,z1))/.281))
    if tiles_x is None:tiles_x=[x0+(x1-x0)*i/nc for i in range(nc+1)]
    nc=len(tiles_x)-1
    tile=Kit('pantiles.'+id,'roof_tile',refs=SRC)
    rng=random.Random(id)
    for i in range(nc):
        for j in range(nr):
            rings=[]
            for m,lip in [(.002,.012),(.998,.0)]:
                q=(j+m)/nr;y=y0+(y1-y0)*q;z=z0+(z1-z0)*q
                section=[(0.,0.),(0.,.071),(.114,.063),(.211,.04),(.266,.026),(.437,.018),(.615,.02),(.756,.033),(.838,.055),(.925,.069),(1.,.071),(1.,0)]
                rings.append([(tiles_x[i]+(tiles_x[i+1]-tiles_x[i])*(.004+u*.992),y,z+h+(lip if h else 0))for u,h in section])
            tile.sweep(rings,'roof.%d'%rng.randrange(5))
    tile.finish(attrs={'tile_count':nc*nr,'runs':nc,'courses':nr})
def stepped_gable(tag,x0,x1,base,panels,face):
    k=Kit('gable.'+tag,'wall',refs=SRC)
    for a,b,h1,h2 in panels:
        k.side([(a,base),(b,base),(b,h2),(a,h1)],x0,x1,'brick.silk')
    k.finish()
    k=Kit('gable.bond.'+tag,'masonry',refs=SRC)
    rng=random.Random(tag)
    for a,b,ha,hb in panels:
        num=max(1,int((max(ha,hb)-base)/.078))
        for j in range(num):
            z=base+j*.078+.003;h=z+.071
            t=(h-ha)/(hb-ha) if abs(hb-ha)>.00001 else .0
            l,r=(max(a,a+(b-a)*t),b)if hb>ha else (a,min(b,a+(b-a)*t))
            if r-l<.023:continue
            u=a-j%2*.119
            while u<r:
                x=max(l,u)+.0034;y=min(r,u+.239)-.0034
                if y-x>.014:
                    material='brick.'+str(rng.choice([0,1,2,3,1,2,0]))
                    if face<0:k.box(x0-.011,x0,x,y,z,h,material)
                    else:k.box(x1,x1+.011,x,y,z,h,material)
                u+=.239
    k.finish()
def verge(id,x0,x1,y0,z0,y1,z1):
    k=Kit('parge.'+id,'trim',refs=SRC)
    k.side([(y0,z0-.11),(y1,z1-.11),(y1,z1+.028),(y0,z0+.028)],x0,x1,'brick.ground')
    k.side([(y0,z0+.028),(y1,z1+.028),(y1,z1+.088),(y0,z0+.088)],x0-.016,x1+.016,'stone')
    k.finish()
def stack(sign):
    x=(CH+7.448)*.5*sign;y=(CH_S+CH_N)*.5
    k=Kit('flue.'+str(sign),'chimney',refs=SRC)
    x0,x1=sorted([CH*sign,7.448*sign]);a=CH_S;b=CH_N
    # Lined chimney, with two hearth throats connected to a through flue.
    def core(u,v,l,r,lo,hi,m='brick.silk'):
        k.box(u*sign,v*sign,l,r,lo,hi,m)
    if sign>0:core(X,7.448,a,b,-.415,0.,'brick.ground')
    else:core(X,7.448,a,-.81,-.415,0.,'brick.ground')
    for l,r in [(a,a+.2015),(b-.2015,b)]:core(CH,7.448,l,r,0.,9.568)
    core(7.277,7.448,a+.2015,b-.2015,0.,9.568,'brick.dark')
    for lo,hi in [(0.,.432),(.791,F2+.432),(F2+.791,9.568)]:
        core(CH,CH+.145,a+.2015,b-.2015,lo,hi,'brick.dark')
    # Corbelled head blocks return around the channel below an open rain cap.
    for i in range(116):
        z=.04+.0817*i
        for t in [0,1]:
            left=a+t*(b-a)*.5
            v=7.448*sign
            k.box(v,v+sign*.0105,left+.004,left+(b-a)*.5-.004,z,z+.075,'brick.'+str((i+t)%3))
    for px,py,lo,hi,m in [(.058,.042,9.568,9.632,'brick.dark'),(.091,.075,9.632,9.704,'sill'),(.051,.035,9.704,9.802,'brick.silk')]:
        for s in (-1,1):
            k.box(x+s*.14,x+s*((x1-x0)*.5+px),a-py,b+py,lo,hi,m)
            k.box(x-.14,x+.14,y+s*.311,y+s*((b-a)*.5+py),lo,hi,m)
    for sx in (-1,1):
        for sy in (-1,1):k.cub(x+.264*sx,y+.421*sy,9.944,.158,.147,.284,'brick.dark')
    k.box(x0-.097,x1+.097,a-.086,b+.086,10.086,10.151,'stone')
    k.box(x0-.117,x1+.117,a-.106,b+.106,10.151,10.214,'roof.bed')
    k.box(x0-.039,x1+.039,a-.058,b+.058,10.214,10.252,'roof.1')
    k.finish(check=[0,-1])
    k=Kit('apron.flue.'+str(sign),'flashing',refs=SRC)
    x=CH*sign
    k.side([(a,south(a)+.063),(b,PEAK+.063),(b,PEAK+.126),(a,south(a)+.126)],x-sign*.123,x,'iron')
    k.box(CH*sign,7.055*sign,a-.045,a,south(a)-.07,south(a)+.167,'iron')
    k.box(CH*sign,7.055*sign,b,b+.054,PEAK-.091,PEAK+.13,'iron')
    k.finish()
def crown(id,x0,x1,y,z,r):
    k=Kit('crest.'+id,'roof_ridge',refs=SRC)
    k.box(x0,x1,y-r*1.42,y+r*1.42,z-.045,z+.066,'roof.bed')
    k.box(x0,x1,y-r*1.18,y+r*1.18,z+.066,z+.13,'brick.ground')
    k.tube((x0,y,z+.12),(x1,y,z+.12),r,'roof.1',16)
    n=max(1,round((x1-x0)/.366))
    for j in range(n):
        x=x0+j*(x1-x0)/n
        k.ring((x,y,z+.12),(x+.029,y,z+.12),r+.012,r-.003,'roof.3',16)
    k.finish()
def main_roof():
    # The outer courses are clipped around the two west/east chimney shafts, including flashing.
    plane('main.south',-7.055,7.055,-4.774,CH_S,EAVE,south(CH_S))
    plane('main.s.play',-CH,CH,CH_S,0.,south(CH_S),PEAK)
    plane('main.north',-7.055,7.055,4.956,CH_N,EAVE,north(CH_N))
    crown('main',-CH,CH,0.,PEAK,.114)
    for side in (-1,1):
        x0,x1=sorted([side*X,side*(X-TH)])
        stepped_gable('main.'+str(side),x0,x1,6.518,[(-Y,CH_S,south(-Y)+.103,south(CH_S)+.103),(CH_N,Y,north(CH_N)+.103,north(Y)+.103)],side)
        verge('front.'+str(side),x0,x1,-Y,south(-Y)+.103,-1.025,south(-1.025)+.103)
        verge('rear.'+str(side),x0,x1,CH_N,north(CH_N)+.103,Y,north(Y)+.103)
        stack(side)
    # Seven bearing stations, closed end returns and individually fitted rafter ends.
    k=Kit('main.roofwall','eave',refs=SRC)
    for lo,hi,f in [(4.235,4.54,north),(V,V+TH,south)]:
        k.side([(lo,6.518),(hi,6.518),(hi,f(hi)-.129),(lo,f(lo)-.129)],-7.055,7.055,'brick.silk')
    for lo,hi,f in [(-4.774,-4.698,south),(4.87,4.956,north)]:
        k.side([(lo,6.182),(hi,6.182),(hi,f(hi)-.129),(lo,f(lo)-.129)],-7.055,7.055,'case')
    k.box(-7.055,7.055,-4.698,V,6.207,6.275,'oak')
    k.box(-7.055,7.055,4.54,4.87,6.207,6.275,'oak')
    for sign in (-1,1):
        for lo,hi,f in [(-4.698,-4.54,south),(4.54,4.87,north)]:
            k.side([(lo,6.275),(hi,6.275),(hi,f(hi)-.129),(lo,f(lo)-.129)],sign*6.985,sign*7.055,'case')
    # Fascia bead, projecting drip and cornice under the veranda.
    for lo,hi in [(-4.776,-4.669),(4.854,4.955)]:
        k.box(-7.055,7.055,lo,hi,6.152,6.182,'oil')
    k.box(-7.055,7.055,-3.218,V,6.12,6.207,'case')
    k.box(-7.055,7.055,-3.181,V,6.056,6.12,'oil')
    for j in range(35):
        x=-6.776+j*13.552/34
        for y0,y1,f in [(-4.698,-.041,south),(4.87,.041,north)]:
            k.bar((x,y0,f(y0)-.192),(x,y1,f(y1)-.192),.079,.139,'case')
    for n in [-3.48,-1.71,0.,1.82,3.76]:
        z=(south(n)if n<0 else north(n))-.327
        span=CH if abs(n)<.15 else 7.055
        k.box(-span,span,n-.096,n+.096,z-.128,z+.079,'case')
    k.finish()
    for j,x in enumerate([-6.653,-4.514,-2.173,0.,2.173,4.514,6.653]):
        k=Kit('truss.%d'%j,'truss',IN,refs=('DESIGN',))
        k.bar((x,-3.03,6.591),(x,4.369,6.591),.115,.158,'case')
        for v in [-3.02,4.351]:k.bar((x,v,6.609),(x,0.,PEAK-.32),.141,.14,'oak')
        k.box(x-.059,x+.059,-.062,.062,6.61,PEAK-.312,'case')
        for v in [-1.47,2.177]:k.bar((x,0.,6.591),(x,v,7.92),.077,.082,'case')
        k.finish()
def porch():
    plane('porch.line',-7.055,7.055,-5.06,-4.403,3.258,3.643,.106)
    k=Kit('porch.sill','eave',refs=SRC)
    k.box(-7.055,7.055,-4.403,-4.164,F2,4.033,'brick.silk')
    k.box(-7.055,7.055,-4.432,-4.146,4.033,4.119,'sill')
    k.box(-7.055,7.055,-4.405,-4.203,4.119,4.155,'case')
    k.side([(-4.521,3.642),(-4.414,3.709),(-4.414,3.812),(-4.403,3.812),(-4.403,3.704),(-4.511,3.632)],-7.055,7.055,'iron')
    k.box(-7.055,7.055,-5.059,-4.954,3.042,3.257,'case')
    k.box(-7.055,7.055,-4.935,-4.485,3.077,3.16,'case')
    k.box(-7.055,7.055,-4.526,-4.407,2.951,3.179,'case')
    for i in range(43):
        x=-6.95+i*.331
        k.bar((x,-5.019,3.117),(x,-4.379,3.489),.069,.081,'oak')
    for x in [-6.749,-4.579,-2.132,-1.349,1.349,2.132,4.579,6.749]:
        k.box(x-.078,x+.078,-4.997,-3.09,2.957,3.164,'case')
        k.box(x-.101,x+.101,-3.339,-3.105,2.44,2.966,'case')
        k.side([(-3.349,2.477),(-3.545,2.538),(-3.809,2.766),(-4.244,2.891),(-4.272,2.957),(-3.327,2.957)],x-.06,x+.06,'oil')
    k.finish()
    k=Kit('gallery.rails','rail',refs=SRC)
    from joints324 import gallery
    gallery(k)
    k.finish()
def wing_roof():
    # The range stack rises through the ridge. Every tile row stops at masonry.
    def run(a,b,n):return [a+(b-a)*i/n for i in range(n+1)]
    xa,xb=WL+.122,LINK-.125
    left=run(xa,-9.758,16);right=run(-9.316,xb,4)
    row=left+[-9.537]+right
    for label,y,v in [('south',-2.329,-.224),('north',2.329,.251)]:
        plane('wing.'+label,xa,xb,y,v,wing(y),wing(v),.105,row)
        for tail,span in [('W',left),('E',right)]:
            plane('wing.'+label+'.'+tail,span[0],span[-1],v,0.,wing(v),wing(0.),.105,span)
    crown('wing',xa,-9.758,0.,4.977,.094)
    crown('wing.short',-9.316,xb,0.,4.977,.094)
    for id,a,b,face in [('west',WL,WL+.122,-1),('east',LINK-.125,LINK,1)]:
        if face==1:
            k=Kit('wing.end.upper','wall',refs=SRC)
            k.box(a,b,-.81,1.92,3.379,3.649,'brick.silk');k.finish()
        stepped_gable('wing.'+id,a,b,3.647,[(-WA,0,wing(-WA)+.064,5.041),(0,WA,5.041,wing(WA)+.064)],face)
        for s in [-1,1]:verge('wing.'+id+str(s),a,b,s*WA,wing(WA)+.085,0.,5.062)
    # The low linking passage and the rear lean-to are separately capped.
    zlink=lambda y:3.526+(y+1.14)*.405/3.33
    zr=lambda y:3.13+(4.77-y)*.371/2.85
    plane('west.link',LINK,-7.448,-1.14,2.19,zlink(-1.14),zlink(2.19),.095)
    for key,l,r in [('south',-1.14,CH_S),('north',CH_N,2.19)]:
        plane('link.trim.'+key,-7.448,-X,l,r,zlink(l),zlink(r),.095)
    plane('service.return',-13.61,-9.64,4.77,1.92,zr(4.77),zr(1.92),.092)
    k=Kit('wing.headers','eave',refs=SRC)
    def head(a,b,f,z,dep,x,u):
        k.side([(a,z),(b,z),(b,f(b)-dep),(a,f(a)-dep)],x,u,'brick.silk')
    head(-WA,-WA+.245,wing,3.647,.105,xa,xb)
    head(WA-.23,WA,wing,3.647,.105,WE,xb)
    head(1.845,WA,wing,3.087,.105,xa,WE)
    k.box(xa,xb,-2.329,-2.263,3.413,3.553,'case')
    k.box(-9.64,xb,2.251,2.329,3.413,3.553,'case')
    # Rear shed tucks beneath the north eave with no mutual tile crossing.
    for x,u in [(WL,WL+.222),(WE-.222,WE)]:head(WA,WB,zr,3.087,.092,x,u)
    head(WB-.23,WB,zr,3.087,.092,WL+.222,WE-.222)
    head(WA,1.995,zr,3.087,.092,WL+.222,WE-.222)
    k.box(-13.61,-9.64,4.695,4.77,2.903,3.038,'case')
    head(-.81,-.565,zlink,3.409,.095,LINK,-7.448)
    head(1.69,1.92,zlink,3.647,.095,LINK,-X)
    for y in [-1.14,2.129]:
        k.side([(y,zlink(y)-.235),(y+.061,zlink(y+.061)-.235),
                (y+.061,zlink(y+.061)-.095),(y,zlink(y)-.095)],LINK,-X,'case')
    for x in [-8.223,-7.908,-7.58]:
        k.bar((x,-1.084,zlink(-1.084)-.142),(x,2.138,zlink(2.138)-.142),.067,.095,'case')
    for j in range(14):
        x=-13.043+.347*j
        if -9.80<x<-9.27:continue
        k.bar((x,-2.299,3.511),(x,0.,4.828),.074,.094,'case')
        k.bar((x,2.299,3.511),(x,0.,4.828),.074,.094,'case')
    for j in [-1.,1.]:
        k.box(xa,xb,j*.315-.059,j*.315+.059,4.424,4.598,'case')
    for j in range(10):
        x=-13.447+j*.401
        k.bar((x,4.725,zr(4.725)-.146),(x,1.958,zr(1.958)-.146),.072,.111,'case')
    k.finish()
    k=Kit('wing.flash','flashing',refs=SRC)
    for v,h in [(-.224,-.278),(.251,.302)]:
        k.box(-9.783,-9.291,v,h,wing(v)+.019,wing(v)+.12,'iron')
    for xx,sp in [(-9.758,-.073),(-9.316,.073)]:
        for l,r in [(-.224,0.),(0.,.251)]:
            k.side([(l,wing(l)+.042),(r,wing(r)+.042),(r,wing(r)+.123),(l,wing(l)+.123)],xx,xx+sp,'iron')
    for xx,off,a,b in [(LINK,.071,-1.14,1.92),(-X,-.083,CH_N,2.19),(-7.448,-.084,CH_S,CH_N)]:
        k.side([(a,zlink(a)+.044),(b,zlink(b)+.044),(b,zlink(b)+.103),(a,zlink(a)+.103)],xx,xx+off,'iron')
    k.finish()
    k=Kit('kitchen.vent','chimney',refs=SRC)
    k.box(-9.758,-9.316,-.224,.251,3.414,5.368,'brick.dark')
    k.box(-9.798,-9.276,-.246,.285,5.368,5.425,'sill')
    for s in (-1.,1.):
        xx=-9.55+s*.181
        k.side([(-.168,5.425),(.173,5.425),(.173,5.844-.218*.173/.347),
                (0.,5.844),(-.168,5.844-.218*.168/.347)],xx-.033,xx+.033,'stone')
    k.side([(-.347,5.626),(.00,5.844),(.347,5.626),(.347,5.722),(0,5.940),(-.347,5.722)],-9.869,-9.215,'roof.0')
    k.finish()
def build():main_roof();porch();wing_roof()

