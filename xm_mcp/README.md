# 用智能体管理和编排 XM 工作流

MCP 服务随仓库源码提供，Windows 便携 ZIP 用于运行编辑器。MCP 与编辑器使用同一 Windows 用户的系统文档目录，工作流保存在 `AF自动化工作流\名称\名称.af`。

## 一键安装到 Codex

**首次安装**　在 Windows x64 的 PowerShell 中运行下面一行。请先安装 64 位 Python 3.11（含 `py`）、Codex CLI、Git 和 GitHub CLI，用有仓库权限的账号登录 `gh`。

```powershell
gh repo clone XHPing0/XM-Workflow "$HOME\XM-Workflow"; if ($?) { py -3.11 "$HOME\XM-Workflow\install_mcp.py" }
```

**已有源码或修复注册**　在包含 [install_mcp.py](../install_mcp.py) 的仓库根目录运行下面一行。使用已有源码时无需 Git 或 GitHub CLI。

```powershell
py -3.11 .\install_mcp.py
```

脚本在仓库内创建独立的 `.xm-mcp-venv`，安装依赖并启动服务自检。22 个工具都通过后才会添加或更新当前用户的 Codex 配置项 `xm-workflow`。自检只在临时目录中创建测试工作流，不执行工作流。

> [!TIP]
> **也可以把这段话直接发给 AI 智能体**
>
> 请帮我安装 https://github.com/XHPing0/XM-Workflow 的本地 MCP 服务。检查 Windows x64、Python 3.11、Codex CLI 和仓库访问权限。已有完整源码就复用，否则用 gh 把 main 分支克隆到用户主目录下的 XM-Workflow。不要把源码放在便携编辑器目录内。在源码根目录执行 `py -3.11 .\install_mcp.py`，确认 22 个工具自检通过，再用 `codex mcp get xm-workflow` 核对路径。保留现有工作流，不要运行它们。

### 验证与排查

看到“22 个工具自检通过”后，新开 Codex 对话，发送「请调用 `xm_catalog` 列出 XM 的卡片类型」。应得到 13 类卡片。如果当前客户端尚未加载工具，请重启 Codex。

