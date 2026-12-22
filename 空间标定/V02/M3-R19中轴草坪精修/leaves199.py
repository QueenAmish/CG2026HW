"""Small physical ground plants with separate blades, no camera-facing cards."""
from pathlib import Path
import sys,bpy,random,math,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context199 import *
from mathutils import Vector
from math import pi,tau,sin,cos,sqrt
Z=Vector((0,0,1))
def axis(a):return Vector((cos(a),sin(a),0))
names={'tuft':'林下弧垂细叶','edge':'低矮侧芽','rush':'短叶匍匐茎','tiny':'草间小叶','creep':'三出复叶','frond':'浅羽叶','dry':'曲边枯叶','seed':'果壳','chip':'细砾','stalk':'细枝断梢'}
def layer(name,living):
 m=bpy.data.materials.new('R199 · '+name);m.use_nodes=True;m.diffuse_color=(.083,.16,.039,1)if living else(.159,.099,.052,1)
 m.roughness=.77;g=m.node_tree;b=g.nodes['Principled BSDF'];b.location=(-70,90);o=g.nodes['Material Output'];o.location=(584,85)
 def nd(t,x,y):q=g.nodes.new('ShaderNode'+t);q.location=(x,y);return q
 L=g.links.new;geo=nd('NewGeometry',-1481,150)
 col=nd('VertexColor',-1307,483);col.layer_name='R199叶基与尖'
 n=nd('TexNoise',-1119,142);n.inputs['Scale'].default_value=219. if living else 347.;n.inputs['Detail'].default_value=2.35;L(geo.outputs['Position'],n.inputs[0])
 v=nd('MixRGB',-630,428);v.blend_type='MULTIPLY';v.inputs[0].default_value=.288;L(col.outputs[0],v.inputs[1]);L(n.outputs[0],v.inputs[2])
 L(v.outputs[0],b.inputs[0]);b.inputs['Specular IOR Level'].default_value=.208 if living else .27
 rg=nd('MapRange',-550,116);rg.inputs[3].default_value=.499 if living else .693;rg.inputs[4].default_value=.824 if living else .941
 L(n.outputs[0],rg.inputs[0]);L(rg.outputs[0],b.inputs['Roughness'])
 bump=nd('Bump',-303,-284);L(n.outputs[0],bump.inputs['Height']);bump.inputs['Strength'].default_value=.204;bump.inputs['Distance'].default_value=.000447 if living else .00092
 L(bump.outputs[0],b.inputs['Normal'])
 if living:
    t=nd('BsdfTranslucent',39,-551);L(v.outputs[0],t.inputs[0]);L(bump.outputs[0],t.inputs['Normal'])
    mix=nd('MixShader',339,142);mix.inputs[0].default_value=.278;L(b.outputs[0],mix.inputs[1]);L(t.outputs[0],mix.inputs[2]);L(mix.outputs[0],o.inputs[0])
 return m
