import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from land20 import *
from mathutils.bvhtree import BVHTree
from mathutils import Vector
def export(k):
 s=op(OUT19/file_for(k))
 parts=read(SHAPES/(k+'.json.gz'))['parts']['R17_Out_'+k]
 idx=[];out={};bank={};dg=bpy.context.evaluated_depsgraph_get()
 for a,role,n,st,count,j,faces,r in parts:
    o=s.objects.get(n)
    if o is None or o.type!='MESH':continue
    if not re.search(r'(?i)ground|approach|platform|stair|foundation|foot|tread|site|plinth|cross|deck|底|地面|台阶|柱脚|front|entry|podium|pav|porch|portico|step|apron|landing|exterior',a+' '+role):continue
    if re.search(r'(?i)core|stair.*L[2-9]|room|interior|roof|RF-|wall.*south|furniture|sign|light|railing|handrail|guard|screen|vent|glass|trim|door|arch|letter|coping|opening|gate',a+' '+role):continue
    if not n in bank:
        m=o.data;m.calc_loop_triangles();f=np.empty((len(m.loop_triangles),3),'i');ix=np.empty(len(f),'i')
        m.loop_triangles.foreach_get('vertices',f.ravel());m.loop_triangles.foreach_get('polygon_index',ix)
        bank[n]=(xyz(o),f,ix)
    v,f,ix=bank[n]
    t=v[f[(ix>=j)&(ix<j+faces)]]
    if not len(t):continue
    x=t.min((0,1));y=t.max((0,1))
    if x[2]>29 or y[2]<1:continue
    num='t'+str(len(idx))
    out[num]=t
    idx.append(dict(key=a,role=role,name=n,num=num,lo=x,hi=y))
 write(TMP/(k+'.json'),idx)
 np.savez_compressed(TMP/(k+'.npz'),**out)
 print(k,len(idx))
if __name__=='__main__':
 for k in ('000284','000296','000004','000220','000295','000288','000127','000278'):export(k)
