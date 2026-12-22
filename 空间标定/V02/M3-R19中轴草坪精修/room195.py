from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from module195 import *
def seat(P,x,y,z,a):
    def at(i,j,k):return (x+i*cos(a)-j*sin(a),y+i*sin(a)+j*cos(a),z+k)
    def b(i,j,k,w,d,h,r,m):P.softbox(*at(i,j,k),w,d,h,r,m,a)
    P.rod(at(0,0,.083),at(0,0,.406),.042,'dh',n=16)
    for i in range(5):
        u,v=cos(i*tau/5)*.271,sin(i*tau/5)*.271
        P.rod(at(0,0,.128),at(u,v,.085),.027,'brushed',.021,10)
        P.rod(at(u,v,.085),at(u,v,.046),.017,'dh')
        P.rod(at(u-.023,v,.04),at(u+.023,v,.04),.04,'black')
    b(0,0,.399,.459,.419,.042,.05,'dh');b(0,0,.451,.508,.466,.08,.082,'blackpad')
    for s in [-1,1]:
        P.rod(at(.187*s,.165,.406),at(.186*s,.253,.831),.018,'brushed')
        P.rod(at(.219*s,-.152,.411),at(.261*s,-.107,.634),.014,'brushed')
        P.rod(at(.261*s,-.107,.634),at(.261*s,.169,.635),.015,'brushed')
        P.rod(at(.261*s,.169,.637),at(.218*s,.16,.416),.014,'brushed')
        b(.262*s,.026,.656,.061,.338,.032,.023,'leather')
    b(0,.237,.752,.465,.085,.383,.041,'leather')
    for off in (-.123,0,.123):b(0,.193,.746+off,.433,.032,.109,.015,'blackpad')
def bookcase(P,x,y,z,w):
    for sign in [-1,1]:
        P.box(x+sign*(w/2-.022),y,z+.988,.044,.414,1.976,'oldwood')
    P.box(x,y+.193,z+.99,w-.088,.028,1.974,'walnut')
    P.box(x,y,z+.05,w-.086,.4,.1,'walnut');P.box(x,y,z+1.991,w+.044,.45,.042,'oldwood')
    rng=random.Random(int(x*1253))
    for j in range(6):
        P.box(x,y,z+.144+j*.36,w-.088,.391,.029,'walnut')
        if j==5:continue
        u=x-w/2+.058
        while u<x+w/2-.129:
            t=rng.uniform(.023,.069);h=rng.uniform(.244,.32);H=z+.159+j*.36
            P.box(u+.5*t,y-.019,H+h/2,t-.0015,.235,h,rng.choice(['russet','limebook','tealbook','paper','redbook','card','fog']))
            P.box(u+.5*t,y-.138,H+h-.066,t*.7,.006,.017,'paper');u+=t
    for sign in [-1,1]:
        xc=x+sign*(w/4-.006)
        P.box(xc,y-.205,z+1.05,w*.5-.058,.012,1.775,'insideglass')
        for s in [-1,1]:P.box(xc+s*(w/4-.028),y-.215,z+1.038,.038,.041,1.858,'oldwood')
        for a in [.139,1.951]:P.box(xc,y-.213,z+a,w*.5-.015,.043,.046,'oldwood')
        P.box(x+.063*sign,y-.244,z+.9,.017,.043,.136,'small_gold')
