from eastgrade27 import *
import shapely as sh
from shapely.geometry import Point,Polygon,LineString
rsite=read(retail/'site_grade.json')
bank=np.asarray(rsite['front_southward_axis_world_xy'])
wall=np.asarray(rsite['front_inward_axis_world_xy'])
origin=np.asarray(read(retail/'model.json')['geometry']['frozen_polygon'][0])
def loc(s,d):return origin+s*bank+d*wall
def boxuv(a,b,c,d):return Polygon([loc(a,c),loc(b,c),loc(b,d),loc(a,d)])
def togrid(x):return (np.asarray(x)-origin)@np.stack([bank,wall]).T
def cliptri(i,g):
 d=np.load(TEMP/f'surf{i}.npz');t=d['t'].astype(float)
 p=sh.polygons(t[:,:,:2]);ix=np.flatnonzero(sh.intersects(p,g))
 return t[ix],p[ix],d['mi'][ix]
stud=boxuv(-14.,73.,-9.5,1.)
dirt,ps,mcode=cliptri(61,stud)
asphalt,sa,acol=cliptri(62,stud)
kerb,kp,km=cliptri(91,stud)
road_surface=sh.union_all(sa[acol==3]).buffer(.00012,join_style='mitre').buffer(-.00012,join_style='mitre')
support=sh.union_all(ps).buffer(.00012,join_style='mitre').buffer(-.00012,join_style='mitre')
def segment(a):
 line=LineString([loc(a,-10.8),loc(a,2.8)])
 print(a,[np.round(togrid(sh.get_coordinates(g.intersection(line)))[:,1][[0,-1]],2)if g.intersects(line)else [] for g in [support,road_surface,sh.union_all(kp)]])
if __name__=='__main__':
 print('surfs',len(ps),len(sa),len(kp),set(acol),set(mcode),len(rsite['entry_aprons']))
 for a in [-3.,0.,14.,26.,37.,47.,56.,64.,67.]:segment(a)
