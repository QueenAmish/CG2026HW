"""Place a limited, removable cycle lay-by where the 348 west-porch photo supports it."""
from walk171 import *
from scipy.ndimage import gaussian_filter
from shapely.geometry import mapping
ORIGIN=ROOT/'道路/一教西门收口'
PHOTO='4ccb5ae0a60702edf33853e804d36f79e4f757d97f56becec3d82ba799af67c9'
S=PLAN/'一教停放位置.json'
COLUMN=read(PRE/'一教坡面与压边.json.gz')['axis']
M=np.array([COLUMN['s'],COLUMN['u']]);O=np.array(COLUMN['toe'])
def xy(a,b):return np.array([a,b])@M+O
def make():
    s=Walk('348');q=read(ORIGIN/'一教西阶外侧平坪拟合.json')
    assert abs(float(q['toe'])+2.8061)<.001
    ix,iy=45,110
    u=np.linspace(-15.01,-7.442,iy)
    sx=np.linspace(-2.714,-.048,ix)
    ss,uu=np.meshgrid(sx,u)
    # Stop before the understory and the southern old tree. Only cover the unassigned exit pocket.
    ss-=np.maximum(0.,-14.44-uu)*.312*((ss-sx[0])/(sx[-1]-sx[0]))**2
    dims=np.stack([ss,uu],axis=-1)
    pos=dims@M+O
    start,idx=s.sample(pos.reshape(-1,2));start=start.reshape(iy,ix)
    assert start.min()>17.06 and start.max()<17.59 and (s.obj[idx]<=5).all()
    # Retain the upper abutment and travel crossfall. A separately closed wedge supports the return.
    reach=-7.442-uu
    profile=17.225+.1078*np.minimum(reach,2.38)
    profile-=.019*np.clip((ss+1.95)*.71,.0,1.)*np.clip(reach/2,0,1)
    z=np.maximum(start+.009,profile)
    z=np.maximum(start+.0085,gaussian_filter(z,1.39,mode='nearest'))
    z[-1]=np.maximum(start[-1]+.0035,np.interp(uu[-1],np.array(q['join'])[:,0],np.array(q['join'])[:,2]))
    z[:5]=start[:5]+.006+np.arange(5)[:,None]*.0005
    slab=np.concatenate((pos,z[:,:,None]),axis=2)
    bottom=start-.029
    # Check every cell centre and edge. A steep native crease needs more support, not a floating film.
    delta=z-start
    assert (delta<.235).all()
    vox=np.arange(ix*iy).reshape(iy,ix)
    A=vox[:-1,:-1].ravel();B=A+1;C=A+ix;D=C+1
    faces=np.concatenate((np.stack([A,C,D],axis=1),np.stack([A,D,B],axis=1)))
    verts=slab.reshape(-1,3)
    for iteration in range(4):
        samples=verts[faces].mean(1)
        rs,fi=s.sample(samples[:,:2])
        bad=(rs>samples[:,2]-.003)
        if not bad.any():break
        correction=(rs[bad]-samples[bad,2]+.004)
        m=np.zeros(len(verts));np.maximum.at(m,faces[bad].ravel(),np.repeat(correction,3));verts[:,2]+=m
    check,fc=s.sample(verts[faces].mean(1)[:,:2]);diff=verts[faces].mean(1)[:,2]-check
    assert diff.min()>.0012 and z[-1].max()<17.242
    corners=np.r_[dims[0],dims[1:,-1],dims[-1,-2::-1],dims[-2:0:-1,0]]
    outline=Polygon(corners@M+O)
    assert outline.is_valid
    interests=[(129.,247.5),(131.50,243.),(128.4478,250.5097)]
    distance=[Point(x).distance(outline) for x in interests]
    assert min(distance)>1.12,distance
    shape=PLAN/'一教车口平接.npz'
    np.savez_compressed(shape,top=verts,base=np.c_[verts[:,:2],bottom.ravel()],f=faces,
        edge=np.r_[vox[0],vox[1:,-1],vox[-1,-2::-1],vox[-2:0:-1,0]],before=start,local=dims)
    write(VER/'一教平台侧翼灰地范围.geojson',dict(type='FeatureCollection',crs_info='V01 local metres',features=[dict(type='Feature',
          geometry=mapping(outline),properties=dict(type='photo_estimated',info='南侧短停车口，轮廓和长度推定'))]))
    # Clear the centre and arrange the groups seen in the frame. No exact historic bike identity claimed.
    cases=[
      (-1.788,6.68,21.4,.902,'lime',False,1,1),
      (-1.484,5.63,5.3,.959,'coral',True,0,-1),
      (-1.376,4.61,-8.6,.926,'sky',False,1,1),
      (-1.569,-4.51,-22.4,.95,'navy',True,0,-1),
      (-1.292,-5.53,-12.1,.975,'cobalt',False,1,1),
      (-1.624,-6.60,-6.4,.993,'jet',False,1,1),
      (-1.806,-10.97,15.4,1.039,'ivory',False,2,-1),
      (-1.65,-13.81,-20.3,.954,'teal',True,0,1)]
    envelope=[]
    for i,(ss0,u0,ang,scale,paint,diamond,basket,side)in enumerate(cases):
        t=math.radians(ang)
        x=-M[0]*math.cos(t)+M[1]*math.sin(t);y=np.array([-x[1],x[0]])
        c=xy(ss0,u0)
        contact=np.array([[x[0],x[1]],[y[0],y[1]]])*scale
        hull=Polygon(np.array([[-.911,-.114],[-.423,-.203],[.112,-.35],[.45,-.35],[.9,-.17],[.9,.17],[.45,.35],[.112,.35],[-.423,.203],[-.911,.114]])@contact+c)
        assert min(Point(p).distance(hull)for p in interests)>1.
        for h in envelope:assert h.distance(hull)>.064
        envelope.append(hull)
    lane=Polygon(np.array([[-2.81,-3.36],[.25,-3.36],[.25,3.36],[-2.81,3.36]])@M+O)
    clearances=[g.distance(lane)for g in envelope]
    assert min(clearances)>.09
    notes=dict(source=PHOTO,stage='inferred_layout',apron=digest(ORIGIN/'一教西阶外侧平坪拟合.json'),
        reference_surface=s.signature,kit=digest(shape),frame=O,su=M,parked=cases,
        straight_route=list(lane.exterior.coords),clear_width_m=6.72,apron_clearance_m=clearances,
        estimated_footprints=[mapping(z)for z in envelope],filled_m3=outline.area*float(diff.mean()),land_extent_m2=outline.area,
        max_raised_m=float(diff.max()),min_cover_m=float(diff.min()),existing_vertices=int(start.size),support_tests=len(diff),
        clearance_tree_and_lamp_m=distance,verified='二层连廊前照片中有窄横杆、褪色黄框、前后多辆通勤自行车，照片时期未知，车数、车款与历史停放点均为试显。')
    write(S,notes);write(VER/'一教车位与通道布置.json',notes)
    print(len(cases),'cycle positions',outline.area,notes['filled_m3'],notes['max_raised_m'],min(clearances))
if __name__=='__main__':make()