def meeting(s,by):
    P=columns(s,91,'BOYA-2023-HALL');z=24.945;room='L2/E1'
    old=by['R194/091/L2-E1']
    P.start('长桌与十把会议椅','furniture',room)
    x=3.886;y=.804
    # two lengths and two half-widths, each supported by its own return and a shared stretcher
    for j in (-1,1):
        for h in [-1,1]:
            P.softbox(x+j*.372,y+h*.866,z+.742,.742,1.728,.056,.026,'desk')
            P.box(x+j*.368,y+h*.878,z+.701,.705,1.68,.03,'walnut')
        for h in (-1,0,1):
            P.box(x+j*.601,y+1.5*h,z+.348,.068,.097,.696,'brushed')
            P.box(x+j*.601,y+1.5*h,z+.018,.111,.156,.036,'dh')
        P.box(x+j*.451,y,z+.364,.038,3.121,.54,'walnut')
        for a in range(5):
            Y=y+(a-2)*.664
            seat(P,x+j*1.047,Y,z,-j*pi/2)
            study_kit(P,x+j*.481,Y,z+.770,-j*pi/2,['fog','card','limebook','russet','paper'][(a+j)%5])
            if (a+j)%3!=0:cup(P,x+j*.338,Y+.222,z+.770)
            P.box(x+j*.222,Y,z+.775,.101,.202,.01,'small_gold')
            for h in [-1,1]:
                P.rod((x+j*.222+h*.047,Y-.09,z+.78),(x+j*.222,Y-.09,z+.865),.0035,'card',n=8)
                P.solid([(x+j*.222+h*.047,Y+v,z+.78+dh) for v,dh in [(-.089,0),(.089,0),(.089,.001),(-.089,.001)]],[(x+j*.222,Y+v,z+.865+dh)for v,dh in [(-.089,0),(.089,0),(.089,.001),(-.089,.001)]],'card')
    P.box(x,y,z+.775,.079,3.318,.009,'brushed')
    new=P.end(.003)
    old.data=new.data;old['r195_revision']='R19.5';old['source_ids_json']=new['source_ids_json'];old['r195_unit']=91
    bpy.data.objects.remove(new,do_unlink=True)
    P.start('北窗投影幕与木柜','equipment',room)
    bookcase(P,2.117,4.296,z,1.003);bookcase(P,5.604,4.31,z,1.122)
    for X in [x-.607,x+.607]:
        P.box(X,3.953,z+.037,.094,.621,.074,'dh')
        P.box(X,3.971,z+.824,.055,.069,1.594,'black')
    P.softbox(x,3.904,z+1.428,2.262,.128,1.305,.029,'black')
    P.box(x,3.837,z+1.431,2.175,.007,1.218,'display')
    P.box(x,3.828,z+.812,.184,.009,.019,'brushed')
    P.box(x,3.923,z+2.089,2.295,.137,.038,'dh')
    P.box(x,3.918,z+.671,1.464,.288,.027,'dh')
    P.box(x,3.911,z+.714,.568,.227,.068,'black')
    for i in range(9):P.box(x-.235+i*.057,3.795,z+.708,.024,.008,.013,'brushed')
    P.end(.0026)
    P.start('北窗横楣及折叶','window',room)
    for X in [2.774,4.638]:
        P.box(X,4.545,z+2.546,1.359,.111,.135,'oldwood')
        P.box(X,4.539,z+2.138,1.23,.119,.097,'walnut')
        for j in (-1,1):P.box(X+j*.646,4.558,z+1.679,.094,.104,1.859,'oldwood')
        for j in (-1,1):
            for l in range(22):P.box(X+j*.287,4.653,z+.916+.051*l,.511,.051,.021,'fabric_gray')
    P.end(.002)
    P.start('会议室顶棚与灯槽','equipment',room)
    P.box(4.118,1.428,28.535,5.178,6.37,.091,'lime')
    P.cove(1.54,6.699,-1.74,4.586,28.489)
    for k,xl in enumerate([2.71,5.22]):
        for j,yl in enumerate([-.046,2.452]):P.batten('Boya'+str(k)+str(j),xl,yl,28.49,1.116,19.5,True,True)
    for xwall in [1.555,6.692]:
        P.box(xwall,.147,z+.064,.051,3.716,.128,'oldwood')
    P.end(.002)
    return P.lights
