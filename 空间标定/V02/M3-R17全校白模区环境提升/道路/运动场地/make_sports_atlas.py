"""Rasterize surveyed surface zones in V01 metres. Physical line meshes are independent."""

import math
import numpy as np
from PIL import Image,ImageDraw
from shapely.geometry import shape

from sports_common import HERE, PLAN, put, read, sha
from survey_sports import polygons


PITCH=.30
COLOR=HERE/"运动场地表颜色.png"
FINISH=HERE/"运动场地表粗糙与磨损.png"
ATLAS=HERE/"运动场地表图例.json"

# Color values are sRGB photo estimates. Finish channels contain linear roughness, grain and wear.
SURFACES={
    "default":((131,126,111),.76,.60),
    "east_turf":((111,128,74),.90,.95),
    "west_turf":((99,128,64),.91,.97),
    "east_track":((146,78,67),.72,.79),
    "west_track":((147,80,68),.77,.78),
    "red_apron":((127,76,67),.79,.79),
    "track_verge":((103,124,67),.86,.86),
    "stadium_apron":((141,135,116),.80,.61),
    "tennis_border":((135,81,75),.73,.51),
    "tennis_play":((96,116,91),.67,.50),
    "court_border":((122,81,71),.75,.52),
    "basket_play":((84,118,102),.69,.48),
    "basket_play_faded":((98,119,101),.74,.52),
    "basket_key":((140,91,77),.72,.51),
    "volley_sand_finish":((171,143,101),.78,.62),
    "volley_green_border":((93,113,91),.72,.54),
    "volley_play":((99,120,98),.70,.56),
    "former_pool_dry":((146,135,116),.85,.72)
}


def as_index(x,y,x0,y1):
    return ((x-x0)/PITCH,(y1-y)/PITCH)


def value_noise(x,y,scale,salt):
    ux,uy=x/scale,y/scale
    gx,gy=np.floor(ux),np.floor(uy)
    tx,ty=ux-gx,uy-gy
    tx,ty=tx*tx*(3-2*tx),ty*ty*(3-2*ty)
    gx,gy=gx.astype("int64"),gy.astype("int64")
    def grid(i,j):
        key=(i*151163+ j*459767 + salt*184613).astype("uint32")
        key^=key>>np.uint32(16)
        key*=np.uint32(0x7FEB352D)
        key^=key>>np.uint32(15)
        key*=np.uint32(0x846CA68B)
        key^=key>>np.uint32(16)
        return (key/4294967295.)*2-1
    a,b=grid(gx,gy),grid(gx+1,gy)
    c,d=grid(gx,gy+1),grid(gx+1,gy+1)
    return (a+(b-a)*tx)*(1-ty)+(c+(d-c)*tx)*ty


