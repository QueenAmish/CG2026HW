"""Small neutral spatial checks only. Actual derived libraries, world coordinates, no proxies."""
from pathlib import Path
import sys,bpy,math,numpy as np,time
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project17 import *
from views17 import KEYS,steps
from libraries17 import WITH,AUD
STAGE=ROOT/'道路/R17道路白模.blend'
def lib(s,code,home,inner=False,collection=None,link=True):
    f=home/(code+'.blend');names=['Exterior_'+code]
    if inner:names.append('Interior_'+code)
    with bpy.data.libraries.load(str(f),link=link,relative=True) as (a,b):
        assert set(names)<=set(a.collections),(code,a.collections)
        b.collections=names
    parent=collection or s.collection
    for col in b.collections:parent.children.link(col)
    return b.collections
def cam(s,k,it):
    eye=Vector(it['eye']);aim=Vector(it['aim'])
    n=k+'_'+it["name"]
    o=bpy.data.objects.new(n,bpy.data.cameras.new(n));o.location=eye
    o.data.lens=it['lens'];o.data.sensor_width=36.;o.data.sensor_fit='HORIZONTAL'
    o.data.clip_end=3900.;o.data.clip_start=.032
    o.rotation_euler=(aim-eye).to_track_quat('-Z','Y').to_euler()
    if it.get("ortho"):
        o.data.type='ORTHO';o.data.ortho_scale=it['ortho']
    s.collection.objects.link(o);o["component_id"]="R17/CHECK/"+k;s.camera=o;s.view_layers[0].update()
    return o
def inspect(group,exact,review_dir='白模机位'):
    desc=read(PRE/'分区放行.json')['regions'][group]
    files=desc["parts"];keys=steps()
    sub={k:d for k,d in keys.items() if d['group']==group and (not exact or k in exact)}
    if not sub:return
    folder=PRE/review_dir/group;folder.mkdir(exist_ok=True,parents=True)
    rec={'group':group,'base':digest(STAGE),'buildings':{},'images':{}}
    path=folder/'回读.json'
    if path.is_file():
        prior=read(path)
        if prior['base']==rec["base"]:rec['images']=prior['images']
    early=[i for k,v in sub.items() for i in v["interior"]]
    bpy.ops.wm.open_mainfile(filepath=str(STAGE),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.render.engine='BLENDER_WORKBENCH';s.render.resolution_percentage=100
    proxies=bpy.data.collections.get("全校林荫 · 分枝树冠试配")
    if proxies:proxies.hide_viewport=True;proxies.hide_render=True
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
    s.display.render_aa='5'
    st=s.display.shading;st.type='SOLID';st.light='STUDIO';st.studio_light='outdoor.sl'
    st.show_cavity=True;st.cavity_type="BOTH";st.color_type="MATERIAL";st.show_shadows=False
    st.show_specular_highlight=False;st.cavity_ridge_factor=.55;st.cavity_valley_factor=.60
    s.view_settings.view_transform="Standard";s.view_settings.look="None";s.view_settings.exposure=0
    s.render.film_transparent=False;s.world.color=(.68,.74,.78)
    # For high-object-count residential lots keep only those in the selected eye neighbourhood.
    allidx=read(PRE/'R09部件实网格.json')
    zone=[];loaded=[]
    for b in files:
        q=read(R09/'装配记录'/(b+'.json'));box=np.array(q['bounds_xyz']);zone.append(box)
        if not (AUD/(b+'.json')).exists():raise ValueError('no registered readback '+b)
        if group=='east_residences' and min(np.linalg.norm(box.mean(0)[:2]-np.array(t['aim'])[:2]) for t in sub.values())>186.:continue
        f=WITH/(b+'.blend');rec['buildings'][b]=digest(f)
        assert rec['buildings'][b]==read(AUD/(b+'.json'))['white_sha256']
        lib(s,b,WITH,inner=b in early)
        loaded.append(b)
    print("read",group,len(loaded),len(s.objects),flush=True)
    # Original access axes and projected contacts; no object is moved to stage the photographs.
    if not exact:
        a=np.min(zone,axis=(0,1));b=np.max(zone,axis=(0,1));cen=((a+b)/2)
        sub['TOP_'+group]=dict(name="俯视",eye=[*cen[:2],850.],aim=cen.tolist(),lens=32,ortho=max(1.12*(b[0]-a[0]),1.27*(b[1]-a[1])),interior=[],source="登记部件包络")
    for k,q in sub.items():
        v=cam(s,k,q)
        s.render.resolution_x,s.render.resolution_y=((1240,1040) if k.startswith('TOP_') else (1056,660))
        out=folder/(v.name+'.png');s.render.filepath=str(out)
        bpy.ops.render.render(write_still=True)
        rec["images"][k]={**q,'file':out.name,'sha':digest(out),'matrix':[list(r) for r in v.matrix_world]}
        write(path,rec)
    print("verified white views",group,len(rec["images"]),flush=True)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    inspect(args[0],args[1:])
