# CG2026HW · 中山大学南校园三维重建

工程包含 V01 校园空间标定、全校体量、依实景资料制作的建筑内外白模和逐栋验收记录。截至第六批，已有 **24 栋**高精度白模通过验收。模型以米为单位，可在 Blender 中按 `Campus_Model` 集合和 V01 世界坐标追加。

- [白模金科玉律与代理工作规则](AGENTS.md)
- [全校建筑推进台账](空间标定/V02/全校高精度白模/全校建筑推进台账.json)
- [第六批四栋预览](空间标定/V02/全校高精度白模/批次06/本批四栋白模预览.png) · [验收与交接](空间标定/V02/全校高精度白模/批次06/第六批白模验收与交接.md)
- [发布归档与 ZIP 下载](https://github.com/QueenAmish/CG2026HW/releases/tag/campus-white-models-v06)

各批次目录收录独立的 Blender 工程、脚本、资料索引和检验结果。台账中的 `active_model_directory` 指向已有修订的当前发布目录。全校体量使用 [M2-全校园体量目录](空间标定/V02/M2-全校园体量/) 中的工程。

## 获取模型文件

仓库使用 Git LFS 管理 Blender、GLB、压缩几何数据和单栋验收图。克隆后可用以下命令取得实际文件。

```sh
git lfs install
git lfs pull
```

阶段 ZIP、资产原始文件名和 SHA-256 清单见发布页。地理数据、历史影像各自的来源和许可见 [V01 坐标基准与校验](空间标定/V01/坐标基准与校验_V01.json) 和各栋的取证记录。地图含 © OpenStreetMap contributors。 [OpenStreetMap 许可](https://www.openstreetmap.org/copyright)
