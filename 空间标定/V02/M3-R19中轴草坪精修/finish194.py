"""Metric wall bonds, clay and stone. Original white assets are appended from immutable local files."""
from pathlib import Path
import sys,math,bpy,numpy as np,re
sys.path.insert(0,str(Path(__file__).resolve().parent))
from center194 import *
from skin193 import tint
colors={
'brick':(.347,.109,.073),'roof':(.048,.132,.102),'glass':(.089,.166,.183),'white':(.811,.766,.635),'wood':(.113,.046,.023),'wood_light':(.342,.19,.089),'slate':(.11,.116,.112),'stone':(.355,.324,.277),'metal':(.068,.075,.074),'bronze':(.275,.176,.057),'book':(.09,.213,.194),'paper':(.689,.638,.5),'tile':(.021,.114,.082),'floor':(.401,.315,.219),'plaster':(.692,.638,.535),'equipment':(.47,.481,.445),'fabric':(.14,.22,.236),'screen':(.021,.033,.043),'dark':(.08,.084,.078),'clay':(.29,.158,.115),'redtile':(.312,.144,.087),'tread':(.206,.194,.169),'membrane':(.316,.308,.282),'mortar':(.34,.246,.151),'ceramic':(.657,.701,.691),'frame':(.088,.049,.032)}
bank={}
def keytype(st):
 n=st.lower()
 for test,k in [('glass','glass'),('porcelain','ceramic'),('ceramic','ceramic'),('marble','stone'),('mortar','mortar'),('brick','brick'),('roof_clay','clay'),('roof_membrane','membrane'),('roof','roof'),('ridge','roof'),('window_frame','frame'),('cream','white'),('ivory','white'),('white','white'),('plaster','plaster'),('paint','plaster'),('linen','white'),('stone','stone'),('paving','stone'),('site_path','stone'),('terrazzo','floor'),('floor','floor'),('equipment_dark','dark'),('equipment','equipment'),('upholstery','fabric'),('casework','wood'),('sign_ink','bronze'),('iron','metal'),('wood_light','wood_light'),('wood','wood'),('trim','wood'),('joint','dark')]:
    if test in n:return k
 return n if n in colors else 'slate'
