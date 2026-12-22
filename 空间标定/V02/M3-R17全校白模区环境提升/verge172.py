"""Foliage layers in metric V01. Real stem tapers, folded leaves with tips, midribs and local colour families.
The prototype banks contain no image planes. Soil around upright trees is cut into the street grid."""
import os,bpy,sys,math,numpy as np,random,json
from pathlib import Path
from mathutils import Vector
from collections import defaultdict,Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library172 import *
LIST=PLAN/'低木与地表交织172.json.gz'
PORT=VER/'步路低植与庭前花池.json'
LAYER='R17.2 · 新旧门庭 · 复层植物与树池'
DETAIL2=EXPORT/'构件定位/草缘与种植穴.json.gz'
VERGE=EXPORT/'庭前植物与实土.blend'
RECEIVE=VER/'庭前种植与土缘复读.json'
def leafmat(label,hexcode):
    n=shader('新梢 · 叶面 '+label,hexcode,.768,.34,.17,0.,.000087,270.)
    if n.get('backlit'):return n
    t=n.node_tree
    base=t.nodes.get('Principled BSDF');base.inputs['Sheen Weight'].default_value=.095
    backs=t.nodes.new('ShaderNodeBsdfTranslucent');backs.location=(310,-500)
    backs.label='日光穿叶'
    t.links.new(base.inputs['Base Color'].links[0].from_socket,backs.inputs[0])
    mix=t.nodes.new('ShaderNodeMixShader');mix.inputs[0].default_value=.221;mix.location=(640,-111)
    t.links.new(base.outputs[0],mix.inputs[1]);t.links.new(backs.outputs[0],mix.inputs[2])
    t.nodes.get('Material Output').location=(887,23)
    t.links.new(mix.outputs[0],t.nodes.get('Material Output').inputs[0]);n['backlit']=True
    return n
