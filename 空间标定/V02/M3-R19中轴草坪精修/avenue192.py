from pathlib import Path
import sys,math,random,collections,numpy as np,bpy,bmesh
sys.path.insert(0,str(Path(__file__).resolve().parent))
from grounds192 import *
from shoot191 import Bark,Geometry,leaflet,leafmat,flat,shoots_on_points,UP,tau,pi
from trees191 import stem
def bankof(form):return bpy.data.node_groups['中轴 · '+form+' · 叶簇实例']
def tag(o,k,desc,ref):
 o['component_id']='R192/GROVE/'+k;o['part_id']='R192-AXIS';o['entity_id']='SYSU-AXIS-GARDEN'
 o['geometry_revision']='R19.2';o['evidence']='photo_estimated';o['source']=ref;o['r192_role']=desc
def smooth(points,n=4):
 pts=[points[0]]+points+[points[-1]];result=[]
 for i in range(1,len(pts)-2):
    a,b,c,d=pts[i-1:i+3];r=(c-a)*.49;s=(d-b)*.49
    for j in range(n):
        t=j/n;result.append(b+(r+(3*(c-b)-r*2-s+(s+r+2*(b-c))*t)*t)*t)
 return result+[points[-1]]
def lime_bark():
 m=bpy.data.materials['R17 · CC0 扫描树皮 · fig'].copy();m.name='东侧老榕 · 树皮与下缘浅色残迹'
 tree=m.node_tree;n=tree.nodes.new;link=tree.links.new
 bs=next(q for q in tree.nodes if q.type=='BSDF_PRINCIPLED' and q.outputs[0].is_linked)
 p=bs.inputs['Base Color']
 a=n('ShaderNodeAttribute');a.attribute_name='r192_pale';a.location=(-370,-780)
 blend=n('ShaderNodeMixRGB');blend.location=(-70,-440)
 link(a.outputs['Fac'],blend.inputs[0])
 if p.is_linked:link(p.links[0].from_socket,blend.inputs[1])
 else:blend.inputs[1].default_value=p.default_value
 blend.inputs[2].default_value=(.46,.437,.393,1)
 link(blend.outputs[0],p)
 return m
