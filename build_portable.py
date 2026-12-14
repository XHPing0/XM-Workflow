"""Build and extract-check the complete Windows portable distribution."""
from pathlib import Path
import ast
import hashlib
import json
import os
import tempfile
import time
import zipfile


ROOT = Path(__file__).resolve().parent
APP = ROOT / "XM工作流编辑器"
NAME = "XM工作流编辑器_便携版_v1.5.8"
PREFIX = "XM便携版"
README = """XM工作流编辑器 v1.5.8 便携版

1. 将整个压缩包解压到有写入权限的文件夹，再打开 XM便携版 文件夹。
2. 双击 XM启动器.exe。无需安装 Python、Qt 或原版程序。
3. 不要在压缩包内直接运行，不要单独复制 EXE；请保留整个文件夹。
4. 已包含 YOLO 训练套件、预训练权重、EXE 编译环境和离线编译器。
   这两个套件的路径会自动指向当前文件夹下的 yolo，移动整个文件夹后仍可使用。
5. 适用于 Windows 10/11 64 位。解压及后续训练、打包需要足够磁盘空间。
6. HID、罗技、Interception 等驱动需要在目标电脑按需安装；GPU 加速取决于显卡及驱动。
7. 软件设置及工作流沿用原程序的保存位置。本包不包含本机账号、个人设置、工作流或训练数据。
8. 启动失败时查看 XM启动日志.txt。安全软件拦截启动器访问编辑器进程时也会启动失败。
9. XM引擎.exe 是原始引擎，会进入原版登录界面；日常使用请打开 XM启动器.exe。

目录中的运行库、mainapp、启动器、yolo 文件夹都需要保留。
完整功能和已有修复说明见 使用说明.md。
"""


def check_portable_settings():
    tree = ast.parse((APP / "启动器/offline_start.py").read_text(encoding="utf-8-sig"))
    function = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)
                    and n.name == "load_portable_settings")
    module = ast.Module(body=[function], type_ignores=[])
    baseline = {"other": 123, "编译环境路径": "existing"}
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        scope = {"original_load_settings": lambda: dict(baseline), "portable_root": root}
        exec(compile(module, "portable-settings-test", "exec"), scope)
        load = scope["load_portable_settings"]
        assert load() == baseline
        for folder in ("first", "moved"):
            scope["portable_root"] = root / folder
            for executable in ("compile_env/python/python.exe", "yolo_kit/python.exe"):
                target = scope["portable_root"] / executable
                target.parent.mkdir(parents=True, exist_ok=True)
                target.touch()
            settings = load()
            assert settings["other"] == 123
            assert settings["编译环境路径"] == str(scope["portable_root"] / "compile_env")
            assert settings["YOLO套件路径"] == str(scope["portable_root"] / "yolo_kit")
        assert baseline == {"other": 123, "编译环境路径": "existing"}


def main():
    check_portable_settings()
    output = ROOT / "dist"
    output.mkdir(exist_ok=True)
    archive = output / (NAME + ".zip")
    partial = output / (NAME + ".partial.zip")
    if archive.exists() or partial.exists():
        raise FileExistsError("Output already exists; preserve or rename it before rebuilding")
    files = []
    for source, prefix in ((APP, ""), (ROOT / "yolo/compile_env", "yolo/compile_env"),
                           (ROOT / "yolo/yolo_kit", "yolo/yolo_kit")):
        for base, directories, names in os.walk(source):
            for name in sorted(names):
                path = Path(base) / name
                relative = path.relative_to(source)
                if source == APP:
                    if relative.parts[0] == "启动器" and (
                        len(relative.parts) != 2 or path.suffix != ".py" or name.startswith("test_")):
                        continue
                    if len(relative.parts) == 1 and (
                        name.startswith("unins") or name in ("README.txt", "build_info.txt", "XM启动日志.txt")):
                        continue
                files.append((path, (Path(PREFIX) / prefix / relative).as_posix()))
    assert len({name for _, name in files}) == len(files)
    size = sum(path.stat().st_size for path, _ in files)
    print(json.dumps({"files": len(files), "uncompressed_bytes": size}), flush=True)
    last = time.monotonic()
    with zipfile.ZipFile(partial, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as bundle:
        for index, (path, name) in enumerate(files, 1):
            bundle.write(path, name)
            if time.monotonic() - last > 15:
                print(f"Compressed {index}/{len(files)}", flush=True)
                last = time.monotonic()
        bundle.writestr(PREFIX + "/使用说明.txt", README.encode("utf-8-sig"))
        bundle.write(ROOT / "使用说明.md", PREFIX + "/使用说明.md")
    check = ROOT / ".xm_analysis" / ("portable_" + time.strftime("%Y%m%d_%H%M%S"))
    check.mkdir()
    print("Extracting archive and checking every entry CRC", flush=True)
    with zipfile.ZipFile(partial) as bundle:
        assert len(bundle.namelist()) == len(files) + 2
        for entry in bundle.infolist():
            assert not Path(entry.filename).is_absolute() and ".." not in Path(entry.filename).parts
        bundle.extractall(check)
    extracted = check / PREFIX
    for path, name in files:
        assert (check / name).stat().st_size == path.stat().st_size, name
    partial.rename(archive)
    digest = hashlib.file_digest(archive.open("rb"), "sha256").hexdigest()
    (output / (NAME + ".sha256.txt")).write_text(digest + "  " + archive.name + "\n", encoding="utf-8")
    result = {"archive": str(archive), "archive_bytes": archive.stat().st_size,
              "uncompressed_bytes": size, "files": len(files) + 2, "sha256": digest,
              "extracted": str(extracted), "crc_and_sizes_ok": True, "portable_paths_test": True}
    (output / "portable_build_result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
