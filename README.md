# CG2026HW · 中山大学广州校区南校园

用 Blender 从街道、建筑和植物重建南校园。可以在北湖边沿岸走到北门，也可以从中轴进入教学楼，或者切换到低空，从树冠上方看校园。

**[中轴草坪 R19.10](https://github.com/QueenAmish/CG2026HW/releases/tag/campus-axis-r19.10)** · [本轮画面与下载指南](docs/campus-axis-r19.10/) · [全校场景 R18.9](https://github.com/QueenAmish/CG2026HW/releases/tag/campus-south-r18.9) · [建筑台账](空间标定/V02/全校高精度白模/全校建筑推进台账.json)

![从逸仙路树下望向中轴，R19.10 保存工程取景](docs/campus-axis-r19.10/views/P06.png)

### 中轴草坪精修版

R19.10 聚焦 14 个中轴分区，包含 108 个巡检机位和 29 条校道与入楼路线。可先下载 [15 组离线对照](https://github.com/QueenAmish/CG2026HW/releases/download/campus-axis-r19.10/SYSU-Axis-R19.10-review.zip)，或按 [5 卷合并和打开步骤](docs/campus-axis-r19.10/) 获取完整片区工程。第 31、32 批白模及中间版本归档见同一发布页。

### 全校版本

R18.9 保留全校总图和八个分区的组合。下表中的 17 卷和路线数量适用于这个版本。

## 从这里开始

| 想做什么 | 需要哪些文件 |
| --- | --- |
| 先看画面 | 打开[预览图册](docs/campus-r18.9/)。解压校园包后可离线打开 `南校园实走.html`，浏览 49 个视角和 15 组同机位对照。 |
| 在 Blender 中漫游 | 下载 [R18.9](https://github.com/QueenAmish/CG2026HW/releases/tag/campus-south-r18.9) 的 **17 个分卷**和[合并脚本](https://github.com/QueenAmish/CG2026HW/releases/download/campus-south-r18.9/join_campus_r189.py)。总图和八个分区共用模型库，解压时请保留整个目录。 |
| 只研究某栋建筑 | [前六批归档](https://github.com/QueenAmish/CG2026HW/releases/tag/campus-white-models-v06)另存。第 7 至 30 批的 96 个模型可查[单栋索引](docs/campus-r18.9/white-models.csv)，按 `archive` 列在发布页下载相应 ZIP。 |
| 查看建模过程 | 参阅[制作与验收](空间标定/V02/全校高精度白模/单栋制作与验收.md)、[模型接口](空间标定/V02/全校高精度白模/共享/模型接口.md)和[项目规则](AGENTS.md)。 |

### 下载和打开校园工程

在 [Releases](https://github.com/QueenAmish/CG2026HW/releases/tag/campus-south-r18.9) 下载 `SYSU-South-R18.9.zip.001` 到 `.017`，将 `join_campus_r189.py` 放在同一空目录里。合并和解压期间，分卷、ZIP 和解压文件会同时存在，建议预留 **15 GB**。使用 Python 3.9 或更新版本，无需安装其他包。已安装 GitHub CLI 的用户也可在空目录中执行第一行批量下载。

```sh
gh release download campus-south-r18.9 --repo QueenAmish/CG2026HW --pattern "SYSU-South-R18.9.zip.0*" --pattern "join_campus_r189.py"
python join_campus_r189.py
python -m zipfile -e SYSU-South-R18.9.zip SYSU-South-R18.9
```

合并脚本会检查每个分卷及完整 ZIP 的 SHA-256。完整包为 4,549,406,125 字节，共 865 个文件。[分卷校验表](docs/campus-r18.9/SHA256-PARTS.txt) · [总包校验值](docs/campus-r18.9/SYSU-South-R18.9.zip.sha256) · [异址重开记录](docs/campus-r18.9/SYSU-South-R18.9.verify.json)

1. 进入解压目录，双击 `南校园实走.html` 看图，或用 Blender 5.2 打开 `南校园_生活区与英东R18.9.blend`。项目在 Blender 5.2.3 LTS 下复核。
2. 需要路线控制时，Windows 可运行包内的 `去校园漫游.cmd`。手动打开总图时，在 Blender 文本编辑器运行 `校园巡览.py`，按 N 打开“校园”面板。
3. 选择 23 段室外校道或 13 条进楼、入院路线。移动时使用实体显示，停下后切换渲染预览。总图常驻部分室内，其他房间按 `分区与建筑.csv` 找到对应分区，建议一次只打开一份。巡览沿保存的线路移动，未实现任意路径的碰撞控制。

### 单栋与源码

代码仓库存放建模和复核脚本、来源记录与台账。发布页单独提供大型场景。旧版 Blender、GLB、压缩几何和验收图使用 Git LFS。需要这些历史文件时，在克隆的仓库中运行 `git lfs install` 和 `git lfs pull`。GitHub 自动生成的 Source code 压缩包不包含校园总图。

第 7 至 27 批按仓库相对路径保存单栋、脚本和主要验收图。第 28 至 30 批保留原交付包。请将各批次解压到独立目录，再按索引打开 `model.blend`，可通过 `Campus_Model` 集合对齐其他建筑。[批次校验表](docs/campus-r18.9/SHA256-WHITE.txt) · [全部发布附件清单](docs/campus-r18.9/assets.tsv)

## 全校 R18.9 的范围和局限

296 个登记部件中，121 项采用独立模型，16 项在体量上补了沿街构件，156 项保留背景体量，3 项并入运动场。部件数和实际楼栋数口径不同。实景未覆盖的室内、植物、地形和部分设施按比例推定。检查图为局部取景，远景可能经过裁剪。**春晖园一至三层及其外墙色彩、春晖园与松涛园之间的松园路仍在复查**，R18.9 保留本次归档时的状态。

坐标沿用 [V01 原点](空间标定/V01/坐标基准与校验_V01.json)与 [M2 体量基准](空间标定/V02/M2-全校园体量/)，EPSG:32649，东 X、北 Y、上 Z，单位为米。部分生成脚本依赖本地中间数据和私有参考照片，打开已保存场景无需重新生成。

地图数据包含 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)。参考影像包括 Esri World Imagery。部分扫描材质来自 [Poly Haven](https://polyhaven.com/license)，作者和来源见包内 `复核/扫描来源.json` 等记录。现场照片及其他第三方资料保留各自权利，未取得再发布许可的原图留在本地。
