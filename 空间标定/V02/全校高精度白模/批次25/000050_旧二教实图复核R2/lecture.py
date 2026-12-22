"""The 2011-use lecture room, north-facing. Seat pitches, equipment and furnishings are design estimates."""
from position import *
from cad import Kit,IN,OUT,ROOM,instance,labels
import math
DATA=('FIELD11','R07','DESIGN')
class StageKit(Kit):
    # Former lectern datum measured from the chalk wall; convert each physical component to local north.
    def p(self,t):
        x,y,z=t
        return (-y+(1.305 if self.name in ('teaching.console','teaching.av') else 0.),x+B-9.95,z)
def fx(name,role='equipment',side=None,support=False,group=IN):
    cls=StageKit if side is None and name.startswith(('teaching.','stage.','speaker.','ac.floor.'))else Kit
    return cls(name,role,group,True,'both'if support else'obstacle',refs=DATA,wall=side)

def seating():
    master=None
    for i,(row,bank,s,x,y)in enumerate(seat_points()):
        code='chair.%02d.%d.%02d'%(row,bank,s)
        if master is not None:
            ob=instance(master,code,(x,y,0),rot=math.pi/2)
        else:
            master=code
            k=fx(code,'furniture')
            # Folded steel pedestals and a rounded, three-ply bucket seat.
            for side in (-1,1):
                t=.224*side
                k.cub(-.015,t,.013,.350,.060,.026,'steel')
                k.cub(.339,t,.013,.170,.050,.026,'steel')
                k.bar((-.074,t,.026),(-.025,t,.384),.042,.055,'steel')
                k.bar((.297,t,.026),(.353,t,.694),.032,.045,'steel')
                k.bar((-.045,t,.205),(.324,t,.266),.029,.037,'steel')
                k.bar((-.202,t,.374),(.162,t,.390),.04,.045,'steel')
                k.bar((-.153,t,.384),(-.237,t,.806),.028,.031,'steel')
                k.box(.150,.445,t-.016,t+.016,.686,.718,'steel')
                for u in (-.140,.093,.386):
                    k.tube((u,t,.026),(u,t,.035),.009,'nickel',6)
                k.tube((-.046,t-.018,.394),(-.046,t+.018,.394),.025,'nickel',8)
            k.prism([(-.183,-.238,.431),(-.178,-.238,.407),(.141,-.238,.411),(.182,-.238,.408),(.204,-.238,.393),(.217,-.238,.414),(.205,-.238,.43),(.16,-.238,.444),(.025,-.238,.441),(-.111,-.238,.438)],(0,.476,0),'beech')
            k.prism([(-.151,-.239,.507),(-.185,-.239,.665),(-.217,-.239,.841),(-.216,-.239,.889),(-.243,-.239,.887),(-.246,-.239,.84),(-.211,-.239,.664),(-.178,-.239,.505)],(0,.478,0),'beech')
            k.bar((-.186,-.238,.535),(-.186,.238,.535),.021,.028,'steel')
            k.bar((-.230,-.239,.784),(-.23,.239,.784),.021,.027,'steel')
            for t in (-.193,.193):
                k.tube((-.242,t,.779),(-.199,t,.779),.008,'nickel',7)
            # The writing top, paper ledge, front modesty board and an under-desk wire book tray.
            k.prism([(.141,-.269,.725),(.146,-.269,.717),(.45,-.269,.718),(.456,-.269,.731),(.453,-.269,.749),(.447,-.269,.753),(.15,-.269,.749),(.141,-.269,.743)],(0,.538,0),'beech')
            k.box(.415,.434,-.256,.256,.753,.764,'oak')
            k.box(.377,.392,-.246,.246,.437,.691,'oak')
            k.box(.348,.407,-.253,.253,.686,.718,'steel')
            k.tube((.205,-.224,.595),(.205,.224,.595),.009,'steel',8)
            k.tube((.361,-.224,.595),(.361,.224,.595),.009,'steel',8)
            for t in (-.218,-.109,0,.109,.218):k.tube((.205,t,.595),(.361,t,.595),.004,'steel',6)
            for t in [-.218,.218]:k.bar((.205,t,.595),(.205,t,.702),.011,.01,'steel')
            ob=k.finish((x,y,0),check=[0,4],rotation=math.pi/2)
        ob['row_index']=row;ob['block']=bank;ob['seat_in_block']=s
        ob['design_pitch_m']=1.009 if row<=5 else 1.048;ob['facing_local_y']=1;ob['seat_width_m']=.538
