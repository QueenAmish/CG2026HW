from sector25 import *
from screen25 import a,b
import shutil
dest=next((SCHOOLS/'批次29').glob('000286*'))
def evidence():
 t=read(dest/'campus_input.json');w=read(REPORT/'北湖院楼取位.json')
 records=[
 dict(id='CAD21',state='documented',url='https://zwc.sysu.edu.cn/article/377',locator='2021 道路工程第一施工段图页1。按原第28批五锚变换，红线56563、56564与黑线35094至35103。东北分栋，庭院水池、房间走向及台阶可辨。',sha256=digest(H['000014']/'私有取证/cad21.pdf')),
 dict(id='REG',state='documented',url='https://inc.sysu.edu.cn/cat/156',locator='楼号表分列392和394。旧 OSM 4003088 的名称不能代替楼号。'),
 dict(id='INDEX',state='documented',url='https://graduate.sysu.edu.cn/sites/default/files/2019-01/%E5%8D%97%E6%A0%A1%E5%9B%AD%E9%BB%84%E4%BC%A0%E7%BB%8F%E5%A0%82%EF%BC%88%E9%BB%84%E9%93%AD%E8%A1%8D%E5%A0%82%E3%80%81%E6%9E%97%E6%8A%A4%E5%A0%82%EF%BC%89%E8%80%83%E5%9C%BA%E5%88%86%E5%B8%83%E5%9B%BE.pdf',locator='校方考场示意图。检索可读说明显示二层及以上不连通。原图网页读取未成功，按文字和另两份资料交叉使用。'),
 dict(id='MBA',state='documented',url='https://lingnan.sysu.edu.cn/node/1838',locator='叶葆定堂三楼李惠荃讲学厅。'),
 dict(id='REC',state='documented',url='https://lingnan.sysu.edu.cn/article/3936',locator='一楼门外报到，沿首层入口组织通行。'),
 dict(id='AIR21',state='photo_estimated',url='https://www.bilibili.com/video/BV1Y3411i7wY/?t=3',publisher='666花下客666',locator='2021 年航片，0.2、1.9、3.0、4.1秒由北向南。叶葆定堂上长下短的两级深色窗带、退入的首层、白墙平顶、林护堂顶层与竖向楼梯间。',sha256=digest(a)),
 dict(id='AIR24',state='photo_estimated',url='https://www.bilibili.com/video/BV12mydYWE2o/?t=104',publisher='飞翔xmfly',locator='2024 年 97、104、110、113 秒，向南看湖东围合组团；273 秒向北。西侧粗读八列深窗，顶层开敞阴影，北端两列小竖窗和侧边窄高窗。',sha256=digest(b)),
 dict(id='ORTHO',state='photo_estimated',url='https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer',locator='工作站已存北湖东部影像，19级 427141–2 列 227543–4 行。校对内院和池、东部楼梯、东侧未连通缺口。日期待核。'),
 dict(id='GROUND',state='inferred',locator='公共面来自 R18.6 保存场景实网格。地面坡度、内部通行、楼板和屋面标高为显示口径。'),
 dict(id='DESIGN',state='inferred',locator='朝向与主轮廓依据同址图。未见的南、东、内院窗列、内部房间细分、设备、用途和材料均按教学场景推定。')]
 d={k:t[k]for k in ['part_id','entity_id','geometry_revision']};d.update(display_revision='B29-392-394-01',records=records,distribution='原照片及视频仅供工作站校对，交付保留来源记录。')
 write(dest/'evidence.json',d)
 text=f"""# 北湖东侧组团 · 392 与 394

本次将两个历史时期、三个相邻翼部和一栋 MBA 教学楼归在同一冻结部件下。以原位轮廓、道路和水塘校核配准，冻结信息只读。相对原点沿用 EPSG:32649。证据和推定状态见 [证据索引](evidence.json)。

## 轮廓核对

2021 年道路施工图 56563 与 56564 已分开回读。394 的投影约 {w['cad394']:.1f} 平方米，392 组团投影约 {w['cad392']:.1f} 平方米。旧显示投影约 {w['prior']:.1f} 平方米，双向差集达 {w['exclusive_diff']:.1f} 平方米。现场开口、各翼走向和小院水体与同址航片吻合度高于冻结体块。平移取位保留第 28 批工程配准误差，不作现场测绘。模型范围的东侧水塘和场外高楼没有被并入同一楼体。

![原位核对](轮廓核对.png)

## 逐处构造依据

- 北部 394 楼，图上标注 2000 年和 A3。北立面白色外墙，南向拍摄时在画面左边。北面有两段长度不同的深色带窗和退进门廊，灰色女儿墙面及屋顶机组。三层讲学厅和一层教学空间有编号与活动记录。与 392 组团的二层及以上独立出入。
- 西部 392 林护堂、黄铭衍堂及东南侧黄传经堂。施工图西端为 A5，北部与东部有 A6 高出部分，东南附楼局部 A3。西立面依航片的竖向分格与内退阴影，北端以窄窗和墙面组织。保留转角和屋顶中庭开口。内院与东边道路之间有可见通路。
- 校园步行尺度优先核对湖侧、北口、内院水池和出入口路线。屋顶低空视点核对不同年代的楼层、平台、屋面、楼梯间与天井。室内分隔和设备按资料与用途补全的部分保持推定。本楼当前仍在制作中，未通过单栋验收。
"""
 (dest/'资料与建模依据.md').write_text(text,'utf8');shutil.copyfile(VIEW/'轮廓核对.png',dest/'轮廓核对.png')
if __name__=='__main__':evidence()
