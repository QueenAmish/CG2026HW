"""338 北厅。校网四次同址报道和南院三窗、两扇端门共同约束的纵向会议室。"""
from math import sin,cos,pi
from fabric import seq,BASE
from courtyard338 import H,J,I,Y
from roofs338 import level,Ry
from fittings import folio
from tubework import sweep,spindle,fitting as sleeve

YS=J+.364
YN=Y-.364
C=(YS+YN)/2
SRC='HALL21 HALL22 CONF DESIGN'
HALL='L1.meeting'
def fitting(d,name,xy=(0,0),angle=0,kind='furniture',source=SRC):
    return d.piece(HALL+'.'+name,kind,'in',source,HALL,'L1',
                   at=xy,ang=angle,why='photo_estimated')

def structure(d):
    # White plaster ends run right up to the dark roof lining. The corners meet the
    # chamber's plaster returns and the standing masonry nib at the south party wall.
    for s in (-1,1):
        p=d.piece('L1.wall.assembly'+str(s),'partition','in',SRC,level='L1')
        xx=sorted([s*6.48,s*6.649])
        yy=sorted(set(seq(YS,C,14)+seq(C,YN,14)+[Ry]))
        for i,(a,b) in enumerate(zip(yy,yy[1:])):
            p.slab(*xx,a,b,H,lambda x,y:level(x,y)-.141,'wall')
        p.finish()
        p=d.piece('L1.wall.return'+str(s),'partition','in',SRC,level='L1')
        p.block(*sorted([s*6.369,s*6.649]),J,YS,H,28.132,'wall')
        p.slab(*sorted([s*6.369,s*6.649]),J,YS,28.132,lambda x,y:level(x,y)-.141,'wall')
        p.finish()
    # Five horizontal seats follow the curvature of the roof section. Clip the
    # ends of the sloping chords square at the ridge and at both intermediate bearings.
    outer=[YS+.076,YN-.076]
    axes=sorted([*outer,Ry]+[.47*y+.53*Ry for y in outer])
    lands=[(u,level(0,y)-.386) for y in axes for u in (y-.065,y+.065)]
    # The inner ledge transfers the white tie beam reaction to the masonry wall.
    # Its compact cast corbel has two steps below, each extending into the seat above.
    for j,x in enumerate(d.b['meeting']['tie_beams_x']):
        p=d.piece(f'gallery.corbel.{j}','bearing','in','HALL21 CONF DESIGN',level='L1')
        bearing=[]
        for sign,y in ((1,YS),(-1,YN)):
            for reach,bot,top,w in [(.079,27.702,27.767,.255),(.122,27.767,27.832,.293),
                                     (.178,27.832,27.901,.335)]:
                p.block(x-w/2,x+w/2,*sorted((y,y+sign*reach)),bot,top,'pale')
            bearing.append([x,y+sign*.088,27.901])
        p.finish()
        p=d.piece(f'gallery.truss.{j}','truss','in','HALL21 CONF DESIGN',level='L1',why='photo_estimated')
        p.block(x-.094,x+.094,YS,YN,27.901,28.134,'ceiling')
        for (a,h0),(b,h1) in zip(lands,lands[1:]):
            def top(x,y):return h0+(h1-h0)*(y-a)/(b-a)
            p.slab(x-.076,x+.076,a,b,lambda x,y:top(x,y)-.161,top,'ceiling')
        for y0,y1 in [(YS,C),(YN,C)]:
            ya=y0+.076*(1 if y0<C else -1)
            p.block(x-.084,x+.084,ya-.065,ya+.065,28.134,level(0,ya)-.547,'ceiling')
            # Diagonal braces form two triangular bays on each side of the centre post.
            y2=.47*ya+.53*Ry
            h2=level(0,y2)-.49
            # The braces have full-width bearing tongues let 35 mm into the tie
            # and 55 mm into the upper chord. The ends are trimmed horizontally.
            for root in (ya+.28*(Ry-ya),Ry):
                def point(z):return root+(z-28.134)*(y2-root)/(h2-28.134)
                lower=28.099;upper=h2
                a=point(lower);b=point(upper)
                p.extrude([(a-.081,lower),(a+.081,lower),(b+.074,upper),(b-.074,upper)],
                          x-.054,x+.054,'ceiling','yz')
            p.rod((x-.101,ya,28.018),(x+.101,ya,28.018),.021,'steel',12)
        p.center(x,Ry,28.134,.142,.13,level(x,Ry)-.547-28.134,'ceiling')
        o=p.finish(0);o['seats_xyz']=[v for p0 in bearing for v in d.world(*p0)]
    # Regular dark roof timbers, cut at the actual roof skin so neither half is floating.
    rafter_axis=sorted(set(seq(YS,Ry,12)+seq(Ry,YN,12)+[u for u,_ in lands]+axes))
    p=d.piece('gallery.purlins','purlin','in',SRC,level='L1',why='photo_estimated')
    for y in axes:
        edges=[u for u in rafter_axis if abs(u-y)<.065001]
        for a,b in zip(edges,edges[1:]):
            p.slab(-6.48,6.48,a,b,level(0,y)-.386,lambda x,y:level(x,y)-.222,'wood')
    p.finish()
    p=d.piece('gallery.rafters','rafter','in','HALL21 CONF DESIGN',level='L1',why='photo_estimated')
    for x in seq(-6.388,6.388,57):
        for y0,y1 in zip(rafter_axis,rafter_axis[1:]):
            p.slab(x-.027,x+.027,y0,y1,lambda x,y:level(x,y)-.222,
                   lambda x,y:level(x,y)-.136,'blackwood')
    p.finish()
    # Mortar coloured faces on the joints of burnt-clay floor tiles. The cut-down
    # structural layer below this room stops 18 mm short of the shared finished datum.
    p=d.piece('gallery.floor','floor','out','HALL21 DESIGN',level='L1',walk='both',why='photo_estimated')
    p.block(-6.48,6.48,YS,YN,H-.018,H-.011,'mortar')
    xx=seq(-6.48,6.48,43);yy=seq(YS,YN,17)
    for i,(x0,x1) in enumerate(zip(xx,xx[1:])):
        for j,(y0,y1) in enumerate(zip(yy,yy[1:])):
            p.block(x0+.0008,x1-.0008,y0+.0008,y1-.0008,H-.011,H,
                    'quarry' if (i*5+j)%11 else 'quarry2')
    p.finish(0)

