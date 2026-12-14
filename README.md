# AF 工作流编辑器 1.5.8 · Windows 便携版

**[下载免登录主包](https://github.com/XHPing0/AF-Workflow/releases/download/v1.5.8/AF-1.5.8-Portable-win64.zip)**　·　[全部下载与校验文件](https://github.com/XHPing0/AF-Workflow/releases/tag/v1.5.8)　·　[卡片知识库](AF卡片知识库/README.md)

## 下载后直接使用

1. 用有仓库访问权限的 GitHub 账号打开上方链接，下载 Portable 主包。网页上的 Code → Download ZIP 只含开发文件。
2. 在 Windows 10 或 11 64 位系统上把主包完整解压到可写目录，例如 D:\AF。
3. 进入 AF-Portable 文件夹，双击 **AF工作流编辑器_免登录.exe**。保留旁边的原始引擎、运行库和所有子目录。直接打开 AF工作流编辑器.exe 会进入原版入口。

基本编辑、OCR、颜色识别和现有扩展使用主包自带运行库。没有随包备份个人工作流、设置、已训练模型或账号。专用输入设备、驱动和 GPU 取决于目标电脑。

## 可选套件

所有压缩包都包含相同的顶层目录 AF-Portable。将所需 ZIP **解压到同一个父目录**，合并 AF-Portable，避免多嵌套一层。可用 PowerShell 的 Get-FileHash -Algorithm SHA256 对照 [SHA256SUMS.txt](SHA256SUMS.txt)。

|下载|用途|解压后核对|
|---|---|---|
|[Portable](https://github.com/XHPing0/AF-Workflow/releases/download/v1.5.8/AF-1.5.8-Portable-win64.zip)|必需，当前编辑器及扩展|AF-Portable/AF工作流编辑器_免登录.exe|
|[Compiler](https://github.com/XHPing0/AF-Workflow/releases/download/v1.5.8/AF-1.5.8-Compiler-win64.zip)|可选，工作流打包成 EXE|AF-Portable/yolo/compile_env/python/python.exe|
|[YOLO-A](https://github.com/XHPing0/AF-Workflow/releases/download/v1.5.8/AF-1.5.8-YOLO-A-win64.zip) 和 [YOLO-B](https://github.com/XHPing0/AF-Workflow/releases/download/v1.5.8/AF-1.5.8-YOLO-B-win64.zip)|可选，训练时两份都需要，分别解压|AF-Portable/yolo/yolo_kit/python.exe 和 Lib/site-packages/torch/lib|

## 源码和使用资料

- [使用说明](免登录使用说明.md) 包括时间转换、断点调试、撤销和连线等扩展。
- [编辑器与执行引擎源码快照](AF免登录源码/) 保留当前本地版本。缺少独立的原始主程序构建入口，无法仅从源码还原完整发行版。
- [启动器源码和补充模块](AF工作流编辑器/免登录启动器/) 和 [画布](AF工作流编辑器/mainapp/qml_canvas/) 与这次的便携版对应。旧版测试可能引用原机器路径，运行前请核对。
- [AI 索引](AF卡片知识库/manifest.json) · [场景手册](AF卡片知识库/docs/场景.md) · [规则](AF卡片知识库/docs/规则.md) · [验证范围](AF卡片知识库/reports/differences.json)
- .af_analysis/decoded 仅保留知识库引用的源码文件。知识库可离线阅读。如需复验，将 Compiler 中的 yolo 目录放到仓库根目录，安装 Python 3.11 后在 AF卡片知识库 内运行 py -3.11 -B tools/run.py --verify。
- [原便携打包脚本](build_portable.py) 依赖本机完整发行目录和两套工具环境，仅作历史维护参考。

当前版本来自本地免登录版快照。已核对主包解压后的逐文件 SHA-256 和套件 ZIP 的完整性。目标设备的驱动及实际启动需视系统环境而定。
