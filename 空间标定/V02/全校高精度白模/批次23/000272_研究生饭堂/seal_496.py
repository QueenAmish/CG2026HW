"""Fingerprint distributable sources, model and regenerated review artifacts."""

import argparse
import hashlib
import json
from pathlib import Path
import zipfile


H=Path(__file__).resolve().parent
PRIVATE=H.parent/"private"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def load(name):
    return json.loads((H/name).read_text(encoding="utf-8-sig"))


def write(name,data):
    (H/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def originals(campus_pdf):
    return [
        ("496-CAD24",campus_pdf,"1 页校号与地块图，校方公开"),
        ("496-ENTRY19",PRIVATE/"sysu-2019-18.png","2019 校总务部入口原图"),
        ("496-COUNTER19",PRIVATE/"sysu-2019-19.png","2019 校总务部餐台原图"),
        ("496-DAY23",PRIVATE/"open-day-2023.jpg","2023 开放日指南刊图"),
        ("496-DRONE24",PRIVATE/"BV12mydYWE2o-215.jpg","2024 西面航拍 03:35 工作截图"),
        ("496-DRONE23",PRIVATE/"BV1Mj411q77W-176.jpg","2023 上空航拍 02:56 工作截图"),
        ("496-WALK21",PRIVATE/"west-walk-contact-1.jpg","2021 04:10–08:09 视频故事板工作合页"),
        ("496-SAT",PRIVATE/"496-google-raw.jpg","同坐标卫星取证工作截片"),
    ]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--campus-pdf",type=Path,required=True)
    p.add_argument("--zip",type=Path,required=True)
    args=p.parse_args()
    rendered=load("渲染来源.json")
    audit=load("保存网格专项回读.json")
    shared=load("工程回读.json")
    linked=load("同坐标追加核验.json")
    model_hash=sha(H/"model.blend")
    assert model_hash==rendered["saved_model_sha256"]==audit["blend_sha256"]["496"]
    assert len(rendered["views"])==22
    assert shared["passed"] and shared["required_views_verified"]==11
    assert linked["passed"] and linked["parts"][0]["mesh_count"]==shared["components"]
    for view in rendered["views"].values():
        assert sha(H/view["path"])==view["sha256"]
    sources=[]
    for key,file,label in originals(args.campus_pdf):
        sources.append({"source_id":key,"filename":file.name,"purpose":label,"sha256":sha(file),
                        "distribution":"仅提供来源链接与指纹，原附件保留工作站"})
    manifest_paths=[
        "model.blend","model.json","design_496.json","campus_input.json","terrain_input.json.gz",
        "evidence.json","资料与建模依据.md","同向对读索引.md","验收记录.md",
        "build_496.py","geometry_496.py","exterior_496.py","circulation_496.py","interior_496.py",
        "site_496.py","render_496.py","audit_496.py","draw_readback_496.py","seal_496.py",
        "工程回读.json","保存网格专项回读.json","同坐标追加核验.json","冻结原始输入复核.json","渲染来源.json",
        *sorted(item.relative_to(H).as_posix() for item in (H/"visual").glob("*.png")),
    ]
    manifest={"part_id":"SYSU-SC-DRAFT-PART-000272","campus_number":"496","model_sha256":model_hash,
              "source_contact":"原始出处、时点、许可证状态见 evidence.json 和 workstation_sources。",
              "map_attribution":"冻结轮廓包含 © OpenStreetMap contributors；https://www.openstreetmap.org/copyright",
              "workstation_sources":sources,"sha256":{name:sha(H/name) for name in manifest_paths}}
    manifest_name="制作方分发指纹.json"
    write(manifest_name,manifest)
    archive=args.zip.resolve()
    with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=7) as out:
        for name in [*manifest_paths,manifest_name]:
            out.write(H/name,name)
    with zipfile.ZipFile(archive) as result:
        assert result.testzip() is None and set(result.namelist())=={*manifest_paths,manifest_name}
        assert all(hashlib.sha256(result.read(name)).hexdigest()==h for name,h in manifest["sha256"].items())
    archive.with_name(archive.name+".sha256").write_text(f"{sha(archive)}  {archive.name}\n",encoding="utf-8")
    print(json.dumps({"model_sha256":model_hash,"archive_sha256":sha(archive),"public_files":len(manifest_paths)+1,
                      "private_sources_recorded":len(sources)},ensure_ascii=False))


if __name__=="__main__":
    main()
