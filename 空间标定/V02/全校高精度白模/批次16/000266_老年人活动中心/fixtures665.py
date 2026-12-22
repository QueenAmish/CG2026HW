"""Footed furniture and identifiable activity equipment for the 665 rooms."""
import math
from geometry665 import Mesh
from model665 import P_ROOMS,P_HALL,P_210,P_SUPPORT


def desk(mesh,x,y,z,w,d,top="wood",height=.76):
    mesh.plate(x,y,w,d,z+height-.059,z+height,.042,top)
    for a in (x-w/2+.11,x+w/2-.11):
        for b in (y-d/2+.11,y+d/2-.11):
            mesh.box(a-.033,a+.033,b-.033,b+.033,z,z+height-.054,"wood")
    for b in (y-d/2+.112,y+d/2-.112):
        mesh.box(x-w/2+.10,x+w/2-.10,b-.021,b+.021,z+height-.156,z+height-.056,"wood")


def chair(mesh,x,y,z,angle=0,arms=False):
    c,s=math.cos(angle),math.sin(angle)
    def place(a,b,h):
        return x+c*a-s*b,y+s*a+c*b,z+h
    mesh.plate(x,y,.46,.444,z+.414,z+.473,.054,"seat",angle)
    for i in (-1,1):
        for j in (-1,1):
            p=place(i*.184,j*.174,.018)
            mesh.tube([p,place(i*.158,j*.148,.426)],.018,"steel",8)
            mesh.plate(p[0],p[1],.043,.043,z,z+.030,.008,"frame",angle)
        mesh.tube([place(i*.183,-.16,.255),place(i*.171,-.22,.749)],.022,"wood",8)
        if arms:
            mesh.tube([place(i*.222,-.163,.45),place(i*.236,-.17,.646),
                       place(i*.236,.199,.646),place(i*.217,.198,.451)],.023,"frame",8)
    mesh.box(-.212,.212,-.224,-.170,.49,.84 if arms else .771,"seat",place)


def cabinet(mesh,x,y,z,width,depth,height,open_shelves=True):
    a,b=x-width/2,x+width/2
    c,d=y-depth/2,y+depth/2
    mesh.box(a+.031,b-.031,c+.026,d-.024,z,z+.071,"frame")
    mesh.box(a,b,c,d,z+.069,z+.113,"wood")
    for u in (a,b-.033):
        mesh.box(u,u+.033,c,d,z+.110,z+height,"wood")
    mesh.box(a+.033,b-.033,c,c+.020,z+.111,z+height,"wood")
    for j in range(1,6):
        h=z+.112+j*(height-.112)/5
        mesh.box(a+.033,b-.033,c+.021,d,h-.029,h,"wood")
        if open_shelves:
            for i in range(max(1,int((width-.15)/.099))):
                v=a+.070+i*.099
                ht=min((height-.112)/5-.05,.155+.03*((i+3*j)%4))
                mesh.box(v,v+.062,c+.059,min(d-.018,c+.217),h-.029-ht,h-.029,
                         "paper" if (i+j)%4 else "cover")
    if not open_shelves:
        for x0,x1 in ((a+.035,x-.010),(x+.010,b-.034)):
            mesh.box(x0,x1,d-.006,d+.020,z+.115,z+height-.038,"wood")
            handle=x1-.064
            mesh.tube([(handle,d+.025,z+.72),(handle,d+.025,z+.91)],.010,"steel",8)


def screen(mesh,x,y,z,width,head):
    mesh.box(x-width/2,x+width/2,y-.028,y+.022,z+head-1.12,z+head,"frame")
    mesh.box(x-width/2+.044,x+width/2-.044,y+.020,y+.035,z+head-1.068,z+head-.046,"panel")
    mesh.tube([(x-width/2-.036,y+.028,z+head+.057),(x+width/2+.035,y+.028,z+head+.057)],.030,"steel",12)