def shade_zone(zone,geom,rgb,params,extent):
    x0,y0,x1,y1=extent
    a,b,c,d=geom.bounds
    p,q=as_index(a,d,x0,y1)
    r,s=as_index(c,b,x0,y1)
    left,top=int(math.floor(p))-1,int(math.floor(q))-1
    right,bottom=int(math.ceil(r))+2,int(math.ceil(s))+2
    if min(left,top)<0 or right>=rgb.shape[1] or bottom>=rgb.shape[0]:
        raise ValueError("运动场像素跨出已核图幅")
    crop=Image.new("L",(right-left,bottom-top))
    draw=ImageDraw.Draw(crop)
    def pixels(coords):
        return [(px-left,py-top) for px,py in [as_index(x,y,x0,y1) for x,y in coords]]
    for poly in polygons(geom):
        draw.polygon(pixels(poly.exterior.coords),fill=255)
        for hole in poly.interiors:
            draw.polygon(pixels(hole.coords),fill=0)
    mask=np.asarray(crop)>0
    xx=x0+(left+.5+np.arange(right-left)[None,:])*PITCH
    yy=y1-(top+.5+np.arange(bottom-top)[:,None])*PITCH
    finish=zone["finish"]
    base,rough,micro=SURFACES[finish]
    c0=geom.centroid
    x,y=xx-c0.x,yy-c0.y
    bx,by=zone.get("axis",(1.,0.))
    u=x*bx+y*by
    v=-x*by+y*bx
    variation=(.31*value_noise(xx,yy,14.,121)+.47*value_noise(xx,yy,4.3,559)
               +.22*value_noise(xx,yy,1.5,899))
    worn=np.clip((variation+.15)*.28,0,.50)
    stains=value_noise(xx,yy,.89,303)*1.7
    striped=0.0
    if "turf" in finish:
        phase=(u/5.7 if finish=="west_turf" else u/6.8)+.11
        striped=np.tanh(np.cos(phase*np.pi)*3)*(5.8 if finish=="west_turf" else 1.22)
        goal=np.exp(-((np.abs(u)-min(45.,max(abs(a-c0.x),abs(d-c0.y))))/6.2)**2-(v/9.0)**2)
        worn=np.clip(.09+.38*np.maximum(variation+.18,0)+.24*goal,0,.58)
    elif finish.startswith("tennis"):
        worn=np.clip(worn+.33*np.exp(-((np.abs(u)-10.8)/1.58)**2-(v/4.2)**2),0,.65)
    elif finish.startswith("basket"):
        worn=np.clip(worn+.3*np.exp(-((np.abs(u)-10.1)/2.3)**2-(v/2.8)**2),0,.62)
    elif "track" in finish and finish!="track_verge":
        worn=np.clip(worn+.10+.15*np.exp(-((x-y*.13)/18.8)**2),0,.51)
    if finish=="former_pool_dry":
        worn=np.clip(worn+.10*np.sin((u-v*.39)*1.5)**2,0,.53)
    warm=np.array([19.,12.,5.]) if "turf" in finish else np.array([16.,12.,9.])
    brightness=(5.7 if "turf" in finish else 3.7)*variation+stains+striped
    color=np.array(base,dtype=float)[None,None,:]+brightness[:,:,None]+worn[:,:,None]*warm[None,None,:]
    rough_map=np.clip(rough+.038*variation+.046*worn,0,1)
    data=np.stack([rough_map,np.full_like(rough_map,micro),worn],axis=-1)
    rgb[top:bottom,left:right][mask]=np.rint(np.clip(color,0,255))[mask].astype("uint8")
    params[top:bottom,left:right][mask]=np.rint(data*255)[mask].astype("uint8")


def main():
    plan=read(PLAN)
    zones=[(z,shape(z["geometry"])) for z in plan["zones"]]
    x0=math.floor(min(g.bounds[0] for _,g in zones)-5)
    y0=math.floor(min(g.bounds[1] for _,g in zones)-5)
    width=math.ceil((max(g.bounds[2] for _,g in zones)+5-x0)/PITCH)
    height=math.ceil((max(g.bounds[3] for _,g in zones)+5-y0)/PITCH)
    extent=x0,y0,x0+width*PITCH,y0+height*PITCH
    pixels=np.broadcast_to(SURFACES["default"][0],(height,width,3)).astype("uint8").copy()
    finish=np.empty_like(pixels)
    finish[:]=[round(v*255) for v in (*SURFACES["default"][1:],.12)]
    for zone,geom in zones:
        shade_zone(zone,geom,pixels,finish,extent)
    Image.fromarray(pixels,"RGB").save(COLOR,optimize=True)
    Image.fromarray(finish,"RGB").save(FINISH,optimize=True)
    put(ATLAS,{"srs":"V01 EPSG:32649 东X 北Y 米","extent_xy":extent,"texel_m":PITCH,
               "width":width,"height":height,"rasters":{COLOR.name:sha(COLOR),FINISH.name:sha(FINISH)},
               "legend":SURFACES,"channels":["roughness","grain_weight","visible_wear"]})
    print("SPORTS_ATLAS",width,height,COLOR.stat().st_size,FINISH.stat().st_size,flush=True)


if __name__=="__main__":
    main()