U=Vector((0.,0.,1.));O=Vector((0.,0.,0.))
def radial(a):return Vector((math.cos(a),math.sin(a),0))
class Plant:
    def __init__(self,seed):
        self.r=random.Random(seed);self.v=[];self.f=[];self.s=[]
    def face(self,r,i):
        self.f.append([*r,*([-1]*(4-len(r)))]);self.s.append(i)
    def stem(self,points,widths,slot,sides=5):
        count=0;prev=None
        for j,p in enumerate(points):
            v=(points[min(len(points)-1,j+1)]-points[max(0,j-1)]).normalized()
            a=v.orthogonal().normalized() if prev is None else (prev-v*v.dot(prev)).normalized()
            b=v.cross(a).normalized();prev=a
            at=len(self.v)
            for l in range(sides):
                ph=math.tau*l/sides;self.v.append(tuple(p+(math.cos(ph)*a+math.sin(ph)*b)*widths[j]))
            if j:
                for l in range(sides):
                    h=(l+1)%sides;self.face((at-sides+l,at-sides+h,at+h,at+l),slot)
    def leaf(self,p,vec,wide,curve,slot,samples=7,profile=.72,twist=.22,vein=False):
        side=vec.cross(U)
        if side.length<1.e-6:side=vec.orthogonal()
        side.normalize()
        tip=p+vec
        offset=side*self.r.uniform(-wide,wide)*.6
        old=prev=None;points=[]
        for j in range(samples+1):
            t=j/samples
            stem=p+vec*t+curve*math.sin(math.pi*t)+offset*math.sin(math.pi*t*1.61)*t
            width=(.031+.969*math.sin(math.pi*t**1.13)**profile)*(1.-.13*t)*wide
            turn=math.sin((t-.13)*math.pi)*twist+math.sin(t*math.tau)*.081
            d=(vec+curve*math.cos(t*math.pi)*math.pi).normalized()
            normal=side.cross(d)
            half=(side*math.cos(turn)+normal*math.sin(turn))*width
            crease=normal*width*.155
            pos=len(self.v)
            self.v.extend([tuple(stem-half+crease),tuple(stem),tuple(stem+half*.961+crease*1.09)])
            if j:
                self.face((old,old+1,pos+1,pos),slot)
                self.face((old+1,old+2,pos+2,pos+1),slot)
            old=pos;points.append(stem+normal*.0013)
        if vein:self.stem(points[:-1],np.linspace(.0028,.00053,len(points)-1),3,4)
    def grow(self,form,variant):
        r=self.r;spin=r.uniform(0,math.tau)
        def material():return r.choices([0,1,2,3,4],[37,31,17,9,6])[0]
        if form=='edgegrass':
            for j in range(r.randint(8,13)):
                a=j*2.39+r.uniform(-.34,.34)
                d=radial(a);l=r.uniform(.32,.95)
                base=radial(spin+j)*r.uniform(.0,.27)-U*.142
                v=d*l+U*(r.uniform(.22,.88)-.21*l)
                self.leaf(base,v,r.uniform(.028,.061),U*r.uniform(.15,.36)-d*r.uniform(.03,.17),material(),4,.42,r.uniform(-.61,.61))
        if form=='sedge':
            # Tapered, drooping strappy ground cover matched to the 338 south lawn.
            heading=radial(spin)
            for i in range(r.randint(13,19)):
                d=radial(i*2.398+spin+r.uniform(-.35,.35))
                t=(i+.5)/18.;curl=d*(.12+t*.75)
                root=radial(i*1.1+spin)*r.uniform(.018,.13)-U*.092
                aim=curl+heading*.105+U*max(.068,(.87-t*.79)*r.uniform(.73,1.12))
                arc=U*(.14+t*.45)-d*r.uniform(.065,.165)
                self.leaf(root,aim,r.uniform(.016,.051),arc,material(),7,.49,r.uniform(-.64,.64))
        if form=='azalea':
            for i in range(9):
                d=radial(i*2.409+spin)
                foot=d*r.uniform(.01,.17)-U*.077
                tp=d*r.uniform(.32,.75)+U*r.uniform(.62,.91)
                mid=foot.lerp(tp,.49)+d*.13
                self.stem([foot,mid,tp],[.026,.012,.007],5,4)
                for j in range(7):
                    e=radial(i*.71+j*2.39)
                    self.leaf(foot.lerp(tp,.26+.09*j),e*r.uniform(.18,.29)+U*.1,.059,U*.071,material(),4,.79,.24)
                if i%4==0:continue
                for j in range(5):
                    e=radial(j*math.tau/5.+spin)
                    self.leaf(tp,e*r.uniform(.079,.141)+U*.06,.058,U*.052,6+(i+j)%3,5,.92,.08)
                self.stem([tp,tp+U*.124],[.013,.018],9,5)
        if form in ('rush','broad','lowleaf'):
            for j in range(r.randrange(10,20)if form=='rush'else r.randint(6,10)):
                phi=spin+j*2.407+r.uniform(-.25,.25);d=radial(phi)
                origin=radial(r.uniform(0,math.tau))*r.uniform(.0,.068)-U*.117
                f=j/17 if form=='rush'else j/10
                length=r.uniform(.76,1.)
                end=d*(.16+.79*min(1,f))*length+U*(.98-1.041*f+r.uniform(-.045,.19))*length
                end.z=max(.09,end.z)
                if form=='lowleaf':end.z*=.63
                w=r.uniform(.021,.05)if form=='rush'else r.uniform(.073,.136)
                arc=U*(.102+.254*f)-d*(.03+r.uniform(.028,.13))
                self.leaf(origin,end+U*.09,w,arc,material(),9 if form!='lowleaf'else 5,.44 if form=='rush'else .86,r.uniform(-.48,.48),form=='broad'and j<6)
        if form in ('fern','areca'):
            palm=form=='areca'
            for m in range(6 if palm else 1):
                centre=radial(m*2.38)*r.uniform(.04,.31)if palm else O
                h=(.31+r.uniform(-.15,.11))if palm else .029
                head=centre+U*h+radial(spin+m)*h*.27
                if palm:
                    self.stem([centre-U*.045,centre+U*h*.4,head],[.019,.016,.011],3,8)
                    for t in (.22,.40,.53,.72,.88):
                        p=centre.lerp(head,t)
                        self.stem([p,p+U*.009],[.018,.017],5,8)
                count=10 if palm else 9
                for j in range(count):
                    f=(j+1)/count;a=spin+m*4.12+j*2.41;d=radial(a);side=U.cross(d)
                    length=r.uniform(.62,1.08)*(.85 if palm else 1.)
                    v=d*(.22+.60*f)*length+U*(.86-.71*f)*length
                    bump=U*(.13+.24*f)*length-d*.066
                    def at(t):return head+v*t+bump*math.sin(t*math.pi)
                    self.stem([at(t)for t in np.linspace(-.064,1.,12)],np.linspace(.0098,.0015,12),3,5)
                    n=21 if palm else 13
                    tint=material()
                    for s in range(1,n+1):
                        t=.116+s*.851/n
                        q=side*length*(.073+.12*math.sin(t*math.pi)**.72)*(.72 if not palm else 1.)
                        for direction in (-1.,1.):
                            b=at(t+r.uniform(-.012,.009))
                            dv=q*direction+(v+bump*math.pi*math.cos(math.pi*t))*(.076+.045*t)+U*r.uniform(-.073,.001)
                            self.leaf(b,dv,.019 if palm else .021,U*r.uniform(.009,.045),tint if r.random()<.77 else material(),4,.67,direction*.28)
        if form in ('mottle','cloudtree'):
            tall=form=='cloudtree'
            root=Vector((0.,0.,-.072))
            axis=radial(spin)
            if tall:
                spine=[root,axis*.02+U*.31,-axis*.061+U*.58,axis*.088+U*.82,U*.995]
                self.stem(spine,[.049,.041,.031,.024,.008],5,10)
            for j in range(38 if tall else 7):
                d=radial(j*2.4+spin);side=U.cross(d)
                if tall:
                    q=r.uniform(.27,.92)
                    base=U*q+axis*.012;cap=max(.16,math.sin(math.pi*q)**.88)
                    tip=base+d*r.uniform(.57,1.02)*cap+U*r.uniform(.058,.226)
                else:
                    base=root+d*r.uniform(0.,.13)
                    tip=base+d*r.uniform(.32,.75)+U*r.uniform(.43,.92)
                bend=base.lerp(tip,.42)+side*r.uniform(-.113,.113)
                self.stem([base,bend,tip],[.018,.011,.003],5,5)
                for m in range(10 if tall else 3):
                    angle=spin+m*2.4
                    source=bend.lerp(tip,(m+1)/(10 if tall else 3))
                    cap=source+radial(angle)*r.uniform(.08,.186)+U*r.uniform(.029,.11)
                    self.stem([source,cap],[.0041,.002],5,4)
                    for q in range(6 if tall else 5):
                        a=q*(math.tau/6.)+angle
                        h=r.uniform(.075,.145)if tall else r.uniform(.113,.21)
                        v=radial(a)*h+U*r.uniform(-.032,.062)
                        self.leaf(cap,v,h*.239,U*h*.284,material(),5,.79,r.uniform(-.71,.71))
        if form=='litter':
            self.leaf(-radial(spin)*.36-U*.17,radial(spin)*1.1+U*.45,.34,U*.39,5 if variant%3 else 4,12,.85,.06)
    def finish(self,name,library):
        a=np.array(self.v,'f')
        # Retain each crown's aspect inside its allotted clearance radius.
        a[:,:2]/=max(1.,float(np.linalg.norm(a[:,:2],axis=1).max()))
        m=mesh(name,a,self.f,self.s,library)
        m.polygons.foreach_set('use_smooth',np.ones(len(self.f),'?'))
        m.update();return m
