from site286 import *
from edition26base import *
from shapely.affinity import rotate
from math import tau,sin,cos
rs,cp,buildings,squares=shapes()
def base(k):return sh.from_wkb((DATA/(k+'.wkb')).read_bytes())
hard=base('hard');soft=base('soft');pond=base('lake')
# CAD red and black lines are made explicit here, including the transverse plane at 30.45.
def lane(line,w):return LineString(line).buffer(w/2,quad_segs=16,cap_style=2,join_style=1)
def ring(p,r):return p.buffer(r,quad_segs=72)
def near(x,y,z,distance):
 return np.exp(-.5*((x-z[0])**2+(y-z[1])**2)/(distance**2))
def toe(r):
 d=np.array(r['direction']);p=np.array(r['toe']);axis=np.array([d[1],-d[0]])
 return LineString([p+axis*r['width']*.5,p-axis*r['width']*.5])
# Drain lip, stone approach, sandstone in the courtyard and the north service turning area.
def footprints():
 # Photographed forecourt has a broad paved apron and a tree line beside the street.
 forecourt=Polygon([(-21,65.2),(-6.8,65.2),(-3.55,62.22),(17.433,62.24),(20.891,67.55),(56.69,69.12),(62.26,75.4),(62.26,87.76),(-19.,89.17)])
 forecourt=forecourt.buffer(1.28,quad_segs=12).buffer(-1.28,quad_segs=12)
 # Bands meet the first risers, without extending the path through the walls.
 foot=union([lane([(-23,19.34),(.34,19.34)],4.61),lane([(14.6,-.5),(14.6,-10.6)],5.21),lane([(53.2,-8.4),(53.2,2.7),(56.54,5.8),(56.54,10.2)],4.29),
    lane([(-2.36, -1.78),(44.9,-1.78),(53.25,-1.55),(61.,2.4),(73.81,2.4),(79.74,-3.15)],2.32),
    lane([(-2.29,-2.91),(-2.29,56.05),(2.03,59.85),(13.57,59.85),(15.66,64.91)],2.73),
    lane([(16.16,60.73),(16.16,65.32)],2.91),lane([(12.32,59.219),(22.1,59.219)],3.51),lane([(21.2,74.37),(12.27,71.49),(-3.9,71.49),(-21.,73.53)],3.63),
    lane([(56.77,75.56),(61.81,71.52),(61.81,68.58),(61.81,42.01),(55.09,36.77)],3.34),
    lane([(51.12,26.96),(51.12,36.32),(62.638,36.32),(74.,35.11),(78.16,31.87),(78.16,10.27),(73.81,2.4)],3.66),
    lane([(40.,70.81),(40.,86.58)],9.4),
    # The west sidewalk follows the lake avenue rather than crossing the waterfront.
    lane([(-17.72,-11.),(-17.09,16.),(-17.16,34.09),(-17.21,61.12),(-14.6,69.15)],2.5)])
 # The inner lagoon and its annular seat are offset to the west of the lecture wings.
 square=union([ring(cp,7.58),lane([(14.12,28.45),(22.06,28.45)],4.51),lane([(29.79,12.19),(29.79,24.51)],4.33),
    lane([(38.33,24.84),(33.661,24.84),(31.531,25.97)],3.73),lane([(39.985,44.98),(39.985,36.61),(51.12,36.32)],5.36),
    lane([(32.24,33.484),(36.81,36.77),(43.04,36.77)],3.29),
    lane([(17.26,27.09),(17.26,39.2),(20.2,41.7),(40.18,41.7)],2.501),
    lane([(24.321,36.41),(24.321,41.6)],1.73),
    lane([(33.883,24.3),(33.883,32.361),(39.81,36.52)],2.011),
    lane([(29.48,17.1),(34.31,17.1),(35.81,20.03),(36.123,25.083)],1.659)])
 # Extend stable landings laterally before cap stones and lower taper.
 for r in rs.values():
    d=np.array(r['direction'])
    p=np.array(r['toe']);w=r['width']
    patch=lane([p-d*.213,p+d*1.72],w+.582)
    if 15<=p[0]<=54 and 11<p[1]<50:square=square.union(patch)
    else:foot=foot.union(patch)
 keep=union([buildings,*squares,ring(cp,4.436)]).buffer(.00065,join_style=2)
 forecourt=forecourt.difference(union([box(5.,65.5,10.6,70.5).buffer(.9),box(1.28,77.33,5.82,82.1).buffer(.83),box(23.4,84.2,28.27,89.7).buffer(.97),box(52.8,81.6,56.,89.21).buffer(1.16)]))
 raw=union([forecourt,square,foot]).buffer(.411,quad_segs=6).buffer(-.411,quad_segs=6)
 total=raw.difference(keep).intersection(soft).difference(hard.buffer(.00062)).difference(pond.buffer(.37))
 trees=[];moved=[];isles=[]
 for j,t in enumerate(data['points']):
    if t['role']!='tree_point_instances':continue
    for n,pos in enumerate(tod(t['v'])):
        x,y=pos
        if not -25<x<84 or not -14<y<100:continue
        tree=Point(x,y)
        if not total.buffer(.661).contains(tree):continue
        row=dict(key=t['k'],name=t['n'],index=t['idx'][n],lib=t['lib'],xy=pos.tolist(),pos=t['v'][n])
        if min(toe(r).distance(tree)for r in rs.values())<1.22 or (34.<x<46. and 72<y<84)or (52.<x<58.6 and -6<y<0):
            moved.append(row);continue
        trees.append(row)
        isles.append(ring(tree,1.02 if y>73 else .78))
 # Preserve mature street trees in real circular wells.
 zone=total.difference(union(isles))
 zone=union([z for z in sh.get_parts(sh.make_valid(zone))if z.area>.10])
 return zone,forecourt,square,trees,moved,isles
