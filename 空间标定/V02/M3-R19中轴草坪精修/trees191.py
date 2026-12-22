from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shoot191 import *
def stem(start,finish,az,arc,rng,steps,crooked=.07):
    between=finish-start;n=between.length
    side=flat(az+pi*.5)
    turn=rng.uniform(-1,1)*n*crooked;lift=rng.uniform(-1.,1.)*n*crooked*.60
    return [start+between*t+side*(turn*sin(t*pi)+lift*sin(t*t*tau))+UP*(arc*sin(t*pi)) for t in [i/steps for i in range(steps+1)]]
def attach(o,k,row,kind):
 o['part_id']='R191-ARBOR-%02d'%k;o['entity_id']='SYSU-AXIS-TREE-%02d'%k;o['component_id']='R191/GROVE/%02d/'%k+kind
 o['geometry_revision']='r19.1';o['r191_tree']=k;o['r191_role']=kind;o['evidence']='inferred'if row['field']==-1 else 'photo_estimated'
 o['source']=row['ref'];o['form_basis']='photo silhouette / local canopy height range / branch topology inferred'
def shape_tree(row,k,banks,col):
    form=row['type'];rng=random.Random(191600+k*111);U=rng.uniform
    H=row['height'];W=row['spread'];base=Vector(row['point'])
    F=row['fork'];az=row['az'];reach=row['bias'];up=UP
    body=Bark();leaves=[]
    silver=form=='silver';old=form in ('fork','dark')
    dark=form=='dark'
    radius=min(.598,(H*.015+W*.029)*U(.86,1.18))*(.79 if silver else 1.)
    mat='pale' if silver else 'fig' if form in ('fork','lime')else 'rough'
    lead=flat(az);side=flat(az+pi/2);incline=lead*min(.58,reach*.21)+side*U(-.25,.31)
    foot=base-up*.157
    start=base+incline+up*F
    trunk=stem(foot,start,az,0.,rng,10,.044)
    body.bough(trunk,radius,radius*.88,17,rng,0,1.63,.145)
    for j,raw in enumerate(row['roots']):
        if not raw or len(raw)<2 or rng.random()<.32:continue
        pts=[Vector(x)for x in raw[:rng.randint(4,8)]]
        end=pts[-1]
        path=[trunk[rng.choice([2,3])]]+[v-up*(.012+.028*i/len(pts)) for i,v in enumerate(pts)]
        body.bough(path,radius*U(.41,.71),.018,8,rng,0,1.24,.14)
    leaders=6 if silver else 9 if old else 8
    if k==0:leaders=7
    def tuft(at,angle,pitch,scale):
        for j in range(5 if not silver else 4):
            rot=angle+(j-2)*.891+U(-.35,.35)
            a=U(.76,1.24)*scale
            tilt=U(-.35,.3)+pitch
            leaves.append((at,rng.randrange(6),(a,a*U(.84,1.24),a*U(.84,1.24)),(U(-.69,.69),-tilt,rot)))
    # A forked bole, with high leaders, outward scaffolds and lower lateral fans.
    framework=[]
    for j in range(leaders):
        a=az+j*2.39996323+U(-.36,.35)
        top=j>=leaders-2
        lateral=j<3 and not silver
        if k==0 and j<2:a=az+j*1.96
        pos=start if j<3 else trunk[-rng.choice([1,1,2,3])]
        if j>=3:
            # Branch out of already grown scaffolds, with a dominant side and a raised leader.
            parent=min(range(min(j,5)),key=lambda i: -(framework[i][-1]-start).normalized().dot(flat(a)*(.42 if top else 1.)+up*(1. if top else .26)))
            rib=framework[parent]
            pos=rib[(4,6,5,3,7,4)[(j+k)%6]]
        wd=U(.14,.41) if top else U(.62,.84)
        at=H*(U(.77,.89) if top else U(.33,.51) if lateral else U(.50,.72))
        if silver:at=max(at,H*.60)
        if k<=3 and sin(a)<-.15:wd*=.52
        end=base+lead*reach*U(.55,1.18)+flat(a)*(W*wd)+up*at
        r0=radius*U(.37,.63)
        path=stem(pos,end,a,U(.4,1.65)if not top else .3,rng,12,.116)
        if not silver:
            # Alternate rise, sag, elbow and crown lift. Keep the branch base seated on the bole.
            for m in range(1,12):
                t=m/12
                bend=flat(a+pi/2)*(sin(t*tau)*W*(.069 if j%2 else -.064))
                if j<3:
                    rise=(.49+.74*(j==1))*sin(pi*t)**2-.54*sin(t*tau)
                    path[m]+=lead*(sin(t*pi)*.39)+bend+up*rise
                else:path[m]+=bend*.77+up*(.35*sin(2*pi*t))
        framework.append(path)
        body.bough(path,r0,.049,10,rng,0,1.11,.084)
        if j<2 and old:
            stub=path[5]+flat(a+1.1)*U(.24,.63)+up*U(.13,.47)
            body.bough([path[5],blend(path[5],stub,.72)+up*.064,stub],radius*.23,.047,8,rng,0)
        for b in range(6):
            i=[5,7,8,9,11,12][b]
            origin=path[i]
            phase=a+(-1 if b%2 else 1)*U(.47,1.52)
            length=W*U(.185,.42)
            if k<=3 and sin(phase)<-.2:length*=.67
            # Broken, interpenetrating shelves of foliage. An occasional descending bough.
            zz=max(3.28,H*U(.60,.86)if top and i<9 else at*U(.84,1.13))
            if lateral:zz=max(3.37,at+U(-1.16,1.82))
            if top and i>=9:zz=H*U(.83,.94)
            dest=origin+flat(phase)*length
            dest.z=base.z+min(H-.96,zz)
            rib=stem(origin,dest,phase,U(-.26,.72),rng,6,.131)
            body.bough(rib,U(.046,.092),.018,6,rng,0,1.05)
            nt=5 if not silver else 4
            for n in range(nt):
                parent=rib[[2,3,4,5,6][n]]
                turn=phase+U(-1.67,1.67)
                length=U(.63,1.77)*min(1.26,W*.19)
                endp=parent+flat(turn)*length+up*U(-.92,1.38)
                endp.z=max(base.z+3.07,min(endp.z,base.z+H-.41))
                endp.z=min(endp.z,parent.z+2.7)
                spray=stem(parent,endp,turn,U(-.22,.43),rng,4,.128)
                body.bough(spray,.026,.006,4,rng)
                sz=U(.73,1.16)*min(1.24,max(.82,W*.171))
                tuft(endp,turn,U(-.47,.54),sz)
                if n==1 and (dark or k==0):tuft(spray[2],turn+1.28,U(-.18,.52),sz*.94)
        if old and j in (1,4,5):
            for rr in range(rng.randint(2,5)):
                top0=path[rng.randint(7,11)]+flat(a+.8)*U(-.085,.085)
                tip=top0-up*min(top0.z-base.z-3.,U(.47,2.32))+side*U(-.16,.16)
                if (top0-tip).length>.37:body.bough(stem(top0,tip,a,0,rng,4,.028),.013,.002,4,rng)
    lab='冠形 %02d · '%(k+1)+{'dark':'深冠阔叶','fork':'横展老榕形','lime':'亮叶低分叉','silver':'高干疏叶'}[form]
    m=body.materialize(lab,[bpy.data.materials['R17 · CC0 扫描树皮 · '+mat]])
    o=bpy.data.objects.new(lab,m);col.objects.link(o);attach(o,k,row,'wood')
    t=shoots_on_points(lab+' · 梢叶',leaves,banks[form]);col.objects.link(t);attach(t,k,row,'shoots')
    return dict(id=k,component_id=key(o),wood=len(m.polygons),sprays=len(leaves),leaves=len(leaves)*110,seed=191600+k*111,source=row['ref'],form=form,base=base[:],primary=leaders,fork=F)
