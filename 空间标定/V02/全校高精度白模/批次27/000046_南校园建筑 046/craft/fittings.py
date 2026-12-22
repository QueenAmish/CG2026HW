"""Reusable single objects, built to metre scale. Placement and use are explicit in each room file."""
from math import sin,cos,pi
from fabric import seq
from joinery import rotate_xy
from tubework import sweep,fitting

def level(d,r):return d.z[r.split('.')[0]]
def chair_mesh(p,z,swivel=True,upholstery='linen'):
    # U axis across the back, sitter looking along local +V.
    p.chamfer(-.241,.241,-.236,.239,z+.42,z+.49,.047,upholstery)
    p.chamfer(-.215,.215,-.197,.207,z+.386,z+.42,.032,'iron')
    if swivel:
        p.rod((0,0,z+.092),(0,0,z+.39),.043,'steel')
        p.rod((0,0,z+.091),(0,0,z+.24),.062,'iron')
        for i in range(5):
            a=i*2*pi/5;x=.27*cos(a);y=.27*sin(a)
            p.beam((0,0,z+.136),(x,y,z+.076),.037,.036,'iron')
            p.rod((x,y,z+.042),(x,y,z+.084),.015,'steel')
            p.rod((x-.031,y,z+.039),(x+.031,y,z+.039),.039,'dark',10)
        for u in (-1,1):
            p.rod((u*.218,0,z+.414),(u*.25,0,z+.648),.014,'iron')
            p.chamfer(u*.25-.035,u*.25+.035,-.131,.139,z+.635,z+.672,.015,'dark')
    else:
        for u in (-.18,.18):
            for v in (-.174,.174):
                p.center(u*1.15,v*1.14,z,.043,.044,.021,'wood')
                p.rod((u*1.15,v*1.14,z+.014),(u,v,z+.412),.019,'wood')
            p.rod((u*1.093,-.192,z+.167),(u*1.093,.192,z+.167),.012,'wood')
    for u in (-.173,.173):
        p.beam((u,-.185,z+.394),(u,-.278,z+.84),.031,.029,'iron')
    p.beam((0,-.229,z+.559),(0,-.289,z+.925),.441,.058,upholstery)
    p.rod((-.193,-.288,z+.935),(.193,-.288,z+.935),.017,'wood')
    for side in [-1,1]:
        p.beam((.213*side,-.229,z+.551),(.213*side,-.29,z+.927),.023,.072,'wood')
        p.rod((side*.209,-.198,z+.448),(side*.209,.197,z+.448),.012,'wood',8)
        if not swivel:
            for t in (-.154,.124):p.rod((.217*side,t,z+.388),(.253*side,t,z+.685),.014,'iron')
            p.chamfer(.254*side-.028,.254*side+.028,-.203,.186,z+.676,z+.709,.014,'oak')
    for hh in [.607,.859]:
        yy=-.229-.164*(hh-.559)-.031
        p.rod((-.198,yy,z+hh),(.198,yy,z+hh),.007,'wood',8)

def chair(d,r,key,x,y,a=0,swivel=True):
    p=d.fixture(r,key,(x,y),a);chair_mesh(p,level(d,r),swivel,'linen' if swivel else 'fabric');p.finish()

def table_mesh(p,z,w,h,top='maple',frame='iron',thick=.046):
    p.chamfer(-w/2,w/2,-h/2,h/2,z+.758-thick,z+.758,.017,top)
    for xx in (-w/2+.093,w/2-.093):
        for yy in (-h/2+.087,h/2-.087):
            p.center(xx,yy,z+.022,.049,.049,.736-thick,frame)
            p.center(xx,yy,z,.061,.061,.022,'dark')
        p.center(xx,0,z+.631,.054,h-.11,.081,frame)
    p.center(0,h/2-.133,z+.629,w-.176,.043,.083,frame)

def folio(p,x,y,z,tag='book1',w=.214,h=.287,thickness=.036):
    p.center(x,y,z,w,h,.0026,tag)
    p.center(x+.002,y,z+.0026,w-.006,h-.006,thickness-.0052,'paper')
    p.center(x,y,z+thickness-.0026,w,h,.0026,tag)
    p.center(x-w/2+.002,y,z,.004,h,thickness,tag)
    p.center(x-.008,y+h*.273,z+thickness,.68*w,.067*h,.0008,'paper')

