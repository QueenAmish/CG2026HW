"""Meter-scale transition at the park lake. Keep the 2019 project footpaths and R03 railing exclusion."""
from pathlib import Path
import bpy,sys,math,numpy as np
from math import sin,cos,tau
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from tissue171 import Organic
from shore171 import BASE,INK,W,WATERS,touch,lake
from north_io17 import get_xyz
from ground17 import pull
TITLE='R17.1 · 园东湖 · 退水线碎石与草痕'
KIT=TEMP/'湿地退水线.blend'
CONF=VER/'园东湖低岸手感.json'
SINKS=PLAN/'园东湖接点.npz'
EXT='R17/EAST-LAKE/'
def reduce_set(s):
    return {cid(o):o for o in s.objects if o.type=='MESH' and not o.hide_render and
        (cid(o).startswith((EXT,INK)) or cid(o)in WATERS or cid(o)in [BASE,'CAMPUS/TERRAIN/1/-1/0','CAMPUS/TERRAIN/2/-1/0'])}
def source(s):
    obs=reduce_set(s)
    priors=[obs[k]for k in [BASE,EXT+'SOUTH/BANK',EXT+'WEST/BANK']]
    g=lake.tree(priors)
    stone=lake.tree([o for k,o in obs.items()if k.endswith('/STONES')])
    original=lake.tree([obs[k]for k in ['CAMPUS/TERRAIN/1/-1/0','CAMPUS/TERRAIN/2/-1/0']])
    return obs,priors,g,stone,original
def candidates(priors,rng):
    tris=[]
    for q in priors:
        m=q.data;m.calc_loop_triangles()
        tr=get_xyz(q)[pull(m.loop_triangles,'vertices','i',3)]
        tris.extend(tr)
    xyz=np.array(tris)
    n=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]);area=np.maximum(0,n[:,2])*.5
    good=area>.000002
    area=area*good
    use=rng.choice(len(area),size=int(sum(area)*178),p=area/area.sum())
    a,b=rng.uniform(.0,1.,size=(2,len(use),1))
    ab=a+b>1.
    a[ab]=1.-a[ab];b[ab]=1.-b[ab]
    p=xyz[use]
    return p[:,0]*(1-a-b)+p[:,1]*a+p[:,2]*b
def sample(g,stone,land,x,y):
    soil=touch(g,x,y)
    if soil is None or soil<W+.00044:return None
    surface=touch(land,x,y);rock=touch(stone,x,y)
    if rock is not None and rock>soil-.001:return None
    if surface is not None and surface>soil+.001:return None
    return soil
