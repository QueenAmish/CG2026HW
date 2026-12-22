"""Write the local vegetation handoff mask and dependency fingerprints."""

from hashlib import file_digest
import json
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import Polygon, mapping


HERE = Path(__file__).resolve().parent
OLD = HERE.parents[2] / "M3-R16北湖西岸岭南学院连续景观"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    with path.open("rb") as file:
        return file_digest(file,"sha256").hexdigest()


def polygon(geometry, name, follows, **fields):
    return {"type":"Feature","geometry":geometry,"properties":{"label":name,"contact_rule":follows,**fields}}


def write_mask():
    basin,border,*_ = read(OLD/"建筑/超泉/接地与通行留白.geojson")["features"]
    north = read(OLD/"建筑/岭南堂入口/接地修正范围.geojson")["features"][0]
    raw = np.load(HERE/"读取/南庭旧砖板片.npz")
    pieces = np.concatenate([raw[key] for key in ("brick_xy","edge_xy")])
    hard = sh.buffer(sh.union_all(sh.polygons(pieces),grid_size=.0002),.015).simplify(.002,preserve_topology=True)
    trees = read(HERE/"读取/南庭砖板与树位.json")["trees"]
    forest = []
    for r in trees:
        position = r["root_m"]
        forest.append({"type":"Feature","geometry":{"type":"Point","coordinates":position},
                       "properties":{"label":r["id"],"contact_rule":"已核树脚定位与冠幅保持",
                                     "canopy_radii_m":r["crown_radii_m"],"source_ground":r["support"]}})
    output = {"type":"FeatureCollection","name":"岭南堂与超泉 · 接地、铺装、根脚保护 · V01米制",
              "features":[
                  polygon(north["geometry"],"北阶调坡范围","仅原软地地被按实网格支承高度复投"),
                  polygon(basin["geometry"],"超泉池体","此域为池底、池壁与水面，避让地被和树根"),
                  polygon(border["geometry"],"超泉岸地","保留软地的实际地被，调坡后垂直复投"),
                  polygon(mapping(hard),"南门庭旧砖板","仅砖板和砖缝近区排让草根"),
                  *forest,
              ]}
    path = HERE / "植被排让与接地范围.geojson"
    path.write_text(json.dumps(output,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf8")
    return path


def main():
    mask = write_mask()
    immediate = ("lingnan171.py","terrain_lingnan171.py","sign_lingnan171.py","岭南堂局部精细构件.blend","evidence.json",mask.name)
    outputs = {f:sha(HERE/f) for f in immediate}
    before_after = {}
    for p in sorted((HERE/"同机位").glob("*-实看记录.json")):
        record = read(p)
        shot = record["camera"]
        before = p.with_name(shot+"-当前地表.png")
        after = p.with_name(shot+"-局部接回.png")
        assert sha(before)==record["before_image_sha256"] and sha(after)==record["after_image_sha256"]
        before_after[shot] = {"before":[before.relative_to(HERE).as_posix(),sha(before)],
                              "after":[after.relative_to(HERE).as_posix(),sha(after)],
                              "original_palms":record.get("local_original_palms",0),
                              "current_exterior":record.get("exterior_sha256"),
                              "surroundings":record.get("adjacent_buildings",{}),
                              "original_view_trees":record.get("original_view_trees",[]),
                              "entry_lettering":record.get("lettering")}
    checks = {}
    for p in sorted((HERE/"复验").glob("*-接合保存回读.json")):
        check = read(p)
        checks[p.stem] = {"passed":check["passed"],"report":p.relative_to(HERE).as_posix(),
                          "sha256":sha(p),"input_sha256":check["canonical_ground_source_sha256"],
                          "point_sample":check.get("active_point_sample")}
    signs = {}
    for path in sorted((HERE/"复验").glob("*-北门字槽回读.json")):
        r = read(path)
        if r["entry_sha256"] == outputs["sign_lingnan171.py"]:
            signs[r["source_kind"]] = {"passed":r["passed"],"report":path.relative_to(HERE).as_posix(),"sha256":sha(path)}
    info = {"passed":len(checks)>=2 and all(r["passed"] for r in checks.values())
             and set(signs)=={"raw","cached"} and all(r["passed"] for r in signs.values())
             and set(before_after)=={"B04","B05","B17"} and
             all(r["current_exterior"] and r["entry_lettering"] and r["surroundings"] for r in before_after.values()),
            "inputs_and_entry":outputs,"reopened":checks,"entry_lettering":signs,"same_cameras":before_after}
    (HERE/"交付校验.json").write_text(json.dumps(info,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(info["passed"],outputs,len(checks),len(before_after),flush=True)


if __name__ == "__main__":
    main()
