import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from grass21 import *
from finish18 import feed,make
from ground20 import op2,mix,maprange,matnoise,scale
ZONE='R183 · 林荫、养护与土草同源'
SOIL='R183 · 承托土、草毡和腐叶层'
BUNDLE=DIST/'装配/校园地被生境R183.blend'
GM='R183 · 林下草层'
TONE='71824f'
def packed():
 d=np.load(WORK21/'field.npz')
 result=[]
 for key in ('zone','aux'):
    a=d[key];h,w=a.shape[:2]
    # Pack the four scalar channels as linear data; alpha carries an independent control, not premultiplication.
    im=bpy.data.images.new('R183 '+key,width=w,height=h,alpha=True,is_data=True)
    im.alpha_mode='CHANNEL_PACKED';im.colorspace_settings.name='Non-Color'
    im.pixels.foreach_set((a.astype('f')/255).ravel());im.update()
    im.file_format='PNG';im.filepath_raw=str(WORK21/(key+'.png'));im.save();im.pack();im.filepath='//生态场/'+key+'.png'
    result.append(im)
 return result,d['low'],d['size']
def output(g,items,x=750,y=0):
 for t,kind in items:g.interface.new_socket(name=t,in_out='OUTPUT',socket_type='NodeSocket'+kind)
 n=g.nodes.new('NodeGroupOutput');n.location=(x,y);return n
def groupref(t,group,x,y):
 n=t.nodes.new('ShaderNodeGroup');n.node_tree=group;n.location=(x,y);n.width=187;return n
def op(g,k,a,b,x,y):
 return op2(g,k,a,b,x,y)
def add(g,a,b,x,y):return op(g,'ADD',a,b,x,y)
def mul(g,a,b,x,y):return op(g,'MULTIPLY',a,b,x,y)
def sub(g,a,b,x,y):return op(g,'SUBTRACT',a,b,x,y)
def fade(g,a,l,h,x,y,c=0.,d=1.):
 f=maprange(g,a,l,h,c,d,x,y);f.node.interpolation_type='SMOOTHSTEP';return f
def vegetation(images,low,size):
 g=bpy.data.node_groups.new(ZONE,'ShaderNodeTree');g.use_fake_user=True
 out=output(g,[('叶基色','Color'),('覆盖','Float'),('裸土','Float'),('高草','Float'),('枯物','Float'),('荫蔽','Float'),('湿度','Float'),('养护','Float'),('枯梢','Float')],1540,523)
 pos=make(g,'NewGeometry',-2190,74).outputs['Position']
 vec=make(g,'VectorMath',-1990,280);vec.operation='SUBTRACT';feed(g,vec.inputs[0],pos);vec.inputs[1].default_value=(*low,0)
 uv=scale(g,vec.outputs[0],(1./size[0],1./size[1],0.),-1780,245)
 v=[]
 for j,im in enumerate(images):
    n=make(g,'TexImage',-1550,625-j*575,'世界米制 · 全图');n.image=im;n.extension='EXTEND';feed(g,n.inputs[0],uv)
    c=make(g,'SeparateColor',-1230,526-j*553);feed(g,c.inputs[0],n.outputs[0]);v.extend(list(c.outputs)+[n.outputs[1]])
 cover,tall,litter,hue,shade,wear,wet,lawn=v
 speck=matnoise(g,pos,7.76,-1060,-834,'叶隙与裸地')
 lowgrain=matnoise(g,pos,1.763,-1201,-442,'根区与斑块')
 detail=add(g,mul(g,lowgrain,.68,-916,-425),mul(g,speck,.32,-873,-649),-666,-477)
 relief=mul(g,sub(g,detail,.5,-489,-474),1.25,-293,-472)
 growth=fade(g,add(g,cover,relief,-123,604),.12,.915,103,536)
 earth=fade(g,add(g,wear,mul(g,relief,-1.28,-133,184),71,157),.13,.91,265,198)
 strong=mul(g,growth,sub(g,1.,mul(g,earth,.87,460,169),658,163),861,310)
 yellow=fade(g,add(g,hue,mul(g,relief,.76,-124,-740),118,-686),.09,.83,331,-683)
 base=mix(g,yellow,colarr('858e43'),colarr('558338'),573,-551)
 deep=mix(g,yellow,colarr('69783a'),colarr('3d632f'),568,-821)
 tint=mix(g,shade,base,deep,837,-623)
 amp=fade(g,detail,.23,.74,783,-1016,.74,1.32)
 color=mix(g,1.,tint,amp,1090,-690,'MULTIPLY')
 dry=fade(g,add(g,sub(g,1.,strong,831,627),mul(g,litter,.33,736,898),1038,838),.085,1.,1252,806,.04,.69)
 for j,val in enumerate([color,strong,earth,tall,litter,shade,wet,lawn,dry]):feed(g,out.inputs[j],val)
 return g
