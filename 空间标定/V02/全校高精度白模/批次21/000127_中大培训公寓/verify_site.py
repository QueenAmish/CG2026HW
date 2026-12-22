"""Measure rendered cut and fill against the frozen terrain directly from the saved 103 mesh."""
from pathlib import Path
import gzip
from hashlib import sha256
import json
import math
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from layout import PLAN
from site_mesh import DINER_PAD, RAMP_HOME, RAMP_WORK, Terrain

class MeterAxes:
    origin=PLAN["axis"]["xy_origin"]
    u=PLAN["axis"]["u_xy"]
    v=PLAN["axis"]["v_xy"]

    def point(self,u,v,z):
        return Vector((self.origin[0]+self.u[0]*u+self.v[0]*v,
                       self.origin[1]+self.u[1]*u+self.v[1]*v,z))

def run():
    with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf-8") as f:
        source=json.load(f)
    axis=MeterAxes()
    raw=Terrain(axis,source)
    model=ROOT/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(model),load_ui=False)
    vertices=[]
    polygons=[]
    for o in bpy.data.collections["Campus_Model"].all_objects:
        if o.type!="MESH" or o.get("role")!="site":
            continue
        off=len(vertices)
        vertices.extend(o.matrix_world@x.co for x in o.data.vertices)
        polygons.extend([off+i for i in p.vertices] for p in o.data.polygons)
    surface=BVHTree.FromPolygons(vertices,polygons)
    extents={"公寓门前缓坡":RAMP_HOME,"西翼办公入口":RAMP_WORK,"东翼餐饮踏步与铺装":DINER_PAD,
             "南后厨台阶":(46.035,47.345,-.97,0.),"南辅梯出口台阶":(37.335,38.645,-.97,0.)}
    rows=[]
    for k,(a,b,c,d) in extents.items():
        nx=math.ceil((b-a)/.18)
        ny=math.ceil((d-c)/.18)
        du=(b-a)/nx
        dv=(d-c)/ny
        discrepancies=[]
        for i in range(nx):
            for j in range(ny):
                u=a+(i+.5)*du
                v=c+(j+.5)*dv
                frozen=raw.grade(u,v)
                hit=surface.ray_cast(axis.point(u,v,17.5),Vector((0.,0.,-1.)),4.5)[0]
                if hit is None:
                    raise AssertionError((k,u,v))
                discrepancies.append(float(hit.z)-frozen)
        area=du*dv
        rows.append({"location":k,"sampling_max_grid_step_m":.18,"sample_count":len(discrepancies),
                     "plan_area_m2":round(nx*ny*area,3),
                     "display_cut_m3":round(-sum(min(z,0) for z in discrepancies)*area,3),
                     "display_fill_m3":round(sum(max(z,0) for z in discrepancies)*area,3),
                     "display_difference_m_range":[round(min(discrepancies),4),round(max(discrepancies),4)]})
    record={"model_sha256":sha256(model.read_bytes()).hexdigest(),
            "scope":"按最终保存后场地上表面与冻结显示三角面的垂向差作中点积分，结果包含铺装和台阶的几何体积解释。",
            "datum":"EGM2008 项目显示",
            "source":"terrain_input.json.gz / Campus_Model site mesh",
            "profiles":"boards/03_入口与接地.png","patches":rows}
    (ROOT/"场地挖填回读.json").write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(record,ensure_ascii=False))

if __name__=="__main__":
    run()
