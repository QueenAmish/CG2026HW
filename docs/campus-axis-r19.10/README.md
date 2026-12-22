# 中山大学南校园　/　中轴草坪 R19.10

[项目首页](../../README.md) · [发布页](https://github.com/QueenAmish/CG2026HW/releases/tag/campus-axis-r19.10) · [下载离线图册](https://github.com/QueenAmish/CG2026HW/releases/download/campus-axis-r19.10/SYSU-Axis-R19.10-review.zip) · [核验摘要](SYSU-Axis-R19.10.verify.json)

![逸仙路交叉口、横枝与校道](views/P06.png)

这个版本在同一坐标内精修了中轴的 14 个分区，包含 108 个巡检机位和 29 条校道与入楼路线。保留原来主要建筑、地形与道路，只查看完整校园时请使用 [R18.9 全校工程](https://github.com/QueenAmish/CG2026HW/releases/tag/campus-south-r18.9)。

## 怎样打开

- **先看效果**　下载并解压 [SYSU-Axis-R19.10-review.zip](https://github.com/QueenAmish/CG2026HW/releases/download/campus-axis-r19.10/SYSU-Axis-R19.10-review.zip)，打开「中轴对照.html」。可在 15 个角度切换实拍参照、旧版、新版及滑动对照。点击提亮按钮可以看树荫里的细节。
- **下载工程**　从 [发布页](https://github.com/QueenAmish/CG2026HW/releases/tag/campus-axis-r19.10) 取齐 `SYSU-Axis-R19.10.zip.001` 至 `.005`，把 [join_axis_r1910.py](https://github.com/QueenAmish/CG2026HW/releases/download/campus-axis-r19.10/join_axis_r1910.py) 放在同一空目录。使用 Python 3.9 以上版本，预留约 4 GB。安装 GitHub CLI 时可用第一行批量下载。

```sh
gh release download campus-axis-r19.10 --repo QueenAmish/CG2026HW --pattern "SYSU-Axis-R19.10.zip.0*" --pattern "join_axis_r1910.py"
python join_axis_r1910.py
python -m zipfile -e SYSU-Axis-R19.10.zip SYSU-Axis-R19.10
```

打开「南校园_中轴草坪R19.10.blend」。工程在 Blender 5.2.3 LTS 验证，建议用 Cycles 渲染视图。Windows 可以运行「去中轴漫游.cmd」，在三维视图按 N，选择“校园”。其他系统请在 Blender 中运行同目录的「校园与入楼巡览.py」及「全区取景.py」。项目使用预置的漫游路径，未实现任意行走的碰撞控制。

## 前后对照

| 同一机位 · R19.9 | 同一机位 · R19.10 |
|---|---|
| ![路口原版](views/P06-before.png) | ![路口与多头园灯](views/P06.png) |
| ![花带原版](views/P02-before.png) | ![林下草层与零星花头](views/P02.png) |

| 希伦高屋棕榈与北门 | 501 号楼牌与砖墙 |
|---|---|
| ![棕榈与檐口](views/P01.png) | ![501 牌面](views/P03.png) |
| **横枝附生层** | **护养院坡旁细叶** |
| ![逸仙路老树](views/P05.png) | ![护养院绿地](views/N02.png) |

场景根据实景校正了希伦高屋棕榈和檐口的交接、院前地被、逸仙路路灯和铺砖、501 号牌面与近墙植被。具体树种、密度、灯高、色彩和局部室内仍含推定。远景受片区边界限制。实拍只用于选择特征和核对方位，照片作者与授权记录见 [资料与建模依据](../../空间标定/V02/M3-R19中轴草坪精修/中轴草坪R19.10/资料与建模依据.md)。地图包含 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，扫描及天空包括 [Poly Haven](https://polyhaven.com/license) 的 CC0 资产。

## 单栋与历史归档

第 31 批为中轴六栋，第 32 批为其中五栋的修订。合并同一片区时保留第 31 批的 115 号部件，另五项用第 32 批替换。旧件和修订件不要一起追加。公开副本的本机目录前缀已经替换，副本校验值及原验收指纹的对应关系见各包 RELEASE-PATHS.json，原验收文件按封存时的哈希保留。

[第 31 批](https://github.com/QueenAmish/CG2026HW/releases/download/campus-axis-r19.10/SYSU-White-31-R19.4-public.zip) · [第 32 批](https://github.com/QueenAmish/CG2026HW/releases/download/campus-axis-r19.10/SYSU-White-32-R19.6-public.zip) · [单栋归档重开记录](SYSU-White-31-32-reopen.json)

R19.3 至 R19.9 的阶段审阅包也列在发布页。早期 R19.1 工程用 `SYSU-Axis-R19.1-public.zip.001` 至 `.004` 和 `join_axis_r191.py` 单独还原，不需要下载它来打开 R19.10。

[附件与大小](assets.tsv) · [附件指纹](SHA256SUMS.txt) · [完整 ZIP 与分卷指纹](SYSU-Axis-R19.10.archives.json) · [源码及复验流程](../../空间标定/V02/M3-R19中轴草坪精修/复现流程1910.md)