def soil(z):
 g=bpy.data.node_groups.new(SOIL,'ShaderNodeTree');g.use_fake_user=True
 out=output(g,[('土草表面','Shader')],2184,180)
 p=make(g,'NewGeometry',-1996,0).outputs['Position']
 bio=groupref(g,z,-1725,990).outputs
 var=matnoise(g,p,2.4,-1722,-1406,'林下斑驳')
 col=[];rough=[];bump=[];docs=[]
 for j,(key,folder,sz,angle) in enumerate([('park_dirt',ROOT/'材质/地表补查',1.78,.21),('brown_mud_leaves_01',R16/'地表扫描',1.94,-.62),('sparse_grass',ROOT/'材质/地表补查',1.28,.48),('leafy_grass',ROOT/'材质/地表补查',1.83,-.25)]):
    a=make(g,'VectorRotate',-1674,287-j*506);a.rotation_type='Z_AXIS';a.inputs['Angle'].default_value=angle;feed(g,a.inputs[0],p)
    uv=scale(g,a.outputs[0],(1./sz,1./sz,1.),-1448,350-j*524)
    dat=[]
    for i,tag in enumerate(['Diffuse','Rough','Displacement']):
        file=folder/(key+'_'+tag+'.jpg')
        im=bpy.data.images.load(str(file),check_existing=True);im.colorspace_settings.name='sRGB'if i==0 else 'Non-Color'
        im.pack();im.filepath='//生态场/'+file.name
        n=make(g,'TexImage',-1257+314*i,357-562*j,key);n.image=im;feed(g,n.inputs[0],uv);dat.append(n.outputs[0])
        docs.append(dict(scan=key,channel=tag,sha=digest(file),page='https://polyhaven.com/a/'+key,license='CC0-1.0',period_in_scene_m=sz))
    col.append(dat[0]);rough.append(dat[1]);bump.append(dat[2])
 write(QC21/'扫描来源.json',docs)
 decay=fade(g,add(g,bio['枯物'],mul(g,var,.48,-401,967),-191,939),.24,1.,47,965,.055,.84)
 grass=mix(g,1.,bio[0],(.76,.84,.63,1.),-381,653,'MULTIPLY')
 substrate=mix(g,decay,col[0],col[1],-227,224)
 substrate=mix(g,.64,substrate,(.82,.60,.46,1.),94,226,'MULTIPLY')
 soilwet=fade(g,bio['湿度'],0.,1.,-150,-14,1.04,.67)
 substrate=mix(g,1.,substrate,soilwet,334,210,'MULTIPLY')
 v=mix(g,sub(g,1.,bio['养护'],21,488),col[2],col[3],271,533)
 gray=make(g,'RGBToBW',502,762);feed(g,gray.inputs[0],v)
 gain=maprange(g,gray.outputs[0],.042,.26,.34,1.29,721,737)
 felt=mix(g,.91,grass,gain,968,638,'MULTIPLY')
 mottled=mix(g,.09,felt,v,1164,649)
 # Dark soil remains readable through sward islands. No height displacement of the original mesh.
 density=mul(g,bio['覆盖'],.96,1063,962)
 ramp=mix(g,density,substrate,mottled,1393,426)
 fine=matnoise(g,p,144.,-452,-1806,'土粒和腐殖')
 stone=mix(g,decay,bump[0],bump[1],173,-816)
 stem=mix(g,bio['养护'],bump[3],bump[2],159,-1059)
 h=mix(g,density,stone,stem,524,-862)
 n=make(g,'Bump',801,-713,'凹凸有物理尺度');n.inputs['Distance'].default_value=.013;n.inputs['Strength'].default_value=.61;feed(g,n.inputs['Height'],h)
 b=make(g,'Bump',1125,-547);b.inputs['Distance'].default_value=.0019;b.inputs['Strength'].default_value=.41;feed(g,b.inputs['Height'],fine);feed(g,b.inputs['Normal'],n.outputs[0])
 gloss=mix(g,decay,rough[0],rough[1],367,-178)
 gloss1=mix(g,bio['养护'],rough[3],rough[2],374,-404)
 value=mix(g,density,gloss,gloss1,676,-142)
 rr=fade(g,value,.19,.91,952,-137,.56,.92)
 f=make(g,'BsdfPrincipled',1759,233);feed(g,f.inputs[0],ramp);feed(g,f.inputs['Roughness'],rr);feed(g,f.inputs['Normal'],b.outputs[0])
 f.inputs['Specular IOR Level'].default_value=.20
 feed(g,out.inputs[0],f.outputs[0]);return g
