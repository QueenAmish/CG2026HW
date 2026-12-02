# Tripo 岭南石狮白模试验

2026 年 12 月 1 日，在用户已登录的 Tripo Studio 专业版会话运行一次私有文字生成。使用 v3.1、高精度几何、三角面和 140,000 面的生成上限，关闭贴图，消耗 30 个 Studio 积分。本次输入是原创描述词。最终模型在 Blender 5.2.3 LTS 导入、去除材质差异、按正面定向，再从保存工程渲染五幅白模检查图。 [原始提示词](石狮提示词.txt) · [Tripo Studio](https://studio.tripo3d.com/workspace/generate)

- **几何表现**。嘴部体积、卷鬃、球纹、爪趾和带浮雕的底座从多个角度都能读出，细节来自实际网格。这一类石雕适合作为 Tripo 的首选试验对象。
- **可编辑性**。GLB 导入为一个网格，有 67,534 个顶点和 135,131 个三角面。自动读取发现三条边界边围成一个小三角，最长边约 2.43 mm（按导入比例）。导入样件高约 0.98 个模型单位，真实场地尺度需另行标定。
- **适用范围**。试件的胸前挂饰、雕花长座和背后双卷尾均来自生成。作为原创石狮的设计候选可进入下一次美术评估，作为校园特定石狮仍需同一件实物的正、侧和底座资料约束。真人人像也应核对眼睑、鼻翼、下颌、神态和基座与主体的连接。试件目前独立于校园工程。

[五面检查图](石狮五面复核.png) · [原始 GLB](岭南石狮试件.glb) · [可编辑 Blender](Blender回读/Tripo雕塑试验.blend) · [网格回读](Blender回读/网格回读.json)

## 复现检查

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
& $blender --background --factory-startup --disable-autoexec --threads 3 --python-exit-code 1 --python check_sculpture.py -- '岭南石狮试件.glb' '复现回读' --yaw-deg -90
```

这次使用网页专业版积分。自动化批量请求需 Tripo 开发者平台的 API Key。`tcli_` 标识应用，`tsk_` 才是请求鉴权密钥，两项在官方平台分别显示。 [Tripo 官方常见问题](https://docs.tripo3d.ai/zh/other/support-faq.html)