def fig(col,h,mat,epimats,seq,k,point,H,W,side,bark):
 # side is the verge containing the root. u aims over the road, v along the avenue.
 rng=random.Random(1920037+17*k);U0=rng.uniform
 B=Vector(point);sideways=Vector((*(-side*E),0));ahead=Vector((*N,0))
 def q(u,v,z):return B+sideways*u+ahead*v+UP*z
 form='dark' if seq%3==0 else 'fork'
 body=Bark();ep=Geometry();tufts=[]
 rad=min(.81,max(.455,.071*W))
 axial=U0(-.62,.62)
 branchPt=q(U0(-.29,.21),axial,1.65 if k in [653,477,1409]else U0(1.92,2.54))
 master=smooth([B-UP*.20,B+UP*.135,q(.05,axial*.46,.84),branchPt])
 body.bough(master,rad,rad*.877,22,rng,0,1.61,.218)
 # Spreading flutes follow the measured lawn. Stop before crossing the paving or reaching a step.
 roots=0
 for j in range(17):
    d=flat(j*tau/17+U0(-.079,.079));x,y=point[:2];reach=U0(1.25,2.53)
    start=master[rng.randint(7,11)]+d*rad*.68
    path=[start];sw=flat(j*tau/17+1.5)
    for i in range(1,9):
        t=i/8;pos=B+d*(rad*.57+reach*t)+sw*(math.sin(pi*t)*U0(-.092,.092))
        z,kind,*_=h.hit(pos.x,pos.y,point[2]+1.)
        if kind!='soil' or abs(z-point[2])>.34:break
        pos.z=z+.129*(1-t)**3-.027;path.append(pos)
    if len(path)>2:
        path[-1].z-=.089
        body.bough(smooth(path,2),rad*U0(.24,.457),.017,8,rng,0,1.04,.161);roots+=1
 # Each limb runs to one of a set of directional crown shelves instead of radiating from a star.
 S=1 if seq%2==0 else -1
 controls=[
 [( .28, .25*S,2.38), (1.29,.65*S,3.30),(2.73,.96*S,3.84),(4.4,.62*S,4.11),(5.99,.97*S,4.93),(7.62,1.91*S,6.48)],
 [(-.85,.05,2.73),(-2.39,-.56,3.41),(-4.62,-.65,3.52),(-6.3,-1.2,4.33),(-7.21,-2.65,6.16)],
 [(-.25,1.52,3.48),(-1.16,2.53,4.46),(-1.34,4.07,5.81),(-.71,5.57,7.88)],
 [(.12,-1.65,3.17),(-.48,-2.8,3.91),(-.2,-4.61,4.97),(1.52,-6.17,6.34)],
 [(.75,-.38,4.20),(1.45,.32,5.37),(1.52,1.33,7.54),(.64,1.44,9.72)]]
 if k==653:
    controls[1]=[(-.45,-.58,2.81),(-2.1,-1.14,3.82),(-4.48,-1.28,3.61),(-6.1,-1.61,3.73),(-7.48,-1.68,4.82),(-9.22,-1.3,5.17),(-10.5,-1.1,6.25)]
    controls[0]=[(.74,.5,2.70),(1.33,1.24,3.92),(1.15,1.83,5.34),(2.54,2.18,5.71),(4.29,2.04,6.02),(6.89,2.39,7.12)]
 if k in [1409,477]:
    controls[0]=[(.27,.01,2.71),(.7,-.73,3.86),(1.93,-1.05,4.26),(3.61,-.88,4.37),(5.7,-.2,4.87),(7.59,-1.47,5.64),(8.62,-1.98,7.31)]
 leaders=[]
 def ferns(path,r):
    for _ in range(16):
        idx=rng.randrange(1,len(path)-1)
        p=path[idx];axis1=(path[idx+1]-path[idx-1]).normalized()
        up1=UP-axis1*axis1.dot(UP)
        if up1.length<.28:up1=sideways
        near=up1.normalized()
        foot=p+near*max(.022,r*(1-idx/len(path))*.91)
        for i in range(rng.randint(4,13)):
            az=rng.random()*tau;d=U0(.15,1.96)
            leaflet(ep,foot,az,d,rng,U0(.105,.386),U0(.015,.040),rng.randrange(3))
 for j,ctrl in enumerate(controls):
    path=[branchPt if j<3 else master[-rng.randint(1,3)]]
    for i,(u,v,z) in enumerate(ctrl):
        zh=z*H/12.3
        if k in [653,1409,477]and j<2:zh=z
        path.append(q(u*W/8.2+U0(-.27,.26),v*W/8.+U0(-.4,.4),max(2.77,zh)+U0(-.24,.27)))
    cur=smooth(path,5);leaders.append(cur)
    rr=rad*[.69,.68,.47,.49,.56][j];body.bough(cur,rr,.047,13,rng,0,1.04,.123);ferns(cur,rr)
    if j in (0,1,2):
        for b in range(3 if k in [477,1409,653]else 1):
            start=cur[rng.randint(5,len(cur)-2)]
            limit=2.76 if ((start-B).dot(sideways)>.28)else .95
            for l in range(rng.randint(5,11)):
                head=start+flat(U0(0,tau))*U0(.02,.111)
                down=U0(.34,max(.39,min(3.3,head.z-B.z-limit)))
                end=head-UP*down+flat(U0(0,tau))*U0(.06,.19)
                strand=stem(head,end,U0(0,tau),0.,rng,5,.028)
                body.bough(strand,U0(.006,.024),.0013,4,rng)
 for j in range(12):
    leader=leaders[j%5];ip=rng.randint(len(leader)//3,len(leader)-3);start=leader[ip]
    theta=2.399*j+seq*.83;R=W*U0(.50,1.02)
    Ht=H*U0(.58,.84) if j<9 else H*U0(.8,1.)
    if j>=9:R*=.35
    tip=q(math.cos(theta)*R,math.sin(theta)*R,Ht)
    if j in [0,1,3,4,7]:tip=leader[-1]+flat(theta)*1.22+UP*U0(.4,2.64);ip=len(leader)-4;start=leader[ip]
    tip.z=max(B.z+4.68,tip.z)
    path=stem(start,tip,theta,U0(.16,.72),rng,8,.113)
    body.bough(path,min(.17,.022+rad*.23*(1.-ip/len(leader))),.031,7,rng);ferns(path,.11)
    for b in range(5):
        p=path[4+b];a=theta+b*2.399+U0(-.42,.42)
        reach=U0(1.19,3.15);end=p+flat(a)*reach+UP*U0(.14,2.)
        end.z=max(B.z+4.2,min(end.z,B.z+H-.35))
        fork=stem(p,end,a,U0(.1,.65),rng,5,.12)
        body.bough(fork,.043,.013,5,rng)
        for i in range(5):
            origin=fork[i+1];beta=U0(0,tau)
            dest=origin+flat(beta)*U0(.63,1.79)+UP*U0(-.82,1.22)
            dest.z=max(B.z+3.31,dest.z)
            shoot=stem(origin,dest,beta,U0(-.19,.27),rng,3)
            body.bough(shoot,.016,.005,4,rng)
            for n in range(5):
                size=U0(.94,1.49)
                tufts.append((dest,rng.randrange(6),(size,size*U0(.92,1.29),size*U0(.72,1.28)),(U0(-.38,.38),U0(-.46,.37),beta+1.33*n)))
 lab='东道 · 古榕形 %02d'%seq
 m=body.materialize(lab,[mat])
 values=np.array(body.verts)
 local=values-np.array(B)
 lim=.79+.083*np.sin(local[:,0]*10.)+.057*np.cos(local[:,1]*11.4)
 alpha=np.clip((lim-local[:,2])/.09+.5,0,1)
 alpha*=np.clip(.49+.17*np.sin(local[:,1]*8.6+local[:,0]*6.)+.13*np.cos(local[:,0]*17.5-local[:,2]*3),.12,.66) if k in [477,1409,653,280] else .0
 m.attributes.new('r192_pale','FLOAT','POINT').data.foreach_set('value',alpha.astype('f'))
 o=bpy.data.objects.new(lab,m);col.objects.link(o);source='lane192_1,2,3,9,10 / A19 / CHM'
 tag(o,str(k)+'/wood','wood',source);o['r192_base']=list(point)
 epmesh=ep.mesh(lab+' · 枝上附生',epimats)
 eo=bpy.data.objects.new(epmesh.name,epmesh);col.objects.link(eo);tag(eo,str(k)+'/under','epiphytes',source)
 shoots=shoots_on_points(lab+' · 梢叶',tufts,bankof(form));col.objects.link(shoots);tag(shoots,str(k)+'/canopy','spray',source)
 return dict(site=k,anchor=point,form=lab,fans=len(tufts),root_count=roots,first_fork=branchPt.z-B.z,wood_faces=len(m.polygons),contact=key(o),evidence='photo_estimated / inferred individual')
def avenue(s,h):
 col=bpy.data.collections.new('中轴 · 东侧行道乔木');s.collection.children.link(col)
 mat=lime_bark();leaves=[leafmat('附生 · '+str(i),a)for i,a in enumerate([(.064,.162,.031),(.126,.226,.045),(.142,.201,.044)])]
 r=read(buf/'stems.json')
 # Maintain the opening into the plaza seen from the north. Retire the two unsupported lawn-side stems.
 remove=collections.defaultdict(list)
 recap=[]
 for seq,(k,H,W)in enumerate([(653,13.4,8.6),(477,14.2,8.75),(1409,13.8,8.48),(280,13.2,7.56),(684,11.5,6.82),(679,11.4,6.27),(688,10.1,5.5),(677,11.3,6.55),(1604,12.84,8.45)]):
    name,idx,pt,hero,num=r[k];x,y,z=pt;t,u=uv([pt])[0];dx=u-off(t)
    if abs(dx)<3.16:x,y=axis(t,math.copysign(3.33,dx))
    z,kind,support,*_=h.hit(x,y)
    if kind!='soil':note('skip',k,kind);continue
    if idx>=0:remove[name].append(idx)
    info=fig(col,h,mat,leaves,seq,k,[float(x),float(y),z],H,W,np.sign(dx),None)
    info['original']=pt;info['support']=support;recap.append(info)
 remove[r[681][0]].append(r[681][1])
 for name,ids in remove.items():
    o=s.objects[name];bm=bmesh.new();bm.from_mesh(o.data);bm.verts.ensure_lookup_table()
    for i in ids:
        old=next(q[2]for q in r if q[0]==name and i==q[1])
        assert (o.matrix_world@bm.verts[i].co-Vector(old)).length<.015
    bmesh.ops.delete(bm,geom=[bm.verts[i]for i in ids],context='VERTS')
    bm.to_mesh(o.data);bm.free();o.data.update()
 drop=[o for o in s.objects if o.get('r191_tree')in (13,17)]
 assert len(drop)==4
 bpy.data.batch_remove(ids=drop)
 dump(proof/'东侧大树.json',dict(stems=recap,retired=[681,1608],replaced=[r['site']for r in recap],source='lane192_1 and lane192_10 using opposite views. Inferred tree positions, no transplant claim.'))
 note('avenue',len(recap))