def finish(n,typ,key='',light=1.):
 ident=n,typ,key,light
 if ident in bank:return bank[ident]
 rgb=np.array(colors[typ],float)
 if typ=='brick':
    rgb=np.array({80:(.376,.117,.078),81:(.291,.091,.062),89:(.435,.221,.126),91:(.351,.114,.074),115:(.336,.116,.083),124:(.339,.102,.064)}.get(n,colors[typ]))
 if n==124 and typ=='frame':rgb=np.array([.127,.10,.074])
 rgb*=light
 metal=.63 if typ in ['metal','bronze']else .0
 rough=dict(glass=.152,metal=.351,bronze=.385,tile=.339,roof=.433,ceramic=.325,brick=.814,wood=.48,frame=.404).get(typ,.64)
 m=tint(str(n)+' '+typ,tuple(rgb),rough,metal,.35 if typ not in ['glass','metal'] else .09,2.74 if typ in ['stone','tread']else 1.11,.000024 if typ=='glass'else .00065)
 m.name=f'R194 · {n} · {typ} '+key;m['source']='Observed material family / weathering and colours inferred'
 bank[ident]=m;g=m.node_tree;bs=g.nodes.get('Principled BSDF');new=g.nodes.new;link=g.links.new
 if typ=='glass':
    bs.inputs['Base Color'].default_value=(*rgb,1);bs.inputs['Transmission Weight'].default_value=.37;bs.inputs['IOR'].default_value=1.465
    trans=new('ShaderNodeBsdfTransparent');trans.inputs[0].default_value=(.909,.952,.938,1);trans.location=(10,-450)
    mix=new('ShaderNodeMixShader');mix.inputs[0].default_value=.409;mix.location=(291,30)
    link(bs.outputs[0],mix.inputs[1]);link(trans.outputs[0],mix.inputs[2]);out=g.nodes.get('Material Output');out.location=(537,30);link(mix.outputs[0],out.inputs[0])
 if typ not in ['brick','stone','redtile','tread','roof','clay','slate','wood','membrane','floor']:return m
 def node(t,x,y):
    u=new('ShaderNode'+t);u.location=(x,y);return u
 def arg(q,r):
    if hasattr(q,'is_output'):link(q,r)
    else:r.default_value=q
 def mathop(t,q,r,x=-1240,y=810):
    a=node('Math',x,y);a.operation=t;arg(q,a.inputs[0]);arg(r,a.inputs[1]);return a.outputs[0]
 def blend(k,c1,c2,x,y):
    q=node('MixRGB',x,y);arg(k,q.inputs[0]);arg(c1,q.inputs[1]);arg(c2,q.inputs[2]);return q.outputs[0]
 item=node('NewGeometry',-2430,1340)
 pos=item.outputs['Position'];norm=item.outputs['Normal']
 def dot(q,v,y):
    t=node('VectorMath',-2200,y);t.operation='DOT_PRODUCT';link(q,t.inputs[0]);t.inputs[1].default_value=(*v,0);return t.outputs[1]
 a=np.array(ids[n]['shape']['coordinates'][0][:2]);a=a[1]-a[0];a/=np.linalg.norm(a)
 b=np.array([-a[1],a[0]])
 px,py=dot(pos,a,1550),dot(pos,b,1300)
 sep=node('SeparateXYZ',-2074,1080);link(pos,sep.inputs[0]);z=sep.outputs[2]
 def noise(p,f,d,x,y):
    q=node('TexNoise',x,y);q.inputs['Scale'].default_value=f;q.inputs['Detail'].default_value=d;q.inputs['Roughness'].default_value=.678;link(p,q.inputs['Vector']);return q.outputs['Fac']
 def vec(x,y,z0,u,v):
    q=node('CombineXYZ',u,v);arg(x,q.inputs[0]);arg(y,q.inputs[1]);arg(z0,q.inputs[2]);return q.outputs[0]
 if typ=='wood':
    v=vec(px,py,mathop('MULTIPLY',z,.079,-1780,1190),-1560,1320)
    pattern=noise(v,31.4,3.2,-1270,1180)
    src=blend(pattern,(*rgb*.657,1),(*rgb*1.4,1),-736,1030)
 elif typ in ['stone','slate','tread','roof','clay']:
    v=vec(px,py,mathop('MULTIPLY',z,.59,-1700,1200),-1540,1370)
    pattern=noise(v,4.7 if typ=='tread'else 2.45,4.37,-1320,1220)
    ramp=node('ValToRGB',-1040,1010);pal=ramp.color_ramp;link(pattern,ramp.inputs[0])
    pal.elements[0].position=.248;pal.elements[0].color=(*rgb*.52,1)
    pal.elements[1].position=.738;pal.elements[1].color=(*rgb*1.21,1)
    src=ramp.outputs[0]
 else:
    vert=typ=='brick'
    if vert:
        major=mathop('GREATER_THAN',mathop('ABSOLUTE',dot(norm,a,890),0,-1927,866),.68,-1689,877)
        uv=vec(blend(major,px,py,-1479,1397),z,0.,-1266,1326)
    else:uv=vec(px,py,0,-1305,1326)
    q=node('TexBrick',-1035,1420);q.offset=.5 if vert else 0.;q.offset_frequency=2;link(uv,q.inputs['Vector'])
    q.inputs['Color1'].default_value=(*rgb*.756,1);q.inputs['Color2'].default_value=(*rgb*1.208,1)
    q.inputs['Mortar'].default_value=(*((.316,.239,.166)if vert else (.126,.111,.098)),1)
    q.inputs['Scale'].default_value=1.;q.inputs['Mortar Size'].default_value=.0038 if vert else .0028
    q.inputs['Mortar Smooth'].default_value=.0016
    q.inputs['Brick Width'].default_value=.239 if vert else .394 if typ=='redtile' else .614
    q.inputs['Row Height'].default_value=.071 if vert else .387 if typ=='redtile'else .612
    src=q.outputs['Color'];pattern=mathop('SUBTRACT',1.,q.outputs['Fac'],-616,783)
 if typ in ['brick','tread','stone','redtile']:
    v=noise(pos,.913,4.,-1402,629)
    line=node('ValToRGB',-982,684);link(v,line.inputs[0]);line.color_ramp.elements[0].position=.218;line.color_ramp.elements[0].color=(.395,.372,.302,1);line.color_ramp.elements[1].position=.657
    var=node('MixRGB',-401,859);var.blend_type='MULTIPLY';var.inputs[0].default_value=.44 if typ=='brick' else .67
    link(src,var.inputs[1]);link(line.outputs[0],var.inputs[2]);src=var.outputs[0]
    if typ=='brick':
        floor={89:21.61,91:21.1,81:16.14,115:20.78,80:21.12,124:19.84}[n]
        damp=mathop('ADD',z,mathop('MULTIPLY',v,.647,-962,1674),-699,1644)
        k=node('MapRange',-467,1612);link(damp,k.inputs[0]);k.inputs['From Min'].default_value=floor+.06;k.inputs['From Max'].default_value=floor+.806
        mud=node('MixRGB',-270,1415);mud.blend_type='MULTIPLY';link(src,mud.inputs[1]);mud.inputs[0].default_value=.707;mud.inputs[2].default_value=(.481,.54,.421,1)
        src=blend(k.outputs[0],mud.outputs[0],src,-51,1360)
 link(src,bs.inputs[0]);bump=node('Bump',-226,525);bump.inputs['Strength'].default_value=.49;bump.inputs['Distance'].default_value=.0046 if typ=='brick'else .00197
 link(pattern,bump.inputs['Height'])
 if bs.inputs['Normal'].is_linked:link(bs.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
 link(bump.outputs[0],bs.inputs['Normal']);return m
def apply(o,n):
 for j,m in enumerate(list(o.data.materials)):
    if not m:continue
    st=m.get('finish194')or m.get('surface_role')or m.name
    st=re.sub(r'(^\d+\s*[· ]*|\.\d{3}$)','',st)
    tp=keytype(st)
    scale=.827 if 'accent'in st or 'brick_trim'in st else 1.051 if 'ridge'in st else 1.
    o.data.materials[j]=finish(n,tp,st[:23],scale)
def library(s):
    mesh=s.objects['R17_Out_000288_000'].data
    assert mesh.materials[21].name=='335 · Paving'
    before=len(mesh.materials)
    mesh.materials.append(finish(288,'tread','石阶',.916))
    mesh.materials.append(finish(288,'stone','矮收边',.834))
    mesh.materials.append(finish(288,'redtile','砖坪',1.))
    a=np.array(s.objects['R17_Out_000288_000'].matrix_world)
    c=np.empty((len(mesh.polygons),3),'f');mesh.polygons.foreach_get('center',c.ravel());v=c@a[:3,:3].T+a[:3,3]
    orig,u,w=axes(4);x,y=((v[:,:2]-orig)@np.array([u,w]).T).T;z=v[:,2]
    idx=np.empty(len(c),'i');mesh.polygons.foreach_get('material_index',idx)
    step=(x>12.14)&(x<24.96)&(abs(y)<7.4)&(z<=25.662)&(z>=21.16)&np.isin(idx,[7,14,23])
    edge=(x>=4)&(x<24)&(abs(y)<8.2)&(z<=25.59)&(idx==3)
    paving=(x>=-.43)&(x<12.39)&(abs(y)<7.62)&(z<=21.36)&(idx==21)
    idx[step]=before;idx[edge]=before+1;idx[paving]=before+2;mesh.polygons.foreach_set('material_index',idx);mesh.update()
    return dict(stair=int(step.sum()),edge=int(edge.sum()),redtile=int(paving.sum()))
