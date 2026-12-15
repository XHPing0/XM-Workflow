# XM v3.0 运行中心与 MCP

编辑器状态栏的 **运行中心** 和只读工具 `xm_run_overview` 共用会话索引。重启编辑器后，上次的索引会清空。跨重启查找异常用 `xm_list_incidents`，查找录制用 `xm_list_recordings`。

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

v3.0 共 62 个工具。原有 61 个工具的输入定义不变。新增定义见 [v3.0 输入结构](mcp-inputs-v3.0.json)，前期扩展见 [v2.14 输入结构](mcp-inputs-v2.14.json)。
