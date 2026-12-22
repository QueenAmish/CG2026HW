"""Site-specific old trees. Frame x towards the front door and y to the viewer's left."""
from pathlib import Path
import sys,bpy,numpy as np,math,bmesh,random
sys.path.insert(0,str(Path(__file__).resolve().parent))
from center194 import *
from flora193 import Geometry,Bark,leafmat,leaflet,UP,material,Surface,make,group,xyz,key,note,Vector,flat
from avenue192 import smooth,bankof,shoots_on_points
from trees191 import stem
from math import pi,sin,cos,tau
from skin193 import tint
def frame_local(zone):
 if zone=='04':return axes(4)
 return np.array([83.2093,-86.3833]),np.array([.988947,-.14827]),np.array([.14827,.988947])
def pt(zone,u,v):o,x,y=frame_local(zone);return o+u*x+v*y
def tag(o,zone,k,role):
 o['part_id']='R194-PLANT-'+zone;o['component_id']='R194/GARDEN/'+zone+'/'+k;o['geometry_revision']='R19.4';o['entity_id']='CENTRAL-LAWN-194'
 o['source']='lib193_7 / lib193_2 / W26a'if zone=='04'else'chen193_7 / BS-WGB-W / 306 corrected placement'
 o['evidence_state']='inferred';o['r194_role']=role
def put(col,k,zone,m,role):
 o=bpy.data.objects.new(k,m);col.objects.link(o);tag(o,zone,k,role);return o
def wash(m,base):
 m=material(m);m.name='194 · 老树 · '+str(round(base.z,4))
 g=m.node_tree;link=g.links.new
 bs=next(n for n in g.nodes if n.type=='BSDF_PRINCIPLED'and n.outputs[0].is_linked)
 node=g.nodes.new('ShaderNodeAttribute');node.attribute_name='lime_line';node.location=(-520,-990)
 mix=g.nodes.new('ShaderNodeMixRGB');mix.location=(-164,-691)
 s=bs.inputs[0]
 if s.is_linked:link(s.links[0].from_socket,mix.inputs[1])
 else:mix.inputs[1].default_value=s.default_value
 mix.inputs[2].default_value=(.652,.667,.647,1)
 link(node.outputs['Fac'],mix.inputs[0]);link(mix.outputs[0],s)
 return m
