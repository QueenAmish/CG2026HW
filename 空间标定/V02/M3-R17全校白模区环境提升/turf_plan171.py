"""Fine-scale exclusion and growth rules derived from real loaded triangles and survey constraints."""
from phase171 import *
from PIL import Image,ImageDraw
from rasterio.features import rasterize
from affine import Affine
from scipy.ndimage import distance_transform_edt,gaussian_filter,map_coordinates
import shapely as sh,numpy as np
from shapely.geometry import shape,box,Point
import gc
H=PLAN/'低草实面.npz'
CLASS=PLAN/'矮茬控制场.npz'
BED=PLAN/'原面地被生长域.npz'
def polys():
    m=read(R09/'冻结空间索引.json')
    for obj in m['mass_outlines']:
        yield shape(obj['shape']).buffer(.084)
    for item in read(ROOT/'园林/布局草案/保存版继承硬面.geojson')['features']:
        yield shape(item['geometry']).buffer(.046)
    # Entrances and actual new supplementary stone connections take precedence over turf.
    for v in read(PRE/'北湖/两处门坪接砖.json')['controls'].values():yield shape(v['shape']).buffer(.06)
    for item in read(ROOT/'道路/R17片区道路与岸缘避让.geojson')['features']:
        z=item['properties']
        if z.get('role') in ['hard','bank_stone','paving']:yield shape(item['geometry']).buffer(.035)
    for item in read(ROOT/'道路/校道实景层次/校道实面园林避让.geojson')['features']:
        yield shape(item['geometry']).buffer(.051)
    for item in read(ROOT/'建筑/岭南堂环境接回/植被排让与接地范围.geojson')['features']:
        if item['properties']['label'] in ('超泉池体','南门庭旧砖板'):
            yield shape(item['geometry']).buffer(.056)
    for path in [VER/'一教平台侧翼灰地范围.geojson',ROOT/'道路/一教西门收口/一教新平坪保持通行域.geojson',
                 ROOT/'园林/西区餐厅林缘/餐厅林缘草皮避让.geojson']:
        for item in read(path)['features']:
            yield shape(item['geometry']).buffer(.04)
    for path in [VER/'161南门坡道排让.geojson',ROOT/'道路/康乐园餐厅湖脚/609岸体变更与草皮避让.geojson',
                 ROOT/'园林/一教西廊老树/348两楼联立根颈避让R4.geojson']:
        for item in read(path)['features']:
            info=item['properties']
            if '岸体变更'in path.name and info.get('id')not in ['low_shore','low_water_preview']:continue
            if '两楼' in path.name and info.get('kind')!='root_clearance':continue
            yield shape(item['geometry']).buffer(.037)
    for new_obstacles in (ROOT/'道路/西湖桥头步路/桥头实铺与草木避让.geojson',ROOT/'园林/黑石屋西林/黑石屋西林草皮避让R2.geojson'):
        for item in read(new_obstacles)['features']:
            yield shape(item['geometry']).buffer(.028)
    for ob in read(ROOT/'公共设施/现场落位.json')['objects']:
        x,y=ob['xy']
        radius={'bicycle':.85,'rack':.76,'bin':.54,'bench':1.01}.get(ob['kind'],.16)
        yield Point(x,y).buffer(radius,quad_segs=6)
    fp=ROOT/'道路/园东湖东岸/园东湖局部新增岸缘范围.geojson'
    for item in read(fp)['features']:
        k=item['properties'];key=str(k)
        if 'stone'in key or '石'in key:yield shape(item['geometry']).buffer(.043)
    # Cover the actual horizontal stair and landing surfaces. Do not mask a full building parcel.
    desc=read(WORK/'门阶筛查对象.json')
    control=np.load(WORK/'门阶筛查位置.npz');pts=control['xyz'][:,:2];ids=control['owner']
    for i,q in enumerate(desc):
        if q['projection']<.03 or q['projection']>490:continue
        g=sh.convex_hull(sh.multipoints(pts[ids==i]))
        if 0.<g.area<425.:yield g.buffer(.145,quad_segs=3)
    for item in read(ROOT/'园林/北湖标志群落/北湖标志种植排让.geojson')['features']:
        if 'entry'in str(item['properties']):yield shape(item['geometry']).buffer(.04)
    yield shape(read(PRE/'一教压边避让.geojson')['geometry']).buffer(.035)
