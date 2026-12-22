from sector27 import *
import shapely as sh
from shapely.geometry import shape,Point,LineString,Polygon
from collections import Counter
import math,random
from math import sin,cos,pi,tau
sys.path.insert(0,str(HALL))
import kit
existing=read(TEMP/'windows.json.gz')
# Each house retains its own frozen geometry. Exposure and the count of openings refer to the saved face groups.
# Scope is an upgrade of local window and roof components only, still classed as context.
# near/front edges, balcony stacks, canopy depth, roof equipment types, milled finish age, plaster colour.
arr={
'000181':([0,1],{0:[1,2,6,7,12,13,18,19,22],2:[4,10,15,21]},.57,'sheds',.75,'b0a59b'),
'000166':([1,3],{1:[0,4,5,9,10,14],3:[1,5,10,14]},.39,'rail',.58,'c19482'),
'000170':([0,2],{0:[1,2,6,7],2:[0,4,8]},.42,'sheds',.71,'b89e90'),
'000034':([1,3],{1:[2,5,8,11],3:[0,3,7,10]},.32,'rail',.47,'c4b8af'),
'000232':([0,2],{0:[0,1,5,6]},.34,'sheds',.82,'ad9988'),
'000188':([0,2],{0:[2,3,6],2:[0,4,7]},.27,'rail',.62,'c59180'),
'000239':([0,1,5],{1:[0,3,7],6:[1,7]},.48,'tanks',.44,'bcb7b2'),
'000077':([27,7,18],{7:[1,4],18:[0,2],3:[0,3],28:[1,4]},.46,'high',.34,'d1b8ae'),
'000079':([2,6,10,15],{2:[0,2,5],10:[0,3,5],29:[1]},.41,'sheds',.67,'c6bab1'),
'000225':([0,1,7,8,9,15,16],{0:[0,3],1:[2],8:[0,3],16:[0,3]},.52,'high',.31,'d4beb3'),
'000219':([1,6,8],{6:[0,3,8,10,15,18,20],4:[2,6,9,13,17],2:[0,5,10,15,18]},.37,'tanks',.47,'c2c3bd'),
'000174':([0,1,2,3],{0:[1,6],2:[3,4],3:[0,3]},.29,'service',.73,'b7aea1'),
'000177':([1,3],{3:[2,5,6,10,11,14],1:[0,4,8,12]},.31,'sheds',.62,'bd9d8e'),
'000257':([0,1,5],{0:[2,4,8],5:[0,3,6,10,12]},.54,'rail',.71,'b7a18f'),
'000275':([0,2,3],{},.41,'service',.45,'b99d8b'),
'000134':([0,3,9,11,12,13,14],{},.43,'tanks',.37,'d2b5aa'),
'000293':([0,5,7,8,9,14,23],{},.31,'high',.55,'c4b3a2')}
class Accents:
 def __init__(self,code):
    self.code=code;self.v=[];self.f=[];self.m=[];self.counts=Counter()
 def put(self,mat,mesh):
    v,f=mesh
    if not len(v):return
    n=len(self.v)
    self.v.extend(v);self.f.extend([(n+a[0],n+a[j],n+a[j+1])for a in f for j in range(1,len(a)-1)]);self.m.extend([mat]*(len(self.f)-len(self.m)))
 def orient(self,center,u,n):
    self.p=kit.Plane(center[:2],u,n);self.h=float(center[2])
 def bar(self,ma,x,w,y,d,z,h):
    self.put(ma,self.p.block(x-w*.5,z+self.h,x+w*.5,z+self.h+h,y-d*.5,y+d*.5))
 def pt(self,x,y,z):return self.p.xyz(x,self.h+z,y)
 def pipe(self,ma,pts,r,n=9):self.put(ma,kit.rod([self.pt(*p)for p in pts],r,n))
 def save(self):
    mats=sorted(set(self.m));ix={v:i for i,v in enumerate(mats)};f=np.asarray(self.f,dtype='i');v=np.asarray(self.v,dtype='f');t=v[f]
    good=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)>1.e-9
    np.savez_compressed(TEMP/('ac'+self.code+'.npz'),v=v,f=f[good],mi=np.asarray([ix[k]for k in self.m],'i')[good])
    return dict(mats=mats,points=len(self.v),faces=int(good.sum()),counts=dict(self.counts))
def guard(b,L,H,depth,rails,sun):
 w=L+.411
 b.bar('edge',0,w,depth*.5,depth+.116,-.169,.135)
 b.bar('chalk',0,w+.065,depth+.031,.103,-.159,.133)
 if rails:
    b.bar('metal',0,w-.051,depth+.003,.024,.903,.038)
    b.bar('metal',0,w-.05,depth+.003,.021,.107,.026)
    for x in np.linspace(-w/2+.047,w/2-.047,max(8,round(w/.143))):
        b.bar('alu',x,.014,depth+.003,.016,-.042,.959)
    for s in [-1,1]:
        x=s*(w*.5-.036)
        b.bar('metal',x,.058,depth,.058,-.042,1.001)
        b.bar('metal',x,.031,depth*.5-.021,depth+.069,.903,.036)
        b.bar('alu',x,.025,depth*.5-.025,depth+.062,.105,.029)
        for y in np.arange(.088,depth-.05,.138):b.bar('alu',x,.016,y,.017,-.042,.96)
 else:
    b.bar('lime',0,w,depth-.029,.131,-.039,.869)
    b.bar('chalk',0,w+.037,depth-.035,.175,.821,.066)
    for s in [-1,1]:b.bar('edge',s*(w*.5-.066),.133,depth*.49,depth,-.04,.912)
 if sun:
    b.bar('metal',0,w-.12,depth*.66,.031,H+.171,.034)
    for x in [-w*.42,w*.42]:b.bar('metal',x,.022,depth*.33-.027,depth*.67+.053,H+.158,.064)
 b.counts['rails'if rails else 'solid']+=1
