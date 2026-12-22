from yilan26 import *
from math import tau,sin,cos,pi
import random
sys.path.insert(0,str(HALL))
import kit
def make():
    key=CODES[1];rng=random.Random(53721);u=rng.uniform
    groups={}
    toworld=lambda p:orient25(key,p,True)
    def h(xy):return trun(heights,toworld(np.array(xy)))
    def level(x,y):return float(h([[x,y]])[0])
    def group(name):
        row=groups.setdefault(name,dict(v=[],f=[],mi=[],smooth=[]))
        def add(k,pair,smooth=False):
            v,f=pair
            if len(f)==0:return
            off=len(row['v']);row['v'].extend(v);row['f'].extend([tuple(idx+off for idx in face)for face in f]);row['mi'].extend([k]*len(f));row['smooth'].extend([smooth]*len(f))
        return add
    def place(add,k,x,y,z,l,d,th,e=0):
        args=(x-l*.5,y-d*.5,x+l*.5,y+d*.5,z,z+th)
        add(k,kit.eased(*args,e)if e else kit.cube(*args))
    def segment(add,name,v,r,n=9):
        add(name,kit.rod(v,r,n),True)
    def ribbon(add,k,base,mid,tip,across,width,n=4):
        v=[];f=[]
        for j,t in enumerate(np.linspace(0.,1.,n+1)):
            p=base*(1-t)**2+mid*2*t*(1-t)+tip*t*t
            radius=width*(.041+.959*sin(pi*(t**.862))**.78)
            for side in (-1,0,1):v.append((p+side*radius*across+[0,0,-radius*.42*abs(side)]).tolist())
            if j:
                l=3*j;f.extend([(l-3,l-2,l+1,l),(l-2,l-1,l+2,l+1)])
        add(k,(v,f),True)
    # 2026 photograph of the north wall, a cap above a ventilated brick screen and short granite plinth.
    x=-1.362;y=20.584;length=10.531;depth=.322
    b=group('north.screen');root_data=[]
    zs=h([[x+e,y]for e in np.linspace(-length*.5,length*.5,32)])
    base=max(zs)+.266
    for j in range(12):
        pos=x+length*((j+.5)/12-.5)
        place(b,'stone'if j%4 else 'light',pos,y,min(zs)-.132,length/12-.004,.41,base-min(zs)+.132,.003)
    place(b,'mortar',x,y,base-.002,length,depth-.028,.273)
    for row in range(3):
        sep=length/42.
        for j in range(43):
            a=max(0,j-(row%2)*.5);c=min(42,j+1-(row%2)*.5)
            if c-a<=.018:continue
            place(b,rng.choice(['clay','rose','earth']),x+sep*((a+c)/2-21),y,base+row*.091+.003,(c-a)*sep-.007,depth,.084,.002)
    for j in range(6):
        xx=x+(length-.22)*(j/5-.5)
        place(b,'mortar',xx,y,base+.27,.218,.261,.692)
        for q in range(7):place(b,'clay'if q%2 else 'earth',xx,y,base+.273+.097*q,.232,.338,.091,.004)
    for j in range(5):
        span=(length-.22)/5-.229;xx=x+(length-.22)*((j+.5)/5-.5)
        unit=span/7
        for q in range(7):
            for a in range(7):
                if (q+a)%3==1 and q not in [0,6]:continue
                place(b,rng.choice(['clay','rose','earth','clay']),xx+unit*(a-3),y,base+.273+.097*q,unit-.006,.271,.095,.003)
    place(b,'slate',x,y,base+.950,length+.022,.367,.057)
    for j in range(8):place(b,'light',x+(length+.147)*((j+.5)/8-.5),y,base+1.006,(length+.147)/8-.004,.501,.098,.011)
    # Palmate frond base and many pinned leaflets; scale the fan to actual lower window height.
    def cycad(x,y,size,number):
        z=level(x,y);a=group('revoluta.'+str(number));tip=z+size*.394
        a('wood',kit.revolve(x,y,[(z-.09,.143*size),(z+.13,.134*size),(tip-.08,.123*size),(tip,.161*size)],14),True)
        for j in range(6):
            a('bark',kit.revolve(x,y,[(z+j*.057*size,.132*size),(z+(.052+j*.057)*size,.166*size), (z+(.064+j*.057)*size,.134*size)],12),True)
        for j in range(26):
            ang=2.3999632*j+u(-.16,.16);direction=np.array([cos(ang),sin(ang),0]);side=direction[[1,0,2]]*[-1,1,1]
            t0=j/26.;length=size*u(.832,1.131)*(1.-.44*t0*t0);anchor=np.array([x,y,tip-.024])
            def rib(t):return anchor+direction*(.091*size+t*length)+[0,0,size*(1.184*t-.991*t*t+.604*t*t0)]
            segment(a,'spine',[rib(t)for t in np.linspace(.0,1,11)],.0085,6)
            tone=rng.choice(['leaf','leaf','shade','spring'])if t0<.7 else rng.choice(['leaf','spring','bud'])
            for k in range(19):
                t=.108+k*.047
                for sign in (-1.,1.):
                    q=rib(t);l=size*(.045+.173*sin(t*pi)**.49)
                    knee=q+direction*l*.303+sign*side*l*.62+[0,0,l*.371]
                    end=q+direction*l*.697+sign*side*l+[0,0,l*.278]
                    ribbon(a,tone,q,knee,end,direction,.016*size,2)
        root_data.append(dict(key='cycad'+str(number),xy=[x,y],z=z))
    for i,(xx,yy,size)in enumerate([(6.07,19.94,.975),(8.872,19.49,1.114),(11.17,18.773,.874),(14.721,17.98,.812)]):cycad(xx,yy,size,i)
    # Fine leaflets and small flowers confined to the narrow earth line at the base of the pierced screen.
    a=group('purple');xy=np.array([(u(x-length*.468,x+length*.468),y+u(.244,.718))for _ in range(317)])
    ht=h(xy)
    for (px,py),z in zip(xy,ht):
        p=np.array([px,py,z-.014]);stemHeight=u(.091,.363)
        d=np.array([u(-.17,.17),u(-.076,.136),stemHeight])
        segment(a,'stem',[p,p+d*.54,p+d],.0033,5)
        for j in range(6):
            t=u(.13,.92);ang=2.39996*j+u(-.2,.14);U=np.array([cos(ang),sin(ang),0.]);cross=np.array([-sin(ang),cos(ang),0.])
            q=p+t*d
            ribbon(a,rng.choice(['leaf','spring','spring','bud']),q,q+.046*U+[0,0,.076],q+.098*U+[0,0,.031],cross,.018,2)
        if rng.random()<.236:
            for k in range(5):
                ang=tau*k/5;v=np.array([cos(ang),sin(ang),0]);w=np.array([-sin(ang),cos(ang),0])
                ribbon(a,rng.choice(['petal','pink']),p+d,p+d+.024*v+[0,0,.018],p+d+.037*v+[0,0,.026],w,.013,2)
            a('bud',kit.oval(*(p+d+[0,0,.011]),.009,.009,.007,7,5),True)
    for name,row in groups.items():
        v=np.asarray(row['v']);row['v']=np.c_[toworld(v),v[:,2]].tolist()
        print(name,len(v),len(row['f']),flush=True)
    write(DATA/'537庭地.json.gz',groups);write(CHECK/'537北庭依据.json',dict(length=length,wall_center=toworld([x,y]),stone_high=base,max_z=base+1.104,source='批次28 537 2026年5月实景 cc26.jpg / NORTH',sha=digest(H['000014']/'私有取证/cc26.jpg'),status='photo_estimated · placement and smaller plants inferred',cycads=root_data))
if __name__=='__main__':make()
