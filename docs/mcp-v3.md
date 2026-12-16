# XM v3.4 工作区、运行中心与 MCP

从 v3.3.2 起，`xm_run_overview` 和授权的事件时间轴可返回 `node_failed` 的错误编号、原因及建议。用 `xm_list_incidents` 按 `rule_id="node_failure"` 查询执行故障。只有录制已开启且用户授权时才能获取历史画面。

| 编号 | 建议排查 |
| --- | --- |
| XM_COORD、XM_RELEASE、XM_INPUT | 目标窗口、按键释放情况、输入设备。确认外部状态后再决定是否重试 |
| XM_CAPTURE | 捕获范围、DPI、窗口可见性 |
| XM_OCR、XM_COLOR、XM_IMAGE | 在视觉工作台复测引擎、取色点、模板 |
| XM_NODE | 卡片属性与上游条件 |
| XM_FALLBACK | `diagnostic.fallback` 表示备用方式已成功，查看 `primary`、`secondary` 和 `suppressed`。同会话同卡片的相同切换五秒内合并 |

v3.4 新增可选的 `member_index`，从 1 开始标识故障成员。会话清理重试后仍无法释放输入时产生 `diagnostic.release` 事件。

正常未命中用 `matched=false` 表达。发生执行故障时请查看错误记录，不要将异常当作负则条件继续操作。

编辑器顶部的 **运行中心** 和只读工具 `xm_run_overview` 共用会话索引。重启编辑器后，上次的索引会清空。跨重启查找异常用 `xm_list_incidents`，查找录制用 `xm_list_recordings`。

## 先读取当前工作区

`xm_editor_status` 从 v3.1.0 起提供可选的 `workspace`。v3.3.0 保留全部 62 个工具，增加视觉工作台状态，并支持同帧局部预览和无损录制。旧版编辑器可缺少 `workspace`，经典窗口只返回 `{"page":"classic"}`。暂停本机画布连接后，新界面不提供工作区详情。

| 字段 | 用法 |
| --- | --- |
| `page`、`module` | 顶部工作区为 `editor`、`run` 或 `tools`。模块表示实际打开的页面，如 `debug`、`history`、`settings`。 |
| `visual` | 当 `module` 为 `recognition` 或 `pixels` 时，`mode` 对应框选（`area`）、模板（`template`）、取点（`point`）、取色（`color`）或查看（`view`）。`test_panel_open`、`has_sample` 和 `read_only` 分别表示测试面板展开、已有样本和只读状态。 |
| `pending_edits` | 检查右侧属性栏尚未提交的文本和子页面标记的待处理修改。此字段不能说明画布已经保存。写入前请核对版本和画布状态。 |
| `section` | 在软件设置内给出当前分区，如 `mcp`。 |
| `session_id` | 在运行概览或有会话上下文的子页面给出。可能为空，控制任务前请核对实际运行编号。 |
| `navigation_module`、`navigation_collapsed` | 在运行中心各页面标明当前左侧导航及收起状态，例如 `debug` 对应实时调试。 |
| `following_live`、`position_ms` | 在运行概览里标明是否跟随实时、当前查看的毫秒位置。暂停回看不会暂停工作流。 |

工作区状态只描述当前界面，不包含用户的草稿字段、录制画面、音频、字幕或授权令牌。**软件设置 → MCP 权限** 可分别控制本机连接、目标观察、外部操作与绑定窗口录制。历史记录的读取和导出仍需单独授权。

## 核对捕获区域

先取得用户授权的目标，再读取 `xm_bind_window` 的 `capture_default`。用户要将该窗口用于整个工作流时，可以把这个对象写入 `settings.capture_default`，其中 `xm_capture.region` 使用窗口内容左上角为原点的物理像素坐标。按指定版本编辑时可通过 `patch.settings.capture_default` 更新或传 `null` 清除。临时观察和保存默认设置是两个独立操作。

