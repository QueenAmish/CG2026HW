import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base23 import *
def shape_trees(s):
 # Existing four stems, kept at their registered roots. North-facing photograph HS-05/11 anchors the east and west side pockets.
 a=read(HALL/'model.json')['design_representation']['campus_basis_transform']
 axes=np.array([a['x_hat'],a['y_hat']]);origin=np.array(a['origin'])
 rows=[]
 for ob in s.objects:
    if ob.type!='MESH' or ob.get('r17_garden_role')!='tree_point_instances' or 'plant_scale'not in ob.data.attributes:continue
    v=xyz(ob);q=(v[:,:2]-origin)@axes.T
    keep=(abs(q[:,0])>14.4)&(abs(q[:,0])<21.)&(q[:,1]>1.85)&(q[:,1]<17.1)
    if not keep.any():continue
    if ob.library:continue
    if ob.data.library or ob.data.users>1:ob.data=ob.data.copy()
    scale=ob.data.attributes['plant_scale']
    for j in np.flatnonzero(keep):
        before=np.array(scale.data[j].vector);x,y=q[j]
        multiplier=(2.11,1.73,1.36)if x<0 and y>10 else (1.52,1.18,1.25)if x<0 else (1.37,1.22,1.16)if y>8 else (1.19,1.17,1.18)
        after=before*np.array(multiplier);scale.data[j].vector=after.tolist()
        rows.append(dict(name=ob.name,center=v[j],old=before,new=after))
    ob.data.update()
 print('square',len(rows),flush=True)
 return rows
if __name__=='__main__':
 s=op(GEO)
 a=shape_trees(s)
 if a:save23(GEO)
 write(QA/'公共树池.json',a)
