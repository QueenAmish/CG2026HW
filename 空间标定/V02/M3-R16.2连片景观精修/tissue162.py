"""Sub-centimetre ground transition on actual sampled collars. Variation tied to local scanned soil."""
from project162 import *
from earth162 import *
import bpy,math,random,numpy as np
from math import pi,tau,sin,cos
from mathutils import Vector,Euler
from tree_geometry import Geometry,horizontal,leaf_material,shoots_on_points
from hedge_369 import group_tree
import duff162,lamina162,herb162
Z=Vector((0,0,1))
def sprig(g,rng,base,walk,kind):
    # Distinct heart/lance and obovate emergent plants, in paired low rosettes or a three-leaf whorl.
    for i in range(1+rng.randrange(3)):
        v=horizontal(rng.random()*tau)
        tip=base+Z*rng.uniform(.007,.029)+v*rng.uniform(.004,.026)
        g.tube([base-Z*.002,base.lerp(tip,.54)+Z*.004,tip],[.00047,.00051,.00041],4,rng,0)
        for j in range(2+kind):
            a=j*tau/(2+kind)+walk+i*1.66+rng.uniform(-.144,.16)
            length=rng.uniform(.009,.018) if kind else rng.uniform(.014,.025)
            d=horizontal(a)+Z*rng.uniform(-.14,.53)
            g.blade(tip,d,length,length*rng.uniform(.55,.93),rng,rng.uniform(.08,.91),9,10,.30)
def build(t,j,rng):
    g=Geometry()
    for k in range(rng.randint(6,16)):
        p=horizontal(rng.random()*tau)*rng.uniform(.006,.057)
        r=rng.uniform(.001,.0057)
        duff162.mud_clod(g,rng,p,r,r*rng.uniform(.56,1.27),r*rng.uniform(.5,1.3),rng.choice([3,3,3,4]))
    a=rng.random()*tau;d=horizontal(a);side=d.cross(Z)
    if t==0:
        for k in range(rng.choice((0,1,2))):
            b=horizontal(rng.random()*tau)
            pts=[b*(i-2)*.0161+Z*rng.uniform(-.002,.003)+side*.005*cos(4*i) for i in range(5)]
            g.tube(pts,np.linspace(.002,.00058,len(pts)),5,rng,7)
        if j%2==0:duff162.dry_leaf(g,rng,-d*.042,d,rng.choice([5,6]))
        if j%3==0:
            for k in range(rng.randint(4,12)):
                g.blade(side*rng.uniform(-.008,.012)-Z*.002,horizontal(k*2.39)+Z*rng.uniform(.32,1.84),
                        rng.uniform(.016,.058),rng.uniform(.002,.0047),rng,.31,1,2,.75)
    else:
        line=[d*((i-2)*.019)+side*rng.uniform(-.013,.012)+Z*rng.uniform(-.0011,.001) for i in range(5)]
        g.tube(line,[.00043,.00093,.00084,.00063,.00038],4,rng,0)
        for i,base in enumerate(line):
            if rng.random()<.64 or i==2:sprig(g,rng,base,a+.92+i*tau/3,j%2)
    return g