def appliance(b,L,H,side,colour,rng):
 x=side*(L*.5-.34);z=-.722
 for d in [-.302,.302]:
    b.bar('metal',x+d,.047,.184,.478,z-.053,.053)
    b.bar('metal',x+d,.049,-.009,.095,z-.37,.391)
    b.pipe('metal',[(x+d,.021,z-.345),(x+d,.366,z-.038)],.02,6)
 b.bar(colour,x,.816,.233,.33,z,.508)
 b.bar('edge',x,.832,.23,.35,z+.494,.027)
 b.bar('grille',x-.096,.469,.405,.021,z+.035,.435)
 for j in range(9):b.bar('alu',x-.096,.469,.422,.014,z+.061+.046*j,.008)
 for j in [-1,0,1]:b.bar('alu',x-.096+j*.127,.009,.425,.018,z+.043,.415)
 for j in range(8):b.bar('shadow',x+.28,.139,.404,.011,z+.081+.048*j,.016)
 b.bar('blue',x+.271,.134,.409,.017,z+.439,.027)
 p=x+side*.413
 b.pipe('pipe',[(p-side*.015,.231,z+.157),(p+side*.067,.231,z+.157),(p+side*.113,.211,z+.164),(p+side*.142,.17,z+.22),(p+side*.148,.116,z+.315),(p+side*.151,.05,z+.336),(p+side*.153,-.062,z+.337)],.023)
 b.counts['AC']+=1
def group(k):
 front,stacks,awning,rtype,age,shade=arr[k]
 src=forms[k];b=Accents(k);rng=random.Random(1986+int(k)*91)
 rows=existing[k];field=shape(bodies[k]['shape'])
 for o in rows:
    s=o['side'];j=o['bay'];lev=o['level']
    if field.boundary.distance(Point(np.mean(src['side_counts'][s]['edge'],axis=0)))>.08:continue
    if s not in front and s not in stacks and src['side_counts'][s]['to_road_m']>16:continue
    H=o['H'];L=o['length'];b.orient(o['pt'],o['u'],o['n']);first=lev==0
    if H<.76:continue
    # The outward pane is measured at +47 mm from each original mass wall. Clip frames into its shadow return.
    b.bar('alu',0,L+.06,.015,.072,H-.017,.047)
    b.bar('frame',0,L+.058,.015,.072,-.023,.044)
    for side in [-1,1]:b.bar('frame',side*(L/2+.007),.043,.012,.076,.006,H-.009)
    if L>1.14:b.bar('alu',0,L,.030,.032,H*.721,.036)
    if L>1.98:
        for x in (-.26*L,.26*L):b.bar('sill',x,.019,.015,.038,.01,H-.02)
    b.counts['retained_window']+=1
    if first and L>1.24 and (s in front or rng.random()<.33):
        for x in np.linspace(-L*.5+.064,L*.5-.064,int(L/.131)):b.bar('iron',x,.012,.122,.012,.021,H-.036)
        for z in [.023,H*.49,H-.042]:b.bar('metal',0,L+.086,.117,.023,z,.022)
        for sign in [-1,1]:b.bar('metal',sign*L*.5,.027,.045,.18,.009,H-.015)
        b.counts['safe']+=1
    if L>1.54 and (j in stacks.get(s,[]) and lev>=1):
        guard(b,L,H,min(.823,.452+awning*.582),k not in ['000077','000225','000239','000219'],lev<=4)
    elif L>1.36 and lev and ((j*5+lev*7+s+int(k))%9 in (0,1,5) or (s in front and rng.random()<.143)):
        appliance(b,L,H,1 if (j+lev)%2 else -1,rng.choice(['cream','lime','faded']),rng)
    if L>1.38 and lev<5 and (j+2*lev+s+int(k))%6==0 and j not in stacks.get(s,[]):
        w=L+.22;z=H+.154
        for sign in (-1.,1.):
            x=sign*(L*.42)
            b.pipe('metal',[(x,-.061,z+.14),(x,awning-.065,z-.062)],.016)
        b.put(rng.choice(['smoke','sea','edge']),kit.loft([[b.pt(u,y,z+h+d)for u,d in [(-w/2,0),(w/2,0),(w/2,.043),(-w/2,.043)]]for y,h in [(-.058,.062),(awning,-.084)]]))
        b.bar('metal',0,w+.023,awning,.033,z-.099,.053)
        b.counts['shade']+=1
 result=b.save()
 result.update(dict(code=k,evidence='inferred',shade=shade,age=age,stacks=stacks,front=front,roof=rtype))
 return result
if __name__=='__main__':
 out=[]
 for k in arr:
    row=group(k);out.append(row);print(k,row['faces'],row['counts'],flush=True)
 write(TRACE/'保存窗位配件.json',out)
