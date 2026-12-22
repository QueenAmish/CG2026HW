import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base18 import *
from math import pi,sin,cos
from mathutils import Vector as V
import random
import garden_instances_r17 as gi
GARDEN=R18LIB/'岭南林下.blend'
CROWN=['rounded_broadleaf','open_canopy','tall_broadleaf','small_dappled','rounded_broadleaf','open_canopy']
SH=(.04,.096,.038)
def leaf_mat(i):
 palette=['374929','44532b','45653c','557137','667a3e','7f873e','899346','877349','453723','476143','5c7250']
 m=bpy.data.materials.new('林下层 · '+palette[i]);m.use_nodes=True
 col=tuple((j/255.)**2.2 for j in bytes.fromhex(palette[i]))+(1.,)
 m.diffuse_color=col;tr=m.node_tree;link=tr.links.new
 def node(name,x,y):
    n=tr.nodes.new('ShaderNode'+name);n.location=x,y;return n
 p=tr.nodes['Principled BSDF'];p.inputs['Roughness'].default_value=.63 if i!=8 else .83;p.inputs['Specular IOR Level'].default_value=.19
 noise=node('TexNoise',-800,100);noise.inputs['Scale'].default_value=36 if i!=8 else 118;noise.inputs['Detail'].default_value=3.8
 xyz=node('NewGeometry',-1010,95);link(xyz.outputs['Position'],noise.inputs[0])
 ramp=node('ValToRGB',-566,200);a,b=ramp.color_ramp.elements
 a.position=.12;b.position=.85
 a.color=tuple(x*.59 for x in col[:3])+(1.,);b.color=tuple(x*1.42 for x in col[:3])+(1.,)
 link(noise.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],p.inputs[0])
 bump=node('Bump',-518,-145);bump.inputs['Strength'].default_value=.21;bump.inputs['Distance'].default_value=.00065
 link(noise.outputs[0],bump.inputs['Height']);link(bump.outputs[0],p.inputs['Normal'])
 if i!=8:
    trans=node('BsdfTranslucent',-21,-470);link(ramp.outputs[0],trans.inputs[0])
    mix=node('MixShader',284,90);mix.inputs[0].default_value=.16
    link(p.outputs[0],mix.inputs[1]);link(trans.outputs[0],mix.inputs[2])
    out=tr.nodes['Material Output'];out.location=(550,55);link(mix.outputs[0],out.inputs[0])
 return m