def screen(p,x,y,z,width=.612):
    p.chamfer(x-.13,x+.13,y-.105,y+.081,z,z+.018,.014,'iron')
    p.center(x,y,z+.018,.053,.043,.301,'steel')
    p.chamfer(x-width/2,x+width/2,y-.053,y-.012,z+.117,z+.49,.009,'iron')
    p.center(x,y-.055,z+.132,width-.032,.006,.342,'screen')
    p.center(x+width*.4,y-.058,z+.12,.013,.005,.004,'light')

def keypad(p,x,y,z):
    p.chamfer(x-.206,x+.206,y-.076,y+.076,z,z+.017,.011,'iron')
    for ix in range(15):
        for j in range(5):
            if j==0 and 3<=ix<9:continue
            p.center(x-.19+.027*ix,y-.057+.028*j,z+.017,.022,.02,.0042,'zinc')
    p.center(x-.041,y-.057,z+.017,.157,.019,.004,'zinc')
    p.chamfer(x+.27,x+.334,y-.054,y+.049,z,z+.029,.024,'iron')
    p.center(x+.302,y+.019,z+.029,.008,.021,.006,'zinc')

def task_light(p,x,y,z):
    p.rod((x,y,z),(x,y,z+.029),.074,'iron',12)
    sweep(p,'reading.lamp',[(x,y,z+.015),(x-.075,y,z+.328),(x+.17,y-.098,z+.504),
               (x+.17,y-.098,z+.427)],.011,'steel',n=18,bend=[.049,.024])
    p.rod((x+.17,y-.098,z+.461),(x+.17,y-.098,z+.371),.042,'book2',12,.097)
    p.rod((x+.17,y-.098,z+.373),(x+.17,y-.098,z+.361),.076,'light')

def desk(d,r,key,x,y,a=0,kind='edit',w=1.64):
    p=d.fixture(r,key,(x,y),a);z=level(d,r);table_mesh(p,z,w,.801)
    surf=z+.758
    if kind=='art':
        screen(p,-.243,.22,surf,.584);screen(p,.366,.22,surf,.561);keypad(p,-.14,-.159,surf)
        for i,m in enumerate(['book1','book2','book3','book4']):
            p.center(.43+i*.055,-.147,surf,.053,.181,.009,m)
    elif kind=='read':
        folio(p,-.46,.149,surf,'book2')
        task_light(p,.483,.239,surf)
        p.center(-.04,-.134,surf,.47,.288,.009,'paper')
        p.center(-.041,-.134,surf+.009,.0018,.281,.001,'flint')
        for i in range(5):p.center(.062,-.174+i*.029,surf+.009,.15,.005,.001,'flint')
    else:
        screen(p,0,.198,surf);keypad(p,-.061,-.18,surf)
        folio(p,-.482,-.12,surf,'book1')
        folio(p,-.475,-.125,surf+.036,'book3',thickness=.025)
        p.rod((.51,.152,surf),(.51,.152,surf+.106),.043,'ceramic',11)
        for t in [-.019,0,.019]:
            p.rod((.51+t,.152,surf+.1),(.51+1.5*t,.139,surf+.184+t),.004,'book2',6)
    # Mobile pedestal below the right-hand edge.
    u=w/2-.286
    for dx in (-.134,.134):
        for yy in (-.16,.16):p.rod((u+dx,yy,z),(u+dx,yy,z+.056),.023,'iron',9)
    p.center(u,0,z+.056,.349,.484,.572,'oak')
    for j in range(3):
        p.center(u,-.25,z+.062+j*.188,.335,.019,.179,'maple')
        p.center(u,-.268,z+.188+j*.188,.139,.019,.014,'steel')
    p.finish()
    chair(d,r,key+'.seat',*rotate_xy((x,y),a,-.096,-.763),a,kind!='read')

