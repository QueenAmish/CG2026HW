"""Extracted project helpers. See 同源工具.json for the originating file and checksum."""
import bpy,random,math
import numpy as np
from math import cos,sin,tau,pi
from mathutils import Vector
from project_r16 import *
from tree_geometry import horizontal
from materials152 import create,bsdf,mix,assign,noise,vector,mathnode
from project162 import read,digest
Z=Vector((0.,0.,1.))
BARK="肌理沿干轴"

def unit(v):
    return v.normalized() if v.length>.00001 else Z.copy()

def bark_material(which,scale=1.):
    tag="R16.1 · 树皮扫描 · "+which
    if bpy.data.materials.get(tag):return bpy.data.materials[tag]
    name="bark_willow_02" if which in ("light","silver") else "bark_brown_02"
    entry=next(q for q in read(ROOT/"材质/树皮纹理与许可.json") if q["name"]==name)
    tint={"old":(.75,.76,.65),"brown":(.94,.85,.76),"light":(.73,.76,.71),
          "silver":(.90,.93,.8),"hollow":(.19,.16,.15)}[which]
    mat=bpy.data.materials.new(tag);mat.use_nodes=True;mat.diffuse_color=(.112,.087,.054,1.)
    mat["asset"]=name;mat["source"]=entry["source"];mat["license"]="CC0"
    nt=mat.node_tree;nt.nodes.clear()
    uv=create(nt,"ShaderNodeUVMap","按轴向弧长与周长展开");uv.uv_map=BARK
    coords=uv.outputs[0]
    tex={}
    for q in entry["files"]:
        path=ROOT/"材质/树皮"/q["local"]
        assert digest(path)==q["sha256"]
        data=bpy.data.images.get(q["local"]) or bpy.data.images.load(str(path),check_existing=True)
        data.colorspace_settings.name='sRGB' if q["map"]=="diff" else 'Non-Color'
        if not data.packed_file:data.pack()
        data["r161_source_sha256"]=q["sha256"]
        n=create(nt,"ShaderNodeTexImage",q["map"]);n.image=data
        nt.links.new(coords,n.inputs[0]);tex[q["map"]]=n.outputs[0]
    geo=create(nt,"ShaderNodeNewGeometry")
    p=geo.outputs["Position"]
    obj=create(nt,"ShaderNodeObjectInfo")
    height=create(nt,"ShaderNodeSeparateXYZ");assign(nt,height.inputs[0],vector(nt,"SUBTRACT",p,obj.outputs["Location"]))
    m=noise(nt,p,1.87,4.3)
    fine=noise(nt,p,13.8,3.8)
    humid=mathnode(nt,"MULTIPLY_ADD",height.outputs[2],-.30,1.12)
    spot=mathnode(nt,"MULTIPLY_ADD",mathnode(nt,"ADD",m,mathnode(nt,"MULTIPLY",fine,.51)),3.1,-2.13)
    variation=mathnode(nt,"MULTIPLY_ADD",obj.outputs["Random"],.42,.79)
    dry=vector(nt,"SCALE",vector(nt,"MULTIPLY",tex["diff"],tint),variation)
    sat=mix(nt,mathnode(nt,"MULTIPLY",humid,spot),dry,vector(nt,"MULTIPLY",dry,(.60,.87,.42)))
    nrm=create(nt,"ShaderNodeNormalMap","干皮细裂");nrm.uv_map=BARK
    nrm.inputs["Strength"].default_value=.88
    assign(nt,nrm.inputs["Color"],tex["nor_gl"])
    bump=create(nt,"ShaderNodeBump","维管裂隙")
    bump.inputs["Distance"].default_value=.008 if which=="old" else .004
    bump.inputs["Strength"].default_value=.37
    nt.links.new(nrm.outputs[0],bump.inputs["Normal"]);assign(nt,bump.inputs["Height"],tex["disp"])
    surf=bsdf(nt,sat,mathnode(nt,"MULTIPLY_ADD",tex["rough"],.55,.34),bump.outputs[0])
    surf.inputs["Specular IOR Level"].default_value=.29
    nt.links.new(surf.outputs[0],create(nt,"ShaderNodeOutputMaterial").inputs["Surface"])
    for i,n in enumerate(nt.nodes):n.location=((i%6)*242,(i//6)*-400)
    return mat

def curve(knots,div=4):
    result=[];src=[knots[0]]+list(knots)+[knots[-1]]
    for i in range(1,len(src)-2):
        a,b,c,d=src[i-1:i+3]
        for j in range(div):
            t=j/div
            result.append((b*2+(c-a)*t+(a*2-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)*.5)
    return result+[knots[-1]]

def sample(path,t):
    f=max(0.,min(1.,t))*(len(path)-1)
    j=min(len(path)-2,int(f))
    return path[j].lerp(path[j+1],f-j)

class Timber:
    def __init__(self,rng,palette):
        self.rng=rng;self.palette=palette
        self.verts=[];self.faces=[];self.uv=[];self.mat=[];self.smooth=[]
        self.n=0
    def face(self,f,uv,mat,smooth=True):
        self.faces.append(f);self.uv.extend(uv);self.mat.append(mat);self.smooth.append(smooth)
    def tube(self,path,radii,sides,flute=.08,mat=0,aspect=1.,grain=1.5,compression=.0):
        rng=self.rng
        initial=rng.uniform(0.,tau);phase=rng.uniform(-pi,pi);spin=rng.uniform(-.28,.24)
        arc=rng.random()*1.65;prev=None;axis=None
        span=max(.09,math.pi*2*max(radii)*.70/grain)
        span=max(1.,round(span)) if max(radii)>.22 else span
        offset=rng.random();side=range(sides)
        for j,(p,rad) in enumerate(zip(path,radii)):
            v=unit(path[min(j+1,len(path)-1)]-path[max(0,j-1)])
            if axis is None:axis=unit(v.cross(Z if abs(v.z)<.83 else Vector((0,1,0))))
            else:axis=unit(axis-v*axis.dot(v))
            other=v.cross(axis)
            t=j/(len(path)-1)
            ring=[]
            for b in side:
                a=tau*b/sides+initial+spin*t
                ridge=math.cos(5*a+phase+1.25*t)+.44*cos(8*a-phase-2.9*t)+.20*cos(15*a+t)
                r=rad*(1.+flute*(.38*math.sin(3*a+phase+t)+.60*ridge)+compression*(1.-t)**7*max(0.,cos(6*a+phase))**3)
                loc=p+axis*(r*cos(a))+other*(r*sin(a)*aspect)
                ring.append(len(self.verts));self.verts.append(tuple(loc))
            if prev is None:
                self.face(list(reversed(ring)),[(.3+.25*cos(tau*b/sides),.3+.25*sin(tau*b/sides)) for b in reversed(range(sides))],mat,False)
            else:
                end=arc+(path[j]-path[j-1]).length/grain
                for b in side:
                    u=offset+span*b/sides;u2=offset+span*(b+1)/sides
                    k=(b+1)%sides
                    self.face((prev[b],prev[k],ring[k],ring[b]),[(u,arc),(u2,arc),(u2,end),(u,end)],mat)
                arc=end
            prev=ring
        self.face(ring,[(.3+.25*cos(tau*b/sides),.3+.25*sin(tau*b/sides)) for b in side],mat,False)
        self.n+=1
    def finish(self,name):
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.verts,[],self.faces)
        me.update()
        for m in self.palette:me.materials.append(m)
        me.polygons.foreach_set("use_smooth",np.asarray(self.smooth,'?'))
        me.polygons.foreach_set("material_index",np.asarray(self.mat,'i'))
        uv=me.uv_layers.new(name=BARK)
        uv.data.foreach_set("uv",np.asarray(self.uv,"f").ravel())
        me["r161_branch_chains"]=self.n
        return me
