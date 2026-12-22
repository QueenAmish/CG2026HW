"""Draw and commit blind viewpoints before the last landscape passes."""
from project162 import *
import random,secrets
def commit():
    q=DATA/"盲验计划.json"
    if not q.is_file():
        seed=secrets.randbits(55);rng=random.Random(seed)
        nearby=[["78","79","80","47","48","69","46"],["42","43","44","75","77","86","93"],["C04","C08","C06","B06","A08","A04","K06"],
             ["N03","N12","N11","F03","N10"],["11","12","15","H37","23","41","I38","57"]]
        angles=[]
        for j,pool in enumerate(nearby):
            src=rng.choice(pool)
            angles.append(dict(source=src,id="Q%02d"%(j+1),delta_camera_horizontal_m=rng.uniform(-.202,.202),
                 delta_eye_m=rng.uniform(-.132,.164),yaw_deg=rng.uniform(-13.,13.),tilt_deg=rng.uniform(-3.,3.)))
        write(q,dict(source_sha256=BASE_HASH,rng=seed,stage="pre-final",purpose="No targeting. Do not render until the full file is saved and reopened.",views=angles))
    return digest(q)
def attach(s):
    import bpy
    from math import radians as rad
    from mathutils import Matrix,Vector
    bank=bpy.data.collections.new("R16.2 · 事先封存的五个盲检角度");s.collection.children.link(bank)
    q=DATA/"盲验计划.json"
    for row in read(q)["views"]:
        src=next(x for x in s.objects if x.type=='CAMERA' and x.name.startswith(row['source']+'_'))
        v=bpy.data.objects.new(row['id']+"_独立复核",src.data.copy())
        bank.objects.link(v)
        v.matrix_world=src.matrix_world @ Matrix.Translation((row['delta_camera_horizontal_m'],0.,0.)) @ Matrix.Rotation(rad(row['yaw_deg']),4,'Y')@Matrix.Rotation(rad(row['tilt_deg']),4,'X')
        v.location.z+=row['delta_eye_m']
        v["r162_commit"]=digest(q);v['component_id']="R162/CAMERA/"+row['id']
    return digest(q)
if __name__=='__main__':print(commit())
