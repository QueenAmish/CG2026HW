import hashlib,json
from pathlib import Path
P=Path(__file__).resolve().parent
R=P.parent/"lingnan276_refs"
rows=[
 ("388-map","2021 施工总平同坐标位置","documented","https://zwc.sysu.edu.cn/article/377","east-road-2021.pdf"),
 ("388-west","2024 文旅官网 388 栋正面","photo_estimated","https://www.prdculture.org.cn/ygawlzxw/jylslgd/202410/ed91c91f265748a79269104fb051bf1d.shtml","country-05.jpg"),
 ("388-porch2011","AlexHe34 2011 门廊斜照 CC BY-SA 3.0","photo_estimated","https://commons.wikimedia.org/wiki/File:Lingnan_University%27s_building.jpg","wikimedia2011.jpg"),
 ("388-history","1922 马应彪招待室与 1989 扩建记载","documented","https://lingnan.sysu.edu.cn/alumni/article/222","history-13.jpg"),
 ("388-roof","Google 与 Esri 正射屋面校对","photo_estimated","https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer","esri-19-raw.jpg"),
 ("388-room104","校方 2026 学术讲座在 388 栋 104","documented","https://lingnan.sysu.edu.cn/event/3938","event2026.html"),
 ("388-room2","校方 2016 金融工程研究中心二楼会议室","documented","https://lingnan.sysu.edu.cn/cferm/xsjz/jz01/1673.htm",None),
 ("388-sign","1981 商承祚题匾与窗扇加设记录","documented","https://www.sysu.edu.cn/news/info/2161/637151.htm","signage.html"),
 ("388-program","走廊、客厅、研讨、后勤等使用推定","inferred",None,None),
 ("388-site","冻结校园地形和西门前道路显示过渡","inferred",None,None),
]
d=[dict(id=i,title=name,state=state,url=url,local_reference_sha256=hashlib.sha256((R/file).read_bytes()).hexdigest() if file and (R/file).is_file() else None)
 for i,name,state,url,file in rows]
a=json.loads((P/"campus_input.json").read_text(encoding="utf8"))
(P/"evidence.json").write_text(json.dumps(dict(part_id=a["part_id"],geometry_revision=a["geometry_revision"],records=d),ensure_ascii=False,indent=2)+"\n",encoding="utf8")
