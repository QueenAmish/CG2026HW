# 批次 10 园东长板宿舍 124、125

两栋独立使用同一坐标基准、各自 R001 冻结轮廓和场地输入。两栋的取证说明、配置、可编辑模型和保存件自检分别在各自目录。第三方原图按许可留在工作站，只在证据中登记来源、时期和可能的失真。

## 本片复用范围

- `批八构件基准` 提供断面范围构网、门框窗框、床桌柜椅和标准视图。这里用四点按短边定进深、长边定东向，保留四边，不套用先前的北开院形。利用冻结三角网和保护路线生成各自的场地补片，对模型标高采用独立显示配置。
- `gallery_stairs.py` 沿用已检的两跑闭合楼梯构造，在每栋内按层距重新生成踏步、高差、扶手及平台，使用自己的可验证路由。
- `既验独卫参考/south_fittings.py` 复用上轮已验的真实盆腔、坐便、淋浴和排风部件。为两栋按准确独立开门定位，分别生成每套卫浴与阳台的家具、走道和支承。12.5 m²／人、公示设备和年代依据与模型净尺度分别记录。
- `build_gallery.py` 负责两栋不同的首层、南阳台、北立面、屋面服务构件、真实井道和门厅。这些几何与室内布局支持编辑。航片可支持总体构造特征，未核实的门位、窗数、层距和室内排布按推定记录。

可查证的楼层人数和设施引用见各栋证据。收费层位和实际停靠条件分别记录，第三层轿厢停靠是展示状态。显示高度与房间数量保存在各栋的施工清单。两栋均以实体几何和中性显示面呈现。

## 生成与复验

在批次 10 目录运行以下 PowerShell 命令。Python 端使用工程现有 Shapely，Blender 保存、显示及回读采用 5.2.3 LTS。生成入口会写入所选建筑目录，建议自由试验在副本内执行。

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$library = '分片共享/124-125宿舍'
$building = '000026_南校园建筑 026'
python -X utf8 -B "$library/prepare_plate.py" $building
& $blender --background --factory-startup --disable-autoexec --threads 3 --python-exit-code 1 --python "$building/build.py"
& $blender --background --factory-startup --disable-autoexec --threads 3 --python-exit-code 1 --python "$library/render_gallery.py" -- $building
& $blender --background --factory-startup --disable-autoexec --threads 3 --python-exit-code 1 --python '../共享/check_model.py' -- $building --output "$building/自检回读.json"
& $blender --background --factory-startup --disable-autoexec --threads 3 --python-exit-code 1 --python "$library/verify_gallery.py" -- $building --output "$building/床位阳台和电梯专项自检.json"
python -X utf8 -B "$library/reproduce_gallery.py"
```

同一入口设建筑为 `000027_南校园建筑 027` 可以独立生成 125。复建脚本在临时目录从冻结截取与代码重做，比较显示场地与模型清单的 SHA-256，并独立重开网格核对道路接入、通行、控制点、阳台与外机接触、井道和寝具等数值。保存件能力不依赖参照和相机集合。