def assign_ground(s):
    im=bpy.data.images.get('R162_brown_mud_leaves_01_Diffuse.jpg');assert im and im.packed_file
    pixels=np.empty(len(im.pixels),'f');im.pixels.foreach_get(pixels)
    w,h=im.size;rad=pixels.reshape(h,w,4)
    # The same .78-radian rotation and 1.82 m physical repeat as the soil material.
    rot=np.array([[cos(-.78),sin(-.78)],[-sin(-.78),cos(-.78)]])
    floor,hard=duff162.grounds(s)
    plants=[];stats=[0,0];coords=[];bearing=0
    rng=np.random.default_rng(698104)
    for row in read(DATA/'乔木环境输入.json'):
        x,y,z,cx,cy,height,width,typ,name=row
        if height<3.9 or width<.085:continue
        rmax=min(1.55,max(.915,width*1.76))
        rmin=min(.63,width*.52+.024)
        n=int(math.pi*(rmax*rmax-rmin*rmin)*43)
        r=np.sqrt(rng.uniform(rmin*rmin,rmax*rmax,n))
        a=rng.uniform(0,tau,n);p=np.c_[x+r*np.cos(a),y+r*np.sin(a)]
        uv=(p@rot/1.82)%1.
        sr=rad[(uv[:,1]*h).astype('i'),(uv[:,0]*w).astype('i'),:3]
        green=(sr[:,1]-.95*sr[:,0]>.0012)&(sr[:,1]>1.27*sr[:,2])
        accept=rng.random(n)<np.where(green,.87,.38)
        leaf=green&(rng.random(n)>.15)
        flag=False
        for i in np.flatnonzero(accept):
            u,v=p[i];hit=duff162.sample(floor,u,v)
            if not hit or hit[1].z<.89 or abs(hit[0]-z)>.45 or duff162.sample(hard,u,v):continue
            size=float(rng.uniform(.66,1.27));zz,normal=hit
            radius=.068*size;ok=True
            for dx,dy in ((0.,radius),(0.,-radius),(radius,0.),(-radius,0.)):
                pp=duff162.sample(floor,u+dx,v+dy)
                if not pp or abs(pp[0]-zz+(normal.x*dx+normal.y*dy)/normal.z)>.0036 or duff162.sample(hard,u+dx,v+dy):ok=False;break
            if not ok:continue
            orientation=normal.to_track_quat("Z","Y")@Euler((0.,0.,float(rng.random())*tau)).to_quaternion()
            ix=int(leaf[i]);plants.append(((u,v,zz-.00083),int(rng.integers(8))+ix*8,(size,size,size),orientation.to_euler()))
            stats[ix]+=1;flag=True
            if i%13==0:coords.append([u,v,zz,name])
        bearing+=int(flag)
    col=bpy.data.collections.new("R16.2 · 细土与匍匐地被");s.collection.children.link(col)
    lib=bpy.data.collections.new("R16.2 · 原生叶点与碎土母件")
    pal=duff162.palette()+[leaf_material('树下伴生短草',(.111,.201,.024)),leaf_material('树下伴生短草',(.146,.192,.051),True)]
    for i in [0,1]:
        for j in range(8):
            spec=build(i,j,random.Random(2685+j*567+i*723))
            mesh=spec.mesh("土粒与走茎"+str(i*8+j),pal,True)
            proto=bpy.data.objects.new("细土与走茎%02d"%(i*8+j),mesh);lib.objects.link(proto)
    lamina162.apply(s,{o.data.name for o in lib.objects})
    for o in lib.objects:herb162.fold(o.data)
    t=group_tree("短茎与盆下腐殖层",lib)
    inst=next(n for n in t.nodes if n.type=='INSTANCE_ON_POINTS')
    cam=create(t,'GeometryNodeObjectInfo');assign(t,cam.inputs[0],create(t,'GeometryNodeInputActiveCamera').outputs[0])
    d=vector(t,'DISTANCE',cam.outputs['Location'],create(t,'GeometryNodeInputPosition').outputs[0])
    assign(t,inst.inputs['Selection'],scalar(t,"LESS_THAN",d,12.5))
    raw=inst.inputs['Scale'].links[0].from_socket;assign(t,inst.inputs['Scale'],vector(t,'SCALE',raw,inv(t,fade(t,d,8.1,12.5))))
    tidy(t)
    bank=shoots_on_points("枝条下的土粒与小叶",plants,t);col.objects.link(bank)
    bank['component_id']='R162/MICRO/BIOTA';bank['entity_id']='SYSU-SC-ENV-CAMPUS';bank['source_record_id']='brown_mud_leaves_01 optical registration + display substrate BVH'
    bank['geometry_revision']='R162-SOIL-BEDS-06';bank['evidence_state']='inferred'
    return {"at_roots":bearing,"soil":stats[0],"green":stats[1],"sample":coords[:250]}
def texture():
    # Mute the duplicate printed leaf shadows under real creeping plants.
    g=bpy.data.node_groups['R162 · 红褐土、腐叶、苔与草底']
    n=next(x for x in g.nodes if x.type=='TEX_IMAGE' and 'brown_mud_leaves_01_Diffuse' in x.image.name)
    dest=[p.to_socket for p in n.outputs[0].links]
    r,b,a=rgb(g,n.outputs[0]);chart=fade(g,plus(g,b,rv(g,r,-.98)),-.005,.057)
    mineral=next(x for x in g.nodes if x.type=='TEX_IMAGE' and 'brown_mud_Diffuse' in x.image.name)
    pigment=mix(g,rv(g,chart,.79),n.outputs[0],tint(g,mineral.outputs[0],(1.27,.985,.861)))
    for sock in dest:assign(g,sock,pigment)
    tidy(g)
def apply(s):
    texture();return assign_ground(s)
