"""One bounded JSON message per same-user Qt local connection. No TCP or pickle."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import time

from PySide6.QtCore import QLockFile, QObject, QTimer
from PySide6.QtNetwork import QLocalServer, QLocalSocket


PROTOCOL = 1
LIMIT = 8 * 1024 * 1024
OFFLINE = "未连接 XM 编辑器，请启动或重启支持 MCP 的便携版。"


def address(root: Path) -> str:
    scope = os.path.normcase(str(root.resolve()))
    return "XM-control-" + hashlib.sha256(scope.encode("utf-8")).hexdigest()[:32]


def guard(root: Path) -> QLockFile:
    lock = QLockFile(str(root / ".xm-editor.lock"))
    lock.setStaleLockTime(0)
    return lock


def _encode(data: dict) -> bytes:
    body = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode() + b"\n"
    if len(body) > LIMIT:
        raise ValueError("消息超过 8 MiB，请缩小工作流或日志查询范围。")
    return body


def _decode(raw: bytes) -> dict:
    if len(raw) > LIMIT or not raw.endswith(b"\n"):
        raise ValueError("消息过大或不完整。")
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict) or data.get("protocol") != PROTOCOL:
        raise ValueError("编辑器与 MCP 的协议版本不匹配，请同时更新。")
    return data


def request(root: Path, method: str, *, timeout_ms=12000, **args) -> dict:
    """Blocking client used only in the separate stdio MCP process."""
    frame = _encode({"protocol": PROTOCOL, "method": method, "args": args})
    client = QLocalSocket()
    client.setReadBufferSize(LIMIT + 1)
    try:
        client.connectToServer(address(root))
        if not client.waitForConnected(800):
            raise ConnectionError(OFFLINE)
        if client.write(frame) != len(frame):
            raise ConnectionError("未能发送完整请求。")
        client.flush()
        deadline = time.monotonic() + timeout_ms / 1000
        while not client.canReadLine():
            remaining = int((deadline - time.monotonic()) * 1000)
            if client.bytesAvailable() > LIMIT:
                raise ValueError("响应过大。")
            if remaining <= 0 or (not client.waitForReadyRead(remaining) and not client.canReadLine()):
                raise TimeoutError("编辑器没有完整应答。请先查询画布或运行状态，勿直接重复写入或启动。")
        response = _decode(bytes(client.readLine()))
        if "error" in response:
            raise ValueError(response["error"])
        return response["result"]
    finally:
        client.abort()


class Listener(QObject):
    """Dispatch only on the Qt UI thread. Never wait on a client in that thread."""

    def __init__(self, root: Path, dispatch, parent):
        super().__init__(parent)
        self.dispatch = dispatch
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.UserAccessOption)
        self.server.setMaxPendingConnections(12)
        self.server.newConnection.connect(self._accept)
        self.clients = set()
        self.lock = guard(root)
        self.busy = False
        if not self.lock.tryLock(1000):
            raise RuntimeError("其他编辑器正在管理此工作流库。")
        name = address(root)
        if os.name != "nt":
            QLocalServer.removeServer(name)
        if not self.server.listen(name):
            self.lock.unlock()
            raise RuntimeError(self.server.errorString())

    def _accept(self):
        while self.server.hasPendingConnections():
            client = self.server.nextPendingConnection()
            if len(self.clients) >= 12:
                client.abort()
                client.deleteLater()
                continue
            self.clients.add(client)
            client.setReadBufferSize(LIMIT + 1)
            client.disconnected.connect(lambda c=client: self._release(c))
            client.readyRead.connect(lambda c=client: self._receive(c))
            timer = QTimer(client)
            timer.setSingleShot(True)
            timer.timeout.connect(client.abort)
            timer.start(15000)
            self._receive(client)

    def _release(self, client):
        self.clients.discard(client)
        client.deleteLater()

    def _receive(self, client):
        if client not in self.clients or client.property("handled"):
            return
        if client.bytesAvailable() > LIMIT:
            client.abort()
            return
        if not client.canReadLine():
            return
        client.setProperty("handled", True)
        try:
            data = _decode(bytes(client.readLine()))
            if self.busy:
                raise ValueError("编辑器正在处理其他操作。")
            if not isinstance(data.get("args"), dict):
                raise ValueError("缺少请求参数。")
            self.busy = True
            try:
                result = self.dispatch(data["method"], **data["args"])
            finally:
                self.busy = False
            response = _encode({"protocol": PROTOCOL, "result": result})
        except Exception as exc:
            response = _encode({"protocol": PROTOCOL, "error": str(exc)[:4096] or type(exc).__name__})
        if client in self.clients:
            client.write(response)
            client.disconnectFromServer()

    def close(self):
        self.server.close()
        for client in list(self.clients):
            client.abort()
        if self.lock.isLocked():
            self.lock.unlock()
