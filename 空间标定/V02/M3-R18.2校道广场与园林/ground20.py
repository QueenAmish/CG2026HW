import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from land20 import *
from finish18 import make,feed
def op2(g,kind,a,b,x,y):
 n=make(g,'Math',x,y);n.operation=kind;feed(g,n.inputs[0],a);feed(g,n.inputs[1],b);return n.outputs[0]
def mix(g,f,a,b,x,y,mode='MIX'):
 n=make(g,'MixRGB',x,y);n.blend_type=mode
 for i,z in enumerate((f,a,b)):feed(g,n.inputs[i],z)
 return n.outputs[0]
def scale(g,p,v,x,y):
 a=make(g,'VectorMath',x,y);a.operation='MULTIPLY';feed(g,a.inputs[0],p);feed(g,a.inputs[1],v)
 return a.outputs[0]
def matnoise(g,p,f,x,y,label=''):
 n=make(g,'TexNoise',x,y,label);feed(g,n.inputs[0],p);n.inputs['Scale'].default_value=f;n.inputs['Detail'].default_value=4.2;n.inputs['Roughness'].default_value=.62
 return n.outputs[0]
def maprange(g,v,lo,hi,l,r,x,y):
 n=make(g,'MapRange',x,y)
 for i,j in enumerate((v,lo,hi,l,r)):feed(g,n.inputs[i],j)
 n.clamp=True;return n.outputs[0]
def active(g):return next(n for n in g.nodes if n.type=='OUTPUT_MATERIAL'and n.is_active_output)
def location():
 p=np.load(TMP/'groundmask.npz');data=p['mask'];h,w=data.shape[:2]
 a=np.ones((h,w,4),'f');a[:,:,:3]=data.astype('f')/255.
 im=bpy.data.images.new('校道压实 冠荫 外缘渐变',width=w,height=h,alpha=False,is_data=True);im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(a.ravel());im.update()
 im.file_format='PNG';im.filepath_raw=str(TMP/'habitat.png');im.save();im.pack();im.filepath='//R182/ground_response.png'
 g=bpy.data.node_groups.new('R182 · 根颈裸土与树荫','ShaderNodeTree')
 for k in ('裸露','冠荫','可植边','土色','细法线'):g.interface.new_socket(name=k,socket_type='NodeSocket'+('Color'if k=='土色'else'Vector'if k=='细法线'else'Float'),in_out='OUTPUT')
 end=g.nodes.new('NodeGroupOutput');end.location=(1124,105)
 geo=make(g,'NewGeometry',-1880,218);pos=geo.outputs['Position']
 add=make(g,'VectorMath',-1690,362);add.operation='SUBTRACT';feed(g,add.inputs[0],pos);add.inputs[1].default_value=(*p['low'],0.)
 uv=scale(g,add.outputs[0],(1./p['size'][0],1./p['size'][1],.0),-1460,399)
 site=make(g,'TexImage',-1235,406,'局部米制环境权重');site.image=im;site.extension='CLIP';feed(g,site.inputs[0],uv)
 zone=make(g,'SeparateColor',-938,386);feed(g,zone.inputs[0],site.outputs[0])
 n=matnoise(g,pos,3.21,-1370,-64,'斑块边界')
 micro=matnoise(g,pos,78.,-1350,-500,'落屑和泥粒')
 chips=op2(g,'MULTIPLY',op2(g,'SUBTRACT',n,.5,-837,-240),.6,-663,-237)
 wear=op2(g,'ADD',zone.outputs[0],chips,-452,344);wear.node.use_clamp=True
 soil=maprange(g,wear,.21,.9,.05,.88,-197,340)
 c1=mix(g,micro,colarr('483627'),colarr('997957'),-777,-600)
 c2=mix(g,n,colarr('4b592d'),colarr('8a904e'),-507,-328)
 col=mix(g,soil,c2,c1,-111,-285)
 shade=maprange(g,zone.outputs[1],.07,.78,1.06,.63,113,90)
 shadecol=mix(g,1.,col,shade,478,-214,'MULTIPLY')
 bump=make(g,'Bump',675,-451);bump.inputs['Strength'].default_value=.43;bump.inputs['Distance'].default_value=.0040;feed(g,bump.inputs['Height'],micro)
 border=op2(g,'MULTIPLY',op2(g,'ADD',zone.outputs[2],op2(g,'MULTIPLY',.62,chips,-415,651),-144,631),maprange(g,zone.outputs[2],0.,.3,.0,1.,122,656),412,554);border.node.use_clamp=True
 for j,z in enumerate([wear,zone.outputs[1],border,shadecol,bump.outputs[0]]):feed(g,end.inputs[j],z)
 return g
