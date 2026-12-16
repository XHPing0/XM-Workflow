# XM v3.4.1 模块索引

[架构与数据流](architecture.md) · [开发与回归](development.md) · [图文使用说明](../使用说明.md)

先按现象找到入口，再根据右栏核对共享实现。下文桌面模块的相对路径均从 [XM源码/mainapp](../XM源码/mainapp/) 开始，MCP 和打包部分从仓库根目录开始。

## 编排与画布

| 要调整的行为 | 从这里开始 | 还要核对 |
| --- | --- | --- |
| 顶栏、工作区切换、页面返回 | [xm_control/fusion_shell.py](../XM源码/mainapp/xm_control/fusion_shell.py) 的 `TitleBar`、`FusionShell` | `fusion_pages.create` 构建功能页，`fusion_motion.py` 管理过渡 |
| 卡片库、画布工具栏、鼠标选择和平移 | `xm_control/fusion_editor.py`、`fusion_library.py`、`fusion_mouse.py` | `qml_canvas/quick_camera.py` 负责缩放和平移的坐标变换 |
| 工作流侧栏与快捷保存 | `fusion_library.WorkflowList`、`fusion_editor.FusionEditor` | `fusion_shell.py` 切换工作流，`fusion_inspector.py` 提交输入，`ui_parts/workflow_manager.py` 处理保存失败与取消 |
| 方形卡片、状态和端口标签 | [qml_canvas/FusionFace.qml](../XM源码/mainapp/qml_canvas/FusionFace.qml)、`NodeCard.qml` | `fusion_graph.py` 生成显示数据，`quick_models.py` 提供模型角色，`quick_style.py` 管理颜色和图标 |
| 端口面板、拖线吸附、布线 | [qml_canvas/fusion_ports.py](../XM源码/mainapp/qml_canvas/fusion_ports.py)、`quick_connections.py` | `quick_geometry.py` 处理几何，`ui_parts/scene_connections.py` 检查能否连接 |
| 卡片拖动、编组、框选、快捷键 | `qml_canvas/quick_node_drag.py`、`quick_group_drag.py`、`quick_commands.py` | `quick_menus.py` 处理菜单，`quick_refresh.py` 负责刷新，`quick_overlays.py` 负责提示和覆盖层 |
| 右侧卡片属性与应用 | [xm_control/fusion_inspector.py](../XM源码/mainapp/xm_control/fusion_inspector.py)、`fusion_card_fields.py`、`fusion_vision_fields.py` | `fusion_node.py` 写入节点，`zujian/canvas_undo.py` 维护撤销与重做 |
| 卡片类型和端口增减 | `ui_parts/catalog.py`、`ui_parts/node_ports.py` | 同步 [script_engine/models.py](../XM源码/mainapp/script_engine/models.py) 的声明及 `resolve_node_ports`，复核编译器、知识库和旧连线 |
| 组合成员编辑和重排 | `ui_parts/composite.py`、`rows.py`、`scene_merge.py` | 核对成员设置、标识、批注、连线及 `script_engine/combination.py` 的逐成员判断 |
| 保存、另存、读旧文件 | `ui_parts/workflow_manager.py`、`workflow_storage.py` | `graph_scene.py` 序列化与重载，`scene_assets.py` 处理素材及卡片复制，`xm_control/documents.py` 校验文件版本 |

**兼容入口**　[ui.py](../XM源码/mainapp/ui.py) 和 [quick_view.py](../XM源码/mainapp/qml_canvas/quick_view.py) 保留外部导入。连线工具会替换 `quick_view._xf8f7`，断点会包装 `NodeListModel._role_value`。若移动渲染代码，检查当前调用仍能看到扩展安装后的函数。

## 视觉工作台与录制