def tree(s,col,h,zone,key0,x,y,radius,limbs,form,seed):
 rng=random.Random(seed);U=rng.uniform;lib=zone=='04'
 a,b=pt(zone,x,y);z,t,*_=h.hit(a,b,26.,15.);assert t=='soil',(key0,a,b,z,t)
 main=Vector((a,b,z));origin,A,B=frame_local(zone)
 def to(u,v,w):return main+Vector([*(A*u+B*v),w])
 g=Bark();branch=Bark();bloom=Geometry();tufts=[];lim=[];rad=radius
 for i,(par,seg,r,pts) in enumerate(limbs):
    if par<0:p=main-UP*.175
    else:p=lim[par][seg]
    path=smooth([p]+[to(*v)for v in pts],5);lim.append(path)
    g.bough(path,rad*r,max(.058,rad*r*(.435 if par==-1 else .269)),18 if par==-1 else 11,rng,0,1.42 if par==-1 else 1.09,.116)
    # Thin ribs along irregular bark climb towards the first union.
    if par==-1 or (not lib and i<=2):
        for f in range(9 if par<0 else 4):
            phase=U(0,tau);p=[]
            for l,u in enumerate(path[:14]):
                v=l/(len(path)-1);w=rad*r*(1.-.69*v)
                p.append(u+flat(phase+.34*sin(4*v+f))*w*U(.89,1.01))
            g.bough(p,rad*.125,.023,7,rng)
    if not lib and i in [1,2,4]and rad>.25:
        for l in range(6,len(path)-1,3):
            for j in range(7):
                q=path[l]+UP*(r*rad*(1-.59*l/len(path))*.8)
                leaflet(bloom,q,U(0,tau),U(.18,1.55),rng,U(.11,.32),U(.025,.046),rng.randrange(3))
    if i==0:continue
    # Actual linked shoots are rooted at twig termini. The gap over each door remains open.
    for j in range(7):
        p=path[min(len(path)-1,int((.47+.53*j/6)*(len(path)-1)))]
        az=atan=math.atan2(p.y-main.y,p.x-main.x)+U(.53,1.51)*(1 if j%2 else -1)
        d=flat(az)*U(.92,2.76);q=p+d+UP*U(-.61,1.51)
        q.z=max(q.z,z+4.68 if lib else z+4.65)
        rib=stem(p,q,az,U(-.29,.47),rng,7,.121)
        branch.bough(rib,.068,.021,7,rng,0)
        for j2 in range(6):
            p1=rib[2+j2];angle=az+U(-1.72,1.72)
            q1=p1+flat(angle)*U(.57,1.56)+UP*U(-.86,1.25)
            q1.z=max(q1.z,z+4.23)
            delta=q1-main
            if not lib and delta.x> -x-1.8:q1.x=main.x-x-1.8
            stem1=stem(p1,q1,angle,.179,rng,5,.15);branch.bough(stem1,.024,.006,5,rng)
            for j3 in range(6):
                sz=U(.66,1.12) *(1.03 if lib else .87)
                tufts.append((q1 if j3!=0 else stem1[3],rng.randrange(6),(sz,sz*U(.77,1.31),sz*U(.81,1.11)),(U(-.6,.6),U(-.62,.36),angle+(j3-2)*1.16+U(-.35,.34))))
 roots=0
 for j in range(17):
    v=j*tau/17+U(-.07,.07);d=flat(v);path=[main+d*rad*.58+UP*rad*1.27]
    reach=U(.75,1.55)*min(1.41,rad*2.6)
    for i in range(1,10):
        f=i/9;q=main+d*(rad*.59+reach*f)+flat(v+1.65)*(.085*sin(pi*f*1.4))
        z1,typ,*_=h.hit(q.x,q.y,z+.45,z-.47)
        if typ!='soil' or abs(z1-z)>.38:break
        q.z=z1+.093*(1-f)**2-.025;path.append(q)
    if len(path)>3:
        path[-1].z-=.082;g.bough(smooth(path,2),rad*U(.28,.49),.022,9,rng,0,1.16,.20);roots+=1
 mat=bpy.data.materials['R17 · CC0 扫描树皮 · '+('rough'if lib else'fig')]
 wo=put(col,key0+' · 主干',zone,g.materialize(key0,[material(mat)if lib else wash(mat,main)]),'trunk')
 mesh=wo.data
 s.view_layers[0].update();bpy.context.view_layer.objects.active=wo;wo.select_set(True)
 mesh.remesh_voxel_size=.038 if rad>.3 else .029
 bpy.ops.object.voxel_remesh()
 q=wo.modifiers.new('分叉过渡','SMOOTH');q.factor=.74;q.iterations=6
 bpy.ops.object.modifier_apply(modifier=q.name);wo.select_set(False)
 mesh=wo.data;bm=bmesh.new();bm.from_mesh(mesh);todo=[min(bm.verts,key=lambda v:(v.co-main).length)];touch=set()
 while todo:
    a0=todo.pop()
    if a0 in touch:continue
    touch.add(a0);todo.extend([e.other_vert(a0)for e in a0.link_edges if e.other_vert(a0)not in touch])
 bad=[v for v in bm.verts if v not in touch]
 if bad:bmesh.ops.delete(bm,geom=bad,context='VERTS')
 bm.normal_update();bm.to_mesh(mesh);bm.free();mesh.update()
 mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),'?'))
 points=xyz(wo)-np.array(main);ax,ay,az=points.T
 uvmap=mesh.uv_layers.new(name='沿干坐标');ix=np.empty(len(mesh.loops),'i');mesh.loops.foreach_get('vertex_index',ix)
 uvmap.data.foreach_set('uv',np.c_[np.arctan2(ay,ax)*.55,az*.65][ix].astype('f').ravel())
 if not lib:
    angle=np.arctan2(ay,ax)
    white=np.clip((.98+.046*np.sin(angle*5.3)+.025*np.cos(ay*19+ax*13)-az)*16+.5,0,1)*np.clip(.95+.11*np.cos(9*az+3*ax)*np.cos(11*ay+9*az),.7,1)
    mesh.attributes.new('lime_line','FLOAT','POINT').data.foreach_set('value',white.astype('f'))
    if bloom.verts:put(col,key0+' · 附生蕨',zone,bloom.mesh('蕨', [leafmat('附生'+str(i),rgb)for i,rgb in enumerate([(.045,.12,.02),(.079,.18,.032),(.021,.067,.019)])]),'epiphyte')
 put(col,key0+' · 次枝',zone,branch.materialize('横枝',[mat]),'branch')
 leaf=shoots_on_points(key0+' · 冠叶',tufts,bankof(form));col.objects.link(leaf);tag(leaf,zone,key0+' · 冠叶','leaves')
 note('planted',key0,len(tufts),roots)
 return dict(key=key(wo),base=list(main),main_limbs=len(limbs)-1,roots=roots,shoots=len(tufts),height=float(az.max()),washed=not lib)
