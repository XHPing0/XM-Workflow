# 用智能体管理和编排 XM 工作流

MCP 服务随仓库源码提供，Windows 便携 ZIP 用于运行编辑器。MCP 与编辑器使用同一 Windows 用户的系统文档目录，工作流保存在 `AF自动化工作流\名称\名称.af`。

## 一键安装到 Codex

**升级到 MCP v3.4.1**　保存并退出旧编辑器，完整解压 [v3.4.1 便携版](https://github.com/XHPing0/XM-Workflow/releases/tag/v3.4.1)。在 Git 源码目录执行 `git pull --ff-only`，或解压 [MCP v3.4.1 源码](https://github.com/XHPing0/XM-Workflow/releases/download/v3.4.1/XM-Workflow-MCP-v3.4.1.zip)。运行 `py -3.11 .\install_mcp.py` 并新开对话。不会自动迁移个人工作流。

**首次安装**　在 Windows x64 的 PowerShell 中运行下面一行。请先安装 64 位 Python 3.11（含 `py`）、Codex CLI、Git 和 GitHub CLI，用有仓库权限的账号登录 `gh`。

```powershell
gh repo clone XHPing0/XM-Workflow "$HOME\XM-Workflow"; if ($?) { py -3.11 "$HOME\XM-Workflow\install_mcp.py" }
```

**已有源码或修复注册**　在包含 [install_mcp.py](../install_mcp.py) 的仓库根目录运行下面一行。使用已有源码时无需 Git 或 GitHub CLI。

```powershell
py -3.11 .\install_mcp.py
```

脚本在仓库内创建独立的 `.xm-mcp-venv`，安装依赖并启动服务自检。62 个工具都通过后才会添加或更新当前用户的 Codex 配置项 `xm-workflow`。自检在临时目录启动离屏画布、模拟各类卡片并实际执行纯延迟。不会操作个人工作流、发送键鼠输入或执行工作流指定的程序。

> [!TIP]
> **也可以把这段话直接发给 AI 智能体**
>
> 请帮我安装 https://github.com/XHPing0/XM-Workflow 的本地 MCP 服务。检查 Windows x64、Python 3.11、Codex CLI 和仓库访问权限。已有完整源码就复用，否则用 gh 把 main 分支克隆到用户主目录下的 XM-Workflow。不要把源码放在便携编辑器目录内。在源码根目录执行 `py -3.11 .\install_mcp.py`，确认 62 个工具自检通过，再用 `codex mcp get xm-workflow` 核对路径。仅使用临时测试工作流，保留个人工作流。

### 验证与排查

看到“62 个工具自检通过”后，新开 Codex 对话，发送「请调用 `xm_catalog` 列出 XM 的卡片类型，查询 `xm_rule` 的白盒规则」。应得到 18 类卡片和白盒规则。如果当前客户端尚未加载工具，请重启 Codex。

| 遇到的情况 | 处理方法 |
| --- | --- |
| 克隆提示无权限或仓库不存在 | 用 `gh auth status` 检查登录账号，必要时执行 `gh auth login`，确认该账号能访问仓库。 |
| 提示目标目录已存在 | 保留原目录。如果其中已有安装脚本，直接运行 `py -3.11 "$HOME\XM-Workflow\install_mcp.py"`。 |
| 便携 ZIP 或 v2.0.0 标签源码中找不到脚本 | 使用 [main 分支源码](https://github.com/XHPing0/XM-Workflow/tree/main)。也可从 GitHub 下载完整源码 ZIP，解压后在仓库根目录运行脚本。 |
| 提示找不到命令 | 用 `py -3.11 --version`、`codex --version` 检查环境。克隆还需 `git --version` 和 `gh --version`。安装缺少的程序后重新打开 PowerShell。 |
| Codex 显示已注册但服务无法启动 | 运行 `codex mcp get xm-workflow`，检查 Python 和 `xm_mcp\server.py` 的绝对路径。若原目录已清空，在新源码目录重新运行安装脚本。 |

请长期保留源码及其虚拟环境。首次安装命令将它们放在 `$HOME\XM-Workflow`，方便单独更新便携编辑器。

## 工作流工具使用示例

[v3.3 视觉工作台与运行中心查询](../docs/mcp-v3.md) · [v2 系列新增 18 个工具、参数定义与示例](../docs/mcp-v2.md) · [监护与异常回放图解](../docs/monitoring.md) · [v3.4.1 验收](../docs/v3.4.1-acceptance.md) · [工具列表](#能力和边界)

### 当前工作流的捕获区域

v3.2 新增可选的 `settings.capture_default`。在用户已选定并授权观察的窗口上，读取 `xm_bind_window` 返回的同名对象。只在用户要求设置默认窗口时才写入。单次测试不会自动更改工作流。图片、OCR、颜色卡可使用 `{"窗口来源":"工作流","范围来源":"跟随捕获"}`，手动框选请使用客户区坐标。旧键鼠卡原有目标保留。[绑定、测试、调参和观察范围](观察与示范.md#从窗口到卡片)

### 视觉工作台

`xm_editor_status` 中的 `workspace.module` 为 `recognition` 或 `pixels` 时，查看 `workspace.visual` 了解当前工具、测试面板是否展开、是否已有样本和是否只读。工作台打开期间先检查 `pending_edits`，避免覆盖尚未应用的本机选区。查询界面状态不会取得样本，也不会授予观察权限。

> 在我授权的窗口取一张图。用同一帧放大“领取”附近的区域，核对颜色，并用已有模板做一次原图精确匹配。只返回结果和预览，不保存、不点击。

### 运行中心

v3.3.0 的 `xm_editor_status` 返回可选的 `workspace`。先核对 `page` 和当前模块 `module`。当 `pending_edits` 为真时，右侧属性或子页面还有待处理的修改，请先确认本机编辑意图。另行检查画布保存状态。运行中心的 `navigation_module` 和 `navigation_collapsed` 表示当前导航和折叠状态。运行概览中的 `position_ms` 和 `following_live` 用于回看，暂停回看时流程仍可继续。工作区不提供画面、录音或草稿内容。旧版本可缺少这个字段。[字段和兼容性](../docs/mcp-v3.md)

通过 `xm_run_overview` 从同一次运行读取状态、进度、断点、性能、触发器、异常与录制摘要。建议先空参查看 `sessions`，确定编号后在后续查询中明确传 `session_id`。历史摘要只供查阅。待人工接管时先核对异常，禁止擅自补发操作。

### 运行监护与触发器

**运行监护**　`xm_scenario("20")` 包含默认关闭的示例。只在模拟副本启用 `graph.settings.watchdog.enabled`，将 graph 和 watchdog_events 传给 `xm_simulate_workflow`。示例注入主页、背包往返三轮，告警一次，业务计数不增加。也可在 `xm_debug_workflow` 模拟模式传入带 before_node、visit、t_ms 的离线事件。实机模式拒绝这些事件。

通过 `xm_update_workflow` 或 `xm_edit_canvas` 预览 `patch.settings.watchdog`。该字段整项替换，提交时保留需要的规则、阈值和恢复策略。核对 changes.watchdog、依赖与权限后才提交。按工作流、场景和节点路径限定范围，恢复流程在 recovery.handler.workflow_id 指定。窗口监护或恢复需要本次授权的 target_id。规则在新会话生效。

`xm_watchdog_status(session_id)` 提供计数、进度来源、剩余预算和当前异常。用 `xm_list_incidents` 按 recording_id、session_id、rule_id、status、created_from 或 created_to 筛选。向 `xm_diagnose_workflow` 传 name 和 incident_id 查看事实、推断与证据缺口。用 event_seq 对照历史事件，区分回放近邻帧和精确识别证据。读取图像仍需用户选择记录并授权，不自动录制或代替用户确认。

**全局触发器**　`xm_scenario("19")` 返回关闭的示例规则与演练用 trigger_events。在模拟副本将 triggers[0].enabled 改为 true，向 `xm_simulate_workflow` 传 graph 和 trigger_events。使用 before_node、visit、t_ms、frame_id、scenes 注入同帧条件，verify 给出新帧编号、时间、触发场景消失和目的场景成立的结果。模拟器不会连到目标窗口。

用 `xm_update_workflow` 或 `xm_edit_canvas` 的 patch.settings.triggers 整表预览。检查 changes.triggers、其他调用图和版本后按需提交。修改用于下次运行。`xm_list_triggers` 可传 name、session_id、enabled_only、cursor、limit。运行前核对处理器用途、输入和权限，传本次 target_id 及 enabled_triggers 中的全部启用编号。使用 `xm_run_status` 查看 pause_reason、last_unverified、input_owner 和 checkpoint_id，时间线以 trigger 轨展示处理和落选原因。

### 调用和场景

**调用与调试**　先用 `xm_list_subworkflows` 检查可调用性、ID、版本、接口和依赖。`xm_scenario("16")` 包含独立示例，17、18 分别展示返回和进度。工作流设置补丁可显式更新 contract、timeout_ms 或 modules。`xm_run_workflow` 支持 inputs。`xm_simulate_workflow` 可传 `call_stubs={"2":[{"status":"completed","result":"完成","outputs":{"count":3}}]}`，报告标注 stubbed。`xm_run_status`、日志和时间线保留调用路径，单步操作使用当前 session_id 与 invocation_id。

**场景库**　`xm_scenario("15")` 展示网络弹窗与奖励同帧时的分支。用 `xm_list_scenes` 传 name、query、cursor、limit 检查来源、版本、资源和引用。用 `xm_test_scene` 传已授权的 target_id、frame_id、name、scene_id、revision 或直接传 definition 草稿。传 candidates 可测试冲突。长任务用 action=start，随后持 job_id 和 target_id 查询 status 或 cancel。单帧待确认会返回 needs_more_frames。过期帧返回 FRAME_UNAVAILABLE，不自动截图。

用 `xm_update_workflow` 或 `xm_edit_canvas` 的 scene_changes 按 scene_id、expected_revision、value 修改。新增从 0 到 1，替换时版本加一，显式 null 删除。先检查 changes.affected。工作流版本和场景版本均须匹配。跨图候选使用 source_id。不填 revision 时在运行开始时读取保存版本并冻结。模拟按节点给出一轮帧，例如 `{"2":[{"frame_id":1,"t_ms":0,"scenes":{"b_net":true,"b_reward":true}}]}`。

### 等待、讲解和回放

**稳定和讲解**　`xm_card("稳定")` 查看区域、遮罩、完成条件和阈值。鼠标、键盘的 `post_wait` 默认关闭。模拟可传 `{"frame_id":2,"t_ms":100,"change_ratio":0.3,"valid":true,"target_visible":true}`，按虚拟时间判定。对已授权的历史用 `xm_get_transcript` 读字幕，用 `xm_get_action_context` 传 recording_id 和 event_seq 查看前后各 2 秒，用 `xm_extract_key_frames` 分页定位关键事件。结合字幕时请确认操作意图，不能将未出现的场景当作已验证结果。MCP 不可开启麦克风、读取原始音频或导出音轨。

**历史回放**　`xm_get_timeline` 例如 `{"recording_id":"<编号>","start_ms":0,"end_ms":3000,"tracks":["recognition"],"limit":50}`，用 next_cursor 翻页。默认摘要，详细操作需本机授权。用 `xm_get_recording_frame` 的 event_seq、stream_id 与 frame_id 组合、或 t_ms 三选一。source=evidence 只查真实证据，source=playback 的邻帧请核对 exact 和 delta_ms。FRAME_UNAVAILABLE 不得改用实机截图。 需要核对像素时，另查 `lossless`、`redacted` 和 `preview_scaled`。[如何区分帧定位和图像质量](../docs/mcp-v3.md#核对录制画质)

`xm_export_clip` 传记录编号、start_ms 和 end_ms，需要单独导出授权。返回 job_id，传同一编号和 action=status 或 cancel。生成受保护的本地离线片段，返回 export_id 与 SHA-256。不会上传或向游戏发送输入。示范同步需本机勾选保存时间线，画面读取仍需授权。

**录制**　选择运行会话和绑定窗口后，用户在编辑器 MCP 菜单单独允许录制。调用 `xm_recording_start` 如 `{"session_id":"<运行会话>","target_id":"<当前绑定>","mode":"incident","fps":10,"ring_seconds":30,"pre_seconds":20,"post_seconds":5,"redactions":[[0,0,80,40]]}`。返回 recording_id、status 和 effective_settings。只有同一请求幂等，授权只对当前绑定有效。断开后最多等待 15 秒停止采集。 默认 JPEG。可选 `"lossless":true` 保存原尺寸 PNG，此时 `quality` 不生效。区域、遮挡和磁盘配额仍生效。

`xm_recording_stop` 传 session_id、recording_id。默认按模式封存，save_tail=false 会放弃未标记部分。用 `xm_editor_status` 查看进度，`xm_list_recordings` 按会话、状态或 has_incident 筛选脱敏摘要，cursor 从 0 开始，limit 默认 50 最大 200。客户端不能开启授权和清理。PERMISSION_DENIED 请由用户检查授权，SESSION_MISMATCH 请核对当前会话，RESOURCE_LIMIT 请在本机管理配额。

### 采集、性能和侦测

**同轮判断**　`xm_card("组合")` 可查 operator、min_hits、negate、confirm_frames、hold_ms、sequence_window_ms、interval_ms、timeout_ms。模拟例如 `{"2#1":[{"matched":true,"frame_id":7,"t_ms":0},{"matched":true,"frame_id":8,"t_ms":100}]}`，逐轮提供同帧成员，查看 report.combinations。无效采样传 valid=false，缩放后提供新 stream_id。

**同帧复测**　`xm_capture_window` 省略 `frame_id` 取新帧。传入已授权的 `frame_id` 和 `rect` 可在原图中查看局部，编号不变。`frame_rect` 是缓存范围，`rect` 是本次查看范围，均用客户区物理像素。`frame_number` 为流内递增序号。查看 `stream_id`、`generation`、原始尺寸、DPI、`age_ms` 与 `cache_hit`。目标变化或过期帧会报错，重新绑定取样。

**模板与取色**　`xm_crop_template` 从缓存原图裁剪 PNG，`xm_sample_colors` 按原始坐标取色。图片卡使用 `{"识别引擎":"模板匹配","原图精确匹配":true}` 时，`xm_test_card` 按原尺寸比较彩色像素。请检查返回的 `match_mode` 是否为 `native_color`。

**性能查询**　`xm_performance_status(session_id, window_ms)` 查询最近 10 秒、60 秒或本次（0）统计。用 `xm_performance_report` 指定节点、时间窗、排序和分页，`truncated` 表示窗口内有样本被淘汰。用 `xm_run_logs` 查看对应执行编号和帧引用。

**单卡基准**　已授权观察、绑定窗口并取帧后，调用 `xm_node_benchmark`。例如 `{"name":"颜色测试","revision":"<实际版本>","node_id":2,"target_id":"<当前绑定>","sample_refs":["<实际帧号>"],"warmup":5,"iterations":50,"overrides":{"R容差":5}}`。只接受颜色、模板或 OCR，循环使用已授权画面，不触发点击、不写图。可按帧顺序给出布尔标签 expected，无标签时准确率为空。过期帧需要重新获取。

**侦测中心点**　`xm_simulate_workflow` 的方向侦测可使用 `{"2":[{"point":[100,80],"frame_id":1},{"point":[112,80],"frame_id":2}]}`。此例需设向右、确认 1 次、输出中心坐标，查看 `report.evidence`。目标丢失传 `{"visible":false}`。组合仍用 `2#1` 等成员编号。重排成员时提交对齐的 ID、设置、显示名与批注，已有编号端口随成员移动。

## 可以直接发给智能体的需求

> 用 XM 新建“分段等待”。启动后等待 1 秒，再随机等待 200 至 500 毫秒，最后等待半秒。给每张延迟卡加批注，只生成，不运行。

> 用 XM 预览一个工作流。OCR 识别“就绪”，命中后按一次 F，未命中最多重试 3 次。先问我识别范围。只检查，不保存。

> 用 XM 建一个倒计时流程。OCR 提取我指定区域里的时间文本，经参数中转转换成倒计时，再让延迟卡等待相应时间。转换失败时等 2 秒。先说明连线，再生成。

XM 会自动刷新左侧工作流列表。选择新名称就能查看、编辑、保存。生成操作不会自动切走当前画布，也不会运行键鼠、识别或系统动作。已有同名文件夹时请另取名称。

## 白盒编排与功能确认

**判断能否白盒交付，先看用户能否在画布上调整流程。** 智能体应优先使用原生卡片，明确标出条件、参数、分支、等待、重试和停止位置。可以为便于调整而拆分步骤、添加批注。会改变用户要求或影响操作范围的取舍需先确认。用 `xm_rule("白盒")` 查看完整规则。

| 情况 | 处理方式 |
| --- | --- |
| L1 原生编排 | 用户可在画布改条件、改动作、调试和验证。优先采用 |
| L2 单一外部能力 | 先解释原生替代方案、局限、外部依赖和职责范围。用户单独同意后才可使用，业务逻辑仍在画布上 |
| L3 外部程序代办流程 | 禁止生成或调用 EXE、脚本等包办流程，也不得用键鼠输入、录制或顺序卡隐藏它 |

### 发现值得加入的功能时

智能体先查目录、卡片、规则和组合方式。缺少坐标、窗口权限、素材或关键词未命中时先核实信息。若确认存在可复用的原生能力缺口，使用 `xm_ask_capability` 一次询问一项功能。以判断浏览器网址为例，用户会看到类似下面的问题。

> 现有 OCR 可以读地址栏，但浏览器可能省略部分网址，窗口布局也会影响识别。是否为 XM 加入“读取当前网页完整网址”功能，让你能直接在画布上比较网址？

支持 MCP 表单的客户端收到无默认答案的确认请求。其他客户端返回 `decision="ask_user"` 和 `question`，由智能体在对话中询问并等待答复。明确同意为 `approved`，拒绝为 `declined`，取消为 `cancelled`。未经明确同意，不开发、不登记、不反复追问，可继续已授权且不依赖新增功能的部分。确认仅针对所问的功能，不授权外部程序、发 Issue、发布或实机运行。工具不持久化提案或答复，也不会自行改代码。

### 启动程序的边界

用户明确要求“打开指定应用”时，启动应用本身可以是画布动作。若用户要求“监控网址、判断后关闭窗口”，整套逻辑写在外部程序里就不符合白盒要求。系统卡启动程序后不会把程序输出传回工作流。

1. 新图用 `xm_validate_workflow`，修改用 `apply=false` 预览。查看 `whitebox`，读取已有文件时查看 `analysis.whitebox`。无程序启动项为 `native`，有则为 `review_required`，列出每个节点或顺序成员及实际路径。编译和模拟通过不代表可以写入。
2. 仅在用户已确认用途时，把 `program_uses` 作为工具顶层参数逐项传入。每项的 `node` 为字符串节点编号或成员位置（如 `"2#1"`），`path` 与预览完全一致，`role` 为用户点名启动的现有应用 `requested_app` 或用户单独同意的单一辅助能力 `atomic_helper`，`purpose` 简述用途，`user_confirmed` 须为 `true`。不能从批注、工作流内容或示范推定同意。声明仅用于这次调用，不写进工作流。
3. 新建、写回、还原、画布修改及保存、识别调优和调试修复在写入前检查结果图。缺项、重复、路径不符或未确认均拒绝写入。只启动程序、加等待或把程序放进顺序卡都不能当作单一辅助能力。删除启动项后，纯原生图可直接按原有流程写入。

服务检查图结构和调用方提交的用途声明，无法由文件名验证外部程序的行为或核实对话内容。智能体仍需遵守用户授权。检查覆盖 MCP 编排与写入，已有文件的手动编辑和执行权限沿用编辑器设置。

## 能力和边界

| 工具 | 用途 |
| --- | --- |
| `xm_catalog` | 可按用途、别名和字段检索 18 类卡片、8 份知识库规则、1 份白盒规则和 20 个场景 |
| `xm_ask_capability` | 说明当前缺口、原生替代和局限，先问用户是否为 XM 加入一项原生功能 |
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
| `xm_run_logs` | 按工作流、会话、事件类型、节点或游标查询内存日志 |
| `xm_performance_status` | 查看采样时间、帧率、复用次数与进程占用 |
| `xm_performance_report` | 按卡片或组合成员查看计时分布、命中率和错误 |
| `xm_node_benchmark` | 在已授权的目标样本上测量指定节点的识别耗时 |
| `xm_list_scenes` | 查询已保存的场景、所属工作流和可引用的标识 |
| `xm_test_scene` | 在同一张已授权的目标帧上验证场景或草稿 |
| `xm_list_triggers` | 查询保存的全局触发器或指定运行会话的授权、次数和冷却状态 |
| `xm_run_overview` | 只读查看运行中心，按会话核对卡片、断点、进度、性能、触发器与异常 |
| `xm_watchdog_status` | 按根会话查询监护策略、有效时长、当前进度、超时预算和事故 ID |
| `xm_list_incidents` | 按会话、录制、规则、日期或状态查询本地事故、证据及恢复结果 |
| `xm_list_subworkflows` | 读取可调用的已保存工作流、输入输出、依赖、版本与不可用原因 |
| `xm_debug_control` | 暂停、单步进入、跨过、跳出、继续或替换当前会话的断点 |
| `xm_simulate_workflow` | 对新图运行原生调度和模拟识别，不落盘 |
| `xm_diagnose_workflow` | 分析已有图与指定运行记录，对照预期定位偏差 |
| `xm_repair_workflow` | 预览或提交确定性修复，不启动工作流 |
| `xm_debug_workflow` | 模拟或实机验证，按要求修复、复跑和核对结果 |
| `xm_list_windows` | 按标题、进程名枚举可见窗口和 DPI |
| `xm_bind_window` | 从最新查询选择目标，获取卡片绑定参数 |
| `xm_release_window` | 释放窗口和临时数据 |
| `xm_capture_window` | 获取指定客户区或区域的 PNG、画面编号和坐标比例 |
| `xm_sample_colors` | 在同一帧取一个或多个点，输出颜色卡参数 |
| `xm_crop_template` | 预览或保存裁剪的 PNG 模板 |
| `xm_list_templates` | 搜索已保存的 MCP 模板 |
| `xm_test_card` | 在指定帧上测试 OCR、模板图片或颜色，返回标注图 |
| `xm_compare_frames` | 比较两帧，输出变化比例、范围和差异图 |
| `xm_tune_card` | 通过正负样本评估相似度、颜色容差或 OCR 范围 |
| `xm_optimize_node` | 对已有识别卡调参、独立复验、预览差异或按版本备份写回 |
| `xm_run_observed` | 真实执行一次并返回前后画面、差异图和会话报告 |
| `xm_recording_start` | 经单独授权后在本次会话录制已绑定的窗口客户区 |
| `xm_recording_stop` | 停止指定会话的录制，异步封存，工作流继续运行 |
| `xm_list_recordings` | 按会话、状态和异常筛选本地记录摘要，查询条数和占用 |
| `xm_get_timeline` | 按时间、轨道、节点路径和执行编号查询已封存的事件 |
| `xm_get_recording_frame` | 授权后按事件、帧号或时间读取回放画面或识别证据 |
| `xm_export_clip` | 取得单条导出授权后，在本地生成限定区间的只读片段 |
| `xm_get_transcript` | 授权后读取已保存的讲解字幕与时间范围 |
| `xm_get_action_context` | 授权后查看一次动作前后的画面引用、识别和交叠字幕 |
| `xm_extract_key_frames` | 授权后列出识别、操作、重点标记和异常的关键事件索引 |
| `xm_record_demo` | 请求录制示范、查询、结束或丢弃 |
| `xm_demo_to_workflow` | 将示范转换为可编辑流程，预览或新建 |

窗口观察和示范工具从便携版 v2.3.0 起提供。性能统计需要 v2.6.0，同帧信息需要 v2.7.0。请在 **软件设置 → MCP 权限** 单独授权观察，详见[窗口观察、识别调优和示范录制](观察与示范.md)。

自然语言由连接 MCP 的智能体理解。服务与智能体通过本地标准输入输出通信，不需要单独的模型密钥，也不开放网络端口。智能体仍按其自身的模型与数据设置处理对话和工具结果。

新建工具接受 `name` 和 `graph`。每个节点有唯一正整数 `id`、内部 `type` 和 `params`。所有节点均省略 `x`、`y` 时自动排版。卡片与容器成员标识会重新生成。支持组合、顺序、识别分支、参数线、条件线和有限循环。循环次数指额外回跳次数。新建时画布编组 `groups` 留空。`settings` 可按需声明场景、接口、子流程、触发器与监护，未配置时使用默认值。新建操作不会覆盖已有工作流。

卡片字段和编译检查无法证明真实识别成功。在便携版 v2.3.0 或更高版本中授权观察后，可以从目标窗口获取绑定、客户区尺寸、坐标、颜色和图片模板。模型、音频及其他外部素材仍需按实际环境核对。编排和模拟不会采集桌面、复制素材或安装驱动。实机运行可以按工作流配置执行识别、输入和系统动作。绝对本地路径会尽可能检查文件是否存在。相对路径、网络位置、注册名等可能只给出提醒。示例占位素材会被拦截。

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

1. 查看 `xm_editor_status`。**软件设置 → MCP 权限** 可以暂停画布连接，暂停后仍能停止运行。编辑器持有库锁时，修改已有文件要经由该窗口。连接失败不会绕过它写入磁盘。
2. 用 `xm_open_workflow` 打开文档或用 `xm_get_canvas` 读取当前画布。卡片定位示例为 `{"name":"分段等待","node_ids":[2],"zoom_percent":110}`。清空选区并适配全图传空数组。
3. 用 `xm_edit_canvas` 传入 `name`、`canvas_revision`、`patch`。预览后设置 `apply=true` 以改动画布。读取新版本，再选择 `xm_undo_canvas` 或将 `canvas_revision` 和磁盘 `revision` 一同传给 `xm_save_canvas`。手动修改、切换文件或磁盘版本变化后不要复用旧版本。
4. 仅在用户要求执行时，用已保存的 `name` 和 `revision` 调用 `xm_run_workflow`。可选 `wait_ms` 最长 10000，观察超时不会停止。热键模式的 ARMED 表示等待触发。停止时传 `session_id` 可避免误停下一次运行。
5. 纯延迟测试无需额外设置。外部操作可能改变桌面、发送输入或执行系统动作，需用户在 **软件设置 → MCP 权限** 开启本次授权。撤销授权后将拒绝后续输入。已发送动作的外部效果无法撤销，如需停止请用工具或编辑器的停止按钮。

## 断点、日志与修复

实时调试需要 v2.2.0 或更高版本。更新已有 Git 安装可在源码目录执行 `git pull --ff-only` 和 `py -3.11 .\install_mcp.py`。退出旧版编辑器，打开新版并新开智能体对话。检查 `xm_editor_status` 中的 `version` 和 `debugging`。

### 模拟

`xm_simulate_workflow` 接收新图。`xm_debug_workflow` 读取已保存的文件，两者都可用 `samples` 输入模拟数据。下面的调试请求要求 OCR 第三次命中后，下游操作恰好执行一次。

```json
{
  "name": "识别重试",
  "revision": "<从 xm_read_workflow 获得>",
  "mode": "simulate",
  "samples": {"2": [{"text": "等待"}, {"text": "等待"}, {"text": "就绪"}]},
  "expectations": [{"node_id": 2, "visits": 3, "matched": true}, {"node_id": 3, "visits": 1}]
}
```

模拟使用原生编译器、调度器、条件线和参数转换。延迟与循环经过真实时间，随机数使用固定种子。OCR 输入文字可触发引擎的判断逻辑。图片、颜色、变化使用最终的 `matched` 布尔值，图片可传 `rect` 或 `point`。组合成员编号写成 `2#1`。同一编号的样本用尽后重复末项。缺少所需样本时会返回 `missing_samples` 并将验收标为未通过。键鼠、录制和系统动作只记录请求，识别效果和实际设备仍需在目标环境中核对。

### 实机调试

- 只在用户明确要求真实运行时使用 `mode="live"`。自动调试限直接启动。热键模式请用单独的运行、观察、停止工具。
- 单次运行可在 `xm_run_workflow` 传 `breakpoints=[2,4]`，指定实际可执行的流程卡片。设置 `run_timeout_ms` 可让编辑器到时请求停止，0 为不限，最长 600000 毫秒。该参数和只控制查询等待的 `wait_ms` 独立。
- 查看 `xm_run_status` 的 `debug.waiting`。向 `xm_debug_control` 传入同一名称、`session_id` 和 `action`。用 `breakpoints` 和 `node_ids` 替换断点，子图位置如 `2/3`。暂停后使用当前 `debug.entries` 等待项的 `invocation_id` 执行 `step_into`、`step_over` 或 `step_out`，跨过仍尊重内部断点。另可选 `pause`、`step` 和 `resume`。已经开始的并行卡片仍可能执行。容器内部、参数中转和单独的条件求值不单步。单次停留超过 120 秒会取消会话。
- 日志在编辑器内存中保留最近 4096 条事件。传入 `name` 和 `session_id`，用 `after=next_cursor` 分页。保留卡片 ID、错误信息、分支、延迟和耗时等摘要，不记录原始截图、输入内容或整份参数。错误消息可能含文件路径。若 `truncated` 为真，记录可能不完整，不能据此推断总执行次数。
- `xm_diagnose_workflow` 未传会话和异常编号时只检查文件。指定 `session_id` 或 `latest` 查看运行结果。只有同一版本且有可核实记录的会话才能据此自动修改文件。手动运行的日志可用于分析。传 `incident_id` 时只读诊断，异常摘要不可直接作为补丁应用。

### 自动修复

```json
{
  "name": "分段等待",
  "revision": "<从 xm_read_workflow 获得>",
  "mode": "live",
  "expectations": [{"node_id": 2, "milliseconds": 250, "visits": 1}],
  "auto_repair": true,
  "timeout_ms": 5000,
  "max_attempts": 3
}
```

1. 没有开启 `auto_repair` 时只检查、运行并给出建议。可指定执行次数、最后一次命中、计划延迟毫秒数、是否走备用延迟。只给节点编号表示要求至少执行一次。未指定预期时，仅检查编译、运行状态和证据是否完整。
2. 能修复完全重复的连线、端口首尾空白、随机延迟上下限、时间格式、输出开关和延迟参数开关。对照运行证据可调整固定延迟、实际使用的备用延迟和已完整跑完的固定次数自循环。不会猜测坐标、素材、窗口或识别文字。
3. 没有内置修复方案时，可以明确提供 `retry_patch` 作为一次失败后尝试的修改，格式同文件补丁。每次运行限时 100 至 30000 毫秒，最多 3 轮。缺少样本、停止、超时、日志截断或版本冲突时不继续自动尝试。重复有外部影响的实机动作需要用户明确授权并设置 `allow_external_retry=true`。
4. 模拟修复在内存验证通过后才写入。实机修复先备份写回再运行，验证失败按原始字节恢复。若文件又被修改或窗口此时不可用，先检查 `rolled_back` 和 `rollback_error`，避免覆盖后来的手动操作。文件回滚无法撤销已经发生的外部动作。
5. 如只想核对修复方案，用 `xm_repair_workflow`。默认预览，`apply=true` 只执行编译、备份和写回，不自动复跑。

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
