"""Site pass after viewing the first three physical revisions."""
import sys,bpy,math,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
from compose162 import checkpoint,execute,reload,P3
from mathutils import Matrix,Vector
import lamps162,weather162,porch162,edgework162
from math import atan2
P4=WORK/'样板四修.blend'
def photo(s):
    field=read(DATA/"伍沾德堂东门重投影.json")
    col=bpy.data.collections.new("R16.2 · 实景与微距复核");s.collection.children.link(col)
    shots=[]
    def add(name,matrix,lens):
        d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);col.objects.link(o)
        o.matrix_world=Matrix(matrix);d.lens=lens;d.sensor_fit='HORIZONTAL';d.sensor_width=36.
        d.clip_start=.025;d.clip_end=2850.
        o['component_id']="R162/CAMERA/"+name.split('_')[0];o['evidence_state']="inferred"
        shots.append(o.name);return o
    v=add(field['name'],field['matrix'],field['lens']);v["evidence_state"]="photo_estimated";v["source_record_id"]=field["reference"]
    def look(k,a,b,lens):
        mat=(Vector(b)-Vector(a)).to_track_quat("-Z","Y").to_matrix().to_4x4()
        mat.translation=Vector(a);return add(k,mat,lens)
    look("J02_铜像厅接待手边",porch162.loc(-7.71,-3.89,9.835),porch162.loc(-8.80,-3.55,9.317),37.)
    look("J03_坡脚林缘", (314.86,355.47,9.501),(314.74,356.55,9.235),49.)
    look("J04_草下土层",(57.30,428.46,9.001),(57.989,428.76,8.823),54.)
    look("J05_铸字门廊仰视",porch162.loc(9.72,-2.61,8.853),porch162.loc(4.8,.076,11.894),29.)
    look("J06_檐下绿釉花钵",porch162.loc(3.19,-2.14,9.32),porch162.loc(1.18,-3.23,8.99),58.)
    look("J07_门厅返望校道",porch162.loc(-3.53,.07,10.02),porch162.loc(12.,.0,8.859),25.)
    look("J08_连片南望",(214.,724.,170.),(162.,436.,6.),32.8)
    look("J09_道路过渡与牌楼", (151.46,741.5,5.12),(185.7,692.52,6.02),39.)
    look("J10_丰盛堂东庭停放架",(40.62,433.69,10.16),(44.43,431.6,9.48),43.)
    look("J11_北门远望二沙岛", (191.50,745.25,5.02),(164.,1368.,13.),41.)
    for o in s.objects:
        if o.type=="CAMERA" and o.data.clip_end<2100:o.data.clip_end=2850.
    return shots
def evening(s):
    # Most late-night lamp pools run on the active path. Reduce the number of lit service posts.
    vectors={'SY-01':(2.12,-.51),'SY-02':(-.9,-.75),'SY-03':(-.5,-.58),'LN-02':(-.93,.22),'LN-03':(.86,-.19)}
    owners={key(o):o for o in s.objects}
    for r in read(lamps162.DOC)['placements']:
        k=r['id'];xyz=Vector(r['xyz']);post=owners[lamps162.A+k];lamp=owners[lamps162.A+k+'/DOWN']
        u,v=vectors.get(k,(math.sin(xyz.y*.7),math.cos(xyz.y*.7)))
        direction=Vector((u,v,0.)).normalized()
        # Tangential mount under the outer ring. The old point was inside the opaque pole.
        lamp.location=xyz+Vector((0,0,2.925))+direction*.114
        lamp.rotation_euler=(direction*1.12+Vector((0.,0.,-2.925))).to_track_quat("-Z","Y").to_euler()
        lamp.data.shadow_soft_size=.063
        state=r['late'] or k in ('SY-01','LN-03','NL-03')
        if state!=r['late']:
            src=next(u for u in s.objects if u.type=='MESH' and u.get('role')=='garden_lamp_pole' and u.data.name.endswith('1'))
            post.data=src.data
        lamps162.power(s,lamp.data,'energy',lamps162.NIGHT,0.,70.,49. if state else 0.)
    for o in s.objects:
        if o.type!='LIGHT' or not key(o).startswith(lamps162.A+'E586/'):continue
        u=(o.location-porch162.P).dot(porch162.U)
        lamp=o.data;lamp.shadow_soft_size=.028
        # The front group projects a short pool onto the actual landing.
        if u>2.1:
            o.rotation_euler=(porch162.U*1.52-porch162.Z*3.1).to_track_quat('-Z','Y').to_euler()
            lamps162.power(s,lamp,'energy',lamps162.ENTRY,0.,18.6,13.7)
        else:lamps162.power(s,lamp,'energy',lamps162.ENTRY,0.,12.1,8.4)
    s['R16.2 · 曝光自动']=1
    # Camera values in display stops. No geometry or material is selectively altered per view.
    weather162.driver(s,s.view_settings,'exposure','(.24 + .31*cloud) if ph<0.5 else (.65 if ph<1.5 else 1.72)')
    status={}
    for phase,cloud in [(0,0),(0,1),(1,0),(2,0),(0,0)]:
        weather162.set_state(s,phase,cloud);s.view_layers[0].update()
        watts={key(o):o.data.energy for o in s.objects if o.type=='LIGHT' and key(o).startswith(lamps162.A)}
        status[f'{phase}/{cloud}']={"on":sum(v>.01 for v in watts.values()),"energy":sum(watts.values()),"ev":s.view_settings.exposure}
    return status
def go():
    s=reload(P3,"样板三修")
    rec={}
    execute("cameras",rec,lambda:photo(s))
    execute("lights",rec,lambda:evening(s))
    execute("entrance",rec,lambda:porch162.placement(s))
    execute("micro",rec,lambda:edgework162.apply(s))
    s.view_layers[0].update()
    checkpoint(s,P4,rec,"样板四修")
if __name__=="__main__":go()
