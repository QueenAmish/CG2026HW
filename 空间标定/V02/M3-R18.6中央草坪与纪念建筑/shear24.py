from craft24 import *
def shrubs():
 rng=random.Random(186300);r=rng.uniform
 leafy=Work('leaf',S,0);wood=Work('branches',S,0)
 idx=triindex(land())
 def sprig(p,scale,warm):
    # Leaf pairs curl away from the woody tips. Leaflets share their petioles.
    a=r(0,tau)
    for j in range(6):
        h=a+j*2.39996+r(-.23,.23)
        t=r(-.65,.96);d=np.array([cos(h)*cos(t),sin(h)*cos(t),sin(t)]);s=np.array([-sin(h),cos(h),.0])
        length=r(.058,.104)*scale;w=r(.173,.266)*length
        stem=p+np.array([0,0,.006*j])
        knee=stem+d*(.48*length)+[0,0,length*.124]
        tip=stem+d*length
        v=[stem,knee-w*s-[0,0,.006],knee,knee+w*s-[0,0,.004],tip]
        leafy.put(rng.choice(['leaf','lime','bud','leaf'] if warm and j>2 else ['oldleaf','leaf','oldleaf','leaf','lime']),(v,[(0,1,2),(0,2,3),(1,4,2),(2,4,3)]))
 def hedge(x,y,rx,ry,zbase,height,n):
    q=np.array([x,y,zbase]);c=q+[.0,.0,height*.43]
    wood.cyl('branch',x,y,[(zbase-.089,.059),(zbase+.052,.045),(zbase+height*.37,.029),(c[2]+.022,.024)],10)
    c[:2]=q[:2]
    stems=[]
    for j in range(15):
        a=j*2.3999;u=.43*r(.67,1.07);co=c+[u*rx*cos(a),u*ry*sin(a),height*r(-.13,.226)]
        wood.rod('branch',[q+[0,0,height*.18],(c+co)*.5,co],.015,7);stems.append(co)
    # Irregular clipped crown. Use a controllable, dappled interior instead of a smooth ball shell.
    for j in range(n):
        a=j*2.399963+r(-.022,.022);h=r(-.823,.996)
        scale=(1+.035*sin(5*a+3*h)+.027*sin(9*a-6*h))*r(.839,1.)
        w=sqrt(1-h*h)
        p=q+[w*cos(a)*rx*scale,w*sin(a)*ry*scale,height*(.506+.45*h*scale)]
        src=stems[min(range(len(stems)),key=lambda i:(stems[i][0]-p[0])**2+(stems[i][1]-p[1])**2+(stems[i][2]-p[2])**2)]
        if j%4==0:wood.rod('branch',[src,p],.0048,5)
        sprig(p,r(.83,1.31),h>.24 and r(0,1)>.38)
    for j in range(151 if rx>1 else 63):
        a=r(0,tau);t=r(.35,.79)
        p=q+[rx*t*cos(a),ry*t*sin(a),r(.266,.66)*height];sprig(p,1.92,False)
 for j in (-1,1):
    for i in (-1,1):
        x=j*(5.69+r(-.11,.11));y=i*4.55
        z=trun(idx,np.array([loc(x,y)]))[0]
        hedge(x,y,1.51,1.35,z,1.78 if i>0 else 1.67,2140)
 # Ring segments are distinct from the raised stone platform. Both flights retain a clear approach.
 for j in (-1,1):
    for t in np.linspace(-1.246,1.246,21):
        x=j*6.097*cos(t);y=np.linalg.norm(P-S)+6.097*sin(t)
        z=trun(idx,np.array([loc(x,y)]))[0]
        hedge(x,y,.529,.48,z,.618+r(-.045,.061),139)
 leafy.emit();wood.emit()
if __name__=='__main__':shrubs()
