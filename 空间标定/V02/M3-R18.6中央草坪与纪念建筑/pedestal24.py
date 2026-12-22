from craft24 import *
HS=19.19
def cutp():
 b=Work('terrace',S,HS)
 for z,w,d,h,k in [(-1.72,4.825,4.05,.54,'stone'),(-1.199,4.76,3.994,.13,'pearl'),(-1.089,4.58,3.89,.064,'ash'),(-1.042,4.467,3.814,.682,'ash'),(-.395,4.521,3.875,.071,'stone'),(-.328,4.646,3.96,.12,'ash'),(-.223,4.781,4.059,.103,'pearl'),(-.127,4.68,4.017,.092,'ash'),(-.045,4.68,4.017,.045,'path2')]:
    b.box(k,0,0,z,w,d,h,.012)
 for sign in [-1,1]:
    y=sign*1.811
    b.box('ash',sign*2.292,0,-1.54,.134,3.775,1.222,.008)
    for a,d in [(-2.016,-1.16),(-1.16,1.16),(1.16,2.016)]:rails(b,(a,y),(d,y),0,1,False,d>2.)
    stair(b,(sign*2.34,0),sign*pi/2,3.622,2.348,1.232,8,-1.51,False)
    for sy in [-1,1]:
        b.box('pearl',sign*2.16,sy*1.811,.692,.398,.176,.119,.006)
        b.box('ash',sign*2.16,sy*1.811,.0,.394,.154,.451,.007)
        post(b,sign*2.343,sy*1.811,0,False)
    for j in range(11):
        cx=(j-5)*.39
        for dx,dz in [(0,.224),(.108,.129),(-.108,.129)]:
            xx=cx+dx
            for slope in [-1,1]:
                for d in [-dz,dz]:
                    b.rod('pearl',[(xx-.084,sign*1.908,-.71+d-.089*slope),(xx+.084,sign*1.908,-.71+d+.089*slope)],.007,7)
        for t in (1,2):
            b.rod('stone',[(cx+.139/t*cos(a),sign*1.909,-.71+.155/t*sin(a)) for a in np.linspace(pi/2,pi*2.5,5)],.008,8)
 b.emit()
def pier():
 b=Work('pedestal',S,HS)
 for z,w,h,k in [(0,1.61,.131,'stone'),(.119,1.51,.115,'ash'),(.222,1.343,.074,'pearl'),(.286,1.14,1.046,'ash'),(1.315,1.195,.064,'stone'),(1.367,1.294,.211,'ash'),(1.574,1.426,.178,'pearl'),(1.741,1.159,.176,'ash')]:
    b.box(k,0,0,z,w,w,h,.01)
 for i in range(4):
    b.ref(i*pi/2)
    for dx in [-.474,.474]:b.box('pearl',dx,-.571,.35,.029,.019,.914,.004)
    for z in [.34,1.244]:b.box('pearl',0,-.571,z,.977,.019,.031,.004)
    b.rod('pearl',[(.42*cos(t),-.578,1.093+.075*sin(t))for t in np.linspace(0,pi,21)],.011)
    for j in range(7):
        x=(j-3)*.179
        b.ball('pearl',x,-.649,1.477,.082,.049,.104)
        for sign in [-1,1]:
            b.rod('stone',[(x+sign*.064*sin(t),-.688,1.48+.09*cos(t))for t in np.linspace(.11,3,13)],.01,7)
 b.emit()
def flags():
 b=Work('poles',S,17.835)
 for i in [-1,1]:
    x=i*2.163;y=-21.
    b.box('stone',x,y,-.27,.649,.649,.342,.02)
    b.box('ash',x,y,.065,.493,.493,.131,.014)
    b.cyl('metal',x,y,[(.193,.128),(.246,.123),(.246,.079),(.33,.072),(9.201,.046),(9.231,.038),(12.38-.42*i,.037)])
    b.ball('metal',x,y,12.415-.42*i,.069,.069,.082)
    b.rod('wire',[(x-.058,y,.221),(x-.036,y,12.327-.42*i)],.004,8)
    lines=19;cols=19;v=[];f=[]
    for j in range(lines):
        a=j/(lines-1)
        for k in range(cols):
            t=k/(cols-1)
            v.append((x-.033-t*(.217+.232*a)+.067*sin(t*14+a*2)*t,y+.18*sin(10*t-a)*t-.149*t,12.279-.42*i-a*1.119-1.49*t+.048*sin(8*t)*a))
            q=j*cols+k
            if j*k:f.append((q-cols-1,q-cols,q,q-1))
    b.put('silk'if i>0 else 'scarlet',(v,f))
 b.emit()
if __name__=='__main__':cutp();pier();flags()
