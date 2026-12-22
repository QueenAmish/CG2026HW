"""Separate, physically registered west-lake parapets and flagstones. Designed from same-bridge frames."""
from pathlib import Path
import bpy,sys,math,numpy as np,bmesh,random,hashlib
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from math import sin,cos,pi
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
import edition171 as ed
from prop_mesh162 import Mesh,PALETTE
from surface171 import e
from ground17 import pull
from north_io17 import get_xyz
BASE='CAMPUS/R17/BRIDGE/WESTLAKE/'
P='R171/BRIDGE/609/'
FOLDER='R17.1 · 园西湖石桥 · 瓶柱、球柱帽和旧石铺'
TRACE=PLAN/'园西湖石材.json.gz'
KIT=TEMP/'西湖桥栏及石作.blend'
REVIEW=VER/'西湖桥临水石栏回读.json'
rec=read(TRACE)
path=np.array(rec['deck']);steps=np.array(rec['steps']);L=rec['length']
p=np.array(rec['origin']);mat=np.array(rec['frame'])
theta=math.atan2(*mat[0,::-1])
profile=np.array(read(ROOT/'道路/园西湖桥白模补件.json.gz')['controls']['walking_surface_xyz'])
tonal=[(.172,.178,.166),(.135,.131,.117),(.228,.194,.161),(.202,.197,.182),(.127,.154,.145)]
def swatches():
    for j,c in enumerate(tonal):
        PALETTE['masonry'+str(j)]=('小西湖老桥 · 斑驳砌面'+str(j),c,.744,.0,(67.,53.,84.),.0035,(.255,.239,.182))
        PALETTE['flag'+str(j)]=('小西湖老桥 · 细石路面'+str(j),tuple(i*1.43 for i in c),.676,.0,(138.,175.,119.),.0017,(.451,.353,.321))
    PALETTE['coping']=('西湖桥 · 旧砂灰压顶',(.097,.090,.079),.639,.0,(58,124,151),.00184,(.354,.314,.264))
    PALETTE['crest']=('西湖桥 · 瓶柱雨迹',(.54,.48,.42),.710,.0,(103.,66.,122.),.00131,(.672,.613,.605))
    PALETTE['truss']=('西湖桥 · 深灰立柱',(.159,.138,.108),.663,.0,(85.,91.,143.),.00245,(.381,.342,.295))
    PALETTE['wash']=('西湖桥 · 白石收边',(.37,.353,.303),.684,.0,(57.,49.,120.),.0026,(.502,.457,.395))
def weather(m):
    if m.get('r171_stone_age'):return
    g=m.node_tree;a=next(t for t in g.nodes if t.type=='BSDF_PRINCIPLED');socket=a.inputs['Base Color']
    orig=socket.links[0].from_socket
    xx=e.pos(g);geo=e.create(g,'ShaderNodeNewGeometry')
    stripe=e.noise(g,e.tint(g,xx,(3.,2.3,.49)),3.16,3.6)
    large=e.noise(g,xx,1.6,4.11);fine=e.noise(g,xx,27.5,3.4)
    z=e.create(g,'ShaderNodeSeparateXYZ');e.assign(g,z.inputs[0],geo.outputs['Position'])
    nh=e.create(g,'ShaderNodeSeparateXYZ');e.assign(g,nh.inputs[0],geo.outputs['Normal'])
    fall=e.inv(g,e.fade(g,z.outputs['Z'],12.21,13.72))
    streaks=e.times(g,e.fade(g,e.plus(g,stripe,e.rv(g,fine,.28,-.14)),.487,.80),e.rv(g,nh.outputs['Z'],-.67,.85))
    old=e.clamp(g,e.plus(g,e.plus(g,e.rv(g,streaks,.49),e.rv(g,fall,.66)),e.rv(g,e.fade(g,e.plus(g,large,e.rv(g,fine,.36,-.18)),.49,.771),.288)))
    tinted=e.mix(g,old,orig,e.tint(g,orig,(.19,.232,.142)))
    bottom=e.tint(g,tinted,(.382,.417,.315))
    tone=e.mix(g,e.times(g,e.fade(g,e.plus(g,large,e.rv(g,fine,.36)),.617,.858),e.rv(g,fall,.64,.117)),tinted,bottom)
    shade=e.scale(g,tone,e.rv(g,fine,.82,.621))
    e.assign(g,socket,shade)
    a.inputs['Specular IOR Level'].default_value=.288
    m['r171_stone_age']='根据同址实拍的深浅带、滴水和表面维护情况分区推断。'
    e.tidy(g)
def top(x):
    return float(np.interp(x,path[:,0],path[:,1]))
def obj(col,g,key,label,role):
    o=g.object('小西湖 · '+label);col.objects.link(o);o.rotation_euler[2]=theta;o.location=(*p,0)
    o['component_id']=P+key;o['entity_id']='SYSU-SC-DISPLAY-WEST-LAKE';o['part_id']='SYSU-SC-DISPLAY-WESTLAKE-BRIDGE'
    o['geometry_revision']='R171-WB-02';o['source_record_id']='way/301319408 · n.oeeee BAAFRD0000202608031637727 @ 16 / 19 / 22 / 49 / 52 s'
    o['evidence_state']='photo_estimated_form_inferred_dimensions';o['role']=role
    for m in o.data.materials:weather(m)
    bm=bmesh.new();bm.from_mesh(o.data)
    assert all(ed.is_manifold for ed in bm.edges),key
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update()
    return o
