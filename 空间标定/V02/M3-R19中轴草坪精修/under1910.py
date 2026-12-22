"""Local, graduated planting. New small plants are actual geometry instanced on the survey surface."""
from pathlib import Path
import bpy,sys,numpy as np,collections,random
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context1910 import *
from base19 import note,key
from leaves199 import Plant,axis,Vector,tau,cos,sin,pi,Z
from mathutils import Quaternion
import herb199
def mark(o,k,src):
 o['part_id']='R1910-'+k.split('/')[0];o['entity_id']='CENTRAL-LAWN-1910';o['component_id']='R1910/'+k
 o['geometry_revision']='R19.10';o['source']=src;o['evidence_state']='inferred'
def save_mesh(a,ma,label):
 m=bpy.data.meshes.new(label);m.from_pydata(a.v,[],a.f);m.update();m.materials.append(ma)
 color=m.color_attributes.new(name='R199叶基与尖',type='BYTE_COLOR',domain='POINT');color.data.foreach_set('color',np.array(a.c,'f').ravel())
 m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),'?'));return m
class Field(Plant):
 def leaf(self,p,phi,L,w,lift,sag,c,thin=False):
    A=axis(phi);B=axis(phi+pi*.5);tw=self.R(-.58,.58);off=self.R(-.32,.32)*L
    prev=None
    for j in range(8):
        u=j/7.;v=p+A*(u*L)+Z*(lift*u-sag*u*u)+B*off*sin(u*pi)
        wid=w*max(.036,sin((u**.86 if thin else u**1.32)*pi)**(.754 if thin else .63))
        left=B*cos(tw*u)+Z*sin(tw*u)
        row=[self.point(v+left*a*wid+Z*(abs(a)*wid*.231+wid*.11*(a==0)),c*(.618+.489*u+.189*(a==0)))for a in (-1,0,1)]
        if prev:self.bridge(prev,row)
        prev=row
 def creeper(self,kind):
    rng=self.R
    if kind==0:
        # Soft runners drift out from a common rooting point. Each petiole bears an opposite pair.
        c=np.array(self.g.choice([(.119,.243,.041),(.059,.166,.025),(.091,.217,.038),(.176,.326,.063)]))
        for j in range(4):
            az=j*2.4+rng(-.49,.48);l=rng(.055,.108)
            pp=[axis(az+.29*sin(t*pi))*l*t+Z*(.012*t+.009*sin(2.5*t)-.005*(t==0)) for t in np.linspace(0,1,5)]
            self.stem(pp,.00168,.00061,c*.47)
            for i,p in enumerate(pp[1:]):
                tip=p+Z*rng(.008,.036)
                self.stem([p,tip],.00081,.00045,c*.73)
                for e in (-1,1):
                    self.leaf(tip,az+i*.8+e*1.38,rng(.026,.046),rng(.009,.018),rng(.014,.038),.019,c*rng(.79,1.16))
        if self.k in [1,6]:
            pt=pp[2]+Z*.094
            self.stem([pp[2],pt],.00108,.00076,c)
            for j in range(9):self.leaf(pt,j*tau/9,.014,.0045,.009,.006,np.array([.883,.553,.029]))
            self.stem([pt,pt+Z*.004],.0041,.0031,np.array([.59,.248,.017]))
    if kind==1:
        # Low flowing tangle with sparse warm tips, not isolated upright spikes.
        for j in range(12):
            az=tau*j/12+rng(-.44,.44);s=axis(az)*rng(.014,.105)-Z*.006
            c=np.array(self.g.choice([(.121,.204,.052),(.085,.161,.023),(.218,.237,.055),(.131,.215,.053)]))
            for i in range(6):
                beta=i*2.4+rng(-.32,.32)
                h=rng(.043,.094)
                self.leaf(s,beta,rng(.038,.088),rng(.0021,.00375),h,h*rng(.4,.839),c*rng(.66,1.2),True)
    if kind==2:
        for j in range(9):
            az=2.4*j+rng(-.39,.39);s=axis(az)*rng(.004,.043)-Z*.008
            c=np.array(self.g.choice([(.052,.14,.015),(.133,.233,.029),(.207,.302,.039),(.091,.16,.016)]))
            self.leaf(s,az,rng(.067,.127),rng(.018,.032),rng(.114,.203),.098,c,True)
    if kind==3:
        # Young hedge with opposing mature leaves, tighter new growth at the tips.
        c=np.array(self.g.choice([(.038,.113,.016),(.06,.154,.013),(.034,.148,.022)]))
        for j in range(6):
            az=2.385*j+rng(-.312,.312);A=axis(az);B=axis(az+pi/2);h=rng(.205,.428)
            pp=[A*(.113*t)+B*(.035*sin(4*t))+Z*(h*t-.012) for t in np.linspace(0,1,10)]
            self.stem(pp,.0063,.00162,np.array([.124,.073,.041]))
            for i,p in enumerate(pp[3:]):
                a=az+i*2.315
                for e in (-1,1):
                    self.leaf(p,a+e*1.32,rng(.044,.087),rng(.013,.024),rng(.024,.076),.028,c*(.79+.101*i)*rng(.79,1.26))
                if i>=5:self.leaf(p,a,rng(.042,.064),.013,.084,.033,np.array((.183,.31,.047)))
