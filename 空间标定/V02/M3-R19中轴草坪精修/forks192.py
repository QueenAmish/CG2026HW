from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collars192 import *
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(str(target),link=False)as(src,dst):
 dst.objects=[n for n in src.objects if n.startswith('冠形 ')and '梢叶'not in n]
out=[]
candidate=read(QA/'191实景树位.json')
for o in dst.objects:
 if o is None or o.get('r191_role')!='wood':continue
 bpy.context.scene.collection.objects.link(o);bpy.context.view_layer.update()
 j=o['r191_tree']
 out.append(prep(o,100+j,candidate[j]['point']))
dump(proof/'存量重点树连通.json',out)
note('trees done',len(out))
