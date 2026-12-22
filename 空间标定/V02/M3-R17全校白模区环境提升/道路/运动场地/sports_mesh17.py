"""Small editable outdoor sports meshes. Every support uses the receiving ground."""

from math import cos, pi, sin
from mathutils import Vector


PALETTE=("coated_steel","fixture_metal","board_face","board_edge","rim","net","net_tape","bearing_concrete")


class Mesh:
    def __init__(self):
        self.vertices=[]
        self.faces=[]
        self.slots=[]

    def surface(self,points,material):
        start=len(self.vertices)
        self.vertices.extend(tuple(p) for p in points)
        self.faces.append(tuple(range(start,start+len(points))))
        self.slots.append(PALETTE.index(material))

    def solid(self,points,faces,material):
        start=len(self.vertices)
        self.vertices.extend(tuple(p) for p in points)
        index=PALETTE.index(material)
        for face in faces:
            self.faces.append(tuple(start+i for i in face))
            self.slots.append(index)

    def box(self,x0,x1,y0,y1,z0,z1,material):
        foot=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
        verts=[(x,y,z) for z in (z0,z1) for x,y in foot]
        face=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        self.solid(verts,face,material)

    def tube(self,start,end,radius,material,sides=8):
        a,b=Vector(start),Vector(end)
        axis=(b-a).normalized()
        u=axis.orthogonal().normalized()
        v=axis.cross(u).normalized()
        circle=[(u*cos(2*pi*i/sides)+v*sin(2*pi*i/sides))*radius for i in range(sides)]
        vertices=[t+r for t in (a,b) for r in circle]
        faces=[tuple(reversed(range(sides))),tuple(range(sides,sides*2))]
        for i in range(sides):
            j=(i+1)%sides
            faces.append((i,j,j+sides,i+sides))
        self.solid(vertices,faces,material)

    def cable(self,points,radius,material,sides=5):
        points=list(points)
        for first,second in zip(points,points[1:]):
            self.tube(first,second,radius,material,sides)


def add_goal(mesh,at):
    foot_span=3.66
    # The opening faces into the field. The back feet sit on the receiving grass independently.
    xrear=1.53
    rear=[(xrear,-foot_span),(xrear,foot_span)]
    front=[(0,-foot_span),(0,foot_span)]
    coords=front+rear
    levels=[at(x,y) for x,y in coords]
    top=(levels[0]+levels[1])*.5+2.44
    for y,front_z,back_z in zip([-foot_span,foot_span],levels[:2],levels[2:]):
        mesh.tube((0,y,front_z-.010),(0,y,top),.060,"board_face",12)
        mesh.tube((xrear,y,back_z-.008),(xrear,y,back_z+.09),.027,"fixture_metal")
        mesh.tube((xrear,y,back_z+.07),(.69,y,top-.04),.031,"fixture_metal")
        mesh.tube((0,y,top),(.70,y,top-.035),.038,"board_face")
    mesh.tube((0,-foot_span,top),(0,foot_span,top),.059,"board_face",14)
    mesh.tube((xrear,-foot_span,levels[2]+.055),(xrear,foot_span,levels[3]+.055),.034,"fixture_metal")
    for i in range(43):
        t=i/42
        y=-foot_span+2*foot_span*t
        z=levels[2]*(1-t)+levels[3]*t+.064
        mesh.cable([(0,y,top),(.68,y,top-.05),(xrear+.06*sin(pi*t),y,z)],.0027,"net")
    for depth in range(1,5):
        x=depth*.14
        mesh.tube((x,-foot_span,top-.024),(x,foot_span,top-.024),.0026,"net",5)
    for j in range(1,14):
        f=j/14
        x=.68+(xrear-.68)*f
        mesh.tube((x,-foot_span,top*(1-f)+(levels[2]+.055)*f),
                  (x,foot_span,top*(1-f)+(levels[3]+.055)*f),.0027,"net",5)
        for y,z in zip([-foot_span,foot_span],levels[2:]):
            mesh.tube((0,y,top*(1-f)+z*f),(x,y,top*(1-f)+z*f),.0027,"net",5)
    for side,y in enumerate([-foot_span,foot_span]):
        for j in range(1,10):
            x=xrear*j/10
            z=top if x<=.67 else top+(levels[side+2]-top)*(x-.67)/(xrear-.67)
            mesh.tube((x,y,levels[side+2]+.055),(x,y,z),.0025,"net",5)
    return [(x,y,z) for (x,y),z in zip(coords,levels)]


