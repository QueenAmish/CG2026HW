"""Room-specific display furniture, exhibits, supports, and services at 475."""

import math
from pathlib import Path

import bpy

from metric_geometry import MeshBuffer
from museum_dimensions import LEVELS, arc
from museum_specimens import butterfly, deer_shape, disc_fish, donor_bust, elephant, peacock, polar_bear, scallop, fossil_panel, turtle


TOUR=("MW-05","MW-14")


def placed(builder,rid,key,name,m,x,y,rotation=0.,height=0.,scale=1.,role="furniture",source=TOUR,state=None,walk="obstacle"):
    room=builder.room_index[rid]
    lev=room["level"]
    z=LEVELS[lev]+height
    c,s=math.cos(rotation),math.sin(rotation)
    b=MeshBuffer()
    b.merge(m,lambda u,v,w:(x+scale*(u*c-v*s),y+scale*(u*s+v*c),z+scale*w))
    builder.emit(key,name,b,role,source,state or ("inferred" if room["state"]=="inferred" else "photo_estimated"),
                 lev,walk,rid,group="展陈 "+lev)
    return lambda u,v,w:(x+scale*(u*c-v*s),y+scale*(u*s+v*c),z+scale*w)


def cabinet(width,depth,height,base=.35,shelves=(),back=True,modules=None,split=.5):
    shell=MeshBuffer()
    glazing=MeshBuffer()
    shell.box(-width*.5,width*.5,-depth*.5,depth*.5,.003,base,"stone")
    shell.box(-width*.51,width*.51,-depth*.52,depth*.52,base-.043,base+.031,"lining")
    for sign in (-1.,1.):
        x=sign*width*.498
        shell.box(x-.026,x+.026,-depth*.5,depth*.5,base,height,"post")
        if depth>.52:
            glazing.box(x-.005,x+.005,-depth*.478,depth*.482,base+.062,height-.055,"exhibit_glass")
    if back:
        shell.box(-width*.491,width*.495,depth*.475,depth*.498,base,height,"panelling")
    else:
        glazing.box(-width*.461,width*.462,depth*.483,depth*.495,base+.039,height-.045,"exhibit_glass")
    shell.box(-width*.508,width*.507,-depth*.510,depth*.508,height-.096,height,"stone_light")
    count=modules or max(1,round(width/1.39))
    divisions=[0.,split,1.] if count==2 else [i/count for i in range(count+1)]
    for i in range(count):
        a=width*(divisions[i]-.5)
        b=width*(divisions[i+1]-.5)
        shell.box(a+.019,b-.021,-depth*.514,-depth*.475,.061,base-.052,"post")
        shell.box(a-.012,a+.023,-depth*.523,-depth*.464,base+.02,height-.046,"frame")
        glazing.box(a+.026,b-.024,-depth*.498,-depth*.487,base+.062,height-.102,"exhibit_glass")
        for h in (base+.051,height-.141):
            shell.box(a+.025,b-.02,-depth*.520,-depth*.464,h-.012,h+.017,"frame")
        shell.tube([((a+b)*.5,-depth*.526,base-.14),((a+b)*.5+.095,-depth*.526,base-.14)],.008,"iron",n=8)
    for z in shelves:
        shell.box(-width*.465,width*.466,-depth*.465,depth*.472,z-.035,z,"lining")
        shell.box(-width*.468,width*.468,-depth*.48,-depth*.461,z-.038,z+.006,"post")
    return shell,glazing


def case(builder,rid,key,label,x,y,w,d,h,theta=0.,b=.33,shelves=(),back=True,modules=None,split=.5):
    s,g=cabinet(w,d,h,b,shelves,back,modules,split)
    placed(builder,rid,key,label,s,x,y,theta)
    builder.emit_case_glass.append(key+"-GLASS")
    placed(builder,rid,key+"-GLASS",label+"·可编辑安全玻璃",g,x,y,theta,role="exhibit_glazing",walk="obstacle")



def add_pu_plaque_relief(buffer, top):
    font_path=Path("C:/Windows/Fonts/Deng.ttf")
    font=bpy.data.fonts.load(str(font_path),check_existing=True)
    legend=bpy.data.curves.new("PU plaque glyph outlines",type="FONT")
    legend.font=font
    legend.body="蒲蛰龙院士"
    legend.extrude=.012
    ob=bpy.data.objects.new(legend.name,legend)
    bpy.context.scene.collection.objects.link(ob)
    try:
        bpy.context.view_layer.update()
        evaluated=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        glyphs=evaluated.to_mesh()
        coordinates=[v.co for v in glyphs.vertices]
        low=[min(p[i] for p in coordinates) for i in range(3)]
        high=[max(p[i] for p in coordinates) for i in range(3)]
        center=[(a+b)*.5 for a,b in zip(low,high,strict=True)]
        scale=min(.286/(high[0]-low[0]),.048/(high[1]-low[1]))
        points=[(-(x-center[0])*scale,.1514+(.0018*(z-low[2])/(high[2]-low[2])),
                 top-.071+(y-center[1])*scale) for x,y,z in coordinates]
        faces=[face.vertices[:] for face in glyphs.polygons]
        buffer.add(points,faces,"stone_dark")
        evaluated.to_mesh_clear()
    finally:
        bpy.data.objects.remove(ob,do_unlink=True)
        bpy.data.curves.remove(legend)
        if font.users==0:
            bpy.data.fonts.remove(font)


def table(w=1.28,d=.68,h=.748):
    m=MeshBuffer()
    m.cushion(0,0,h-.054,h,w,d,.046,"lining")
    for x in (-w*.427,w*.427):
        for y in (-d*.394,d*.394):
            m.box(x-.027,x+.026,y-.025,y+.025,.004,h-.038,"post")
            m.cushion(x,y,0.,.023,.092,.081,.016,"stone_dark")
    for s in (-1,1):
        y=s*d*.396
        m.box(-w*.429,w*.43,y-.023,y+.024,h-.126,h-.042,"panelling")
    return m


