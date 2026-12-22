import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base23 import *
from stands23 import isolate
from mathutils import Vector
def run():
 s=op(GEO);data=read(QA/'公共树池.json')
 a=read(HALL/'model.json')['design_representation']['campus_basis_transform']
 axes=np.array([a['x_hat'],a['y_hat']]);origin=np.array(a['origin'])
 omit=[q for q in data if ((np.array(q['center'][:2])-origin)@axes.T)[1]>6.]
 assert len(omit)==2
 for q in omit:
    o=s.objects[q['name']];v=xyz(o);d=np.linalg.norm(v-q['center'],axis=1);assert min(d)<.0001
    if o.get('r185_foyer_cut'):continue
    i=int(d.argmin());isolate(o,[i],False)
    o['r185_foyer_cut']=True
    o.modifiers[0].name='怀士堂弧边不设孤立乔木'
    print('held',q['name'],i,flush=True)
 write(QA/'弧边原推定树.json',omit);save23(GEO)
if __name__=='__main__':run()