def flat(a):return V((cos(a),sin(a),0))
up=V((0,0,1))
def clump(k,variant,materials):
 r=random.Random(8791*k+149*variant);u=r.uniform;v=[];f=[];m=[]
 def face(seq,index):f.append(seq);m.append(index)
 def stem(pts,rad):
    for j,a in enumerate(pts):
        d=(pts[min(j+1,len(pts)-1)]-pts[max(j-1,0)]).normalized()
        b=d.orthogonal().normalized();side=d.cross(b).normalized()
        s=len(v);v.extend(a+rad[j]*(b*cos(i*pi/3)+side*sin(i*pi/3))for i in range(6))
        if j:
            for i in range(6):face([s-6+i,s-6+(i+1)%6,s+(i+1)%6,s+i],8)
        else:face([s+i for i in reversed(range(6))],8)
    face([s+i for i in range(6)],8)
 def leaf(p,a,span,rise,fall,width,shade,slender=False):
    F=flat(a);right=flat(a+pi/2);roll=u(-.42,.42);sweep=u(-.21,.21)*span
    steps=7 if slender else 5
    for j in range(steps+1):
        t=j/steps
        point=p+F*(span*t**(1.45 if slender else 1.05))+right*sweep*t*t+up*(t*(rise-t*fall))
        w=width*(.019+(.48+.52*sin(t*pi)**.72)*(1.-t**3.9) if slender else .025+sin(t*pi)**.8)
        bend=roll+.26*sin(3.7*t+a)
        s=len(v)
        v.extend([point-right*w+up*w*(.23-bend),point,point+right*w+up*w*(.23+bend)])
        if j:
            face([s-3,s-2,s+1,s],shade);face([s-2,s-1,s+2,s+1],shade if shade>5 else shade+1)
 if k<=8:
    for h in range(9):
        ang=2.4*h+u(-.45,.45);d=flat(ang)
        length=u(.38,.74)*(.84+.095*(k-6));radius=u(.18,.47)
        base=d*u(.0,.075)-up*.10
        pts=[base+up*(length*t)+d*(radius*t**1.65) for t in np.linspace(0,1,6)]
        stem(pts,[.010,.009,.007,.0049,.0025,.0012])
        for i in range(2,6):
            ang+=2.39
            d=flat(ang)
            tip=pts[i]+d*u(.08,.18)+up*u(.043,.134)
            stem([pts[i],tip],[.0032,.0012])
            for j in range(7):
                t=j/7
                p=pts[i].lerp(tip,t)
                leaf(p,ang+(-1)**j*u(.54,1.32),u(.072,.126),u(.018,.112),u(.022,.075),u(.013,.029),r.choice([1,2,3,4,5 if i>4 else 2]))
 elif k in (9,10,13):
    for i in range(9):
        a=i*2.4+u(-.25,.25);d=flat(a);span=u(.21,.396);rise=u(.46,.78)
        base=d*.022-up*.082
        pts=[base+d*(span*t**1.32)+up*(rise*t-.47*t*t)for t in np.linspace(0,1,14)]
        stem(pts,[.0035-.003*j/13 for j in range(14)])
        for j in range(4,14):
            s=sin((j-2)*pi/12)
            for side in [-1,1]:
                leaf(pts[j],a+side*1.12,u(.064,.107)*s+.009,.028,.024,.012*s+.002,r.choice([1,2,3,4,9]))
 else:
    for i in range(39 if k in (11,12) else 26):
        a=i*2.4+u(-.48,.48);d=flat(a)
        scale=u(.58,1.11);height=.60 if k in (11,12) else .39
        leaf(d*u(.0,.058)-up*.066,a,u(.10,.39)*scale,height*1.68*scale,height*u(.97,1.52)*scale,u(.006,.017),r.choice([1,2,3,4,7,9,10]),True)
 me=bpy.data.meshes.new('叶簇 %02d.%d'%(k,variant));me.from_pydata(v,[],f)
 for t in materials:me.materials.append(t)
 me.polygons.foreach_set('material_index',np.array(m,'i'));me.polygons.foreach_set('use_smooth',np.ones(len(m),'?'));me.update()
 return bpy.data.objects.new(me.name,me)
def under(k,mats):
 bank=bpy.data.collections.new('岭南 · 幼灌与草本 %02d'%k)
 for i in range(3):bank.objects.link(clump(k,i,mats))
 g=bpy.data.node_groups.new('R18 / 林下 %02d'%k,'GeometryNodeTree')
 for way in ('INPUT','OUTPUT'):g.interface.new_socket(name='Geometry',socket_type='NodeSocketGeometry',in_out=way)
 def add(b,x,y):
    a=g.nodes.new(b);a.location=(x,y);return a
 ln=g.links.new
 src=add('NodeGroupInput',-850,230);out=add('NodeGroupOutput',310,240)
 inst=add('GeometryNodeInstanceOnPoints',60,230);inst.inputs['Pick Instance'].default_value=True
 info=add('GeometryNodeCollectionInfo',-540,390);info.inputs['Collection'].default_value=bank;info.inputs['Separate Children'].default_value=True
 ln(src.outputs[0],inst.inputs[0]);ln(info.outputs[0],inst.inputs['Instance']);ln(inst.outputs[0],out.inputs[0])
 for nm,typ,slot in [('plant_variant','INT','Instance Index'),('plant_rotation','FLOAT_VECTOR','Rotation'),('plant_scale','FLOAT_VECTOR','Scale')]:
    gi.link_attribute(g,nm,typ,[inst.inputs[slot]])
 # Subpixel herb detail is suppressed well beyond viewing distance. Full-size shrubs kept.
 if k>=9:
    active=add('GeometryNodeInputActiveCamera',-920,-340);info=add('GeometryNodeObjectInfo',-722,-360);ln(active.outputs[0],info.inputs['Object'])
    x=add('GeometryNodeInputPosition',-666,-220);dist=add('ShaderNodeVectorMath',-416,-161);dist.operation='DISTANCE'
    ln(info.outputs['Location'],dist.inputs[0]);ln(x.outputs[0],dist.inputs[1])
    cut=add('ShaderNodeMath',-189,-150);cut.operation='LESS_THAN';cut.inputs[1].default_value=121.
    ln(dist.outputs['Value'],cut.inputs[0]);ln(cut.outputs[0],inst.inputs['Selection'])
 return g