def shelf(d,r,key,x,y,a=0,style='books',w=1.47,h=1.923):
    p=d.fixture(r,key,(x,y),a)
    z=level(d,r)
    dim=.378 if style=='books' else .496
    n=5 if h>1.78 else 4 if h>1.36 else 3
    for xx in [-w/2+.018,w/2-.018]:p.center(xx,0,z,.036,dim,h,'oak' if style=='books' else 'zinc')
    p.center(0,dim*.5-.017,z+.036,w-.072,.034,h-.036,'kraft' if style=='books' else 'zinc')
    p.center(0,0,z,w-.072,dim-.033,.071,'wood')
    boards=seq(z+.071,z+h-.028,n)
    for v in boards:p.center(0,-.017,v,w-.072,dim-.034,.028,'maple' if style=='books' else 'steel')
    for i,base in enumerate(boards[:-1]):
        b=base+.028;top=boards[i+1];x1=-w/2+.043;x2=w/2-.043
        if style=='books':
            j=0
            while x1<x2-.038:
                width=min(d.rng.uniform(.026,.057),x2-x1)
                color='book'+str(d.rng.randint(1,4))
                height=min(top-b-.016,d.rng.uniform(.203,.306))
                front=d.rng.uniform(-dim*.48,-dim*.38)
                p.block(x1,x1+width-.001,front,.111,b,b+height-.006,color)
                p.block(x1+.003,x1+width-.004,front+.009,.105,b+height-.006,b+height,'paper')
                if j%4!=1:p.block(x1+.004,x1+width-.005,front-.002,front,b+.026,b+.041,'paper')
                x1+=width;j+=1
        else:
            count=max(2,int((x2-x1)/.352))
            for k,(u,v) in enumerate(zip(seq(x1,x2,count),seq(x1,x2,count)[1:])):
                if style=='stock' and (i+k)%5==0:continue
                paper='kraft' if (i+k)%3 else 'flint'
                ht=min(top-b-.018,.261)
                p.block(u+.013,v-.013,-.215,.186,b,b+ht-.025,paper)
                p.block(u+.009,v-.009,-.219,.19,b+ht-.025,b+ht,'board' if style=='stock' else 'kraft')
                p.center((u+v)/2,-.218,b+.118,.133,.009,.064,'paper')
                p.center((u+v)/2,-.226,b+.141,.091,.008,.009,'book2')
    p.finish()

def discussion(d,r,key,x,y,w=3.68,count=4):
    p=d.fixture(r,key,(x,y));z=level(d,r)
    table_mesh(p,z,w,1.107,'oak','wood',.058)
    p.chamfer(-.16,.16,-.116,.116,z+.758,z+.827,.056,'steel')
    p.center(0,0,z+.827,.22,.128,.007,'screen')
    for a in (-1,1):
        u=a*(w/2-.262)
        p.chamfer(u-.085,u+.085,-.111,.102,z+.758,z+.794,.024,'iron')
        p.rod((u,0,z+.794),(u,0,z+.941),.007,'iron')
        p.rod((u,0,z+.941),(u+.079*a,0,z+.996),.007,'iron')
        p.rod((u+.068*a,0,z+.989),(u+.122*a,0,z+1.023),.015,'dark')
        p.rod((u,-.068,z+.795),(u,-.068,z+.801),.014,'book1')
        for yy in (-.352,.352):p.center(a*(w/2-.299),yy,z+.758,.024,.225,.011,'brass')
    for side in [-1,1]:
        for i,off in enumerate(seq(-w*.384,w*.384,count-1)):
            chair(d,r,key+'.chair.'+str(side)+'.'+str(i),x+off,y+side*.977,pi if side>0 else 0,False)
            if i%2==0:folio(p,off,side*.299,z+.758,'book'+str(i%3+1),thickness=.015)
            else:
                xx=off-.176;yy=side*.32
                p.rod((xx,yy,z+.758),(xx,yy,z+.908),.036,'ceramic',16)
                p.rod((xx,yy,z+.908),(xx,yy,z+.913),.031,'wood',14)
                p.rod((xx,yy,z+.913),(xx,yy,z+.916),.035,'steel',14)
                p.rod((xx+.029,yy,z+.794),(xx+.061,yy,z+.794),.006,'ceramic',8)
                p.rod((xx+.061,yy,z+.794),(xx+.061,yy,z+.875),.006,'ceramic',8)
                p.rod((xx+.061,yy,z+.875),(xx+.029,yy,z+.875),.006,'ceramic',8)
    p.finish()

