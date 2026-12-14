"""Install XM MCP from this checkout and verify it before registering with Codex."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig


ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".xm-mcp-venv"
PYTHON = ENV / "Scripts" / "python.exe"
SERVER = ROOT / "xm_mcp" / "server.py"
NAME = "xm-workflow"
ARGS = ["-I", "-B", "-X", "utf8", str(SERVER)]


def registered(codex):
    result = subprocess.run([codex, "mcp", "get", NAME, "--json"], capture_output=True)
    if result.returncode:
        return False
    entry = json.loads(result.stdout)
    transport = entry["transport"]
    return (entry["enabled"] and transport["type"] == "stdio"
            and transport["command"] == str(PYTHON) and transport["args"] == ARGS)


def main():
    parser = argparse.ArgumentParser(description="安装并验证 XM 工作流 MCP 服务")
    parser.add_argument("--no-register", action="store_true", help="仅安装和自检，输出其他客户端的配置")
    options = parser.parse_args()
    if sysconfig.get_platform() != "win-amd64" or sys.version_info[:2] != (3, 11):
        parser.error("请使用 Windows x64 版 Python 3.11 运行此脚本。")
    codex = shutil.which("codex")
    if not options.no_register and not codex:
        parser.error("找不到 codex 命令。请安装 Codex CLI，或使用 --no-register。")
    for path in (SERVER, ROOT / "XM源码/mainapp/ui.py", ROOT / "XM卡片知识库/manifest.json"):
        if not path.is_file():
            parser.error(f"缺少 {path.name}，请下载完整仓库源码。")

    print("正在准备 XM MCP 独立环境…", file=sys.stderr)
    if not PYTHON.is_file():
        subprocess.run([sys.executable, "-I", "-m", "venv", ENV], check=True)
    subprocess.run([PYTHON, "-I", "-m", "pip", "install", "--disable-pip-version-check",
                    "--quiet", "-r", ROOT / "xm_mcp/requirements.txt"], check=True)

    print("正在检查服务入口、43 个工具、白盒规则和隔离画布，测试文件仅写入临时目录…", file=sys.stderr)
    subprocess.run([PYTHON, "-E", "-s", "-B", "-X", "utf8", "-m", "unittest",
                    "xm_mcp.test_stdio", "xm_mcp.test_editing", "xm_mcp.test_debug", "xm_mcp.test_live",
                    "xm_mcp.test_vision.GuardTests", "xm_mcp.test_whitebox", "xm_mcp.test_knowledge"],
                   cwd=ROOT, check=True, timeout=180)
    if options.no_register:
        entry = {"command": str(PYTHON), "args": ARGS}
        print(json.dumps({"mcpServers": {NAME: entry}}, indent=2, ensure_ascii=False))
        return

    if not registered(codex):
        subprocess.run([codex, "mcp", "add", NAME, "--", PYTHON, *ARGS], check=True)
        if not registered(codex):
            sys.exit("Codex 注册校验失败，请运行 codex mcp get xm-workflow 检查路径。")
    print("xm-workflow 安装成功，43 个工具自检通过。请新开 Codex 对话。")


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"XM MCP 安装失败，请检查上方报错后重新运行。\n{exc}")