def build():
    import micro171
    sfile=micro171.OUT
    assert digest(sfile)==read(VER/'草土层合并复验.json')['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(sfile),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    obs,priors,ground,stone,orig=source(s)
    rng=np.random.default_rng(348171);group=bpy.data.collections.new(TITLE);s.collection.children.link(group)
    kind=['近岸砾石','湿脚矮茎','腐叶和小枝','伏生叶']
    pots=[Organic(312+14*j)for j in range(4)];roots=[[]for k in pots];pt=candidates(priors,rng)
    r=pots[0].rng
    for x,y,z in pt:
        if z<W+.0001 or z>W+.19:continue
        if x<486.4 and y>-78.:continue
        if y>-81. and x>=488.:continue
        h=sample(ground,stone,orig,x,y)
        if h is None:continue
        cool=min(1.,max(0.,(h-W-.0001)/.023))
        haze=.45+.211*sin(x*2.6+y*3.71+sin(y*5))+.204*sin(.79*x-1.05*y+sin(4*x-7*y))+.18*cos(y*7.04-x*1.52)
        key=r.random()
        if key<(.07+.315*(1-cool)+max(0.,.07-haze)):
            fi=0
            width=r.uniform(.004,.010)+r.random()**3*.029
            rock='岸石碎屑'if r.random()<.59 else '褐灰砂土'
            pots[fi].chip(x,y,h-.00035,width,r.uniform(.29,.63),rock,.253,7+int(r.random()*4))
        elif key<.91 and h>W+.0042 and r.random()<haze*(.42+cool*.96):
            fi=1
            heading=math.atan2(.15+sin(.2*x+.6*y),.7*cos(.56*x-.3*y))
            gain=min(1.4,max(.56,haze+.409*cool))
            for t in range(r.randint(2,4)):
                d=heading+r.uniform(-2.1,2.1);size=gain*r.uniform(.65,1.27)
                pots[fi].lamina(x,y,h-.0034,d,r.uniform(.023,.069)*size,r.uniform(.0039,.0091),r.uniform(.021,.079)*size,
                    r.choices(['近水细叶','沿岸新梢','老叶梢'],weights=[.51,.41,.08])[0],r.uniform(.18,.77),r.uniform(-1.13,1.5),n=5)
        elif key>.984 and h>W+.008:
            fi=2
            d=r.uniform(0,tau);l=r.uniform(.027,.079)
            pots[fi].lamina(x,y,h-.0005,d,l,r.uniform(.015,.038),r.uniform(.0015,.0058),
                             r.choice(['红褐落叶','叶碎干边']),.64,r.uniform(-.7,.69),n=7)
        elif key>.964 and h>W+.009 and haze>.39:
            fi=3;pots[fi].lowherb(x,y,h-.0038,r.uniform(.43,.93))
        else:continue
        roots[fi].append((x,y,h))
    counts=[]
    for j,g in enumerate(pots):
        ob=g.object('贴岸 · '+kind[j],INK+str(j));group.objects.link(ob)
        ob['role']='east_lake_litter'
        ob['source_record_id']='2019-zwc-206, R03-east, 2024-GZ-flight, R17.1 visible margin'
        ob['display_revision']='E07-SHORESIDE-02'
        ob['r171_anchor_count']=len(roots[j])
        counts.append([kind[j],len(roots[j]),len(g.pts),len(g.faces)])
    s.view_layers[0].update()
    np.savez_compressed(SINKS,**{'c'+str(i):np.asarray(a)for i,a in enumerate(roots)})
    group['r171_source_controls']=digest(SINKS)
    bpy.data.libraries.write(str(KIT),{group},fake_user=True,compress=True)
    write(CONF,dict(anchors=digest(SINKS),library=digest(KIT),counts=counts,
        mesh_hash={cid(o):lake.stamp(o)for o in group.all_objects},evidence='2019年校方周边修缮记录确认覆土、草坪和地被，未见逐株名录。水边植株和小粒位置均为推定。'))
    print('habitat',counts,flush=True)
    bpy.ops.wm.open_mainfile(filepath=str(sfile),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    q=apply(s);print('retained',q,flush=True);assert q['passed']
def apply(s):
    log=read(CONF)
    if not s.collection.children.get(TITLE):
        assert digest(KIT)==log['library']
        with bpy.data.libraries.load(str(KIT),link=False)as (a,d):d.collections=[TITLE]
        s.collection.children.link(d.collections[0]);s.view_layers[0].update()
    return review(s)
def review(s):
    obs=reduce_set(s);q=read(CONF);g=s.collection.children.get(TITLE)
    if not g:return dict(passed=False,reason='missing local shore band')
    targets=q['mesh_hash']
    same=all(k in obs and lake.stamp(obs[k])==token for k,token in targets.items())
    assert digest(SINKS)==q['anchors']==g['r171_source_controls']
    raw=np.load(SINKS)
    ground=lake.tree([obs[k]for k in [BASE,EXT+'SOUTH/BANK',EXT+'WEST/BANK']])
    err=[];missing=[]
    for key in raw.files:
        for x,y,z in raw[key]:
            value=touch(ground,x,y)
            if value is None or not z>W:missing.append((x,y,z));continue
            err.append(abs(value-z))
    return dict(passed=bool(same and err and max(err)<.00006 and not missing),
        same_positions=bool(same),support_checks=len(err),lost=len(missing),peak_error=max(err or [0]))
if __name__=='__main__':build()