def chair():
    m=MeshBuffer()
    for s in (-1,1):
        x=s*.166
        m.tube([(x*1.12,-.222,0),(x,-.190,.437),(x,.183,.442),(x*1.13,.193,0)], .022,"frame",n=12)
        m.tube([(x,.190,.389),(x,.216,.793)],.022,"frame",n=12)
        m.tube([(x,-.193,.202),(x,.191,.217)],.018,"frame",n=10)
    m.cushion(0,-.004,.399,.472,.433,.431,.061,"panelling")
    m.cushion(0,.203,.571,.814,.388,.070,.041,"lining")
    return m


def shelving(w=1.21,d=.42,h=1.85,archive=False):
    m=MeshBuffer()
    for s in (-1,1):
        x=s*w*.459
        m.box(x-.028,x+.028,-d*.5,d*.5,.025,h,"post")
    m.box(-w*.437,w*.436,d*.438,d*.493,.028,h,"panelling")
    for i in range(6):
        z=.123+i*(h-.155)/5
        m.box(-w*.43,w*.432,-d*.512,d*.446,z-.025,z,"lining")
        if i>=5:
            continue
        n=7 if archive else 9
        for j in range(n):
            x=-w*.389+j*w*.78/n
            width=w*.61/n
            z1=z+(.156 if archive else .177+(j*7%8)*.014)
            m.box(x,x+width,-d*.451,d*.331,z+.004,z1,"panelling")
            m.box(x+.008,x+width-.007,-d*.459,-d*.443,z1-.031,z1-.012,"ivory")
            if archive:
                m.tube([(x+width*.34,-d*.467,z1-.070),(x+width*.68,-d*.467,z1-.071)],.009,"iron",n=7)
    return m


def specimen_wall(w,h,num=4):
    m=MeshBuffer()
    m.box(-w/2,w/2,-.042,.07,.24,h,"panelling")
    for j in range(num):
        hh=.35+(h-.45)*(j+.5)/num
        m.box(-w*.46,w*.46,-.065,-.043,hh-.096,hh+.096,"ivory")
        m.box(-w*.438,w*.436,-.075,-.065,hh+.069,hh+.076,"lining")
        for i in range(4):
            x=-w*.403+i*w*.209
            m.box(x,x+w*.145,-.079,-.062,hh-.063,hh+.045,"stone")
            for k in range(5):
                y=hh-.045+k*.014
                m.box(x+.009,x+w*.13,-.083,-.076,y,y+.005,"panelling")
    return m


def pleated_curtain(w=1.62,h=2.57):
    m=MeshBuffer()
    x_samples,z_samples=161,24
    nodes=[]
    for i in range(z_samples):
        t=i/(z_samples-1)
        for k in range(x_samples):
            u=k/(x_samples-1)
            x=(u-.5)*w
            y=.057*math.sin(u*23*math.tau+.55*math.sin(t*3)+.53*math.sin(u*31))
            z=.25+t*h
            z+=.019*math.cos(u*11)*max(0.,1-t*8)
            nodes.append((x,y,z))
    faces=[(i*x_samples+j,i*x_samples+j+1,(i+1)*x_samples+j+1,(i+1)*x_samples+j)
           for i in range(z_samples-1) for j in range(x_samples-1)]
    m.add(nodes,faces,"linen",True)
    m.tube([(-w*.54,0.,h+.261),(w*.54,0.,h+.261)],.019,"lining",n=11)
    for i in range(19):
        x=-w*.48+i*w*.96/18
        m.tube([(x,.002,h+.232),(x,.004,h+.262)],.011,"post",n=10)
    return m


def archive_drawers(w=1.21,h=1.77):
    m=MeshBuffer()
    m.box(-w*.5,w*.5,-.303,.303,.032,h,"lining")
    for k in range(13):
        z=.134+k*(h-.166)/13
        d=(h-.162)/13-.007
        m.box(-w*.471,w*.470,-.329,-.297,z,z+d,"post" if k%4==0 else "panelling")
        m.box(-w*.406,-w*.240,-.339,-.326,z+.024,z+d-.023,"ivory")
        for x in (-w*.36,w*.338):
            m.tube([(x-.065,-.333,z+d*.44),(x-.045,-.365,z+d*.45),(x+.048,-.363,z+d*.46),
                    (x+.068,-.333,z+d*.43)],.0093,"frame",n=10)
    return m


def lab_objects():
    m=MeshBuffer()
    m.cushion(-.288,.034,0.,.036,.244,.258,.032,"post")
    m.tube([(-.288,.083,.024),(-.288,.120,.168),(-.288,.039,.318)],.026,"stone",n=14)
    m.tube([(-.297,.049,.389),(-.292,-.011,.295),(-.289,-.058,.245)],.023,"frame",n=13)
    m.cushion(-.289,-.012,.147,.173,.144,.136,.022,"lining")
    m.lathe(.209,-.105,[(.003,.050),(.014,.061),(.108,.061),(.141,.042),(.192,.041),(.210,.044)],"stone_light",24)
    m.cushion(.208,-.105,.21,.232,.096,.098,.021,"frame")
    m.box(.047,.21,.09,.247,.003,.041,"ivory")
    for n in range(6):
        m.box(.06,.202,.103+n*.019,.108+n*.019,.043,.046,"lining")
    return m


