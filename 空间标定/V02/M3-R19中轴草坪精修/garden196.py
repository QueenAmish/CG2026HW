"""Position-specific crowns and planter edges. Never move the terrain to fit a plant."""
from pathlib import Path
import sys,bpy,bmesh,numpy as np,math,random
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe19 import xyz,key,Surface,Vector,note
from grove194 import tree,Geometry,flat,UP,leaflet,leafmat
from flora193 import palm
from module195 import surface,columns
from context196 import *
from math import sin,cos,pi,tau
def upright(s,h,p,group):
 # Each crown is tied to an explicit station. Frame u runs to the facade, v to the viewer's left.
 import grove194
 base=grove194.frame_local
 def build(n,x,y,name,rad,paths,kind,seed,reference):
     if n:
         f=frames[n];C=f.xy(x,y);U=-f.b;V=f.a
     else:
         C=np.array([x,y]);U=np.array([.16,.987]);V=np.array([-.987,.16])
     grove194.frame_local=lambda k:(C,U,V)
     try:r=tree(s,group,h,'04',name,0,0,rad,paths,kind,seed)
     finally:grove194.frame_local=base
     for ob in list(group.objects)[-3:]:
         ob['source']=reference;ob['geometry_revision']='R19.6';ob['part_id']='R196-PLANT';ob['component_id']=key(ob).replace('R194/GARDEN/04','R196/PLANT')
         if ob.get('r194_role')=='trunk':r['key']=key(ob)
     r['basis']=reference;return r
 info=[]
 info.append(build(81,4.81,7.93,'501 · 斜向高枝',.242,[
    (-1,0,1,[(.03,-.04,.74),(.076,-.32,1.59),(.031,-.53,2.8),(-.21,-.628,3.77)]),
    (0,13,.79,[(.15,-1.374,3.53),(.41,-2.137,4.15),(.646,-2.88,5.177),(.84,-3.776,6.08),(.71,-4.85,8.341)]),
    (0,-1,.81,[(-.26,-.971,4.436),(-.178,-.733,6.338),(-.45,-1.423,8.22),(-1.371,-1.74,10.376)]),
    (0,17,.669,[(-.502,.626,4.077),(-.559,1.262,5.313),(-1.177,2.521,6.013),(-1.961,3.461,8.384)]),
    (2,6,.377,[(-.571,-1.618,5.481),(-1.613,-2.57,6.179),(-2.567,-4.24,7.215)]),
    (2,10,.533,[(-1.66,-.638,6.761),(-3.258,.461,7.29),(-4.373,.685,8.302)])],'silver',501213,'501-N. Photo-estimated trunk offset, fork and crossing limb. Crown depth inferred.'))
 for ob in list(group.objects)[-3:]:
    # Visible in the 501 front photograph are the upper branches, not a dense leaf curtain.
    v=xyz(ob);base0=np.array(info[-1]['base'])
    if ob.get('r194_role')=='leaves':
        bm=bmesh.new();bm.from_mesh(ob.data);rng=random.Random(50166)
        bmesh.ops.delete(bm,geom=[a for a in bm.verts if a.co.z<base0[2]+7.25 or rng.random()<.53],context='VERTS')
        bm.to_mesh(ob.data);bm.free();ob.data.update()
    elif ob.get('r194_role')=='trunk':
        q=ob.data.materials[0]
        from refine192 import material
        ob.data.materials[0]=material(bpy.data.materials['R17 · CC0 扫描树皮 · pale'])
 info.append(build(0,68.541,-65.197,'逸仙路 · 右岸横展',.401,[
    (-1,0,1,[(.099,-.026,.49),(.21,.062,1.117),(.331,-.074,1.83),(.419,.087,2.526)]),
    (0,13,.857,[(.318,.808,2.769),(.537,1.97,3.83),(1.239,3.034,4.065),(2.273,4.37,4.686),(3.75,4.971,6.163)]),
    (0,15,.753,[(-.481,-.923,3.15),(-.755,-1.51,4.05),(-1.383,-2.386,5.58),(-1.77,-2.693,6.922)]),
    (1,12,.461,[(.197,2.661,4.69),(-.548,3.27,5.094),(-1.73,5.34,6.69)]),
    (0,-1,.763,[(1.413,.288,3.625),(1.672,-.34,5.992),(2.902,.426,7.616),(3.12,.076,8.244)]),
    (2,7,.544,[(-1.326,-2.611,4.121),(-2.056,-3.73,5.57),(-2.947,-4.35,7.34)]),
    (1,7,.494,[(1.476,1.161,4.934),(1.63,2.07,6.516),(1.92,1.93,7.53)])],'fork',130047,'Avenue-02. First right crown on the northward approach. Inferred trunk offset outside road.'))
 # Fan palm pair in the north courtyard. Diagonal stem and fine brown skirt face the public walk.
 seats=[]
 for u,v,H,dx,dy in [(2.912,9.72,7.698,-.761,.338),(-3.078,6.592,8.073,.431,-.196)]:
    xy=frames[91].xy(u,v);z,hst,*_=h.hit(*xy,24.,15.);assert hst=='soil'
    seats.append(('35',[*xy,z],H,'fan',dx,dy))
 palm(s,group,seats)
 for j,ob in enumerate(list(group.objects)[-4:]):
    ob['source']='305-NW';ob['component_id']='R196/PALM/'+str(j);ob['part_id']='R196-PLANT';ob['geometry_revision']='R19.6'
 journal('分枝与棕榈定位',dict(trees=info,palms=seats))