def pool_table(mesh,x,y,z):
    a,b=x-1.29,x+1.29
    c,d=y-.727,y+.727
    r=.119
    footprint=[(a+r,c),(b-r,c),(b,c+r),(b,d-r),(b-r,d),(a+r,d),(a,d-r),(a,c+r)]
    mesh.prism(footprint,z+.588,z+.79,"wood")
    mesh.plate(x,y,2.31,1.17,z+.79,z+.808,.07,"tile")
    for xx in (a+.22,b-.22):
        for yy in (c+.16,d-.16):
            mesh.plate(xx,yy,.234,.219,z,z+.615,.044,"wood")
    for yy in (c+.055,d-.055):
        for x0,x1 in ((a+.12,x-.084),(x+.084,b-.12)):
            mesh.box(x0,x1,yy-.067,yy+.065,z+.787,z+.866,"steel")
    for xx in (a+.055,b-.055):
        mesh.box(xx-.058,xx+.058,c+.141,d-.141,z+.783,z+.868,"steel")
    for xx in (a+.055,x,b-.055):
        for yy in (c+.055,d-.055):
            scale=.126 if xx==x else .154
            mesh.plate(xx,yy,scale,scale,z+.80,z+.815,.035,"frame")
    mesh.tube([(x-.85,y-.21,z+.828),(x+.47,y+.145,z+.828)],.013,"wood",8)


def ping_pong(mesh,x,y,z):
    a,b=x-1.37,x+1.37
    c,d=y-.7625,y+.7625
    mesh.box(a,x-.009,c,d,z+.729,z+.759,"seam")
    mesh.box(x+.009,b,c,d,z+.729,z+.759,"seam")
    for yy in (c+.31,d-.31):
        for xx in (a+.40,b-.40):
            mesh.tube([(xx,yy,z),(xx+(x-xx)*.10,yy,z+.741)],.033,"steel",9)
    for y0 in (c,d-.016):
        mesh.box(a,b,y0,y0+.016,z+.7587,z+.761,"paper")
    for x0 in (a,b-.018):
        mesh.box(x0,x0+.018,c,d,z+.7587,z+.761,"paper")
    for yy in (c-.115,d+.115):
        mesh.tube([(x,yy,z+.733),(x,yy,z+.934)],.018,"steel",9)
    mesh.box(x-.012,x+.014,c-.11,d+.11,z+.899,z+.914,"frame")
    for j in range(19):
        yy=c-.105+(d-c+.210)*j/18
        mesh.tube([(x,yy,z+.76),(x,yy,z+.897)],.0029,"steel",5)


def exercise(mesh,x,y,z,style):
    if style==0:
        mesh.plate(x,y,2.03,.71,z+.07,z+.151,.052,"frame")
        mesh.box(x-.79,x+.65,y-.255,y+.255,z+.14,z+.184,"seat")
        for yy in (y-.315,y+.315):
            mesh.box(x-.912,x+.91,yy-.022,yy+.022,z+.141,z+.206,"steel")
            mesh.tube([(x+.89,yy,z+.13),(x+.83,yy,z+1.24),(x+.24,yy,z+1.24)],.028,"steel",10)
        mesh.plate(x+.85,y,.27,.55,z+1.19,z+1.256,.040,"equipment")
        for xx in (x-.79,x+.80):
            for yy in (y-.25,y+.25):
                mesh.box(xx-.08,xx+.08,yy-.08,yy+.08,z,z+.084,"frame")
    elif style==1:
        for xx in (x-.59,x+.52):
            mesh.tube([(xx,y-.42,z+.038),(xx,y+.42,z+.038)],.035,"steel",10)
        mesh.tube([(x-.59,y,z+.08),(x+.57,y,z+.10),(x+.25,y,z+.74),
                   (x-.31,y,z+.58),(x-.12,y,z+.13)],.041,"steel",10)
        mesh.tube([(x-.32,y,z+.56),(x-.31,y,z+1.014)],.032,"frame",9)
        mesh.plate(x-.31,y,.245,.29,z+1.005,z+1.059,.060,"seat")
        mesh.tube([(x+.35,y,z+.72),(x+.24,y,z+1.248),(x+.44,y-.28,z+1.18)],.032,"frame")
        mesh.plate(x+.33,y,.24,.18,z+1.235,z+1.29,.046,"equipment")
        mesh.tube([(x-.11,y-.124,z+.26),(x-.11,y+.124,z+.26)],.17,"equipment",16)
    else:
        mesh.box(x-.395,x+.395,y-.235,y+.235,z,z+.075,"steel")
        mesh.box(x-.39,x+.39,y-.206,y+.206,z+.075,z+.92,"frame")
        mesh.box(x-.37,x+.37,y-.239,y-.204,z+.86,z+.972,"wood")
        for j in range(5):
            h=z+.214+j*.112
            mesh.tube([(x-.248,y-.242,h),(x+.249,y-.242,h)],.049,"equipment",10)


