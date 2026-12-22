"""Evidence registry and model labels for 610."""
from pathlib import Path
import hashlib,json

ROOT=Path(__file__).resolve().parent
REFS=ROOT.parent/"staff267_refs"
PLAN="https://zwc.sysu.edu.cn/sites/default/files/2024-07/施工范围示意图.pdf"
DATA=[
 ("610-PLAN","校方总平图，610身份与临湖体量","documented",PLAN,"site-plan.pdf"),
 ("610-AERIAL","北东低翼、八角屋面和屋顶构筑参考","photo_estimated","https://www.google.com/maps/@23.0964557,113.2881572,21z/data=!3m1!1e3","google-20-raw.jpg"),
 ("610-ORTHO","卫星交叉核对，西湖侧树遮挡","photo_estimated","https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer","esri-19-raw.jpg"),
 ("610-IDENTITY","幼儿园与相邻 609/610 区位；照片不用于推定 610 八角立面","documented","https://zwc.sysu.edu.cn/article/542","after.html"),
 ("610-HIST-LEASE","历史租赁用途、首层门牌、138.05 平方米招租口径","documented","https://zwc.sysu.edu.cn/article/350",None),
 ("610-L2-TRAINING","二楼多功能活动与培训","documented","https://zdgh.sysu.edu.cn/search?page=85","classes85.html"),
 ("610-301","301 书画培训室","documented","https://zdgh.sysu.edu.cn/article/519",None),
 ("610-303","303 电钢琴课程，公告每组20人","documented","https://zdgh.sysu.edu.cn/article/506",None),
 ("610-CHESS","校工会棋类活动；具体房位为推定","documented","https://zdgh.sysu.edu.cn/search?page=171",None),
 ("610-PROGRAM","按本栋轮廓、三层功能与尺度配置的推定展示构造","inferred",None,None),
 ("610-GRADE","来自冻结校园地形的局部显示过渡","inferred",None,None),
]

def generate():
    campus=json.loads((ROOT/"campus_input.json").read_text(encoding="utf8"))
    records=[]
    for key,name,state,url,local in DATA:
        record={"id":key,"title":name,"state":state,"url":url,"redistribution":"link_only" if url else "project"}
        if local and (REFS/local).exists():
            with (REFS/local).open("rb") as file:
                record["reference_sha256"]=hashlib.file_digest(file,"sha256").hexdigest()
        records.append(record)
    (ROOT/"evidence.json").write_text(json.dumps(dict(part_id=campus["part_id"],geometry_revision=campus["geometry_revision"],records=records),
        ensure_ascii=False,indent=2)+"\n",encoding="utf8")

if __name__=="__main__":
    generate()
