"""Grounded plant instances for the named sites. Point meshes stay editable after assembly."""
from pathlib import Path
import sys,bpy,bmesh,numpy as np,math,collections,random
sys.path.insert(0,str(Path(__file__).resolve().parent))
from leaves199 import *
from probe19 import Surface,key,xyz,bounds,BVHTree
from base19 import note
from mathutils import Quaternion,Vector
def ground_o(s):
 return [o for o in s.objects if o.type=='MESH'and (o.get('surface194')=='apron' or o.get('r197_ground')or '北校道至踏步短接铺装'in o.name or any(k in o.name for k in ['北门院径承托','西径接校道','折返坡面','西窗槽边','北砖台','砖台及登阶','柱廊石基','西门台阶'])or o.get('r199_drain'))]
def trim(s):
    o=s.objects[temp('objects')[6][0]];m=o.data;assert 'ground_kind'in m.attributes and m.users==1
    a=frames[91].inv(xyz(o));x,y,z=a.T
    take=np.flatnonzero((abs(x)>1.96)&(abs(x)<11.7)&(y>4.905)&(y<6.138)&(z<21.18))
    original=len(x);bm=bmesh.new();bm.from_mesh(m);bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.verts[i]for i in take],context='VERTS');bm.to_mesh(m);bm.free();m.update()
    s.view_layers[0].update()
    save9('散水停草',dict(name=o.name,original=original,removed=take.tolist(),locations=a[take],kept=len(m.vertices)))
def repair(s,h):
 f=frames[91];save=[]
 for i,k in enumerate(['斜坡与红楼边 · 带状细叶和阔叶','近檐带 · 501常绿木本和旧居叶层']):
    o=s.objects[k];m=o.data;assert m.users==1 and np.allclose(np.array(o.matrix_world),np.eye(4))
    v=xyz(o);a=np.load(T9/f'shift{i}.npz');ids=a['ix'];shift=a['move']
    np.save(T9/f'old{i}.npy',v.astype('f'))
    v[ids,:2]+=shift[:,None]*f.b
    for q in check9('散水旁原草丛'):
        if q['object']!=k:continue
        x,y,z=q['source'];X,Y=f.xy(*q['target']);level,kind,*_=h.hit(X,Y,22.,19.)
        assert kind=='soil'and abs(level-z)<.2
        dz=level-z-(.019 if i==0 else .039)
        v[ids[a['codes']==q['anchor']],2]+=dz
        save.append(dict(q,world=[X,Y,level],dz=dz))
    m.vertices.foreach_set('co',v.astype('f').ravel());m.update()
 save9('原草丛落位',save);s.view_layers[0].update()
def kerb(s,h,col):
 f=frames[91];records=[];samples=[]
 for e in [1,-1]:
    vertices=[];polys=[];slots=[]
    def slab(x1,x2,y1,y2,style):
        # The inner edge meets the existing foundation, not the door threshold.
        a=[(x1,y1),(x2,y1),(x2,y2),(x1,y2)];top=[];bottom=[]
        for x,y in a:
            X,Y=f.xy(x,y);z=h.hit(X,Y,22.,18.,only=['soil'])[0]
            assert 20.33<z<20.87,(x,y,z)
            top.append((X,Y,z+.022+.012*(5.697-y)/.493+(.0019 if style==2 else 0.)))
            bottom.append((X,Y,z-.064))
        idx=len(vertices);vertices.extend(bottom+top)
        for inds in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            polys.append([idx+i for i in inds]);slots.append(style)
        samples.append([*np.mean(top,0),style])
    edges=np.linspace(2.006,11.571,17);rng=random.Random(e+991)
    for a,b in zip(edges,edges[1:]):
        l,r=sorted([e*a,e*b]);g=.00175
        slab(l+g,r-g,5.204,5.628,0 if rng.random()>.16 else 1);slab(l+g,r-g,5.630,5.697,2)
    m=bpy.data.meshes.new('305 · 顺墙石片');m.from_pydata(vertices,[],polys);m.update()
    for t in ['入户实铺 · 浅花岗石','入户实铺 · 旧麻石','入户实铺 · 边石']:m.materials.append(bpy.data.materials[t])
    m.polygons.foreach_set('material_index',np.array(slots,'i'));o=bpy.data.objects.new('305 · 北墙散水 '+('东' if e>0 else '西'),m);col.objects.link(o)
    tag(o,'散水',str(e));o['r199_drain']=True;o['reference']='305NW';o['walk_role']='support';o['evidence_state']='photo_estimated'
    be=o.modifiers.new('石片外沿','BEVEL');be.width=.00165;be.segments=2;be.limit_method='ANGLE'
    records.append(key(o))
 s.view_layers[0].update();save9('散水板与脚线',dict(objects=records,tops=samples,extent=[5.204,5.697],visible_width=.465,upper=.034,lower=.022))
