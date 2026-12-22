from pathlib import Path
import sys,bpy,collections
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context1910 import *
from probe19 import xyz,Surface
from base19 import note
def run():
 assert sha(M9)==s199==check9('交付汇总')['sha']==check9('林下独立复验')['sha']
 s=openfile(M9);h=Surface(s)
 pack={i.name:[i.filepath,i.source,bool(i.packed_file)]for i in bpy.data.images}
 dump(T10/'audit-media.json',dict(images=pack,texts=[[i.name,i.filepath]for i in bpy.data.texts],libraries=len(bpy.data.libraries),fonts=[[i.name,i.filepath]for i in bpy.data.fonts],absolute=[p for p in bpy.utils.blend_paths(absolute=False)if p and not p.startswith('//')][:22]))
 plots={}
 for name,(x1,x2,y1,y2,k) in {'305':(-11.7,11.7,5.,15.6,.12),'501':(-9.1,9.1,5.4,12,.122),'axis':(61.,71.,-74.,-56.,.096)}.items():
    o,m=frame(name);g=[]
    for y in np.arange(y1,y2,k):
        for x in np.arange(x1,x2,k):
            a,b=np.array([x,y])@m+o
            z,t,n,*r=h.hit(a,b,26.,10.)
            g.append((x,y,z,t=='soil',t=='road'))
    np.save(T10/(name+'.npy'),np.array(g))
    plots[name]=[len(g),sum(t[2]<0 for t in g)]
 for o in s.objects:
    if o.type!='MESH':continue
    if o.name.endswith('石板 016')or o.name.startswith('分区 35 ·') or key(o)=='R196/091/前廊北门双柱及梁头':
        m=o.data;f=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',f);st=np.empty(len(m.polygons),'i');m.polygons.foreach_get('loop_start',st)
        c=st.copy();m.polygons.foreach_get('material_index',c)
        np.savez(T10/(o.name.replace('/','-')+'.npz'),v=xyz(o),loop=f,st=st,c=c,mats=[u.name for u in m.materials])
    if o.name.startswith('分区 35 ·')and '叶冠'in o.name:
        a=frames[91].inv(xyz(o));note(o.name,len(a),a.min(0),a.max(0))
 keep10('原场地预审',dict(base=s199,plots=plots,original=check9('交付汇总'),position='EPSG:32649 · V01',sight=['305NW','501N','axisN','279SW']))
 note('preaudit',plots,len(pack))
if __name__=='__main__':run()
