# XM v3.4.1 开发与回归

[架构](architecture.md) · [模块索引](module-index.md) · [便携包构建](../portable/修复说明.md) · [验收记录](v3.4.1-acceptance.md)

以下命令在 Windows x64 的 PowerShell 中运行，当前目录为仓库根目录。先准备 Python 3.11 开发环境和一份已解压的便携包。开发环境运行知识库及 MCP 测试，便携包中的 Python 提供 Qt、视觉依赖和实际交付的应用代码。

## 1. 确认使用的解释器

已有项目虚拟环境时直接复用。新环境可用 `py -3.11 -m venv .xm-mcp-venv` 创建，随后执行 `.\.xm-mcp-venv\Scripts\python.exe -m pip install -r xm_mcp/requirements.txt` 安装依赖。安装依赖可能需要联网。

```powershell
$python = (Resolve-Path '.\.xm-mcp-venv\Scripts\python.exe').Path
$env:XM_PYTHON = $python
& $python -B -X utf8 portable/quality.py
```

质量检查会比较启动器、应用和 MCP 的版本号，检查卡片字段、工具、退役模块、直接吞掉异常的数量及知识库指纹。若提示来源发生变化，先核对改动，再按第 3 节重建。保留测试断言，运行测试时不要使用 Python 的 `-O`。

## 2. 做一次针对改动的验证

建议在单独的 PowerShell 会话里测试源码。下例使用已有便携包提供依赖，将 `$runtime` 改成本机实际路径。这里的工作区和输入测试会显式加载当前检出的源码。

```powershell
$runtime = (Resolve-Path 'dist/v3.4.1/XM_Workflow/runtime/python.exe').Path
$env:XM_UI_TEST_INSTALLED = '0'
$env:XM_TEST_SOURCE = '1'
$env:QML_DISABLE_DISK_CACHE = '1'
& $runtime -B -X utf8 portable/test_workspaces.py - - pixels vision ports
& $runtime -B -X utf8 portable/test_input_safety.py
```

`test_workspaces.py` 的前两个 `-` 表示使用合成素材、不导出截图。后面是要检查的页面或交互组。请逐条确认退出码，前一个命令失败时不要把最后一条命令的成功当作全部通过。

| 改动 | 建议先运行 |
| --- | --- |
| 画布、卡片和撤销 | `portable/test_fusion.py`，工作区组 `inline auxiliary ports` |
| 工作流列表与快捷保存 | `portable/test_fusion.py`，工作区组 `library properties` |
| 录制设置、筛选和导出 | `portable/test_recording_panel.py`，工作区组 `history demo` |
| 绑定、框选、识别 | 工作区组 `capture binding_disk pixels vision`，再运行 `portable/test_vision_safety.py` 和 `portable/test_parity_safety.py` |
| 输入、停止和异常恢复 | `portable/test_input_safety.py`、`portable/test_diagnostic_safety.py` |
| 运行中心和历史 | 工作区组 `collapse navigation debug incidents history` |
| MCP 工具与字段 | `& $python -B -X utf8 -m unittest -q xm_mcp.test_stdio xm_mcp.test_knowledge` |

修改输入行为时使用测试替身，分别验证按下失败、释放失败、目标变化和取消。修改识别逻辑时，固定同一张原图、阈值与范围，比较试测和运行结果，并覆盖正常未命中、完全失败及备用方式恢复。

## 3. 更新卡片知识库

仅复核现有资料时执行下列命令。

```powershell
& $python -B -X utf8 'XM卡片知识库/tools/run.py' --verify
```

修改了字段、端口、诊断或收录的来源文件后，先检查 [XM卡片知识库/tools](../XM卡片知识库/tools/) 下的 `extract.py`、`catalog.py`、`rules.py` 和 `scenarios.py`。定位器报告零个或多个匹配项时，核对实际定义和调用，再调整类名、方法或语句锚点。

```powershell
& $python -B -X utf8 'XM卡片知识库/tools/run.py' --rebuild
if ($LASTEXITCODE -ne 0) { throw '知识库重建失败' }
& $python -B -X utf8 'XM卡片知识库/tools/run.py' --verify
git diff --stat -- 'XM卡片知识库'
```

`--rebuild` 会写入报告、卡片、规则、示例和文档。`--verify` 额外复验场景、编译片段及画布往返。审查差异时，分开核对来源位置变化与实际语义变化。不要只改覆盖率报告里的哈希。

## 4. 验证候选发布包

同步 `portable/Entry.cs`、`XM源码/mainapp/version.py` 和 `xm_mcp/toolset.py`。用 [package.py](../portable/package.py) 支持的运行库输入构建到一个尚不存在的目录。以下示例复用已校验的 v3.2.1 运行库，有现成的 v3.4.1 候选包时跳过构建命令。

```powershell
& $python -B -X utf8 portable/package.py dist/v3.2.1/XM-Workflow-v3.2.1.zip dist/v3.4.1
```

打包脚本分别在构建目录和临时中文解压路径运行启动自检。随后把新包的解释器传给回归入口。

```powershell
& $python -B -X utf8 portable/regression.py dist/v3.4.1/XM_Workflow/runtime/python.exe --live
if ($LASTEXITCODE -ne 0) { throw '编辑器或 MCP 回归失败' }
```

回归脚本自动配置子进程。桌面回归覆盖工作区、像素、运行中心、播放器和安装测试，并发现 `portable/test_*_safety.py`。知识库和部分表单测试检查源码，MCP 通过独立窗口与包内运行时联调。`--live` 额外使用屏幕外自建的 Windows 窗口进行 PrintWindow 原图对照。成功时显示 `XM regression complete`。

## 5. 发布前核对

从准备发布的提交生成带版本目录前缀的 MCP ZIP。以下检查比较当前检出文件与两个压缩包，运行时应保持检出内容与发布提交一致。

```powershell
& $python -B -X utf8 portable/quality.py --desktop dist/v3.4.1/XM-Workflow-v3.4.1.zip --mcp dist/v3.4.1/XM-Workflow-MCP-v3.4.1.zip
Get-ChildItem -Path 'dist/v3.4.1/*.zip' -File | Get-FileHash -Algorithm SHA256
git -c core.whitespace=cr-at-eol diff --check
```

核对发布清单中两个 ZIP 的名称和 SHA-256，检查标签与目标提交。涉及工具参数或版本协商时，再运行 [verify_compat.py](../xm_mcp/verify_compat.py)。脚本使用 Git 历史及各版本运行时环境变量，未指定的旧版运行时不会参加窗口联调。验收记录应列明实际测试的版本和范围。
