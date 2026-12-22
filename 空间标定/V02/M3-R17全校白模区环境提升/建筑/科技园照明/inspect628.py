"""Quantify the original perimeter and clear packed public mounting locations."""

from collections import Counter
from pathlib import Path
import sys

sys.dont_write_bytecode=True
import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check628 import load
import park628 as p


def local(world):
    base=world-p.O
    return [round(base.dot(p.U),5),round(base.dot(p.V),5),round(world.z,5)]


def scan():
    scene=load(p.PACKED)
    objects,parts=p.locate(scene)
    part=parts[p.BAND]
    obj=part["object"]
    face_list=[]
    for face in obj.data.polygons[part["face_start"]:part["face_start"]+part["face_count"]]:
        if (obj.matrix_world.to_3x3()@face.normal).z>-.8:
            continue
        point=local(obj.matrix_world@face.center)
        if len(face.vertices)>6:
            face_list.append((face.index-part["face_start"],len(face.vertices),point,round(face.area,5)))
    print("saved perimeter face candidates",face_list,flush=True)
    dep=bpy.context.evaluated_depsgraph_get()
    for f in p.layout(parts[p.BAND]):
        try:
            result=p.ray(scene,dep,objects,p.xyz(f.x,f.y,f.seat-.13),p.UP,.32)
            floor=p.ray(scene,dep,objects,f.source,-p.UP,7.)
            print(f.key,round(f.x,4),f.y,f.seat,(result[0],local(result[1]),result[2]) if result else None,
                  (floor[0],local(floor[1]),floor[2]) if floor else None,flush=True)
        except ValueError as e:
            print(f.key,str(e),flush=True)


if __name__=="__main__":
    scan()
