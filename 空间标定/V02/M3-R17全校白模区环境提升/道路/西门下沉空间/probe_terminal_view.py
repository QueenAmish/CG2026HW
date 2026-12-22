"""Identify the visible underside and farther surfaces without extending the alteration."""

from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from west_common import HERE, PLAN, read, write
from west_views import framing
from west17 import identifier, matrix_of


def collect(scene):
    eye,focus,lens=framing()["南门洞临阈近看"]
    eye=Vector(eye)
    rotation=(Vector(focus)-eye).to_track_quat("-Z","Y")
    deg=bpy.context.evaluated_depsgraph_get()
    origin,axis=matrix_of(read(PLAN))
    entries=[]
    for y in (46,79,107,138,162,192,217,246,276):
        for x in (249,310,410,502,565):
            point=((x/820.-.5)*36./lens,(.5-y/515.)*36./lens*(515./820.),-1.)
            found,position,_,_,ob,_=scene.ray_cast(deg,eye,(rotation@Vector(point)).normalized(),distance=17.)
            if found:
                w=np.asarray(position,dtype=float)
                uv=(w[:2]-origin)@axis.T
                entries.append({"pixel":[x,y],"first_hit":identifier(ob),"local_uv_m":uv.tolist(),"z_m":float(w[2])})
    note=HERE/"南门洞后段可见表面身份.json"
    write(note,{"hits":entries,"comment":"temporary camera, no changes to the archive file"})
    print([r for r in entries if r["pixel"][0]==410],flush=True)


if __name__=="__main__":
    collect(bpy.context.scene)
