"""Visible street to west stairs of hall 389. Grade only the display surface.
The stair, two-part ramp, entrance and three landing elevations are read from the saved library.
"""
from project17 import *
import numpy as np,shapely as sh
from functools import lru_cache
from scipy.interpolate import PchipInterpolator
from shapely.geometry import Polygon
def fade(v):
    a=np.clip(v,0,1)
    return a*a*(3.-2.*a)
@lru_cache(maxsize=1)
def frame():
    f=np.load(WORK/'场地与脚点/000289.npz')['1502'].astype('d')
    origin=f[0,0,:2]
    tangent=f[0,1,:2]-origin;tangent/=np.linalg.norm(tangent)
    inward=np.array([tangent[1],-tangent[0]])
    center=np.array([origin[0],origin[1]])
    assert np.linalg.norm(center-[177.006,454.631])<.002
    assert abs(f[147,2,2]-7.02)<.001
    return center,inward,tangent
def uv(xy):
    c,i,t=frame();return (xy-c)@i,(xy-c)@t
def p(s,u):
    c,i,t=frame()
    return c+np.asarray(s)[...,None]*i+np.asarray(u)[...,None]*t
def hotel():
    d=np.load(WORK/'场地与脚点/000049.npz')['227'].reshape(-1,3).astype(float)
    up=np.array([.1627,.986674]);up/=np.linalg.norm(up)
    right=np.array([up[1],-up[0]])
    face=d[:,:2]@right
    outer=d[face>face.max()-.05,:2]
    a=outer[np.argmin(outer@up)];b=outer[np.argmax(outer@up)]
    up=(b-a)/np.linalg.norm(b-a);right=np.array([up[1],-up[0]])
    return a,b,right,up
def apron49():
    a,b,r,u=hotel()
    # From actual long-edge vertices to the west edge of the adjacent walk. A 20mm cover at each end.
    p=np.load(WORK/'北湖/源面.npz')['P02v'][:,:2]
    axis=np.array([.1829,.9831]);axis/=np.linalg.norm(axis)
    n=np.array([axis[1],-axis[0]])
    near=(p-a)@u
    sel=(near>-.04)&(near<10.83)
    strike=np.min((p[sel]-a)@n)
    off0=(strike+.025)/np.dot(n,r)
    off1=(strike-np.dot(b-a,n)+.025)/np.dot(n,r)
    assert .30<off0<.88 and .35<off1<.91,(off0,off1)
    return Polygon([a-r*.015,b-r*.015,b+r*off1,a+r*off0])
def apron389():
    # Follow the footprint of the actual accessible ramp and stair. Taper toward the street.
    ss=np.array([[-11.22,-1.83],[2.0,-1.83],[2.,1.65],[1.52,1.65],[1.52,14.98],[-1.46,14.98],[-4.9,10.3],[-8.71,6.26],[-11.26,5.18]])
    return Polygon(p(ss[:,0],ss[:,1]))
def connectors():
    return {'049':apron49(),'289':apron389()}
# Values are calibrated alongside the original fixed entrance and the long approach road.
ROAD=PchipInterpolator([-26.,-22.,-16.,-9.,-1.,3.5,10.,16.,22.,26.,31.],[9.62,9.36,8.88,7.96,7.027,6.70,5.96,5.12,4.30,4.24,4.20])
def shape_grade(xy,z):
    s,u=uv(xy)
    ok=(s>-24.35)&(s<11.9)&(u>-23.5)&(u<23.9)
    if not np.any(ok):return z
    s=s[ok];u=u[ok];z=z.copy()
    axis=ROAD(u)
    # Centre crowns to curb. Toward the stair, maintain a continuous apron to the measured mesh toe.
    axis-=.0085*np.sqrt((s+13.10-.013*u)**2+.08)
    rib=7.010+np.clip((s-.20)/1.34,0,1)*.319
    apron=axis+(rib-axis)*np.clip((s+10.92)/10.52,0,1)
    # Recess the deck by 7cm below its actual two-level lower run.
    ramp=7.02+.04405*np.clip(s+7.93,0.,9.30)-.092
    # Do not let the upper edge leak onto the lower first tread along u=0.
    rear=np.minimum(rib-.018,ramp)
    along=(1.-fade((u+2.27)/.48))*apron+fade((u+2.27)/.48)*rear
    ramp_edge=fade((s+9.18)/1.25)*(1.-fade((u+.04)/.86))*fade((u+3.85)/1.90)
    apron=apron+(along-apron)*ramp_edge
    # At the corner of the ascending steps the lower walk is continuous, not raised by the upper ramp.
    apron=np.where((u>=-.07)&(s<1.38),np.minimum(apron,rib),apron)
    # Outside the footprint the influence fades fully before the held wings and porch columns.
    back=1.-fade((s-1.65)/1.85)
    left=fade((s+24.10)/8.65)
    south_limit=-4.35-18.80*fade((-s-3.55)/8.25)
    south=fade((u-south_limit)/(2.38+5.*fade((-s-5.)/5.9)))
    north_limit=19.1+4.3*fade((-s-1.35)/9.)
    north=1.-fade((u-15.48)/(north_limit-15.48))
    # Keep the flanking planter bases at +6.97 m bearing on the existing plinth.
    planting=fade((u-15.24)/.78)*fade((s+2.60)/1.4)
    apron+=planting*(np.maximum(apron,7.043)-apron)
    weight=left*south*north*back
    z[ok]+=weight*(apron-z[ok])
    # Level landing at the low ramp start. Existing 7.020m top, approx 7mm raised joints.
    return_at=fade((s+10.84)/1.85)*fade((-s-5.90)/1.03)*fade((u+3.24)/.95)*fade((1.55-u)/.92)
    z[ok]+=return_at*(7.0084-z[ok])
    # Two existing walled planters (bottom 6.97, coping 7.59) and the
    # first floor edge at u=-10.18 are separate controls. The old padding left
    # a tooth-shaped hump higher than the coping. Keep support under every wall.
    south_garden=fade((s+11.20)/7.8)*fade((11.02-s)/2.73)*fade((-u-1.94)/1.75)*fade((u+9.34)/1.05)
    plot=7.138+.80*fade((-u-6.34)/3.41)
    z[ok]+=south_garden*(plot-z[ok])
    far_side=fade((s+2.23)/2.77)*fade((11.65-s)/2.53)*fade((u-15.54)/.61)*fade((20.04-u)/2.04)
    z[ok]+=far_side*(7.145-z[ok])
    return z
