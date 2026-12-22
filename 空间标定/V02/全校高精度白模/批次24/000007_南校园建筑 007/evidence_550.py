"""Write the frozen identity and source registry without embedding primary source media."""
from pathlib import Path
import hashlib,json,sys
R=Path(__file__).resolve().parent
photos=Path(sys.argv[1]) if len(sys.argv)>1 else None
rows=[
 ("550-her","海珠区保护图则 HZ_01_0071：四面、墙基、挡雨檐和琉璃花砖","documented","https://www.haizhu.gov.cn/gzhzgh/attachment/7/7431/7431216/9000395.pdf#page=73","heritage.pdf"),
 ("550-front","原化学学院 550 号南正立面","photo_estimated","https://ce.sysu.edu.cn/zh-hans/article/1113","old-front-02.jpg"),
 ("550-ortho","两套卫星影像核对双侧瓦檐和屋顶中脊设备","photo_estimated","https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer","esri-19-raw.jpg"),
 ("550-platform","物理学院共享平台在 550 栋","documented","https://phys.sysu.edu.cn/research-platform","platform.html"),
 ("550-open","物理学院 2026 现场开放日展廊、仪器和二楼厅实拍","documented","https://phys.sysu.edu.cn/lampad/article/765","open-day-03.jpg"),
 ("550-hallphoto","同栋开放日讲学厅墙板、座排和吊顶","photo_estimated","https://phys.sysu.edu.cn/lampad/article/765","open-day-02.jpg"),
 ("550-lecture","校方二楼 217 报告厅使用说明","documented","https://phys.sysu.edu.cn/event/1219","hall217.html"),
 ("550-history","化学院搬迁后移交物理学院的楼史","documented","https://phys.sysu.edu.cn/about/history","phys-history.html"),
 ("550-design","按展研功能和公制净尺度重建未公开的空间","inferred",None,None),
 ("550-terrain","冻结校园显示地形与独立台阶接地","inferred",None,None),
]
d=[]
for key,title,state,url,name in rows:
    path=photos/name if photos is not None and name else None
    if path and path.is_file():
        with path.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    else:
        sha=None
    d.append(dict(id=key,title=title,state=state,url=url,source_sha256=sha,public_scope="link_only" if url else "project"))
src=json.loads((R/"campus_input.json").read_text(encoding="utf8"))
(R/"evidence.json").write_text(json.dumps(dict(part_id=src["part_id"],geometry_revision=src["geometry_revision"],records=d),ensure_ascii=False,indent=2)+"\n",encoding="utf8")
