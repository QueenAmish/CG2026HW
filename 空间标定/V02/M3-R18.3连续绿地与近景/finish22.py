import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from soil21 import *
import grass21 as base
from detail22 import *
from collections import Counter
BARK=R16.parent/'M3-R16北湖西岸岭南学院连续景观/材质/树皮'
BPATH=DIST/'装配/建筑饰面R181.blend'
def img(p):
 im=next((t for t in bpy.data.images if t.name==p.name and not t.library),None)
 if im and im.packed_file:return im
 im=bpy.data.images.load(str(p),check_existing=False)
 im.colorspace_settings.name='sRGB' if 'Diffuse' in p.name or '_diff.' in p.name else 'Non-Color'
 im.pack();im.filepath='//扫描/'+p.name;return im
def tex(g,p,uv,x,y):
 n=make(g,'TexImage',x,y,p.stem);n.image=img(p);feed(g,n.inputs[0],uv);return n.outputs[0]
def vec(g,k,a,b,x,y):
 t=make(g,'VectorMath',x,y);t.operation=k;feed(g,t.inputs[0],a)
 if b is not None:feed(g,t.inputs[3 if k=='SCALE'else 1],b)
 return t.outputs[0]
def plug(s):return s.links[0].from_socket if s.links else s.default_value
def plugmat(g,bs,colour,factor,rough,normal):
 prev=plug(bs.inputs[0]);r0=plug(bs.inputs['Roughness']);x,y=bs.location
 feed(g,bs.inputs[0],mix(g,factor,prev,colour,x-326,y+350,'MULTIPLY'))
 feed(g,bs.inputs['Roughness'],add(g,mul(g,r0,.43,x-694,y+620),mul(g,rough,.57,x-692,y+808),x-357,y+608))
 if normal is not None:feed(g,bs.inputs['Normal'],normal)
def normal(g,old,nmap,strength,x,y):
 off=vec(g,'SCALE',vec(g,'SUBTRACT',nmap,(.5,.5,.5),x,y),strength,x+210,y)
 return vec(g,'NORMALIZE',vec(g,'ADD',old,off,x+420,y),None,x+630,y)
def soil22():
 base.op(BUNDLE)
 g=bpy.data.node_groups[SOIL]
 def find(x,y):
    a=min(g.nodes,key=lambda n:abs(n.location.x-x)+abs(n.location.y-y))
    assert abs(a.location.x-x)+abs(a.location.y-y)<.1,(x,y,a.location)
    return a
 geo=find(-1996,0);bio=find(-1725,990)
 orig=find(801,-713);density=find(1063,962).outputs[0];decay=find(47,965).outputs[0]
 bs=find(1759,233);rough=plug(bs.inputs['Roughness'])
 maps=[];ao=[];sources=[]
 for i,(k,angle) in enumerate([('park_dirt',.21),('brown_mud_leaves_01',-.62),('sparse_grass',.48),('leafy_grass',-.25)]):
    root=R16/'地表扫描' if i==1 else ROOT/'材质/地表补查'
    uv=plug(find(-1257,357-562*i).inputs['Vector'])
    y=-2100-380*i
    n=tex(g,root/(k+'_nor_gl.jpg'),uv,-1250,y);ao.append(tex(g,root/(k+'_AO.jpg'),uv,-926,y))
    # Unrotate XY of packed normal vectors by exactly the map's rotation; slopes are handled below.
    turn=make(g,'VectorRotate',-571,y);turn.rotation_type='Z_AXIS';turn.invert=True
    turn.inputs['Center'].default_value=(.5,.5,.5);turn.inputs['Angle'].default_value=angle
    feed(g,turn.inputs[0],n);maps.append(turn.outputs[0])
    sources.extend(dict(file=k+'_'+t+'.jpg',hash=digest(root/(k+'_'+t+'.jpg')),source='https://polyhaven.com/a/'+k,license='CC0-1.0') for t in ('nor_gl','AO'))
 def blend(a,y):
    bare=mix(g,decay,a[0],a[1],-286,y)
    lawn=mix(g,bio.outputs['养护'],a[3],a[2],-286,y-245)
    return mix(g,density,bare,lawn,12,y)
 opposed=blend(maps,-2288);occl=blend(ao,-2900)
 micro=normal(g,geo.outputs['Normal'],opposed,1.24,286,-2288)
 feed(g,orig.inputs['Normal'],micro);orig.inputs['Strength'].default_value=.39
 # Damp, exposed earth is slightly darker and smoother. Leaf mats keep diffuse highlights.
 wet=mul(g,bio.outputs['湿度'],sub(g,1.,density,378,-1521),590,-1503)
 variable=sub(g,rough,mul(g,wet,.235,833,-1455),1084,-1398)
 cover=add(g,variable,mul(g,bio.outputs['枯物'],.037,870,-1755),1301,-1428)
 feed(g,bs.inputs['Roughness'],fade(g,cover,.29,.98,1519,-1475,.35,.97))
 feed(g,bs.inputs[0],mix(g,.39,plug(bs.inputs[0]),occl,1538,-1765,'MULTIPLY'))
 g['r184_surface']='four metric registered OpenGL normal + AO sets, wet soil vs duff'
 write(NOTES/'土层补图.json',sources)
 save(target(BUNDLE))
