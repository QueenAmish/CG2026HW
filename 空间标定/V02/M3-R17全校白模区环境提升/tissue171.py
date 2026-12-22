"""Tiny geometric plant tissue, dry litter, rounded soil inclusions and natural aging.
The habit names describe forms only, not observed species or locations.
"""
from pathlib import Path
import sys,bpy,numpy as np,math,random,bmesh
from math import pi,tau,sin,cos
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from surface171 import e
PALETTE={
 '褐灰砂土':((.052,.025,.009),(.164,.112,.065),.81,.0,.0010),
 '岸石碎屑':((.032,.032,.024),(.205,.185,.148),.68,.0,.0007),
 '根际小土块':((.037,.018,.006),(.087,.044,.017),.82,.0,.0008),
 '叶碎干边':((.09,.05,.013),(.351,.221,.066),.81,.054,.00027),
 '红褐落叶':((.074,.027,.007),(.234,.089,.024),.78,.053,.00024),
 '旧枝棕壳':((.032,.018,.007),(.159,.10,.043),.83,.0,.00027),
 '萌出薄片':((.016,.062,.007),(.158,.262,.034),.604,.19,.00014),
 '匍生圆叶':((.021,.073,.009),(.183,.269,.026),.59,.168,.00014),
 '近水细叶':((.034,.079,.012),(.116,.189,.043),.655,.174,.000096),
 '沿岸新梢':((.051,.090,.007),(.224,.285,.049),.632,.181,.000128),
 '老叶梢':((.054,.052,.009),(.216,.176,.024),.755,.098,.000184)
}
def tissue(k):
    label='R17.1 · 地表自然物 / '+k
    if g:=bpy.data.materials.get(label):return g
    lo,hi,rough,trans,relief=PALETTE[k]
    m=bpy.data.materials.new(label);m.use_nodes=True;t=m.node_tree;t.nodes.clear()
    w=e.pos(t);brown=e.noise(t,w,52.,3.14);flecks=e.noise(t,w,290.,3.5)
    spots=e.noise(t,w,20.9,3.5)
    seed=e.create(t,'ShaderNodeAttribute','叶基至叶尖和干燥程度');seed.attribute_name='tone_171'
    ac=e.plus(t,e.rv(t,brown,.38,-.19),e.plus(t,e.rv(t,flecks,.40,-.20),e.rv(t,spots,.62,-.31)))
    shade=e.clamp(t,e.plus(t,seed.outputs['Fac'],ac))
    base=e.mix(t,shade,(*lo,1.),(*hi,1.))
    mx=e.create(t,'ShaderNodeBump','砂粒和叶纹')
    mx.inputs['Distance'].default_value=relief;mx.inputs['Strength'].default_value=.368
    e.assign(t,mx.inputs['Height'],e.plus(t,flecks,e.rv(t,brown,.565)))
    b=e.bsdf(t,base,e.rv(t,spots,.22,rough-.11),mx.outputs[0])
    b.inputs['Specular IOR Level'].default_value=.211 if trans else .255
    finish=b.outputs[0]
    if trans:
        back=e.create(t,'ShaderNodeBsdfTranslucent')
        e.assign(t,back.inputs[0],e.tint(t,base,(1.23,1.37,.93)))
        e.assign(t,back.inputs['Normal'],mx.outputs[0])
        sel=e.create(t,'ShaderNodeMixShader','叶缘透光随叶龄变化')
        e.assign(t,sel.inputs[0],e.rv(t,shade,trans*.504,trans*.728))
        e.assign(t,sel.inputs[1],finish);e.assign(t,sel.inputs[2],back.outputs[0]);finish=sel.outputs[0]
    end=e.create(t,'ShaderNodeOutputMaterial');e.assign(t,end.inputs[0],finish)
    e.tidy(t);m.diffuse_color=(*np.mean([lo,hi],axis=0),1.)
    m['r171_status']='按植被形态与养护状态估计，未鉴定具体物种'
    return m