def seat(d,name,x,y,angle,arm=True):
    p=fitting(d,name,(x,y),angle)
    # Polished wooden frames, dark stitched cushions, rounded arms on table chairs.
    for u in (-.192,.192):
        p.beam((u,-.204,H+.013),(u,-.153,H+.414),.036,.036,'wood')
        p.beam((u,.182,H+.013),(u,.152,H+.414),.036,.036,'wood')
        for v in (-.204,.182):p.center(u,v,H,.041,.046,.018,'blackwood')
        p.beam((u,-.147,H+.374),(u,-.222,H+.891),.033,.033,'wood')
        p.rod((u,-.19,H+.176),(u,.167,H+.176),.014,'wood')
        if arm:
            p.beam((u,.119,H+.422),(u*1.22,.147,H+.633),.027,.026,'wood')
            p.beam((u,-.184,H+.633),(u*1.22,-.184,H+.633),.042,.033,'wood')
            p.chamfer(u*1.22-.023,u*1.22+.023,-.215,.194,H+.623,H+.661,.013,'wood')
    p.chamfer(-.219,.219,-.181,.182,H+.377,H+.419,.026,'wood')
    p.chamfer(-.221,.221,-.195,.214,H+.419,H+.478,.042,'leather')
    p.chamfer(-.211,.211,-.184,.202,H+.478,H+.489,.042,'leather')
    p.beam((0,-.178,H+.508),(0,-.233,H+.895),.43,.053,'leather')
    p.rod((-.212,-.235,H+.892),(.212,-.235,H+.892),.018,'wood',12)
    p.rod((-.194,-.171,H+.659),(.194,-.171,H+.659),.0038,'fabric',8)
    p.finish()

