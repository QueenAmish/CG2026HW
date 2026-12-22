"""Build a centimetre-scale occupancy and tangent field for short turf. Raster cells are only a rejection test."""
import numpy as np
from pathlib import Path
try:
    from numba import njit
except ImportError:
    njit=None
from affine import Affine
import rasterio.features
from settings import ROOT,SOIL,load,save,PIN
from math import floor,ceil,sqrt
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates, minimum_filter


def field(x,y,period,seed):
    """Continuous world-space variation. A point has the same value on both sides of any patch seam."""
    state=np.random.default_rng(seed)
    knots=state.normal(size=(int(NR*STEP/period)+5,int(NC*STEP/period)+5))
    return np.clip(map_coordinates(knots,[(y-Y0)/period+1,(x-X0)/period+1],order=3),-2.,2.)*.5


def selvedge(mask,z,used,report,family):
    """Resolve the last irregular 25–100 mm against the paving without an artificial trim strip."""
    # Only use soft cells. Drop the outermost cell if its centre cannot be guaranteed clear of hard paving.
    patch=(mask>0)&(used==0)
    grid=np.zeros((NR//3,NC//3),np.int32)
    near=np.zeros_like(grid,dtype=np.int8)
    for j in range(3):
        for i in range(3):
            slab=patch[j::3,i::3]
            grid+=slab.astype(np.int32)<<(j*3+i)
    yy,xx=np.nonzero(grid)
    ix=grid[yy,xx]
    vals=np.column_stack([z[j::3,i::3][yy,xx] for j in range(3) for i in range(3)])
    occupied=(ix[:,None]&(1<<np.arange(9)))>0
    minimum=np.where(occupied,vals,np.inf).min(1)
    maximum=np.where(occupied,vals,-np.inf).max(1)
    xx0=X0+(xx*3+1.5)*STEP
    yy0=Y0+(yy*3+1.5)*STEP
    ok=(maximum-minimum<.038)&(minimum>6.4)
    grid_counts=np.bincount(ix[ok],minlength=512)
    ok&=grid_counts[ix]>=4
    indices=np.flatnonzero(ok)
    # Each prototype has independently distributed, shorter, more prostrate leaves. The patch itself is empty.
    code,inv=np.unique(ix[indices],return_inverse=True)
    cells=occupied[indices]
    sample=vals[indices]
    count=cells.sum(1)
    mean=(cells*sample).sum(1)/count
    u=((np.arange(9)%3)-1)*STEP
    v=((np.arange(9)//3)-1)*STEP
    gx=((sample-mean[:,None])*cells*u).sum(1)/((u*u*cells).sum(1)+1.e-7)
    gy=((sample-mean[:,None])*cells*v).sum(1)/((v*v*cells).sum(1)+1.e-7)
    gx=np.clip(gx,-.45,.45);gy=np.clip(gy,-.45,.45)
    d=(sample-u*gx[:,None]-v*gy[:,None])
    level=np.where(cells,d,np.inf).min(axis=1)
    x=xx0[indices];y=yy0[indices]
    rotations=Rotation.from_euler("xy",np.column_stack((np.arctan(gy),-np.arctan(gx)))).as_euler('xyz')
    size=.87+field(x,y,1.2,132)*.20+field(x,y,.25,734)*.12
    family["fringe_xyz"]=np.column_stack([x,y,level-.0037]).astype("f")
    family["fringe_rotation"]=rotations.astype("f")
    family["fringe_scale"]=np.column_stack([np.ones(len(x)),np.ones(len(x)),size]).astype("f")
    family["fringe_index"]=inv.astype(np.int32)
    family["fringe_codes"]=code
    report["fringe"]={"count":len(indices),"variants":len(code),"microcells":int(count.sum()),
                      "blades":int(count.sum())*5,"area_m2":float(count.sum()*STEP**2)}
    print("EDGE",report["fringe"],flush=True)

X0,Y0=141.3,273.6
STEP=.025
NC,NR=576*24,269*24

def compile_kernel(name):
    def native(function):
        if njit is not None:return njit(cache=True)(function)
        from turf_kernels import compile_function
        return compile_function(name,X0,Y0,STEP,NR,NC)
    return native

@compile_kernel('scan')
def scan(points,mask,z,ids,soft,kind):
    for k in range(len(points)):
        tri=points[k]
        ax,ay=(tri[0,0]-X0)/STEP-.5,(tri[0,1]-Y0)/STEP-.5
        bx,by=(tri[1,0]-X0)/STEP-.5,(tri[1,1]-Y0)/STEP-.5
        cx,cy=(tri[2,0]-X0)/STEP-.5,(tri[2,1]-Y0)/STEP-.5
        u,v=bx-ax,by-ay
        w,s=cx-ax,cy-ay
        det=u*s-w*v
        if abs(det)<1.e-8:continue
        xl,xh=max(0,ceil(min(ax,bx,cx))),min(NC-1,floor(max(ax,bx,cx)))
        yl,yh=max(0,ceil(min(ay,by,cy))),min(NR-1,floor(max(ay,by,cy)))
        if xh<xl or yl>yh:continue
        for r in range(yl,yh+1):
            for c in range(xl,xh+1):
                b=((c-ax)*s-(r-ay)*w)/det
                a=((r-ay)*u-(c-ax)*v)/det
                if a<-.000001 or b<-.000001 or a+b>1.000001:continue
                if kind:
                    if kind==2 or z[r,c]<8.683:mask[r,c]=0
                else:
                    h=tri[0,2]*(1.-a-b)+b*tri[1,2]+a*tri[2,2]
                    if h>z[r,c]:
                        z[r,c]=h
                        mask[r,c]=soft[ids[k]]


@compile_kernel('plant')
def plant(allowed,z):
    sizes=(24,12,6,3)
    used=np.zeros_like(allowed)
    result=np.zeros((650000,9),np.float64)
    n=0
    for level in range(4):
        size=sizes[level]
        hlen=(size-1)*.5
        for y in range(0,NR-size,size):
            for x in range(0,NC-size,size):
                j0=y+size//2;i0=x+size//2
                if used[j0,i0] or not allowed[j0,i0]:continue
                if y<1 or x<1:continue
                if not (allowed[y,x] and allowed[y,x+size-1] and allowed[y+size-1,x+size-1] and allowed[y+size-1,x]):continue
                good=True
                # For a continuous plane use all root positions in the patch, never just the centre.
                total=0.;gx=0.;gy=0.
                for j in range(-1,size+1):
                    for i in range(-1,size+1):
                        if not allowed[y+j,x+i]:
                            good=False
                            break
                        if 0<=i<size and 0<=j<size:
                            h=z[y+j,x+i]
                            total+=h
                            gx+=(i-hlen)*h
                            gy+=(j-hlen)*h
                    if not good:break
                if not good:continue
                mean=total/(size*size)
                div=STEP*size*size*(size*size-1)/12.
                gx/=div;gy/=div
                if gx*gx+gy*gy>.58**2:continue
                mx=-10.;mn=10.
                for j in range(size):
                    for i in range(size):
                        d=mean+((i-hlen)*gx+(j-hlen)*gy)*STEP-z[y+j,x+i]
                        mx=max(mx,d);mn=min(mn,d)
                if mx-mn>.0105:continue
                for j in range(size):
                    for i in range(size):used[y+j,x+i]=1
                edge=0
                for dy,dx in ((0,1),(1,0),(-1,0),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)):
                    k=size//2+6
                    ty,tx=j0+k*dy,i0+k*dx
                    if tx<0 or ty<0 or tx>=NC or ty>=NR or not allowed[ty,tx]:edge=1
                if n>=len(result):raise RuntimeError("Too many tiny patches")
                result[n,0]=X0+(x+size*.5)*STEP
                result[n,1]=Y0+(y+size*.5)*STEP
                result[n,2]=mean-mx-.0042
                result[n,3]=gx;result[n,4]=gy;result[n,5]=size*STEP
                result[n,6]=edge;result[n,7]=mx;result[n,8]=mn
                n+=1
    return result[:n],used


def main():
    f=np.load(ROOT/'工作/短草承托.npz')
    data=load(ROOT/'复核/原承托.json')
    mask=np.zeros((NR,NC),np.uint8)
    z=np.full(mask.shape,-100,np.float32)
    soft=np.zeros(512,np.uint8)
    soft[list(SOIL)]=1
    ids=f['codes'].astype(np.int32)
    scan(f['ground'],mask,z,ids,soft,0)
    print("GROUND",mask.sum()*STEP**2,flush=True)
    scan(f['lake'],mask,z,ids,soft,1)
    scan(f['obstacles'],mask,z,ids,soft,2)
    rasterio.features.rasterize([(g,0) for g in data["buildings"]],out=mask,transform=Affine(STEP,0,X0,0,STEP,Y0))
    roots=f['roots']
    for x,y,diam,h in roots:
        i=int((x-X0)/STEP);j=int((y-Y0)/STEP)
        r=max(.15,.56*diam+.04)
        span=round(r/STEP)+2
        if i<0 or j<0 or i>=NC or j>=NR:continue
        y0=max(0,j-span);x0=max(0,i-span)
        patch=mask[y0:j+span+1,x0:i+span+1]
        py,px=np.indices(patch.shape)
        dx,dy=(px+x0+.5)*STEP+X0-x,(py+y0+.5)*STEP+Y0-y
        patch[np.hypot(dx,dy)<r*(1.+.13*np.sin(5*np.arctan2(dy,dx)+x))]=0
    print("ELIGIBLE",round(mask.sum()*STEP**2,2),flush=True)
    rows,used=plant(mask,z)
    valid=float(mask.sum()*STEP**2); covered=float(used.sum()*STEP**2)
    report={"baseline":PIN,"probe_spacing_m":STEP,"mask_area_display_m2":valid,"active_area_display_m2":covered,
            "patch_count":len(rows),"coverage":covered/valid,"height_tolerance_m":.0105}
    rng=np.random.default_rng(2346011)
    family={}
    selvedge(mask,z,used,report,family)
    del mask,z,used
    for level,(size,stem_count) in enumerate(((.60,1850),(.30,465),(.15,116),(.075,30))):
        keep=np.where(np.isclose(rows[:,5],size))[0]
        cells=rows[keep]
        p=cells[:,:3].copy()
        x,y=p[:,:2].T
        gx,gy=cells[:,3],cells[:,4]
        v=np.column_stack((-gx,-gy,np.ones(len(x))))
        v/=np.linalg.norm(v,axis=1)[:,None]
        angle=np.arctan2(v[:,1],v[:,0])
        theta=np.arccos(np.clip(v[:,2],-1,1))
        rot=Rotation.from_rotvec(np.column_stack((-np.sin(angle)*theta,np.cos(angle)*theta,np.zeros(len(x)))))
        # Quantise the *patch* rotation only. The blades themselves deviate continuously about this lean.
        prevailing=.92*field(x,y,5.2,68)+.73*field(x,y,1.42,203)+.31*field(x,y,.50,389)
        orient=np.round((prevailing+1.18)/(.5*np.pi))*(.5*np.pi)
        rot=rot*Rotation.from_euler('z',orient)
        scale=1./np.sqrt(1.-rot.as_matrix()[:,2,:2]**2)
        # Summer sward follows the root shade field and contains sparse old runners.
        d,j=cKDTree(roots[:,:2]).query(p[:,:2],k=1)
        patch=field(x,y,3.8,623)*.74+field(x,y,1.18,203)*.60+field(x,y,.38,921)*.33
        shade=(d<np.clip(roots[j,3]*.209,.55,3.3)+.47*patch)
        dry=(patch<-.435)&(field(x,y,.79,801)<.2)
        style=np.where(dry,2,np.where(shade,1,0))
        edge=cells[:,6].astype(bool)
        counts=np.array([round(stem_count*1.60),round(stem_count*1.18),round(stem_count*1.36)])
        variants=6 if level==0 else 5
        catalog=np.repeat(counts,variants)
        ids=rng.integers(0,variants,len(x))+variants*style
        height=np.clip((.985+.16*patch+field(x,y,.56,938)*.092+rng.uniform(-.029,.029,len(x)))*
                       np.where(edge,.815+.056*field(x,y,.47,102),1.),.66,1.20)
        scale=np.column_stack((scale,height))
        family[f'l{level}_xyz']=p.astype('f')
        family[f'l{level}_rotation']=rot.as_euler("xyz").astype('f')
        family[f'l{level}_scale']=scale.astype('f')
        family[f'l{level}_index']=ids.astype(np.int32)
        report[f'l{level}']={"size_m":size,"count":len(p),"blades":int(catalog[ids].sum()),"variants":variants,
                              "per_style":counts.tolist(),"styles":np.bincount(style,minlength=3).tolist(),
                              "near_edges":int(edge.sum())}
        print(level,report[f'l{level}'],flush=True)
    report["total_blades"]=sum(report[f'l{i}']["blades"] for i in range(4))+report['fringe']['blades']
    report["total_footprint_m2"]=covered+report["fringe"]["area_m2"]
    np.savez_compressed(ROOT/"复核/短草布局.npz",**family)
    save(ROOT/"复核/覆盖统计.json",report)
    print("COVERED",len(rows),covered,report["total_blades"],flush=True)
if __name__=='__main__':main()
