"""Restore the whole depth of the two 279 window reveals; support the long deck in sections."""
import sys,bpy,numpy as np,math,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe19 import *
from outside196 import Geometry,flat,UP,leafmat,leaflet
from module195 import columns,surface
from context196 import *
def profile(surface):
 f=frames[80];values=[]
 for y0,w,sill in [(3.61,.36,19.44),(4.38,.38,19.45)]:
    row=[]
    for i in range(17):
        for x in np.linspace(-.56,.353,53):
            y=y0+(i/16.-.5)*(w-.016)
            X,Y=f.xy(x,y);z=surface.hit(X,Y,21.22,18.,only=['soil'])[0]
            row.append([x,y,z])
    values.append(dict(y=y0,sill=sill,top=max(t[2]for t in row),stations=len(row),high=sum(u[2]>sill-.015 for u in row)))
 return values
def correct(s):
 h=Surface(s);before=profile(h)
 note('before reveal',before)
 f=frames[80];ob=s.objects['E+00 N-01 · 接地与绿地'];m=ob.data;v=xyz(ob)
 x,y,z=f.inv(v).T
 take=(x>-.143)&(x<.314)&(y>2.884)&(y<5.077)&(z>19.2001)
 assert take.any();v[take,2]=19.20;m.vertices.foreach_set('co',v.astype('f').ravel());m.update()
 s.view_layers[0].update();h=Surface(s);after=profile(h)
 assert all(not r['high']for r in after),after
 P=columns(s,80,'279-W-2026')
 P.start('坡板两侧随地承墙','foundation')
 slopes=[np.array(r) for r in readback('西墙与坡脚')['slabs']]
 data=[]
 for j,A in enumerate(slopes):
    for i in [0,1]:
        if j==0:start,end=A[i],A[3-i]
        else:start,end=A[3 if i else 0],A[2 if i else 1]
        length=np.linalg.norm(end[:2]-start[:2]);count=math.ceil(length/.093)
        above=np.linspace(start,end,count+1)
        # Use a reveal under the top edge, with a continuous return inside the fascia instead of an open triangular gap.
        across=np.array(([1.,0.] if j==0 else [0.,1.]))*(1 if i==0 else -1)
        def make_pt(p,d):
            xy=p[:2]+d*across;X,Y=f.xy(*xy)
            z=h.hit(X,Y,21.65,17.5,only=['soil'])[0];return (*xy,min(p[2]-.225,z-.092))
        for a,b in zip(above,above[1:]):
            corners=[make_pt(a,.012),make_pt(b,.012),make_pt(b,.128),make_pt(a,.128)]
            top=[(q[0],q[1],p[2]-.102)for q,p in zip(corners,(a,b,b,a))]
            if (j==0 and i==0)or(j==1 and i==1):corners=corners[::-1];top=top[::-1]
            P.solid(corners,top,'edge_stone');data.append([a,b])
 P.end()
 G=Geometry();rng=random.Random(196279);u=rng.uniform;seed=[]
 # Keep a thin line of strap-leaved ground cover in the swales instead of a uniform bare cut.
 for side in [1,-1]:
    for j in range(338):
        px=u(-10.98,-.6) if side>0 else u(-10.92,-6.714)
        py=u(5.784,7.764) if side>0 else u(-2.873,3.251)
        xx,yy=f.xy(px,py);z,kind,*_=h.hit(xx,yy,23.,16.)
        if kind!='soil' or z<17:continue
        b=Vector((xx,yy,z-.029));seed.append(list(b));size=.85+.22*math.sin(2*px+py)
        for k in range(rng.randrange(8,15)):
            leaflet(G,b,k*2.399+u(-.24,.24),u(.23,1.32),rng,u(.11,.346)*size,u(.012,.028),rng.randrange(4))
 materials=[leafmat('西侧草沿'+str(i),rgb)for i,rgb in enumerate([(.082,.161,.059),(.095,.201,.05),(.032,.099,.028),(.135,.181,.068)])]
 obj=bpy.data.objects.new('西翼窗外草坡',G.mesh('西侧草沿',materials));P.C.objects.link(obj);P.attach(obj,'窗旁低草','plant')
 # The reference shows a forked tree at the edge of the green wedge.
 import grove194
 from grove194 import tree
 tail=grove194.frame_local;origin=f.xy(-8.176,.413)
 grove194.frame_local=lambda k:(origin,f.a,f.b)
 col=bpy.data.collections.new('R19.6 · 坡脚双梢');s.collection.children.link(col)
 try:
    row=tree(s,col,h,'04','护养院 · 斜生小树',0,0,.138,[
        (-1,0,1.,[(.01,-.06,.22),(.067,.076,.761),(.27,.235,1.76),(.59,.52,2.662)]),
        (0,8,.8,[(-.01,-.33,1.62),(.247,-.64,2.354),(.135,-1.309,3.589),(.757,-2.194,5.33)]),
        (0,-1,.77,[(1.08,.75,3.34),(1.419,1.435,4.15),(1.774,1.89,5.114),(2.388,2.45,6.41)]),
        (0,17,.59,[(.149,-.089,3.097),(.322,-1.107,3.99),(-.348,-2.47,5.101)])],'silver',79604)
 finally:grove194.frame_local=tail
 for o in col.objects:
    o['component_id']=key(o).replace('R194/GARDEN/04','R196/279');o['source']='279SW';o['part_id']='R196-PLANT';o['geometry_revision']='R19.6'
    if o.get('r194_role')=='trunk':
        row['key']=key(o)
        from refine192 import material
        o.data.materials[0]=material(bpy.data.materials['R17 · CC0 扫描树皮 · pale'])
 journal('窄窗洞深与坡板修订',dict(before=before,after=after,vertices=int(take.sum()),supports=len(data),understory=len(seed),tree=row))
 s.view_layers[0].update()
if __name__=='__main__':
 source=temp196/'corrected.blend' if 'from-corrected' in sys.argv else target196
 if source==target196:assert sha(target196)=='25508674f6c4177fb8e8b22486e38ce00678a344642af22b7005c8879d428c1f'
 assert sha(prior195)==parentSig
 s=openfile(source)
 assert s.get('source195')==parentSig and not any('坡板两侧随地承墙' in o.name for o in s.objects)
 correct(s);save(temp196/'final196.blend')
 note('new final digest',sha(temp196/'final196.blend'))