| 遇到的情况 | 处理方法 |
| --- | --- |
| 克隆提示无权限或仓库不存在 | 用 `gh auth status` 检查登录账号，必要时执行 `gh auth login`，确认该账号能访问仓库。 |
| 提示目标目录已存在 | 保留原目录。如果其中已有安装脚本，直接运行 `py -3.11 "$HOME\XM-Workflow\install_mcp.py"`。 |
| 便携 ZIP 或 v2.0.0 标签源码中找不到脚本 | 使用 [main 分支源码](https://github.com/XHPing0/XM-Workflow/tree/main)。也可从 GitHub 下载完整源码 ZIP，解压后在仓库根目录运行脚本。 |
| 提示找不到命令 | 用 `py -3.11 --version`、`codex --version` 检查环境。克隆还需 `git --version` 和 `gh --version`。安装缺少的程序后重新打开 PowerShell。 |
| Codex 显示已注册但服务无法启动 | 运行 `codex mcp get xm-workflow`，检查 Python 和 `xm_mcp\server.py` 的绝对路径。若原目录已清空，在新源码目录重新运行安装脚本。 |

请长期保留源码及其虚拟环境。首次安装命令将它们放在 `$HOME\XM-Workflow`，方便单独更新便携编辑器。

## 可以直接发给智能体的需求

> 用 XM 新建“分段等待”。启动后等待 1 秒，再随机等待 200 至 500 毫秒，最后等待半秒。给每张延迟卡加批注，只生成，不运行。

> 用 XM 预览一个工作流。OCR 识别“就绪”，命中后按一次 F，未命中最多重试 3 次。先问我识别范围。只检查，不保存。

> 用 XM 建一个倒计时流程。OCR 提取我指定区域里的时间文本，经参数中转转换成倒计时，再让延迟卡等待相应时间。转换失败时等 2 秒。先说明连线，再生成。

XM 会自动刷新左侧工作流列表。选择新名称就能查看、编辑、保存。生成操作不会自动切走当前画布，也不会运行键鼠、识别或系统动作。已有同名文件夹时请另取名称。

## 能力和边界

| 工具 | 用途 |
| --- | --- |
| `xm_catalog` | 可按用途、别名和字段检索 13 类卡片、8 份规则和 13 个场景 |
| `xm_card` | 查指定卡片的内部类型、参数、端口、示例和已知冲突 |
| `xm_rule` | 查连线、条件、参数、循环、容器、资源、端口或工作流格式 |
| `xm_scenario` | 按序号或名称取合成示例，返回 `graph` 和资源说明 |
| `xm_validate_workflow` | 检查并预览排版，不写入工作流库 |
| `xm_create_workflow` | 重新校验，用 XM 原生编译器和编码器生成新文件，回读一致后发布 |
| `xm_list_workflows` | 在当前用户的工作流库按名称搜索 |
| `xm_read_workflow` | 读取磁盘图、版本、节点统计、编译诊断 |
| `xm_update_workflow` | 增删卡片和连线、合并参数、修改位置和批注、重新排版 |
| `xm_workflow_history` | 查看当前版本和可用的备份 |
| `xm_restore_workflow` | 预览或按原始文件字节还原 |
| `xm_editor_status` | 查看连接、权限、画布概况与正在运行的工作流 |
| `xm_open_workflow` | 打开指定文件，遇到未保存改动时保持原画布 |
| `xm_get_canvas` | 读取未保存的图、选区、缩放比例、画布与磁盘版本 |
| `xm_canvas_preview` | 获取 QML 画布的 PNG，不采集桌面 |
| `xm_focus_canvas` | 选中、居中、缩放或适配全图 |
| `xm_edit_canvas` | 使用和文件修改相同的补丁格式，默认仅预览 |
| `xm_undo_canvas` | 撤销未保存的 MCP 画布改动，最多 10 次 |
| `xm_save_canvas` | 校验两个版本并保存当前画布，支持首次保存 |
| `xm_run_workflow` | 启动指定文件版本并可短暂等待结果 |
| `xm_run_status` | 查询状态与会话标识 |
| `xm_stop_workflow` | 停止指定会话或取消热键等待 |

自然语言由连接 MCP 的智能体理解。服务与智能体通过本地标准输入输出通信，不需要单独的模型密钥，也不开放网络端口。智能体仍按其自身的模型与数据设置处理对话和工具结果。

新建工具接受 `name` 和 `graph`。每个节点有唯一正整数 `id`、内部 `type` 和 `params`。所有节点均省略 `x`、`y` 时自动排版。卡片与容器成员标识会重新生成。支持组合、顺序、识别分支、参数线、条件线和有限循环。循环次数指额外回跳次数。画布编组 `groups` 和全局 `settings` 当前留空。新建操作不会覆盖已有工作流。

卡片字段和编译检查无法证明真实识别成功。窗口绑定、坐标、分辨率、图片、模型、音频及录制文件需用户提供并按实际环境核对。工具不会采集屏幕、复制素材或安装驱动。绝对本地路径会尽可能检查文件是否存在。相对路径、网络位置、注册名等可能只给出提醒。示例占位素材会被拦截。

## 已有工作流与恢复

> 列出名称含“等待”的流程。读取“分段等待”，把第二张卡的延迟改成 250 毫秒，先预览差异。

读取结果中的 `revision` 是原文件的 SHA-256。将其原样传入 `xm_update_workflow`，例如：

```json
{
  "name": "分段等待",
  "revision": "<刚读取的 revision>",
  "patch": {"update_nodes": [{"id": 2, "params": {"时长": 250}, "annotation": "等待 250 毫秒"}]},
  "apply": false
}
```

- 默认预览。确认写入后使用同一版本和修改内容并传入 `apply=true`。文件发生变化时需重新读取并核对。旧版编辑器请先保存并关闭目标画布，避免旧内容覆盖新文件。
- `params` 按顶层键合并，`unset_params` 删除指定键。未变动的卡片 ID、容器成员 ID、编组、额外字段及设置保留。调整成员顺序时须对齐成员数组和端口编号。
- `add_nodes` 指定新节点 ID，`remove_nodes` 会同步移除关联连线及编组引用。`remove_edges` 和 `add_edges` 用完整端点。变更集整体编译通过才可提交。未编组时可用 `relayout=true` 重新排版。
- 写回前在工作流内的 `.xm-history` 以内容摘要备份原始 .af，核对后原子替换。还原时传入当前 `revision` 和历史 `backup_revision`。还原也会备份当前版。备份仅覆盖工作流文件，不包含外部素材。
- 仅操作库内同名 .af，拒绝路径和目录链接。可读取旧版 workflow.af、workflow.json 或单一异名 .af，写回前请在编辑器中另存为同名文件。

## 实时画布和执行

便携版 v2.1.0 起提供同一 Windows 用户的 Qt 本机通道，按工作流库区分。编辑器未启动时仍能使用文件工具。先退出旧版，再启动新版。当前库由一个窗口负责连接，其他窗口请先关闭。源码编辑模式只提供编辑功能。

1. 查看 `xm_editor_status`。状态栏的 MCP 菜单可以暂停画布连接，暂停后仍能停止运行。编辑器持有库锁时，写入文件一定经由该窗口；连接失败不会绕过它写入磁盘。
2. 用 `xm_open_workflow` 打开文档或用 `xm_get_canvas` 读取当前画布。卡片定位示例为 `{"name":"分段等待","node_ids":[2],"zoom_percent":110}`。清空选区并适配全图传空数组。
3. 用 `xm_edit_canvas` 传入 `name`、`canvas_revision`、`patch`。预览后设置 `apply=true` 以改动画布。读取新版本，再选择 `xm_undo_canvas` 或将 `canvas_revision` 和磁盘 `revision` 一同传给 `xm_save_canvas`。手动修改、切换文件或磁盘版本变化后不要复用旧版本。
4. 仅在用户要求执行时，用已保存的 `name` 和 `revision` 调用 `xm_run_workflow`。可选 `wait_ms` 最长 10000，观察超时不会停止。热键模式的 ARMED 表示等待触发。停止时传 `session_id` 可避免误停下一次运行。
5. 纯延迟测试无需额外设置。外部操作可能改变桌面、发送输入或执行系统动作，需用户在 XM 状态栏开启本次授权。关闭授权不会停止已经启动的工作流。如需停止请用工具或编辑器的停止按钮。

## 其他支持 stdio 的智能体

在仓库根目录运行下方命令即可安装和自检，无需 Codex CLI，也不会写入 Codex 配置。

```powershell
py -3.11 .\install_mcp.py --no-register
```

脚本会输出含本机绝对路径的 JSON。将 `mcpServers` 下的 `xm-workflow` 配置合并到客户端，保留其他服务。客户端会通过 stdio 启动服务。

## 复验与卸载

测试会在临时目录中使用合成工作流。实时连接测试启动离屏 XM，执行纯延迟并验证停止。画布复验调用 XM 原生目录扫描、文件读取、反序列化、序列化和编译，不操作用户工作流。

```powershell
$python = (Resolve-Path .\.xm-mcp-venv\Scripts\python.exe).Path
$env:XM_PYTHON = $python
& $python -B -X utf8 XM卡片知识库\tools\run.py --verify
& $python -B -X utf8 -m unittest discover -s xm_mcp -t . -v
& $python -I -B -X utf8 xm_mcp\verify_canvas.py
```

若需要源码编辑窗口，运行 `& $python -I -B -X utf8 xm_mcp\editor.py`。追加 `--open "工作流名称"` 可直接选中一份已有工作流。取消 Codex 注册使用 `codex mcp remove xm-workflow`，工作流文件保持原样。
