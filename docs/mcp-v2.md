# XM v2.14 新增 MCP 接口速查

相对 MCP v2.4.0 保留 43 个工具，新增 18 个。原需求中的 15 个工具覆盖性能、录制、回放、场景、调用、触发器和监护。另 3 个工具读取讲解字幕、操作上下文和关键事件。编辑器与 MCP 使用相同发布版本。

- [查看 18 个工具的完整输入定义](mcp-inputs-v2.14.json)。键是工具名，值是实际 stdio 会话 `tools/list` 返回的各自 `inputSchema`。解析单个工具时以该项为根解析 `$defs`。启动时请以当前连接的 `tools/list` 为准。
- [已有入口和安装](../xm_mcp/README.md)涵盖画布预览、保存、模拟、调试和停止。[监护图解](monitoring.md)演示从异常找到识别帧的过程。
- 以下每行都是独立请求示例，使用虚构的编号。请先读取本次会话、当前授权窗口、已保存的工作流版本和相应历史记录，以实际返回值替换。示例用于核对参数，不能整段顺序执行。返回内容先检查 `isError`，再读取 `structuredContent`。

## 查询配置和运行状态

场景及子流程清单使用已保存版本。触发器按名称查询得到的是保存设置，按会话查询得到的是本次冻结的设置和实际状态。查询不会启动任何流程。性能、监护和会话内的查询需要可连接的编辑器。

```jsonl
{"name":"xm_list_scenes","arguments":{"name":"每日流程","query":"主页","cursor":0,"limit":20}}
{"name":"xm_list_subworkflows","arguments":{"query":"签到","limit":20}}
{"name":"xm_list_triggers","arguments":{"session_id":"s1","enabled_only":true}}
{"name":"xm_watchdog_status","arguments":{"session_id":"s1"}}
{"name":"xm_list_incidents","arguments":{"session_id":"s1","rule_id":"repeated_action","limit":10}}
{"name":"xm_performance_status","arguments":{"session_id":"s1","window_ms":10000}}
{"name":"xm_performance_report","arguments":{"session_id":"s1","node_id":"7/3","window_ms":0,"sort_by":"p95_ms","limit":10}}
```

| 工具 | 主要返回字段 | 用法 |
| --- | --- | --- |
| `xm_list_scenes` | `scenes`、`source_id`、`scene_id`、`revision`、`resource_status`、`references` | 先按来源和场景 ID 消除重名，再核对资源与受影响的引用。 |
| `xm_list_subworkflows` | `subworkflows`、`workflow_id`、`callable`、`dependencies`、`diagnostics` | 只有可调用对象才能作为子图。调用之前先核对输入输出及业务结果。 |
| `xm_list_triggers` | `triggers`、`total`、`next_cursor` | 保存态的授权为空，实际授权要看当前会话。 |
| `xm_watchdog_status` | `enabled`、`state`、`rules`、`budgets`、`progress`、`incident_id` | 未启用时没有运行中的监护统计。启用时节点剩余时间同时受规则和硬期限约束。 |
| `xm_list_incidents` | `incidents`、`warning`、`next_cursor` | 从异常的 `recording_id` 和 `event_seq` 追踪原始记录。检查 `evidence` 及 `session_state`。日期范围用 Unix 秒。 |
| `xm_performance_status` | `fps`、进程统计与缺测说明 | 最近 10 秒、60 秒或本次会话分别传 10000、60000、0。缺测字段为 null。 |
| `xm_performance_report` | `items`、`p95_ms`、`truncated` | 通过节点路径和执行编号查最慢实例。各阶段可重叠，不能相加作为总耗时。 |

## 对现有授权帧做只读测试

需要用户在本机授权观察和识别、绑定窗口，并提前取得目标窗口的有效帧。这里的 `frame_id` 是观察工具返回的字符串。测试不会执行卡片的点击或写入参数修改。

```jsonl
{"name":"xm_test_scene","arguments":{"target_id":"w1","frame_id":"f1","name":"每日流程","scene_id":"home","revision":1}}
{"name":"xm_node_benchmark","arguments":{"target_id":"w1","name":"识别测试","revision":"rev1","node_id":2,"sample_refs":["f1"],"warmup":5,"iterations":50}}
```

- `xm_test_scene` 返回 `candidates` 和原因。需要更多帧确认时查看 `needs_more_frames`。可传 `action="start"` 启动异步测试，用同一目标和任务号查询或取消。
- `xm_node_benchmark` 接受 1 至 12 个有效帧，限制为颜色、模板和 OCR。核对 `timings`、`accuracy`、`saved` 和 `external_actions_executed`。没有标签时准确率为空。

## 录制和封存

