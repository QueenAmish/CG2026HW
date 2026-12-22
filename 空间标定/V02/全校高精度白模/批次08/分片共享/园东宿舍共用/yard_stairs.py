"""North-wing return stairs adapted from the batch-07 campus walk meshes."""

import math
from white_mesh import Geometry


class WingStair:
    def __init__(self,x,wall):
        self.x=x
        self.portal=wall
        self.start=wall+.965
        self.turn=wall+4.364
        self.end=wall+5.694
        self.left=x-.660
        self.right=x+.660

    @property
    def hole(self):
        return self.x-1.298,self.x+1.298,self.start,self.end

    def openings(self,z):
        return [(x-.509,x+.509,z,z+2.243) for x in (self.left,self.right)]

    def guard(self,builder,ident,z):
        left,right,start,end=self.hole
        g=Geometry()
        for a,b in [((left-.013,start+.023),(left-.013,end+.009)),
                    ((right+.013,start+.023),(right+.013,end+.009)),
                    ((left-.013,end+.009),(right+.013,end+.009))]:
            g.tube((*a,z+1.06),(*b,z+1.06),.025,12)
            n=max(2,math.ceil(math.dist(a,b)/.17))
            for i in range(n+1):
                x,y=(a[j]+(b[j]-a[j])*i/n for j in (0,1))
                g.tube((x,y,z),(x,y,z+1.06),.013)
        g.tube((self.x,start-.006,z),(self.x,start-.006,z+1.051),.023)
        builder.create(ident+"-guard",g,"railing","metal",walk="obstacle")

    def connect(self,builder,name,z,h,hall):
        tread=Geometry()
        rail=Geometry()
        n=math.ceil(h/.346)
        r=h/2/n
        w=(self.turn-self.start)/n
        low,high,_,_=self.hole
        half=z+h/2
        tread.box(low,high,self.turn,self.end,half-.180,half)
        for x in (low+.053,high-.052):
            rail.tube((x,self.turn,half+1.03),(x,self.end-.056,half+1.03),.027)
        rail.tube((low+.045,self.end-.05,half+1.03),(high-.046,self.end-.05,half+1.03),.027)
        for i in range(16):
            x=low+.052+(high-low-.104)*i/15.
            rail.tube((x,self.end-.05,half),(x,self.end-.05,half+1.024),.013)
        for (u,d,y,v) in [(self.left,1,self.start,z),(self.right,-1,self.turn,half)]:
            xl,xr=u-.610,u+.610
            for i in range(n):
                a,b=sorted((y+d*w*i,y+d*w*(i+1)))
                zs=v+(i+1)*r
                lo_a=v+(i+(d<0))*r-.210
                lo_b=v+(i+(d>0))*r-.210
                tread.push([(xl,a,lo_a),(xr,a,lo_a),(xr,b,lo_b),(xl,b,lo_b),
                            (xl,a,zs),(xr,a,zs),(xr,b,zs),(xl,b,zs)],
                           [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
            for x in (xl+.040,xr-.040):
                rail.tube((x,y,v+1.02),(x,y+d*w*n,v+r*n+1.02),.028,12)
                for i in range(n):
                    t=y+d*w*(i+.50)
                    rail.tube((x,t,v+(i+1)*r),(x,t,v+(i+.50)*r+1.02),.014)
        builder.create(name+"-actual-treads",tread,"stair","floor",walk="both")
        builder.create(name+"-handrail",rail,"railing","metal",walk="obstacle")
        path=[(self.left,hall,z),(self.left,self.start-.281,z)]
        path.extend((self.left,self.start+w*(i+.5),z+r*(i+1)) for i in range(n))
        path.extend([(self.left,self.turn+.44,half),(self.right,self.turn+.44,half)])
        path.extend((self.right,self.turn-w*(i+.5),half+r*(i+1)) for i in range(n))
        path.extend([(self.right,self.start-.281,z+h),(self.right,hall,z+h)])
        return path