def index(s):
    hard=set(ground_o(s));h=Surface(s);dg=bpy.context.evaluated_depsgraph_get();trunks={}
    for ob in s.objects:
        if ob.type!='MESH'or not ob.data.polygons:continue
        if ob in hard or ('主干'in ob.name or ('古榕形'in ob.name and '次级' not in ob.name and '附生' not in ob.name)):
            b=bounds(ob);T=BVHTree.FromObject(ob,dg);M=ob.matrix_world.copy();m=M.inverted_safe();d=m.to_3x3()@Vector((0,0,-1))
            for i in range(int(b[0]//5),int(b[3]//5)+1):
                for j in range(int(b[1]//5),int(b[4]//5)+1):trunks.setdefault((i,j),[]).append((ob.name,T,m,d,M,b))
    return h,trunks
def ground(h,xy,z):
    a,b=xy
    results=h.hits(a,b,z+.317,z-.316)
    if not results:return None
    top=results[0]
    if top[1]!='soil':return None
    target=top[0]
    if any(p[1]!='soil'and p[0]>=target-.017 for p in results):return None
    return target
def blockers(trunks,x,y,z):
    for name,T,m,d,M,b in trunks.get((int(x//5),int(y//5)),()):
        if x<b[0]or x>b[3]or y<b[1]or y>b[4]:continue
        hit=T.ray_cast(m@Vector((x,y,z+.389)),d,.406)[0]
        if hit is not None and (M@hit).z>z-.008:return name
    return ''
def place(s,c,h,extra,group,radii):
 rng=random.Random(6494);U=rng.uniform
 stat={};bad=collections.Counter();counts=collections.Counter();nodes=[]
 for site,rows in temp('scatter').items():
    coords=[];forms=[];rotate=[];size=[];variant=[];colour=[];radius=[]
    for x,y,z,code,k,scale,az,fade in rows:
        alt=ground(h,(x,y),z)
        if alt is None or abs(alt-z)>.089:bad['grade']+=1;continue
        index0=list(names).index(code)*6+k;r=radii[index0][2]*scale
        if blockers(extra,x,y,alt):bad['root or stone']+=1;continue
        v=h.hit(x,y,alt+.08,alt-.1)
        if v[1]!='soil':bad['upper']+=1;continue
        eps=.034
        ygrade=[]
        for a,b in [(eps,0),(-eps,0),(0,eps),(0,-eps)]:
            q=h.hit(x+a,y+b,alt+.071,alt-.071)
            if q[1]!='soil' or abs(q[0]-alt)>.033:break
            ygrade.append(q[0])
        if len(ygrade)!=4:bad['rim']+=1;continue
        dx=(ygrade[0]-ygrade[1])/(2*eps);dy=(ygrade[2]-ygrade[3])/(2*eps)
        normal=Vector((-dx,-dy,1.)).normalized()
        if normal.z<.917:bad['slope']+=1;continue
        clear=True
        if r>.041:
            for j in range(6):
                a=az+j*tau/6;X=x+cos(a)*r;Y=y+sin(a)*r
                d=ground(h,(X,Y),alt)
                if d is None or abs(d-alt)>.08 or blockers(extra,X,Y,d):
                    clear=False;break
        if not clear:bad['radial']+=1;continue
        tilt=Z.rotation_difference(normal);rot=(tilt@Quaternion(Z,az)).to_euler()
        height=scale*(1. if code in ('chip','seed','stalk','dry')else U(.783,1.129))
        sink=.0011 if code in ('stalk','dry')else 0.
        coords.append([x,y,alt-sink]);forms.append(index0);rotate.append(list(rot))
        size.append((scale,scale,height));variant.append(code);colour.append(fade);radius.append(r)
        counts[code]+=1
    if not forms:continue
    title='林底 · '+site+' · '+str(len(coords))
    m=bpy.data.meshes.new(title);m.from_pydata(coords,[],[]);m.update()
    for ty,attr,value,prop in [('INT','r199_form',forms,'value'),('FLOAT_VECTOR','r199_spin',rotate,'vector'),('FLOAT_VECTOR','r199_scale',size,'vector'),('FLOAT','r199_wear',colour,'value'),('FLOAT','r199_radius',radius,'value')]:
        m.attributes.new(attr,ty,'POINT').data.foreach_set(prop,np.asarray(value,'i' if ty=='INT'else 'f').ravel())
    ob=bpy.data.objects.new(title,m);c.objects.link(ob);tag(ob,'接地',site)
    ob['r199_site']=site;ob['evidence_state']='inferred';ob['reference']={'305':'305NW','501':'501N','306':'306W','mt':'MT-W1','277':'277NW','279':'279SW','逸仙路榕根':'axisN'}.get(site,'树型与根颈推定')
    ob.modifiers.new('R19.9 · 小叶层','NODES').node_group=group
    stat[site]=dict(name=title,source=ob['reference'],kinds=dict(collections.Counter(variant)),count=len(coords))
    if site in ('279','277','305','mt'):note(site,len(coords))
 save9('林下落点',dict(sites=stat,species=dict(counts),total=sum(counts.values()),skip=dict(bad)))
 note('plants',sum(counts.values()),bad)
def populate(s):
 col=bpy.data.collections.new('中轴 · R19.9 林下与墙脚');s.collection.children.link(col)
 h=Surface(s);trim(s);repair(s,h);kerb(s,h,col);note('footing')
 gn,meta=bank();note('bank',len(meta))
 h,extra=index(s);place(s,col,h,extra,gn,meta);s.view_layers[0].update()
