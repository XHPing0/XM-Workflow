"""Native .af documents. Disk writes are versioned and serialized with the editor."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path, PureWindowsPath
import re
import stat
from tempfile import NamedTemporaryFile

from PySide6.QtCore import QLockFile

from mainapp.ui import MainWindow


def validate_name(name: str):
    if (not isinstance(name, str) or not name or name != name.strip() or name.endswith(".")
            or re.search(r'[<>:"/\\|?*\x00-\x1f]', name) or PureWindowsPath(name).is_reserved()
            or name.casefold() in {"_temp", "yolo训练", "寻路预设", "conin$", "conout$"}
            or name.casefold().endswith(".af")):
        raise ValueError("请提供有效且非保留的工作流名称，不含路径、首尾空白或 .af 后缀。")


def _regular(path: Path, *, folder=False) -> bool:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    if (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or not (stat.S_ISDIR if folder else stat.S_ISREG)(info.st_mode)):
        raise ValueError(f"拒绝链接或类型不符的路径「{path.name}」。")
    return True


def _folder(root: Path, name: str) -> Path:
    validate_name(name)
    folder = root / name
    if not _regular(root, folder=True) or not _regular(folder, folder=True):
        raise FileNotFoundError(f"工作流「{name}」不存在。")
    if folder.resolve().name != name:
        raise ValueError("请使用列表中的完整工作流名称（含大小写）。")
    return folder


def locate(root: Path, name: str) -> Path:
    folder = _folder(root, name)
    for path in (folder / f"{name}.af", folder / "workflow.af", folder / "workflow.json"):
        if _regular(path):
            return path
    matches = [p for p in folder.iterdir() if p.suffix.lower() == ".af" and _regular(p)]
    if len(matches) > 1:
        raise ValueError("存在多份 .af 且没有同名文件，请先在 XM 中另存。")
    if not matches:
        raise FileNotFoundError(f"未找到工作流「{name}」的文件。")
    return matches[0]


def list_documents(root: Path, query: str = "") -> list[dict]:
    if not _regular(root, folder=True):
        return []
    result = []
    for folder in sorted(root.iterdir(), key=lambda p: p.name.casefold()):
        if query.casefold() not in folder.name.casefold():
            continue
        try:
            path = locate(root, folder.name)
            info = path.stat()
        except (OSError, ValueError):
            continue
        result.append({"name": folder.name, "bytes": info.st_size, "modified_ns": info.st_mtime_ns,
                       "format": path.suffix.lower(), "canonical": path.name == folder.name + ".af"})
    return result


def fingerprint(graph: dict) -> str:
    raw = json.dumps(graph, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return sha256(raw.encode()).hexdigest()


def decode(raw: bytes, legacy_json=False) -> dict:
    graph = json.loads(raw.decode("utf-8-sig")) if legacy_json else MainWindow.decode_workflow(raw)
    if not isinstance(graph, dict) or not all(isinstance(graph.get(k), list) for k in ("nodes", "edges")):
        raise ValueError("工作流缺少 nodes 或 edges。")
    fingerprint(graph)  # Also reject non-finite values.
    return graph


@dataclass(frozen=True)
class Document:
    name: str
    path: Path
    raw: bytes
    graph: dict

    @property
    def revision(self) -> str:
        return sha256(self.raw).hexdigest()

    @property
    def canonical(self) -> bool:
        return self.path.name == self.name + ".af"

    def check(self, revision: str):
        if self.revision != revision:
            raise ValueError("文件版本已变化，请重新读取工作流并核对修改。")


def read(root: Path, name: str, revision: str | None = None) -> Document:
    path = locate(root, name)
    raw = path.read_bytes()
    doc = Document(name, path, raw, decode(raw, path.suffix.lower() == ".json"))
    if revision is not None:
        doc.check(revision)
    return doc


def _versions(root: Path, name: str) -> Path:
    return _folder(root, name) / ".xm-history"


def history(root: Path, name: str) -> list[dict]:
    folder = _versions(root, name)
    if not _regular(folder, folder=True):
        return []
    result = []
    for path in folder.iterdir():
        if re.fullmatch(r"[0-9a-f]{64}\.bak", path.name) and _regular(path):
            info = path.stat()
            result.append({"revision": path.stem, "bytes": info.st_size, "backup_ns": info.st_mtime_ns})
    return sorted(result, key=lambda item: item["backup_ns"], reverse=True)


def backup_bytes(root: Path, name: str, revision: str) -> bytes:
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{64}", revision):
        raise ValueError("无效的备份版本。")
    folder = _versions(root, name)
    path = folder / (revision + ".bak")
    if not _regular(folder, folder=True) or not _regular(path):
        raise ValueError("未找到指定备份。")
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != revision:
        raise ValueError("备份校验失败，已拒绝还原。")
    return raw


@contextmanager
def staged(folder: Path, raw: bytes):
    with NamedTemporaryFile(dir=folder, suffix=".tmp", delete=False) as stream:
        path = Path(stream.name)
        try:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            path.unlink(missing_ok=True)
            raise
    try:
        if path.read_bytes() != raw:
            raise OSError("临时文件回读不一致。")
        yield path
    finally:
        path.unlink(missing_ok=True)


def save_new_canvas(root: Path, name: str, graph: dict) -> dict:
    """XM already reserves a folder for a new, never-saved canvas."""
    folder = _folder(root, name)
    try:
        locate(root, name)
    except FileNotFoundError:
        pass
    else:
        raise ValueError("同名文件已经存在，请重新读取版本。")
    raw = MainWindow.encode_workflow(graph, encrypt=True)
    if fingerprint(decode(raw)) != fingerprint(graph):
        raise ValueError("工作流编码回读不一致。")
    target = folder / (name + ".af")
    with staged(folder, raw) as tmp:
        if os.name == "nt":
            tmp.rename(target)  # Fails if another program just created the document.
        else:
            os.link(tmp, target)
    updated = read(root, name, sha256(raw).hexdigest())
    return {"name": name, "saved": True, "verified": True, "revision": updated.revision,
            "file": str(updated.path)}


def commit(root: Path, name: str, revision: str, graph: dict, *, restore: str = "") -> dict:
    """Write only the named document. A restore uses the exact original bytes."""
    folder = _folder(root, name)
    lock = QLockFile(str(folder / ".xm-write.lock"))
    if not lock.tryLock(0):
        raise ValueError("工作流正在保存，请稍后重试。")
    try:
        doc = read(root, name, revision)
        if not doc.canonical:
            raise ValueError("旧版或异名工作流请先在 XM 中另存为同名 .af。")
        raw = backup_bytes(root, name, restore) if restore else MainWindow.encode_workflow(graph, encrypt=True)
        if fingerprint(decode(raw)) != fingerprint(graph):
            raise ValueError("工作流编码回读不一致。")
        if (restore and raw == doc.raw) or (not restore and fingerprint(doc.graph) == fingerprint(graph)):
            return {"name": name, "saved": False, "revision": revision, "unchanged": True}
        versions = _versions(root, name)
        if not _regular(versions, folder=True):
            versions.mkdir()
        backup = versions / (revision + ".bak")
        if not _regular(backup):
            with staged(versions, doc.raw) as tmp:
                tmp.rename(backup)
        if backup_bytes(root, name, revision) != doc.raw:
            raise ValueError("旧版本备份失败。")
        with staged(folder, raw) as tmp:
            # Check again after encoding and flushing, immediately before the atomic replace.
            if locate(root, name) != doc.path or doc.path.read_bytes() != doc.raw:
                raise ValueError("保存期间检测到外部修改，已取消写入。")
            os.replace(tmp, doc.path)
        updated = read(root, name, sha256(raw).hexdigest())
        return {"name": name, "saved": True, "verified": True, "revision": updated.revision,
                "backup_revision": revision, "file": str(updated.path)}
    finally:
        lock.unlock()
