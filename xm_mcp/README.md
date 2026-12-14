# 让智能体在 XM 中新建工作流

v2.0.0 的 MCP 服务随仓库源码提供，Windows 便携 ZIP 用于运行编辑器。MCP 与编辑器使用同一 Windows 用户的系统文档目录，工作流保存在 `AF自动化工作流\名称\名称.af`。

## 安装与注册

准备 Windows x64、Python 3.11、GitHub CLI 和 Codex CLI。使用有仓库权限的账号获取完整源码。若已有 v2.0.0 源码，请直接在仓库根目录执行第三行起的命令。

```powershell
gh repo clone XHPing0/XM-Workflow -- --branch v2.0.0 --depth 1
Set-Location XM-Workflow
py -3.11 -m venv ..\.xm-mcp-venv
$python = (Resolve-Path ..\.xm-mcp-venv\Scripts\python.exe).Path
& $python -m pip install -r xm_mcp\requirements.txt
$server = (Resolve-Path xm_mcp\server.py).Path
codex mcp add xm-workflow -- $python -I -B -X utf8 $server
codex mcp get xm-workflow
```

新开 Codex 对话后可以直接描述流程。若未列出 XM 工具，重启 Codex 以重新加载配置。移动源码或虚拟环境后，请更新客户端中的绝对路径。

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

自然语言由连接 MCP 的智能体理解。服务通过本地标准输入输出通信，不需要单独的模型密钥，也不开放网络端口。智能体仍按其自身的模型与数据设置处理对话和工具结果。

新建工具接受 `name` 和 `graph`。每个节点有唯一正整数 `id`、内部 `type` 和 `params`。所有节点均省略 `x`、`y` 时自动排版。卡片与容器成员标识会重新生成。支持组合、顺序、识别分支、参数线、条件线和有限循环。循环次数指额外回跳次数。画布编组 `groups` 和全局 `settings` 当前留空。工具不覆盖、删除、修改或执行现有工作流。

卡片字段和编译检查无法证明真实识别成功。窗口绑定、坐标、分辨率、图片、模型、音频及录制文件需用户提供并按实际环境核对。工具不会采集屏幕、复制素材或安装驱动。绝对本地路径会尽可能检查文件是否存在。相对路径、网络位置、注册名等可能只给出提醒。示例占位素材会被拦截。

## 其他支持 stdio 的智能体

以下示例假定仓库位于 `C:\XM\XM-Workflow`，虚拟环境位于其同级的 `.xm-mcp-venv`。请将两个绝对路径替换为实际位置。客户端会启动服务。

```json
{
  "mcpServers": {
    "xm-workflow": {
      "command": "C:/XM/.xm-mcp-venv/Scripts/python.exe",
      "args": ["-I", "-B", "-X", "utf8", "C:/XM/XM-Workflow/xm_mcp/server.py"]
    }
  }
}
```

## 复验与卸载

测试会在临时目录中使用合成工作流。画布复验调用 XM 原生目录扫描、文件读取、反序列化、序列化和编译，不操作用户工作流。

```powershell
$python = (Resolve-Path ..\.xm-mcp-venv\Scripts\python.exe).Path
$env:XM_PYTHON = $python
& $python -B -X utf8 XM卡片知识库\tools\run.py --verify
& $python -B -X utf8 -m unittest discover -s xm_mcp -t . -v
& $python -I -B -X utf8 xm_mcp\verify_canvas.py
```

若需要源码编辑窗口，运行 `& $python -I -B -X utf8 xm_mcp\editor.py`。追加 `--open "工作流名称"` 可直接选中一份已有工作流。取消 Codex 注册使用 `codex mcp remove xm-workflow`，工作流文件保持原样。