def blade(z,i):
 m=bpy.data.materials.new('R183 · '+['细叶草毡','长叶阴草','林缘新梢','覆地圆叶','旧叶边','败叶与枯梗','矮花穗','枯叶脉','腐木色'][i])
 m.use_nodes=True;m.diffuse_color=colarr(['73874a','486f3c','748a43','517635','8d7e48','80603e','bbad77','917453','58432d'][i])
 g=m.node_tree;g.nodes.clear()
 out=make(g,'OutputMaterial',1553,147)
 attr=make(g,'Attribute',-1227,229);attr.attribute_name='r183_lamina'
 value=make(g,'SeparateXYZ',-934,219);feed(g,value.inputs[0],attr.outputs['Vector']);height,brown,rib=value.outputs
 bio=groupref(g,z,-1322,630).outputs
 info=make(g,'ObjectInfo',-1213,-265)
 tint=maprange(g,info.outputs['Random'],0.,1.,.76,1.26,-846,-414)
 s=mul(g,maprange(g,height,0.,1.,.32,1.39,-541,400),tint,-318,343)
 ridge=maprange(g,rib,.1,.95,.91,1.12,-403,78);s=mul(g,s,ridge,-58,240)
 hue=mix(g,[.12,.56,.26,.61,.46,.12,.3,.29,.4][i],bio[0],tuple(m.diffuse_color),-570,719)
 actual=mix(g,1.,hue,s,172,541,'MULTIPLY')
 straw=mix(g,height,colarr('5b402a'),colarr('b69958'),-52,-97)
 d=add(g,brown,mul(g,bio['枯梢'],.18,-368,-234),161,-186);d.node.use_clamp=True
 final=mix(g,d,actual,straw,403,266)
 if i>=5:final=mix(g,.76,final,tuple(m.diffuse_color),656,333)
 uv=make(g,'Attribute',-1154,-1216);uv.attribute_name='r183_leafuv'
 flow=scale(g,uv.outputs['Vector'],(8.5,2.1,77.),-911,-1218)
 veinflow=matnoise(g,flow,1.,-657,-1211,'沿叶脉的细丝')
 mask=maprange(g,veinflow,.23,.71,.68,1.22,-413,-1212)
 mid=make(g,'SeparateXYZ',-646,-1647);feed(g,mid.inputs[0],uv.outputs['Vector'])
 stripe=fade(g,op(g,'ABSOLUTE',mid.outputs[0],0.,-409,-1672),.0,.089,-170,-1503,.34,0.)
 fibers=add(g,mask,stripe,46,-1175)
 final=mix(g,.83,final,fibers,640,854,'MULTIPLY')
 surf=make(g,'BsdfPrincipled',868,469);feed(g,surf.inputs[0],final);surf.inputs['Specular IOR Level'].default_value=.139
 surf.inputs['Roughness'].default_value=.654 if i<5 else .81
 grain=matnoise(g,make(g,'NewGeometry',193,-618).outputs['Position'],316.,412,-626,'叶面细理')
 vein=make(g,'Bump',686,-580);vein.inputs['Distance'].default_value=.00035;vein.inputs['Strength'].default_value=.25
 feed(g,vein.inputs['Height'],add(g,grain,mul(g,fibers,.79,250,-1124),410,-973));feed(g,surf.inputs['Normal'],vein.outputs[0])
 tr=make(g,'BsdfTranslucent',863,-230);feed(g,tr.inputs[0],final)
 node=make(g,'MixShader',1282,185);node.inputs[0].default_value=.23 if i<5 else .095
 feed(g,node.inputs[1],surf.outputs[0]);feed(g,node.inputs[2],tr.outputs[0]);feed(g,out.inputs[0],node.outputs[0])
 return m
def link(p):
 with bpy.data.libraries.load(str(BUNDLE),link=True)as (a,b):
    b.node_groups=[ZONE,SOIL]
 greens,soil=b.node_groups
 greens.library.filepath='//'+os.path.relpath(BUNDLE,p.parent).replace(os.sep,'/')
 return greens,soil