def exam(s,by):
    P=columns(s,124,'CLINIC-2024-3F');z=26.2;r='L3-S03';x=13.67
    P.start('诊室三面帘轨及滑扣','equipment',r)
    for i,y in enumerate([1.132,2.045,3.123]):
        P.rod((14.227,y,z+2.24),(14.227,y,28.749),.012,'stainless')
        P.rod((14.227,y,28.713),(14.227,y,28.748),.039,'porcelain')
    P.box(14.227,2.137,z+2.243,.051,2.264,.048,'brushed')
    P.box(13.59,3.257,z+2.243,1.229,.04,.048,'brushed')
    P.rod((13.119,3.257,z+2.242),(13.119,3.257,28.748),.013,'stainless')
    for j in range(19):P.rod((14.227,1.055+j*.042,z+2.223),(14.227,1.055+j*.042,z+2.16),.0072,'offwhite')
    P.end(.002)
    P.start('浅绿褶帘','furniture',r)
    for j in range(126):
        def xy(i,h):
            t=i/126;phase=t*2*pi*10;return (14.227+(.029+.029*(1-h))*sin(phase)+.012*cos(3*t+4*h),1.05+t*(.781+.243*(1-h)),z+.277+1.897*h+.013*sin(t*7)*(1-h))
        for k in range(9):
            a=k/9;b=(k+1)/9
            P.poly([xy(j,a),xy(j+1,a),xy(j+1,b),xy(j,b)],[(0,1,2,3)],'mint'if k!=8 else 'glassgreen')
    curtain=P.end()
    m=curtain.modifiers.new('纤维厚度','SOLIDIFY');m.thickness=.0016
    P.start('诊床及踏凳','furniture',r)
    for dx in [-.317,.317]:
        for dy in [-.83,.83]:
            P.box(x+dx,2.066+dy,z+.327,.063,.063,.654,'oak')
            P.box(x+dx,2.066+dy,z+.017,.07,.07,.034,'black')
        P.box(x+dx,2.066,z+.241,.04,1.68,.063,'beech')
    P.softbox(x,2.066,z+.622,.773,1.936,.081,.044,'oak')
    P.softbox(x,2.066,z+.717,.792,1.946,.117,.073,'sky_pad')
    P.softbox(x,1.344,z+.827,.613,.344,.094,.12,'porcelain')
    P.softbox(x,2.215,z+.783,.749,1.322,.025,.044,'paper')
    P.softbox(x+.416,2.561,z+.242,.27,.423,.045,.027,'sky_pad')
    for a in [-1,1]:
        for b in [-1,1]:P.box(x+.416+.096*a,2.561+.17*b,z+.112,.027,.027,.224,'brushed')
    P.end(.006)
    P.start('临床设备带及电脑','equipment',r)
    P.box(16.993,2.136,z+1.244,.119,3.105,.157,'porcelain')
    for i in range(6):
        y=.93+i*.436;P.box(16.921,y,z+1.247,.029,.112,.106,'offwhite')
        for j in [-1,1]:P.box(16.905,y+j*.022,z+1.254,.004,.009,.025,'black')
    monitor(P,16.163,1.912,z+.76);keyboard(P,16.16,1.654,z+.76)
    study_kit(P,16.678,1.766,z+.76,-pi/2,'tealbook')
    for u in range(3):
        P.rod((15.722+u*.074,1.953,z+.76),(15.722+u*.074,1.953,z+.894),.029,'porcelain')
        P.rod((15.722+u*.074,1.953,z+.891),(15.722+u*.074,1.953,z+.912),.023,'green')
    P.end(.001)
    P.start('顶面双管灯及墙脚','equipment',r)
    for j,y in enumerate([1.12,3.109]):
        P.batten('clinic'+str(j),15.015,y,28.745,1.229,18.95)
    for xx in (12.943,17.059):P.box(xx,2.172,z+.059,.057,3.655,.118,'basalt')
    P.end(.0025)
    return P.lights