def rim(mesh,outer,inner,low,high,material):
    """Join the inside and outside contours as one watertight annular solid."""
    n=len(outer)
    vertices=[(x,y,z) for z in (low,high) for loop in (outer,inner) for x,y in loop]
    caps=[]
    sides=[]
    for i in range(n):
        j=(i+1)%n
        caps.extend(((i,n+i,n+j,j),(2*n+i,2*n+j,3*n+j,3*n+i)))
        sides.extend(((i,j,2*n+j,2*n+i),(n+i,3*n+i,3*n+j,n+j)))
    mesh.add(vertices,caps+sides,material)
    mesh.smooth[-len(sides):]=[True]*len(sides)


def conference_table(mesh,x,y,z):
    """Rounded hardwood table with a continuous open centre."""
    def capsule(radius):
        return [(x+radius*math.cos(k*math.pi/20),
                 y+end+radius*math.sin(k*math.pi/20))
                for end, start in ((.96,0),(-.96,20))
                for k in range(start,start+21)]
    outer=capsule(1.167)
    inner=capsule(.583)
    rim(mesh,outer,inner,z+.726,z+.795,"wood")
    rim(mesh,capsule(.635),inner,z+.319,z+.726,"wood")
    for xx in (x-.83,x+.83):
        for yy in (y-1.12,y+.06,y+1.08):
            mesh.plate(xx,yy,.153,.16,z,z+.733,.023,"wood")
    for yy in (y-1.75,y+1.75):
        mesh.plate(x,yy,.19,.18,z,z+.733,.022,"wood")


def conference_chair(mesh,x,y,z,angle):
    c,s=math.cos(angle),math.sin(angle)
    def place(a,b,h):
        return x+c*a-s*b,y+s*a+c*b,z+h
    mesh.plate(x,y,.445,.404,z+.444,z+.498,.036,"wood",angle)
    for a in (-.171,.171):
        mesh.box(a-.025,a+.025,.13,.179,0,.454,"wood",place)
        mesh.box(a-.026,a+.026,-.202,-.154,0,.966,"wood",place)
        mesh.box(a-.023,a+.023,-.156,.17,.208,.248,"wood",place)
    mesh.box(-.185,.185,-.20,-.15,.865,.939,"wood",place)
    mesh.box(-.177,.177,-.195,-.152,.612,.659,"wood",place)


def drape(mesh,a,b,bottom,top,place,gather=1.0,material="linen"):
    """A closed cloth strip shaped at four heights and at the free hem."""
    steps=4*max(2,round((b-a)/.073))
    rows=((bottom,.85),(bottom+(top-bottom)*.35,gather),
          (bottom+(top-bottom)*.62,(1+gather)/2),(top,1))
    vertices=[]
    for side in (-.006,.006):
        for height,width in rows:
            for i in range(steps+1):
                frac=i/steps
                axis=(a+b)/2+(b-a)*width*(frac-.5)
                inward=.021+math.sin(i*math.pi*.5)*.028+side
                hem=math.cos(i*math.pi*.5)*.008 if height==bottom else 0
                vertices.append(place(axis,inward,height+hem))
    stride=steps+1
    layer=len(rows)*stride
    faces=[]
    for k in range(len(rows)-1):
        for j in range(steps):
            u=k*stride+j
            quad=(u,u+1,u+stride+1,u+stride)
            faces.extend((tuple(reversed(quad)),tuple(v+layer for v in quad)))
    edge=[*range(stride),*(k*stride+steps for k in range(1,len(rows))),
          *range(layer-2,(len(rows)-1)*stride-1,-1),
          *(k*stride for k in range(len(rows)-2,0,-1))]
    for a,b in zip(edge,edge[1:]+edge[:1]):
        faces.append((a,b,b+layer,a+layer))
    mesh.add(vertices,faces,material)