def install(s):
 seats=read(QA/'191实景树位.json');f=read(TMP/'field.json')
 col=bpy.data.collections.new('中轴 · 对景大树与关键分叉');s.collection.children.link(col)
 banks={t:bank(t)for t in ('lime','silver','fork','dark')}
 out=[];retires=collections.defaultdict(list)
 for k,row in enumerate(seats):
    if row['field']>=0:retires[row['field']].append(row['index'])
    rec=shape_tree(row,k,banks,col);out.append(rec)
    if k%6==0:note('hero',k,rec['wood'],rec['sprays'])
 for j,lst in retires.items():
    import bmesh
    o=s.objects[f[j]['name']];m=o.data
    assert len(m.vertices)==len(f[j]['v'])
    bm=bmesh.new();bm.from_mesh(m);bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.verts[i]for i in lst],context='VERTS')
    bm.to_mesh(m);bm.free();m.update();o['r191_superseded']=lst
 from garden191 import lowbeds
 lowbeds(s,banks)
 dump(QA/'191分叉与梢叶.json',out)
 assert sum(o.get('r191_role')=='clipped' for o in s.objects)==1
 note('hero total',sum(q['wood']for q in out),sum(q['sprays']for q in out))
if __name__=='__main__':
 s=openfile(final);install(s);save(updated);note('saved',sha(updated))