def design():
 zone,fore,sq,trees,moved,isles=footprints()
 # One through route per entrance, checked on the saved model.
 for k,r in rs.items():
    d=np.array(r['direction']);n=np.array([d[1],-d[0]])
    a=np.array(r['toe'])
    for q in [-.45,0,.45]:
        u=a+np.outer(np.linspace(.03,1.42,51),d)+r['width']*q*n
        if not sh.contains_xy(zone,*u.T).all():print('bad',k,q,np.sum(~sh.contains_xy(zone,*u.T)),flush=True)
 print('hard',round(zone.area),'isles',len(trees),'avoid',len(moved),[a['name']for a in moved])
 write(CHECK/'树池与入口.json',dict(keep=trees,retire=moved))
 for key,t in [('zone',zone),('north',fore),('court',sq),('closed',union([buildings,*squares])),('circle',ring(cp,4.44))]:
    (DATA/(key+'.wkb')).write_bytes(sh.to_wkb(t))
 fig,ax=plt.subplots(1,1,figsize=(9,8))
 def fill(poly,c,other='#b4c8a6'):
    for p in sh.get_parts(poly):
        if p.geom_type!='Polygon':continue
        ax.fill(*p.exterior.xy,color=c)
        for a in p.interiors:ax.fill(*a.xy,color=other)
 ax.set_facecolor('#b4c8a6');fill(hard,'#92988d');fill(pond,'#639bb2')
 fill(zone,'#e9dfc5');fill(buildings,'#7c6051');fill(ring(cp,4.4),'#669491')
 for r in squares:fill(r,'#b59772')
 for i in trees:ax.scatter(*i['xy'],s=13,color='#143d31')
 for i in moved:ax.scatter(*i['xy'],s=17,color='#8b3429',marker='x')
 ax.set_aspect('equal');ax.axis([-26,93,-15,98]);plt.tight_layout();plt.savefig(PICS/'院落平面.png',dpi=105)
if __name__=='__main__':design()