def dais():
    A=9.95
    k=fx('stage.deck','stage',support=True)
    k.box(7.72,A,-4.88,4.88,0,.251,'case')
    k.box(7.72,A,-4.88,4.88,.251,.30,'oak')
    # Edge trimming, solid boarding and removable treads at both aisles.
    k.box(7.667,7.72,-4.88,4.88,.259,.30,'beech')
    k.box(7.692,7.72,-4.88,4.88,.229,.259,'door.edge')
    for t in range(1,12):
        x=7.72+(A-7.72)*t/12
        k.box(x-.0014,x+.0014,-4.868,4.868,.300,.3007,'case')
    for t in [-4.872,4.872]:k.box(7.72,A,t-.007,t+.007,.30,.302,'brass')
    for t in [-4.72,-3.8,-2.,-.96,0,.96,2.,3.8,4.72]:
        k.cub(7.704,t,.122,.032,.042,.198,'door.edge')
    k.finish(check=[1,6,13])
    for s in (-1,1):
        y=PASS_Y*s
        k=fx('stage.halfstep.%+d'%s,'stair',support=True)
        k.box(7.35,7.72,y-.81,y+.81,0,.124,'case')
        k.box(7.35,7.72,y-.81,y+.81,.124,.15,'beech')
        for x in [7.391,7.412,7.433]:k.box(x-.004,x+.004,y-.775,y+.775,.15,.151,'basalt')
        k.finish()
def blackboard():
    A=9.95
    k=fx('stage.blackboard','equipment')
    k.box(9.892,A,-4.36,4.36,1.19,3.47,'case')
    for y in [-4.34,-2.2,0,2.2,4.34]:
        k.box(9.787,9.894,y-.023,y+.023,1.19,3.47,'nickel')
    for y0,y1 in [(-4.31,-2.23),(-2.17,-.03),(.03,2.17),(2.23,4.31)]:
        k.box(9.839,9.892,y0,y1,1.25,3.405,'board')
        for t in (1.25,3.38):k.cub(9.824,(y0+y1)*.5,t,.029,y1-y0,.037,'steel')
    for z in [1.204,3.451]:
        k.cub(9.79,0,z,.198,8.762,.062,'nickel')
        k.cub(9.68,0,z,.024,8.76,.025,'steel')
    for z in [1.35,3.305]:
        k.cub(9.904,0,z,.032,8.38,.099,'oak')
    for a,b in [(-4.21,-2.37),(2.37,4.21)]:
        k.box(9.749,9.775,a,b,1.248,3.417,'board')
        for y in [a,b]:k.box(9.7,9.777,y-.022,y+.022,1.247,3.417,'nickel')
        for z in [1.269,3.39]:k.box(9.70,9.777,a,b,z-.022,z+.022,'nickel')
        y=a+.091
        k.rod([(9.75,y,1.551),(9.68,y,1.551),(9.68,y,1.843),(9.75,y,1.843)],.011,'nickel',8)
    k.box(9.582,9.815,-4.369,4.369,1.15,1.18,'sill')
    k.box(9.582,9.594,-4.369,4.369,1.18,1.204,'nickel')
    for t in [-2.85,-2.94,-3.03]:k.tube((9.625,t,1.188),(9.69,t,1.188),.008,'chalk',8)
    k.cub(9.645,3.356,1.195,.071,.148,.03,'steel')
    k.cub(9.645,3.356,1.22,.071,.148,.02,'beech')
    k.finish()
    k=fx('stage.screen')
    for y in [-1.88,1.88]:
        k.cub(9.66,y,4.025,.58,.087,.092,'steel')
        k.cub(9.91,y,4.022,.08,.147,.211,'steel')
    support_count=len(k.v)
    k.box(9.248,9.458,-2.099,2.099,3.942,4.103,'panel')
    k.box(9.253,9.351,-2.067,2.067,3.916,3.942,'steel')
    k.box(9.283,9.292,-2.03,2.03,1.731,3.917,'ink')
    k.box(9.278,9.283,-1.779,1.779,1.804,3.805,'canvas')
    k.tube((9.289,-2.047,1.727),(9.289,2.047,1.727),.028,'steel',16)
    k.v[support_count:]=[(x,y+.16,z)for x,y,z in k.v[support_count:]]
    k.finish()
