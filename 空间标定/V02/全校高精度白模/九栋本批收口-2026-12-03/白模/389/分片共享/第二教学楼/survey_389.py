"""Metric survey frame and display constraints for OSM relation 4003341."""

from math import atan2, cos, sin


ORIGIN = (167.38,425.0)
ANGLE = atan2(-8.878,50.491)
GROUND = 8.30
RISE = 3.54
COURT_GRADE = 7.42
APPROACH_X = 48.0
APPROACH_EXTERNAL_Y = .50
OUTDOOR_STAIR_Y = 9.0
SOUTH_BASE = 7.31
COURT = (36.40,28.00,59.38,49.30)

# Orthogonal wall-foot display of the frozen outline in this local frame.
OUTLINE = [
    (25.83,21.25),(25.83,49.30),(19.95,49.30),(19.95,54.74),
    (16.57,54.74),(16.57,63.72),(19.95,63.72),(19.95,65.08),
    (71.22,65.08),(71.22,28.30),(72.54,28.30),(72.54,12.48),
    (33.77,12.48),(33.77,5.91),(2.65,5.91),(2.65,6.83),
    (-1.26,6.83),(-1.26,15.51),(2.55,15.51),(2.55,21.25),(25.83,21.25),
]


class Frame:
    long = (cos(ANGLE),sin(ANGLE))
    trans = (-sin(ANGLE),cos(ANGLE))

    def xy(self,u,v):
        return (ORIGIN[0]+self.long[0]*u+self.trans[0]*v, ORIGIN[1]+self.long[1]*u+self.trans[1]*v)

    def xyz(self, location):
        return (*self.xy(*location[:2]),location[2])

    def uv(self,x,y):
        dx,dy=x-ORIGIN[0],y-ORIGIN[1]
        return dx*self.long[0]+dy*self.long[1],dx*self.trans[0]+dy*self.trans[1]


def outline_geo(frame):
    a,b,c,d=COURT
    court=[(a,b),(c,b),(c,d),(a,d),(a,b)]
    return {"type":"Polygon","coordinates":[[frame.xy(*p) for p in ring] for ring in (OUTLINE,court)]}