def microphone(p,xx,s,z,j):
    """Observed long-stem table microphone. Seat, flex section, taper, LED and grille
    form one continuous, closed surface. The ferrule is keyed 11 mm into the base."""
    yy=s*.477
    key=f'mic.{s}.{j}'
    stock=len(p.v)
    p.chamfer(xx-.069,xx+.069,yy-.086,yy+.086,z,z+.043,.031,'ink')
    # A shallow talk key and recessed tally on the sloped side of the desk microphone.
    p.chamfer(xx-.031,xx+.031,yy+s*.055-.012,yy+s*.055+.012,z+.041,z+.045,.006,'blackwood')
    p.center(xx,yy+s*.055,z+.0447,.026,.0023,.0014,'red')
    def profile(L):
        # Pitch and radii are visual measurements in metres. The smooth centreline
        # keeps its tangent through the two circular bends.
        q=[(0,.013,'ink'),(.009,.013,'ink'),(.0103,.019,'bronze'),(.0111,.021,'iron'),
           (.012,.022,'iron'),(.0149,.022,'iron'),(.0157,.021,'blackwood'),(.0165,.017,'blackwood'),
           (.0173,.016,'bronze'),(.019,.016,'bronze'),(.020,.015,'iron'),(.022,.012,'iron'),
           (.027,.0118,'ink'),(.028,.0103,'ink'),(.031,.0092,'blackwood'),(.035,.0087,'blackwood'),
           (.043,.0072,'blackwood'),(.048,.0063,'blackwood')]
        for a in seq(.050,.151,31):
            q.extend([(a,.00614,'blackwood'),(a+.00071,.00651,'blackwood'),(a+.00162,.00657,'blackwood'),
                      (a+.00272,.00618,'blackwood')])
        q.extend([(.155,.00622,'ink'),(.158,.00634,'ink'),(.159,.0066,'ink'),
             (L-.106,.0066,'ink'),(L-.101,.0068,'ink'),(L-.094,.0072,'blackwood'),
             (L-.089,.0081,'blackwood'),(L-.084,.0097,'blackwood'),(L-.081,.0105,'blackwood'),
             (L-.079,.0107,'iron'),(L-.077,.0111,'iron'),(L-.075,.0113,'red'),
             (L-.072,.0113,'red'),(L-.071,.0113,'blackwood'),(L-.069,.0118,'blackwood'),
             (L-.067,.0122,'blackwood'),(L-.065,.0126,'ink'),(L-.064,.0137,'foam'),
             (L-.061,.0149,'foam'),(L-.057,.0157,'foam'),(L-.051,.0161,'foam'),
             (L-.016,.0161,'foam'),(L-.012,.01577,'foam'),(L-.008,.01466,'foam'),
             (L-.005,.0129,'foam'),(L-.0023,.0097,'foam'),(L-.0007,.0061,'foam'),
             (L-.00018,.0033,'foam'),(L,.0015,'foam')])
        return q
    info=sweep(p,key,[(xx,yy,z+.032),(xx,yy,z+.141),(xx,s*.605,z+.268),
        (xx,s*.715,z+.334)],.0066,'ink',bend=(.099,.118),n=24,profile=profile,first_axis=(1,0,0))
    info['base']=stock

def desk(d):
    p=fitting(d,'table',(0,C))
    # Enclosed cable race, supporting cheek boards and chamfered desktop.
    for x in (-3.863,-1.91,0,1.91,3.863):
        p.chamfer(x-.081,x+.081,-.526,.526,H,H+.058,.022,'wood')
        p.center(x,0,H+.058,.093,1.006,.624,'walnut')
        p.center(x,0,H+.682,.142,1.132,.039,'wood')
    for y in [-.295,.295]:
        p.center(0,y,H+.383,7.738,.059,.318,'wood')
    p.chamfer(-4.33,4.33,-.88,.88,H+.701,H+.741,.108,'wood')
    p.chamfer(-4.33,4.33,-.88,.88,H+.741,H+.768,.108,'walnut')
    p.block(-4.26,4.26,-.28,.28,H+.768,H+.770,'inlay')
    for x in (-3.38,-1.69,0,1.69,3.38):
        p.center(x,0,H+.770,.178,.314,.002,'steel')
        p.center(x,0,H+.772,.137,.278,.002,'iron')
        p.center(x,0,H+.774,.123,.227,.002,'cream')
    for x in (-2.165,0,2.165):
        for y in (-.576,.576):p.center(x,y,H+.768,.002,.59,.001,'dark')
    p.finish()
    p=fitting(d,'microphones',(0,C),kind='equipment')
    z=H+.768
    for s in [-1,1]:
        # Stagger the paper folders and the microphone bases. No identifying information.
        for j,x in enumerate(seq(-3.78,3.78,10)):
            if j%3!=2:
                p.center(x,s*.636,z,.213,.297,.005,'paper')
                p.center(x-.117,s*.607,z,.007,.144,.008,'blackwood')
                for k in range(5):p.center(x,s*(.546+k*.018),z+.005,.164,.002,.0007,'flint')
            if j%2==0:
                microphone(p,x+.222,s,z,j)
            for v in [-.043,.043]:
                p.beam((x,s*.359+v,z+.002),(x,s*.359,z+.084),.148,.004,'board')
    p.finish()
    for j,x in enumerate(seq(-3.78,3.78,10)):
        for s in [-1,1]:
            seat(d,f'seat.{s}.{j:02}',x,C+s*1.036,0 if s<0 else pi)
    for s in [-1,1]:
        for j,y in enumerate([C-.36,C+.36]):
            seat(d,f'end.{s}.{j}',4.498*s,y,pi/2 if s>0 else -pi/2)
        for j,x in enumerate([-4.109,-3.455,-2.8,-2.145,-1.49,-.835,.835,1.49,2.145,2.8,3.455,4.109]):
            seat(d,f'wallseat.{s}.{j:02}',x,C+s*2.157,0 if s<0 else pi,False)
    d.rooms[HALL].update(seating=dict(table=26,spare=24,state='inferred',
        basis='校方照片的双列及端座、墙旁座。按通道净空定量，未将参会人数当作定员。'))