def related(s,by):
    lamps=[]
    P=columns(s,81,'SOC-103');P.start('103受控顶灯','equipment','L1-103')
    ob=by['L1-103-lights'];vs=P.frame.inv(xyz(ob));low=vs[vs[:,2]<vs[:,2].min()+.004]
    # The actual diffusers have independent rectangular bottoms.
    X=np.unique(np.round(low[:,0],3));Y=np.unique(np.round(low[:,1],3))
    b=ob.data
    for j,p in enumerate(b.polygons):
        if p.normal.z>-.94:continue
        center=P.frame.inv(np.array(ob.matrix_world@p.center))
        if center[2]>low[:,2].min()+.009:continue
        v=vs[list(p.vertices)];w,d=np.ptp(v[:,:2],axis=0)
        if w<.35 or d<.056:continue
        P.light('103-'+str(j),center[0],center[1],center[2]-.014,16.8,w,d,enabled=True)
    lamps+=P.lights
    P=columns(s,89,'MASON-USE');P.start('讨论室灯组和会议资料','equipment','L1/N2')
    for j in [-1,1]:P.batten('304-'+str(j),2.173+1.26*j,3.69,24.863,1.223,18.7)
    for i in range(4):
        xp=1.1+i*.9
        for side in [-1,1]:
            if (i+int(side))%3:study_kit(P,xp,3.675+side*.318,22.3755,pi if side<0 else 0,['tealbook','card','paper','fog'][i])
    P.cove(-2.004,5.99,1.695,5.694,24.86)
    P.end(.002);lamps+=P.lights
    P=columns(s,115,'BS-ROOM');P.start('会见厅灯具','equipment','F1-salon')
    for i,(x,y) in enumerate([(-5.545,-6.186),(-5.718,-9.399)]):
        P.rod((x,y,23.568),(x,y,23.646),.183,'small_gold',n=30)
        P.rod((x,y,23.531),(x,y,23.578),.174,'lit',n=32)
        P.light('salon'+str(i),x,y,23.518,22.13,.312,.316,(1,.812,.615))
    P.end(.002);lamps+=P.lights
    P=columns(s,80,'INF-NORTH')
    P.start('护养院入口等候厅照明','equipment','L1-Lobby')
    P.batten('279lobby',11.48,8.115,24.182,1.24,22.65)
    for i,x in enumerate([9.32,13.38]):P.batten('279-'+str(i),x,5.237,24.181,1.04,13.2)
    P.end(.002);lamps+=P.lights
    return lamps
def glass(s):
 changed={}
 for o in s.objects:
    n=pid(o)
    if o.type!='MESH'or n not in units:continue
    for j,m in enumerate(list(o.data.materials)):
        if not m or not m.name.startswith('R194') or 'glass'not in m.name.lower():continue
        if m in changed:continue
        g=m.node_tree;out=next(q for q in g.nodes if q.type=='OUTPUT_MATERIAL' and q.is_active_output)
        BS=next(q for q in g.nodes if q.type=='BSDF_PRINCIPLED')
        BS.inputs['Transmission Weight'].default_value=.771
        BS.inputs['Roughness'].default_value=.148
        if BS.inputs['Roughness'].is_linked:g.links.remove(BS.inputs['Roughness'].links[0])
        BS.inputs['IOR'].default_value=1.463
        bs0=out.inputs['Surface'].links[0].from_socket
        lp=g.nodes.new('ShaderNodeLightPath');lp.location=(30,-940)
        transparent=g.nodes.new('ShaderNodeBsdfTransparent');transparent.location=(325,-446)
        transparent.inputs[0].default_value=(.913,.94,.921,1.)
        mix=g.nodes.new('ShaderNodeMixShader');mix.location=(596,-47);out.location=(857,6)
        g.links.new(lp.outputs['Is Shadow Ray'],mix.inputs[0]);g.links.new(bs0,mix.inputs[1]);g.links.new(transparent.outputs[0],mix.inputs[2]);g.links.new(mix.outputs[0],out.inputs[0])
        m.name=m.name.replace('R194','R195',1);changed[m]=m.name
 return list(changed.values())
def decorate(s):
 by={key(o):o for o in s.objects}
 mats=glass(s)
 lights=meeting(s,by)+exam(s,by)+related(s,by)
 s.view_layers[0].update()
 wr('使用时段与室内',dict(glazing=mats,lights=lights))
 print('indoor',len(mats),len(lights),flush=True)
if __name__=='__main__':
    from shoot195 import shoot,views
    s=openfile(baseline);decorate(s)
    shoot(s,'pilot-in',[views()[k]for k in ['31a','31c','31g','31e','31f','31h','31d','31b']],672,6,sig0)
