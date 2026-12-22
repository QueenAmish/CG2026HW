from views199 import *
from atlas199 import files
import csv,collections
def basis9():
    assert sha(M8)==s198
    refs=files();plants=check9('林下落点');points=check9('地表分布')
    old=check9('散水停草');moved=check9('原草丛落位');q=check9('表层生长与墙脚')
    sp={'tuft':'弧形细叶丛','edge':'低矮侧芽','rush':'短叶匍匐茎','tiny':'草间小叶','creep':'三出复叶','frond':'浅羽叶','dry':'弯曲的枯叶','seed':'果壳','chip':'细砾','stalk':'断梗'}
    counts=plants['species'];live=sum(counts[k]for k in list(sp)[:6])
    location={'501':'501 北门两侧','279':'护养院西坡','277':'校医院西北侧','305':'希伦高屋北院','306':'黑石屋近西门','mt':'马丁堂西墙','凳前0':'怀士堂长凳','凳前1':'图书馆西侧长凳','凳前2':'黑石屋北径长凳','凳前3':'逸夫中心长凳'}
    with (R9/'布置记录.csv').open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.writer(f);w.writerow(['片区或树组','场景对象','依据','植株及碎屑落点',*sp.values()])
        for k,r in plants['sites'].items():w.writerow([location.get(k,k),r['name'],r['source'],r['count'],*[r['kinds'].get(t,0)for t in sp]])
    with (R9/'取景索引.csv').open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.writer(f);w.writerow(['机位','主题','东 X','北 Y','高程 Z','焦距 mm','标称 EV','参照项','来源'])
        for k,r in stations().items():w.writerow([k,r['name'],*np.round(r['eye'],4),r['mm'],r['ev'],r['ref'],refs.get(r['ref'],{}).get('link','')])
    pieces=''.join('| '+t+' | '+str(counts[k])+' |\n' for k,t in sp.items())
    notes={'axisN':'树冠成列但横枝交错，根向砖道外沿伸展，中央草面低而开敞。','501N':'树下有成带的低木与细叶，砖脚深浅不一。照片只覆盖入口，檐下更深处为推定。','MT-W1':'绿地紧挨西墙停车带。停车布置延续上版，林下疏密为推定。','277NW':'树荫下细叶不完全连续，外墙下部有溅水和深色不规则区。','279SW':'细叶沿坡成片，树干下方可见裸土、草芽和小块黄色落叶。','305NW':'北墙下有一条浅色散水，低矮植物、幼树与深色墙脚同时存在。','306W':'用历史照片核对灯间通路与绿边。树形、叶量和路缘沿用较新模型。'}
    sources=''
    for k,t in notes.items():
        r=refs[k];sources+=f"- [{r['where']}]({r['link']}) · {r['date']} · {r['author']} · [{r['license']}]({r['rights']})。{t}\n"
    evidence=dict(scene=sha(M9),base=s198,version='R19.9',area='R19.8 · 同一边界和相机',materials='R19.8 + R183 active soil group',refs=[dict(code=k,observation=t,**refs[k])for k,t in notes.items()],contact='inferred',species='inferred',apron='photo_estimated',wear='inferred',stages={'N01':'第一轮土层','N02':'第一轮高直叶群','N04':'旧草相交','N06':'低草调整中','L08':'早期足迹'})
    dump(R9/'evidence.json',evidence)
    (R9/'资料与制作.md').write_text(f"""# R19.9　中轴草坪的林下与墙脚

[对照页](林下对照.html)　[生境分布](生境分布.svg)　[落点清单](布置记录.csv)　[机位](取景索引.csv)

## 同址资料

{sources}
以上照片来自项目归档的 Wikimedia Commons 文件，按原有许可及作者署名使用。未将照片投影到模型。各年代、镜头方向和天气不同，影像只说明可见范围。凳前的磨损按脚点推定，缺乏对应地点照片。时间、署名、原链接和文件指纹在 [evidence.json](evidence.json)。底图沿用 V01 米制坐标和 EGM2008 项目显示高程，路网含 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)。

## 为什么旧版仍然显平

原版有两套草叶发生器和多层土草扫描。检查材质图时发现，部分加在旧分支上的细化没有进入最终的「土草表面」。本次直接在参与输出的 R183 节点组内，将基础色、法线、高度混合与粗糙度接入相同的场景数据，沿用原有泥土、腐叶和疏草扫描。原树位及草坪边界保持不变。

## 施工范围和推定

从保存网格读取地面、石板、主干和种植点。{points['trees']:,} 个树位参考点中，{points['tracked']} 个来自有主干网格的重点树，其余来自树群实例及棕榈等已有布置。模型位置仅供计算遮阴与磨损，树种、树龄、用地边界和每处落点未逐一实测。图中标出集中处理的庭院，零散根下物件另列。

- 坐标分布图为 4096 × 4096，间距约 11.7 cm。红通道记录树根和踩踏磨损，绿通道描述低草生境，蓝通道提供疏密与腐屑变化。更小的变化由米制纹理及沿真实三角面放置的实体几何承担。两套草叶系统共 10 路，保留既有门阶、道路和相机距离条件。
- 按护养院和门诊部实拍控制细叶的高度、下垂和层间空隙。希伦高屋及 501 增加碎叶和匍匐芽。草种按叶形推定，不作植物鉴定。叶片有弧度、折脊、叶尖和颜色变化，均为可编辑的网格实例。
- 本次有 {live:,} 个新植株或小叶丛落点，另有 {plants['total']-live:,} 个枯叶、断梗、果壳与碎砾落点。新增物件共 {plants['total']:,} 个落点，原型 60 个。一个落点可含多片叶及多个侧芽。局部薄片几何采用双面着色。
- 希伦高屋北面按高台墙脚设置两段浅色石带，分 64 块，外露宽度约 0.47 m。散水向种植侧缓降，未伸入中部门廊。宽度、坡度和分段按照片与模型推定。将 {len(moved)} 丛原有合并网格整体移回土面，另从展示版的地被点集中移除 {len(old['removed'])} 个过近的旧点。门廊、棕榈、引导绳和台阶位置不变。
- 501、门诊部、护养院、三处旧居、马丁堂和怀士堂的指定墙脚材质增加沿高度渐弱的溅水、积尘、局部粗糙度和细微起伏。没有将整个立面统一染黑。原有材质名称见 [材质目录](材质目录.csv)，本轮新增的着色连接在 [实际输出](核验/表层生长与墙脚.json)。

| 类别 | 落点数 |
|---|---:|
{pieces}
## 对照口径

原版与新版从各自保存文件取景，渲染前按视野简化部分远景与室内。页面保留 8 个新增检查角度和 9 个原角度。5 张试作仅用于说明调整过程，分辨率与采样数可能低于定稿。页面提亮只作用于屏幕显示的模型图。实拍未改色。最后的路线与接触检查按工程内部几何一致性记录，不能替代现场测量。
""",'utf8')
    return live
if __name__=='__main__':print(basis9())
