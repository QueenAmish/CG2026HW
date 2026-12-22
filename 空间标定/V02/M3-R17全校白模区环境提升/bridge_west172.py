"""Assemble the west gate with the same native tree protection used by the campus."""
from pathlib import Path
import bpy,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import edition171 as ed,plant_guard172 as guard
from phase171 import *
def main():
    key='west_lake_gate'
    if 'build'in sys.argv:
        work=ed.link_life
        def using_live_anchors(s,k):
            q=guard.apply(s);assert q['passed'],q
            print('confirmed building interference',q['individuals'],flush=True)
            return work(s,k)
        ed.link_life=using_live_anchors
        ed.build(key)
    else:
        ed.verify(key)
        doc=VER/'装配复验'/(key+'.json')
        a=read(doc)
        a['overgrown_occlusion']=guard.review(bpy.context.scene)
        assert a['overgrown_occlusion']['passed']
        write(doc,a)
if __name__=='__main__':main()