def wall_screen(d,r,key,x,y,a,w=2.29):
    p=d.fixture(r,key,(x,y),a,'equipment')
    z=level(d,r)
    p.center(0,0,z+1.42,w*.63,.061,.426,'iron')
    p.center(0,-.069,z+.96,w,.078,1.189,'iron')
    p.center(0,-.114,z+.994,w-.076,.013,1.114,'board')
    for xx in [-w*.5+.015,w*.5-.015]:
        p.center(xx,-.114,z+.959,.03,.016,1.195,'dark')
        p.center(xx*.67,-.012,z+.932,.045,.049,1.229,'steel')
    p.rod((-w/2-.026,-.098,z+2.16),(w/2+.026,-.098,z+2.16),.048,'iron',12)
    p.rod((-w/2,-.125,z+.991),(w/2,-.125,z+.991),.023,'dark',10)
    for x0 in [-.37,.37]:
        p.beam((x0,.014,z+.519),(x0,-.272,z+.704),.036,.033,'iron')
        p.center(x0,.009,z+.528,.046,.037,.182,'steel')
    p.center(0,-.148,z+.702,.948,.336,.033,'maple')
    p.chamfer(-.362,.362,-.283,-.068,z+.735,z+.834,.018,'iron')
    p.center(.126,-.285,z+.782,.207,.01,.029,'screen')
    for j in range(3):p.rod((-.283+.047*j,-.282,z+.785),(-.283+.047*j,-.297,z+.785),.014,'steel',10)
    p.center(0,.011,z+.173,.052,.037,.529,'board')
    p.center(0,.0,z+.133,.133,.061,.116,'board')
    p.finish()

def projector(d,r,key,x,y,a):
    p=d.fixture(r,key,(x,y),a,'equipment')
    z=d.z.get({'L1':'L2','B1':'L1'}.get(r.split('.')[0]),d.b['plate'])-.2
    p.center(0,0,z-.034,.183,.143,.034,'iron')
    p.rod((0,0,z-.324),(0,0,z-.034),.029,'steel')
    p.center(0,0,z-.338,.256,.174,.029,'iron')
    p.chamfer(-.211,.211,-.162,.162,z-.484,z-.338,.029,'ceramic')
    p.rod((.084,-.17,z-.418),(.084,-.199,z-.418),.058,'iron',20)
    p.rod((.084,-.197,z-.418),(.084,-.211,z-.418),.047,'glazing',20)
    p.rod((.084,-.206,z-.418),(.084,-.214,z-.418),.036,'screen',20)
    for j in range(10):p.center(-.16+.015*j,-.163,z-.45,.009,.007,.077,'iron')
    p.finish()

def copier(d,r,key,x,y,a=0):
    p=d.fixture(r,key,(x,y),a,'equipment')
    z=level(d,r)
    for u in [-.209,.209]:
        for v in [-.221,.221]:p.center(u,v,z,.078,.071,.061,'iron')
    p.chamfer(-.322,.322,-.34,.34,z+.061,z+.771,.029,'ceramic')
    for i in range(3):
        p.center(0,-.351,z+.102+.154*i,.601,.023,.143,'board')
        p.center(0,-.368,z+.197+.154*i,.146,.017,.022,'iron')
    p.center(.189,0,z+.77,.236,.631,.203,'ceramic')
    p.center(-.123,.184,z+.775,.35,.21,.143,'screen')
    p.center(-.111,-.035,z+.775,.302,.22,.027,'paper')
    p.chamfer(-.349,.349,-.308,.316,z+.97,z+1.104,.035,'board')
    p.center(-.007,.015,z+1.104,.499,.431,.018,'glazing')
    p.center(0,.024,z+1.122,.586,.473,.083,'ceramic')
    p.center(.2,-.337,z+.997,.231,.235,.048,'iron')
    p.center(.2,-.337,z+1.045,.201,.148,.008,'screen')
    p.finish()

