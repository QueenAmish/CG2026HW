from grades25 import *
from edition26base import *
from scipy.spatial import cKDTree
from matplotlib import pyplot as plt
import math
site=floor25()
heights=triindex(site)
hards=surface(37);west=outline(hards);east=outline(surface(43))
def orient25(code,points,to_world):
 o=np.array(contacts[code][0]['center_xy']);basis=np.array(contacts[code][0]['basis_uv'])
 return np.array(points)[...,:2]@basis+o if to_world else (np.array(points)[...,:2]-o)@basis.T
def outdoor():
 ref=read(REPORT/'门前五路.json')
 base=union([west,east,*[sh.from_wkt(d['site'])for d in ref]])
 fixed=base.union(union([protected25(k)for k in CODES]))
 (DATA/'oldlane.wkb').write_bytes(sh.to_wkb(fixed))
 fig,axes0=plt.subplots(2,figsize=(7,8))
 for ax,code in zip(axes0,CODES):
    area=sh.transform(fixed,lambda q:orient25(code,q,False)).intersection(box(-35,-17,35,26))
    ax.set_facecolor('#beccae')
    for p in polygons(area):ax.fill(*p.exterior.xy,color='#999199');[ax.fill(*r.xy,color='#beccae')for r in p.interiors]
    for j,row in enumerate(data['points']):
        xy=orient25(code,np.array(row['v']),False)
        if row['role']=='tree_point_instances':ax.scatter(*xy.T,s=23,c='#2c5e36')
    for p in polygons(orient_shape(code,protected25(code))):ax.fill(*p.exterior.xy,color='#a36949')
    ax.axis([-35,35,-16,29]);ax.grid(alpha=.33);ax.set_aspect('equal')
 fig.tight_layout();plt.savefig(PICS/'两堂原树与道路.png',dpi=100)
def orient_shape(k,p):return sh.transform(p,lambda q:orient25(k,q,False))
if __name__=='__main__':outdoor()