def fluorescent(mesh,x,y,z,length,crosswise=False):
    if crosswise:
        a,b=(x-length/2,y,z),(x+length/2,y,z)
        mesh.plate(x,y,length+.048,.071,z+.008,z+.038,.014,"cover")
    else:
        a,b=(x,y-length/2,z),(x,y+length/2,z)
        mesh.plate(x,y,.071,length+.048,z+.008,z+.038,.014,"cover")
    mesh.tube([a,b],.017,"luminous",10)


def axial_fan(mesh,x,y,z,ceiling):
    mesh.plate(x,y,.142,.142,ceiling-.031,ceiling+.013,.056,"cover")
    mesh.tube([(x,y,ceiling-.03),(x,y,z+.041)],.018,"steel",10)
    mesh.plate(x,y,.205,.207,z-.04,z+.047,.084,"frame")
    blade=((.078,-.031),(.47,-.056),(.624,-.095),(.662,.032),(.50,.068),(.08,.031))
    for i in range(3):
        angle=.267+i*math.tau/3
        c,s=math.cos(angle),math.sin(angle)
        outline=[(x+c*a-s*b,y+s*a+c*b) for a,b in blade]
        mesh.prism(outline,z-.006,z+.016,"equipment")


def meeting_210(furniture,fixtures,x,y,z,bounds):
    x0,y0,x1,y1=bounds
    conference_table(furniture,x,y-.11,z)
    for xx,angle in ((x-1.51,-math.pi/2),(x+1.51,math.pi/2)):
        for yy in (y-1.42,y-.64,y+.13,y+.91,y+1.65):
            conference_chair(furniture,xx,yy,z,angle)
    conference_chair(furniture,x,y+2.38,z,math.pi)
    conference_chair(furniture,x,y-2.49,z,0)
    for xx,yy in ((x-1.0,y-.93),(x+1.01,y-.52),(x-1.03,y+.42)):
        fixtures.plate(xx,yy,.15,.207,z+.793,z+.808,.016,"paper",.13)
    ceiling=z+2.843
    for yy in (y-.82,y+1.79):
        fixtures.box(x0,x1,yy-.119,yy+.119,ceiling-.203,ceiling+.008,"wall")
        fluorescent(fixtures,x,yy,ceiling-.231,1.49,True)
    for yy in (y-1.92,y+.43,y+2.50):
        for xx in (x-1.18,x+1.18):
            fluorescent(fixtures,xx,yy,ceiling-.039,1.19)
    for yy in (y-1.50,y+.97):
        axial_fan(fixtures,x,yy,z+2.563,ceiling)

    front=y1-.066
    fixtures.box(x-1.340,x+1.340,front-.024,front+.015,z+.974,z+2.499,"frame")
    fixtures.box(x-1.289,x+1.289,front-.033,front-.022,z+1.028,z+2.447,"panel")
    fixtures.tube([(x-1.388,front-.023,z+2.549),(x+1.388,front-.023,z+2.549)],.028,"steel",12)
    for xx in (x-1.345,x+1.345):
        fixtures.box(xx-.064,xx+.064,front-.051,y1+.011,z+2.519,z+2.596,"cover")
    fixtures.box(x-.157,x+.157,front+.002,y1+.008,z+2.623,z+2.818,"frame")
    fixtures.box(x-.132,x+.132,front-.008,front+.004,z+2.647,z+2.794,"panel")
    fixtures.box(x-.008,x+.009,front-.014,front-.008,z+2.708,z+2.778,"steel")
    fixtures.box(x-.062,x+.008,front-.014,front-.008,z+2.710,z+2.722,"steel")

    west=x0+.123
    def west_hang(along,depth,height):
        return west+depth,along,height
    for aa,bb,left,right in ((-18.37,-16.02,-17.956,-16.424),(-14.46,-13.414,-14.08,-13.707)):
        fixtures.tube([(west+.019,aa,z+2.550),(west+.019,bb,z+2.550)],.016,"steel",10)
        drape(fixtures,aa,left,z+.183,z+2.531,west_hang,.62)
        drape(fixtures,right,bb,z+.183,z+2.531,west_hang,.62)
    unit=-17.20
    fixtures.box(x0+.006,x0+.226,unit-.600,unit+.600,z+2.596,z+2.811,"cover")
    fixtures.box(x0+.222,x0+.231,unit-.56,unit+.56,z+2.633,z+2.674,"equipment")
    for i in range(3):
        base=z+2.639+i*.008
        fixtures.box(x0+.230,x0+.235,unit-.55,unit+.55,base,base+.003,"panel")
    fixtures.tube([(x0+.10,unit-.598,z+2.720),(x0+.07,unit-.746,z+2.778),
                   (x0+.01,unit-.754,ceiling)],.009,"cover",8)

    for a,b,lo,hi,mat in ((y0+.95,y0+2.03,1.26,1.94,"panel"),(y1-2.20,y1-.56,1.65,2.36,"paper")):
        wall=x1-.136
        fixtures.box(wall-.038,wall+.006,a,b,z+lo,z+hi,"frame")
        fixtures.box(wall-.044,wall-.036,a+.036,b-.034,z+lo+.036,z+hi-.037,mat)


