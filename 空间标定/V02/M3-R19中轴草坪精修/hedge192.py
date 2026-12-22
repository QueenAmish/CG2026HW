from avenue192 import *
def shape_gardens(s,h):
 col=bpy.data.collections.new('中轴 · 北庭与花坛鲜叶');s.collection.children.link(col)
 rng=random.Random(1921101);U0=rng.uniform; woody=Bark();tips=collections.defaultdict(list)
 placements=[];traces=[]
 def setroot(x,y,kind,allowed='soil'):
    z,k,name,ix,m=h.hit(x,y)
    if z<0 or (allowed=='soil' and k!='soil')or (allowed=='box'and not ('绿篱绕行' in name and m==5)) or (allowed=='ring' and not ('环形分缝' in name and m==5)):return None
    placements.append([kind,float(x),float(y),float(z),name,ix,m])
    return Vector((x,y,z))
 def shoot(p,az,pitch,size,form,aspect=1.):
    tips[form].append((p,rng.randrange(6),(size,size*aspect,size*.93),(U0(-.42,.42),-pitch,az)))
 def foot(x,y,top,width,role,kind,form,axis):
    root=setroot(x,y,role,kind)
    if root is None:return
    p=root-UP*.044
    mid=root+UP*(top*.46)
    woody.bough([p,mid],.026,.011,6,rng)
    # Dense lower wall with short side axes and a trimmed upper plane.
    for side in (-1,1):
        v=flat(axis)*side
        for j in range(3):
            t=.20+j*.28
            end=root+UP*(top*t)+v*(width*U0(.32,.51))
            woody.bough([root+UP*(top*t*.72),end],.009,.003,3,rng)
            for a in [-.65,.14,.86]:
                shoot(end,axis+(0 if side==1 else pi)+a,U0(-.15,.34),width*U0(.36,.49),form,1.12)
        elbow=mid+UP*(top*.34)+v*width*.36
        woody.bough([mid,elbow],.014,.005,4,rng)
        for a in [0.,1.5,3.,4.5]:shoot(elbow,axis+a,U0(.09,.39),width*.43,form)
 # Four chamfered courses, with the yellow-green new growth on top and a darker inset.
 for y in [-1.37,1.37]:
    for x in np.linspace(-4.47,4.47,49):
        foot(*pos(x,C+y),.87+.027*math.sin(x*2),.515,'rect','box','dark',1.41)
 for x in [-4.51,4.51]:
    for y in np.linspace(-1.24,1.24,14):
        foot(*pos(x,C+y),.86,.46,'rect','box','dark',-.16)
 for y in [-.55,0,.55]:
    for x in np.linspace(-3.86,3.86,35):
        foot(*pos(x,C+y),.49+.032*math.sin(2*x+y),.444,'inset','box','lime'if abs(y)>.2 else'fork',1.41)
 for sign in [-1,1]:
    for a in np.linspace(-1.261,1.261,84):
        offset=6.092*(sign*math.cos(a)*E+math.sin(a)*N)
        x,y=P+offset
        foot(x,y,.846+.024*math.sin(4*a),.476,'ring','ring','fork',math.atan2(offset[1],offset[0]))
 def shrub(x,y,r,ht,shape,kind):
    for beta in np.linspace(0,tau,18,endpoint=False):
        z,k,*_=h.hit(x+math.cos(beta)*r*.87,y+math.sin(beta)*r*.87)
        if k!='soil':return False
    origin=setroot(x,y,kind)
    if origin is None:return False
    pivot=origin+UP*(ht*.37)
    woody.bough([origin-UP*.063,pivot],.052,.026,8,rng)
    for j in range(27):
        az=j*2.399963
        direction=flat(az)
        t=U0(.27,.81)
        branch=origin+UP*(ht*t)+direction*(.50*r)
        woody.bough([origin+UP*(ht*.236),branch],.016,.008,4,rng)
        for n in range(7):
            heading=az+U0(-.43,.43)
            slope=U0(-.21,.66)
            t=(n+.64)*.129
            rad=(1. if shape=='column'else math.sqrt(max(.1,1-(2*t-1)**2)))*r
            p=origin+UP*max(.155,t*ht)+flat(heading)*(.73*rad)
            size=r*U0(.22,.35)
            shoot(p,heading,slope,size,'fork',1.42)
        if j%2==0:
            shoot(origin+UP*(.855*ht)+direction*(r*.22),az,.51,.32*r,'lime')
    return True
 for sign in [-1,1]:
    for y in [C-4.39,C+4.39]:shrub(*pos(7.71*sign,y),1.12,1.34,'sphere','circle')
    shrub(*pos(sign*2.08,C+5.63),.845,1.54,'column','pair')
 # Derive foreground locations from the 2026 north elevation of 537. Keep the approach and screen visible.
 for i,(x,y)in enumerate([(-75.5,77.1),(-71.0,76.),(-63.,74.7),(-57.5,73.25)]):
    for j in range(13):
        a=x+U0(-.84,.84);b=y+U0(-.49,.87)
        p=setroot(a,b,'north537')
        if p is None:continue
        if any(h.hit(a+math.cos(t)*.40,b+math.sin(t)*.40)[1]!='soil'for t in np.arange(6)*tau/6):
            placements.pop();continue
        H=U0(3.2,4.3);top=p+UP*H+flat(i)*.28
        path=smooth([p-UP*.09,p+UP*1.44+flat(i)*.19,top-flat(i)*.34-UP*.89,top])
        woody.bough(path,.081,.017,8,rng,0,1.34)
        for l in range(11):
            alpha=2.39996*l
            u=path[rng.randint(6,11)];q=p+flat(alpha)*U0(.46,1.12)+UP*U0(H*.64,H)
            woody.bough(stem(u,q,alpha,.104,rng,4),.022,.005,4,rng)
            for n in range(4):shoot(q,alpha+U0(-1.,1.),U0(-.34,.69),U0(.34,.71),'lime'if i%2==0 else 'fork')
        break
 # Compact doorway shrubs on the sides of the hall, never in the route.
 for x,y in [(18.4,-130.),(20.1,-130.4),(39.31,-133.5),(41.2,-133.8),(-83.7,77.5),(-82.8,77.3),(-50.,71.4)]:
    shrub(x,y,.78,1.24,'sphere','side')
 wood=woody.materialize('中轴绿篱 · 枝干',[bpy.data.materials['R17 · CC0 扫描树皮 · rough']])
 o=bpy.data.objects.new(wood.name,wood);col.objects.link(o);tag(o,'garden/wood','hedge','along192_3, along192_2, pav192_11, cc26')
 for form,v in tips.items():
    o=shoots_on_points('修剪与自然叶组 · '+form,v,bankof(form));col.objects.link(o)
    tag(o,'garden/'+form,'hedge','along192_3, along192_2, pav192_11, cc26')
 dump(proof/'花坛与绿篱.json',dict(root_records=placements,counts=collections.Counter(r[0]for r in placements),shoots={n:len(j)for n,j in tips.items()}))
 note('beds',len(placements),collections.Counter(r[0]for r in placements))