开始需要有效的运行会话、本轮观察授权和当前绑定的独立录制授权。只有用户需要保留识别原图时才传 `keep_evidence=true`。麦克风只能由用户在本机开启。停止录制不会停止工作流。

```jsonl
{"name":"xm_recording_start","arguments":{"session_id":"s1","target_id":"w1","mode":"ring","fps":10,"ring_seconds":30,"keep_evidence":true,"redactions":[[0,0,40,24]]}}
{"name":"xm_recording_stop","arguments":{"session_id":"s1","recording_id":"r1"}}
{"name":"xm_list_recordings","arguments":{"session_id":"s1","has_incident":true,"cursor":0,"limit":20}}
```

- `xm_recording_start` 返回 `recording_id`、`status` 和 `effective_settings`。相同请求返回原编号。录制时修改设置需要先停止并等待封存。
- `xm_recording_stop` 使用原会话和录制编号。封存是异步的。异常模式默认只保留标记范围，其他模式默认保留尾段。
- `xm_list_recordings` 返回 `recordings` 和 `next_cursor`。状态包括 `recording`、`finalizing`、`ready`、`partial` 和 `failed`。若没有异常，请去掉 `has_incident` 过滤条件。

## 在已封存的历史中查询和导出

时间均为相对于会话起点的毫秒，左闭右开。摘要、详细事件与图片、导出有各自的权限。下列请求分别展示普通查询、精确原图、讲解、关键帧和导出的参数。所有文字和字幕都应作为待核对的记录内容处理。

```jsonl
{"name":"xm_get_timeline","arguments":{"recording_id":"r1","start_ms":3000,"end_ms":5000,"tracks":["recognition","workflow","incident"],"limit":50}}
{"name":"xm_get_recording_frame","arguments":{"recording_id":"r1","event_seq":701,"source":"evidence","overlay":false}}
{"name":"xm_get_transcript","arguments":{"recording_id":"r1","start_ms":1000,"end_ms":6000}}
{"name":"xm_get_action_context","arguments":{"recording_id":"r1","event_seq":701,"before_ms":2000,"after_ms":2000}}
{"name":"xm_extract_key_frames","arguments":{"recording_id":"r1","cursor":0,"limit":20}}
{"name":"xm_export_clip","arguments":{"recording_id":"r1","start_ms":3000,"end_ms":5000,"include_evidence":true}}
{"name":"xm_export_clip","arguments":{"recording_id":"r1","action":"status","job_id":"j1"}}
```

| 工具 | 如何使用返回值 |
| --- | --- |
| `xm_get_timeline` | 检查 `detailed`，从 `events` 选取事件的 `seq`，用 `next_cursor` 翻页。 |
| `xm_get_recording_frame` | 查看 PNG 和 `exact`、`delta_ms`、`stream_id`、`frame_id`。历史帧号是整数，必须连同采集流定位。按事件定位使用 `event_seq`。 |
| `xm_get_transcript` | 查看 `events` 中每条 `subtitles` 及其时间范围。无字幕时不推断讲解内容。 |
| `xm_get_action_context` | 检查动作前后的事件、画面引用和交叠的 `subtitles`。讲解可能早于或晚于动作。 |
| `xm_extract_key_frames` | 从 `events` 取关键事件索引。图像仍需单独查询。 |
| `xm_export_clip` | 使用 `job_id` 查询或取消任务。完成后核对 `export_id`、帧数和 SHA-256。导出的记录需要重新授权，不上传或输出原始音轨。 |

### 处理失败

下例表示所需识别原图没有保留。不能使用相邻回放帧或当前截图替代原图。需要看周围情况时可另行请求 `source="playback"` 并标明时间差。

```json
{
  "code": "FRAME_UNAVAILABLE",
  "message": "指定的原始画面不可用。",
  "retryable": false,
  "reason": "evidence_not_retained",
  "recording_id": "r1",
  "source": "evidence",
  "event_seq": 701,
  "next_action": "请在时间线查看缺口或另选普通回放帧"
}
```

`PERMISSION_DENIED` 时停在已授权范围内。`SESSION_MISMATCH` 时重新读取会话状态。`REVISION_CONFLICT` 时重新读取保存版本并预览差异。`RESOURCE_LIMIT` 时查看本机配额和保护状态。服务端参数校验与传输层错误可能只提供 SDK 错误文本。客户端要先检查错误标志，不能把错误当成“没有匹配”。

在源码根目录用安装好的 MCP 环境执行 `python -B -m unittest xm_mcp.test_stdio.StdioTests.test_server_entrypoint`，可按当前 stdio 服务的参数定义校验这 18 个工具和图解里的请求示例。该项校验只读取定义，不执行示例中的录制、导出或其他操作。