class Organic:
    def __init__(self,seed):
        self.pts=[];self.faces=[];self.hues=[];self.indices=[];self.slots={};self.rng=random.Random(seed)
    def point(self,x,y,z,col):
        i=len(self.pts);self.pts.append((x,y,z));self.hues.append(col);return i
    def face(self,k,*seq):
        self.faces.append(tuple(seq));self.indices.append(self.slots.setdefault(k,len(self.slots)))
    def chip(self,x,y,h,size,ratio,k,irregular=.2,n=8):
        r=self.rng;r0=r.uniform(0,tau)
        sx,sy=cos(r0),sin(r0);rx=size;ry=size*r.uniform(.44,.96)
        col=r.uniform(.17,.81);low=self.point(x,y,h-size*ratio*.63,.13)
        foot=r.uniform(.19,.43)
        phase=r.uniform(0,tau)
        for i,(reach,level) in enumerate([(.88,-.16),(1.,.2),(.74,.64),(.27,.902)]):
            row=[]
            for j in range(n):
                a=tau*j/n;d=1+irregular*(.5*sin(phase+3*a)+r.uniform(-.55,.55))
                xx=cos(a)*rx*reach*d;yy=sin(a)*ry*reach*d
                z=h+size*ratio*(level+irregular*.61*cos(a+phase)+r.uniform(-.08,.08))
                row.append(self.point(x+xx*sx-yy*sy,y+xx*sy+yy*sx,z,col*.76+.20*level))
            for j in range(n):
                if i:self.face(k,prev[j-1],prev[j],row[j],row[j-1])
                else:self.face(k,low,row[j],row[j-1])
            prev=row
        cap=self.point(x,y,h+size*ratio,col)
        for j in range(n):self.face(k,cap,row[j-1],row[j])
    def lamina(self,x,y,z,d,length,w,h,k,droop=.16,twist=.0,base=None,n=6,bev=0):
        # Two halves with a depressed midrib and oblique, rolled margins, never a facing card.
        r=self.rng
        if base is None:base=r.uniform(.17,.606)
        cx,cy=cos(d),sin(d);warp=r.uniform(-.36,.36)
        broad=k in ('萌出薄片','匍生圆叶','叶碎干边','红褐落叶')
        curl=r.uniform(.035,.13);rib=r.uniform(.045,.10)
        for i in range(n+1):
            t=i/n;ang=twist*t
            we=w*(max(.027,(sin(pi*t**1.17)**.65))if broad else (.032+.945*max(0.,sin(pi*(.195+.805*t)))**.73))
            X=length*(t if broad else .24*t+.76*t**1.8)
            Y=warp*length*t*t*.57
            Z=h*((1.+.87*droop)*t-droop*.67*t*t-droop*.483*t*t*t)
            if broad:Z+=length*curl*sin(t*pi)*.43
            row=[]
            for scale in [-1,-.108,0.,.099,1.] if broad else [-1,0.,1.]:
                y1=Y+scale*we*cos(ang)*.5
                z1=Z+we*(scale*.5*sin(ang)+(.21*abs(scale) if k=='叶碎干边' else .123*abs(scale)))+(.001 if scale==0. and broad else 0)
                tone=min(1.,base*.83+.352*t+.078*int(scale==0.)+r.uniform(-.039,.039))
                row.append(self.point(x+cx*X-cy*y1,y+cy*X+cx*y1,z+z1,tone))
            if i:
                for j in range(len(row)-1):self.face(k,prev[j],row[j],row[j+1],prev[j+1])
            prev=row
    def branch(self,verts,radii,k,n=6):
        # Short twigs and petioles have a closed cap on each end.
        ps=np.array(verts)
        for i,(p,r)in enumerate(zip(ps,radii)):
            u=ps[min(i+1,len(ps)-1)]-ps[max(0,i-1)]
            u/=np.linalg.norm(u)
            v=np.cross(u,[0,0,1]if abs(u[2])<.95 else[0,1,0]);v/=np.linalg.norm(v)
            w=np.cross(u,v);row=[]
            for j in range(n):
                a=tau*j/n;row.append(self.point(*(p+(v*cos(a)+w*sin(a))*r),.265+.325*i/(len(ps)-1)))
            if i:
                for j in range(n):self.face(k,prev[j-1],prev[j],row[j],row[j-1])
            else:self.face(k,*reversed(row))
            prev=row
        self.face(k,*row)
    def lowherb(self,x,y,z,scale=1.):
        r=self.rng;phi=r.uniform(0,tau)
        for i in range(r.randint(3,7)):
            a=phi+i*2.398+r.uniform(-.47,.47)
            L=r.uniform(.012,.054)*scale
            xf=x+L*cos(a);yf=y+L*sin(a);zf=z+r.uniform(.012,.04)*scale
            self.branch([(x,y,z),(x+L*.67*cos(a),y+L*.67*sin(a),zf+.0014),(xf,yf,zf)],[.00075,.00065,.00054],'萌出薄片',5)
            count=r.choice([1,1,2,3])
            for j in range(count):
                self.lamina(xf,yf,zf,a+(j-(count-1)/2)*1.83,r.uniform(.013,.036)*scale,r.uniform(.011,.025)*scale,r.uniform(.001,.019)*scale,
                    '匍生圆叶',r.uniform(.31,.97),r.uniform(-1.,1.),n=5)
    def object(self,title,component):
        a=np.array(self.pts,dtype=float)
        center=np.round(a.mean(0)) if component else np.zeros(3)
        m=bpy.data.meshes.new(title)
        m.from_pydata((a-center).tolist(),[],self.faces);m.update()
        for k in self.slots:m.materials.append(tissue(k))
        m.polygons.foreach_set('material_index',np.array(self.indices,'i'))
        m.polygons.foreach_set('use_smooth',np.ones(len(self.faces),bool))
        m.attributes.new('tone_171','FLOAT','POINT').data.foreach_set('value',np.array(self.hues,dtype='f'))
        m.update()
        obj=bpy.data.objects.new(title,m);obj.location=center
        obj['evidence_state']='inferred'
        if component:obj['component_id']=component
        return obj
