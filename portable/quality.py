"""Static footprint and release checks. Reads source without importing the editor."""
import argparse
import ast
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import runpy
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "XM源码"
KB = ROOT / "XM卡片知识库"
BASE = ROOT / "portable/baseline.json"


def require(test, message):
    if not test:
        raise ValueError(message)


def contract():
    tools = runpy.run_path(str(ROOT / "xm_mcp/toolset.py"))
    cards = {}
    for path in (KB / "cards").glob("*.json"):
        fields = json.loads(path.read_text("utf8"))["fields"]
        cards[path.stem] = sorted(fields)
    return {"tools": sorted(tools["TOOL_NAMES"]), "fields": cards}


def footprint():
    files = []
    for path in SRC.rglob("*.py"):
        raw = path.read_bytes()
        tree = ast.parse(raw, filename=str(path))
        silent = sum(isinstance(t, ast.ExceptHandler) and isinstance(t.type, ast.Name)
                     and t.type.id == "Exception" and len(t.body) == 1 and isinstance(t.body[0], ast.Pass)
                     for t in ast.walk(tree))
        files.append(dict(path=path.relative_to(SRC).as_posix(), lines=len(raw.splitlines()), silent=silent))
    return dict(files=len(files), lines=sum(f["lines"] for f in files),
                silent=sum(f["silent"] for f in files),
                largest=sorted(files, key=lambda row: -row["lines"])[:8])


def verify_zip(path, version, source):
    prefix = "XM-Workflow-MCP-v" + version + "/" if source else "XM_Workflow/"
    with ZipFile(path) as archive:
        names = archive.namelist()
        require(len({n.casefold() for n in names}) == len(names), "存在重复文件")
        require(archive.testzip() is None, "压缩包校验失败")
        for name in names:
            item = PurePosixPath(name)
            require(name.startswith(prefix) and not set(item.parts) & {"..", "__pycache__", ".git", ".xm-mcp-venv"}
                    and "\\" not in name and ":" not in name and item.suffix.lower() not in
                    {".af", ".jslz", ".pfz", ".log", ".pyc", ".key", ".pem", ".env", ".xmr"},
                    f"非发布文件 {item}")
            require(".xm_analysis" not in item.parts, name)
            require("diaoyong" not in item.parts and item.name not in
                    {"point_consume.py", "auth_client.py", "server_config.py"}, name)
        if source:
            for name in names:
                if name.endswith("/"):
                    continue
                file = ROOT / name[len(prefix):]
                require(file.is_file() and archive.read(name) == file.read_bytes(), f"源码不同 {file}")
            for required in ("install_mcp.py", "xm_mcp/server.py", "XM卡片知识库/reports/coverage.json"):
                require(prefix+required in names, required)
        else:
            runtime = prefix + "runtime/"
            for name in ("XM工作流编辑器.exe", "runtime/python.exe", "runtime/xm_app.py"):
                require(prefix+name in names, name)
            for file in SRC.rglob("*"):
                if file.name in {"fusion_graph_test.py", "fusion_run_test.py"}:
                    continue
                if (file.suffix in {".py", ".qml"} or file.name == "yolo_kit_manifest.json"
                        or file.parent.name == "assets" and file.suffix in {".svg", ".png"}):
                    require(archive.read(runtime+file.relative_to(SRC).as_posix()) == file.read_bytes(), str(file))
            for name in ("xm_app.py", "startup_test.py"):
                require(archive.read(runtime+name) == (ROOT/"portable"/name).read_bytes(), name)
        print("Verified", path.name, len(names), "entries")


def check():
    old = json.loads(BASE.read_text("utf8"))
    version = runpy.run_path(str(ROOT/"xm_mcp/toolset.py"))["VERSION"]
    require(runpy.run_path(str(SRC/"mainapp/version.py"))["APP_VERSION"] == version, "本地版本不一致")
    for retired in (ROOT/".xm_analysis"/"decoded", SRC/"diaoyong", SRC/"mainapp/zujian/point_consume.py"):
        require(not retired.exists(), f"存在已退役的目录或模块 {retired.name}")
    require(re.fullmatch(r"\d+\.\d+\.\d+", version), "版本号格式错误")
    require(f'AssemblyInformationalVersion("{version}")' in (ROOT/"portable/Entry.cs").read_text("utf8"),
            "启动器版本与 MCP 不一致")
    now = contract()
    require(set(old["tools"]) <= set(now["tools"]), "MCP 工具丢失")
    for key, fields in old["fields"].items():
        require(set(fields) <= set(now["fields"][key]), "字段丢失 " + key)
    report = footprint()
    require(report["silent"] <= old["metrics"]["silent"], "静默吞错数量增加")
    for name, digest in json.loads((KB/"reports/coverage.json").read_text("utf8"))["sources"].items():
        require(hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == digest, f"请重建知识库 {name}")
    print(json.dumps(dict(version=version, tools=len(now["tools"]), cards=len(now["fields"]), **report),
                     ensure_ascii=False))
    return version


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--desktop", type=Path)
    cli.add_argument("--mcp", type=Path)
    args = cli.parse_args()
    version = check()
    if args.desktop:
        verify_zip(args.desktop, version, False)
    if args.mcp:
        verify_zip(args.mcp, version, True)
