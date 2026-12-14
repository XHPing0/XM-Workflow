# XM 工作流编辑器 v2.0.0

**[下载 Windows x64 便携版](https://github.com/XHPing0/XM-Workflow/releases/download/v2.0.0/XM-Workflow-v2.0.0.zip)** · [发布说明](https://github.com/XHPing0/XM-Workflow/releases/tag/v2.0.0) · [SHA-256 校验值](SHA256SUMS.txt)

XM 支持在画布上编排卡片、连接分支并运行工作流。安装 MCP 后，还可以让 AI 根据一句话生成可编辑的 `.af` 文件。

## 一键安装 MCP · Windows + Codex

> [!IMPORTANT]
> **便携 ZIP 只包含编辑器。** 想让 AI 创建工作流，请用下面任一种方式单独安装 MCP。只用编辑器可直接看[启动编辑器](#启动编辑器)。

**自己安装**　首次安装时，在 PowerShell 复制运行这一行。需要 64 位 Python 3.11（含 `py`）、Codex CLI、Git 和已登录且有仓库权限的 GitHub CLI。

```powershell
gh repo clone XHPing0/XM-Workflow "$HOME\XM-Workflow"; if ($?) { py -3.11 "$HOME\XM-Workflow\install_mcp.py" }
```

**已有源码或需要修复**　在包含 [install_mcp.py](install_mcp.py) 的仓库根目录运行 `py -3.11 .\install_mcp.py`。

**让 AI 代装**　复制这段话给能操作本机终端的智能体。

> 请按 https://github.com/XHPing0/XM-Workflow/blob/main/xm_mcp/README.md 在我的 Windows 电脑上安装 XM 工作流 MCP。检查依赖和仓库权限，把源码放在便携编辑器目录之外，运行 `py -3.11 .\install_mcp.py`，验证 11 个工具和 Codex 中的 `xm-workflow` 注册。仅在临时目录中测试生成文件，不要运行工作流。

**验证安装**　看到“11 个工具自检通过”后，新开 Codex 对话并发送「用 `xm_catalog` 列出 XM 的卡片类型」。应返回 13 类卡片。[其他客户端、故障排查与卸载](xm_mcp/README.md)

## 启动编辑器

1. 用有仓库访问权限的 GitHub 账号下载 `XM-Workflow-v2.0.0.zip`。要运行便携版，请选择发布页的这个附件。
2. 在 Windows 10 或 11 64 位系统上把 ZIP 完整解压到新的可写目录，保留 `runtime`。升级时先保存并退出旧窗口，避免把新旧运行库混在一起。
3. 双击 `XM_Workflow\XM工作流编辑器.exe`。工作流列表沿用系统文档目录下的 `AF自动化工作流`，已有工作流无需迁移。

便携版包含 Python、Qt、OCR 模型与运行库。专用驱动、训练环境和导出 EXE 所需的编译套件按需另行配置。

## 让 AI 创建工作流

安装 MCP 后，可以直接向智能体描述需求。

> 用 XM 新建“分段等待”。先等 1 秒，再随机等待 200 到 500 毫秒，最后等半秒。给每张延迟卡加批注，只保存，不运行。

服务会检查卡片字段和连线，调用 XM 编译器，再写入并回读新文件。生成结果出现在编辑器左侧列表，选择名称即可查看。新建操作不会覆盖同名工作流或自动执行。

也可以让 AI 列出、读取和分析已有工作流。修改前先读取版本并预览差异，明确要求保存后才会备份并写回。旧版编辑器请先保存并关闭目标画布。详见[已有工作流与恢复](xm_mcp/README.md#已有工作流与恢复)。

## 文档与开发

- [使用说明](使用说明.md) · [启动修复、自检与重建](portable/修复说明.md) · [MCP 工具](xm_mcp/README.md)
- [卡片知识库](XM卡片知识库/README.md) · [13 个场景](XM卡片知识库/docs/场景.md) · [连线和参数](XM卡片知识库/docs/规则.md) · [AI 索引](XM卡片知识库/manifest.json)
- [编辑器源码](XM源码/mainapp/) · [便携入口](portable/xm_app.py) · [打包脚本](portable/package.py) · [验证边界](XM卡片知识库/reports/differences.json)

旧版 `build_portable.py` 和旧启动器仅供历史对照。v2.0.0 重建使用 v1.0.0 的原始发布包提取资源，保留旧版下载链接供构建使用。