def buildings():
 base.op(BPATH)
 labels=[]
 for g in bpy.data.node_groups:
    if g.library or not g.name.startswith('R181 · '):continue
    n=next(x for x in g.nodes if x.type=='GROUP_OUTPUT');raw=next(x for x in g.nodes if x.type=='GROUP_INPUT')
    k=g.name.split(' · ')[1]
    if k not in ['clay','facade','strips','granite','tile','deck','trowel']:continue
    geo=next(x for x in g.nodes if x.type=='NEW_GEOMETRY')
    pos=geo.outputs['Position'];sp=make(g,'SeparateXYZ',-2690,-1190);feed(g,sp.inputs[0],pos)
    dist=sub(g,sp.outputs[2],raw.outputs['近地'],-2450,-1190)
    drips=matnoise(g,scale(g,pos,(4.,4.,.69),-2510,-1640),1.31,-2200,-1610,'沿脚雨溅和吸水')
    upper=maprange(g,drips,.23,.69,.14,.54,-1880,-1530)
    dark=mul(g,fade(g,dist,.016,upper,-1600,-1180,1.,0.),fade(g,drips,.24,.71,-1590,-1470,.018,.199),-1331,-1190)
    dark=mul(g,dark,raw.outputs['旧化'],-1085,-1235)
    old=plug(n.inputs[0]);r=plug(n.inputs[1]);norm=plug(n.inputs[2])
    shade=mix(g,dark,old,(.37,.32,.23,1.),970,1420,'MULTIPLY')
    feed(g,n.inputs[0],shade)
    grit=matnoise(g,pos,97.7,340,-1252,'微孔和细颗粒')
    variation=maprange(g,grit,.18,.83,.071,-.069,648,-1216)
    rough=sub(g,add(g,r,variation,1037,1032),mul(g,dark,.562,1304,1359),1523,1051);rough.node.use_clamp=True
    feed(g,n.inputs[1],rough)
    finish=make(g,'Bump',1842,-869,'石粉微孔')
    finish.inputs['Distance'].default_value=.00089 if k in ['clay','trowel']else .00046
    finish.inputs['Strength'].default_value=.29
    feed(g,finish.inputs['Height'],grit);feed(g,finish.inputs['Normal'],norm);feed(g,n.inputs[2],finish.outputs[0])
    g['r184_finish']='additive porous microrelief and variable near-ground exposure';labels.append(k)
 assert len(labels)>=5
 write(NOTES/'建筑面层.json',labels);save(target(BPATH))
def pathmat(m,paved):
 g=m.node_tree;bs=next((n for n in g.nodes if n.type=='BSDF_PRINCIPLED' and n.outputs[0].is_linked),None)
 if not bs:return False
 x,y=bs.location;x-=2830;y-=1870
 geo=make(g,'NewGeometry',x,y);p=geo.outputs['Position']
 micro=matnoise(g,p,188. if paved else 118.,x+215,y-216,'骨料与砂眼')
 uneven=matnoise(g,p,1.43,x+218,y+174,'铺筑色差')
 grit=make(g,'TexVoronoi',x+477,y-342,'不等粒径石屑');grit.inputs['Scale'].default_value=211. if paved else 123.;feed(g,grit.inputs['Vector'],p)
 chip=fade(g,grit.outputs[0],.067,.42,x+727,y-385,1.,0.)
 relief=add(g,mul(g,chip,.36,x+1015,y-440),mul(g,micro,.69,x+1015,y-180),x+1260,y-321)
 grain=maprange(g,relief,.16,.78,.55 if paved else .70,1.65 if paved else 1.36,x+1462,y-147)
 stain=maprange(g,uneven,.30,.68,.68,1.19,x+475,y+163)
 color=mul(g,stain,grain,x+1707,y-126)
 if m.name.startswith('R184'):
    r=ROOT/'材质/地表补查'
    uv=scale(g,p,(.88,.88,.88),x+57,y-827);nmap=tex(g,DIST/'装配/扫描/smooth_concrete_floor-nor_gl.jpg',uv,x+312,y-895)
    prior=normal(g,geo.outputs['Normal'],nmap,.83,x+705,y-904)
 else:prior=plug(bs.inputs['Normal'])if bs.inputs['Normal'].is_linked else geo.outputs['Normal']
 normal1=make(g,'Bump',x+2204,y-470,'实际颗粒尺度');normal1.inputs['Strength'].default_value=.52 if paved else .32
 normal1.inputs['Distance'].default_value=.0025 if paved else .0013
 feed(g,normal1.inputs['Height'],relief);feed(g,normal1.inputs['Normal'],prior)
 rough=maprange(g,relief,.12,.85,.58 if paved else .65,.94,x+1858,y-742)
 plugmat(g,bs,color,.78 if paved else .59,rough,normal1.outputs[0])
 m['r184_grains']='metric'
 return True
def roads():
 a=[]
 for m in list(bpy.data.materials):
    if m.library or not m.node_tree:continue
    if m.name.startswith(('细骨料','浅灰 · 步道','石料 ·','R182 · 亲新细粒','R182 · 支路洗石','R184 · 洗石收边','R184 · 浅石基','R182 · 路','R182 · 铺')):
        if pathmat(m,'细骨料' in m.name):a.append(m.name)
 write(NOTES/'铺面材质.json',a)
if __name__=='__main__':
 for s in sys.argv[sys.argv.index('--')+1:]:{'soil':soil22,'wall':buildings}[s]()
