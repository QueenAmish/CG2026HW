from pathlib import Path
import sys,math,random,collections
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths19 import *
from mathutils import Vector
from visual19 import cams,frame
def make(name,verts,faces,materials,codes,col,role):
 m=bpy.data.meshes.new(name);m.from_pydata(verts,[],faces);m.update()
 for mat in materials:m.materials.append(mat)
 if codes:m.polygons.foreach_set('material_index',np.array(codes,'i'))
 o=bpy.data.objects.new(name,m);col.objects.link(o)
 o['component_id']='R190/AXIS/'+role;o['entity_id']='SYSU-GARDEN-AXIS';o['part_id']='R19-LAWN-'+role
 o['geometry_revision']='R19.0';o['evidence']='inferred';o['source']='W26 + R18.9 terrain / vegetation palette'
 return o
def cluster(s,h,col):
 f=read(TMP/'field.json');data=read(TMP/'garden.json')
 result=[];adjusted=[]
 for j,i,p,scale,after in data['growth']:
    o=s.objects[f[j]['name']];m=o.data
    assert np.linalg.norm(o.matrix_world@m.vertices[i].co-Vector(p))<.001
    scaleattr=m.attributes['plant_scale'].data[i]
    assert np.max(abs(np.array(scaleattr.vector)-scale))<.0001
    scaleattr.vector=after
    adjusted.append((o.name,i,p,scale,after))
 for j in set(x[0]for x in data['growth']):s.objects[f[j]['name']].data.update()
 batches=collections.defaultdict(list);occ={};dropped=collections.Counter()
 for tp in ('trees','low'):
    for j,xy,scale,angle,var in data[tp]:
        x,y=xy;big=tp=='trees'
        if big and abs((np.array(xy)-S)@E)<23.8 and (np.array(xy)-S)@N<109:
            dropped['keep_lawn']+=1;continue
        spacing=.41 if j in (41,42)else .22
        a=int(x//.32);b=int(y//.32)
        if any((x-u)**2+(y-v)**2<max(spacing,c)**2 for aa in range(a-2,a+3)for bb in range(b-2,b+3)for u,v,c in occ.get((aa,bb),[])):
            dropped['spacing']+=1;continue
        z,k,name,face,slot=h.hit(x,y)
        if k!='soil' or '接地与绿地'not in name:dropped['ground']+=1;continue
        r=.92 if big else (.57 if j in (41,42)else .35)
        good=True
        for a0 in np.arange(8)*np.pi*.25:
            zz,kk,*_=h.hit(x+r*math.cos(a0),y+r*math.sin(a0))
            if kk!='soil' or abs(zz-z)>(.20 if big else .105):good=False;break
        if not good:dropped['edge']+=1;continue
        occ.setdefault((a,b),[]).append((x,y,spacing))
        batches[j].append(([x,y,z],scale,angle,var));result.append((tp,j,[x,y,z],name,face,scale))
 for j,values in batches.items():
    provider=s.objects[f[j]['name']]
    o=make('林缘 · '+provider.name[:22]+' '+str(j),[r[0]for r in values],[],[],[],col,'BED/%03d'%j)
    n=len(values);o['r190_plants']=n;o['r190_form']=j
    m=o.data
    for name,ty,value in [('plant_scale','FLOAT_VECTOR',[r[1]for r in values]),('plant_rotation','FLOAT_VECTOR',[(0,0,r[2])for r in values]),('plant_lod_bias','FLOAT',np.sin(np.arange(n)*.71)*2.),('plant_variant','INT',[r[3]for r in values])]:
        a=m.attributes.new(name,ty,'POINT')
        a.data.foreach_set('vector' if ty=='FLOAT_VECTOR'else 'value',np.array(value,'i' if ty=='INT'else 'f').ravel())
    mod=o.modifiers.new('林下 · 分级叶组','NODES');mod.node_group=provider.modifiers[-1].node_group
    m.update()
 dump(QA/'树冠与林缘.json',dict(adjust=adjusted,insert=result,rejected=dropped))
 note('trees',len(adjusted),collections.Counter(r[0] for r in result))
def color(name,rgb):
 m=bpy.data.materials.new('R19 · '+name);m.use_nodes=True
 m.diffuse_color=(*rgb,1)
 g=m.node_tree;bs=g.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=(*rgb,1);bs.inputs['Roughness'].default_value=.77
 bs.inputs['Specular IOR Level'].default_value=.23;bs.inputs['Sheen Weight'].default_value=.075
 return m
def blades(s,h,col):
 # Low clipped grass, gradually replaced by the existing close-focus ground cover.
 rng=random.Random(190694);U=rng.uniform;choose=rng.random
 materials=[color(k,p)for k,p in [('春叶',(.114,.199,.036)),('浅芽',(.168,.244,.058)),('短茬',(.101,.137,.028)),('荫绿',(.056,.107,.028)),('枯尖',(.246,.164,.054)),('落叶背',(.164,.087,.028)),('落叶面',(.225,.137,.051))]]
 vs=[];faces=[];ids=[];checks=[]
 def strip(p,dir,width,span,hgt,slot,litter=False):
    x,y,z=p;c=math.cos(dir);d=math.sin(dir);kx,ky=-d*width*.5,c*width*.5
    i=len(vs)
    for a,b,e in [(0.,0.,.53 if litter else .93),(.38,.83,1.),(.78,1.,.58)]:
        u=x+c*span*a;v=y+d*span*a;w=z+b*hgt
        vs.extend([(u-kx*e,v-ky*e,w),(u+kx*e,v+ky*e,w+.09*hgt)])
    vs.append((x+c*span,y+d*span,z+(.06 if litter else .76)*hgt))
    faces.extend([(i,i+2,i+3,i+1),(i+2,i+4,i+5,i+3),(i+4,i+6,i+5)])
    ids.extend([slot]*3)
 for side in [-1,1]:
    for a,b,half in [(3.18,19.18,.685),(24.4,72.38,1.08),(93.1,110.4,1.08)]:
        for i in range(int((b-a)*42)):
            t=U(a,b);band=.1+.08*math.sin(t*.62+side)+.03*math.cos(t*2.17)
            margin=.005+choose()**1.42*(.095+band)
            x,y=pxy((half+margin)*side,t)
            z,kind,on,face,mi=h.hit(x,y)
            if kind!='soil':continue
            if not i%11:checks.append((x,y,z,on,face))
            strength=U(.69,1.17)*(.72+margin*.98)
            drift=math.sin(t*.87)*1.3+side*1.19
            for j in range(rng.randint(3,8)):
                seed=choose();ix=4 if seed<.065 else 3 if seed<.36 else 2 if seed<.57 else 0 if seed<.91 else 1
                strip((x+U(-.011,.011),y+U(-.009,.009),z-.006),drift+U(-2.11,2.11),U(.0029,.0064),U(.009,.035)*strength,U(.021,.061)*strength,ix)
            if margin>.058 and choose()<.028:
                strip((x,y,z+.003),drift+U(-2.5,2.5),U(.013,.038),U(.035,.094),U(.005,.016),rng.choice([5,6]),True)
 if faces:make('草坪石径 · 碎草与少量枯叶',vs,faces,materials,ids,col,'FRINGE')
 dump(QA/'草缘抽查.json',dict(points=checks,faces=len(faces)))
 note('verge',len(faces))
def weather(s):
 names=['stone','edge','path1','path2','path3','pearl','ash','shade','joint','soil','leaf','lime','bud','oldleaf','tilebase','glazed','tileedge','tilewarm','red','darkred','ivory','timber']
 records=[]
 for n in names:
    m=bpy.data.materials.get('R186 · '+n)
    if not m or not m.node_tree:continue
    g=m.node_tree
    bs=next((q for q in g.nodes if q.type=='BSDF_PRINCIPLED'and q.outputs[0].is_linked),None)
    if not bs:continue
    leaf=n in ('leaf','lime','bud','oldleaf');stone=n in names[:10];path=n in ('path1','path2','path3','edge')
    def node(typ,x,y,label):
        t=g.nodes.new('ShaderNode'+typ);t.location=(bs.location.x+x,bs.location.y+y);t.label='R19 · '+label;return t
    def feed(pin,val):
        if hasattr(val,'node'):g.links.new(val,pin)
        else:pin.default_value=val
    def source(pin):return pin.links[0].from_socket if pin.is_linked else pin.default_value
    def mathnode(op,a,b,x,y):
        t=node('Math',x,y,'饰面强度');t.operation=op;feed(t.inputs[0],a);feed(t.inputs[1],b);return t.outputs[0]
    pos=node('NewGeometry',-1450,-840,'米制位置').outputs['Position']
    def noise(scale,x,y):
        t=node('TexNoise',x,y,'细颗粒' if scale>30 else '石面晕染');feed(t.inputs['Vector'],pos);t.inputs['Scale'].default_value=scale;t.inputs['Detail'].default_value=3.6;t.inputs['Roughness'].default_value=.69
        return t.outputs['Fac']
    broad=noise(1.42 if stone else 5.7,-1190,-820)
    fine=noise(124. if stone else 53.,-1190,-1220)
    base=source(bs.inputs['Base Color']);rough=source(bs.inputs['Roughness'])
    tint=node('MixRGB',-475,-680,'细微矿色与暗角');tint.blend_type='MULTIPLY'
    tint.inputs[0].default_value=1
    feed(tint.inputs[1],base)
    fac=node('ValToRGB',-840,-765,'渐变底色');feed(fac.inputs[0],broad)
    pal=fac.color_ramp
    pal.elements[0].position=.22;pal.elements[1].position=.81
    if leaf:low,high=(.72,.89,.60),(1.38,1.64,1.19)
    elif path:low,high=(.51,.48,.43),(.97,.95,.89)
    elif stone:low,high=(.56,.51,.45),(1.05,.985,.88)
    else:low,high=(.70,.65,.63),(1.01,1.,.96)
    pal.elements[0].color=(*low,1);pal.elements[1].color=(*high,1)
    feed(tint.inputs[2],fac.outputs[0]);feed(bs.inputs['Base Color'],tint.outputs[0])
    mult=mathnode('MULTIPLY',fine,.16,-790,-1100);rough=mathnode('ADD',rough,mathnode('SUBTRACT',mult,.045,-585,-1110),-382,-1080)
    feed(bs.inputs['Roughness'],mathnode('MINIMUM',rough,.94,-173,-1115))
    bump=node('Bump',-245,-785,'石英颗粒'if stone else '表面细节')
    bump.inputs['Strength'].default_value=.34 if stone else .17
    bump.inputs['Distance'].default_value=.0016 if stone else .00046
    if bs.inputs['Normal'].is_linked:feed(bump.inputs['Normal'],source(bs.inputs['Normal']))
    feed(bump.inputs['Height'],fine);feed(bs.inputs['Normal'],bump.outputs[0])
    records.append(n)
 dump(QA/'中轴饰面.json',records)
def setup(s):
 t=read(TMP/'tour.json')
 assert len(t)==5
 for row in read(TMP/'route-probe.json').values():
    for q in row.values():assert not q['soil']and not q['missing']and q['peak']<.18
 h=Surface(s);col=bpy.data.collections.new('中轴 · 林缘与石径近景');s.collection.children.link(col)
 cluster(s,h,col);blades(s,h,col)
 for o in list(s.objects):
    if o.type=='LIGHT'and pid(o)and pid(o)not in targets:bpy.data.objects.remove(o,do_unlink=True)
 from skyline19 import add
 add(s)
 weather(s);deliver(s)
 views=bpy.data.collections.new('核对 · 同向视角');s.collection.children.link(views)
 for j,n in enumerate(['north','pavilion','hall','entry','walk','edge','top','axis']):
    c=bpy.data.cameras.new(n);o=bpy.data.objects.new('视角 '+str(j+1)+' · '+n,c);views.objects.link(o);frame(o,n)
 s['R19_scope']='9 ha core & retained complete intersecting structures'
 s['R19_stage']='R19.0 / 第一轮中轴工作版'
 s['R19_limits']='regional scene / exterior termination at crop, inferred planting'
 s['R19_evidence']='evidence.json + 复验'
 s.view_settings.exposure=.30
 s.camera.data.ortho_scale=545;s.render.resolution_x=1260;s.render.resolution_y=1190
 bpy.context.view_layer.update()
 note('save',len(s.objects))
if __name__=='__main__':
 s=openfile(TMP/'白模修正.blend');setup(s);save(final);note('delivered',sha(final))