def leaf_floor(j,category):
    g=Organic(51171+j*23+category*981);r=g.rng
    # Deliberately sparse at a single point. Density and wear vary spatially downstream.
    if category==0:
        for i in range(r.randint(1,4)):
            k=r.choice(['叶碎干边','红褐落叶']);d=r.uniform(0,tau)
            l=r.uniform(.026,.103)
            a=r.uniform(.002,.081)if i else 0.
            x=a*cos(d);y=a*sin(d)
            g.lamina(x,y,-.00068,d,l,r.uniform(.014,.048),r.uniform(-.001,.009),k,.37,r.uniform(-.72,.72),n=6)
            g.branch([(x-.01*cos(d),y-.01*sin(d),-.0006),(x,y,.0001),(x+.015*cos(d),y+.015*sin(d),.003)],[.00045,.00064,.00042],'旧枝棕壳',5)
    if category==1:
        for j in range(r.randint(2,7)):
            dx=r.uniform(-.041,.041);dy=r.uniform(-.036,.036)
            g.chip(dx,dy,-.00043,r.uniform(.005,.016),r.uniform(.21,.57),r.choice(['褐灰砂土','根际小土块']),.25,7)
    if category==2:g.lowherb(0.,0.,-.0046,r.uniform(.57,1.12))
    if category==3:
        a=r.uniform(.037,.102)
        g.branch([(-a,.013,.0013),(-.04,.005,.003),(.0,.0,.0014),(a*.38,-.002,.0017),(a,.013,.0036)],
           [.0032,.0027,.0023,.0018,.0011],'旧枝棕壳',7)
        g.branch([(-.02,.003,.0018),(.0,.021,.0021),(.021,.034,.003)],[.002,.0012,.00065],'旧枝棕壳',6)
    return g