def photo_station():
    m=MeshBuffer()
    m.cushion(0,0,.004,.044,.693,.482,.056,"lining")
    m.box(-.264,.266,-.18,.182,.043,.053,"stone")
    for xx in (-.211,.213):
        for q in range(11):
            y=-.143+q*.027
            m.box(xx-.029,xx+.027,y,y+.003,.053,.057,"panelling")
    m.tube([(.197,.168,.036),(.197,.168,.529),(.099,.086,.539),(.008,.026,.539)],.019,"post",n=16)
    m.cushion(.016,.018,.455,.552,.151,.123,.023,"frame")
    m.lathe(.008,.019,[(.376,.034),(.386,.047),(.407,.056),(.445,.057),(.468,.044)],"stone_dark",27)
    for s in (-1,1):
        x=s*.275
        m.tube([(x,.098,.032),(x+.011,.115,.329),(x-.011,.073,.359)],.014,"post",n=13)
        m.cushion(x-.016,.060,.352,.396,.132,.099,.020,"stone_light")
    return m


def porcelain():
    m=MeshBuffer()
    m.lathe(-.38,.139,[(.004,.110),(.036,.123),(.28,.088),(.615,.079),(.738,.176),(.793,.211),(.799,.195),
                        (.774,.173),(.734,.094),(.720,.019)],"ceramic",29)
    m.tube([(-.364,.25,.799),(-.366,.254,.906),(-.364,.144,.91),(-.367,.113,.874)],.014,"iron",n=16)
    m.lathe(.304,.095,[(.012,.146),(.077,.159),(.266,.117),(.32,.152),(.433,.185),(.452,.163),(.418,.132),
                       (.387,.107),(.371,.036)],"ceramic",26)
    m.cushion(.30,.267,.329,.738,.286,.153,.052,"ceramic")
    m.cushion(-.344,.472,.841,1.011,.22,.038,.018,"post")
    return m


def screen(w=.37,d=.29):
    m=MeshBuffer()
    m.cushion(0,0,0,.055,w+.11,d+.067,.053,"stone_dark")
    m.prism([(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)],.048,.859,"lining",
            matrix=lambda x,y,z:(x,y-.076*z,z))
    for i in range(3):
        m.box(-w*.36,w*.37,-d*.526,-d*.501,.623+.061*i,.663+.061*i,"frame")
    m.cushion(0,-.054,.866,.972,w+.018,d+.039,.043,"post")
    m.box(-w*.454,w*.454,-d*.498,d*.449,.97,.991,"glass_mid",matrix=lambda x,y,z:(x,y,z+y*.342))
    return m


def slanted_sign(w=.69,h=.55):
    m=MeshBuffer()
    m.cushion(0,0,0.,.064,w+.17,.44,.027,"stone")
    m.box(-w*.433,w*.431,-.165,.218,.048,h-.23,"stone")
    m.box(-w/2,w/2,-.263,.26,h-.24,h-.17,"stone_dark",matrix=lambda x,y,z:(x,y,z+.495*y))
    m.box(-w*.44,w*.44,-.214,.219,h-.169,h-.156,"lining",matrix=lambda x,y,z:(x,y,z+.497*y))
    for n in range(10):
        y=-.171+n*.037
        m.box(-w*.402,w*(.25+(3*n%5)*.021),y,y+.005,h-.155,h-.152,"stone",
              matrix=lambda x,y,z:(x,y,z+.497*y))
    return m


def landscape_rock(w,d,h):
    m=MeshBuffer()
    for level,n in ((0.,19),):
        shapes=[]
        for k,(z,scalar) in enumerate(((0.,.885),(.116,.99),(.34,1.),(.61,.84),(.78,.771),(.96,.49),(1.,.237))):
            row=[]
            for j in range(n):
                t=j*math.tau/n
                sway=1.+.10*math.sin(7*t+k*.51)+.071*math.cos(4*t-k*.65)
                row.append((w*.50*math.cos(t)*sway*scalar,d*.50*math.sin(t)*sway*scalar,
                            z*h+(.041*math.sin(5*t+k) if k else -.006)))
            shapes.append(row)
        from museum_specimens import rings
        rings(m,shapes,"stone")
    return m


def long_rock_wall():
    m=MeshBuffer()
    layers=33
    across=33
    skin=[]
    for j in range(layers):
        t=j/(layers-1)
        for i in range(across):
            s=i/(across-1)
            y=-2.25+4.25*s
            ceiling=4.74+.50*math.sin(2.8*s)+.19*math.sin(s*18.)
            z=t*ceiling
            band=.091*math.sin(t*38.4+.31*math.sin(s*17))
            facets=.094*math.cos(s*29.3+1.41*t)+.103*math.sin(s*17.9-z*2.1)
            x=-3.34+band+facets-.28*t+.14*math.sin(s*4.9)
            skin.append((x,y+.023*math.sin(i*9.+j*.65),z+.224))
    for j in range(layers-1):
        for i in range(across-1):
            a=j*across+i
            ids=(a,a+1,a+across+1,a+across)
            poly=[skin[q] for q in ids]
            hue="stone_dark" if (j*17+i*7)%32==0 else ("alt" if j%7==0 else "stone")
            m.add(poly,[(0,1,2),(0,2,3)] if (i+j)%2==0 else [(0,1,3),(1,2,3)],hue)
    return m


def contact(builder,subject,support,transform,xyz,label,tolerance=.034):
    builder.asset_contacts.append({"subject":subject,"support":support,"name":label,
                                   "expected":{"world_xyz":list(builder.xyz(transform(*xyz))),
                                               "limit_m":tolerance}})


