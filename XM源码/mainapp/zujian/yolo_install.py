"""Download a pinned Windows YOLO environment and publish it only after a probe."""
from __future__ import annotations

import errno
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import shutil
import stat
import tempfile
from http.client import HTTPException
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zipfile import BadZipFile, ZipFile

from mainapp.zujian import yolo_kit
from mainapp.zujian.lang_table import t as L


# Only the manifest shipped with this editor is trusted. The mirrors supply bytes.
MIRRORS = (
    ("GitHub", "https://github.com/XHPing0/yolo-training-kit/releases/download/"),
    ("Gitee", "https://gitee.com/xiaoming1129/yolo-training-kit/releases/download/"),
)
TORCH_MIRRORS = (
    ("PyTorch", "https://download.pytorch.org/whl/cu128/"),
    ("PyTorch CDN", "https://download-r2.pytorch.org/whl/cu128/"),
)
CUDA_WHEELS = (
    ("torch-2.11.0%2Bcu128-cp311-cp311-win_amd64.whl", 2753148611,
     "90ef0c2454e5296a9fb021ddd42252e4ce1abe2c0a4988a173ef90a6cded0bf5"),
    ("torchvision-0.26.0%2Bcu128-cp311-cp311-win_amd64.whl", 9313819,
     "d26091b15cd6e3c74c148d9b68c9a901ad6fb9b0f66fa3ea3ab09f04132a07d3"),
)
_HOSTS = {"github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com",
          "gitee.com", "foruda.gitee.com", "download.pytorch.org", "download-r2.pytorch.org"}
_BUFFER = 256 * 1024
_GIB = 1 << 30


class Cancelled(Exception):
    pass


def _manifest():
    return json.loads(Path(__file__).with_name("yolo_kit_manifest.json").read_text("utf-8"))


def _check_cancel(cancel):
    if cancel():
        raise Cancelled()


def _check_url(url):
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or parsed.hostname not in _HOSTS
            or parsed.username is not None or parsed.port not in (None, 443)):
        raise ValueError(L("yl_kit_unsafe_url"))


class _Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _download_file(out, remote, size, sha256, mirrors, progress, cancel):
    """Append one verified part. Never mix a corrupt part with the next attempt."""
    start = out.tell()
    errors = []
    for source, base in mirrors:
        _check_cancel(cancel)
        progress(0, source)
        url = base + remote
        out.seek(start)
        out.truncate()
        try:
            _check_url(url)
            req = Request(url, headers={"User-Agent": "XM-Workflow-YOLO/1.0", "Accept-Encoding": "identity"})
            with build_opener(_Redirect).open(req, timeout=15) as response:
                length = response.headers.get("Content-Length")
                if (response.status != 200 or (length is not None and int(length) != size)
                        or "text/html" in response.headers.get("Content-Type", "").lower()):
                    raise ValueError(L("yl_kit_bad_response"))
                checksum = hashlib.sha256()
                done = 0
                while True:
                    _check_cancel(cancel)
                    block = response.read(_BUFFER)
                    if not block:
                        break
                    done += len(block)
                    if done > size:
                        raise ValueError(L("yl_kit_bad_response"))
                    out.write(block)
                    checksum.update(block)
                    progress(done, source)
                if done != size or checksum.hexdigest() != sha256:
                    raise ValueError(L("yl_kit_hash_error"))
            return source
        except (OSError, HTTPException, ValueError) as exc:
            if isinstance(exc, OSError) and exc.errno in (errno.EACCES, errno.ENOSPC, errno.EROFS):
                raise
            errors.append(f"{source}: {str(exc)[:160]}")
    _check_cancel(cancel)
    raise RuntimeError(L("yl_kit_network_error").format(errors="\n".join(errors)))


def _download_kit(path, manifest, gitee_first, progress, cancel):
    mirrors = list(reversed(MIRRORS)) if gitee_first else list(MIRRORS)
    with path.open("xb") as out:
        for part in manifest["parts"]:
            offset = out.tell()
            used = _download_file(
                out, "v" + manifest["version"] + "/" + part["name"], part["size"], part["sha256"],
                mirrors, lambda done, src: progress("download", offset + done, manifest["size"], src), cancel)
            # After failover, don't wait for the same unreachable host on every part.
            if used != mirrors[0][0]:
                mirrors.reverse()
    _verify_archive(path, manifest, progress, cancel)


def _verify_archive(path, manifest, progress, cancel):
    checksum = hashlib.sha256()
    with path.open("rb") as f:
        while block := f.read(1 << 20):
            _check_cancel(cancel)
            checksum.update(block)
            progress("verify", f.tell(), manifest["size"], "")
    if path.stat().st_size != manifest["size"] or checksum.hexdigest() != manifest["sha256"]:
        raise ValueError(L("yl_kit_hash_error"))


def _join_local_parts(first, package, manifest, progress, cancel):
    # The Gitee attachments use the very same byte boundaries as the online installer.
    if first.name.lower() != manifest["parts"][0]["name"].lower():
        raise ValueError(L("yl_kit_missing_part").format(name=manifest["parts"][0]["name"]))
    with package.open("xb") as out:
        for part in manifest["parts"]:
            path = first.with_name(part["name"])
            if not path.is_file() or path.stat().st_size != part["size"]:
                raise ValueError(L("yl_kit_missing_part").format(name=path.name))
            with path.open("rb") as src:
                while block := src.read(_BUFFER):
                    _check_cancel(cancel)
                    out.write(block)
                    progress("join", out.tell(), manifest["size"], "")
    _verify_archive(package, manifest, progress, cancel)


