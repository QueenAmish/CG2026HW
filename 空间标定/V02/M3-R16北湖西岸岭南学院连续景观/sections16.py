"""Compare exported pre/post terrain, published walking surface checks and tree silhouettes in local metres."""
import numpy as np
from project_r16 import *
from survey_r16 import Mesh
from walk_map16 import font,PAPER,INK,SUB,DARK,OCHRE,BLUE,OLD
from PIL import Image,ImageDraw
from math import cos,sin,radians
def carrier(p):
    with np.load(WORK/p) as d:
        return Mesh(np.vstack([d[k] for k in ("a08","a09","a10","a11","a12","a13","a14")]))
def make():
    c=Image.new("RGB",(1750,1440),PAPER);a=ImageDraw.Draw(c)
    def text(x,y,label,size,b=False,col=INK,anchor="la"):
        a.text((x,y),label,font=font(size,b),fill=col,anchor=anchor)
    text(55,34,"墙脚外的地面  /  双侧剖面复查",42,True)
    text(58,103,"沿院落实际坐标，从单栋白模自带场地向外采样。横轴为剖面距离，纵轴为项目显示高程。",22,False,SUB)
    before=carrier("衔接支承.npz");after=carrier("西缘支承.npz")
    q=read(REVIEW/"外缘重开复验.json")["pairs"]
    rows=[("a09","伍沾德堂东侧",[99.21,478.0],[.9756,-.2197],9.4),
          ("a09","伍沾德堂南侧",[78.458,448.58],[-.2197,-.9756],10.8),
          ("a10","丰盛堂东侧",[53.69,458.27],[.980,-.198],6.4)]
    data=[]
    for j,(k,title,p,u,extent) in enumerate(rows):
        d=np.linspace(0,extent,1+round(extent/.018))
        xy=np.array(p)+d[:,None]*u
        b,_=before.sample(xy);f,_=after.sample(xy)
        good=np.isfinite(f)&np.isfinite(b);d=d[good];b=b[good];f=f[good]
        data.append({"at":title,"from":p,"dx_dy":u,"s":d,"original":b,"adjusted":f})
        top=171+405*j;low=top+309
        lo=np.floor((min(b.min(),f.min())-.1)*2)/2
        hi=np.ceil((max(b.max(),f.max())+.1)*2)/2
        text(58,top,title,27,True)
        text(1676,top+2,"场地边界最大差   %.3f m   →   %.3f m"%(q[k]["prior_max_m"],q[k]["now_max_m"]),22,False,SUB,"ra")
        for v in np.linspace(lo,hi,5):
            yy=low-(v-lo)/(hi-lo)*234
            text(152,yy,"%.2f m"%v,19,False,SUB,"rm")
            a.line((167,yy,1662,yy),fill="#CFD6CC",width=2)
        x=167+d/extent*(1662-167)
        for series,color in ((b,OCHRE),(f,DARK)):
            y=low-(series-lo)/(hi-lo)*234
            for i in range(len(y)-1):
                if series is b and i%11<4 and abs(y[i]-y[i+1])<24:continue
                a.line((x[i],y[i],x[i+1],y[i+1]),fill=color,width=5)
        for v in np.linspace(0,extent,6):
            text(167+v/extent*(1662-167),low+13,"%.2f m"%v,18,False,SUB,"ma")
    text(62,1374,"—  调坡后",23,True,DARK);text(252,1374,"– –  调坡前",23,True,OCHRE)
    text(1664,1374,"显示地表的几何高差。不能据此推导现场土方或实测标高。",21,False,SUB,"ra")
    c.save(PREVIEW/"导览/三处外墙接地剖面.png")
    write(REVIEW/"墙边外向剖面回读.json",{"source_data":[digest(WORK/f) for f in ("衔接支承.npz","西缘支承.npz")],"sections":data})
if __name__=="__main__":make()