class Plant:
 def __init__(self,kind,k):
    self.v=[];self.c=[];self.f=[];self.kind=kind;self.k=k
    self.g=random.Random(921749+list(names).index(kind)*512+k);self.R=self.g.uniform
 def point(self,p,c):
    i=len(self.v);self.v.append(tuple(p));self.c.append((*np.maximum(.0001,np.asarray(c)),1.));return i
 def bridge(self,a,b,loop=False):
    for i in range(len(a)if loop else len(a)-1):
        j=(i+1)%len(a);self.f.append((a[i],a[j],b[j],b[i]))
 def stem(self,path,r1,r2,c):
    ps=[Vector(p)for p in path];last=None;ref=None
    for j,p in enumerate(ps):
        t=(ps[min(j+1,len(ps)-1)]-ps[max(0,j-1)]).normalized()
        if ref is None:ref=t.orthogonal().normalized()
        else:ref=(ref-ref.dot(t)*t).normalized()
        side=t.cross(ref);radius=r1+(r2-r1)*j/(len(ps)-1)
        ring=[self.point(p+(ref*cos(a*tau/5)+side*sin(a*tau/5))*radius,c)for a in range(5)]
        if last:self.bridge(last,ring,True)
        else:self.f.append(tuple(reversed(ring)))
        last=ring
    self.f.append(tuple(last))
 def blades(self):
    r=self.R;k=self.k;kind=self.kind
    # A radial crown is built from sheaths. Inner shoots stay upright, old leaves turn down.
    shades=[(.104,.216,.098),(.137,.254,.132),(.123,.222,.092),(.106,.185,.089),(.152,.223,.116),(.061,.163,.081)]
    col=np.array(shades[k])
    total={'tuft':32,'edge':21,'rush':13}[kind]+self.g.randint(-3,4)
    scale={'tuft':1.,'edge':.665,'rush':.414}[kind]
    if kind=='rush':col*=np.array((1.19,1.08,.72))
    angle0=r(0,tau)
    for j in range(total+{'tuft':24,'edge':16,'rush':4}[kind]):
        bud=j>=total
        t0=(j+.64)/total if not bud else r(.163,1.)
        az=angle0+j*2.39996+r(-.447,.447);A=axis(az);N=axis(az+pi/2)
        offset=axis(angle0+tau*((j-total)//8)/3)*(.077*scale)if bud else Vector((0,0,0))
        origin=offset+A*(.005+.022*t0)*scale+N*r(-.011,.011)*scale-Z*.008
        spread=r(.563,.808)if bud else 1.
        span=(.078+.097*t0)*r(.813,1.088)*scale*spread;H=(.103-.028*t0)*r(.78,1.115)*scale*spread
        width=r(.0034,.00529)*(scale**.73);d=r(-.064,.064)*scale;tw=r(-1.355,1.355)
        fall=(1.03+.714*t0)*r(.801,1.008);dry=r(0,1)<(.129 if k==4 else .072)
        rgb=(np.array((.219,.134,.05)) if dry else col)*r(.674,1.204)
        scorched=r(.69,.981)if r(0,1)<.296 else 1.5
        last=None
        steps=5 if bud else 8
        for n in range(steps+1):
            u=n/steps
            mid=origin+A*(span*(.246*u+.754*u**1.63))+N*d*(u**2.26)+Z*(H*(1.89*u-fall*u**2.31)+.006*u)
            tangent=(A*(span*(.246+1.23*u**.63))+N*d*2.26*u**1.26+Z*(H*(1.89-fall*2.31*u**1.31)+.006)).normalized()
            q=tangent.cross(N).normalized();v=q.cross(tangent).normalized()
            T=v*cos(tw*u)+q*sin(tw*u);W=tangent.cross(T).normalized()
            w=width*(.52+.62*sin(pi*min(1.,u+.093))**.577)*(max(.041,1.-u**4.32))
            tone=rgb*(.29+.805*sin(u*1.84)**.692)
            if u>scorched:tone=np.array((.221,.169,.061))*r(.83,1.12)
            row=[self.point(mid+T*w*h+W*(w*.223*(1-abs(h))),tone*(1.185 if not h else .961))for h in ((-1,1) if bud else (-1,0,1))]
            if last:self.bridge(last,row)
            last=row
 def leaflet(self,o,a,len0,w,h,c,curve=.0,heart=False,dry=False):
    A=axis(a);N=axis(a+pi/2);r=self.R;tw=r(-.73,.73);old=None;segments=9 if dry else 6
    for j in range(segments+1):
        t=j/segments;u=.008+t*.984
        mid=o+A*len0*t+N*curve*sin(pi*t)+Z*(h*t+w*.427*sin(pi*t))
        width=w*max(.028,sin(pi*(u**(1.94 if heart else 1.07)))**(.479 if heart else .77))
        row=[]
        for i in (-1,-.46,0,.46,1):
            wr=width*i;turn=t*tw
            offset=Z*(.272*abs(wr)+wr*sin(turn)+(.00184*sin(15*t+i*2)*abs(i)if dry else 0))
            tip=(-.242*len0*t**4*(1-abs(i)))if heart else 0.
            p=mid+A*tip+N*(wr*cos(turn))+offset
            if dry:p.z=max(.001,p.z)
            row.append(self.point(p,c*(.77+.26*t)*(.883 if i else 1.24)))
        if old:self.bridge(old,row)
        old=row
 def runner(self):
    r=self.R;is3=self.kind=='creep';col=np.array([(.105,.225,.032),(.078,.21,.046),(.119,.244,.061),(.083,.184,.036),(.139,.23,.045),(.044,.136,.048)][self.k])
    for i in range(5 if is3 else 4):
        az=2.4*i+r(-.462,.462)
        p=axis(az)*r(.011,.049 if is3 else .031)+Z*r(.022,.059 if is3 else .043)
        self.stem([-Z*.006,p*.45-Z*.004,p],.00126,.00068,col*.647)
        for j in range(3 if is3 else 2):
            a=az+tau*j/3 if is3 else az+j*2.672
            self.leaflet(p,a,r(.021,.035),r(.008,.0133)if is3 else r(.006,.009),r(-.008,.021),col*r(.826,1.21),heart=is3)
 def fern(self):
    r=self.R;col=np.array((.044,.145,.040))*r(.77,1.43)
    for j in range(4):
        ang=j*2.398+r(-.45,.45);A=axis(ang);L=r(.083,.137);H=r(.054,.124)
        def point(t):return A*(L*t)+Z*(H*(1.65*t-.96*t**2)-.005)
        self.stem([point(i/12)for i in range(13)],.00194,.00084,col*.707)
        for i in range(2,12):
            t=i/12
            for e in (-1,1):
                self.leaflet(point(t),ang+e*(1.43-.888*t),.028*sin(pi*t)**.719,.0056,.0063,col*r(.79,1.17))
 def fallen(self):
    r=self.R
    c=np.array([(.148,.082,.028),(.234,.116,.027),(.137,.108,.041),(.223,.187,.079),(.104,.057,.019),(.32,.171,.029)][self.k])*r(.854,1.083)
    if self.kind=='dry':
        l=r(.058,.104);start=Vector((-l*.5,0,.0012));w=l*r(.138,.235)
        self.leaflet(start,0,l,w,r(-.0012,.0056),c,.0018,False,True)
        self.stem([(-l*.628,0,.001),start,(0,.0018,w*.425+.0021)],.00078,.0004,c*.61)
    elif self.kind=='stalk':
        self.stem([(-.066,.011,.002),(-.019,.002,.004),(.014,-.002,.001),(.06,-.005,.006)],.0027,.00114,c*.47)
        self.stem([(-.02,.002,.004),(-.004,.017,.007),(.008,.031,.011)],.0016,.00093,c*.424)
    else:
        if self.kind=='chip':c=np.array((.107,.077,.051))*r(.492,1.71)
        p=None
        for z,h in [(-.003,.57),(.001,1.),(.005,.69),(.007,.18)]:
            row=[self.point((.011*h*cos(a*.7854)*r(.833,1.15),.0064*h*sin(a*.7854)*r(.93,1.117),z),c*r(.828,1.12))for a in range(8)]
            if p:self.bridge(p,row,True)
            else:self.f.append(tuple(reversed(row)))
            p=row
        self.f.append(tuple(p))
 def mesh(self,mat):
    t=self.kind
    if t in ('tuft','edge','rush'):self.blades()
    elif t in ('tiny','creep'):self.runner()
    elif t=='frond':self.fern()
    else:self.fallen()
    name=names[t]+' '+str(self.k);m=bpy.data.meshes.new(name)
    m.from_pydata(self.v,[],self.f);m.update();m.materials.append(mat)
    a=m.color_attributes.new(name='R199叶基与尖',type='BYTE_COLOR',domain='POINT')
    a.data.foreach_set('color',np.array(self.c,'f').ravel());m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),'?'))
    return m
