"""Snapshot the actual small mesh helpers needed by the travelling release.
No independent copies of old projects or embedded photographic research are required for rendering."""
from project162 import *
import ast,shutil
SUP=ROOT/'随包工具'
def assemble():
    SUP.mkdir(exist_ok=True)
    rules=[
        (R10/'乔木/tree_geometry.py',None,None),
        (R16/'建筑/超泉/fountain_16.py','from math import cos,radians,sin,tau\nimport numpy as np\nCENTER=np.array((113.63319500670822,334.66372566198703))',['nozzle_layout']),
        (R16/'stream16.py',None,None),
        (R16/'budget16.py','import ctypes',['memory']),
        (R16/'project_r16.py','from project162 import *\nROOT=R16',[]),
        (R16/'living161.py','import bpy,random,math\nimport numpy as np\nfrom math import cos,sin,tau,pi\nfrom mathutils import Vector\nfrom project_r16 import *\nfrom tree_geometry import horizontal\nfrom materials152 import create,bsdf,mix,assign,noise,vector,mathnode\nfrom project162 import read,digest\nZ=Vector((0.,0.,1.))\nBARK="肌理沿干轴"',["unit","bark_material","curve","sample","Timber"]),
        (R12/'植被/site_support.py','import numpy as np\nfrom mathutils.bvhtree import BVHTree',['world_vertices','triangles','bvh','material_indices']),
        (R14/'植被/hedge_369.py','import bpy',['material_wood','group_tree']),
        (R152/'materials152.py','import bpy',['create','assign','mix','bsdf','noise','mathnode','vector'])]
    refs={}
    for src,head,names in rules:
        out=SUP/src.name
        if names is None:shutil.copyfile(src,out)
        else:
            q=src.read_text(encoding='utf-8-sig')
            defns={v.name:v for v in ast.parse(q).body if isinstance(v,(ast.ClassDef,ast.FunctionDef))}
            code='"""Extracted project helpers. See 同源工具.json for the originating file and checksum."""\n'+head+'\n'
            for k in names: code+='\n'+ast.get_source_segment(q,defns[k])+'\n'
            compile(code,str(out),'exec');out.write_text(code,encoding='utf8')
        refs[out.name]=dict(original=src.relative_to(V02).as_posix(),source_file=digest(src),members=names,extracted=digest(out))
    write(SUP/'同源工具.json',refs)
if __name__=='__main__':assemble()
