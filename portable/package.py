"""Build a standalone XM application from this checkout. No binary resource edits."""
import argparse
import hashlib
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
UI = ROOT / "XM工作流编辑器"
APP = "XM_Workflow"
ENTRY = "XM工作流编辑器.exe"
PYTHON = "python-3.11.9-embed-amd64.zip"
PYTHON_HASH = "009d6bf7e3b2ddca3d784fa09f90fe54336d5b60f0e0f305c37f400bf83cfd3b"
# Only the non-application assets below are taken from the original release.
ASSETS_HASH = "5721be1557e2992c8bb4c36f0cb0917b8abfb0b7546b4555d9a74fa4e982b64f"
RUNTIME_HASH = "6e91a6876538bf4599e74bbaee44d18362c2f785cb398f49e6ee9be77d2044b1"
RUNTIME_220_HASH = "0daba8e4fb639053085747ea5ee9617df8eb612306b156f165bff982fa5ffc96"
RUNTIME_230_HASH = "8a70547b4c0b9b9178d56eecc43260c6b4a02037bdfe3fcbeda3fbac11865012"
RUNTIME_310_HASH = "2529ed955a644e58e9caeb69a70740a91008be1e0f3044a75eae5b24b60a49f2"
RUNTIME_300_HASH = "c4e0cf035976081b142cbbcc94483900a449c9495b7cb1da3cc505a4ff764a6d"
RUNTIME_321_HASH = "29bef6b3ee3cda699cb65bcfba4257e2cc85bb6be801230d05e875b7014cd932"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def assemble(assets, deps, target):
    if digest(assets) != ASSETS_HASH or digest(deps / PYTHON) != PYTHON_HASH:
        raise ValueError("资源包或 Python 嵌入包校验失败")
    if not (deps / "packages/PySide6/QtQuickWidgets.pyd").is_file():
        raise FileNotFoundError("请先将 portable/requirements.txt 安装到依赖目录的 packages 子目录")
    target.mkdir(parents=True, exist_ok=False)
    runtime = target / "runtime"
    with ZipFile(deps / PYTHON) as py:
        py.extractall(runtime)
    (runtime / "python311._pth").write_text(
        "python311.zip\n.\npackages\nmainapp/Lib/RapidOCR-3.4.5/python\n", encoding="ascii")
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", "*.log", "*.af", "*.ini", "*.jslz", "*.pfz",
                                    "bin", "*.obj", "*.pdb", "*.lib", "*.pyi", "*.exe")
    shutil.copytree(deps / "packages", runtime / "packages", ignore=ignore)
    with ZipFile(assets) as original:
        prefix = APP + "/runtime/"
        for file in original.namelist():
            if file.startswith((prefix + "icons/", prefix + "mainapp/Lib/")) and not file.endswith("/"):
                out = runtime / file[len(prefix):]
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(original.read(file))
    install_source(target)


def from_runtime(archive_path, target):
    """Reuse pinned Python, packages and non-application assets only."""
    if digest(archive_path) not in (RUNTIME_HASH,RUNTIME_220_HASH,RUNTIME_230_HASH,RUNTIME_300_HASH,
                                   RUNTIME_310_HASH,RUNTIME_321_HASH):
        raise ValueError("v2.0.0、v2.2.0、v2.3.0、v3.0.0、v3.1.0 或 v3.2.1 便携包 SHA-256 不匹配")
    target.mkdir(parents=True, exist_ok=False)
    prefix = APP + "/runtime/"
    with ZipFile(archive_path) as z:
        for entry in z.infolist():
            if not entry.filename.startswith(prefix) or entry.is_dir():
                continue
            name = entry.filename[len(prefix):]
            if (name.startswith(("icons/", "mainapp/Lib/", "packages/"))
                    or ("/" not in name and not name.endswith(".py"))):
                z.extract(entry, target.parent)
    install_source(target)