def layer(s,h,group):
 mats=[leafmat('春夏细枝'+str(i),c)for i,c in enumerate([(.025,.093,.032),(.069,.17,.032),(.091,.14,.049),(.172,.264,.061),(.096,.183,.05),(.061,.132,.043),(.229,.22,.036)])]+[surface('oldwood')]
 rng=random.Random(61502);U=rng.uniform;plants=[];g=Geometry()
 for n,spans in [(81,[(-7.6,-1.92,5.855,7.61,61),(1.92,7.61,5.895,7.61,57)]),(91,[(-9.57,-2.82,5.64,7.81,17),(2.869,6.794,5.54,8.344,11)]),(89,[(-6.242,-.746,8.75,9.597,18)]),(80,[(-9.26,-7.38,-6.412,1.06,19)])]:
    for a,b,c,d,count in spans:
        for j in range(count):
            u=U(a,b);v=U(c,d);x,y=frames[n].xy(u,v)
            z,kind,*_=h.hit(x,y,24.,10.)
            if kind!='soil':continue
            size=U(.244,.526) if n==81 else U(.121,.353)if n!=89 else U(.223,.373)
            root=Vector((x,y,z-.039));plants.append([n,u,v,root.z,size])
            for k in range(12):
                ang=k*2.399963+U(-.303,.341);lead=flat(ang);end=root+lead*U(.077,.854)*size+UP*size*U(.783,1.53)
                if n==89:
                    end=root+lead*U(.86,1.23)*size+UP*size*U(1.08,1.78)
                mid=root.lerp(end,.48)-lead*.027
                g.tube([root,mid,end],[.007,.004,.002],5,rng,7)
                for u1 in range(10):
                    t=U(.21,1.);p=mid.lerp(end,t)
                    leaflet(g,p,ang+(u1%2-.45)*1.57,U(-.31,1.6),rng,U(.058,.171)if n!=89 else U(.16,.318),U(.032,.071),rng.choice([0,0,1,2,3,3,4,5,6]))
 o=bpy.data.objects.new('近檐带 · 501常绿木本和旧居叶层',g.mesh('林缘株丛',mats));group.objects.link(o)
 o['source']='501-N / 304-NW / 305-NW';o['evidence_state']='inferred';o['component_id']='R196/FOLIAGE/COURTS'
 journal('院内花木',plants)