def room_furniture(builder,room,z):
    x0,y0,x1,y1=room["bounds"]
    x,y=(x0+x1)/2,(y0+y1)/2
    width,dep=x1-x0,y1-y0
    code=room["id"]
    style=room["use"]
    q=Mesh()
    equipment=Mesh()
    observed=None
    if style=="pingpong":
        for i,xx in enumerate((x0+4.20,x0+11.54),1):
            ping_pong(q,xx,y,z)
        cabinet(q,x1-.80,y1-.29,z,1.12,.36,1.20,False)
        for yy in (y-.19,y+.18):
            equipment.plate(x1-.85,yy,.226,.146,z+.007,z+.03,.062,"wood")
    elif style=="billiards":
        pool_table(q,x,y,z)
        for xx in (x0+.23,x0+.37,x0+.51,x0+.65):
            equipment.tube([(xx,y1-.11,z+.042),(xx,y1-.22,z+1.31)],.015,"wood")
        equipment.box(x0+.12,x0+.79,y1-.19,y1-.10,z+.22,z+.27,"wood")
    elif style=="meeting":
        meeting_210(q,equipment,x,y,z,room["bounds"])
        observed=P_210
    elif style=="hall":
        table_width=min(1.59,width-.77)
        for xx in (x0+1.03,x1-1.30):
            for yy in (y-1.86,y-.20,y+1.46):
                desk(q,xx,yy,z,.60,table_width)
                q.box(xx-.298,xx+.298,yy-table_width/2+.019,yy+table_width/2-.019,
                      z+.113,z+.713,"linen")
                chair(q,xx+(.68 if xx>x else -.67),yy,z,math.pi*.5 if xx<x else -math.pi*.5,True)
        near=y+2.03
        desk(q,x,near,z,2.26,.62)
        q.box(x-1.12,x+1.12,near+.286,near+.316,z+.122,z+.742,"fabric")
        for xx in (x-.59,x+.59):
            chair(q,xx,near+.60,z,math.pi,True)
        desk(q,x,y-.18,z,1.68,.70)
        chair(q,x-.51,y+.47,z,math.pi,True)
        chair(q,x+.51,y+.47,z,math.pi,True)
        for u in (x0+.71,x1-.67):
            equipment.box(u-.36,u+.36,y0+.18,y0+.47,z+.20,z+2.72,"fabric")
            equipment.box(u-.23,u+.23,y0+.58,y0+.92,z,z+1.75,"panel")
            equipment.box(u-.19,u+.19,y0+.51,y0+.57,z+2.21,z+2.54,"equipment")
        screen(equipment,x,y0+.405,z,2.65,2.53)
        equipment.plate(x,y-.15,.352,.281,z+2.850,z+2.966,.026,"equipment")
        equipment.tube([(x+.082,y-.273,z+2.903),(x+.082,y-.305,z+2.903)],.041,"frame",20)
        equipment.tube([(x+.082,y-.303,z+2.903),(x+.082,y-.316,z+2.903)],.028,"glass",20)
        beams=(y0+.63,y-.41,y1-.79)
        for yy in beams:
            equipment.box(x0, x1,yy-.105,yy+.105,z+2.904,z+3.151,"wall")
        for xx in (x-.95,x+.95):
            equipment.box(xx-.090,xx+.090,y0+.02,y1-.04,z+2.947,z+3.154,"wall")
            for yy in (y0+1.53,y+.20,y1-.95):
                equipment.box(xx-.046,xx+.046,yy-.53,yy+.53,z+2.919,z+2.953,"luminous")
        for xx in (x-.98,x+.98):
            for yy in (y-1.17,y+1.55):
                equipment.tube([(xx,yy,z+2.952),(xx,yy,z+2.773)],.020,"steel",10)
                equipment.tube([(xx,yy,z+2.690),(xx,yy,z+2.789)],.217,"cover",28)
                equipment.tube([(xx,yy,z+2.663),(xx,yy,z+2.703)],.194,"luminous",28)
        equipment.tube([(x-.055,y-.15,z+2.943),(x-.055,y-.15,z+3.143)],.014,"steel",8)
        for aa,bb in ((x0+.18,x-1.468),(x+1.468,x1-.18)):
            for j in range(math.ceil((bb-aa)/.098)):
                xx=aa+.057+.098*j
                if xx<bb-.013:
                    equipment.tube([(xx,y0+.241,z+.19),(xx,y0+.223,z+2.750)],.054,"fabric",8)
        equipment.box(x0+.18,x1-.18,y0+.165,y0+.264,z+2.59,z+2.79,"fabric")
        for xx,spans in ((x0+.096,((y0+.59,y1-.60),)),(x1-.096,((y0+.58,y-.77),(y+.87,y1-.61)))):
            for aa,bb in spans:
                for j in range(max(0,int((bb-aa)/.106))):
                    yy=aa+.054+j*.106
                    equipment.tube([(xx,yy,z+.22),(xx,yy,z+2.726)],.058,"linen",8)
        for xx in (x0+.85,x1-.85):
            speaker_y=y0+1.88
            equipment.tube([(xx,speaker_y,z+3.15),(xx,speaker_y,z+2.847)],.014,"steel",10)
            equipment.box(xx-.21,xx+.21,speaker_y-.143,speaker_y+.144,z+2.595,z+2.855,"frame")
            equipment.box(xx-.185,xx+.184,speaker_y+.144,speaker_y+.154,z+2.622,z+2.822,"steel")
            for hh in (2.689,2.766):
                equipment.tube([(xx,speaker_y+.150,z+hh),(xx,speaker_y+.166,z+hh)],.031,"equipment",14)
        observed=P_HALL
    elif style=="fitness":
        for i,xx in enumerate((x0+1.65,x0+4.12,x0+6.66)):
            exercise(equipment,xx,y+.24,z,i)
        desk(q,x1-1.02,y1-.59,z,.91,.55,height=.59)
    elif style=="rest":
        xb=x0+min(width*.31,1.0)
        yy=y
        q.plate(xb,yy,.96,min(2.01,dep-.48),z+.05,z+.412,.066,"wood")
        q.plate(xb,yy,.88,min(1.93,dep-.56),z+.411,z+.541,.091,"linen")
        q.plate(xb,yy+.54,.64,.47,z+.539,z+.674,.117,"paper")
        q.box(xb-.44,xb+.44,yy+.929,yy+.981,z+.03,z+.92,"wood")
        cabinet(q,x1-.49,y1-.38,z,.68,.42,1.83,False)
        q.plate(x1-1.56,y1-.43,.53,.43,z,z+.58,.028,"wood")
        equipment.tube([(x1-1.56,y1-.43,z+.58),(x1-1.56,y1-.43,z+.95)],.019,"steel")
        equipment.plate(x1-1.56,y1-.43,.26,.29,z+.945,z+1.095,.053,"panel")
    elif style=="washroom":
        for i in range(2):
            xx=x0+.54+i*.84
            yy=y1-.62
            q.plate(xx,yy,.34,.37,z,z+.214,.077,"panel")
            q.plate(xx,yy,.52,.68,z+.161,z+.445,.104,"panel")
            q.plate(xx,yy+.261,.401,.21,z+.431,z+.77,.047,"panel")
            q.box(xx+.27,xx+.30,yy-.66,yy+.43,z+.13,z+1.9,"cover")
        xx=x0+.57
        yy=y0+.46
        q.plate(xx,yy,.64,.52,z+.737,z+.813,.088,"panel")
        q.box(xx-.21,xx+.21,yy-.12,yy+.16,z,z+.737,"stone_light")
        equipment.tube([(xx,yy+.17,z+.803),(xx,yy+.17,z+1.037),(xx,yy+.055,z+1.037)],.019,"steel",9)
        equipment.tube([(x0+.22,yy-.13,z+.726),(x0+.22,yy+.62,z+.726)],.033,"steel",12)
    elif style=="office":
        tx=x1-.91
        ty=y1-.88
        desk(q,tx,ty,z,min(width-.49,1.24),.69)
        chair(q,tx,ty-.66,z,0,True)
        cabinet(q,x0+.62,y1-.34,z,.81,.41,1.55,False)
        equipment.box(tx-.26,tx+.26,ty+.13,ty+.183,z+.90,z+1.331,"frame")
        equipment.box(tx-.223,tx+.223,ty+.109,ty+.134,z+.915,z+1.309,"glass")
        equipment.box(tx-.042,tx+.042,ty+.12,ty+.157,z+.758,z+.918,"frame")
    else:
        for i in range(2 if width>=5.59 else 1):
            xx=x0+width*(.34+.32*i)
            yy=y+.36
            desk(q,xx,yy,z,min(width*.43,2.0),1.07)
            for dx in (-.43,.43):
                chair(q,xx+dx,yy-.875,z,0)
                chair(q,xx+dx,yy+.875,z,math.pi)
            if style=="games":
                equipment.plate(xx,yy,.41,.41,z+.76,z+.791,.031,"cover")
                for a,b in ((-.15,-.15),(.15,.15),(-.15,.15),(.15,-.15)):
                    equipment.plate(xx+a,yy+b,.061,.068,z+.789,z+.811,.018,"paper")
            if style=="computer":
                for dx in (-.56,.40):
                    equipment.box(xx+dx-.236,xx+dx+.236,yy-.11,yy-.077,z+.842,z+1.238,"frame")
                    equipment.box(xx+dx-.031,xx+dx+.031,yy-.10,yy-.081,z+.765,z+.927,"frame")
                    equipment.plate(xx+dx,yy-.31,.443,.126,z+.763,z+.792,.009,"equipment")
        for xx in (x0+.88,x1-.79):
            cabinet(q,xx,y1-.32,z,.97,.41,1.65,style in {"reading","computer","art"})
    design=observed or (P_ROOMS if style in {"pingpong","billiards","fitness"} else P_SUPPORT)
    state="photo_estimated" if observed else "inferred"
    builder.add(code+"-furnishings",q,"furniture",room["level"],design,state,"obstacle",code)
    if equipment.faces:
        builder.add(code+"-equipment",equipment,"equipment",room["level"],design,state,"obstacle",code)