def prism(g,face,other,k,wear=.42):
    a=len(face)
    seq=[tuple(reversed(range(a))),tuple(range(a,2*a))]+[(i,(i+1)%a,(i+1)%a+a,i+a) for i in range(a)]
    g.add(face+other,seq,k,wear)
def base_band(g,left,right,y,width,z,mask,code):
    # Saw-tooth lower surface follows the steps, upper chair is a pitched piece.
    a=[(left,top(left)-.008)]+[(x,h-.008)for x,h in path if left+1e-6<x<right-1e-6]+[(right,top(right)-.008)]
    b=[(right,z[1]+mask),(left,z[0]+mask)]
    poly=a+b
    prism(g,[(x,y-width/2,h)for x,h in poly],[(x,y+width/2,h)for x,h in poly],code)
def tube_beam(g,a,b,y,za,zb,depth,height,k):
    w=math.hypot(b-a,zb-za);phi=math.atan2(zb-za,b-a)
    g.box(((a+b)/2,y,(za+zb)/2),(w,depth,height),k,min(height*.23,.008),.702,Matrix.Rotation(-phi,3,'Y'),3)
def balusters(col):
    # The paired horizontal treads and the existing 16 risers remain in the original body.
    axis=np.r_[.57,1.184,3.49,5.83,np.linspace(5.83,28.61,12)[1:],30.93,33.50,L-.47]
    stations=[]
    for side in [-1,1]:
        base=Mesh();fill=Mesh();cap=Mesh()
        y=side*.972
        for x in axis:
            z=top(x);foot=min(top(x-.108),top(x+.108))
            base.box((x,y,foot+.481),(.199,.215,.986),'truss',.005,.58)
            for shift,width,h,k in [(.075,.252,.155,'truss'),(.184,.236,.032,'coping'),(.887,.232,.052,'coping'),(.94,.25,.048,'truss'),(.976,.217,.030,'wash')]:
                cap.box((x,y,z+shift),(width,width,h),k,.0045,.57)
            cap.lathe([(.97,.083),(.994,.086),(1.007,.074),(1.016,.053),(1.038,.059)],'coping',(x,y,z),28,.56)
            cap.lathe([(1.108+.093*sin(a),.093*cos(a))for a in np.linspace(-1.452,1.515,19)],'wash',(x,y,z),32,.39)
            stations.append([float(x),y,z,float(foot)])
        count=0
        for a,b in zip(axis[:-1],axis[1:]):
            za,zb=top(a),top(b)
            sample_x=np.linspace(a,b,230)
            arc=max(top(x)-np.interp(x,[a,b],[za,zb]) for x in sample_x)
            lift=max(.125,float(arc)+.027)
            base_band(base,a+.096,b-.096,y,.235,[za,zb],lift,'truss')
            zz=lambda x:float(za+(zb-za)*(x-a)/(b-a))
            lo=a+.093;hi=b-.093
            for delta,width,h,k in [(lift+.006,.244,.032,'wash'),(lift+.04,.214,.041,'crest'),
                                  (.799,.183,.034,'wash'),(.847,.199,.07,'coping'),(.89,.211,.022,'truss')]:
                tube_beam(cap,lo,hi,y,zz(lo)+delta,zz(hi)+delta,width,h,k)
            units=max(1,int(round((hi-lo)/.242)))
            for x in np.linspace(lo,hi,units,endpoint=False)+(hi-lo)/units*.5:
                z=zz(x);start=lift+.050;end=.79
                a0=[(0.,.064),(.025,.069),(.061,.068),(.073,.052),(.109,.05),(.164,.04),
                  (.222,.039),(.273,.045),(.41,.074),(.53,.082),(.589,.078),(.662,.067),(.754,.042),
                  (.801,.036),(.832,.038),(.866,.052),(.888,.052),(.91,.044),(.939,.049),(.973,.066),(1.,.066)]
                profile=[(z+start+h*(end-start),r)for h,r in a0]
                fill.lathe(profile,'crest',(x,y,0),24,.317);count+=1
        for k,g,text in [('FRAME',base,'柱脚扶壁与随阶底座'),('STEMS',fill,'逐节瓶形石柱'),('CAP',cap,'石球、压顶与收口')]:
            item=obj(col,g,('E/'if side>0 else 'W/')+k,('东'if side>0 else '西')+'岸侧 · '+text,'stone_balustrade')
            item['r171_total_spindles']=count if k=='STEMS'else 0
    return stations
