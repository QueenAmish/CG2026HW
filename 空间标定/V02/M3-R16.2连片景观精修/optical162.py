"""Record every occupied tracked slot on the saved before/after files.
Whitelist exactly two documented optical materials. Other bindings use the unmodified test."""
from pathlib import Path
import sys,bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
import compose162
from compose162 import architecture162 as ar
VARS={'R16 · 000011 · wz_front_glass':'R162 · 东立面淡绿色镀膜玻璃',
    'R16 · 000011 · diffuser':'R162 · 伍沾德堂檐下磨砂灯面'}
FILE=DATA/'原光学槽与三修对照.json'
def left(s):
    records=ar._record_list(s);plans,unchanged=ar._plan(records)
    touched={(r.object.name,i) for p in plans.values() for r,i,*_ in p}
    return {(r.object.name,index):[slot.link,slot.material.name if slot.material else ''] for p in records.values()
             for r in p for index,slot in enumerate(r.object.material_slots) if (r.object.name,index) not in touched}
def export():
    a=compose162.reload(compose162.P2,'样板二修');before=left(a)
    check=ar.review(a);print("pass before fittings",check['passed'],check['faults'][:2],flush=True)
    assert check['passed']
    s=compose162.reload(compose162.P3,'样板三修');after=left(s);changes=[]
    assert set(before)==set(after)
    for k,b in before.items():
        if b==after[k]:continue
        assert b[1] in VARS and VARS[b[1]]==after[k][1] and after[k][0]=='OBJECT',(k,b,after[k])
        o=s.objects[k[0]];assert str(o.get('part_id')).endswith('000011')
        changes.append([k[0],key(o),k[1],b,after[k]])
    write(FILE,dict(before=digest(compose162.P2),after=digest(compose162.P3),unaffected=len(before)-len(changes),
        slots=changes,initial_proof=check['passed']))
    print(len(before),"before / changed",len(changes),flush=True)
    assert len(changes)==11
    report=ar.review(s,readback(s));write(CHECK/"光学分层复核.json",report)
    print('new receipt',report['passed'],flush=True);assert report['passed']
def readback(s):
    payload=read(FILE);assert len(payload['slots'])==11
    delta={}
    for name,ident,index,old,new in payload['slots']:
        o=s.objects[name];m=o.material_slots[index].material;assert m.name==new[1] and key(o)==ident
        assert VARS.get(old[1])==m.name and str(o.get('part_id')).endswith("000011")
        if m.name==VARS['R16 · 000011 · diffuser']:
            assert ident=='entry-canopy-downlights' and m.node_tree.animation_data and len(m.node_tree.animation_data.drivers)
        else:
            assert any(n.type=='BSDF_TRANSPARENT' for n in m.node_tree.nodes)
            assert any(n.type in ('BSDF_GLOSSY','BSDF_ANISOTROPIC') for n in m.node_tree.nodes)
        delta[name,index]=(old,new)
    assert len(delta)==11
    return delta
if __name__=='__main__':export()