def washroom(d,r,key,x,y,a=0):
    """Toilet, low cistern, service valve, wash basin, tap, wall mirror."""
    p=d.fixture(r,key,(x,y),a,'equipment');z=level(d,r)
    p.center(0,.213,z,.229,.218,.745,'wall')
    p.chamfer(-.199,.199,.115,.34,z+.48,z+.849,.043,'ceramic')
    p.center(0,.221,z+.849,.077,.049,.013,'steel')
    p.rod((0,-.076,z),(0,-.076,z+.268),.136,'ceramic',16,.188)
    p.rod((0,-.076,z+.268),(0,-.076,z+.417),.188,'ceramic',16,.198)
    p.rod((0,-.076,z+.417),(0,-.076,z+.436),.151,'base',18)
    p.rod((.216,.229,z+.367),(.216,.229,z+.651),.013,'steel')
    p.rod((.183,.229,z+.641),(.228,.229,z+.641),.012,'steel')
    p.finish()

def basin(d,r,key,x,y,a=0):
    p=d.fixture(r,key,(x,y),a,'equipment');z=level(d,r)
    p.center(0,.085,z,.599,.341,.703,'oak')
    p.chamfer(-.371,.371,-.272,.272,z+.703,z+.8,.046,'ceramic')
    p.rod((0,-.032,z+.8),(0,-.032,z+.809),.19,'ashlar',20)
    sweep(p,'tap',[(0,.192,z+.785),(0,.192,z+1.038),(0,.012,z+1.038),(0,.012,z+.991)],
              .014,'steel',n=20,bend=[.049,.023])
    fitting(p,'tap.sleeve',(0,.012,z+.995),(0,0,1),.009,.015,.019,'steel')
    p.center(0,.246,z+1.184,.701,.043,.871,'steel')
    for dz in [1.229,1.998]:
        p.center(0,.27275,z+dz,.605,.0105,.029,'zinc')
    p.center(0,.221,z+1.211,.648,.012,.81,'glazing')
    p.finish()

def equipment(d,r,key,x,y,a=0):
    p=d.fixture(r,key,(x,y),a,'equipment');z=level(d,r)
    p.center(0,0,z,.841,.551,.098,'iron')
    p.chamfer(-.46,.46,-.293,.293,z+.098,z+1.74,.027,'zinc')
    for i in [-.216,.216]:
        p.center(i,-.303,z+.148,.413,.03,1.53,'steel')
        p.center(i,-.332,z+1.357,.241,.037,.159,'screen')
        for j in range(7):p.center(i,-.326,z+.368+.043*j,.31,.016,.014,'iron')
        p.center(i-.16,-.342,z+.816,.026,.034,.149,'iron')
    for i in [-.28,-.11,.09,.26]:
        sweep(p,'service.'+str(i),[(i,.129,z+1.708),(i,.129,z+2.131),(i,.398,z+2.131)],
                    .038,'zinc',bend=.072,n=16)
    p.finish()

def sample_table(d,r,key,x,y,a=0,proof=False):
    p=d.fixture(r,key,(x,y),a,'equipment')
    z=level(d,r);table_mesh(p,z,1.956,.972,'maple','wood')
    if proof:
        for xx in [-.838,.838]:p.center(xx,.271,z+.758,.061,.061,.821,'zinc')
        p.center(0,.211,z+1.557,1.822,.404,.078,'zinc')
        p.center(0,.199,z+1.54,1.781,.338,.017,'light')
        p.center(0,-.037,z+.758,1.36,.698,.014,'paper')
        for j in range(11):p.center(-.603+j*.121,.232,z+.772,.102,.091,.004,'book'+str(j%4+1))
        for j in range(6):p.center(-.268,.128-.051*j,z+.772,.63,.011,.003,'flint')
        p.center(.289,-.033,z+.772,.353,.376,.006,'book2')
    else:
        for i in range(5):
            u=-.751+.375*i
            for j in range(2):
                for k in range((j+i)%3+1):
                    folio(p,u,-.224+j*.443,z+.758+k*.036,'book'+str((i+j)%4+1),.236,.303)
    p.finish()

def strip(d,r,key,x,y,a=0):
    p=d.fixture(r,key,(x,y),a,'equipment')
    lv=r.split('.')[0]
    z=d.z['L1']-.164 if lv=='B1' else (26.986 if r in {'L1.water','L1.utility'} else d.b['plate']-.2)
    p.center(0,0,z-.051,1.248,.286,.051,'zinc')
    for i in [-.082,0,.082]:p.center(0,i,z-.077,1.194,.066,.026,'light')
    p.finish()