def add_net(mesh,at,span,kind):
    tennis=kind=="tennis_net"
    right,left=at(0,span),at(0,-span)
    top_h=1.07 if tennis else 2.37
    bottom=.054 if tennis else 1.42
    sag=.147 if tennis else .030
    for y,z in ((-span,left),(span,right)):
        mesh.tube((0,y,z-.011),(0,y,z+top_h+.024),.043 if tennis else .051,"coated_steel",12)
        mesh.tube((0,y,z+top_h), (0,y,z+top_h+.027),.045 if tennis else .054,"fixture_metal",10)
        mesh.tube((0,y,z+.003),(0,y,z+.025),.072,"fixture_metal",12)
    def z_line(t):
        return left*(1-t)+right*t+top_h-sag*4*t*(1-t)
    count=86 if tennis else 62
    step=[i/count for i in range(count+1)]
    top=[(0,(2*t-1)*span,z_line(t)) for t in step]
    low=[left*(1-t)+right*t+bottom for t in step]
    for i in range(count):
        a,b=top[i:i+2]
        mesh.surface([a,b,(b[0],b[1],b[2]-.054),(a[0],a[1],a[2]-.054)],"net_tape")
        mesh.tube((0,a[1],low[i]),(0,a[1],a[2]-.016),.0019 if tennis else .0024,"net",5)
    for j in range(11):
        frac=j/11
        # Fewer segments than the vertical strings still model the sag and irregular tension.
        samples=[(0,top[i][1],low[i]*(1-frac)+(top[i][2]-.052)*frac) for i in range(0,count+1,2)]
        mesh.cable(samples,.00185 if tennis else .0023,"net")
    return [(0,-span,left),(0,span,right)]


def add_hoop(mesh,at):
    foot=at(0,0)
    post=foot+3.04
    mesh.box(-.13,.13,-.13,.13,foot-.011,foot+.014,"fixture_metal")
    mesh.box(-.075,.075,-.075,.075,foot+.008,post+.20,"coated_steel")
    mesh.tube((0,0,foot+2.36),(-1.41,0,foot+3.26),.042,"coated_steel")
    mesh.tube((0,0,post+.14),(-1.72,0,post+.29),.059,"coated_steel",12)
    for side in (-1,1):
        mesh.tube((-1.31,0,post+.25),(-1.71,side*.58,post+.41),.022,"fixture_metal")
    board_x=-1.80
    low,high=foot+2.91,foot+3.96
    mesh.box(board_x,board_x+.047,-.9,.9,low,high,"board_face")
    edge=.017
    for y in (-.9,.9-edge):
        mesh.box(board_x-.004,board_x+.050,y,y+edge,low,high,"board_edge")
    for z in (low,high-edge):
        mesh.box(board_x-.004,board_x+.050,-.9,.9,z,z+edge,"board_edge")
    for z in (foot+3.060,foot+3.420):
        mesh.box(board_x-.004,board_x-.002,-.30,.30,z,z+.020,"board_edge")
    for y in (-.30,.28):
        mesh.box(board_x-.004,board_x-.002,y,y+.020,foot+3.06,foot+3.44,"board_edge")
    center=-2.18
    mesh.box(center+.205,board_x+.006,-.061,.061,foot+3.004,foot+3.053,"rim")
    rim=[(center+.226*cos(i*pi/16),.226*sin(i*pi/16),foot+3.05) for i in range(33)]
    mesh.cable(rim,.011,"rim",8)
    for i in range(16):
        theta=2*pi*i/16
        points=[(center+r*cos(theta+shift),r*sin(theta+shift),foot+3.043-depth)
                for r,shift,depth in [(.207,0,0),(.170,.11,.17),(.129,-.04,.35)]]
        mesh.cable(points,.0026,"net")
        mid=(center+.171*cos(theta-pi*.125),.171*sin(theta-pi*.125),foot+2.873)
        mesh.tube(mid,points[-1],.0025,"net",5)
    return [(0,0,foot)]


def fixture_payload(record,ground):
    center=Vector(record["center"])
    axis,side=[Vector(row) for row in record["axes"]]
    def xy(x,y):
        return center+x*axis+y*side
    def at(x,y):
        point=xy(x,y)
        position=ground(point.x,point.y)
        if position is None:
            raise ValueError("缺少器材脚点 "+record["id"])
        return position
    m=Mesh()
    if record["kind"]=="soccer_goal":
        footing=add_goal(m,at)
    elif record["kind"]=="basket_hoop":
        footing=add_hoop(m,at)
    else:
        footing=add_net(m,at,record["span"],record["kind"])
    verts=[]
    control=[]
    for x,y,z in m.vertices:
        p=xy(x,y)
        verts.append((p.x,p.y,z))
    for x,y,z in footing:
        p=xy(x,y)
        control.append((p.x,p.y,z))
    return verts,m.faces,m.slots,control