def nodes(bank):
    g=bpy.data.node_groups.new('入户复层 · '+bank.name,'GeometryNodeTree')
    for h in ['INPUT','OUTPUT']:g.interface.new_socket(name='Geometry',in_out=h,socket_type='NodeSocketGeometry')
    def add(t,x,y):
        n=g.nodes.new(t);n.location=(x,y);return n
    a=add('NodeGroupInput',-681,186);b=add('NodeGroupOutput',302,160)
    coll=add('GeometryNodeCollectionInfo',-419,-31)
    coll.inputs['Collection'].default_value=bank
    coll.inputs['Separate Children'].default_value=True
    coll.inputs['Reset Children'].default_value=True
    inst=add('GeometryNodeInstanceOnPoints',0,180);inst.inputs['Pick Instance'].default_value=True
    put=g.links.new;put(a.outputs[0],inst.inputs['Points']);put(coll.outputs[0],inst.inputs['Instance'])
    put(inst.outputs['Instances'],b.inputs[0])
    for j,(name,mode,slot)in enumerate([('r172_form','INT','Instance Index'),('r172_pose','FLOAT_VECTOR','Rotation'),('r172_size','FLOAT_VECTOR','Scale')]):
        attr=add('GeometryNodeInputNamedAttribute',-360,-298-182*j);attr.data_type=mode;attr.inputs['Name'].default_value=name
        put(attr.outputs['Attribute'],inst.inputs[slot])
    return g
