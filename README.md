# XM 工作流编辑器 v2.0.0

**[下载 Windows x64 便携版](https://github.com/XHPing0/XM-Workflow/releases/download/v2.0.0/XM-Workflow-v2.0.0.zip)** · [发布说明](https://github.com/XHPing0/XM-Workflow/releases/tag/v2.0.0) · [SHA-256 校验值](SHA256SUMS.txt)

XM 支持在画布上编排卡片、连接分支并运行工作流。v2.0.0 从随包提供的 Python 和 Qt 直接启动编辑器，也可以通过本地 MCP 服务让智能体生成可编辑的 `.af` 工作流。

## 启动编辑器

1. 用有仓库访问权限的 GitHub 账号下载 `XM-Workflow-v2.0.0.zip`。要运行便携版，请选择发布页的这个附件。
2. 在 Windows 10 或 11 64 位系统上把 ZIP 完整解压到新的可写目录，保留 `runtime`。升级时先保存并退出旧窗口，避免把新旧运行库混在一起。
3. 双击 `XM_Workflow\XM工作流编辑器.exe`。工作流列表沿用系统文档目录下的 `AF自动化工作流`，已有工作流无需迁移。

便携版包含 Python、Qt、OCR 模型与运行库。专用驱动、训练环境和导出 EXE 所需的编译套件按需另行配置。

## 让 AI 创建工作流

便携 ZIP 提供编辑器。要让 Codex 或其他支持 stdio 的智能体创建工作流，另请下载或克隆 [v2.0.0 源码](https://github.com/XHPing0/XM-Workflow/tree/v2.0.0)，按 [MCP 安装说明](xm_mcp/README.md) 注册 `xm-workflow`。注册后可以直接描述需求。

> 用 XM 新建“分段等待”。先等 1 秒，再随机等待 200 到 500 毫秒，最后等半秒。给每张延迟卡加批注，只保存，不运行。

服务会检查卡片字段和连线，调用 XM 编译器，再写入并回读新文件。生成结果出现在编辑器左侧列表，选择名称即可查看。服务不会覆盖同名工作流或自动执行。

## 文档与开发

- [使用说明](使用说明.md) · [启动修复、自检与重建](portable/修复说明.md) · [MCP 工具](xm_mcp/README.md)
- [卡片知识库](XM卡片知识库/README.md) · [13 个场景](XM卡片知识库/docs/场景.md) · [连线和参数](XM卡片知识库/docs/规则.md) · [AI 索引](XM卡片知识库/manifest.json)
- [编辑器源码](XM源码/mainapp/) · [便携入口](portable/xm_app.py) · [打包脚本](portable/package.py) · [验证边界](XM卡片知识库/reports/differences.json)

旧版 `build_portable.py` 和旧启动器仅供历史对照。v2.0.0 重建使用 v1.0.0 的原始发布包提取资源，保留旧版下载链接供构建使用。