def install_source(target):
    runtime = target / "runtime"
    # Source modules and QML are kept together so __file__-relative resources resolve.
    for folder in ("mainapp", "diaoyong", "player"):
        src = ROOT / "XM源码" / folder
        for f in src.rglob("*"):
            if f.name in ("fusion_run_test.py", "fusion_graph_test.py"):
                continue
            illustration = f.parent == src / "xm_control" / "assets" and f.suffix in (".png", ".svg")
            if f.is_file() and (f.suffix in (".py", ".qml") or illustration or f.name == "yolo_kit_manifest.json"):
                out = runtime / folder / f.relative_to(src)
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, out)
    for script in ("hotkey_capture.py", "yolo_parallel.py"):
        shutil.copyfile(UI / "启动器" / script, runtime / script)
    for script in ("xm_app.py", "startup_test.py"):
        shutil.copyfile(HERE / script, runtime / script)
    icon = UI / "icons/软件图标.ico"
    compiler = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    subprocess.run([str(compiler), "/nologo", "/target:winexe", "/platform:x64", "/optimize+",
                    "/codepage:65001", "/reference:System.Windows.Forms.dll", "/win32icon:" + str(icon),
                    "/out:" + str(target / ENTRY), str(HERE / "Entry.cs")], check=True)
    speech = compiler.parent / "WPF/System.Speech.dll"
    if speech.is_file():
        subprocess.run([str(compiler), "/nologo", "/target:exe", "/platform:x64", "/optimize+",
                        "/codepage:65001", "/reference:" + str(speech), "/out:" + str(runtime / "XMSpeech.exe"),
                        str(HERE / "XMSpeech.cs")], check=True)


def test(target):
    result = subprocess.run([str(target / ENTRY), "--self-test"], cwd=target.parent, timeout=70)
    log = target / "runtime/XM自检日志.txt"
    details = log.read_text(encoding="utf-8") if log.is_file() else "缺少启动自检日志"
    print(details.strip(), flush=True)
    if result.returncode or "COMPLETED" not in details:
        raise RuntimeError(f"XM 启动自检未通过 ({result.returncode})")


def archive(target, output):
    files = [f for f in target.rglob("*") if f.is_file() and
             f.name not in {"XM自检日志.txt", "XM启动日志.txt"} and "__pycache__" not in f.parts]
    with tempfile.TemporaryDirectory(dir=output.parent) as scratch:
        scratch = Path(scratch)
        packed = scratch / output.name
        with ZipFile(packed, "x", ZIP_DEFLATED, compresslevel=1) as z:
            for f in sorted(files):
                z.write(f, APP + "/" + f.relative_to(target).as_posix())
        with ZipFile(packed) as z:
            if len(z.namelist()) != len({k.lower() for k in z.namelist()}):
                raise ValueError("重复的 Windows 文件名")
            # extractall also checks each entry's CRC.
            z.extractall(scratch / "中文 解压验证")
        extracted = scratch / "中文 解压验证" / APP
        test(extracted)
        packed.rename(output)
    print(output, len(files), digest(output), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("assets", type=Path, help="v3.2.1、v3.1.0、v3.0.0、v2.3.0、v2.2.0、v2.0.0 便携包或 v1.0.0 原始 XM.zip")
    ap.add_argument("dependencies", nargs="?", type=Path, help="使用 v1.0.0 时提供嵌入式 Python ZIP 和 packages 的父目录")
    ap.add_argument("output", type=Path, help="新输出目录")
    args = ap.parse_args()
    base = args.output.resolve()
    base.mkdir(parents=True, exist_ok=False)
    target = base / APP
    if args.dependencies:
        assemble(args.assets.resolve(), args.dependencies.resolve(), target)
    else:
        from_runtime(args.assets.resolve(), target)
    test(target)
    version = (HERE / "Entry.cs").read_text(encoding="utf-8").split('AssemblyInformationalVersion("')[1].split('"')[0]
    output = base / f"XM-Workflow-v{version}.zip"
    archive(target, output)
    (base / "SHA256SUMS.txt").write_text(f"{digest(output)}  {output.name}\n", encoding="utf-8")


if __name__ == "__main__":
    main()

