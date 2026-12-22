from basis23 import *
from matplotlib import pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Polygon as Patch
from ecology21 import roots
def draw(which):
 h=which=='hall';eastclip=which=='east'
 bounds=(-33,-13,33,52)if h else (545,195,700,344)if eastclip else (-100,-55,331,308)
 window=toworld(box(*bounds))if h else box(*bounds)
 def convert(pts):return local(pts)if h else pts[...,:2]
 fig,ax=plt.subplots(figsize=(9,8.8));ax.set_facecolor('#ece9e2')
 for j,q in enumerate(F):
    k=q['key']
    if not k.startswith(('CAMPUS/TERRAIN/','CAMPUS/PAVE','CAMPUS/R06','R18/NETWORK/LINK'))or not box(*q['lo'][:2],*q['hi'][:2]).intersects(window):continue
    t,m=mesh(j);cc=convert(t)
    for u,s in enumerate(q['slots']):
        p=cc[m==u]
        if not len(p):continue
        if k.startswith('CAMPUS/TERRAIN/') and k.endswith('/0'):
            tone='#b1d593'if '土草' in s else '#b8b5a9' if grayname(s)else '#dfad63';layer=1
        elif k.endswith('/3'):tone='#b87d66';layer=2
        else:tone='#496775' if k.startswith('CAMPUS/TERRAIN')else '#1c9ab8' if 'PAVE'in k else '#b74535'if 'R06'in k else '#9167bd';layer=2 if k.startswith('CAMPUS/TERRAIN') else 4
        ax.add_collection(PolyCollection(p,facecolors=tone,edgecolors='none',antialiased=False,zorder=layer))
 for q in GIS['mass_outlines']:
    p=shape(q['shape'])
    if not p.intersects(window):continue
    for b in sh.get_parts(p):
        ax.add_patch(Patch(convert(np.array(b.exterior.coords)),facecolor='#574e46',zorder=5))
    x,y=convert(np.array(p.centroid.coords[0]));ax.text(x,y,q['part_id'][-3:],color='white',size=8,va='center',ha='center',zorder=6,clip_on=True)
 for n,_,_,p,w in routes():
    k=LineString(p)
    if not k.intersects(window):continue
    a=convert(p);ax.plot(a[:,0],a[:,1],color='#fcfbdd',lw=.95,zorder=7)
    for z in (a[0],a[-1]):ax.scatter(*z,color='red',s=12,zorder=8)
 r=convert(roots());ax.scatter(r[:,0],r[:,1],color='#225329',s=8 if not h else 24,alpha=.9,zorder=10)
 ax.set_aspect('equal');ax.set_xlim(bounds[0],bounds[2]);ax.set_ylim(bounds[1],bounds[3]);ax.grid(True,alpha=.25,ls=':')
 fig.savefig(WORK/(which+'.png'),dpi=107,bbox_inches='tight');plt.close(fig)
if __name__=='__main__':
 for s in sys.argv[1:]:draw(s)
