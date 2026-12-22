"""Reopen saved products. Verify geometry IDs, material source continuity, actual supports and light states."""
import sys,bpy,math,numpy as np,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
import compose162,landing162,weather162,lamps162,gate162,duff162
from compose162 import surfaces162,props162,architecture162
from collections import Counter
def spatial(s):
    by={key(o):o for o in s.objects if not o.hide_render}
    floor,hard=duff162.grounds(s)
    checks=[];err=[]
    for r in read(lamps162.DOC)['placements']:
        k=lamps162.A+r['id'];o=by[k]
        x,y,z=o.matrix_world.translation
        q=duff162.sample(floor,x,y)
        stops=[]
        for t in np.linspace(0,math.tau,21):
            p=x+.157*math.cos(t),y+.157*math.sin(t)
            h=duff162.sample(floor,*p)
            if not h or duff162.sample(hard,*p):err.append([k,"land"]);continue
            stops.append(h[0]-z)
        checks.append([k,q[0]-z,min(stops),max(stops)])
        if abs(q[0]-z)>.005 or max(map(abs,stops))>.032:err.append([k,"rim",stops])
    claims=read(CHECK/"样板二修.json")['bark']['trees']
    nroot=0;over=0;penetration=[]
    for r in claims.values():
        if 'roots' not in r:continue
        ob=s.objects.get(r['object']);assert ob
        for xyz,height in r["roots"]:
            a=duff162.sample(floor,*xyz[:2])
            if a is None or abs(height-a[0])>.005:err.append([ob.name,'ground']);continue
            nroot+=1;penetration.append(a[0]-xyz[2])
            over+=int(duff162.sample(hard,*xyz[:2])!=None)
    if over:err.append(["root toes",over])
    return dict(passed=not err,foot_checks=checks,root_toes=nroot,embedded_terminal_interval=[min(penetration),max(penetration)],over_hard=over,errors=err)
def lighttest(s):
    states=[]
    for phase,cloud in [(0,0.),(0,1.),(1,0.),(2,0.)]:
        sun=weather162.set_state(s,phase,cloud)
        lamps=[o for o in s.objects if o.type=='LIGHT' and o.data.type!='SUN' and o.data.energy>.00001 and not o.hide_render]
        outdoor=[key(i) for i in lamps if key(i).startswith(lamps162.A)]
        states.append(dict(phase=phase,cloud=cloud,sun=sun,powered=len(lamps),new_outdoors=len(outdoor),watts=float(sum(o.data.energy for o in lamps))))
    weather162.set_state(s,0)
    assert states[0]["new_outdoors"]==0 and states[1]['sun']<.01 and 1<=states[3]['new_outdoors']<states[2]['new_outdoors']
    return states
def inspect(s,name,file):
    receipt={"input":digest(file),"faults":[]}
    def test(k,f):
        print("check",k,flush=True)
        try:
            v=f(s);receipt[k]=v
            if isinstance(v,dict) and not v.get("passed",True):
                print(k,"revisit",str(v.get("faults",v.get("errors",[])))[:420],flush=True)
                receipt["faults"].append(k)
        except Exception:
            receipt["faults"].append(k)
            print(traceback.format_exc()[-810:],flush=True)
    test("landing",landing162.verify)
    test("spatial",spatial)
    import optical162
    test("architecture",lambda s:architecture162.review(s,optical162.readback(s)))
    test("roads",surfaces162.review)
    test("furniture",props162.review)
    test("lights",lighttest)
    baseline=read(CHECK/'白模跟随预审.json')["stable"]
    r=gate162.stable(s)
    receipt['stable']=r
    if r!=baseline:
        receipt['faults'].append('geometry diff')
        print('geometry compare',r['meshes'],baseline['meshes'],flush=True)
    k=Counter(key(o) for o in s.objects if key(o).startswith("R162/") and o.type in ('MESH','CAMERA','LIGHT'))
    receipt["duplicates"]={n:i for n,i in k.items() if i>1}
    receipt["dependencies"]=[a.name for a in bpy.data.libraries]+[a.name for a in bpy.data.images if a.users and a.source=="FILE" and a.type=='IMAGE' and not a.packed_file]
    if receipt["duplicates"] or receipt["dependencies"]:receipt["faults"].append('duplicates / dependencies')
    receipt['passed']=not receipt['faults']
    write(CHECK/(name+".json"),receipt)
    print("saved proof",receipt["passed"],receipt["faults"],flush=True)
    return receipt
if __name__=='__main__':
    pilot="--p3" in sys.argv
    file=compose162.P3 if pilot else OUT
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    result=inspect(bpy.context.scene,"三修初检" if pilot else "主审回读",file)
    if not pilot:assert result['passed']
