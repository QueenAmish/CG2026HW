"""Synchronise the basal vegetation response and actual stem masks to the added canopy shade."""
from phase171 import *
import numpy as np,math
from collections import Counter
GROVES=PLAN/'乔灌反馈植被场.npz'
EXTRA=VER/'生境调整与树脚避让.json'
def sources():
    source=read(PLAN/'西湖植被机会.json')
    excluded=read(VER/'西湖补冠与沿岸避让.json')['excluded']
    for p in source['entries']:
        if p['id'] not in excluded:yield p['id'],p['type'],p['xyz'][:2],np.mean(p['radius'])
    plants=read(ROOT/'园林/园东湖岸树群/园东湖上木落位R3.json')['planting']
    for p in plants:yield p['id'],p['group'],p['xy_ground_m'],float(p.get('crown_radius_m')or p.get('radius_m')or .56)
    for key,p in read(ROOT/'园林/一教西廊老树/一教老树两楼联立定位R4.json')['root_candidates'].items():
        yield key,'heritage',p['xy'],4.55
    for p in read(ROOT/'园林/西区餐厅林缘/609临湖两处阔叶冠定位.json')['trees']:
        yield p['id'],'tree',p['xyz_m'][:2],np.mean(p['crown_radii_estimate_m'])
def apply():
    f=PLAN/'连续生境.npz';d=np.load(f)
    h=d['habitat'].astype('f')/255.;c=d['context'].astype('f')/255.
    upper=d['upper'];pix=float(d['px'])
    derived=np.zeros(h.shape[:2],dtype='f')
    footprints=np.zeros_like(derived)
    counts=Counter()
    history=[]
    for n,kind,xy,radius in sources():
        counts[kind]+=1
        x,y=xy;x0=(x-upper[0])/pix-.5;y0=(upper[1]-y)/pix-.5
        radius=float(radius)
        span=int(radius/pix*1.71+4)
        a,b=max(0,int(x0)-span),min(h.shape[1],int(x0)+span+1)
        z,g=max(0,int(y0)-span),min(h.shape[0],int(y0)+span+1)
        Y,X=np.ogrid[z:g,a:b];du=(X-x0)*pix;dv=(Y-y0)*pix
        is_tree=kind!='shrub';spread=.47 if is_tree else .34
        weight=.33 if kind=='palm'else .78 if is_tree else .26
        cover=np.exp(-1.54*((du+dv*.124)**2+(dv*1.073)**2)/max(.88,radius**2))*weight
        micro=np.exp(-1.32*(du**2+dv**2)/(max(.29,radius*.182)**2))*(.89 if is_tree else .27)
        soil=footprints[z:g,a:b];soil[:]=np.maximum(soil,micro)
        sl=derived[z:g,a:b];sl[:]=1.-(1.-sl)*(1.-cover)
        history.append([n,kind,x,y,radius])
    usable=(h[:,:,2]>.055)
    factor=np.clip(derived*1.13,0.,1.)*usable
    roots=footprints*usable
    h[:,:,0]*=1.-.16*factor-.46*roots
    h[:,:,1]=np.maximum(h[:,:,1],factor)
    h[:,:,2]+=factor*.117
    h[:,:,3]=np.maximum(h[:,:,3],np.clip(factor*.39+roots*.84,0.,1.))
    c[:,:,2]=np.maximum(c[:,:,2],np.clip(factor*.67+roots*.55,0.,1.))
    for field in [h,c]:field[:]=np.clip(field,0.,1.)
    new=np.rint(h*255).astype('uint8')
    np.savez_compressed(GROVES,habitat=new,context=np.rint(c*255).astype('uint8'),upper=upper,px=pix)
    write(EXTRA,dict(source=digest(f),target=digest(GROVES),pixels=int((d['habitat']!=new).any(2).sum()),
             area_estimate_m2=float(((d['habitat']!=new).any(2).sum())*pix*pix),sources=counts,instances=history,
             method='补植树冠影响荫蔽、湿润、露土和落叶倾向，短草叶和地面着色从同一显示生境场读取。支持面沿用实网格。'))
    print(counts,float(factor.max()),int((factor>.25).sum()),flush=True)
def wire(s):
    import bpy
    from surface171 import pack_image
    proof=read(EXTRA);assert digest(GROVES)==proof['target']
    d=np.load(GROVES);new={}
    t='R17.1 · 乔灌阴影反应'
    c='R17.1 · 门口与落叶反应'
    for key,target,bank in [('R17.1 · 校园软地连续场',t,'habitat'),('R17.1 · 出入口与铺面接边',c,'context')]:
        img=pack_image(target,d[bank]);img['r171_source']=proof['target']
        tally=0
        for g in bpy.data.node_groups:
            if g.bl_idname!='ShaderNodeTree':continue
            for node in g.nodes:
                if node.type=='TEX_IMAGE' and node.image and node.image.name in [key,target]:
                    node.image=img;tally+=1
        assert tally>0
        new[target]=tally
    s['r171_ecosystem']=proof['target']
    return dict(passed=True,fields=new,updated=proof['pixels'])
def check(s):
    import bpy
    proof=read(EXTRA)
    names=['R17.1 · 乔灌阴影反应','R17.1 · 门口与落叶反应']
    count=Counter()
    for tree in bpy.data.node_groups:
        if tree.bl_idname!='ShaderNodeTree':continue
        for n in tree.nodes:
            if n.type=='TEX_IMAGE' and n.image and n.image.name in names and n.image.packed_file and n.image['r171_source']==proof['target']:count[n.image.name]+=1
    return dict(passed=len(count)==2 and s.get('r171_ecosystem')==proof['target'],rebound=count)
if __name__=='__main__':apply()