def headliners(builder):
    plateau=MeshBuffer()
    plateau.box(-3.52,3.50,-2.52,2.55,.001,.256,"stone")
    for j in range(10):
        x=-3.46+j*.24
        rock=landscape_rock(.73+(j%3)*.30,.58+(j%2)*.23,.64+(j%4)*.275)
        plateau.merge(rock,lambda a,b,c:(x+a,-2.17+b,c+.023))
    plateau.merge(long_rock_wall(),lambda x,y,z:(x,y,z))
    for i in range(44):
        x=-3.38+.154*i
        plateau.tube([(x,-2.512,.24),(x+.018,-2.514,.618)],.056,"panelling",n=13)
    for k in range(36):
        y=-2.38+k*.138
        plateau.tube([(3.462,y,.24),(3.474,y,.619)],.050,"panelling",n=13)
    plateau.box(3.42,3.51,-2.5,2.56,.22,.303,"lining")
    log=[(-3.22,-1.21,.98),(-2.64,-1.06,1.43),(-2.18,-.92,2.14),(-2.21,-.67,2.86),(-1.05,-.53,3.68)]
    plateau.tube(log,[.265,.234,.180,.144,.090],"stone_dark",n=25)
    for end in ((.39,.55,3.77),(-.84,.59,3.29),(-1.38,-.32,3.89)):
        plateau.tube([log[3],tuple((a+b)/2 for a,b in zip(log[3],end)),end],[.104,.078,.022],"stone",n=14)
    placed(builder,"L1-ELEPHANTS","ELEPHANT-HABITAT","亚洲象实景·岩壁、低竹栏、倒木和底座",plateau,-2.91,-7.64,
           source=("MW-01","MW-03","MW-04","MW-05","MW-14"),role="pedestal")
    for i,(x,y,a,scale) in enumerate(((-3.24,-6.27,.102,.84),(-3.44,-8.55,.167,.728)),1):
        b,orn,feet=elephant(i-1)
        t=placed(builder,"L1-ELEPHANTS",f"ELEPHANT-{i}",f"亚洲象 {i}·身体、腿和象鼻",b,x,y,a,.254,scale,
                 role="exhibit",source=("MW-01","MW-03","MW-04","MW-05"))
        placed(builder,"L1-ELEPHANTS",f"ELEPHANT-DETAIL-{i}",f"亚洲象 {i}·耳廓、象牙、眼口与趾甲",orn,x,y,a,.254,scale,
               role="exhibit",source=("MW-01","MW-03","MW-04","MW-05"))
        for j,p in enumerate(feet):
            contact(builder,f"ELEPHANT-{i}","ELEPHANT-HABITAT",t,p,f"elephant-{i}-foot-{j+1}",.029)

    case(builder,"L1-SPECIES","BEAR-CASE","北极熊独立框玻陈列柜",-10.27,-8.20,3.96,2.33,2.65,b=.36,back=False,modules=1)
    support=MeshBuffer()
    support.cushion(0,0,.003,.176,3.533,1.783,.263,"stone_light")
    for x,y in ((-1.48,-.617),(1.35,.564),(-.607,.237),(.805,.512),(-1.15,.391)):
        support.merge(landscape_rock(.61,.43,.193),lambda a,b,c:(x+a,y+b,c))
    placed(builder,"L1-SPECIES","BEAR-ICE","北极熊冻土与脚部真实支承",support,-10.27,-8.2,height=.359,role="pedestal")
    b,d,feet=polar_bear()
    t=placed(builder,"L1-SPECIES","POLAR-BEAR","北极熊抬前掌姿态与连续身体",b,-10.37,-8.18,-.386,.533,.968,
             role="exhibit",source=("MW-01","MW-05","MW-07"))
    placed(builder,"L1-SPECIES","POLAR-BEAR-DETAIL","北极熊·眼耳、嘴吻、牙与前爪",d,-10.37,-8.18,-.386,.533,.968,
           role="exhibit",source=("MW-01","MW-05","MW-07"))
    for j,p in enumerate(feet):
        contact(builder,"POLAR-BEAR","BEAR-ICE",t,p,f"bear-foot-{j+1}")

    case(builder,"L1-FOSSILS","FOSSIL-NICHE","嵌墙鱼龙化石柜",1.36,16.04,3.38,.99,2.729,math.pi/2,b=.413,modules=1)
    q=fossil_panel()
    low=min(z for x,y,z in q.vertices)
    fp=MeshBuffer()
    fp.box(-1.256,1.263,-.177,.147,low-.053,low+.026,"stone")
    for x in (-.956,.769):
        fp.box(x-.028,x+.027,-.149,.073,low-.044,.242,"frame")
        fp.box(x-.071,x+.069,-.159,-.145,low-.014,low+.043,"iron")
    t=placed(builder,"L1-FOSSILS","FOSSIL-RECONSTRUCTION","鱼龙石板·眼眶、脊椎、弧肋和鳍骨浮雕",q,1.225,16.04,math.pi/2,1.47,
             role="exhibit",source=("MW-01","MW-05","MW-07","MW-14","MW-17"))
    placed(builder,"L1-FOSSILS","FOSSIL-FITTINGS","鱼龙板坐托及两支跨石后托",fp,1.225,16.04,math.pi/2,1.47,role="pedestal")
    p=min(q.vertices,key=lambda a:a[2])
    contact(builder,"FOSSIL-RECONSTRUCTION","FOSSIL-FITTINGS",t,p,"fossil-slab-lowest-sample",.045)
    for i,y in enumerate((9.72,13.02,19.35,21.64),1):
        case(builder,"L1-FOSSILS",f"FOSSIL-CASE-{i}","双墙化石柜·分格框、底胆和薄层板",1.41,y,2.08,.66,2.43,
             math.pi/2,b=.49,shelves=(.84,1.39,1.92))
        tray=MeshBuffer()
        for j in range(13):
            a=(j%5-2)*.305
            z=.78+.531*(j//5)
            s=scallop(.049+.015*((3*j)%5))
            tray.merge(s,lambda x,y,h:(a+x,.06+y,z+h))
        placed(builder,"L1-FOSSILS",f"FOSSIL-ITEMS-{i}","贝壳、盾形石板及薄浮凸件",tray,1.41,y,math.pi/2,role="exhibit")

    case(builder,"L3-ECOLOGY","MARINE-DIORAMA","海生生态通长柜",-10.67,-10.23,6.04,2.47,2.93,math.pi,b=.31,modules=2,split=.597)
    marine=MeshBuffer()
    marine.box(-2.82,2.79,-1.05,1.04,.005,.20,"stone")
    for i in range(18):
        x=-2.83+.315*i
        y=.19+.21*math.sin(i*2.16)
        marine.merge(landscape_rock(.55+(i%3)*.19,.62,.19+(i%4)*.118),lambda a,b,c:(a+x,b+y,c+.011))
    placed(builder,"L3-ECOLOGY","MARINE-HABITAT","水下栖景·实底、礁块与疏水枝",marine,-10.67,-10.23,math.pi,.318,role="pedestal")
    for i,(x,y,a,s) in enumerate(((-12.212,-10.18,.10,.794),(-9.060,-10.72,math.pi-.26,.682)),1):
        fy=.765 if i==2 else .723
        fm=disc_fish(i-1)
        transform=placed(builder,"L3-ECOLOGY",f"MARINE-FISH-{i}",f"海生生态圆盘鱼形 {i}·鳍、鳃与胸鳍",fm,x,y,a,fy,s,role="exhibit")
        feet=MeshBuffer()
        for q in (-.327,.173):
            height=(.175 if q<0 else .168)*s
            feet.lathe(q*s,.0,[(.346,.077),(.370,.060),(fy+height+.013,.015)],"post",16)
        placed(builder,"L3-ECOLOGY",f"MARINE-MOUNT-{i}","圆盘鱼形托柱",feet,x,y,a,role="pedestal")
        p=(.173,0,.168)
        contact(builder,f"MARINE-FISH-{i}",f"MARINE-MOUNT-{i}",transform,p,f"marine-fish-{i}-mount",.050)
    tet=turtle()
    tp=MeshBuffer()
    tp.lathe(-.118,0,[(.503,.081),(.519,.055),(.587,.031),(.675,.030)],"post",22)
    t=placed(builder,"L3-ECOLOGY","MARINE-TURTLE","生态海龟背甲、鳍肢、颈喙与实际托座",tet,-10.39,-9.72,.81,.559,.628,
             role="exhibit")
    placed(builder,"L3-ECOLOGY","MARINE-TURTLE-MOUNT","海龟标本底部定位支承",tp,-10.39,-9.72,.81,role="pedestal")
    contact(builder,"MARINE-TURTLE","MARINE-TURTLE-MOUNT",t,(-.118/.628,0,.178),"turtle-underbody",.046)

    case(builder,"L3-BIRDS","PEACOCK-CASE","开屏鸟类端部玻璃陈列柜",-2.94,-6.62,3.87,1.63,2.75,math.pi,b=.38,modules=1)
    stand=MeshBuffer()
    stand.cushion(0,0,.01,.065,.761,.429,.061,"lining")
    stand.tube([(-.437,-.097,.022),(-.021,.086,.305),(.391,.093,.447)],[.093,.065,.015],"stone_dark",n=19)
    stand.box(-.206,.235,-.121,.117,.073,.177,"panelling")
    t=placed(builder,"L3-BIRDS","PEACOCK","开屏孔雀·三层尾羽、羽轴、爪与冠",peacock(),-2.94,-6.68,math.pi/2,.556,.94,role="exhibit")
    placed(builder,"L3-BIRDS","PEACOCK-STAND","开屏鸟站枝和展签底",stand,-2.94,-6.68,math.pi/2,.38,role="pedestal")
    contact(builder,"PEACOCK","PEACOCK-STAND",t,(-.044,-.084,.022),"peacock-toes",.075)
    case(builder,"L3-BIRDS","UNGULATE-CASE","鸟兽展·鹿形标本展框",3.85,-4.81,3.049,1.39,2.68,math.pi,b=.41)
    placed(builder,"L3-BIRDS","DEER-TYPE","鹿形标本·趾蹄、短耳与分叉角",deer_shape(.82),3.89,-4.81,.33,.412,role="exhibit")

    for rid,suffix,pose_x,pose_y,angle,severe in (("L1-FOYER","MA",2.59,-6.87,-2.23,True),
                                                 ("L4-MEMORIAL","PU",-20.33,-2.06,math.pi,False)):
        ped=MeshBuffer()
        h=.993 if severe else 1.042
        ped.cushion(0,0,0.,.075,.679,.538,.039,"stone")
        if severe:
            ped.box(-.301,.301,-.247,.241,.058,h,"lining")
            ped.cushion(0,0,h-.054,h,.644,.482,.030,"stone_light")
        else:
            ped.box(-.301,.303,-.252,.243,.058,h-.161,"post")
            ped.cushion(0,0,h-.192,h-.155,.636,.491,.026,"lining")
            ped.cushion(0,0,h-.155,h,.391,.304,.017,"stone_light")
            folds=[]
            for row in range(18):
                t=row/17
                for j in range(42):
                    w=(j/41-.5)*.59
                    x=w*(1.-.905*t)
                    # Start above the tabletop and bend forward before dropping past its edge.
                    y=.234+.028*(1.-math.exp(-34.*t))+.0012*math.sin(w*41.+t*2.)*t
                    z=h-.149-.254*t*t-.0014*math.sin(w*15.+t*6.)*t
                    folds.append((x,y,z))
            ped.add(folds,[(k*42+j,k*42+j+1,(k+1)*42+j+1,(k+1)*42+j) for k in range(17) for j in range(41)],
                    "fabric",True)
            add_pu_plaque_relief(ped,h)
        source=("MW-05","MW-09","MW-14") if severe else ("MW-14","MW-20")
        placed(builder,rid,"PORTRAIT-PEDESTAL-"+suffix,"石座 "+("马文辉" if severe else "蒲蛰龙"),ped,pose_x,pose_y,angle,role="pedestal",
               source=source)
        model=donor_bust(severe)
        t=placed(builder,rid,"PORTRAIT-"+suffix,"马文辉银髯像" if severe else "蒲蛰龙院士纪念肖像",
                 model,pose_x,pose_y,angle,h-.002,role="exhibit",source=source)
        contact(builder,"PORTRAIT-"+suffix,"PORTRAIT-PEDESTAL-"+suffix,t,(0.,0.,.008),suffix+" bust support",.017)
    placed(builder,"L1-FOYER","MA-RECORD-TILT","入口马文辉堂记斜面碑和支座",slanted_sign(1.31,1.028),3.86,-5.89,-.71,role="equipment",
           source=("MW-05","MW-09","MW-14"))


def insect_board():
    m=MeshBuffer()
    m.box(-.626,.626,-.145,.090,.022,.301,"stone_dark")
    m.box(-.605,.611,-.112,.110,.289,2.205,"panelling")
    for side in (-1,1):
        for x in (-.288,.288):
            for z in (.851,1.684):
                y=side*.118
                m.box(x-.252,x+.252,y-.008,y+.008,z-.246,z+.244,"frame")
                m.box(x-.224,x+.225,y+side*.010-.007,y+side*.010+.008,z-.210,z+.208,"ivory")
                for j in range(3):
                    for k in range(2):
                        u=x+.15*(k-.5)
                        h=z+(j-1)*.101
                        q=butterfly(.040+j*.006,1.-k*.15)
                        m.merge(q,lambda a,b,c:(u+b,y+side*(c+.023),h+a))
                        m.box(u-.036,u+.035,y+side*.031-.001,y+side*.034+.001,h-.039,h-.024,"stone_light")
    return m


def jars(count=8,width=1.22):
    m=MeshBuffer()
    for i in range(count):
        x=(i/(count-1)-.5)*width
        r=.041+.008*(i%3)
        h=.158+.047*(i%4)
        pts=[(0,r*.49),(.012,r*.96),(.023,r),(.139+h*.24,r),(h,r*.92),
             (h+.010,r*.84),(h+.021,r*.88),(h+.023,r*.70)]
        m.lathe(x,0,pts,"glass_light",24)
        m.lathe(x,0,[(h+.021,r*.85),(h+.04,r*.85),(h+.046,r*.71)],"post",23)
        for sign in (-1,1):
            m.tube([(x-r*.59,sign*.035,.084),(x-.016,sign*.048,.094),(x+.015,sign*.044,.143)],.007,"stone",n=7)
        m.box(x-r*.44,x+r*.43,-r-.003,-r+.002,.066,.111,"ivory")
    return m


def corridor_and_cases(builder):
    placed(builder,"L1-FOYER","VISITOR-DESK","值守台和镶面前沿",table(1.43,.66,.859),7.56,.105,.16)
    placed(builder,"L1-FOYER","VISITOR-DESK-CHAIR","带靠背值守椅",chair(),7.57,.679,math.pi)
    placed(builder,"L1-FOYER","FOYER-INFORMATION","服务台旁显示设备",screen(),8.68,-1.875,-.61,role="equipment")
    placed(builder,"L1-SPECIES","LIFE-ANIMAL-RECESS","综合展嵌入式动物标本柜",cabinet(3.27,.61,2.38,.43,(1.17,1.83))[0],-8.98,-1.67)
    for i in range(5):
        x=-22.81+i*1.89
        placed(builder,"L1-INSECTS",f"INSECT-ISLAND-{i+1}","昆虫四格双面柜、蝶身和真实薄翼",insect_board(),
               x,-4.63,0 if i%2==0 else .09,source=("MW-05","MW-14"),role="exhibit")
    for j in range(4):
        placed(builder,"L1-INSECTS",f"PLANT-BOARD-{j+1}","植物和馆藏说明的边框与浅浮雕标本",specimen_wall(1.27,2.38,3),
               -22.81+j*2.17,-1.27,0.,role="equipment")
    for j in range(3):
        case(builder,"L1-WORKS",f"WORKS-CABINET-{j+1}","作品展示格、白抽屉式底座和层板",
             5.96+j*1.86,4.56,1.50,.53,2.08,b=.63,shelves=(.89,1.245,1.605,1.904))
        placed(builder,"L1-WORKS",f"WORKS-SEAT-{j+1}","作品展示配套低座",chair(),5.89+j*1.86,3.52,math.pi)
    placed(builder,"L1-FOSSILS","FOSSIL-CENTRE-ISLAND","展厅中部独立嵌龛立柱",cabinet(.98,.73,2.48,.56,(1.276,1.825))[0],
           4.63,10.97,.0)
    placed(builder,"L1-FOSSILS","FOSSIL-TOUCH","地球生命演化说明台",screen(),5.68,22.38,-1.57,role="equipment")

    z=LEVELS["L2"]
    line=[(.302,-9.734)]
    r=8.67
    for j in range(31):
        a=-1.432+1.327*j/30
        line.append(arc(a,r))
    x,y=line[-1]
    for i in range(1,11):
        t=i/10
        line.append((x+.032*t,y+(5.812-y)*t))
    path=[(*p,z) for p in line]
    builder.path("l2-life-science-gallery","L2",path,.187)
    builder.gallery_line_m=sum(math.dist(a,b) for a,b in zip(path,path[1:]))
    light=MeshBuffer()
    for i in range(9):
        theta=-1.417+1.239*i/8
        x,y=arc(theta,8.2)
        light.cushion(x,y,2.981,3.045,.148,.16,.030,"light")
    placed(builder,"L2-GALLERY","GALLERY-SHIELDED-LIGHTS","生命科学长廊吊顶灯具",light,0.,0.,role="equipment",walk=None)
    placed(builder,"L2-GALLERY","GALLERY-REST-BENCH","长廊转角等候椅",chair(),9.87,2.89,-.51)
    placed(builder,"L2-GALLERY","GALLERY-TEACHING-END","长廊资料提示台",screen(),7.36,.168,-.59,role="equipment")

    # Display modules with dry-mounted shapes, jar arrays and actual shelf bottoms.
    for row,(y,w) in enumerate(((16.19,2.32),(19.19,2.73),(21.98,2.35)),1):
        case(builder,"L3-AQUATICS",f"AQUATIC-JAR-CASE-{row}","水生收存型标本瓶柜",
             1.45,y,w,.69,2.59,math.pi/2,b=.49,shelves=(.746,1.111,1.439,1.779,2.15))
        m=MeshBuffer()
        for ht in (.747,1.119,1.447,1.788,2.163):
            m.merge(jars(10,min(1.65,w*.81)),lambda x,y,z:(x,y,z+ht))
        placed(builder,"L3-AQUATICS",f"AQUATIC-JAR-ROWS-{row}","剖分层板上的标本瓶、金属盖和标签",
               m,1.46,y,math.pi/2,role="exhibit",source=("MW-05","MW-14"))
    for i,y in enumerate((16.29,19.62,21.82)):
        case(builder,"L3-AQUATICS",f"AQUATIC-WALL-{i}","水生鱼类和龟甲凹柜",
             10.67,y,2.08,.87,2.585,-math.pi/2,b=.371,shelves=(1.16,1.78))
        m=MeshBuffer()
        for j,s in enumerate((.402,.361,.291)):
            spec=disc_fish()
            m.merge(spec,lambda x,y,z:(x*s,.116+y*s, .36+j*.61+z*s))
        placed(builder,"L3-AQUATICS",f"AQUATIC-FISH-{i}","有尾鳍和姿态的水生参照展示组",m,10.67,y,-math.pi/2,role="exhibit")
    case(builder,"L3-CABINETS","CHELONIAN-CASE","龟甲和爬行类样本柜",1.57,9.24,2.08,.70,2.50,math.pi/2,b=.351,shelves=(1.05,1.724))
    tray=MeshBuffer()
    src=turtle()
    for i in range(3):
        for j in range(3):
            s=.234+(i%2)*.048
            tray.merge(src,lambda a,b,c:(a*s-.66+.56*j,b*s,.462+i*.643+c*s))
    placed(builder,"L3-CABINETS","CHELONIAN-LIFTS","龟甲不同形态、支撑和分层",tray,1.55,9.24,math.pi/2,role="exhibit")
    placed(builder,"L3-CABINETS","CHELONIAN-SCREEN","水生展通道讲解屏",screen(),5.92,11.87,-1.57,role="equipment")
    placed(builder,"L3-ECOLOGY","ECOLOGY-LECTERN","脊椎生态展触摸讲解设备",screen(),-8.06,-3.11,-.31,role="equipment")
    case(builder,"L3-ECOLOGY","LAND-DIORAMA","脊椎动物陆地栖境柜",-13.33,-4.72,3.53,1.74,2.93,math.pi/2,b=.36)
    placed(builder,"L3-ECOLOGY","LAND-HABITAT","陆生栖景岩形与落脚支承",landscape_rock(1.67,1.1,.161),
           -13.29,-4.87,height=.37,role="pedestal")
    placed(builder,"L3-ECOLOGY","LAND-ANIMAL-REFERENCE","生态柜内类鹿形态及站姿",deer_shape(.75),-13.31,-4.51,1.12,.523,role="exhibit")
    for i,y in enumerate((-1.36,.733)):
        case(builder,"L3-BIRDS",f"BIRD-WALL-{i}","分隔鸟兽层板、固定通长窗与格边",
             -3.98,y,2.29,.76,2.62,math.pi/2,b=.45,shelves=(.821,1.29,1.69,2.14))
        birds=MeshBuffer()
        for j in range(4):
            for k in range(5):
                px=-.807+k*.363
                pz=.821+j*.431
                size=.063+.011*((j+k*3)%4)
                base=MeshBuffer()
                base.cushion(px,0,pz-.007,pz+.026,.15,.11,.02,"lining")
                base.tube([(px-.021,0,pz+.022),(px-.022,.008,pz+.088)],.013,"post",n=10)
                base.cushion(px-.012,0,pz+.079,pz+.079+size*1.8,size*2.42,size*1.3,.031,"stone")
                base.cushion(px+size*.67,0,pz+.17,pz+.23,size*.94,size*.74,.022,"stone")
                base.prism([(px+size*.67,-.025),(px+size*.67,.025),(px+size*1.81,0)],pz+.174,pz+.203,"ivory")
                birds.merge(base,lambda a,b,c:(a,b,c))
        placed(builder,"L3-BIRDS",f"SMALL-BIRD-ARRAY-{i}","物种不判的鸟类姿态参照组",birds,-3.98,y,math.pi/2,role="exhibit")


def background(builder):
    black={
        "L1-LOCKER","L1-WASH","L2-WORKSHOP","L2-STUDY","L2-ADMIN","L2-PREP","L2-WASH","L3-GALLERY-SUPPORT","L3-WASH",
        "L4-MEMORIAL","L4-INSECTS","L4-DRY-PREP","L4-WORK","L4-MEET","L4-WASH",
        "L5-ARCHIVE","L5-ADMIN","L5-SURVEY","L5-WORK","L5-EQUIPMENT","L5-WASH",
    }
    for room in builder.records["rooms"]:
        rid=room["id"]
        x0,y0,x1,y1=room["local_limits_xy_m"]
        center_x=(x0+x1)/2
        center_y=(y0+y1)/2
        dx=x1-x0
        dy=y1-y0
        lev=room["level"]
        if rid in black:
            suited=room["use"]
            if suited=="washroom":
                placed(builder,rid,rid+"-FIXTURES","成品卫生设备、墙挂与水龙头",porcelain(),x0+dx*.39,y1-.697)
                placed(builder,rid,rid+"-SERVICE","服务间收纳架",shelving(.57,.29,1.43,True),x1-.44,y0+.51,math.pi)
            elif suited in {"collection_store","museum_store","museum_preparation","service_room","collection_preparation"}:
                for i in range(3):
                    t=i/2 if dx>=3.15 else i/3
                    unit=archive_drawers(min(.892,dx*.23),1.85) if (i%2==0 or "INSECTS" in rid) else shelving(min(.9,dx*.23),.42,1.76,True)
                    near_north_door=rid=="L1-LOCKER"
                    placed(builder,rid,f"{rid}-ARCHIVE-{i+1}","可编辑抽屉、储架与标签",unit,
                           x0+dx*(.19+.52*t),y0+.385 if near_north_door else y1-.426,
                           math.pi if near_north_door else 0.)
                bench_x=x0+dx*(.79 if rid=="L1-LOCKER" else .65)
                bench_y=y0+dy*(.47 if rid=="L1-LOCKER" else .352)
                placed(builder,rid,rid+"-WORKBENCH","整理装卸工作台",table(min(1.43,dx*.54),min(.63,dy*.28)),
                       bench_x,bench_y)
                placed(builder,rid,rid+"-WORKTOOLS","通用工具和资料盒",lab_objects(),bench_x,bench_y,height=.748,role="equipment")
            elif suited=="commemoration":
                for x in (x0+1.20,x1-1.142):
                    k=int(x*16)
                    case(builder,rid,f"PU-BUTTERFLIES-{k}","纪念室两侧标本木柜",x,y1-.614,1.54,.662,1.48,b=.341,shelves=(.692,1.04,1.31))
                    placed(builder,rid,f"PU-CURTAINS-{k}","纪念室双窗帘和轨道",pleated_curtain(1.88,2.48),x,y1-.176,0.,role="equipment")
                frame=MeshBuffer()
                for l,r,b,t in ((-.267,-.226,1.93,2.646),(.227,.267,1.93,2.646),
                                (-.225,.227,1.927,1.971),(-.225,.227,2.604,2.653)):
                    frame.box(l,r,-.044,.029,b,t,"panelling")
                frame.box(-.226,.227,-.020,.044,1.971,2.605,"ivory")
                placed(builder,rid,"PU-PHOTO-FRAME","视频所见悬挂肖像的位置与可编辑平板",
                       frame,-20.33,y1-.132,role="equipment",source=("MW-14","MW-20"))
                case(builder,rid,"PU-CENTRAL-CASE","纪念室中央旧器物玻璃桌展",center_x,y0+dy*.32,1.895,1.024,1.047,b=.751,shelves=(.915,))
                placed(builder,rid,"PU-HISTORIC-DESK-TOOLS","纪念室旧观察器具、资料和夹册",lab_objects(),center_x,y0+dy*.32,height=.76,role="exhibit")
            else:
                desk=table(min(1.48,dx*.55),min(.749,dy*.266))
                for j,x in enumerate((x0+dx*.327,x0+dx*.718)):
                    y=y0+dy*.386
                    placed(builder,rid,f"{rid}-WORK-{j}","用房独立桌台及支脚",desk,x,y)
                    placed(builder,rid,f"{rid}-SEAT-{j}","场内有靠背工作椅",chair(),x,y+.652,0.)
                    placed(builder,rid,f"{rid}-EQUIPMENT-{j}","观察仪盒、资料与档案薄件",lab_objects(),x,y,height=.748,role="equipment")
                placed(builder,rid,rid+"-STACKS","有实体层板的教学与办公资料柜",shelving(min(dx*.35,1.24),.48,1.78,True),
                       x0+dx*.225,y1-.426)
        if rid!="L2-GALLERY":
            lights=MeshBuffer()
            for j in range(1 if dx<4.5 else 2):
                x=(j-.5)*min(2.,dx*.36) if dx>=4.5 else 0.
                lights.box(x-.106,x+.106,-.607,.606,2.899,2.975,"frame")
                lights.cushion(x,0,2.883,2.932,.191,1.117,.023,"light")
            placed(builder,rid,"LIGHTS-"+rid,"组团明装灯具及边框",lights,center_x,center_y,
                   role="equipment",state="inferred" if room["state"]=="inferred" else "photo_estimated",walk=None)
    rid="L5-SURVEY"
    for j,x in enumerate((2.39,5.43,8.71)):
        placed(builder,rid,f"SURVEY-COUNTER-{j}","形态记录用工作台、接缝与定位脚",table(2.07,.82,.836),x,21.73)
        placed(builder,rid,f"SURVEY-MEASURING-JIG-{j}","摄影测量台架、带灯臂、标尺和固定镜筒",photo_station(),
               x+.052,21.76,height=.835,role="equipment")
        placed(builder,rid,f"SURVEY-DRAWERS-{j}","旁侧资料收纳和可抽取样品盒",archive_drawers(.61,.89),
               x-1.1,22.23)
    placed(builder,rid,"SURVEY-WALL-BOARD","标本形态记录台的工作板与薄件",specimen_wall(2.89,2.44,4),7.0,22.77,
           role="equipment")


def furnish(builder):
    builder.asset_contacts=[]
    builder.emit_case_glass=[]
    headliners(builder)
    corridor_and_cases(builder)
    background(builder)
