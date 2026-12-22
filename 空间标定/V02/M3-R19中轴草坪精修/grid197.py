from context197 import *
from PIL import Image,ImageDraw,ImageFont
legend=read(tmp197/'legend.json');trees=np.load(tmp197/'trees.npy');rts=routes()
pic=Image.new('RGB',(1600,3*438),'#20252C')
inv=read(tmp197/'inventory.json')
def draw(k,u,v):
 a=np.load(tmp197/(k+'.npy'));n,(xmin,ymin,xmax,ymax)=sites[k];o,M=frame(k)
 step=a[1,0]-a[0,0];sz=min(379/(xmax-xmin),405/(ymax-ymin))
 def proj(x,y):return [int(12+(x-xmin)*sz),int(420-(y-ymin)*sz)]
 g=Image.new('RGB',(400,438),'#20252C');p=ImageDraw.Draw(g)
 for x,y,z,i in a:
    l=legend[int(i)];color='#476249' if l.startswith('soil')else '#ACA998' if l.startswith('road')else '#484739'if z>0 else '#282834'
    p.rectangle([*proj(x,y+step),*proj(x+step,y)],color)
 for r in rts:
    t=(np.array(r['pts'])[:,:2]-o)@M.T
    p.line([proj(*q)for q in t],'#ff4b26',2)
 for arr,c in [(trees[:,:2],'#374F34'),(np.array([[(b[0]+b[3])/2,(b[1]+b[4])/2] for name,_,i,b,h in inv if not i]),'#FFBC47')]:
    t=(arr-o)@M.T
    for q in t[(t[:,0]>xmin)&(t[:,0]<xmax)&(t[:,1]>ymin)&(t[:,1]<ymax)]:
        x,y=proj(*q);p.ellipse([x-2,y-2,x+2,y+2],c)
 grid=2 if n else 5
 for x in range(xmin,xmax):
    if x%grid:continue
    i,_=proj(x,ymin);p.text((i,427),str(x),'white',anchor='mm')
    for y in range(ymin,ymax):
        if y%grid:continue
        _,j=proj(x,y);p.text((9,j),str(y),'white',anchor='mm');p.line((i-2,j,i+2,j),'#cde4c4',1);p.line((i,j-2,i,j+2),'#cde4c4',1)
 p.text((12,4),k,'white');pic.paste(g,(u,v))
for i,k in enumerate(sites):draw(k,i%4*400,(i//4)*438)
pic.save(tmp197/'map.png')