def walls(d):
    p=fitting(d,'screen',(0,C),kind='equipment')
    # West end projection wall, bracketed PA speakers and emergency backup heads.
    p.center(-6.452,0,H+2.866,.056,5.15,.076,'blackwood')
    p.center(-6.37,0,H+2.946,.22,3.599,.094,'cream')
    p.center(-6.354,0,H+1.042,.022,3.352,1.904,'ink')
    p.center(-6.34,0,H+1.071,.006,3.284,1.79,'board')
    p.rod((-6.354,-1.754,H+1.042),(-6.354,1.754,H+1.042),.018,'steel',12)
    for s in [-1,1]:
        yy=2.104*s
        p.center(-6.423,yy,H+2.483,.114,.172,.209,'iron')
        p.chamfer(-6.405,-6.136,yy-.159,yy+.159,H+2.329,H+2.833,.036,'ink')
        for z,r in [(2.494,.108),(2.717,.059)]:
            p.rod((-6.139,yy,H+z),(-6.12,yy,H+z),r,'iron',20)
            p.rod((-6.12,yy,H+z),(-6.115,yy,H+z),r*.73,'blackwood',20)
        p.center(-6.434,yy,H+2.969,.092,.288,.121,'cream')
        for dy in (-.091,.091):
            p.rod((-6.41,yy+dy,H+3.06),(-6.383,yy+dy,H+3.14),.014,'steel')
            p.rod((-6.414,yy+dy,H+3.14),(-6.316,yy+dy,H+3.14),.049,'steel',12)
            p.rod((-6.316,yy+dy,H+3.14),(-6.309,yy+dy,H+3.14),.038,'light',12)
    p.finish()
    p=fitting(d,'cooling',(-6.112,6.482),kind='equipment')
    p.rod((0,0,H),(0,0,H+.076),.202,'bronze',24)
    p.rod((0,0,H+.076),(0,0,H+1.784),.192,'brass',24,.18)
    p.rod((0,0,H+1.784),(0,0,H+1.811),.183,'bronze',24)
    p.center(.178,0,H+.367,.035,.177,1.08,'ink')
    for i in range(22):p.center(.197,0,H+.401+i*.046,.01,.159,.006,'iron')
    p.finish()
    # Window rails and individually folded hanging curtains. Paired rear windows
    # are inferred from the right-hand wall visible in the July group photograph.
    for s,stations,width in [(1,[-4.387,-1.519,1.519,4.387],2.716),
                             (-1,[-2.984,0,2.984],1.61)]:
        wall=YN if s>0 else YS
        for j,x in enumerate(stations):
            p=fitting(d,f'curtain.{s}.{j}',(x,wall),kind='equipment')
            y=-s*.118
            p.rod((-width/2,y,H+2.942),(width/2,y,H+2.942),.016,'bronze',9)
            for u in [-width/2+.081,width/2-.081]:
                p.rod((u,0,H+2.942),(u,y,H+2.942),.011,'bronze')
            for sign in (-1,1):
                u=sign*(width/2-.151)
                for t in seq(-.102,.102,5):
                    p.rod((u+t,y,H+2.943),(u+t,y,H+2.89),.008,'bronze')
                for a,b in zip(seq(-.125,.125,32),seq(-.125,.125,32)[1:]):
                    def edge(k):return y+.029*sin(48*pi*k)
                    p.extrude([(u+a,edge(a)),(u+b,edge(b)),(u+b,edge(b)+.008),(u+a,edge(a)+.008)],
                              H+.121,H+2.898,'curtain')
            p.finish()
        p=fitting(d,f'wall_light.{s}',(0,wall),kind='equipment')
        for u in (-4.415,-1.472,1.472,4.415):
            p.center(u,-s*.023,H+3.014,1.17,.046,.054,'steel')
            p.rod((u-.557,-s*.059,H+3.041),(u+.557,-s*.059,H+3.041),.018,'light',12)
        p.finish()

