"""The three distinct local entrances and their registered road contacts."""

from math import ceil, floor, hypot

import basis351 as b
from mesh351 import Parts
from plant351 import shrub
from stairs351 import body


class Surface:
    def __init__(self, groups):
        self.tiles = {}
        for triangles in groups.values():
            for tri in triangles:
                x, y = zip(*[p[:2] for p in tri])
                for i in range(floor(min(x)), floor(max(x))+1):
                    for j in range(floor(min(y)), floor(max(y))+1):
                        self.tiles.setdefault((i,j), []).append(tri)

    def point(self, x, y):
        for p, q, r in self.tiles.get((floor(x),floor(y)), ()):
            d = (q[0]-p[0])*(r[1]-p[1])-(r[0]-p[0])*(q[1]-p[1])
            if abs(d) < 1e-12:
                continue
            u = ((x-p[0])*(r[1]-p[1])-(y-p[1])*(r[0]-p[0]))/d
            v = ((q[0]-p[0])*(y-p[1])-(q[1]-p[1])*(x-p[0]))/d
            if min(u,v)>-1e-7 and u+v<1+1e-7:
                return x,y,p[2]+u*(q[2]-p[2])+v*(r[2]-p[2])
        raise ValueError(f"No site surface under {(x,y)}")

    def line(self, first, last, pitch=.42):
        x0,y0 = first
        x1,y1 = last
        steps = max(1, ceil(hypot(x1-x0,y1-y0)/pitch))
        return [self.point(x0+(x1-x0)*i/steps, y0+(y1-y0)*i/steps) for i in range(steps+1)]


def east_entry(building, surface):
    z = b.LEVELS["L1"]
    opening_y = b.SHOP_DOOR_Y
    a,c = 1.42,5.92
    landing_x = 56.08
    treads_end = 57.27
    foot = surface.point(treads_end,opening_y)[2]
    footing = min(surface.point(x, y)[2] for x in (55.004,56.08,56.624)
                  for y in (1.261,6.043,7.158))-.14
    steps = 3
    rise = (z-foot)/steps
    run = treads_end-landing_x
    dx = run/steps
    flight = body(lambda x,y,h:(treads_end-x,-y,h), (-c,-a), run, steps, foot, rise)
    landing = Parts().box(b.EAST_FACE,landing_x,1.24,6.05,footing,z,"stone")
    building.mesh("site/shop.steps", "园东路南翼店前短阶与止滑条", "stair", flight,
                  sources=("SHOP-GROUND-2019","SHOP-2024-PREVIEW","WALK-SITE-351","DESIGN-351"), walk="support")
    building.mesh("site/shop.landing", "超市门槛外平台", "site", landing,
                  sources=("WALK-SITE-351","DESIGN-351"), walk="support")

    side = Parts().box(55,55.98,6.05,7.165,footing,z+.015,"stone")
    side.box(55.98,56.352,6.05,7.165,footing,z-.169,"stone")
    side.box(56.352,56.63,6.05,7.165,footing,z-.358,"stone")
    building.mesh("site/shop.side-shop-steps", "园东路侧门 · 分段短平台", "site", side,
                  sources=("SHOP-JD-SIDE","WALK-SITE-351","DESIGN-351"),walk="support")

    outside = surface.line((b.SHOP_ROAD[0]-.014,opening_y),(treads_end+.075,opening_y))
    outside.extend((treads_end-(i+.49)*dx,opening_y,foot+(i+1)*rise) for i in range(steps))
    outside.extend(((55.66,opening_y,z),(55.04,opening_y,z),(54.70,opening_y,z),(53.64,opening_y,z)))
    return outside