def main():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 with bpy.data.libraries.load(str(R18LIB/SURF.name),link=True) as (a,b):
    b.node_groups=[n for n in a.node_groups if '视点树木层次'in n and 'adaptive'in n]
 print('native', [g.name for g in b.node_groups],flush=True)
 b.node_groups[0].library.filepath='//'+SURF.name
 parent=bpy.data.collections.new('R18_Grove');bpy.context.scene.collection.children.link(parent)
 sites=np.load(CHECK/'林地与九点复核.npz')['sites']
 mats=[leaf_mat(i)for i in range(11)]
 rng=np.random.default_rng(1918)
 for k in range(16):
    idx=np.where(sites[:,3]==k)[0]
    if not len(idx):continue
    a=sites[idx];isTree=k<6
    form=CROWN[k]if isTree else ['乌桕形幼灌','枝梢常绿阔叶','疏冠耐阴灌丛','林缘羽状叶','溪侧蕨簇','长叶丛','中叶丛','短羽蕨','疏沟草叶','矮生草簇'][k-6]
    title=f'林缘 {k:02d} · {form} · {len(a)}'
    mesh=bpy.data.meshes.new(title);mesh.from_pydata(a[:,:3].tolist(),[],[])
    sc=a[:,4:7].copy()
    if isTree:sc*=np.array([(1.04,1.04,1.235),(.98,.98,1.286),(.90,.90,1.56),(.56,.56,.59),(.62,.62,.77),(.72,.72,.85)][k])
    def att(t,ty,values):
        at=mesh.attributes.new(t,ty,'POINT');at.data.foreach_set('vector' if ty=='FLOAT_VECTOR' else 'value',np.asarray(values,'i' if ty=='INT' else 'f').ravel())
    att('plant_variant','INT',rng.integers(0,4 if isTree else 3,len(idx)))
    att('plant_rotation','FLOAT_VECTOR',np.c_[np.zeros((len(idx),2)),a[:,7]])
    att('plant_scale','FLOAT_VECTOR',sc);att('plant_lod_bias','FLOAT',rng.uniform(-4,5,len(idx)))
    att('r18_root_id','INT',idx);att('r18_support','INT',a[:,8]);att('r18_face','INT',a[:,9])
    mesh.update();o=bpy.data.objects.new(title,mesh);parent.objects.link(o)
    o['component_id']='R18/PLANTS/%02d'%k;o['evidence']='inferred';o['r17_garden_role']='tree_point_instances'if isTree else 'ground_point_instances'
    if isTree:o['r17_tree_form']=form
    g=next(g for g in b.node_groups if form in g.name) if isTree else under(k,mats)
    if isTree:
        g=g.copy();g.name='R18 / 林冠层次 '+str(k)
        for node in g.nodes:
            if node.bl_idname=='FunctionNodeCompare'and node.data_type=='FLOAT' and not node.inputs[1].is_linked:
                old=node.inputs[1].default_value
                if abs(old-83)<1:node.inputs[1].default_value=216 if k<3 else 143
                if abs(old-26)<1:node.inputs[1].default_value=34
    o.modifiers.new('林下层次与树形','NODES').node_group=g
 save(GARDEN)
if __name__=='__main__':main()
