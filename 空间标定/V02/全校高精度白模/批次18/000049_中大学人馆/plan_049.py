"""Evidence-constrained design axes and individual floor boundaries for the Kaifeng building."""

from math import cos, hypot, pi, sin

ORIGIN=(89.43933820654638,511.48360966099426)
axis=(17.97856974077876,108.71312880283224)
length=hypot(*axis)
NORTH=(axis[0]/length,axis[1]/length)
EAST=(NORTH[1],-NORTH[0])
TRANSFORM={"translation":ORIGIN,"u":EAST,"v":NORTH}

LEVELS={0:.62,1:4.14,2:9.10,3:14.14,4:19.57}
LEVELS.update({number:23.32+3.64*(number-5) for number in range(5,16)})
ROOF=63.68
CROWN=67.38
ENTRY=67.6
CORE_STATIONS=(12.4,96.4)
RECESS=(60.65,77.15)
BAY_EDGES=(2.0,6.38,10.76,15.14,19.52,23.90,28.28,32.66,37.04,41.42,45.80,50.18,
           54.56,58.94,63.32,67.70,72.08,76.46,80.84,85.22,89.60,93.98)
REAR_EDGES=(4.02,8.72,12.82,17.45,22.05,26.65,31.4,36.05,40.75,45.35,50.05,
            54.7,59.4,64.05,68.7,73.4,78.2,82.8,87.4,92.4,96.75,100.9,105.75)
SOURCES={"shell":"HG-EAST","north":"HG-NORTH","roof":"HG-ROOF","entry":"HG-ENTRY","use":"HG-ROOM",
         "restaurant":"HG-FOOD","meeting":"HG-MEET","lobby":"HG-LOBBY","operate":"HG-OPERATOR","pending":"HG-INFER"}


def label(number):
    return "B1" if number==0 else f"L{number}"


def world(x,y,z):
    return ORIGIN[0]+x*EAST[0]+y*NORTH[0],ORIGIN[1]+x*EAST[1]+y*NORTH[1],z


def local(x,y):
    dx,dy=x-ORIGIN[0],y-ORIGIN[1]
    return dx*EAST[0]+dy*EAST[1],dx*NORTH[0]+dy*NORTH[1]


def west(v,lower=False):
    return -.201*v+(.34 if lower else 1.48)


def axis_u(v):
    return 10.12-.101*v


def north_bow(base=110.7,rx=10.8,ry=7.9,center=1.1):
    return [(center+rx*cos(i*pi/30),base+ry*sin(i*pi/30)) for i in range(31)]


def shell(number):
    if number<=3:
        return [(-.04,.38),(20.96,.38),(20.96,110.62),(15.22,110.62),(10.98,118.20),
                (-.88,118.42),(-5.35,120.77),(-11.65,118.23),(-14.13,113.55),(-21.40,112.46)]
    east=18.83 if number in (14,15) else 20.55
    start=3.60 if number<14 else 4.25
    higher=109.50
    recess=number in (5,6,7,8)
    east_chain=[(east,start)]
    if recess:
        east_chain.extend(((east,RECESS[0]),(east-6.14,RECESS[0]),(east-6.14,RECESS[1]),(east,RECESS[1])))
    east_chain.append((east,higher))
    return [(west(start),start),*east_chain,*north_bow(base=higher), (west(higher),higher)]


def wall_near_entry(u,v):
    return 54.7 < v < 81.4 and 15.4 < u < 28.0

