"""Reproduce only the pre-connection grass cuts from the revised work file."""
from pathlib import Path
import sys,bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context196 import *
from probe19 import xyz
from base19 import openfile
if __name__=='__main__':
    s=openfile(temp196/'final196.blend')
    assert s.get('source195')==parentSig
    for row in read(job/'field.json'):
        n=row['index'];ob=s.objects[row['name']];m=ob.data;m.calc_loop_triangles()
        f=np.empty((len(m.loop_triangles),3),'i')
        m.loop_triangles.foreach_get('vertices',f.ravel())
        np.savez(temp196/f'saved{n}.npz',v=xyz(ob),f=f)
