# XM 工作流编辑器 v3.4.1

**[下载 Windows x64 便携版](https://github.com/XHPing0/XM-Workflow/releases/download/v3.4.1/XM-Workflow-v3.4.1.zip)** · [编辑器发布说明](https://github.com/XHPing0/XM-Workflow/releases/tag/v3.4.1) · [SHA-256 校验值](SHA256SUMS.txt) · [MCP v3.4.1](https://github.com/XHPing0/XM-Workflow/releases/download/v3.4.1/XM-Workflow-MCP-v3.4.1.zip)
**[v3.4.1 更新](docs/releases/v3.4.1.md)**　从左侧列表单击工作流，直接在右侧画布编辑，按 `Ctrl+S` 保存。视觉工作台支持右键拖动画面和滚轮小幅缩放。画面录制新增悬停说明，滚动表单时不会误改参数。

**本机运行**　编辑器和工作流不依赖 XM 账号或云端服务。主动下载模型、依赖和使用外部 AI 客户端时可能需要网络。

[架构说明](docs/architecture.md) · [模块索引](docs/module-index.md) · [开发与回归](docs/development.md)

**方形卡片与端口**　拖动空白处平移画布，单击卡片在右侧编辑属性。组合、顺序和多场景卡片可展开端口或分支，按成员名称查找并连线。收起后保留连线和原有布局。[查看连线操作](使用说明.md#在画布上选择和连线)

**视觉工作台**　在同一张原图上框选、截取模板、取色和测试图片、OCR 或颜色识别。方向键可逐像素调整。图片卡可选“原图精确匹配”，历史录制可选“无损 PNG”。[绑定窗口和框选范围](使用说明.md#让识别只看框选区域) · [大图快捷键](使用说明.md#大图快捷键)

**MCP v3.4.1**　保留 62 个工具，支持从同一帧查看局部、核对录制画质和查询视觉工作台状态。AI 把条件、循环、参数和动作留在画布。发现值得加入 XM 的原生能力时，会先说明替代方案和局限，再询问你是否加入。[白盒规则和程序启动检查](xm_mcp/README.md#白盒编排与功能确认)

**运行中心**　顶栏选择会话，左侧切换运行概览、实时调试、性能分析、异常记录、历史回放等页面。按 `Ctrl+B` 收起或展开导航。拖动时间轴只改变查看位置。暂停或停止任务请使用顶栏按钮。

[使用说明](使用说明.md) · [v3.4.1 验收](docs/v3.4.1-acceptance.md) · [MCP 查询示例](docs/mcp-v3.md) · [每日任务与异常定位](docs/monitoring.md)

![左侧工作流列表、编排画布与右侧卡片属性](docs/images/v3.4.1-workflows.png)

![视觉工作台中的原图、选区和测试面板](docs/images/v3.3-visual.png)

首次打开时可新建工作流，或从左侧“工作流”进入自己的库。画面录制默认关闭。[查看运行中心](docs/images/fusion-run.png) · [查看工具箱](使用说明.md#工具与权限)

请同时更新便携版和 MCP。在 Git 源码目录运行 `git pull --ff-only` 和 `py -3.11 .\install_mcp.py`，然后新开对话。也可解压 [MCP 源码](https://github.com/XHPing0/XM-Workflow/releases/download/v3.4.1/XM-Workflow-MCP-v3.4.1.zip) 并运行安装脚本。个人工作流不会自动改写。

编辑器支持[选择目录直接安装 YOLO 训练套件](#安装-yolo-训练套件)。优先从 GitHub 下载，失败时自动切换至 Gitee。只需要这项训练功能的 v2.3.0 用户可单独更新编辑器。

从 v2.2.0 升级时，请同时更新便携版与 MCP，再新开 Codex 对话。MCP 提供[窗口观察、识别调优、实机前后对比和示范录制](xm_mcp/观察与示范.md)，现共 62 个工具。

XM 支持在画布上编排卡片、连接分支并运行工作流。安装 MCP 后，可用自然语言新建、分析和修改 `.af`，查看真实画布、编辑卡片、保存或撤销，并按要求启动、停止、单步调试和修复工作流。

## 一键安装 MCP · Windows + Codex

> [!IMPORTANT]
> **便携 ZIP 只包含编辑器。** 想用 AI 管理工作流，请用下面任一种方式单独安装 MCP。只用编辑器可直接看[启动编辑器](#启动编辑器)。

**自己安装**　已有 MCP v3.4.1 源码可直接运行 `py -3.11 .\install_mcp.py`。首次从仓库安装时，在 PowerShell 复制运行下面一行。需要 64 位 Python 3.11（含 `py`）、Codex CLI、Git 和已登录且有仓库权限的 GitHub CLI。

```powershell
gh repo clone XHPing0/XM-Workflow "$HOME\XM-Workflow"; if ($?) { py -3.11 "$HOME\XM-Workflow\install_mcp.py" }
```

**已有源码或需要修复**　在包含 [install_mcp.py](install_mcp.py) 的仓库根目录运行 `py -3.11 .\install_mcp.py`。

**让 AI 代装**　复制这段话给能操作本机终端的智能体。

> 请按 https://github.com/XHPing0/XM-Workflow/blob/main/xm_mcp/README.md 在我的 Windows 电脑上安装 XM 工作流 MCP。检查依赖和仓库权限，把源码放在便携编辑器目录之外，运行 `py -3.11 .\install_mcp.py`，验证 62 个工具和 Codex 中的 `xm-workflow` 注册。仅在临时目录里使用模拟数据和延迟测试，保留个人工作流。

**验证安装**　看到“62 个工具自检通过”后，新开 Codex 对话并发送「用 `xm_catalog` 列出 XM 的卡片类型，再查 `xm_rule` 的白盒规则」。应返回 18 类卡片和白盒规则。[其他客户端、故障排查与卸载](xm_mcp/README.md)

## 启动编辑器

1. 使用有仓库权限的 GitHub 账号下载 [XM-Workflow-v3.4.1.zip](https://github.com/XHPing0/XM-Workflow/releases/download/v3.4.1/XM-Workflow-v3.4.1.zip)，或按照[便携版说明](portable/修复说明.md)从源码构建。
2. 在 Windows 10 或 11 64 位系统上把 ZIP 完整解压到新的可写目录，保留 `runtime`。升级时先保存并退出旧窗口，避免把新旧运行库混在一起。
3. 双击 `XM_Workflow\XM工作流编辑器.exe`。工作流列表沿用系统文档目录下的 `AF自动化工作流`，已有工作流无需迁移。

便携版包含 Python、Qt、OCR 模型与运行库。专用驱动、训练环境和导出 EXE 所需的编译套件按需另行配置。

## 安装 YOLO 训练套件

1. 打开或新建一个工作流，从 **工具箱 → YOLO 工作台** 进入，点击右上角的 **训练环境** 齿轮。
2. 在 **训练设备** 里选 CPU 通用版或 NVIDIA 加速版。点击 **选择目录并安装**，选择可写的父目录。
3. 等待自动下载、SHA-256 校验、解压和检测。出现 **训练套件就绪** 后即可训练，路径已自动保存。

![YOLO 训练套件安装窗口](portable/yolo-install.png)

基础包约 329 MiB，可选 Gitee 优先。NVIDIA 加速版还会从 PyTorch 官方下载约 2.6 GiB 的 CUDA 12.8 组件。详见[空间要求与离线安装](portable/修复说明.md#yolo-训练套件) · [GitHub 套件](https://github.com/XHPing0/yolo-training-kit/releases/tag/v1.0.0) · [Gitee 镜像](https://gitee.com/xiaoming1129/yolo-training-kit/releases/tag/v1.0.0)。

## 让 AI 创建工作流

安装 MCP 后，可以直接向智能体描述需求。

> 用 XM 新建“分段等待”。先等 1 秒，再随机等待 200 到 500 毫秒，最后等半秒。给每张延迟卡加批注，只保存，不运行。

服务会检查卡片字段和连线，调用 XM 编译器，再写入并回读新文件。生成结果出现在编辑器左侧列表，选择名称即可查看。新建操作不会覆盖同名工作流或自动执行。

也可以让 AI 列出、读取和分析已有工作流。修改前先读取版本并预览差异，明确要求保存后才会备份并写回。旧版编辑器请先保存并关闭目标画布。详见[已有工作流与恢复](xm_mcp/README.md#已有工作流与恢复)。

## 连接本机画布

更新便携版与 MCP 源码后，退出旧版编辑器，重新打开 XM 并新开智能体对话。通过 `xm_editor_status` 确认连接。请只开一个管理同一工作流库的编辑器。

> 打开“分段等待”，把第二张卡居中并返回画布预览。将时长改为 250 毫秒，先只改画布，等我确认后保存。

> 运行“分段等待”并检查完成状态。如需中止，只停止这一次运行。

每次启动默认只允许通过 MCP 运行纯等待类测试。识别、热键、键鼠或系统动作需要在 **软件设置 → MCP 权限** 里开启本次授权。授权在退出后重置。请先核对目标窗口和素材。

## 让 AI 调试工作流

> 模拟“识别重试”，给 OCR 节点 2 依次输入“等待”“等待”“就绪”。检查节点 3 是否只执行一次。不要操作真实设备。

> 对“分段等待”做实机调试。检查节点 2 是否等待 250 毫秒。如果不符合，修复后重新运行，失败时恢复原文件。

`xm_debug_workflow` 默认模拟，需明确打开自动修复才会写回。可查运行日志、停在卡片前并单步、按运行证据调整延迟和循环次数。用户也可指定失败后要尝试的修改。工具无法凭空补齐素材或证明实际画面一定能识别。详见[断点、日志与修复](xm_mcp/README.md#断点日志与修复)。

## 让 AI 观察指定窗口

在 **软件设置 → MCP 权限** 打开「允许 MCP 观察目标窗口」。智能体能看到选中窗口的标题和客户区画面。截图、裁剪和单卡测试无需开启外部操作。用完可随时释放目标或关闭观察。

> 只看我指定的窗口。截取客户区，框出「准备」按钮，测试 OCR 和模板匹配，返回标注图。先不保存、不点击。

> 用两张应该命中和两张不应命中的画面，优化「领取」流程里的第 5 张颜色卡，再用一张新截图复验。先给我看差异。

> 打开示范面板，等我演示鼠标操作。结束后转成带批注的工作流，只预览。

可选的「允许运行含外部操作的工作流」会允许实机识别和输入。请先检查动作和窗口。详细步骤见[观察与示范](xm_mcp/观察与示范.md)。

## 文档与开发

- [v3.2 验收](docs/v3.2-acceptance.md) · [v3.0 运行中心与验收记录](docs/v3-acceptance.md) · [运行监护与异常回放图解](docs/monitoring.md) · [v2.5 至 v2.14 的验证记录](docs/v2-acceptance.md)
- [使用说明](使用说明.md) · [启动修复、自检与重建](portable/修复说明.md) · [MCP 工具](xm_mcp/README.md)
- [卡片知识库](XM卡片知识库/README.md) · [20 个场景](XM卡片知识库/docs/场景手册.md) · [连线和参数](XM卡片知识库/docs/规则.md) · [AI 索引](XM卡片知识库/manifest.json)
- [编辑器源码](XM源码/mainapp/) · [便携入口](portable/xm_app.py) · [打包脚本](portable/package.py) · [验证边界](XM卡片知识库/reports/differences.json)

旧版 `build_portable.py` 和旧启动器仅供历史对照。当前打包脚本可从校验过的 v3.2.1、v3.1.0、v3.0.0、v2.3.0、v2.2.0 或 v2.0.0 便携包提取 Python、Qt 和运行资源。
