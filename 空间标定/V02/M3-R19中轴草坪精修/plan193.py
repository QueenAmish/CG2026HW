from measure193 import *
import shapely as sh
from shapely.geometry import box,Polygon,Point,LineString
from shapely.ops import unary_union
groundids=[22,24,26,29,31]
def pts():
 v=read(cache/'plants.json')
 return np.array([q for tag,t,o,keep,attrs in v if t for q,j in zip(o,keep) if j]+[q['base']for q in read(QA/'R192/树干与次枝对应.json').values()])
plots={
 '136':(-120,-90,-53,-30),'135':(-103,-231,-14,-152),'139':(133,-68,202,-7),'091':(124,-125,195,-75),
 '004':(75,-15,159,55),'003':(138,-22,213,39),'288w':(112,37,194,110),'288e':(235,53,286,130),
 '067':(-122,-44,-9,15),'007':(-24,92,62,155),'096':(56,-154,113,-100),'043':(82,67,169,139)}
def draw(keys,fn):
 import matplotlib.pyplot as plt
 from matplotlib.collections import PolyCollection
 from matplotlib.patches import Polygon as Patch
 fig,axes=plt.subplots(2,3,figsize=(16,10),dpi=85)
 trees=pts()
 for ax,k in zip(axes.ravel(),keys):
    a,b,c,d=plots[k]
    palette=['#86a86b','#b4be72','#707573','#d69368','#91b699','#c6a98a','#d7ac9d','#79a8be','#b8ce7b','#9e9ca2','#dca077','#bee8d4','#eccfc5','#c6cea1','#c1c83c','#aeb7dc','#e6d98e','#66b18a','#c98476','#618764','#ded6c6','#a0a082','#98ba7e','#94b89c']
    v,i,j,f=region((a,b,c,d),groups=['soil'])
    ax.add_collection(PolyCollection(v[:,:,:2],facecolors=[palette[n%len(palette)]for n in i],edgecolor='none',antialiased=False))
    q=region((a,b,c,d),groups=['road'])
    if q:ax.add_collection(PolyCollection(q[0][:,:,:2],facecolors='#eff2ed',edgecolors='none',antialiased=False))
    for n,r in ids.items():
        g=sh.geometry.shape(r['shape'])
        if g.intersects(box(a,b,c,d)):
            ax.add_patch(Patch(np.asarray(g.exterior.coords),facecolor='#795054',alpha=.85))
    for x in rec('入口首测.json').values():
        line=np.asarray([v['pt']for v in x])
        ax.plot(line[:,0],line[:,1],c='#d33228',lw=1.8)
    ax.scatter(trees[:,0],trees[:,1],s=13,c='#10372e')
    ax.set_xlim(a,c);ax.set_ylim(b,d);ax.set_aspect('equal')
    ax.set_title(k);ax.grid(alpha=.2)
 plt.tight_layout();plt.savefig(cache/fn);plt.close()
if __name__=='__main__':draw(list(plots)[:6],'south.png');draw(list(plots)[6:],'north.png')
