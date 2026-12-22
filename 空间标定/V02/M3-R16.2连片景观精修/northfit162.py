"""Project the inherited lake perimeter into the actual received F01 view.
Quantities are photo-alignment residuals in the 1000 by 667 reference raster."""
from project162 import *
import numpy as np
from shapely.geometry import LineString,Polygon,box
def run():
    view=read(VIS/'定稿首组/出图记录.json')["views"]["F01"]
    old=read(R152/'场地数据/校方北湖照片机位.json')
    M=np.asarray(view['view']).reshape(4,4)
    p=next(r for r in read(WORK/'地表索引.json') if r['key']=='R15/CONTEXT/NORTH-LAKE')
    tri=np.load(WORK/'场地.npz')[p['token']]
    z=tri[:,:,2].max()
    t=tri[tri[:,:,2].min(1)>z-.0001]
    verts,inv=np.unique(t.reshape(-1,3),axis=0,return_inverse=True)
    ids=inv.reshape(-1,3)
    edges=np.stack((ids,np.roll(ids,-1,axis=1)),axis=2).reshape(-1,2)
    e,n=np.unique(np.sort(edges,1),axis=0,return_counts=True)
    rim=e[n==1]
    fx=view['lens']*1000/36.
    controls=np.vstack(old["water_edge_input_px"])
    cam=(verts-M[:3,3])@M[:3,:3];uv=np.c_[cam[:,0],-cam[:,1]]*fx/(-cam[:,2,None])+[500,333.5]
    readings=[]
    for x,y in controls:
        crossings=[]
        for i,j in rim:
            if min(-cam[i,2],-cam[j,2])<.05:continue
            u0,v0=uv[i];u1,v1=uv[j]
            if min(u0,u1)<=x<=max(u0,u1) and abs(u1-u0)>1e-8:
                crossings.append(v0+(v1-v0)*(x-u0)/(u1-u0))
        assert crossings
        top=min(crossings);readings.append([float(x),float(y),float(top),float(top-y)])
    err=np.asarray(readings)[:,3]
    out=dict(camera='F01',normalization=[1000,667],master=read(CHECK/'完整母版.json')['sha'],reference_sha=digest(R151/'工作/影像/管院校园风光_北门与北湖.jpg'),
      fitting_source=digest(R152/'场地数据/校方北湖照片机位.json'),eye_shift_m=float(np.linalg.norm(M[:3,3]-old["eye_xyz"])),lens_diff_mm=view['lens']-old['lens_36mm_sensor_mm'],
      top_rim_segments=len(rim),control_x_y_predicted_y_error=readings,rmse_px=float(np.sqrt((err*err).mean())),max_abs_px=float(abs(err).max()),
      status="photo_estimated. Same horizontal field of view with image plane evaluated at the original reference size. Not a site position survey.")
    write(CHECK/'北湖同向重投影.json',out);print(out['top_rim_segments'],out['rmse_px'],out['eye_shift_m'],out['lens_diff_mm'])
if __name__=='__main__':run()