def plant_response(m,eco,apron):
 g=m.node_tree;out=active(g);first=out.inputs['Surface'].links[0].from_socket
 u=g.nodes.new('ShaderNodeGroup');u.node_tree=eco;u.location=(out.location.x+35,-407)
 fall=op2(g,'MULTIPLY',u.outputs[0],.77,625,-510)
 dark=op2(g,'ADD',fall,op2(g,'MULTIPLY',u.outputs[1],.49,439,-782),900,-635)
 weight=maprange(g,dark,.06,1.,.07,.75,1125,-547)if not apron else maprange(g,u.outputs[2],.06,.92,0.,.97,1045,-622)
 bs=make(g,'BsdfPrincipled',1300,-430,'树脚腐土、短草与路肩');bs.inputs['Roughness'].default_value=.87;bs.inputs['Specular IOR Level'].default_value=.19
 feed(g,bs.inputs[0],u.outputs[3]);feed(g,bs.inputs['Normal'],u.outputs[4])
 mx=make(g,'MixShader',1600,-80);feed(g,mx.inputs[0],weight);feed(g,mx.inputs[1],first);feed(g,mx.inputs[2],bs.outputs[0]);feed(g,out.inputs[0],mx.outputs[0]);out.location=(1850,0)
 m['r182_landform']='soft shoulder' if apron else 'understory'
 if apron:m.diffuse_color=colarr('888673')
def surface_control(m,g,old):
 kind=m.name;out=active(g)
 if '北门 | plaza_'in kind:
    n=next(n for n in g.nodes if n.type=='BSDF_PRINCIPLED')
    feed(g,out.inputs['Surface'],n.outputs[0])
    m.diffuse_color=colarr('9f998b'if 'stone'in kind else '736e64')
    pos=make(g,'NewGeometry',-930,-697).outputs['Position']
    f=matnoise(g,pos,.48,-710,-751)
    grain=matnoise(g,pos,121.,-694,-1140)
    t=maprange(g,f,.31,.73,.19,.85,-437,-789)
    a=mix(g,t,colarr('807c70'),colarr('b7b19f'),-220,-670)
    b=mix(g,.52,a,op2(g,'ADD',grain,.49,-435,-1162),47,-518,'MULTIPLY')
    feed(g,n.inputs[0],b if 'stone'in kind else colarr('70695f'))
    bp=make(g,'Bump',-120,-1050);bp.inputs['Strength'].default_value=.31;bp.inputs['Distance'].default_value=.0019;feed(g,bp.inputs['Height'],grain);feed(g,n.inputs['Normal'],bp.outputs[0])
    n.inputs['Roughness'].default_value=.71;m['r182_landform']='plaza'
 elif any(q in kind for q in ('沥青','混凝土路面','路材登记的车道','未确认面层的车道','慢行与城市步道','临水石面','灰石路面','沿江慢行','齐平石边','支路与步行硬地','花岗岩铺面')):
    bit='沥青'in kind or '车道'in kind
    conc='混凝土'in kind
    tone=('444545' if bit else '9d9b8c'if conc else '9b968b' if '慢行'in kind else 'aaa497')
    if '临水'in kind:tone='776e5b'
    if '石边'in kind:tone='988b76'
    if bit or conc or '慢行'in kind:m.diffuse_color=colarr(tone)
    oldsurf=out.inputs['Surface'].links[0].from_socket
    pos=make(g,'NewGeometry',-1286,-922).outputs['Position']
    fine=matnoise(g,pos,77. if bit else 91.,-926,-1082,'骨料');weather=matnoise(g,pos,1.3,-931,-766,'雨水与修补')
    base=mix(g,weather,colarr('25272a'if bit else '635d50'),colarr('555255'if bit else tone),-555,-714)
    amt=maprange(g,fine,.25,.75,.24 if bit else .49,1.77 if bit else 1.49,-543,-1140)
    if bit:
        # Fine aggregate and dark repairs have different spatial frequencies.
        marks=matnoise(g,pos,8.8,-940,-1510,'修缮磨耗')
        variation=maprange(g,marks,.29,.68,.73,1.31,-672,-1530)
        amt=op2(g,'MULTIPLY',amt,variation,-412,-1640)
    col=mix(g,.91,base,amt,-201,-1116,'MULTIPLY')
    bp=make(g,'Bump',-203,-1352);bp.inputs['Distance'].default_value=.0022 if bit else .0018;bp.inputs['Strength'].default_value=.49 if bit else .27;feed(g,bp.inputs['Height'],fine)
    ps=make(g,'BsdfPrincipled',184,-1124,'局部磨损与骨料')
    feed(g,ps.inputs['Normal'],bp.outputs[0]);feed(g,ps.inputs[0],col)
    feed(g,ps.inputs['Roughness'],maprange(g,weather,.29,.78,.58,.89,-215,-763))
    wt=maprange(g,weather,.27,.68,.47 if bit else .11,.80 if bit else .40,674,-703)
    m1=make(g,'MixShader',out.location.x+500,0)
    for j,v in enumerate((wt,oldsurf,ps.outputs[0])):feed(g,m1.inputs[j],v)
    out.location.x+=807;feed(g,out.inputs[0],m1.outputs[0]);m['r182_landform']='wear'
