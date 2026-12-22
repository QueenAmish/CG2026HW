"""Rework found by blind independent inspection. Preserve the audition at a separate path."""
import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
from compose162 import checkpoint,reload
import songyuan162
TEST=WORK/"初封母版.blend";P7=WORK/'压边修订.blend'
def apply():
    if TEST.is_file():source=TEST
    else:source=OUT
    s=reload(source,"初封母版" if TEST.is_file() else "完整母版")
    x=songyuan162.apply(s);print(x,flush=True)
    v=songyuan162.release(s)
    t=songyuan162.terrain(s)
    import slope162
    patch=slope162.apply(s)
    rec=dict(prior=digest(source),earlier=x,lowered=v,field=t,added=patch)
    checkpoint(s,P7,rec,'压边修订')
if __name__=='__main__':apply()
