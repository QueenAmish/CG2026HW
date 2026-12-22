from pathlib import Path
import sys,random
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shoot191 import *
from finish19 import make
def lowbeds(s,banks):
 h=Surface(s);rng=random.Random(191300);U=rng.uniform
 col=bpy.data.collections.new('中轴 · 低篱和冠下接地');s.collection.children.link(col)
 # Four clipped profiles. Preserve the center of each old rooted stem and all existing woody joints.
 old={key(o):o for o in s.objects};boxwood=[]
 for name in ['leaf','branches']:
    obj=old['R186/AXIS/'+name];m=obj.data;v=xyz(obj)
    inv=np.array(obj.matrix_world.inverted());uv=(v[:,:2]-S)@np.array([E,N]).T
    for x,y,z in [(-5.75,-4.55,17.920),(-5.64,4.55,17.997),(5.68,-4.55,17.886),(5.75,4.55,18.012)]:
        mask=(abs(uv[:,0]-x)<2)&(abs(uv[:,1]-y)<2)
        h0=v[mask,2]-z;q=uv[mask]-[x,y]
        amount=np.clip((h0-.025)/.28,0,1)
        ext=np.array([1.18,1.017])
        p=(q*(1+amount[:,None]*(ext-1)))@np.array([E,N])+pxy(x,y)
        v[mask,:2]=p
        h1=h0+.065*h0-.155*amount*(np.clip(1-h0/1.7,0,1)**1.25)
        v[mask,2]=h1+z
        if name!='leaf':continue
        # Fill the lower skirt with short radial fans, keeping the north entry open.
        for j in range(332):
            angle=2.39996*j
            elev=U(-.61,1.35)
            aa,bb=np.cos(elev)*np.cos(angle),np.cos(elev)*np.sin(angle)
            delta=np.array([1.53*aa,1.085*bb])
            start=pxy(x+delta[0],y+delta[1])
            ht=z+.866+.71*np.sin(elev)
            scale=U(.166,.274)
            boxwood.append((Vector((*start,ht)),j%6,(scale,scale*1.4,scale),(.0,-elev*.43,angle-.16)))
    m.vertices.foreach_set('co',np.asarray(v@inv[:3,:3].T+inv[:3,3],'f').ravel());m.update()
    obj['r191_trim']='W26 / height and skirt photo estimate'
 o=shoots_on_points('中山像四株 · 下缘分枝和新梢',boxwood,banks['fork']);col.objects.link(o)
 o['component_id']='R191/COPSE/TRIM';o['part_id']='R191-GARDEN';o['entity_id']='SYSU-AXIS-EDGE';o['geometry_revision']='R19.1';o['r191_role']='clipped';o['source']='W26';o['evidence']='photo_estimated'
 # Low beds in the two existing side pockets, constrained to soil on the public side of the arc.
 f=read(TMP/'field.json')
 seeds=collections.defaultdict(list);ground=[]
 for x0,y0,rx,ry in [(13.,-125.9,3.85,4.26),(45.93,-130.46,4.9,4.3),(50.2,-133.1,4.7,4.6),(11.47,-131.6,3.0,3.),(90.3,46.4,3.7,3.25),(85.3,66.0,3.8,4.3)]:
    for i in range(-19,20):
        for j in range(-19,20):
            x=x0+i*.267+U(-.084,.084);y=y0+j*.267+U(-.084,.084)
            d=((x-x0)/rx)**2+((y-y0)/ry)**2
            if d>1. or d<.029:continue
            z,kind,obj,idx,slot=h.hit(x,y)
            if kind!='soil' or '接地与绿地'not in obj:continue
            if not all(a[1]=='soil'and abs(a[0]-z)<.092 for a in [h.hit(x+dx,y+dy)for dx,dy in [(0,.35),(0,-.35),(.35,0),(-.35,0)]]):continue
            if any((x-p[0])**2+(y-p[1])**2<.035 for p in ground[-1550:]):continue
            k=43 if d<.84 and y<0 else rng.choice([45,46,47,48])
            val=U(.62,.81)if k==43 else U(.48,.83)
            ground.append((x,y,z));seeds[k].append(((x,y,z),val,U(0,tau),rng.randrange(3)))
 for j,v in seeds.items():
    o=make('冠下 · 压低常绿地被 '+str(j),[r[0]for r in v],[],[],[],col,'BED191/'+str(j))
    m=o.data;src=s.objects[f[j]['name']]
    for name,t,d in [('plant_scale','FLOAT_VECTOR',[(r[1],r[1],r[1]*.93)for r in v]),('plant_rotation','FLOAT_VECTOR',[(0,0,r[2])for r in v]),('plant_variant','INT',[r[3]for r in v]),('plant_lod_bias','FLOAT',[0.]*len(v))]:
        attr=m.attributes.new(name,t,'POINT');attr.data.foreach_set('vector'if t=='FLOAT_VECTOR'else'value',np.array(d,'i'if t=='INT'else'f').ravel())
    o.modifiers.new('低篱 · 原生叶组','NODES').node_group=src.modifiers[-1].node_group
    o['source']='NF03,NF11,MT-W1 / inferred at exposed soil';o['r191_role']='bed';m.update()
 dump(QA/'191边植.json',dict(positions=ground,sprays=len(boxwood),cluster_counts={k:len(v)for k,v in seeds.items()}))
 note('low',len(ground))
