from context1910 import *
import shutil
def sources():
 r=read(R9/'evidence.json')['refs']
 contacts=[t for t in r if t['code']in ['axisN','501N','305NW','279SW','MT-W1','277NW']]
 changes={'305NW':'实拍可辨北面散生矮叶、零星黄花、百叶和两株棕榈。两株的老叶量明显不同。对应花带、柱边避让、枝叶高度和灰缝。','501N':'北门浅底深字系牌、勒脚、斜枝与矮灌木。校牌保留旧版实体文字。','axisN':'向北拍摄的逸仙路，右侧路口为多头园灯。树下砖道为小尺度铺砌，横枝上有附生植被。','279SW':'西坡的草层紧接砖道和树脚，零星留有裸土和黄叶。','MT-W1':'马丁堂西墙角和停车区的树下交界。','277NW':'门诊楼外墙下缘及常绿地被。'}
 for t in contacts:
    path=R9/t['local'];assert sha(path)==t['sha256']
    t['scope']=changes[t['code']]
 origin=[dict(number='31',file='SYSU-White-31-R19.4-public.zip'),dict(number='32',file='SYSU-White-32-R19.6-public.zip')]
 data=dict(base=s199,sha=sha(M10),version='R19.10',baseline='R19.9',units='m',frame='V01 / EPSG:32649 / X east, Y north, Z up / EGM2008 display heights',photo=contacts,artwork='Local geometry and display parameters are inferred from photo observations. No measured lighting or horticultural survey.',white=origin)
 dump(R10/'evidence.json',data)
 sources=''.join(f"- [{t['where']}]({t['link']}) · {t['date']} · {t['author']} · [{t['license']}]({t['rights']})。{t['scope']}\n" for t in contacts)
 (R10/'资料与建模依据.md').write_text(f"""# 中轴草坪 R19.10 · 资料与建模依据

## 选区和版本

沿用 R19.9 的 14 区边界和照明，保留全校 R18.9 中轴区域的 V01 坐标。原点采用 EPSG:32649 的项目局部坐标，东 X、北 Y、上 Z，1 单位为 1 米，EGM2008 项目显示标高。所有新物件均在同一文件中对准既有场地。独立白模中 080、081、089、091、124 采用第 32 批修订，115 保留第 31 批。各批的同号方案不可重叠载入。

## 同址照片

{sources}
照片来自项目内归档的 Wikimedia Commons 授权影像。照片原样收在轻量对照包，出处及许可按上表保留，evidence.json 包含文件指纹。模型图由工程实际网格取景。视角按同址特征估计，人物、临时停放物与标牌不保证逐一相同。

## 从实物到模型

- 希伦高屋的棕榈树脚保留原位。原版与北翼、阳台和屋顶等存在网格相交，修改上段倾斜方向和叶片弧度，添加枯扇叶与残留叶柄，做实际三角面交叉检查。楼前的低叶从成片覆盖过渡到零星短草。没有修改建筑和道路标高。
- 在已有老榕与 501 门侧斜树的干枝表面寻找附着点，计算真实的局部法向和距通道的高度。嫩枝与小叶均是可编辑实例。树龄、物种、附生密度和草叶的精确落位为推定。
- 路口灯位由东侧交叉口和树干相对位置估计。照片无法确定每一面，采用三臂加顶灯的模型，并隐藏同站旧推定灯及旧配光，保留其原网格。用原园灯分时开关控制。灯高、功率和具体位置不是实测数据。
- 砖道采用原位铺板加交错分缝着色，砖块标称宽约 25 cm，行距约 13 cm。保留原路缘、承托板和排水构件。转入自研渲染器前，程序纹理与实例需要按渲染器的支持情况烘焙或转换。
- 楼脚增加方向性水迹和局部泛色，北门实体牌面提高对比。修缮时间、颜色、纹理与反射率未现场标定。工程用于图形学课程展示，不作为工程测绘或校园通行指南。

## 资料与权利

地图数据包含 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)。地表、材质和天空继承原工程，包括 [Poly Haven](https://polyhaven.com/license) 的 CC0 资源。扫描出处见「扫描出处.json」及仓库的复核记录。项目其他影像、造型及资料保留各自的权利和许可。公开版不附未获转载许可的原图、后台缓存或工作站私有证据。
""",'utf8')
 return contacts
if __name__=='__main__':sources()