def _space(folder, needed):
    # Leave room for the allocation overhead of many thousands of small files.
    needed += 192 * 1024 * 1024
    if shutil.disk_usage(folder).free < needed:
        raise OSError(L("yl_kit_space").format(gib=needed / _GIB))


def _safe_parts(info):
    name = info.filename.replace("\\", "/")
    parts = [p for p in name.rstrip("/").split("/") if p != "."]
    if (name.startswith("/") or stat.S_ISLNK(info.external_attr >> 16)
            or any(p in ("", "..") or p.endswith((" ", ".")) or ":" in p
                   or PureWindowsPath(p).is_reserved() for p in parts)):
        raise ValueError(L("yl_kit_unsafe_zip").format(name=name[:120]))
    return parts


def _extract(archive, root, progress, cancel, *, skip_cpu=False):
    """Extract into a new, private staging tree. Never follow links or overwrite files."""
    root.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive) as z:
        entries = z.infolist()
        total = sum(m.file_size for m in entries)
        _space(root, total)
        done = 0
        for info in entries:
            _check_cancel(cancel)
            parts = _safe_parts(info)
            if skip_cpu and parts[0] == "cpu":
                done += info.file_size
                continue
            target = root.joinpath(*parts)
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, target.open("xb") as dst:
                while block := src.read(_BUFFER):
                    _check_cancel(cancel)
                    dst.write(block)
                    done += len(block)
                    progress("extract", done, total, "")
        progress("extract", total, total, "")


def _add_cuda(work, root, progress, cancel):
    for name, size, digest in CUDA_WHEELS:
        whl = work / name
        with whl.open("xb") as out:
            _download_file(out, name, size, digest, TORCH_MIRRORS,
                           lambda n, source: progress("cuda", n, size, source), cancel)
        _extract(whl, root / "cuda", progress, cancel)
        whl.unlink()
    paths = root / "python311._pth"
    paths.write_text(paths.read_text("ascii").replace("\ncpu\n", "\ncuda\n"), encoding="ascii")
    marker = root / "xm-yolo-kit.json"
    meta = json.loads(marker.read_text("utf-8"))
    meta["backend"] = "cu128"
    marker.write_text(json.dumps(meta), encoding="utf-8")


def _kit_root(root):
    if (root / "python.exe").is_file() or (root / "python/python.exe").is_file():
        return root
    children = [d for d in root.iterdir() if d.is_dir() and yolo_kit.find_kit_python(str(d))]
    if len(children) == 1:
        return children[0]
    raise ValueError(L("yl_kit_need"))


def diagnosis(detail):
    key = {"no_python": "yl_kit_need", "no_torch": "yl_kit_no_torch",
           "no_ultralytics": "yl_kit_no_ultra", "timeout": "yl_kit_timeout",
           "probe_failed": "yl_kit_probe_failed"}.get(detail)
    return L(key) if key else (detail or L("yl_kit_probe_failed"))


def install(directory, *, archive=None, cuda=False, gitee_first=False,
            progress=lambda stage, done, total, source: None, cancel=lambda: False):
    """Return a verified kit and its final path. The UI owns settings persistence."""
    _check_cancel(cancel)
    if not directory or not Path(directory).is_dir():
        raise ValueError(L("yl_kit_pick_dest"))
    parent = Path(directory).resolve()
    target = parent / ("yolo_kit_cuda128" if cuda else "yolo_kit")
    if (parent / "xm-yolo-kit.json").is_file():
        raise FileExistsError(L("yl_kit_exists").format(path=parent))
    if os.path.lexists(target):
        raise FileExistsError(L("yl_kit_exists").format(path=target))
    manifest = _manifest()
    split = archive is not None and Path(archive).suffix == ".001"
    if archive is None or split or cuda:
        needed = manifest["size"] + manifest["unpacked"]
        _space(parent, needed + (7 * _GIB if cuda else 0))
    with tempfile.TemporaryDirectory(prefix=".xm-", dir=parent) as folder:
        work = Path(folder)
        if archive is None:
            package = work / "kit.zip"
            _download_kit(package, manifest, gitee_first, progress, cancel)
        elif split:
            package = work / "kit.zip"
            _join_local_parts(Path(archive), package, manifest, progress, cancel)
        else:
            package = Path(archive)
            if cuda or package.name.lower() == manifest["name"].lower():
                _verify_archive(package, manifest, progress, cancel)
        try:
            _extract(package, work / "kit", progress, cancel, skip_cpu=cuda)
        except BadZipFile as exc:
            raise ValueError(L("yl_kit_hash_error")) from exc
        root = _kit_root(work / "kit")
        if archive is None or split or cuda:
            for weight in ("yolo11n.pt", "yolo26n.pt"):
                if not (root / "weights" / weight).is_file():
                    raise ValueError(L("yl_kit_hash_error"))
        if cuda:
            _add_cuda(work, root, progress, cancel)
        progress("check", 0, 0, "")
        _check_cancel(cancel)
        result = yolo_kit.check_kit(str(root), should_cancel=cancel)
        _check_cancel(cancel)
        if not result.get("ok"):
            raise RuntimeError(diagnosis(result.get("detail")))
        if cuda and not result.get("cuda"):
            raise RuntimeError(L("yl_kit_no_cuda"))
        python = Path(result["python"]).relative_to(root)
        # Staging and target share a volume. A failed probe never touches existing settings.
        root.rename(target)
        return dict(result, path=str(target), python=str(target / python))
