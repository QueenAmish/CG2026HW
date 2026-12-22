"""120 plan registered to the frozen corners and the checked courtyard and extension."""

from math import cos, pi, sin

from frame import BuildingFrame


class SouthEntrance:
    side = 'south'
    wall = 0.

    def __init__(self, options):
        self.lateral = options['entry_u_m']

    def uv(self, u, distance):
        return (u, -distance)

    def station(self, distance):
        return self.uv(self.lateral,distance)

    def coords(self, u, v):
        return u,-v


class CourtyardFrame(BuildingFrame):
    courtyard = (7.34, 41.60, 9.84, 18.98)
    checked_addition = (31.995, 39.160, 11.412, 17.327)
    corridor_south = 7.63
    corridor_y = 8.77

    def __init__(self, outline):
        corners = outline['coordinates'][0][:-1]
        start = min(range(4),key=lambda i: corners[i][0]+corners[i][1])
        reordered = [*corners[start:],*corners[:start+1]]
        super().__init__({'type':'Polygon','coordinates':[reordered]})
        self.spine = self.depth
        self.end_bows = {name:self.bow(name) for name in ('west','east')}
        self.uv_outline = [(0.,0.),(self.length,0.),*self.end_bows['east'],(self.length,self.depth),
                           (0.,self.depth),*reversed(self.end_bows['west']),(0.,0.)]
        west,_,forward,back = self.checked_addition
        self.shaft_y = forward+1.245, back-1.25
        self.shaft_x = [(west+1.02,west+3.54),(west+3.68,west+6.20)]
        self.pits = [(a+.171,b-.171,self.shaft_y[0]+.171,self.shaft_y[1]-.17) for a,b in self.shaft_x]

    def bow(self, end):
        center = self.depth*.50
        radius = 1.91 if end == 'west' else 1.88
        origin = 0. if end == 'west' else self.length
        outward = -1.15 if end == 'west' else 1.07
        return [(origin+outward*sin(pi*i/20),center-radius*cos(pi*i/20)) for i in range(21)]

    def door(self, options):
        return SouthEntrance(options)


class WingReflection:
    """Use the same room construction with the outdoor edge on either side."""

    def __init__(self, frame, side):
        self.frame,self.north = frame,side=='north'

    def point(self, vertex):
        u,v,z = vertex
        return (u,self.frame.depth-v if self.north else v,z)

    def bounds(self, left, near, right, far):
        if self.north:
            return [left,self.frame.depth-far,right,self.frame.depth-near]
        return [left,near,right,far]


def rectangle(west, east, south, north):
    return [(west,south),(east,south),(east,north),(west,north),(west,south)]
