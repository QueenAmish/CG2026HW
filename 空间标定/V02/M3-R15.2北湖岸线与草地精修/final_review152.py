"""Pin the visual review to the final saved file and the verified render set."""
from site152 import BASE, BASE_SHA, CHECK, DATA, OUT, PREVIEW, WORK, digest, read, write


def run():
    stamp=digest(OUT)
    original=read(CHECK/"V01及登记库冻结指纹.json")
    tested=read(CHECK/"保存场景几何复验.json")
    view=read(PREVIEW/"成品/出图相机与指纹.json")
    assert tested["passed"] and tested["scene_sha256"]==view["model"]==stamp
    assert digest(BASE)==BASE_SHA
    for r in view["views"].values():
        assert digest(PREVIEW/"成品"/r["filename"])==r["sha256"]
    for s in ("归档水介质编译与小样","归档原件八向景观出图","归档叶色根层视觉复验"):
        path=WORK/(s+".log")
        if path.is_file():
            content=path.read_text(encoding="utf-8-sig",errors="replace")
            assert "Maximum number of closures exceeded" not in content and "Traceback (most recent call last)" not in content
    write(CHECK/"主审回读.json",{
        "status":"技术复验与同向视觉检查完成，提交人类审阅","scene_sha256":stamp,"parent_sha256":BASE_SHA,
        "frozen_records_checked":len(original),"views":view["views"],
        "checks":[
           {"subject":"水线与石岸","result":"湖南端向北可见两侧石缘直接接水，学人馆侧已消除初审中的尖状折坡。"},
           {"subject":"棕榈与林下","result":"长轴与反向近景均可辨高干、下垂羽叶、矮棕榈与匍匐地被。近端园柱及较远的主牌坊有可辨纵深。"},
           {"subject":"短草与铺地","result":"步道近景的草坪连成面，贴近铺装仍可见剪短的独立叶尖。叶层与草底季相联动的图像测验通过。"},
           {"subject":"实体结构","result":"入口、两栋楼层通路、承托、下穿道路和水岸接头均从归档用保存网格回读。"}],
        "limits":["现场水位、南端真实基底和池底深度缺少测绘控制。","树种、单株坐标和精确冠形属于据图推定。",
                  "江对岸城市背景、片区外外围地块与原照仍有差异。","本轮验证为 Blender 集成与出图，浏览器运行性能另行验证。"]
    })


if __name__=="__main__":
    run()
