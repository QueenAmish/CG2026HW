"""Read-only adapters for older acceptance functions. Never hide, rename or relink a Blender ID.
Earlier R14 uses an exact material label as the asphalt class; R16 indexes a closed B1.1
component set. Later props keep their associated part IDs, verified separately with their surfaces."""
from project162 import *
from types import SimpleNamespace
class Source:
    def __init__(self,o,aliases):
        self.original=o;slots=[]
        for sl in o.material_slots:
            m=sl.material
            if m and m.get("r162_original_mat"):
                assert m.get('r162_profile') and m.use_nodes
                code=m['r162_original_mat']
                aliases[m.name]=code;slots.append(SimpleNamespace(material=SimpleNamespace(name=code)))
            else:slots.append(sl)
        self.material_slots=slots
    def __getattr__(self,k):return getattr(self.original,k)
    def __getitem__(self,k):return self.original[k]
    def __contains__(self,k):return k in self.original
class Objects(list):
    def get(self,name,default=None):return next((o for o in self if o.name==name),default)
    def __getitem__(self,k):
        if isinstance(k,str):return self.get(k)
        return super().__getitem__(k)
class Scope:
    def __init__(self,s,items):self.original=s;self.objects=Objects(items)
    def __getattr__(self,k):return getattr(self.original,k)
    def __getitem__(self,k):return self.original[k]
    def __contains__(self,k):return k in self.original
def retained(s,digest):
    q=read(CHECK/'主审回读.json')
    assert q["input"]==digest and q["passed"] and q["roads"]["passed"] and q["furniture"]["passed"]
    props={z['id'] for z in q["furniture"]["placements"]};assert len(props)==q["furniture"]["tested"]
    all_scene=[v for v in s.objects];found=[u for u in all_scene if key(u) in props]
    assert len(found)==len(props)
    additions=set(q["roads"]["new_geometry"])
    assert len([u for u in all_scene if key(u) in additions])==len(additions)==10
    original=Scope(s,[u for u in all_scene if key(u) not in (props|additions)])
    aliases={}
    ground=Scope(s,[Source(u,aliases) if u.type=="MESH" and 'source_surface_code' in u.data.attributes else u for u in all_scene])
    return original,ground,dict(independently_verified_props=sorted(props),new_water_and_cover=sorted(additions),material_class_aliases=aliases,
      scope="Source component membership only for the original R16 count. All R14 faces, positions, codes and Z tests are actual saved data. Recover road class from the documented active material's r162_original_mat. Occupied PBR and props are verified on the complete file.")