def tiny_raster(r,side,px,u0,v0):
    # Conservative XY triangle scan used only for plant exclusion. Floor elevations always come from faces.
    occupied=Image.new('L',side,0);draw=ImageDraw.Draw(occupied)
    for a in range(0,len(r),12000):
        pts=r[a:a+12000].copy()
        pts[:,:,0]=(pts[:,:,0]-u0)/px
        pts[:,:,1]=(v0-pts[:,:,1])/px
        valid=np.isfinite(pts).all((1,2))
        for tri in np.floor(pts[valid]).astype('i').reshape(-1,6).tolist():draw.polygon(tri,fill=1)
    return np.asarray(occupied,dtype=bool).copy()
def recover_graded_margin(texture,left,north,px):
    from walk171 import Walk
    crop=Walk('东湖园林',lambda i,k,c: k.startswith(('CAMPUS/TERRAIN/','R17/EAST-LAKE/','CAMPUS/R17/EXTRA/E03','SYSU-SC/B3A-01/EASTBANK-')))
    idx,iy=np.meshgrid(np.arange(int((485-left)/px),int((585-left)/px)),np.arange(int((north+87)/px),int((north+121.2)/px)))
    eligible=(idx>0)&(iy>0)
    i=idx[eligible];j=iy[eligible]
    xy=np.c_[left+px*(i+.5),north-px*(j+.5)]
    h,f=crop.sample(xy)
    wet=(h>16.065)&(h<16.244)
    wet&=(xy[:,1]<-109.)|(xy[:,0]<490.)|((xy[:,0]>572.)&(xy[:,1]<-99.9))
    wet&=np.array(['土草'in crop.describe(k)for k in f])
    # Only bring back verifiable dry soil. A hard-edge sample is a stop, irrespective of its colour.
    for aa,bb in [(.071,0.),(-.071,0.),(0.,.071),(0.,-.071)]:
        spots=np.where(wet)[0]
        h2,f2=crop.sample(xy[spots]+[aa,bb])
        wet[spots]&=np.array(['土草'in crop.describe(k) for k in f2])&(h2>16.063)&(abs(h2-h[spots])<.065)
    x=i[wet];y=j[wet];level=h[wet]-16.06047058
    habitat=texture[y,x]
    wind=.87+.076*np.sin(x*.77-y*.881)+.054*np.cos(x*1.144-y*.281)
    distance=np.minimum(.61,.107+level*6.3)*wind
    after=np.maximum(habitat[:,0],np.rint(distance*(255/1.6)).astype('uint8'))
    revised=(after>habitat[:,0])
    texture[y,x,0]=after
    texture[y,x,1]=np.maximum(texture[y,x,1],np.rint(183*wind).astype('uint8'))
    texture[y,x,2]=np.where(level<.11,151,texture[y,x,2])
    return dict(checked=len(i),eligible=int(wet.sum()),recovered=int(revised.sum()),minimum_clear_of_water_m=float(level.min()),grid_pitch=px)