def road(s,h,group):
    # Reuse the complete cast lamp mesh including its cap and base. Do not activate it in daylight.
    sample=next(o for o in s.objects if key(o)=='R194/GARDEN/11/林间灯具3')
    src=read(report/'门前构件.json')['lights'][2]['contact']
    r=[]
    for i,(x,y) in enumerate([(76.787,-88.123)]):
        z,typ,*_=h.hit(x,y,22,15);assert typ=='soil'
        q=sample.copy();q.data=sample.data.copy();q.name='黑石屋 · 西南院灯';group.objects.link(q)
        q['component_id']='R196/306/LAMP-S';q['source']='Hei_Shi_Wu_2011-01-16';q['geometry_revision']='R19.6';q['evidence_state']='photo_estimated'
        q.location+=Vector((x,y,z))-Vector(src)
        r.append([key(q),x,y,z])
    P=columns(s,115,'BS-COMMONS-W')
    P.start('榕树根颈弧石边','site',walk='support')
    for a,b,c in [(-5.76,-4.13,1),(-4.95,3.02,-1)]:
        for j in range(18):
            start=.25+j*.144
            vs=[]
            for rad,t in [(1.213,start),(1.356,start),(1.356,start+.14),(1.213,start+.14)]:
                u=a+rad*cos(t);v=b+c*rad*sin(t);x,y=P.frame.xy(u,v);z,kind,*_=h.hit(x,y,22.,15.)
                if kind!='soil':break
                vs.append((u,v,z+.076))
            if len(vs)==4:P.panel(vs if c>0 else vs[::-1],.179,'edge_stone')
    P.end(.003)
    ob=next(t for t in s.objects if key(t)=='BS-E-W-trim')
    # Reuse existing physical leaded cells. Only edit panes inside the arch, preserving the open door.
    mesh=ob.data;cent=np.empty((len(mesh.polygons),3),'f');mesh.polygons.foreach_get('center',cent.ravel())
    M=np.array(ob.matrix_world);v=frames[115].inv(cent@M[:3,:3].T+M[:3,3]);ix=np.empty(len(cent),'i');mesh.polygons.foreach_get('material_index',ix)
    sel=(v[:,2]>23.316)&(v[:,2]<24.549)&(abs(v[:,1]+1.949)<1.237)&np.isin(ix,[7,8,3])
    hues=[(.046,.126,.306),(.52,.199,.034),(.18,.332,.099),(.412,.039,.043)]
    for j,rgb in enumerate(hues):
        mat=mesh.materials[7].copy();mat.name='306 · 券上色玻璃 '+str(j+1)
        bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        if bs.inputs[0].is_linked:mat.node_tree.links.remove(bs.inputs[0].links[0])
        bs.inputs[0].default_value=(*rgb,1);bs.inputs['Transmission Weight'].default_value=.33
        for n in mat.node_tree.nodes:
            if n.type=='BSDF_TRANSPARENT':n.inputs[0].default_value=(*[q**.49 for q in rgb],1.)
        pick=sel&((np.floor((v[:,1]+3.234)*5.16).astype('i')+np.floor((v[:,2]-23.18)*3).astype('i'))%4==j)
        ix[pick]=len(mesh.materials);mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index',ix);mesh.update()
    journal('黑石屋西门',dict(lamp=r,glass_faces=int(sel.sum())))
def adjust(s,h):
    ops=[]
    for n,old,new in [(80,(-13.348,7.273),(-15.768,5.134)),(91,(-10.984,9.226),(-13.391,6.388))]:
        a=frames[n].xy(*old);b=frames[n].xy(*new)
        z,k,*_=h.hit(*b,26.,15.)
        if k!='soil':continue
        for ob in s.objects:
            if ob.type!='MESH' or len(ob.data.polygons)or not 'plant_scale'in ob.data.attributes:continue
            xy=xyz(ob);ix=np.where(np.linalg.norm(xy[:,:2]-a,axis=1)<.024)[0]
            if not len(ix):continue
            pt=[*b,z]
            for j in ix:
                ops.append([n,ob.name,xy[j],pt]);ob.data.vertices[j].co=ob.matrix_world.inverted_safe()@Vector(pt)
            ob.data.update()
    journal('扦插点修正',ops)
def run(s):
 h=Surface(s);adjust(s,h);group=bpy.data.collections.new('R19.6 · 北面树形与入口层次');s.collection.children.link(group)
 upright(s,h,None,group);layer(s,h,group);road(s,h,group)
 s.view_layers[0].update()
