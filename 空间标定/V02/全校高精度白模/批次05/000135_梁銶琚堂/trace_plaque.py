"""Digitise the four documented name glyphs from the 2021 frontal photograph."""

import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from rasterio.features import shapes
from scipy.ndimage import binary_closing
from shapely.affinity import affine_transform
from shapely.geometry import mapping, shape
from shapely.ops import unary_union


HERE=Path(__file__).resolve().parent
SOURCE=HERE/"取证暂存/二轮影像/博雅_05.jpg"
SOURCE_SHA="affe5766fd04a613de5a2c79db26cd3dbbe7a0178aa6e3c9872d6b6574c43f72"
CROP=(477,40,786,102)


def main():
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest()!=SOURCE_SHA:
        raise ValueError("牌匾照片哈希不符")
    rgb=np.asarray(Image.open(SOURCE).convert("RGB").crop(CROP)).astype(int)
    delta=rgb[:,:,0]-rgb[:,:,2]
    width,height=rgb.shape[1],rgb.shape[0]
    settings=[("堂",65,116),("琚",125,180),("銶",189,244),("梁",251,306)]
    glyphs=[]
    for title,start,end in settings:
        mask=(delta>=1)&(rgb[:,:,0]>=240)
        mask[:,:start]=False
        mask[:,end:]=False
        mask=binary_closing(mask,iterations=1)
        runs=[shape(g).buffer(.68).buffer(-.68) for g,k in shapes(mask.astype("uint8"),mask=mask,connectivity=8) if k==1.]
        component=unary_union([g for g in runs if g.area>=5.]).simplify(.51,preserve_topology=True)
        output=affine_transform(component,[6.1/width,0,0,-1.125/height,-3.05,25.58+.5625])
        glyphs.append(dict(char=title,shape_local_vz=mapping(output)))
    (HERE/"牌匾描边.json").write_text(json.dumps({"id":"east.plaque.calligraphy","crop_px_ltrb":CROP,
        "source_evidence":"LQ-CONF1-21","source_SHA256":SOURCE_SHA,"source_page":"https://lac.sysu.edu.cn/news/1386836.htm",
        "local_shape_state":"photo_estimated traced relief, glare-limited borders, no raster texture", "glyphs":glyphs},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