def build():
    src=read(PLAN/'原地被控制.json')
    assert digest(H)==src['cache']
    scan=np.load(H)
    base=np.load(PLAN/'乔灌反馈植被场.npz')
    x0,north=base['upper'];pitch=float(base['px']);h,w=base['habitat'].shape[:2];scale=3
    height,width=h*scale,w*scale;px=pitch/scale
    tr=Affine(px,0.,x0,0.,-px,north)
    solids=list(polys())
    mask=rasterize(((sh.geometry.mapping(g),1)for g in solids if not g.is_empty),out_shape=(height,width),transform=tr,dtype='uint8',all_touched=True)
    hard=tiny_raster(scan['hard'],(width,height),px,x0,north)
    stop=hard | (mask!=0)
    print('exclusions',int(stop.sum()),len(solids),flush=True)
    del hard,mask;gc.collect()
    dist=np.clip((distance_transform_edt(~stop).astype('f')-.62)*px,0.,1.6)
    dist[stop]=0.
    a=base['habitat'].astype('f')/255
    c=base['context'].astype('f')/255
    # Select by both root clearance and wear. Inside a garden bed do not assume every pixel is mown.
    rng=np.random.default_rng(801117)
    def random_field(radius):
        g=gaussian_filter(rng.standard_normal((h,w),dtype='f'),radius)
        return np.clip(g/max(.00001,float(g.std())),-1.9,1.9)
    tint=random_field(1.02);spread=random_field(5.36)
    growth=np.clip(.17+.80*a[:,:,0]-.45*a[:,:,3]+.093*tint+.083*spread,.055,1.)
    mode=np.clip(.46*a[:,:,1]+.45*a[:,:,2]+.14*a[:,:,3]+.052*tint+.031*spread,0.,1.)
    litter=np.clip(c[:,:,2]*.92+.028*spread+.065*tint,.0,1.)
    texture=np.zeros((height,width,4),dtype='uint8')
    texture[:,:,0]=np.rint(dist*(255./1.6)).astype('uint8')
    for j,field in enumerate([growth,mode,litter],1):
        for start in range(0,height,256):
            yi=np.arange(start,min(height,start+256),dtype=np.float32)
            ix=np.arange(width,dtype=np.float32)
            q=np.array(np.meshgrid((yi+.5)/scale-.5,(ix+.5)/scale-.5,indexing='ij'))
            texture[start:start+len(yi),:,j]=np.rint(map_coordinates(field,q,order=1,mode='nearest')*255.).astype('uint8')
    # Avoid placing leafy crowns through trunks. Shade vegetation can return outside the root flare.
    recovery=recover_graded_margin(texture,x0,north,px)
    canopy_rows=read(VER/'生境调整与树脚避让.json')['instances']
    extra=[r[2:4]for r in canopy_rows if r[1]!='shrub']
    for x,y in np.r_[scan['canopies'],np.asarray(extra)]:
        u=(x-x0)/px-.5;v=(north-y)/px-.5
        l=max(0,int(u)-5);t=max(0,int(v)-5)
        yi,xi=np.ogrid[t:min(height,int(v)+7),l:min(width,int(u)+7)]
        patch=texture[t:t+len(yi),l:l+xi.size]
        if patch.size:
            dd=np.hypot(yi-v,xi-u)*px
            patch[:,:,1]=np.minimum(patch[:,:,1],np.clip((dd-.17)*241,0,255).astype('uint8'))
            patch[:,:,3]=np.maximum(patch[:,:,3],np.clip((1.09-dd)*225,0,204).astype('uint8'))
            patch[:,:,0]=np.where(dd<.25,0,patch[:,:,0])
    np.savez_compressed(CLASS,dist=texture[:,:,0],levels=texture[:,:,1:],upper=base['upper'],px=px)
    print('field',texture.shape,flush=True)
    # Pick the original supporting triangle only. Do not build a second, renderable terrain mesh.
    raw=scan['base'];cl=scan['cases'];saved=[];totals={};materials=[];totalxy=0
    for begin in range(0,len(raw),70000):
        part=raw[begin:begin+70000];group=cl[begin:begin+len(part)]
        n=np.cross(part[:,1]-part[:,0],part[:,2]-part[:,0])
        area=n[:,2]*.5
        centre=part.mean(1)
        xy=np.concatenate((part[:,:,:2],centre[:,None,:2]),axis=1)
        iy=np.clip(((north-xy[:,:,1])/px).astype(int),0,height-1)
        ix=np.clip(((xy[:,:,0]-x0)/px).astype(int),0,width-1)
        enough=texture[iy,ix,0].max(1)>.0
        greenness=c[iy//scale,ix//scale,0]
        # Soft/hard transition materials have an independent eligibility weight.
        select=(area>.00026)&((area>.74)|enough)&((group!=2)|(greenness.max(1)>.44))
        weights=np.where(group==2,np.clip((greenness.mean(1)-.40)*1.91,.0,.97),1.)
        select&=weights>.035
        saved.append(np.flatnonzero(select)+begin)
        materials.append(weights[select])
        totalxy+=float(area[select].sum())
    choose=np.concatenate(saved);weights=np.concatenate(materials)
    xyz=raw[choose];m=cl[choose]
    verts,inv=np.unique(xyz.reshape(-1,3),axis=0,return_inverse=True)
    faces=inv.reshape(-1,3).astype('i')
    rad=np.linalg.norm(xyz-xyz.mean(1)[:,None,:],axis=2).max(1)
    np.savez_compressed(BED,vertices=verts,faces=faces,classification=m,radius=rad.astype('f'),weight=weights.astype('f'),reference=choose.astype('i'))
    record=dict(scene=src['source_sha'],cache=digest(H),habitat=digest(CLASS),support=digest(BED),width=width,height=height,px=px,blockers=len(solids),
         rules='从保存三角面选取真实承托，排除道路、水面、运动设施、门口和建筑。距离值为独立显示遮罩米数，非测量。原始贴图采样不变。',
         wet_margin_fraction=float((m==1).mean()),eligible_triangles=len(faces),terrain_strip_projection_m2=totalxy,vertices=len(verts),total_candidate_faces=len(raw),
         source_count_check=bool(np.array_equal(verts[faces],raw[choose])),dry_margin=recovery,extra_canopies=len(extra),habitat_digest=digest(PLAN/'乔灌反馈植被场.npz'))
    write(VER/'低草实面与硬边遮罩.json',record)
    print('support',record['eligible_triangles'],len(verts),round(totalxy),flush=True)
if __name__=='__main__':build()