def hung(d):
    p=fitting(d,'projector',(-3.41,C),kind='equipment')
    z=27.901
    p.center(0,0,z-.034,.156,.184,.034,'steel')
    spindle(p,'suspension',(0,0,z-.017),(0,0,z-.403),[
        (0,.027,'iron'),(.014,.027,'iron'),(.019,.047,'steel'),(.032,.047,'steel'),
        (.039,.034,'iron'),(.044,.026,'steel'),(.324,.026,'steel'),(.33,.039,'iron'),
        (.353,.039,'steel'),(.362,.051,'iron'),(.371,.051,'iron'),(.382,.041,'iron'),(.386,.041,'iron')],24)
    p.center(0,0,z-.409,.192,.221,.021,'iron')
    p.chamfer(-.179,.179,-.217,.217,z-.532,z-.405,.024,'ceramic')
    p.rod((-.174,.067,z-.47),(-.216,.067,z-.47),.044,'blackwood',20)
    p.rod((-.216,.067,z-.47),(-.221,.067,z-.47),.036,'glazing',20)
    for j in range(10):p.center(.18,-.172+.019*j,z-.51,.006,.01,.07,'iron')
    sweep(p,'cable',[(.159,.093,z-.436),(.159,.093,z-.379),(.094,.026,z-.327),
          (.054,.014,z-.327),(.014,0,z-.315)],.006,'iron',bend=.023,n=12)
    p.finish()
    for j,x in enumerate([-5.02,-1.71,1.71,5.02]):
        p=fitting(d,'pendant.'+str(j),(x,Ry),kind='equipment')
        z=level(x,Ry)-.386
        p.rod((0,0,z),(0,0,z-.063),.073,'bronze',12)
        sweep(p,'pendant.stem',[(0,0,z-.047),(0,0,28.485)],.014,'bronze',n=16)
        sleeve(p,'pendant.socket',(0,0,z-.074),(0,0,1),.027,.019,.031,'gold')
        p.rod((0,0,28.468),(0,0,28.521),.043,'bronze',10)
        for k in range(5):
            u,v=(.211*cos(k*pi/2),.211*sin(k*pi/2)) if k<4 else (0.,0.)
            h=28.319 if k<4 else 28.182
            tube=[(u*.108,v*.108,28.492),(u,v,28.492),(u,v,h-.018)] if k<4 else [(0,0,28.474),(0,0,h-.018)]
            sweep(p,f'lamp.branch.{k}',tube,.010,'bronze',bend=.041,n=16)
            sleeve(p,f'lamp.sock.{k}',(u,v,h+.013),(0,0,1),.021,.013,.023,'gold')
            p.rod((u,v,h-.172),(u,v,h),.066,'light',8,.073)
            for z0 in (h-.178,h-.006):p.rod((u,v,z0),(u,v,z0+.009),.074,'gold',8)
            for k2 in range(4):
                x1=u+.069*cos(k2*pi/2);y1=v+.069*sin(k2*pi/2)
                p.rod((x1,y1,h-.174),(x1,y1,h),.003,'gold',6)
        p.finish()

def assemble(d):
    BASE.update({'foam':(.302,'201e1d',.926,0),'walnut':(.563,'79553b',.43,0),'inlay':(.487,'524033',.38,0),
      'leather':(.352,'2a2422',.515,0),'quarry':(.682,'a4643d',.68,0),
      'quarry2':(.668,'9e613b',.69,0),'curtain':(.791,'d9c6a6',.88,0)})
    d.room('L1','meeting','统战会议室','meeting',d.b['meeting']['clear_box_xy'],[-5.385,J])
    d.rooms[HALL]['doors']=[[-5.385,J],[5.385,J]]
    d.rooms[HALL]['sources']=SRC.split()
    structure(d);desk(d);walls(d);hung(d)
    for s in (-1,1):
        # A visible aisle both behind the active row and around the end chairs.
        d.path('meeting.entry.'+str(s),'L1',[(5.385*s,J+.881,H),(5.385*s,C-1.61,H),
            (5.385*s,C,H),(5.385*s,C+1.61,H),(0,C+1.61,H)],.26)
    d.path('meeting.side','L1',[(-5.385,C-1.61,H),(0,C-1.61,H),(5.385,C-1.61,H)],.26)