图片、OCR、颜色卡支持 `{"窗口来源":"工作流","范围来源":"跟随捕获"}`。自定义识别区域必须在捕获区域之内。已有的独立窗口和屏幕坐标保留。键盘和鼠标需显式选择跟随工作流。旧程序无法保证按新选区判断，使用这些设置的工作流请在配套版本运行。[测试与调优](../xm_mcp/观察与示范.md#从窗口到卡片)

## 同一帧检查细节

在用户允许观察并绑定窗口后，第一次调用 `xm_capture_window` 获得临时 `frame_id`。第二次传回同一编号，`rect` 选取缓存的 `frame_rect` 内部区域。下例中的绑定编号和帧编号需要替换。

```jsonl
{"name":"xm_capture_window","arguments":{"target_id":"w1","rect":[200,100,1600,900]}}
{"name":"xm_capture_window","arguments":{"target_id":"w1","frame_id":"f1","rect":[400,250,120,80]}}
```

两次都用客户区物理坐标。核对 `preview_scaled`、`source_size` 和 `preview_size`，从预览取坐标时使用 `client_px_per_preview_px` 和当次 `rect` 原点。`xm_sample_colors` 和 `xm_crop_template` 可直接复用同一帧的原始像素。[取色、模板与相似度](../xm_mcp/观察与示范.md#从窗口到卡片)

## 核对录制画质

录制前需要用户在本机单独授权观察和录制。默认 `lossless=false`，以 JPEG 保存，`quality` 为 20 至 100，默认 85。传入 `lossless=true` 则按原始尺寸保存 PNG，忽略 JPEG 质量。遮挡和配额仍生效。PNG 占用更多磁盘空间，可以缩小录制区域或降低帧率。保留识别证据另由 `keep_evidence` 控制。

```jsonl
{"name":"xm_recording_start","arguments":{"session_id":"s1","target_id":"w1","mode":"ring","fps":5,"ring_seconds":30,"lossless":true,"redactions":[[0,0,40,24]]}}
{"name":"xm_get_recording_frame","arguments":{"recording_id":"r1","source":"playback","t_ms":1200,"overlay":false}}
```

取得历史读取授权后，使用实际录制编号查询。先看 `exact` 和 `delta_ms` 判断是否取到目标时刻，再检查画质。

- `encoding` 是存储时的编码。`native_size` 表示保存尺寸与选区相同。原尺寸 PNG 且未叠加标记时 `lossless` 为真。另查 `redacted` 判断遮挡。
- 返回给智能体的预览使用 PNG，原始录制仍可能是 JPEG。`preview_scaled` 为真时，预览经过缩放。
- 如需核对当时识别所用的图，按事件查 `source="evidence"`。缺少证据时保留缺失结论，避免用其他时刻的画面代替。

## 核对运行会话

如果新版 MCP 接上旧编辑器，已有的运行状态查询可继续使用。旧编辑器不认识运行中心时，`xm_run_overview` 返回 `UNSUPPORTED_VERSION`，请保存工作，退出旧编辑器，启动配套版本后重新连接。重复发起同一请求不会完成升级。

## 从运行到回放

先查最近会话，选定编号后始终带上该编号。下面的编号只用于展示格式。实际调用请替换为本机返回的编号。

```jsonl
{"name":"xm_run_overview","arguments":{}}
{"name":"xm_run_overview","arguments":{"name":"每日流程","session_id":"0123456789abcdef0123456789abcdef","window_ms":0,"limit":50}}
{"name":"xm_list_incidents","arguments":{"session_id":"0123456789abcdef0123456789abcdef"}}
```

| 参数 | 约定 |
|---|---|
| `session_id`、`name` | 同时给出时必须匹配。均省略时优先最近的活动运行，其次最近结束的运行。没有运行时返回空列表。 |
| `window_ms` | 统计窗口默认 10000 毫秒，0 为整次运行，最长 86400000。统计样本按原有容量保留，检查 `metrics.truncated`。 |
| `limit` | 最近事件数，默认 24，范围 1 至 100。慢卡与异常各最多 20 条。要继续查询，用性能报告、运行日志或异常列表的分页接口。 |

每个编辑器保留最近 12 次运行，优先淘汰已结束的会话。未命中指定编号或名称返回 `SESSION_MISMATCH`。同名工作流重新运行后，旧会话的概要仍可读，`current=false`。调试前还须核实 `active`、`debug` 和用户授权。MCP 调试控制沿用原有直接启动限制。等待人工接管或上次动作结果未确认时不得自动重试。

- `nodes` 是执行中实例，`debug.entries` 是卡片执行前的等待实例。并发时应使用对应的 `invocation_id`。路径 `8/12` 指根图调用卡 8 下的卡片 12。
- `metrics.fps` 为采集帧率，缺采集或关闭统计时不填估计值。`slow_nodes` 按耗时 P95 排列，含主动等待。运行进度由工作流验证后上报，不推算完成百分比。
- `recording.first_frame_ms` 是录制开始至首个视频样本成功入队的毫秒数。未收到首帧时为 null。缺帧仍计入 `dropped_frames`。切换录制后，旧录制请按运行编号查询本地历史。
- 根据 `events[].recording_id` 和 `seq` 或 `incidents[].event_seq` 定位历史。附近画面只供参考。运行中心不授予画面、讲解、字幕或导出权限，不激活目标窗口，也不发送输入。

v3.3.0 沿用 v3.0 的 62 个工具。`xm_recording_start` 新增可选布尔参数 `lossless`，默认关闭。历史输入定义见 [v3.0](mcp-inputs-v3.0.json) 和 [v2.14](mcp-inputs-v2.14.json)。