def draw_soil(C,q):
    start=np.array(q['points'],'f');n=q['count']
    fs=[];slots=[]
    for i in range(n):
        j=(i+1)%n
        fs.append([0,i+1,j+1,-1]);slots.append(0)
        for k in range(1,4):
            x=1+(k-1)*n
            fs.append([x+i,x+j,x+j+n,x+i+n])
            slots.append(2 if k==3 else 1 if (i//7+k)%3==1 else 0)
    # Each ring rises only outside the root plate.
    start[1+n*2:1+n*3,2]+=.0034
    tint=[shader('荫坡土 · 湿腐殖','554332',.97,.43,.17,0,.0042,95),
          shader('荫坡土 · 松粒','64533d',.95,.31,.19,0,.0041,83),
          shader('荫坡土 · 路边苔','545036',.91,.36,.19,0,.0038,86)]
    # Correct downward winding inherited from polygon exteriors.
    for i,t in enumerate(fs):
        p=start[t[:3]]
        if np.cross(p[1]-p[0],p[2]-p[0])[2]<0:fs[i]=list(reversed(t)) if t[-1]!=-1 else [t[2],t[1],t[0],-1]
    label='生长穴 · '+q['key']
    m=mesh(label,start,fs,slots,tint)
    o=bpy.data.objects.new(label,m);C.objects.link(o)
    fill_attributes(o,dict(component_id='R172/ROOT/SOIL/'+q['key'],role='surface_well',version='R17.2',source=digest(LIST),evidence='inferred'))
    return digest_m(o.data)
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;properties(s)
    C=bpy.data.collections.new(LAYER);s.collection.children.link(C)
    plan=read(LIST);d=read(PORT);assert d['source']==digest(LIST)
    by=defaultdict(list);parts={}
    for row in plan['spots']:by[row['form']].append(row)
    for idx,(key,rows)in enumerate(sorted(by.items())):
        bank=bpy.data.collections.new('复层 · '+key)
        lib=[leafmat(key+' '+str(j),t)for j,t in enumerate((['697e35','506c29','849045','90a24f','94803f','826044']if key=='edgegrass'else
                   ['396435','335728','58743a','79914b','827037','6a4934']if key in ('areca','rush','fern')else
                   ['42692d','305226','506a32','7e963a','92783c','543727']))]
        if key=='sedge':
            lib=[leafmat('南庭草叶 '+str(j),v)for j,v in enumerate(['385c37','4c663c','456344','708044','806d39','5e5238'])]
        if key=='azalea':
            lib.extend(leafmat('旧通讯楼 · 微花 '+str(j),v)for j,v in enumerate(['a6263b','a43549','cc3c53','d39939']))
        count=3 if key in ('areca','cloudtree')else 6
        for t in range(count):
            p=Plant(381*idx+t*269+301)
            p.grow(key,t);o=bpy.data.objects.new(key+' · '+str(t),p.finish(key+str(t),lib));bank.objects.link(o)
            o['r172_inferred_form']=key
        m=bpy.data.meshes.new('地表实栽点 '+key);m.from_pydata([r['base']for r in rows],[],[])
        for slot,kind,arr in [('r172_form','INT',[r['key']%count for r in rows]),('r172_pose','FLOAT_VECTOR',[(0.,0.,r['angle'])for r in rows]),
         ('r172_size','FLOAT_VECTOR',[(r['width'],r['width']*(.85+.03*(r['key']%6)),r['height'])for r in rows])]:
            t=m.attributes.new(slot,kind,'POINT')
            t.data.foreach_set('value'if kind=='INT'else'vector',np.asarray(arr,'i'if kind=='INT'else'f').ravel())
        m.update();o=bpy.data.objects.new('入户 · '+key+' · '+str(len(rows)),m);C.objects.link(o)
        o.modifiers.new('实体植株分布','NODES').node_group=nodes(bank)
        fill_attributes(o,dict(component_id='R172/FIELD/'+key,role='landscape_clump',source=digest(LIST),evidence='inferred',
             version='R17.2',controls=key,origin_guard=BASE_SHA172,registered=False))
        parts[key]=dict(n=len(rows),properties=list(m.attributes.keys()),variants=count,faces=sum(len(o.data.polygons)for o in bank.objects))
    soils={q['key']:draw_soil(C,q)for q in plan['soil']}
    s.view_layers[0].update();save(s,VERGE)
    write(DETAIL2,plan)
    write(RECEIVE,dict(stage='candidate',sha=digest(VERGE),parts=parts,soils=soils,points=sum(q['n']for q in parts.values()),tracking=digest(DETAIL2)))
    print('library',VERGE.stat().st_size,sum(q['n']for q in parts.values()),len(soils))
def review(s):
    c=s.collection.children[LAYER];r=read(RECEIVE);assert digest(VERGE)==r['sha']and digest(DETAIL2)==r['tracking']
    lod=read(DETAIL2);seen=0;maxd=0.;native=0
    for o in c.objects:
        if o.get('role')=='surface_well':
            assert digest_m(o.data)==r['soils'][cid(o).split('/')[-1]]
            native+=1;continue
        key=o['controls'];pts=np.array([v['base']for v in lod['spots']if v['form']==key])
        v=pull(o.data.vertices,'co','f',3);assert len(v)==r['parts'][key]['n']
        maxd=max(float(np.linalg.norm(v-pts,axis=1).max()),maxd)
        assert o.modifiers[0].node_group;seen+=len(v)
        group=o.modifiers[0].node_group;proto=next(n.inputs['Collection'].default_value for n in group.nodes if n.bl_idname=='GeometryNodeCollectionInfo')
        assert len(proto.objects)==r['parts'][key]['variants']
        for ob in proto.objects:assert len(ob.data.polygons)>20
    assert native==4 and seen==r['points']and maxd<.0002
    return dict(passed=True,points=seen,soil_count=native,max_m=maxd,input=r['sha'])
def install(s):
    from director17 import import_groups
    import_groups(s,VERGE,[LAYER]);s.view_layers[0].update();return review(s)
if __name__=='__main__':
    if 'make'in sys.argv:build()
    else:
        bpy.ops.wm.open_mainfile(filepath=str(VERGE),load_ui=False,use_scripts=False)
        r=read(RECEIVE);r.update(stage='reopened',**review(bpy.context.scene));write(RECEIVE,r)
        assert len(read(RECEIVE)['soils'])==r['soil_count']
        assert review(bpy.context.scene)['passed']
        print(r['points'],r['max_m'])
