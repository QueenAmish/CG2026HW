"""Recoverable journal, prerequisites and revision tracking."""
from project162 import *
from datetime import datetime,timezone
import shutil
LOG=ROOT/"工作台账.json"
def touch(stage,task,decision,files,quality='open'):
    ledger=read(LOG) if LOG.exists() else {
        "version":"M3 R16.2","base":"R16.1 近景版","source_sha256":BASE_HASH,"deadline":"2026-12-13 14:47:08 UTC",
        "scope":"北门及滨江已建带、北湖、岭南学院、超泉、松园湖、松涛园、新体育馆的连片母件。保留单栋与外部片区现状。",
        "active_status":"独立环境修订，不改变登记事实",
        "owners":{"root":"接地、植被、影像与整体验收","fabric":"建筑饰面、修缮与陈设使用痕迹","hardscape":"道路、水景、硬质景观","life":"室内外设施及可移动物件"},
        "steps":[]}
    stamp=datetime.now(timezone.utc).isoformat(timespec="seconds")
    item={"time":stamp,"step":stage,"task":task,"status":quality,"result":decision,
          "files":[str(t) for t in files],"space_GiB":round(shutil.disk_usage(ROOT).free/2**30,2)}
    ledger["steps"].append(item)
    write(LOG,ledger)
    md=["# R16.2 连片环境制作记录","",ledger['scope'],"","| UTC | 工序 | 状态 | 处置与复查 |","|---|---|---|---|"]
    for r in ledger["steps"]:
        md.append("| "+r['time'][5:16].replace("T"," ")+" | "+r['task']+" | "+r["status"]+" | "+r["result"]+" |")
    (ROOT/"进度与检查点.md").write_text("\n".join(md)+"\n",encoding="utf8")

if __name__=="__main__":
    if len(sys.argv)>3:
        touch(sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[5:],sys.argv[4] if len(sys.argv)>4 else "进行中")
    elif not LOG.exists():
        touch("00","锁定原版","台账有 97 个已验白模部件。扫描 28,064 个项目文件，读取 1,401 份报告与记录、64 个交付 ZIP 的内容目录。核对 R16.1 场景摘要。",["复核/项目交付与验收索引.json"],"已核")
        touch("01","资料核读","同址地面照、五期航片、室内与历史材料、实景对照图已定位。额外核看原作者浴场影像及技术案例，按机位与要素记录。",["资料与建模依据.md"],"持续补证")
        touch("02","整区预审","北湖西南段接边出现 31 个偏离点，检查点最大高差约 0.377 m。其余三片区道路、楼梯和入口检查未报失效。",["复核/基线预审.json"],"需返工")
        touch("03","接地白模复验","锁定原高程和校道，修正 489 个独立显示节点，重开实测回归后岸边最大偏差约 0.0165 m。四栋外缘、北门、路廊、两馆及松园湖复查通过。",["北湖岸坡与两区收边_白模补件.blend","复核/接地白模预审.json","预览/接地"],"通过")
        touch("04","植被与土层输入","已经从 11 组原生草簇恢复 653,029 个布局单元，将树荫、近水、草缘和裸土分别记录。",["复核/地被分区.json","参数/地表扫描来源.json"],"待验材质")
        touch("05","硬件测试","现有 i5-13500H 的 Cycles 设备为 CPU。已测试真实网格与相机，检查 4K 直接渲染和更多方案。",["复核/真实漫游采样耗时.json"],"进行中")
