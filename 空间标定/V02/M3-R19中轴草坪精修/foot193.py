from base193 import *
import numpy as np,shapely as sh,matplotlib.pyplot as plt
from matplotlib.patches import Polygon
def diagram(cameras=None):
 fig,ax=plt.subplots(figsize=(13.,11.5),dpi=90)
 gr=np.load(cache/'grid.npy')
 colors=np.array(['#80905d','#ddd8ca','#de6751'])
 ax.scatter(gr[:,0],gr[:,1],s=23,marker='s',c=colors[gr[:,3].astype(int)],lw=0)
 for r in read(cache/'plants.json'):
    tag,tree,v,keep,attr=r
    if tree and v:
        a=np.array(v)[np.array(keep)>0]
        ax.scatter(*a[:,:2].T,s=9,c='#17482e',lw=0)
 for r in read(qdir.parent/'R192/树干与次枝对应.json').values():ax.scatter(*r['base'][:2],s=18,c='#163023',lw=0)
 for i,r in ids.items():
    pts=np.array(r['shape']['coordinates'][0])
    ax.add_patch(Polygon(pts,color='#eead65'if i in inner else '#ab8c97'))
    ax.text(*pts.mean(0),str(i),fontsize=10)
 if cameras:
    for c in cameras:
        a=np.array(c[2][:2]);p=np.array(c[3][:2]);z=p-a
        ax.arrow(*a,*(z/np.linalg.norm(z)*13),color='navy',width=.45,head_width=3)
        ax.text(*a,c[0],fontsize=7,c='navy')
 ax.set_aspect('equal');ax.set_xlim(-178,292);ax.set_ylim(-238,187)
 ax.set_xticks(range(-160,292,20));ax.set_yticks(range(-220,185,20));ax.grid(c='#404552',alpha=.18)
 plt.tight_layout();fig.savefig(cache/('cams.png'if cameras else 'plan.png'));plt.close(fig)
if __name__=='__main__':diagram()
