"""Derive tangent normals and roughness from periodic metric height fields."""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scene_io import DATA, write, digest


def surface(key, resolution, metres, bands, seed, roughness, slab_pitch=None):
    rng = np.random.default_rng(seed)
    shape = (resolution,resolution)
    height = np.zeros(shape,dtype=np.float32)
    for size, rms in bands:
        grain = rng.normal(size=shape).astype(np.float32)
        field = gaussian_filter(grain,size*resolution/metres,mode="wrap")
        height += rms * (field-field.mean())/field.std()
    if slab_pitch:
        y,x = (np.arange(resolution,dtype=np.float32)+.5)*metres/resolution, (np.arange(resolution,dtype=np.float32)+.5)*metres/resolution
        width,depth = slab_pitch
        x = x[None,:]+((y[:,None]//depth)%2)*width*.5
        y = y[:,None]
        dist = np.minimum(np.minimum(x%width,width-x%width),np.minimum(y%depth,depth-y%depth))
        height -= .0020 * np.clip(1-(dist-.0025)/.0045,0,1)
    dx = (np.roll(height,-1,axis=1)-np.roll(height,1,axis=1))*.5*resolution/metres
    dy = (np.roll(height,-1,axis=0)-np.roll(height,1,axis=0))*.5*resolution/metres
    vectors = np.dstack((-dx,dy,np.ones_like(height)))
    vectors /= np.linalg.norm(vectors,axis=2,keepdims=True)
    destination = DATA/"表面数据"
    destination.mkdir(parents=True,exist_ok=True)
    texture = destination/(key+"_normal.png")
    Image.fromarray(np.round((vectors+1)*127.5).clip(0,255).astype("uint8")).save(texture)
    parameter = destination/(key+"_rough.png")
    rough = np.clip(roughness + .068*(height-height.mean())/height.std(),.025,.98)
    Image.fromarray(np.rint(rough*255).astype("uint8")).save(parameter)
    return {"tile_m":metres,"resolution":resolution,"normal_sha256":digest(texture),
            "roughness_sha256":digest(parameter),"height_rms_m":float(height.std()),
            "roughness":roughness,"spacing_m":slab_pitch,"seed":seed}


def main():
    specs = {
        "gneiss":(1024,1.44,[(.0015,.00018),(.006,.00021),(.018,.00018)],252,.64),
        "plaza":(1536,3.6,[(.002,.00016),(.007,.00018),(.03,.00026)],181,.66,(.90,.45)),
        "path":(1024,2.4,[(.0015,.00027),(.006,.00037),(.02,.00032)],273,.72,(.60,.40)),
        "earth":(1024,1.48,[(.002,.0007),(.01,.0015),(.043,.003)],396,.84),
        "slate":(1024,2.0,[(.002,.00015),(.012,.00023),(.037,.00045)],389,.75,(.5,.25)),
        "aggregate":(1024,1.04,[(.001,.00036),(.003,.00042),(.013,.00023)],412,.73),
    }
    profiles = {key:surface(key,*values) for key,values in specs.items()}
    write(DATA/"法线与粗糙度参数.json",profiles)
    print("TANGENT MAPS",len(profiles),flush=True)


if __name__=="__main__":
    main()