def grow(s,col,h):
 rows=[]
 rows.append(tree(s,col,h,'04','西阶北 · 横展',8.12,5.72,.359,[
 (-1,0,1,[(0,0,.39),(-.05,.09,1.13),(.22,-.14,2.08),(.43,-.71,2.89)]),
 (0,-1,.798,[(.58,-1.51,3.61),(.51,-2.65,4.52),(1.09,-3.71,5.13),(1.83,-5.47,5.55),(2.61,-6.23,6.42),(3.47,-7.79,7.06)]),
 (0,13,.65,[(-.53,-.93,3.77),(-1.44,-2.31,5.24),(-3.18,-2.85,5.78),(-5.67,-3.69,7.2)]),
 (1,11,.61,[(.76,-3.4,6.0),(-.33,-4.17,7.02),(.03,-5.36,9.12)]),
 (0,13,.72,[(1.61,-.09,3.45),(2.25,.46,4.79),(4.42,1.93,5.41),(6.08,2.02,7.19)]),
 (1,16,.47,[(2.53,-4.48,6.39),(4.51,-4.26,6.67),(6.53,-3.24,7.83)]),
 (0,16,.57,[(-.25,.38,3.82),(.24,.93,5.41),(-.78,3.25,6.92),(-1.07,4.8,8.1)])],'fork',30041))
 rows.append(tree(s,col,h,'04','西阶南 · 回弯',7.53,-6.09,.284,[
 (-1,0,1,[(0,0,.65),(.19,-.22,1.7),(.12,-.13,2.32),(.39,.39,3.15)]),
 (0,-1,.81,[(.68,1.10,4.21),(1.13,1.1,5.18),(1.97,1.85,6.56),(1.88,2.26,8.15)]),
 (0,16,.68,[(.84,-.57,3.63),(.97,-.75,4.8),(1.54,-2.09,5.56),(1.97,-2.64,7.28)]),
 (1,6,.65,[(-.21,1.65,4.91),(-1.29,3.02,5.53),(-2.47,4.05,6.83),(-4.16,4.44,8.02)]),
 (1,12,.58,[(2.65,2.63,6.39),(3.84,3.23,6.59),(4.73,4.98,7.23)]),
 (2,9,.45,[(3.05,-.28,5.41),(4.23,-.13,5.63),(6.12,.22,7.49)])],'lime',30042))
 rows.append(tree(s,col,h,'11','黑石西门南 · 老榕',-5.76,-4.13,.475,[
 (-1,0,1,[(0,0,.4),(.11,-.16,1.41),(.09,.09,2.55),(-.19,.32,3.64)]),
 (0,14,.66,[(.14,1.01,3.04),(-.07,1.79,3.89),(.32,3.03,4.32),(.54,4.23,4.61),(.85,5.26,5.95)]),
 (0,-1,.82,[(-.54,-.31,4.79),(-.38,-.91,6.61),(-.91,-2.8,7.68),(-1.7,-3.22,9.)]),
 (0,12,.69,[(-.29,-1.08,3.68),(.55,-2.35,4.79),(-.09,-4.31,6.21),(-1.45,-5.04,6.85)]),
 (0,17,.56,[(-.69,.98,4.94),(-1.53,1.91,6.27),(-1.46,3.7,7.63),(-2.14,4.6,8.66)]),
 (1,10,.52,[(-.73,2.73,5.51),(-1.54,3.6,6.62),(-3.12,4.31,6.9)]),
 (2,6,.47,[(-1.87,-.51,5.26),(-3.03,.18,6.73),(-4.62,1.06,7.35)])],'fork',11306))
 rows.append(tree(s,col,h,'11','黑石西门北 · 斜干',-4.95,3.02,.253,[
 (-1,0,1,[(0,0,.55),(.08,.11,1.4),(-.25,.38,2.57),(-.27,.89,3.31)]),
 (0,-1,.86,[(-.1,1.58,4.19),(-.72,2.76,4.72),(-.85,3.99,5.65),(-1.72,5.12,7.61)]),
 (0,9,.62,[(.09,-.83,2.02),(.59,-1.57,3.06),(.77,-2.45,4.14),(.91,-2.79,5.69)]),
 (1,9,.57,[(-1.89,1.92,5.53),(-2.86,2.54,6.78),(-3.9,2.36,7.11)]),
 (0,17,.51,[(-.09,.37,5.28),(-.49,.28,7.03),(-.15,-.46,8.46)])],'silver',11307))
 rows.append(tree(s,col,h,'11','黑石北缘 · 双梢',-7.38,5.84,.207,[
 (-1,0,1,[(0,0,.53),(.03,.06,1.04),(.26,.78,2.17),(.35,.98,2.81)]),
 (0,9,.72,[(-.25,-.17,2.33),(-.37,-.03,4.21),(-1.05,-.75,5.83),(-1.98,-1.23,7.05)]),
 (0,-1,.88,[(.53,1.42,3.56),(.06,2.12,5.16),(-.95,3.52,6.09)]),
 (1,8,.48,[(-1,.47,4.77),(-2.85,1.4,5.72),(-3.56,2.09,6.78)])],'dark',11308))
 return rows