| 问题 | 页面或入口 | 数据和执行 |
| --- | --- | --- |
| 绑定窗口后识别范围不对 | `xm_control/fusion_capture.py`、`targets.py` | `script_engine/capture_profile.py` 合并范围，`services/shared.py` 与 `framehub.py` 管理采集和同帧复用 |
| 放大后框选偏移 | `xm_control/fusion_workspace.py`、`fusion_pixels.py` | `frames.py` 持有样本，`script_engine/visual.py` 换算原图坐标 |
| 测试和执行判断不同 | [xm_control/fusion_recognition.py](../XM源码/mainapp/xm_control/fusion_recognition.py)、`fusion_lab.py` | 对照 `xm_control/probe.py` 与 `script_engine/services/recognition.py`，检查 `visual.py` 和 `color_match.py` |
| 图片模板管理或批量截取 | [zujian/image_recognition.py](../XM源码/mainapp/zujian/image_recognition.py) 保留设置和读写入口 | `zujian/image_parts/` 下的 `templates.py`、`capture.py`、`batch.py`、`preview.py` 分管模板、采集、批量和预览 |
| 录制、字幕或回看 | `xm_control/fusion_demo.py`、`fusion_history.py` | `recording_control.py`、`recorder.py`、`history.py`、`narration.py`、`clips.py` 分管授权、编码、存储、讲解和片段 |
| 录制设置、历史筛选与片段导出 | `xm_control/recording_panel.py`、`history_actions.py` | `portable/test_recording_panel.py` 验证滚轮、下拉列表、悬停说明和时间输入 |
| 寻路定位和回放 | `xm_control/fusion_routes.py`、`script_engine/services/pathfinding.py` | `zujian/navigation/` 下的 `matching.py`、`localizer.py`、`route_planner.py`、`following.py`、`runner.py`。原 `pathfinder_core.py` 和 `pathfinder_playback.py` 保留导入兼容 |

## 执行、诊断和运行中心

| 问题 | 入口 | 继续追踪 |
| --- | --- | --- |
| 连线在保存后无法编译 | [script_engine/compiler.py](../XM源码/mainapp/script_engine/compiler.py) 的 `compile_workflow` | `models.py` 端口、`dependencies.py` 子流程、`contracts.py` 输入输出 |
| 分支、循环或参数异常 | `script_engine/session.py` 的 `ScriptSession` | `executors/default.py`、`parameters.py`、`values.py` |
| 按键释放、点位或取消 | `script_engine/services/input_actions.py` | `services/base.py`、`action_lane.py`、`input_safety.py`、`manager.py` |
| 失败原因、耗时或恢复提示 | [script_engine/telemetry.py](../XM源码/mainapp/script_engine/telemetry.py)、`diagnostics.py` | `xm_control/trace.py`、`timeline.py` 和 `run_overview.py` |
| 运行中心导航与回看游标 | `xm_control/fusion_run.py`、`fusion_run_rail.py` | `fusion_run_feed.py`、`fusion_run_timeline.py`、`fusion_debug.py` |
| 触发器、监护、异常记录 | `script_engine/trigger_rules.py`、`watchdog.py` | `watchdog_rules.py`、`xm_control/incidents.py`、`fusion_incidents.py` |

## MCP、知识库与发布

- **工具注册和输入定义**　[xm_mcp/server.py](../xm_mcp/server.py)、`xm_mcp/toolset.py`。工具按功能分布在 `*_tools.py`。公开参数示例见 [MCP 文档](mcp-v3.md)。
- **修改工作流**　`xm_mcp/workflow.py`、`editing.py` 处理图和变更，`whitebox.py` 检查原生表达，桌面侧由 `xm_control/editor.py` 和 `canvas.py` 处理当前画布。
- **卡片资料**　`xm_mcp/knowledge.py` 读取生成物。回到 [XM卡片知识库/tools](../XM卡片知识库/tools/) 的 `extract.py`、`catalog.py`、`rules.py`、`scenarios.py` 修改来源、解释、规则或案例。
- **发布检查**　[portable/quality.py](../portable/quality.py) 核对版本、字段、指纹和包内容。[portable/regression.py](../portable/regression.py) 调度回归。构建入口是 `portable/package.py`。