def tag(o,kind,k):
    o['part_id']='R199-HERB-'+kind;o['entity_id']='R199/'+kind;o['component_id']='R199/'+kind+'/'+k
    o['geometry_revision']='R19.9';o['evidence_state']='inferred'
def bank():
 live=layer('叶片正面和透射',True);dead=layer('腐屑与果壳',False)
 col=bpy.data.collections.new('R199 · 低草原型库');rows=[]
 for j,kind in enumerate(names):
    for i in range(6):
        m=Plant(kind,i).mesh(live if j<6 else dead)
        k=j*6+i;obj=bpy.data.objects.new(f'{k:02d} · '+m.name,m);col.objects.link(obj);tag(obj,'库',str(k))
        v=np.array([q.co[:] for q in m.vertices]);rows.append([kind,i,float(np.linalg.norm(v[:,:2],axis=1).max()),float(v[:,2].max()),float(v[:,2].min()),len(m.polygons)])
 graph=bpy.data.node_groups.new('R199 · 林下草层实体实例','GeometryNodeTree')
 graph.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
 graph.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
 def nd(t,x,y):
    q=graph.nodes.new(t);q.location=(x,y);return q
 L=graph.links.new;inp=nd('NodeGroupInput',-644,432);out=nd('NodeGroupOutput',265,473);inst=nd('GeometryNodeInstanceOnPoints',-21,470)
 L(inp.outputs['Geometry'],inst.inputs['Points']);info=nd('GeometryNodeCollectionInfo',-624,189)
 info.inputs['Collection'].default_value=col;info.inputs['Separate Children'].default_value=True;info.inputs['Reset Children'].default_value=True
 L(info.outputs[0],inst.inputs['Instance']);inst.inputs['Pick Instance'].default_value=True
 for j,(attr,pin,ty)in enumerate([('r199_form','Instance Index','INT'),('r199_spin','Rotation','FLOAT_VECTOR'),('r199_scale','Scale','FLOAT_VECTOR')]):
    a=nd('GeometryNodeInputNamedAttribute',-301,198-227*j);a.data_type=ty;a.inputs['Name'].default_value=attr
    L(a.outputs['Attribute'],inst.inputs[pin])
 L(inst.outputs['Instances'],out.inputs['Geometry'])
 save9('植株原型',rows);return graph,rows