def avrack():
    # A hollow lectern with equipment shelves and a ventilated front face. Instructor stands between cabinet and north wall.
    k=fx('teaching.console','furniture')
    for x in (8.117,8.63):
        for y in (-1.524,-.385):k.cub(x,y,.337,.068,.068,.074,'steel')
    k.box(8.034,8.744,-1.65,-.243,.374,.457,'case')
    k.box(8.035,8.096,-1.638,-.252,.457,1.27,'oak')
    for y in (-1.608,-.896,-.288):k.box(8.094,8.73,y-.027,y+.027,.457,1.27,'oak')
    k.box(8.075,8.728,-1.61,-.26,.786,.811,'oak')
    k.box(7.976,8.794,-1.734,-.161,1.266,1.331,'beech')
    k.box(8.019,8.068,-1.713,-.178,1.331,1.407,'case')
    k.box(8.023,8.035,-1.545,-.349,.533,1.128,'case')
    for t in range(13):
        y=-1.414+.077*t
        k.cub(8.012,y,.829,.022,.031,.443,'oak')
    k.box(8.62,8.737,-1.555,-.967,.477,.746,'steel')
    k.box(8.738,8.745,-1.518,-1.11,.55,.616,'ink')
    k.tube((8.739,-1.041,.59),(8.758,-1.041,.59),.032,'nickel')
    k.box(8.616,8.742,-1.555,-.962,.874,1.157,'panel')
    for z in [.936,.963,.99,1.017]:k.box(8.74,8.75,-1.49,-1.177,z,z+.006,'ink')
    k.box(8.24,8.673,-.808,-.405,.458,.722,'panel')
    k.v=[(x,y-.182,z)for x,y,z in k.v]
    k.finish()
    k=fx('teaching.av')
    # The R1 upright monitor intercepted the lower projection at the first two right blocks.
    # Seat the same diagonal display in an inclined hood and put the controls flush on top.
    k.prism([(8.097,-1.37,1.331),(8.444,-1.37,1.331),(8.444,-1.37,1.348),(8.097,-1.37,1.464)],(0,.579,0),'ink')
    k.prism([(8.118,-1.349,1.457),(8.423,-1.349,1.355),(8.423,-1.349,1.358),(8.118,-1.349,1.460)],(0,.537,0),'display')
    k.box(8.466,8.63,-1.326,-.83,1.331,1.35,'steel')
    for i in range(5):
        for j in range(15):
            k.cub(8.483+.028*i,-1.307+.032*j,1.357,.023,.027,.014,'ink')
    k.cub(8.551,-.684,1.349,.095,.061,.036,'ink')
    k.tube((8.33,-.406,1.331),(8.33,-.406,1.371),.061,'steel',14)
    k.rod([(8.33,-.406,1.371),(8.33,-.406,1.46),(8.561,-.536,1.536)],.009,'steel')
    k.tube((8.56,-.536,1.535),(8.624,-.57,1.546),.024,'ink')
    k.cub(8.405,-1.574,1.344,.236,.148,.026,'panel')
    for j in range(3):
        for i in range(6):k.cub(8.327+.03*i,-1.62+.04*j,1.364,.022,.029,.014,'steel'if j or i else'red')
    k.rod([(8.236,-1.369,1.385),(8.207,-1.432,1.347),(8.16,-1.43,1.331)],.009,'ink')
    k.v=[(x,y-.182,z)for x,y,z in k.v]
    k.finish()
def projector():
    k=fx('teaching.projector')
    k.cub(1.608,0,4.284,.245,.225,.052,'steel')
    k.tube((1.608,0,3.868),(1.608,0,4.271),.036,'nickel',12)
    k.cub(1.608,0,3.856,.247,.284,.029,'steel')
    k.cub(1.608,0,3.758,.381,.472,.168,'panel')
    k.cub(1.61,0,3.663,.319,.431,.022,'trim')
    k.tube((1.796,-.110,3.759),(1.821,-.110,3.759),.073,'steel',22)
    k.tube((1.821,-.11,3.759),(1.833,-.11,3.759),.054,'display',22)
    k.ring((1.831,-.11,3.759),(1.843,-.11,3.759),.060,.049,'nickel',20)
    for j in range(8):k.box(1.796,1.802,.028+.023*j,.04+.023*j,3.694,3.816,'ink')
    for j in range(11):k.box(1.478+.025*j,1.491+.025*j,.235,.240,3.701,3.802,'steel')
    k.rod([(1.421,.12,3.715),(1.368,.12,3.715),(1.373,.12,3.887),(1.558,.03,3.91),(1.563,.03,4.265)],.014,'ink')
    k.finish()
def speakers():
    for sign in [-1,1]:
        y=sign*4.57
        k=fx('speaker.%+d'%sign)
        k.cub(9.757,y,3.768,.397,.12,.076,'steel')
        k.box(9.37,9.66,y-.20,y+.20,3.238,3.869,'steel')
        k.box(9.349,9.37,y-.184,y+.184,3.254,3.847,'ink')
        k.tube((9.337,y,3.437),(9.351,y,3.437),.145,'display',24)
        k.ring((9.32,y,3.437),(9.338,y,3.437),.146,.134,'steel',24)
        k.tube((9.329,y,3.437),(9.338,y,3.437),.055,'ink',18)
        k.cub(9.339,y,3.722,.02,.23,.113,'steel')
        k.cub(9.327,y,3.722,.004,.203,.08,'ink')
        k.finish()
def hall():
    seating();dais();blackboard();avrack();projector();speakers()

