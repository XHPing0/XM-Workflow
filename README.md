# XM工作流编辑器

**[下载 Windows 便携版](https://github.com/XHPing0/XM-Workflow/releases/download/v1.0.0/XM.zip)**　·　[卡片知识库](XM卡片知识库/README.md)　·　[场景手册](XM卡片知识库/docs/场景.md)

## 下载和启动

1. 使用有私有仓库权限的 GitHub 账号，点击上方链接，或在[发布页](https://github.com/XHPing0/XM-Workflow/releases/tag/v1.0.0)下载标有「XM工作流编辑器」的附件。下载后文件名为 XM.zip。开发资料请查看当前仓库的 main 分支。
2. 将压缩包完整解压到 Windows 10 或 11 64 位电脑的可写目录，例如 D:\XM。
3. 打开解压出的 **XM_Workflow** 文件夹，双击 **XM工作流编辑器.exe**。保持同级的 runtime 文件夹完整，勿在压缩包里直接启动。

主包内置编辑器、Python、Qt、OCR 运行库以及当前撤销、调试、数值和时间中转等扩展。无需另外安装 Python。个人工作流、账户和设置不随包传输。专用驱动、训练环境、额外模型和工作流导出 EXE 的编译套件未预装。

XM 沿用现有工作流的文档目录和 .af 格式，已有工作流无需迁移。

## 开发资料

- [使用说明](使用说明.md) · [AI 索引](XM卡片知识库/manifest.json) · [连线和参数](XM卡片知识库/docs/规则.md) · [验证边界](XM卡片知识库/reports/differences.json)
- [源码快照](XM源码/) · [启动器和扩展](XM工作流编辑器/启动器/) · [画布](XM工作流编辑器/mainapp/qml_canvas/) · [便携入口](portable/Entry.cs)
- .xm_analysis/decoded 仅包含知识库引用的源码快照。可直接阅读生成的卡片手册。重建知识库需原项目编译工具环境。部分旧测试引用本机路径。
- 源码快照没有独立的原版主程序构建入口。重新制作本版 ZIP 需要本版完整的 runtime 目录或受支持的原始运行环境。在仓库根目录运行下方命令，输出位置需为空。脚本使用当前仓库的窗口标题和便携入口，校验解压文件并调用启动器自检。原有 build_portable.py 仅作历史参考。

```powershell
py -3.11 -B portable/package.py "D:\XM原程序目录" "D:\XM发布"
```

[下载包 SHA-256 校验值](SHA256SUMS.txt)
