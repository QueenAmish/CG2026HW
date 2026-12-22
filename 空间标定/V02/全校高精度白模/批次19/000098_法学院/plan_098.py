"""World pose and building-specific construction inputs for the 505 display model."""

import math

O=(-115.18261374719441,-30.30386779550463)
axis=(40.68233247904573,-6.81747351074591)
u=(axis[0]/math.hypot(*axis),axis[1]/math.hypot(*axis))
v=(-u[1],u[0])
TRANSFORM={"translation":O,"u":u,"v":v}
FLOORS={0:14.31,1:17.01,2:20.57,3:23.98}
EAVE=27.28
RIDGE=30.13
E=40.85
N=12.22
PORT=20.83
GALLERY=9.50
W=.38
S=.29
CORE=(16.32,25.11,3.63,8.92)
ENDROOMS=(.72,4.83,8.88,13.02,16.10,25.36,29.32,33.37,37.12,40.51)
BAY_BOUND=(.36,4.65,8.93,13.18,17.39,23.92,28.05,32.48,36.60,40.86)

def world(x,y,z):
    return O[0]+u[0]*x+v[0]*y,O[1]+u[1]*x+v[1]*y,z

def inverse(x,y):
    dx,dy=x-O[0],y-O[1]
    return u[0]*dx+u[1]*dy,v[0]*dx+v[1]*dy

def label(n):
    return 'B1' if n==0 else f'L{n}'

