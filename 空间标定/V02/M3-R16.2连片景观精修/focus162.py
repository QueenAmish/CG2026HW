"""Independent image check against a fixed, asymmetric bronze silhouette in the actual foyer.
Original frame RGB values are read only. No edits to the source image sequence."""
from project162 import *
import numpy as np
from math import cos,sin,radians
from PIL import Image
from scipy.ndimage import label,binary_closing
from spool162 import locate
def projection(pts,row):
    u,v=map(radians,row[4:6]);forward=np.array([sin(u)*cos(v),cos(u)*cos(v),sin(v)])
    right=np.array([cos(u),-sin(u),0.]);up=np.cross(right,forward)
    d=pts-row[1:4];z=d@forward
    assert np.min(z)>0.
    return np.c_[d@right,-d@up]/z[:,None]*row[6]*3840./36.+[1920.,1080.]
def sample():
    r=read(WORK/'步行与踏步.json')
    k=next(key for key,v in r.items() if v[0]=='wu-memorial-bust')
    vertex=np.unique(np.load(WORK/'步行与踏步.npz')[k].reshape(-1,3),axis=0)
    cfg=read(CHECK/'镜头曲线逐帧.json');assert cfg['scene']==read(CHECK/"完整母版.json")['sha']
    rows=[]
    for index in (1,10,30,60,90,118,132,145,162,180,193,205):
        frame=locate(index);pts=projection(vertex,cfg["readings"][index-1])
        lo=pts.min(0);hi=pts.max(0)
        x,y=(lo-25).astype(int)
        with Image.open(frame) as im:
            assert im.size==(3840,2160)
            img=np.array(im.crop((x,y,int(hi[0])+26,int(hi[1])+26))).astype('f')
        R,G,B=img[:,:,:3].transpose(2,0,1)
        tone=(R>G*1.112)&(G>B*1.068)&(R-B>17)
        connected,num=label(binary_closing(tone,iterations=1))
        # The dark collar splits bronze head and jacket into separate connected components.
        # Keep substantial silhouette regions, discard text and isolated glints in the padding.
        sizes=np.bincount(connected.ravel());accepted=sizes>np.count_nonzero(tone)*.004
        # The crop has a 25 pixel guard. A warm-tinted door jamb connected to the
        # outer edge is background, unlike the enclosed desk sculpture.
        accepted[np.unique(np.r_[connected[:2,:].ravel(),connected[-2:,:].ravel(),connected[:,:2].ravel(),connected[:,-2:].ravel()])]=False
        accepted[0]=False
        yy,xx=np.where(accepted[connected])
        a=np.r_[xx.min()+x,yy.min()+y,xx.max()+x,yy.max()+y]
        expected=np.r_[lo,hi];e=a-expected
        rows.append(dict(frame=index,expected=expected,measured=a,err=e,mask_pixels=len(xx),sha=digest(frame)))
    errors=np.abs(np.stack([row['err'] for row in rows]));m=np.stack([row['measured'] for row in rows])
    result=dict(scene=cfg['scene'],owner='wu-memorial-bust',capture=read(CHECK/'样板初稿.json')['sha'],
        method='Compare the projected bounds from the actual saved lens and pose to enclosed bronze regions in a 25 px guarded crop. Keep head and jacket components over 0.4% of detected bronze pixels and exclude background clipped by the crop. This tests framing and motion.',
        vertices=len(vertex),rows=rows,pixel_mean_abs=errors.mean(),pixel_max_abs=errors.max(),
        observed_widths=(m[:,2]-m[:,0]),passed=bool(np.mean(errors)<4. and np.max(errors)<20.))
    write(CHECK/'漫游实像控制核对.json',result)
    print("motion witness",result['passed'],result['observed_widths'],result['pixel_mean_abs'],result['pixel_max_abs'])
if __name__=="__main__":sample()