def highlights(m):
 g=m.node_tree
 b=next((n for n in g.nodes if n.type=='BSDF_PRINCIPLED'and n.outputs[0].is_linked),None)
 if b is None:return
 pos=make(g,'NewGeometry',-1580,-1000).outputs['Position']
 if '北门 | arch_'in m.name:
    colors={'arch_stone':('878478','b7b4a6'),'arch_joint':('48463d','786d5d'),'arch_carving':('979280','c9bca9'),'arch_panel':('a7a28e','c9c4b4'),'arch_rear_recess':('413b33','726951'),'arch_pigment':('672b27','913731')}
    kind=m.name.split(' | ')[-1]
    if kind not in colors:return
    ca,cb=colors[kind];m.diffuse_color=colarr(ca)
    rain=scale(g,pos,(1.48,1.48,.119),-1360,-630)
    grain=matnoise(g,pos,98.,-1154,-1030);k=matnoise(g,rain,2.75,-1130,-527)
    fine=maprange(g,k,.28,.71,.03,.89,-870,-426)
    tint=mix(g,fine,colarr(ca),colarr(cb),-540,-630)
    field=mix(g,.51,tint,op2(g,'ADD',grain,.52,-820,-980),-307,-640,'MULTIPLY')
    feed(g,b.inputs[0],field);bp=make(g,'Bump',-379,-978)
    bp.inputs['Strength'].default_value=.36;bp.inputs['Distance'].default_value=.0016
    feed(g,bp.inputs['Height'],grain);feed(g,b.inputs['Normal'],bp.outputs[0]);m['r182_landform']='gate'
 elif '路水 ·'in m.name and any(k in m.name for k in ('园东湖','松园湖','北湖','园西湖')) and not any(k in m.name for k in ('岸','石','板','湿')):
    ripple=matnoise(g,scale(g,pos,(1.0,3.45,.9),-1380,-1056),3.28,-1180,-1076,'风纹')
    deep=matnoise(g,pos,.128,-915,-605,'水色')
    tint=mix(g,deep,colarr('2f4a40'),colarr('73834b'),-652,-605)
    bc=b.inputs[0];base=bc.links[0].from_socket if bc.links else tuple(bc.default_value)
    feed(g,bc,mix(g,.44,base,tint,-410,-622))
    old=b.inputs['Normal'];bp=make(g,'Bump',-486,-1035)
    if old.is_linked:feed(g,bp.inputs['Normal'],old.links[0].from_socket)
    bp.inputs['Strength'].default_value=.43;bp.inputs['Distance'].default_value=.0042
    feed(g,bp.inputs['Height'],ripple);feed(g,old,bp.outputs[0])
    m['r182_landform']='ripples-only'
def crowns():
 rows=[]
 for m in bpy.data.meshes:
    n=m.get('r171_leaf_count')
    if not n or not m.attributes.get('leaf_sheet_162'):continue
    v=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',v.ravel())
    uv=np.empty_like(v);m.attributes['leaf_sheet_162'].data.foreach_get('vector',uv.ravel())
    ids=np.flatnonzero(uv[:,2]>.5);res=int(m['r171_closed_sections'])
    if not (len(ids)==int(n)*6*res):continue
    shapes=v[ids].reshape(int(n),res,6,3)
    sites=shapes[:,:1].mean(2,keepdims=True)
    centres=shapes.mean(2,keepdims=True)
    fac=1.18 if 'near' in m.name else 1.34 if 'middle' in m.name else 1.47
    # Root of each folded leaf remains on its petiole. Preserve the rachis and wood geometry.
    bigger=sites+(centres-sites)*(1.+(fac-1.)*.47)+(shapes-centres)*fac
    v[ids]=bigger.reshape(-1,3)
    m.vertices.foreach_set('co',v.ravel());m.update()
    m['r182_density']=fac;rows.append([m.name,len(shapes),fac])
 return rows
def main():
 s=op(OUT19/'装配/南校园地表与景观.blend')
 held=read(QC/'亲新广场.json')['restored'];remove=[]
 for o in s.objects:
    if str(cid(o)) in held:
        o.hide_render=True;o.hide_viewport=True;o['r182_archived']=True;remove.append(cid(o))
 assert set(remove)==set(held)
 g=location();log=[]
 for m in list(bpy.data.materials):
    if m.library or not m.node_tree or not m.users:continue
    if m.name.startswith('R17 · 校园土草过渡'):plant_response(m,g,False)
    elif m.name.startswith('全校 ·') and any(n.type=='GROUP'and n.node_tree and 'unassigned' in n.node_tree.name for n in m.node_tree.nodes):plant_response(m,g,True)
    elif '北门 | plaza_'in m.name or m.name.startswith(('R17 路水','R15 PBR','R15.1 · R15 PBR')):
        surface_control(m,m.node_tree,None)
    if ('北门 | arch_'in m.name or '路水 ·'in m.name):highlights(m)
    if m.get('r182_landform'):log.append([m.name,m.get('r182_landform')])
 rows=crowns()
 write(QC/'地表响应.json',dict(mask=digest(TMP/'groundmask.npz'),materials=log,sprigs=rows,withdrawn=remove))
 print('surface',len(log),'crowns',len(rows),remove,flush=True)
 save20(GROUND20)
if __name__=='__main__':main()