def bank():
 lib=bpy.data.collections.new('R1910 · 林边与庭院实叶');ma=bpy.data.materials['R199 · 叶片正面和透射']
 profiles=[];styles=['匍匐对叶','灌丛细茬','新生阔叶','北门矮木']
 for i in range(4):
    for k in range(8):
        a=Field('tuft',k)
        a.g.seed(410700+i*859+k*107);a.creeper(i);name=f'{i*8+k:02d} · '+styles[i]
        ob=bpy.data.objects.new(name,save_mesh(a,ma,name));lib.objects.link(ob);mark(ob,'原型/'+str(i*8+k),'305NW / 501N')
        q=np.array(a.v);profiles.append([i,k,float(np.linalg.norm(q[:,:2],axis=1).max()),float(q[:,2].min()),float(q[:,2].max())])
 g=bpy.data.node_groups['R199 · 林下草层实体实例'].copy();g.name='R1910 · 庭院与树缘小叶'
 next(n for n in g.nodes if n.bl_idname=='GeometryNodeCollectionInfo').inputs['Collection'].default_value=lib
 return g,profiles
def host(group,gn,site,label,values,ref):
 if not values:return
 points,forms,rot,sizes,radii=zip(*values)
 m=bpy.data.meshes.new('实叶 · '+label);m.from_pydata(points,[],[]);m.update()
 for ty,n,q,prop in [('INT','r199_form',forms,'value'),('FLOAT_VECTOR','r199_spin',rot,'vector'),('FLOAT_VECTOR','r199_scale',sizes,'vector'),('FLOAT','r199_radius',radii,'value')]:
    m.attributes.new(n,ty,'POINT').data.foreach_set(prop,np.array(q,'i'if ty=='INT'else'f').ravel())
 ob=bpy.data.objects.new(label,m);group.objects.link(ob);mark(ob,site+'/'+label,ref)
 ob.modifiers.new('落地叶层','NODES').node_group=gn;return ob
def grow(s,group):
 h,extra=herb199.index(s);gn,radii=bank()
 rng=random.Random(19107219);u=rng.uniform;info={}
 # Analyse the unmodified soil and the actual apron, landing, path and parking meshes.
 for k,name,ref,x1,x2,y1,y2,steps,height in [
      ('305','希伦高屋 · 林下西坡','305NW',-11.44,-1.52,5.93,14.51,6300,20.67),
      ('305','希伦高屋 · 柱东','305NW',1.58,11.42,5.93,12.45,4540,20.7),
      ('501','501 · 北窗密植','501N',-10.81,10.81,5.59,9.38,3470,15.2),
      ('279','护养院 · 西缘侧芽','279SW',-15.94,-6.78,-5.9,3.23,2310,19.6),
      ('mt','马丁堂 · 林缘浅茬','MT-W1',-5.28,-2.73,3.94,12.37,985,19.1)]:
    values=[];hits=[];count=collections.Counter()
    for a in range(steps):
        x=u(x1,x2);y=u(y1,y2);w=.26*sin(2.15*x-1.78*y)+.24*cos(1.37*x+1.81*y)+.18*cos(4.27*y+.64*x)+.138*sin(7.12*x+3.123*y)
        if k=='305':
            if abs(x)<2.244 and y<9.32:continue
            if abs(x)<1.641:continue
            if min(math.hypot(x+3.078,y-6.59),math.hypot(x-2.912,y-9.72))<.219:continue
            horizon=10.61+1.17*cos(.71*x)+.56*sin(1.45*x)+.62*w
            field=max(.0,min(1.,(horizon+2.87-y)/3.956))
            feather=min(1.,max(.0,(11.55-abs(x)+.421*w)/1.329))
            density=field*(.842+.46*w)*feather
            if rng.random()>density:continue
            roll=rng.random()
            typ=1 if roll<.437 or y>horizon+.36 else 0 if roll<.901-.13*w else 2
            fac=u(.669,1.023)*(.98+.25*w)*(.76+.29*field)
        elif k=='501':
            if abs(x)<1.642 or (1.029<x<3.674 and y>7.724):continue
            if math.hypot(x-4.81,y-7.93)<.369:continue
            if y<7.853 and rng.random()<.31 and abs(x)<8.3:
                typ=3;fac=u(.64,1.002)*(.91+.153*w)
            elif rng.random()<.736+.186*w:typ=rng.choice([0,0,1,1,2]);fac=u(.73,1.1)
            else:continue
        else:
            if rng.random()>.69+.31*w:continue
            if k=='mt'and math.hypot(x+4.71,y-3.89)<.48:continue
            typ=rng.choice([1,1,0,1]);fac=u(.64,.995)*(.91+.131*w)
        form=typ*8+rng.randrange(8);r=radii[form][2]*fac
        X,Y=xy(k,x,y)
        z,kind,*_=h.hit(X,Y,height+1.09,height-1.02)
        if kind!='soil'or herb199.blockers(extra,X,Y,z):continue
        if k=='305' and y<5.74+r:continue
        grades=[];ok=True
        for t in range(6):
            i=X+r*cos(t*tau/6);j=Y+r*sin(t*tau/6)
            zz=herb199.ground(h,(i,j),z)
            if zz is None or abs(zz-z)>.062 or herb199.blockers(extra,i,j,zz):ok=False;break
            grades.append(zz)
        if not ok:continue
        normal=Vector((-(grades[0]-grades[3])/(2*r),-(grades[1]+grades[2]-grades[4]-grades[5])/(3.464*r),1.)).normalized()
        if normal.z<.959:continue
        rot=(Z.rotation_difference(normal)@Quaternion(Z,u(0,tau))).to_euler()
        p=(X,Y,z);values.append((p,form,list(rot),(fac,fac,fac*u(.782,1.077)),r))
        count[typ]+=1
    ob=host(group,gn,k,name,values,ref)
    info[k+'/'+name]=dict(name=ob.name,types=dict(count),count=len(values),ref=ref)
    note(name,len(values))
 keep10('草层',dict(sites=info,profiles=radii))
 return h