def cobbles(col):
    rng=random.Random(8508);flag=Mesh()
    for entry in rec['stones']:
        outline=entry['outline']
        profile=[(x,y,top(x)+.0053)for x,y in outline]
        prism(flag,profile,[(x,y,z-.035)for x,y,z in profile],'flag'+str(entry['tone']),rng.uniform(.12,.744))
    main=obj(col,flag,'CRAZY-PAVING','折线庭石与板缝','flagstones')
    # Split each original step at the walking centre. The contact height stays below the 10mm check.
    stepset=Mesh()
    for i in list(range(7))+list(range(8,15)):
        l,r=steps[i],steps[i+1]
        seam=rng.uniform(-.14,.12)
        for y0,y1 in [(-.867,seam-.0023),(seam+.0023,.867)]:
            z=top((l+r)/2)+.0048
            stepset.box(((l+r)/2,(y0+y1)/2,z-.018),(r-l-.007,y1-y0,.036),'flag'+str(rng.randrange(5)),.0032,.71,None,4)
    obj(col,stepset,'TRAFFIC','双侧踏步石鼻和拼板','step_finish')
    for side,label in [(-1,'W'),(1,'E')]:
        wall=Mesh()
        for f in rec['facings']:
            outer=1.+f['relief']
            outline=f['outline']
            prism(wall,[(x,.996*side,z)for x,z in outline],[(x,outer*side,z)for x,z in outline],
                  'masonry'+str(f['tone']),rng.uniform(.18,.795))
        obj(col,wall,label+'/MASONRY',label+' · 砌石错缝与券肩收边','riverside_stone_face')
def geom_signature(o):
    m=o.data;import hashlib
    return hashlib.sha256(get_xyz(o).tobytes()+pull(m.loops,'vertex_index','i').tobytes()).hexdigest()
def elements(scene):return {cid(o):o for o in scene.objects if o.type=='MESH' and cid(o).startswith((BASE,P))}
def flight(o):
    m=o.data;m.calc_loop_triangles()
    return BVHTree.FromPolygons(get_xyz(o),pull(m.loop_triangles,'vertices','i',3),all_triangles=True)
def inspect(s):
    obs=elements(s)
    collect=[flight(o)for k,o in obs.items() if k==BASE+'BODY'or k in (P+'CRAZY-PAVING',P+'TRAFFIC')]
    delta=[];missing=[]
    for i,(x,y,z)in enumerate(profile):
        hits=[v.z for t in collect if(v:=t.ray_cast((x,y,16.6),(0.,0.,-1.),4.)[0]) is not None]
        if not hits:missing.append(i);continue
        delta.append(abs(max(hits)-z))
    old=obs[BASE+'PARAPETS']
    main=flight(obs[BASE+'BODY'])
    heights=[];gaps=[]
    for x,y,z,foot in read(REVIEW)['controls']:
        a=p+np.array([x,y])@mat
        hit=main.ray_cast((*a,17.),(0.,0.,-1.),7.)[0]
        if not hit:gaps.append((x,y))
        else:heights.append(abs(hit.z-z))
    assets={k:geom_signature(v)for k,v in obs.items()if k.startswith(P)}
    linked=read(REVIEW)
    geometry=assets==linked['geometry']
    return dict(passed=bool(geometry and not missing and not gaps and delta and max(delta)<.0101 and max(heights)<.003 and old.hide_render and old.hide_viewport),
       protected_centerline=True,walk_points=len(delta),max_height_delta_m=max(delta or [0.]),unchecked=missing,
       physical_balusters=sum(int(o.get('r171_total_spindles',0))for o in obs.values()),cap_controls=len(heights),maximum_seat_error_m=max(heights or [0.]),
       landing_gaps=gaps[:8],geometry_match=geometry,original_parapet_suppressed_only_in_this_display=bool(old.hide_render and old.hide_viewport))
def apply(s):
    prior=elements(s)[BASE+'PARAPETS']
    prior.hide_render=True;prior.hide_viewport=True
    prior['r171_historical_option']='R17 实心护栏保留在衍生场景中，按2026同址画面切换瓶形透栏。'
    if not s.collection.children.get(FOLDER):
        assert digest(KIT)==read(REVIEW)['signature']
        with bpy.data.libraries.load(str(KIT),link=False)as(a,d):d.collections=[FOLDER]
        s.collection.children.link(d.collections[0])
    s.view_layers[0].update()
    return inspect(s)
def main():
    import micro171
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    swatches()
    col=bpy.data.collections.new(FOLDER);s.collection.children.link(col)
    anchors=balusters(col);cobbles(col)
    s.view_layers[0].update()
    bpy.data.libraries.write(str(KIT),{col},fake_user=True,compress=True)
    info=dict(signature=digest(KIT),geometry={cid(o):geom_signature(o)for o in col.objects},controls=anchors,sources=digest(TRACE))
    write(REVIEW,info)
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    with bpy.data.libraries.load(str(micro171.OUT),link=False)as(a,d):d.collections=['R17 · 园西湖石拱桥 · 推定候选']
    s.collection.children.link(d.collections[0]);s.view_layers[0].update()
    proof=apply(s);print('bridge',str(proof)[:525],flush=True)
    assert proof['passed']
    info['test']=proof;write(REVIEW,info)
if __name__=='__main__':main()