def post_entry(building, surface):
    z = b.LEVELS["B1"]
    post_y = b.POST_DOOR_Y
    # The raised service threshold is an extension of the landing through the masonry.
    threshold=((-1.19,37.82),(0,37.82),(0,37.98),(.345,37.98),(.345,39.33),
               (0,39.33),(0,39.52),(-1.19,39.52))
    service=Parts().prism([(*p,z-.111) for p in threshold], [(*p,z+.198) for p in threshold],"concrete")
    service.box(-1.426,-1.19,37.83,39.52,z-.115,z+.093,"stone")
    building.mesh("site/post.side-landing","快递旁金属门的独立低台阶", "site",service,
                  sources=("POST-GROUND-HIST","WALK-SITE-351","DESIGN-351"),state="photo_estimated",walk="support")
    planter=Parts()
    ends=[(-1.83,45.73),(-.09,45.73),(-.09,46.93),(-1.83,46.93)]
    soil_base=surface.point(-.14,45.97)[2]
    planter.prism([(*p,soil_base-.16) for p in ends],[(*p,soil_base+.17) for p in ends],"brick_skirt")
    planter.box(-1.79,-.129,45.78,46.89,soil_base+.165,soil_base+.206,"soil")
    right=surface.point(-.42,37.31)[2]
    planter.box(-1.28,-.15,36.91,37.56,right-.132,right+.159,"brick_skirt")
    planter.box(-1.239,-.187,36.955,37.518,right+.156,right+.178,"soil")
    building.mesh("site/post.planter","快递主面 · 左侧低花槽和右手台旁砖池", "site_fixture",planter,
                  sources=("POST-GROUND-HIST","DESIGN-351"),walk="obstacle")
    for label,height,plants in (("north",soil_base+.206,((-1.46,46.10,.64,.215),(-1.07,46.48,.80,.255),
                                    (-.60,46.19,.57,.210),(-.98,46.10,.47,.140))),
                                ("south",right+.178,((-1.02,37.22,.57,.143),(-.72,37.35,.64,.17),
                                    (-.45,37.12,.43,.12)))):
        green=Parts()
        for index,(x,y,tall,spread) in enumerate(plants):
            shrub(green,(x,y,height),tall,spread,35100+index+(100 if label=="south" else 0))
        foliage=building.mesh(f"site/post.planting.{label}","门口花池 · 木质主干、自然分枝、曲面叶片和实体叶脉",
                              "site_fixture",green,sources=("POST-GROUND-HIST","DESIGN-351"),walk="obstacle")
        foliage.data.polygons.foreach_set("use_smooth",[True]*len(foliage.data.polygons))
    outside = surface.line((b.POST_ROAD[0]+.014,post_y),(-.016,post_y))
    outside.append((0.,post_y,z))
    outside.extend((x,post_y,z) for x in (.04,.12,.20,.34,.61,1.20))
    return outside


def furniture(building, surface):
    frames = Parts()
    for x,y in ((59.72,.47),(60.72,.47),(61.72,.47)):
        z = surface.point(x,y)[2]
        frames.tube([(x,y-.23,z-.014),(x,y-.23,z+.519),(x,y-.192,z+.634),(x,y-.099,z+.691),
                     (x,y+.099,z+.691),(x,y+.192,z+.634),(x,y+.23,z+.519),(x,y+.23,z-.012)],.025,"metal",12)
        frames.cylinder(x,y-.23,z-.009,z+.032,.050,"aluminum",14)
        frames.cylinder(x,y+.23,z-.009,z+.032,.050,"aluminum",14)
    building.mesh("site/shop.cycle_support", "前坪侧缘 · 靠墙车架候选", "site_fixture", frames,
                  sources=("WALK-SITE-351","DESIGN-351"), walk="obstacle")


def build(building, data):
    material = {"rim":"soil", "shop":"paving", "dorm":"paving", "post_approach":"paving"}
    for key, triangles in data["ground"].items():
        apron=building.mesh(f"site/{key}",f"351 场地 · {key}","site",Parts().surface(triangles,material[key]),
                            sources=("V01/校园显示地形","WALK-SITE-351"),walk="support")
        for face in apron.data.polygons:
            face.use_smooth=True
    base=building.mesh("reference/terrain","冻结显示地形 · 接边外","reference",Parts().surface(data["context"],"soil"),
                       sources=("V01/校园显示地形",),context=True)
    for face in base.data.polygons:
        face.use_smooth=True
    floor = b.LEVELS["L1"]
    surface = Surface(data["ground"])
    dorm = surface.line((b.DORM_DOOR_X,b.DORM_ROAD[1]+.012),(b.DORM_DOOR_X,b.SOUTH_FACE-.005))
    dorm.extend([(b.DORM_DOOR_X,b.SOUTH_FACE+.055,floor),(b.DORM_DOOR_X,-.43,floor),(b.CORRIDOR_X,1.30,floor)])
    shop = east_entry(building,surface)
    post = post_entry(building,surface)
    furniture(building,surface)
    contacts = {
        "west_end": surface.point(-.28,52.51),
        "north_foot": surface.point(28.35,58.28),
        "east_wall": surface.point(55.23,55.89),
        "south_foot": surface.point(47.88,-1.50),
        "inner_east": surface.point(25.01,31.76),
        "shop_landing": (55.56,b.SHOP_DOOR_Y,floor),
        "dorm_apron": surface.point(b.DORM_DOOR_X,-3.12),
        "post_landing": surface.point(-.39,b.POST_DOOR_Y),
        "songyuan_connection": dorm[0],
        "yuandong_connection": shop[0],
        "post_connection": post[0],
    }
    return {"dorm":dorm,"shop":shop,"post":post,"contacts":contacts}
