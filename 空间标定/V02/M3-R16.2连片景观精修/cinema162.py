"""True scene camera with constant-up gimbal and editable keys. Core coordinates are read back."""
from project162 import *
TRACK=DATA/"伍沾德堂至北湖轨迹.json"
FPS=24;COUNT=1488
def plan():
    from walk162 import controls,road,geo_data,entrance
    import numpy as np
    from scipy.interpolate import CubicSpline,PchipInterpolator
    from scipy.ndimage import gaussian_filter1d
    p=np.vstack([[92.32,466.40],[93.10,466.20],[93.94,465.82],[94.63,465.34],[95.19,464.99],controls()])
    def distances(x):
        return np.r_[0.,np.cumsum(np.linalg.norm(np.diff(x,axis=0),axis=1))]
    raw=distances(p)
    s=np.linspace(0.,raw[-1],3601)
    xy=np.array([np.interp(s,raw,y) for y in p.T]).T
    def smooth(x,sd):
        return gaussian_filter1d(x,sd/(s[1]-s[0]),axis=0,mode="nearest")
    soft=smooth(xy,1.18);hinge=((s<11.)|(s>raw[-1]-5))
    opt=smooth(xy,.28)
    blend=np.maximum(np.clip((s-raw[-1]+6.)*.36,0.,1.),np.clip((12.-s)*.34,0,1))
    xy=soft+(opt-soft)*blend[:,None]
    arc=distances(xy)
    idx=np.arange(COUNT);times=idx/FPS
    rot={'time':[0,2.4,7,11.3,14.5,18,21.3,24.5,28.5,35.5,39.7,43.2,47.8,51.,56.6,59.,62.],
       'az':[-88,-82,-77.5,-77.35,-77.25,-77.35,-77,-59,-21,8,24,39,62,48,21,12,11.35],
       'elev':[-2,-3.5,0.7,4.3,8.3,11.1,10,7,4.8,-4,-2.8,-1,-2,-3,-1,-2.4,-2.95],
       'lens':[33,32,28,25,24,24,24,25,26,26,25,24,24,26,28,32,36.35]}
    def shape(t,y):return PchipInterpolator(t,y)(times)
    # A short pause at the threshold, then a steady track and a slow arrival at the shore.
    travel=shape([0,2.4,5.2,8.,12.,17.,21.5,26.,32.,38.,43.,50.,55.,59.,62.],
                 [0.,1.22,3.63,5.87,9.70,16.62,22.36,28.1,36.98,46.,52.8,62.23,69.,arc[-1]-1.2,arc[-1]])
    travel=gaussian_filter1d(travel,.40*FPS,mode="nearest")
    assert min(np.diff(travel))>0 and travel.max()<arc[-1]+.0001
    path=CubicSpline(arc,xy,axis=0)(travel)
    g=road()
    grad=np.gradient(path,axis=0);side=np.c_[-grad[:,1],grad[:,0]]/np.linalg.norm(grad,axis=1)[:,None]
    z,who=g.eval(path)
    assert min(z)>1
    # Step edges do not induce camera shake. The camera remains supported by the measured footpath.
    h_smooth=gaussian_filter1d(z,.254*FPS)
    eyes=shape([0.,10.,16.,28.,39.,48.,56.,62.],[1.499,1.61,1.686,1.655,1.59,1.568,1.488,1.325])
    height=h_smooth+eyes
    yaw,tilt,lens=[gaussian_filter1d(shape(rot['time'],rot[a]),.50*FPS) for a in ('az','elev','lens')]
    # Test camera to both sides of the body and the three eye-level strips against actual triangles.
    pieces=geo_data()
    occupied=[key for key,t in pieces.items() if (t[:,:,2].max()>5) and not key in g.keys and not ('shore' in key.lower() or 'turf' in key.lower() or key.startswith('R11/') or key.startswith('R10.'))]
    g2=type(g)(occupied)
    st=[];bad=[]
    for margin in [-.26,-.16,0.,.16,.26]:
        sub=path+side*margin
        z2,who2=g.eval(sub)
        tip,id=g2.eval(sub,cap=height+.242,floor=height-1.07)
        st.append(dict(offset=margin,missing=int((z2<0).sum()),max_foot_cross=float(np.max(abs(z2-z))),
                         eye_intersections=int((tip>=0.).sum())))
        for i in np.where(tip>=0.)[0]:bad.append([margin,int(i+1),id[i],tip[i]])
    from collections import Counter
    data=dict(source="R16.2 saved ground, WZ-E + way/300949482/1 + way/301319409/1 + F01",raw=read(CHECK/'样板初稿.json')['sha'],
        measured='display control only',fps=FPS,N=COUNT,seconds=COUNT/FPS,length=float(np.sum(np.linalg.norm(np.diff(np.column_stack((path,height)),axis=0),axis=1))),
        minimum_eye=float(min(height-z)),maximum_eye=float(max(height-z)),speed_range=[float(v*FPS) for v in (np.diff(travel).min(),np.diff(travel).max())],peak_turn_degrees_s=float(max(abs(np.diff(yaw)))*FPS),
        strips=st,alerts=bad,owners=Counter(who))
    print({k:v for k,v in data.items() if k!='alerts'},bad[:3]);write(CHECK/"漫游路线预检.json",data)
    coords=np.c_[path,height,yaw,tilt,lens,z]
    write(TRACK,dict(fps=FPS,title="出堂看树，循路至湖",keys=["x","y","display_eye_z","bearing_E_of_N_deg","pitch_deg","mm","actual_ground_z"],N=COUNT,points=np.round(coords,7)))
    assert not bad and all(i['missing']==0 for i in st)
def camera(scene,animate=False):
    import bpy,math
    name="M162_伍沾德堂经逸仙路至北湖"
    m=bpy.data.objects.get(name)
    if not m:
        data=bpy.data.cameras.new(name)
        m=bpy.data.objects.new(name,data);scene.collection.objects.link(m)
        data.clip_start=.045;data.clip_end=2400.;data.sensor_width=36.;data.sensor_fit="HORIZONTAL"
        m["component_id"]="R162/SHOT/TRACK01";m["evidence_state"]="inferred";m['route_sha256']=digest(TRACK)
    scene.camera=m
    scene.render.fps=FPS;scene.render.fps_base=1.;scene.frame_start=1;scene.frame_end=COUNT
    if animate:
        # Sub-frame interpolation uses densely sampled, smooth track positions.
        for i,p in enumerate(read(TRACK)["points"],1):
            update(m,p)
            m.keyframe_insert('location',frame=i);m.keyframe_insert('rotation_euler',frame=i)
            m.data.keyframe_insert("lens",frame=i)
        for a in (m.animation_data.action,m.data.animation_data.action):
            for layer in a.layers:
                for strip in layer.strips:
                    for b in strip.channelbags:
                        for f in b.fcurves:
                            for k in f.keyframe_points:k.interpolation='LINEAR'
        for nm,frame in [('首层铜像厅',1),('门厅',128),('廊下',238),('看伍沾德堂',463),('折入逸仙路',710),('向北',897),('湖畔转弯',1088),('北湖',1390)]:
            scene.timeline_markers.new('R16.2 · '+nm,frame=frame)
        scene.frame_set(1)
    return m
def update(cam,p):
    from math import pi,radians
    cam.location=p[:3];cam.rotation_euler=(pi/2+radians(p[4]),0.,-radians(p[3]));cam.data.lens=p[5]
if __name__=="__main__":plan()
