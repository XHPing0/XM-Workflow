"""Bounded, observational workflow tracing for the bundled AF editor."""
from __future__ import annotations

import contextvars
import functools
import itertools
import json
import threading
import time
import traceback
from collections import OrderedDict
from collections.abc import Mapping
from contextlib import nullcontext
from dataclasses import fields, is_dataclass, replace
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QSortFilterProxyModel, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QImage, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDialog, QDockWidget, QFileDialog,
    QFrame, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox, QPlainTextEdit, QScrollArea,
    QPushButton, QSplitter, QTableView, QToolBar, QToolButton, QVBoxLayout, QWidget,
)

LIMIT = 5000
DETAIL_LIMIT = 16 * 1024
IMAGE_LIMIT = 128 * 1024 * 1024
_CURRENT = contextvars.ContextVar("af_debug_execution", default=None)
_CAPTURE = contextvars.ContextVar("af_debug_capture", default=None)
_HOOKED = False
_IMAGE_HOOKS = []


def safe_value(value, depth=0):
    """Copy small structured values, never pixels, binary buffers or live objects."""
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        return value if len(value) <= 4096 else value[:4096] + "…[已截断]"
    if isinstance(value, (bytes, bytearray, memoryview)):
        return "[二进制内容已省略]"
    if depth >= 6:
        return "[嵌套内容已截断]"
    if isinstance(value, Mapping):
        result = {str(k)[:160]: safe_value(v, depth + 1)
                  for k, v in itertools.islice(value.items(), 64)}
        if len(value) > 64:
            result["已截断"] = "仅显示前 64 个字段"
        return result
    if isinstance(value, (list, tuple, set, frozenset)):
        result = [safe_value(v, depth + 1) for v in itertools.islice(iter(value), 64)]
        if len(value) > 64:
            result.append("[其余内容已截断]")
        return result
    if type(value).__name__ == "ParameterPacket":
        return {"字段": safe_value(value.fields, depth + 1),
                "元数据": safe_value(value.metadata, depth + 1)}
    if is_dataclass(value) and not isinstance(value, type):
        return {f.name: safe_value(getattr(value, f.name), depth + 1)
                for f in fields(value)}
    if isinstance(value, Path):
        return str(value)
    return "[" + type(value).__name__ + ": 非结构内容已省略]"


def bounded_details(data):
    text = json.dumps(safe_value(data), ensure_ascii=False, indent=2)
    raw = text.encode("utf-8")
    if len(raw) <= DETAIL_LIMIT:
        return text
    suffix = "\n…[详情超过 16KiB，已截断]"
    return raw[:DETAIL_LIMIT - len(suffix.encode("utf-8"))].decode("utf-8", "ignore") + suffix


def outcome_data(outcome):
    if outcome is None:
        return {}
    try:
        result = dict(getattr(outcome, "details", {}) or {})
        for key in ("matched", "skipped", "control_ports", "packet", "packets"):
            if hasattr(outcome, key):
                result[key] = getattr(outcome, key)
        return result
    except Exception as exc:
        return {"message": "调试结果读取失败：" + str(exc)}


def result_status(data):
    if data.get("cancelled"):
        return "取消"
    if data.get("error"):
        return "错误"
    if data.get("skipped"):
        return "跳过"
    if data.get("matched") is not None:
        return "命中" if data["matched"] else "未命中"
    return "完成"


def summarize(data):
    parts = []
    if "text" in data:
        parts.append("识别原文=" + json.dumps(str(data["text"]), ensure_ascii=False))
    for key, label in (("matched_image_name", "图片"), ("matched_image_score", "分数"),
                       ("matched_image_threshold", "阈值"), ("screen_point", "坐标"),
                       ("matched_result_center", "识别中心"),
                       ("reason", "原因"), ("error", "错误"), ("message", "说明")):
        if key in data:
            parts.append(f"{label}={safe_value(data[key])}")
    if data.get("control_ports"):
        parts.append("输出=" + "/".join(data["control_ports"]))
    if data.get("skipped"):
        parts.append("本次动作未执行")
    if "time_conversion" in data:
        converted = data["time_conversion"] or {}
        parts.append("时间转换=" + str(converted.get("normalized") or converted.get("error") or "无有效输入"))
        parts.append("备用延迟" if data.get("used_fallback") else "动态延迟")
        parts.append("等待=" + str(data.get("milliseconds", 0)) + "ms")
        if data.get("target_time"):
            parts.append("目标=" + str(data["target_time"]))
    return "；".join(parts)[:320]


def request_summary(params):
    return "；".join(f"{key}={safe_value(params[key])}" for key in
        ("按键", "执行方式", "移动坐标", "时长", "识别文本", "判断模式", "系统操作") if key in params)[:160]


def compile_issue_text(issue, node=None):
    port = getattr(issue, 'port_name', None) or '参数'
    messages = {
        'missing_param_edge': f'已启用传入参数，但“{port}”口没有参数连线',
        'unreachable_node': '流程不可达，请检查从启停到该卡片的流程连线；参数线不会启动流程卡片',
        'isolated_node': '卡片没有连线，本次不会执行',
    }
    message = messages.get(getattr(issue, 'code', ''), str(getattr(issue, 'message', issue)))
    label = getattr(node, 'card_id', '') or getattr(issue, 'node_id', '')
    return (f'卡片 {label}：' if label else '') + message


class TraceStore:
    def __init__(self, limit=LIMIT, image_limit=IMAGE_LIMIT):
        self.limit = limit
        self.lock = threading.RLock()
        self.rows = OrderedDict()
        self.ids = itertools.count(1)
        self.revision = 0
        self.evicted = 0
        self.failures = 0
        self.image_limit = image_limit
        self.images = OrderedDict()
        self.image_bytes = 0
        self.images_evicted = 0

    def begin(self, workflow, session, node=None, phase="流程", params=None):
        try:
            nid = str(getattr(node, "node_id", "") or "")
            row = dict(timestamp=time.time(), started=time.perf_counter(),
                       workflow=str(workflow), session=str(session), node=nid,
                       card=str(getattr(node, "card_id", "") or "—"),
                       name=str(getattr(node, "display_name", "") or getattr(node, "_display_name", "") or ""),
                       type=str(getattr(node, "node_type", "") or getattr(getattr(node, "spec", None), "name", "") or "运行状态"),
                       phase=phase, status="运行中", elapsed=None, summary=phase,
                       request_summary=request_summary(params or {}),
                       details=bounded_details({"执行路径": phase, "输入参数": params or {}}))
            with self.lock:
                row["id"] = next(self.ids)
                self.rows[row["id"]] = row
                if len(self.rows) > self.limit:
                    old_id, _ = self.rows.popitem(last=False)
                    self._drop_image(old_id)
                    self.evicted += 1
                self.revision += 1
            return row["id"]
        except Exception:
            self.failures += 1
            return None

    def update(self, ident, data=None, *, status=None, summary=None, finish=False):
        try:
            payload = safe_value(data or {})
            with self.lock:
                row = self.rows.get(ident)
                if row is None:
                    return
                if payload:
                    try:
                        detail = json.loads(row["details"])
                    except (ValueError, TypeError):
                        detail = {"先前详情": row["details"]}
                    detail.update(payload)
                    row["details"] = bounded_details(detail)
                if status:
                    row["status"] = status
                if summary is not None:
                    row["summary"] = str(summary)[:320]
                if finish:
                    row["elapsed"] = round((time.perf_counter() - row["started"]) * 1000, 2)
                self.revision += 1
        except Exception:
            self.failures += 1

    def finish(self, ident, data=None):
        try:
            data = data or {}
            with self.lock:
                request = self.rows.get(ident, {}).get("request_summary", "")
            self.update(ident, {"输出结果": data}, status=result_status(data),
                        summary="；".join(p for p in (request, summarize(data)) if p) or "执行完成", finish=True)
        except Exception:
            self.failures += 1

    def finish_control_return(self, ident):
        with self.lock:
            row = self.rows.get(ident)
            if row and row["status"] == "运行中":
                self.finish(ident, {"skipped": True, "reason": "循环控制返回，未执行本次动作"})

    def error(self, ident, exc):
        try:
            cancelled = type(exc).__name__ == "CancelledError"
            self.update(ident, {"异常类型": type(exc).__name__, "异常": str(exc),
                               "异常堆栈": "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))},
                        status="取消" if cancelled else "错误", summary=str(exc) or type(exc).__name__, finish=True)
        except Exception:
            self.failures += 1

    def snapshot(self):
        with self.lock:
            return self.revision, [dict(row) for row in self.rows.values()]

    def _drop_image(self, ident, evicted=False):
        cached = self.images.pop(ident, None)
        if cached is not None:
            self.image_bytes -= cached[2]
            if evicted:
                self.images_evicted += 1
                row = self.rows.get(ident)
                if row is not None:
                    row["screenshot"] = {**row["screenshot"], "状态": "截图已淘汰"}

    def capture_image(self, ident, image, kind="识别图像"):
        """Own the pixels separately; row snapshots and JSON carry metadata only."""
        try:
            if image is None or image.isNull():
                return
            with self.lock:
                row = self.rows.get(ident)
                if row is None:
                    return
                previous = row.get("screenshot", {})
                info = {"时间": datetime.now().isoformat(timespec="milliseconds"),
                        "宽": image.width(), "高": image.height(), "类型": kind,
                        "帧数": previous.get("帧数", 0) + 1, "状态": "可查看"}
                self._drop_image(ident)
                row["screenshot"] = info
                if image.sizeInBytes() > self.image_limit:
                    info["状态"] = "截图过大，未保留"
                else:
                    original = image.copy()
                    thumb = original.scaled(96, 40, Qt.KeepAspectRatio, Qt.FastTransformation)
                    size = original.sizeInBytes() + thumb.sizeInBytes()
                    if size > self.image_limit:
                        info["状态"] = "截图过大，未保留"
                    else:
                        while self.images and self.image_bytes + size > self.image_limit:
                            self._drop_image(next(iter(self.images)), evicted=True)
                        self.images[ident] = (original, thumb, size)
                        self.image_bytes += size
                self.revision += 1
        except Exception:
            with self.lock:
                self.failures += 1
                if ident in self.rows:
                    self._drop_image(ident)
                    self.rows[ident]["screenshot"] = {**self.rows[ident].get("screenshot", {}),
                                                      "状态": "截图记录失败"}
                self.revision += 1

    def image(self, ident, thumbnail=False):
        with self.lock:
            cached = self.images.get(ident)
            return QImage(cached[1 if thumbnail else 0]) if cached is not None else None

    def clear(self):
        with self.lock:
            self.rows.clear()
            self.images.clear()
            self.image_bytes = 0
            self.images_evicted = 0
            self.evicted = 0
            self.failures = 0
            self.revision += 1


def install_screenshot_observers():
    if _IMAGE_HOOKS:
        return
    from mainapp.script_engine.services import recognition
    from mainapp.worker.shibiecesi import image_test

    def record(image, kind="识别图像"):
        scope = _CAPTURE.get()
        if scope is not None:
            try:
                scope.store.capture_image(scope.ident, image, kind)
            except Exception:
                scope.store.failures += 1

    def wrap(original, position, after=False, image_card_only=False, pixel=False):
        @functools.wraps(original)
        def observed(*args, **kwargs):
            scope = _CAPTURE.get()
            enabled = scope is not None and (not image_card_only or scope.node_type == "图片")
            if enabled and not after:
                try:
                    argument = ("img" if original.__name__ == "_xbdf1" else "region_img")
                    record(args[position] if len(args) > position else kwargs[argument])
                except Exception:
                    scope.store.failures += 1
            result = original(*args, **kwargs)
            if enabled and after:
                if pixel:
                    if result is not None:
                        try:
                            image = QImage(1, 1, QImage.Format_RGB32)
                            image.fill(QColor(*result))
                            record(image, "1×1 取色像素")
                        except Exception:
                            scope.store.failures += 1
                else:
                    record(result)
            return result
        return observed

    # Change detection records at capture, so its repeated template/YOLO tests do not count twice.
    targets = (
        (recognition, "_xbdf1", 2, False, False, False),
        (image_test, "_match_templates", 0, False, True, False),
        (recognition, "_yolo_match_region", 2, False, True, False),
        (recognition.RecognitionService, "_capture_region_image", None, True, False, False),
        (recognition, "_grab_pixel_color", None, True, False, True),
    )
    try:
        for owner, name, position, after, image_only, pixel in targets:
            original = getattr(owner, name)
            patched = wrap(original, position, after, image_only, pixel)
            setattr(owner, name, patched)
            _IMAGE_HOOKS.append((owner, name, original, patched))
    except Exception:
        for owner, name, original, patched in reversed(_IMAGE_HOOKS):
            if getattr(owner, name) is patched:
                setattr(owner, name, original)
        _IMAGE_HOOKS.clear()
        raise


def member_node(plan, node_id):
    from mainapp.script_engine.models import NodePlan
    nid = str(node_id)
    node = plan.node(nid)
    if node is not None or "#" not in nid:
        return node
    parent_id, index = nid.rsplit("#", 1)
    parent = plan.node(parent_id)
    if parent is None or not index.isdigit():
        return None
    i = int(index) - 1
    types = parent.params.get("成员", [])
    settings = parent.params.get("成员设置", [])
    ids = parent.params.get("成员ID", [])
    if not 0 <= i < len(types):
        return None
    cid = ids[i] if i < len(ids) and ids[i] else f"{parent.card_id} #{i + 1}"
    return NodePlan(nid, str(cid), types[i], f"{parent.display_name} #{i + 1}",
                    settings[i] if i < len(settings) else {})


def current_id(controller):
    current = _CURRENT.get()
    return current[1] if current and current[0] is controller else None


class DebugServices:
    def __init__(self, original, controller, plan):
        self.original, self.controller, self.plan = original, controller, plan

    def __getattr__(self, name):
        return getattr(self.original, name)

    def recognize(self, node_type, params, env, token, packet=None, *, node_id=""):
        return self._call("recognize", node_type, params, env, token, packet, node_id=node_id)

    def execute_action(self, node_type, params, env, token, packet=None):
        return self._call("execute_action", node_type, params, env, token, packet)

    def play_recording(self, params, env, token):
        return self._call("play_recording", None, params, env, token)

    def execute_system(self, params, env, token):
        return self._call("execute_system", None, params, env, token)

    def _call(self, method, node_type, params, env, token, packet=None, **kwargs):
        store = self.controller.store
        parent_id = ident = current_id(self.controller)
        recognition = method == "recognize" and bool(params.get("正则点击", False))
        own = ident is None or recognition
        if own:
            node = member_node(self.plan, kwargs.get("node_id", ""))
            ident = store.begin(env.script_name, env.session_id, node,
                                "识别结果" if recognition else "组合成员", params)
        store.update(ident, {"实际调用参数": params, "传入参数": packet})
        marker = _CAPTURE.set(SimpleNamespace(store=store, ident=ident, node_type=node_type)
                              if method == "recognize" else None)
        try:
            fn = getattr(self.original, method)
            if method in ("recognize", "execute_action"):
                outcome = fn(node_type, params, env, token, packet, **kwargs)
            else:
                outcome = fn(params, env, token)
        except BaseException as exc:
            store.error(ident, exc)
            raise
        finally:
            _CAPTURE.reset(marker)
        data = outcome_data(outcome)
        store.update(ident, {"服务返回": data})
        if parent_id is not None and own:
            store.update(parent_id, {"服务返回": data})
        if own:
            store.finish(ident, data)
        return outcome


def make_executor(controller, plan, services):
    from mainapp.script_engine.executors.default import DefaultNodeExecutor

    class DebugExecutor(DefaultNodeExecutor):
        def __init__(self):
            super().__init__(DebugServices(services, controller, plan))
            self.debug_controller = controller

        def execute(self, request):
            return self._observe(super().execute, request, "流程")

        def evaluate_condition(self, request):
            phase = "循环终止检测" if threading.current_thread().name.startswith("loop-term-") else "条件判断"
            return self._observe(super().evaluate_condition, request, phase, force_new=True)

        def _composite(self, request):
            # Resolve once on the parent thread so relay breakpoints precede member workers.
            packets = {port: request.resolve_input(port, False) for port in request.node.inputs
                       if port.startswith('#') and port.endswith(' 参数')}
            def resolve(port, required=False):
                if port not in packets:
                    return request.resolve_input(port, required)
                packet = packets[port]
                if required and packet is None:
                    from mainapp.script_engine.services.base import NodeExecutionError
                    raise NodeExecutionError(f'卡片 {request.node.card_id} 的“{port}”口缺少传入参数')
                return packet
            return super()._composite(replace(request, resolve_input=resolve))

        def _observe(self, fn, request, phase, force_new=False):
            current = _CURRENT.get()
            node = member_node(plan, request.node.node_id) or request.node
            reuse = (not force_new and current and current[0] is controller
                     and current[2] == str(node.node_id))
            ident = current[1] if reuse else controller.store.begin(
                request.env.script_name, request.env.session_id, node, phase, request.node.params)
            marker = _CURRENT.set((controller, ident, str(node.node_id)))
            try:
                def invoke(request):
                    result = fn(request)
                    controller.store.finish(ident, outcome_data(result))
                    return result
                gate = getattr(self, '_af_debug_gate', None)
                return gate.execute(invoke, request, phase, ident) if gate is not None else invoke(request)
            except BaseException as exc:
                controller.store.error(ident, exc)
                raise
            finally:
                _CURRENT.reset(marker)

        def _regex_click_if_enabled(self, request, outcome):
            enabled = bool(request.node.params.get("正则点击", False))
            center = outcome.details.get("matched_result_center")
            if not enabled:
                return super()._regex_click_if_enabled(request, outcome)
            ident = controller.store.begin(request.env.script_name, request.env.session_id,
                request.node, "自动点击", request.node.params)
            if center is None:
                controller.store.finish(ident, {"skipped": True, "reason": "没有识别结果中心，未发送鼠标动作"})
                return super()._regex_click_if_enabled(request, outcome)
            marker = _CURRENT.set((controller, ident, str(request.node.node_id)))
            try:
                result = super()._regex_click_if_enabled(request, outcome)
                controller.store.finish(ident, {"message": "左键动作发送完成", "matched_result_center": center})
                return result
            except BaseException as exc:
                controller.store.error(ident, exc)
                raise
            finally:
                _CURRENT.reset(marker)

    return DebugExecutor()


def install_session_observers():
    global _HOOKED
    if _HOOKED:
        return
    from mainapp.script_engine import session as module
    cls = module.ScriptSession

    def wrap_activation(original):
        @functools.wraps(original)
        def observed(session, node_id, *args, **kwargs):
            ctl = getattr(session.executor, "debug_controller", None)
            if ctl is None:
                return original(session, node_id, *args, **kwargs)
            node = session.plan.node(node_id)
            ident = ctl.store.begin(session.plan.script_name, session.session_id, node, "流程",
                                    getattr(node, "params", {}))
            marker = _CURRENT.set((ctl, ident, str(node_id)))
            try:
                gate = getattr(session, '_af_debug_gate', None)
                context = args[1] if len(args) > 1 else kwargs.get('context')
                token = args[2] if len(args) > 2 else kwargs.get('token')
                with gate.card(node, context, token, ident, '流程') if gate is not None else nullcontext():
                    result = original(session, node_id, *args, **kwargs)
                ctl.store.finish_control_return(ident)
                with ctl.store.lock:
                    row = ctl.store.rows.get(ident, {})
                    try:
                        detail = json.loads(row.get('details', '{}'))
                    except ValueError:
                        detail = {}
                    summary, status = row.get('summary', ''), row.get('status')
                ports = detail.get('输出端口', ())
                if ports and status not in ('错误', '取消'):
                    branches = detail.get('下一条分支', [])
                    if branches:
                        reason = '已派发后续流程，目标卡片见下一条分支'
                    elif any(session.plan.control_out.get((str(node_id), port)) for port in ports):
                        reason = '本次没有派发后续卡片，循环或条件限制已结束本分支'
                    else:
                        reason = '输出口“' + '／'.join(ports) + '”未连接后续流程，本分支结束'
                    ctl.store.update(ident, {'流程去向': reason},
                                     summary=summary + ('；' + reason if not branches else ''))
                return result
            except BaseException as exc:
                ctl.store.error(ident, exc)
                raise
            finally:
                ctl.store.update(ident, finish=True)
                _CURRENT.reset(marker)
        return observed

    def wrap_resolve(original):
        @functools.wraps(original)
        def observed(session, node, port, *args, **kwargs):
            ctl = getattr(session.executor, "debug_controller", None)
            sources = session.plan.data_in.get((node.node_id, port), ())
            source = session.plan.node(sources[0][0]) if len(sources) == 1 else None
            if ctl is None or source is None or source.node_type != "中转":
                return original(session, node, port, *args, **kwargs)
            ident = ctl.store.begin(session.plan.script_name, session.session_id, source, "参数中转", source.params)
            marker = _CURRENT.set((ctl, ident, str(source.node_id)))
            try:
                packet = original(session, node, port, *args, **kwargs)
                ctl.store.finish(ident, {"packet": packet})
                return packet
            except BaseException as exc:
                ctl.store.error(ident, exc)
                raise
            finally:
                _CURRENT.reset(marker)
        return observed

    def wrap_loop(original):
        @functools.wraps(original)
        def observed(session, key, spec):
            ctl = getattr(session.executor, "debug_controller", None)
            if ctl is None:
                return original(session, key, spec)
            ident = ctl.store.begin(session.plan.script_name, session.session_id,
                session.plan.node(spec.head), "循环判断", spec.settings)
            reason = "终止条件命中" if key in session._loop_term_hit else ""
            try:
                result = original(session, key, spec)
                reason = ("继续循环" if result else reason or
                          ("时长限制已到" if spec.settings.get("方式") == "时长" else "次数限制或循环已结束"))
                ctl.store.finish(ident, {"reason": reason, "continue": result,
                    "iteration": session._loop_iter.get(key), "loop_edge": key})
                return result
            except BaseException as exc:
                ctl.store.error(ident, exc)
                raise
        return observed

    original_relay = module.apply_relay

    @functools.wraps(original_relay)
    def relay(packet, params):
        current = _CURRENT.get()
        if current:
            current[0].store.update(current[1], {"中转输入": packet})
        breakpoints = getattr(current[0], '_af_breakpoints', None) if current else None
        gate = breakpoints.current_gate() if breakpoints else None
        if gate is not None:
            node = gate.session.plan.node(current[2])
            with gate.card(node, None, gate.session._token, current[1], '参数中转', packet=packet):
                result = original_relay(packet, params)
                current[0].store.finish(current[1], {'中转输出': result})
        else:
            result = original_relay(packet, params)
        if current:
            current[0].store.update(current[1], {"中转输出": result})
        return result

    cls._run_activation = wrap_activation(cls._run_activation)
    cls._resolve_input = wrap_resolve(cls._resolve_input)
    cls._loop_continue = wrap_loop(cls._loop_continue)
    module.apply_relay = relay
    _HOOKED = True


class RecordModel(QAbstractTableModel):
    HEADERS = ("时间", "工作流", "卡片 ID", "卡片名称 / 类型", "结果", "耗时 ms", "实际截图", "摘要")

    def __init__(self, parent=None, store=None):
        super().__init__(parent)
        self.rows = []
        self.dark = True
        self.store = store

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return len(self.HEADERS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return self.HEADERS[section]
        return None

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        row = self.rows[index.row()]
        if index.column() == 6:
            info = row.get("screenshot")
            if role == Qt.DecorationRole and self.store is not None:
                return self.store.image(row["id"], thumbnail=True)
            if role == Qt.DisplayRole:
                return (f'{info["帧数"]} 帧' if info.get("状态") == "可查看"
                        else info.get("状态", "—")) if info else "—"
            if role in (Qt.ToolTipRole, Qt.AccessibleTextRole):
                return ((f'{info.get("类型", "识别图像")} · {info.get("宽", "?")}×{info.get("高", "?")}\n'
                         f'{info.get("时间", "")} · {info.get("帧数", 0)} 帧，保留最后一帧\n'
                         + ("点击或按 Enter 查看原图" if info.get("状态") == "可查看" else info.get("状态", "")))
                        if info else "本次执行没有截图")
        if role == Qt.DisplayRole:
            elapsed = row["elapsed"]
            if elapsed is None:
                elapsed = (time.perf_counter() - row["started"]) * 1000
            return (datetime.fromtimestamp(row["timestamp"]).strftime("%H:%M:%S.%f")[:-3],
                row["workflow"], row["card"],
                (row["name"] + " / " if row["name"] and row["name"] != row["type"] else "")
                + f'{row["type"]} · {row["phase"]}',
                row["status"], f"{elapsed:.2f}", "—", row["summary"])[index.column()]
        if role == Qt.ToolTipRole:
            return row["summary"]
        if role == Qt.ForegroundRole and index.column() == 4:
            colors = ({"错误": "#ff9a9a", "警告": "#ffd479", "未命中": "#ffd479", "命中": "#7bd88f",
                       "取消": "#bdc5d0", "跳过": "#bdc5d0"} if self.dark else
                      {"错误": "#b42318", "警告": "#8a4b00", "未命中": "#8a4b00", "命中": "#027a48",
                       "取消": "#525b66", "跳过": "#525b66"})
            return QColor(colors[row["status"]]) if row["status"] in colors else None
        return None

    def refresh(self, rows):
        # A bounded chronological list only loses a prefix and gains a suffix.
        first = rows[0]["id"] if rows else float("inf")
        drop = next((i for i, r in enumerate(self.rows) if r["id"] >= first), len(self.rows))
        if drop:
            self.beginRemoveRows(QModelIndex(), 0, drop - 1)
            del self.rows[:drop]
            self.endRemoveRows()
        common = min(len(self.rows), len(rows))
        if any(self.rows[i]["id"] != rows[i]["id"] for i in range(common)):
            self.beginResetModel()
            self.rows = list(rows)
            self.endResetModel()
            return
        self.rows[:common] = rows[:common]
        if common:
            self.dataChanged.emit(self.index(0, 0), self.index(common - 1, self.columnCount() - 1))
        if len(rows) > common:
            self.beginInsertRows(QModelIndex(), common, len(rows) - 1)
            self.rows.extend(rows[common:])
            self.endInsertRows()


class RecordFilter(QSortFilterProxyModel):
    workflow = ""
    query = ""
    errors_only = False

    def filterAcceptsRow(self, row, parent):
        item = self.sourceModel().rows[row]
        return ((not self.workflow or item["workflow"] == self.workflow)
                and (not self.errors_only or item["status"] == "错误")
                and (not self.query or self.query in " ".join(str(item[k]) for k in
                    ("card", "name", "type", "summary", "details")).casefold()))


class DebugController:
    def __init__(self, window):
        self.window = window
        self.manager = window._engine_manager
        self.store = TraceStore()
        self.revision = -1
        self.selected_id = None
        self._sized_once = False
        self._factory = self.manager._executor_factory
        if self._factory is not None or self.manager._executor is not None:
            raise RuntimeError("当前执行器已有自定义扩展，未替换原执行器")
        def factory(plan, env, services):
            for issue in plan.warnings:
                self.record_compile_issue(issue, plan.node(issue.node_id), plan.script_name)
            return make_executor(self, plan, services)
        self._debug_factory = factory
        try:
            self._build_panel()
            install_session_observers()
            install_screenshot_observers()
            self._observe_window_errors()
            self.manager._executor_factory = self._debug_factory
            self.manager.subscribe(self.on_event)
        except Exception:
            self.close()
            if hasattr(self, "dock"):
                self.window.removeDockWidget(self.dock)
                self.dock.deleteLater()
            if hasattr(self, "action"):
                for toolbar in self.window.findChildren(QToolBar):
                    toolbar.removeAction(getattr(self, "toolbar_action", self.action))
            raise
        self.timer = QTimer(self.dock)
        self.timer.setInterval(100)
        self.timer.timeout.connect(lambda: self.refresh() if self.dock.isVisible() else None)
        self.timer.start()
        window.destroyed.connect(lambda *_: self.close())

    def _build_panel(self):
        # The original sidebar cannot shrink; scrolling keeps controls reachable above a bottom dock.
        central = self.window.centralWidget()
        if isinstance(central, QSplitter) and central.count() == 2:
            sizes = central.sizes()
            sidebar = central.widget(0)
            scroll = QScrollArea()
            scroll.setFrameShape(QFrame.NoFrame)
            scroll.setWidgetResizable(True)
            scroll.setMinimumWidth(sidebar.minimumSizeHint().width() + 18)
            scroll.setWidget(sidebar)
            central.insertWidget(0, scroll)
            central.setSizes(sizes)
        self.dock = QDockWidget("实时调试", self.window)
        self.dock.setObjectName("AFRuntimeDebugDock")
        self.dock.setAllowedAreas(Qt.BottomDockWidgetArea | Qt.TopDockWidgetArea | Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        self.dock.setMinimumSize(600, 300)
        host = QWidget(self.dock)
        layout = QVBoxLayout(host)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(6)
        controls = QHBoxLayout()
        self.workflows = QComboBox()
        self.workflows.addItem("全部工作流", "")
        self.workflows.setMinimumWidth(100)
        self.query = QLineEdit()
        self.query.setPlaceholderText("搜索卡片 ID / 关键字")
        self.query.setClearButtonEnabled(True)
        self.query.setMinimumWidth(140)
        self.errors = QCheckBox("仅错误")
        self.pause = QPushButton("暂停刷新")
        self.pause.setCheckable(True)
        self.pause.setToolTip("只暂停面板刷新，工作流和采集继续运行")
        self.clear_button = QPushButton("清空")
        self.export_button = QPushButton("导出")
        for widget in (self.workflows, self.query, self.errors, self.pause, self.clear_button, self.export_button):
            controls.addWidget(widget, 1 if widget is self.query else 0)
        layout.addLayout(controls)
        self.split = split = QSplitter(Qt.Horizontal)
        split.setChildrenCollapsible(False)
        self.model = RecordModel(self.dock, store=self.store)
        self.proxy = RecordFilter(self.dock)
        self.proxy.setSourceModel(self.model)
        self.table = QTableView()
        self.table.setModel(self.proxy)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(False)
        self.table.setShowGrid(False)
        self.table.setMinimumHeight(140)
        self.table.setWordWrap(False)
        self.table.setIconSize(QSize(96, 40))
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(26)
        self.table.horizontalHeader().setStretchLastSection(True)
        for i, width in enumerate((105, 100, 82, 180, 70, 88, 160)):
            self.table.setColumnWidth(i, width)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.detail = QPlainTextEdit()
        self.detail.setReadOnly(True)
        self.detail.setMinimumSize(280, 160)
        self.detail.setLineWrapMode(QPlainTextEdit.WidgetWidth)
        self.detail.setPlaceholderText("选择一条记录，查看输入、输出、经过的端口和异常详情")
        split.addWidget(self.table)
        split.addWidget(self.detail)
        split.setSizes([600, 400])
        split.setStretchFactor(0, 3)
        split.setStretchFactor(1, 2)
        layout.addWidget(split, 1)
        self.note = QLabel("暂无运行记录，启动工作流后将在这里显示。")
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.dock.setWidget(host)
        self.window.addDockWidget(Qt.BottomDockWidgetArea, self.dock)
        self.window.resizeDocks([self.dock], [max(300, int(self.window.height() * .45))], Qt.Vertical)
        self.dock.hide()
        self.action = self.dock.toggleViewAction()
        self.action.setText("实时调试")
        self.action.setToolTip("查看卡片判断、执行结果、耗时和错误")
        toolbars = self.window.findChildren(QToolBar)
        toolbar = next((tb for tb in toolbars if getattr(self.window, "act_run_manager", None) in tb.actions()), None)
        if toolbar is None:
            toolbar = toolbars[0] if toolbars else self.window.addToolBar("调试")
        actions = toolbar.actions()
        run = getattr(self.window, "act_run_manager", None)
        # The original toolbar uses QWidgetActions for its custom buttons.
        anchor = next((a for a in actions if isinstance(toolbar.widgetForAction(a), QToolButton)
                       and toolbar.widgetForAction(a).defaultAction() is run), run)
        index = actions.index(anchor) + 1 if anchor in actions else len(actions)
        prototype = getattr(self.window, "_toolbar_buttons", {}).get(run)
        button = type(prototype)() if prototype is not None else QToolButton()
        button.setDefaultAction(self.action)
        button.setToolButtonStyle(Qt.ToolButtonTextOnly)
        button.setAutoRaise(True)
        button.setFocusPolicy(Qt.NoFocus)
        self.toolbar_action = toolbar.insertWidget(actions[index] if index < len(actions) else None, button)
        self.workflows.currentIndexChanged.connect(self.filter_rows)
        self.query.textChanged.connect(self.filter_rows)
        self.errors.toggled.connect(self.filter_rows)
        self.pause.toggled.connect(self._pause_changed)
        self.clear_button.clicked.connect(self.clear)
        self.export_button.clicked.connect(self.export)
        self.table.selectionModel().selectionChanged.connect(self.show_detail)
        self.table.clicked.connect(self.show_screenshot)
        self.table.activated.connect(self.show_screenshot)
        self.dock.visibilityChanged.connect(self._visibility_changed)
        dark = getattr(self.window, "act_dark", None)
        if dark is not None:
            dark.toggled.connect(self.apply_theme)
        self.apply_theme()

    def _visibility_changed(self, visible):
        if not visible:
            return
        if not self._sized_once:
            self._sized_once = True
            self.window.resizeDocks([self.dock], [max(300, int(self.window.height() * .45))], Qt.Vertical)
            QTimer.singleShot(0, lambda: self.split.setSizes([self.split.width() * 3 // 5, self.split.width() * 2 // 5]))
        self.refresh()

    def apply_theme(self, *_):
        action = getattr(self.window, "act_dark", None)
        dark = action.isChecked() if action is not None else self.window.palette().window().color().lightness() < 128
        self.model.dark = dark
        bg, fg, border, header, selected = (("#3a3a3a", "#dddddd", "#6a6a6a", "#303030", "#6b5a46") if dark else
                                           ("#ffffff", "#232629", "#bfc5ce", "#e3e7ee", "#dbeafe"))
        self.dock.setStyleSheet(
            f"QDockWidget {{color:{fg};}} QDockWidget::title {{background:{header};padding:6px;}}"
            f"QTableView,QPlainTextEdit {{background:{bg};color:{fg};border:1px solid {border};selection-background-color:{selected};}}"
            f"QHeaderView::section {{background:{header};color:{fg};border:0;border-right:1px solid {border};padding:5px;}}")

    def _pause_changed(self, checked):
        self.pause.setText("继续刷新" if checked else "暂停刷新")
        if not checked:
            self.refresh()

    def filter_rows(self, *_):
        self.proxy.workflow = self.workflows.currentData() or ""
        self.proxy.query = self.query.text().strip().casefold()
        self.proxy.errors_only = self.errors.isChecked()
        self.proxy.invalidateFilter()
        self._size_image_rows()
        self.update_note()

    def _size_image_rows(self):
        for i in range(self.proxy.rowCount()):
            row = self.model.rows[self.proxy.mapToSource(self.proxy.index(i, 0)).row()]
            height = 48 if row.get("screenshot", {}).get("状态") == "可查看" else 26
            if self.table.rowHeight(i) != height:
                self.table.setRowHeight(i, height)

    def refresh(self):
        if self.pause.isChecked():
            return
        revision, rows = self.store.snapshot()
        if revision == self.revision:
            if self.model.rows:
                self.model.dataChanged.emit(self.model.index(0, 5), self.model.index(len(self.model.rows) - 1, 5))
            return
        bar = self.table.verticalScrollBar()
        follow = bar.value() >= bar.maximum() - 1
        self.model.refresh(rows)
        self.revision = revision
        self._size_image_rows()
        if getattr(self, "preview_id", None) is not None:
            self._update_preview()
        existing = {self.workflows.itemData(i) for i in range(self.workflows.count())}
        for name in sorted({r["workflow"] for r in rows} - existing):
            self.workflows.addItem(name, name)
        if follow and self.selected_id is None:
            self.table.scrollToBottom()
        self.show_detail()
        self.update_note()

    def update_note(self):
        count = self.proxy.rowCount()
        if not self.model.rows:
            text = "暂无运行记录，启动工作流后将在这里显示。"
        elif not count:
            text = "没有符合筛选条件的记录。"
        else:
            text = f"显示 {count} / {len(self.model.rows)} 条 · 内存上限 {self.store.limit} 条"
        if self.store.evicted:
            text += f" · 已淘汰最旧记录 {self.store.evicted} 条"
        if self.store.failures:
            text += f" · 调试记录失败 {self.store.failures} 次"
        if self.store.image_bytes or self.store.images_evicted:
            text += (f" · 截图缓存 {self.store.image_bytes / (1024 * 1024):.1f} / "
                     f"{self.store.image_limit // (1024 * 1024)} MiB")
        if self.store.images_evicted:
            text += f" · 已淘汰截图 {self.store.images_evicted} 张"
        if self.pause.isChecked():
            text += " · 刷新已暂停，采集继续"
        self.note.setText(text)

    def show_detail(self, *_):
        indexes = self.table.selectionModel().selectedRows()
        if indexes:
            row = self.model.rows[self.proxy.mapToSource(indexes[0]).row()]
            self.selected_id = row["id"]
            text = f'执行编号 {row["id"]} · 会话 {row["session"] or "—"}\n{row["details"]}'
            if row.get("screenshot"):
                text += "\n" + bounded_details({"实际截图": row["screenshot"]})
            if text != self.detail.toPlainText():
                self.detail.setPlainText(text)
        elif self.selected_id is not None:
            self.detail.setPlainText("所选记录已被清空、淘汰或筛选隐藏。")
            self.selected_id = None

    def show_screenshot(self, index):
        if not index.isValid() or index.column() != 6:
            return
        row = self.model.rows[self.proxy.mapToSource(index).row()]
        if self.store.image(row["id"]) is None:
            return
        if not hasattr(self, "preview"):
            self.preview = QDialog(self.window, Qt.Window)
            self.preview.setWindowTitle("实际截图")
            layout = QVBoxLayout(self.preview)
            self.preview_info = QLabel()
            self.preview_info.setTextFormat(Qt.PlainText)
            self.preview_info.setWordWrap(True)
            self.preview_info.setTextInteractionFlags(Qt.TextSelectableByMouse)
            layout.addWidget(self.preview_info)
            scroll = QScrollArea()
            self.preview_image = QLabel()
            scroll.setWidget(self.preview_image)
            layout.addWidget(scroll)
            self.preview.finished.connect(self._clear_preview)
        self.preview_id = row["id"]
        self.preview_frame = None
        if not self._update_preview():
            return
        screen = self.window.screen().availableGeometry()
        info = row["screenshot"]
        self.preview.resize(min(max(480, info["宽"] + 48), int(screen.width() * .8)),
                            min(max(220, info["高"] + 110), int(screen.height() * .8)))
        self.preview.show()
        self.preview.raise_()
        self.preview.activateWindow()

    def _clear_preview(self, *_):
        self.preview_id = None
        self.preview_frame = None
        self.preview_image.clear()

    def _update_preview(self):
        with self.store.lock:
            row = self.store.rows.get(self.preview_id)
            image = self.store.image(self.preview_id)
            if row is None or image is None:
                self.preview.close()
                return False
            info = row["screenshot"]
            frame = (self.preview_id, info["帧数"])
            if frame == self.preview_frame:
                return True
            self.preview_frame = frame
            self.preview_info.setText(
                f'卡片 {row["card"]} · 执行编号 {row["id"]} · {info["类型"]}\n'
                f'{info["时间"]} · {info["宽"]}×{info["高"]} · {info["帧数"]} 帧，当前为最后一帧（原始尺寸）')
            self.preview_image.setPixmap(QPixmap.fromImage(image))
            self.preview_image.resize(image.size())
            return True

    def clear(self):
        self.store.clear()
        if hasattr(self, "preview"):
            self.preview.close()
        self.selected_id = None
        self.detail.clear()
        self.revision = -1
        if self.pause.isChecked():
            self.model.refresh([])
            self.update_note()
        else:
            self.refresh()

    def export_to(self, path):
        _, rows = self.store.snapshot()
        def visible(r):
            return ((not self.proxy.workflow or r["workflow"] == self.proxy.workflow)
                and (not self.proxy.errors_only or r["status"] == "错误")
                and (not self.proxy.query or self.proxy.query in " ".join(str(r[k]) for k in
                    ("card", "name", "type", "summary", "details")).casefold()))
        with open(path, "x", encoding="utf-8") as stream:
            for row in filter(visible, rows):
                stamp = datetime.fromtimestamp(row["timestamp"]).isoformat(timespec="milliseconds")
                elapsed = row["elapsed"]
                if elapsed is None:
                    elapsed = (time.perf_counter() - row["started"]) * 1000
                stream.write(f'[{stamp}] [{row["workflow"]}] [{row["card"]}] {row["name"]} / {row["phase"]} '
                             f'{row["status"]} {elapsed:.2f}ms\n会话={row["session"]} 执行编号={row["id"]}\n'
                             f'{row["summary"]}\n{row["details"]}\n\n')
                if row.get("screenshot"):
                    stream.write(bounded_details({"实际截图": row["screenshot"]}) + "\n\n")

    def export(self):
        path, _ = QFileDialog.getSaveFileName(self.dock, "导出调试记录", "AF调试记录.txt", "文本日志 (*.txt)")
        if not path:
            return
        try:
            # QFileDialog already confirms replacement; use a sibling temp file for atomic export.
            import os
            import tempfile
            fd, temporary = tempfile.mkstemp(prefix=".af-debug-", suffix=".txt", dir=str(Path(path).parent))
            os.close(fd)
            os.unlink(temporary)
            try:
                self.export_to(temporary)
                os.replace(temporary, path)
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)
        except Exception as exc:
            QMessageBox.warning(self.dock, "导出失败", f"记录仍保留在内存中。\n{exc}")

    def on_event(self, event):
        try:
            kind = str(event.kind)
            ident = current_id(self)
            data = dict(event.details or {})
            if kind == "node_finished" and ident is not None:
                self.store.finish(ident, data)
            elif kind == "edge_traversed" and ident is not None:
                with self.store.lock:
                    row = self.store.rows.get(ident, {})
                    try:
                        branches = json.loads(row.get('details', '{}')).get('下一条分支', [])
                    except ValueError:
                        branches = []
                record = self.manager._scripts.get(event.script_name)
                plan = getattr(record, 'plan', None)
                target = plan.node(data.get('target_node', '')) if plan is not None else None
                branch = {**data, '输出口': data.get('source_port', ''),
                          '目标卡片': getattr(target, 'card_id', '') or data.get('target_node', ''),
                          '目标类型': getattr(target, 'node_type', ''), '目标输入口': data.get('target_port', '')}
                self.store.update(ident, {"经过的端口": data, "下一条分支": branches + [branch]})
            elif kind == "state":
                record = self.manager._scripts.get(event.script_name)
                plan = getattr(record, "plan", None)
                node = plan.node(plan.start_node_id) if plan else None
                ident = self.store.begin(event.script_name, event.session_id, node, "运行状态")
                labels = {"IDLE": "空闲", "VALIDATING": "检查工作流", "STARTING": "正在启动",
                          "RUNNING": "运行中", "ARMED": "已就绪，等待热键", "STOPPING": "正在停止",
                          "STOPPED": "已停止", "FINALIZING": "正在收尾", "COMPLETED": "运行完成", "FAILED": "运行失败"}
                self.store.finish(ident, {"message": event.message or labels.get(event.state, event.state),
                                          "state": event.state, **data})
                if event.state == "FAILED":
                    self.store.update(ident, status="错误")
                elif event.state in ("STOPPED", "STOPPING"):
                    self.store.update(ident, status="取消")
                tools = getattr(self, '_af_breakpoints', None)
                if tools is not None and event.state in ('COMPLETED', 'STOPPED', 'FAILED'):
                    with self.store.lock:
                        previous = next((r for r in reversed(self.store.rows.values())
                                         if r['session'] == event.session_id and r['phase'] == '流程'), None)
                    reason = ''
                    if previous is not None:
                        try:
                            reason = json.loads(previous['details']).get('流程去向', '')
                        except ValueError:
                            pass
                    tools.last_message = f'{event.script_name}：{labels.get(event.state, event.state)}' + ('；' + reason if reason else '')
            elif kind in ("error", "warning"):
                record = self.manager._scripts.get(event.script_name)
                plan = getattr(record, "plan", None)
                node = plan.node(event.node_id) if plan else None
                # Completion callbacks lack an activation ID; keep their message separate from concurrent evaluations.
                ident = self.store.begin(event.script_name, event.session_id, node, phase="引擎消息")
                self.store.update(ident, {"引擎消息": event.message, **data},
                    status="错误" if kind == "error" else "取消" if data.get("warning") == "late_error_after_stop" else "警告",
                    summary=event.message, finish=True)
        except Exception:
            self.store.failures += 1

    def record_compile_issue(self, issue, node, workflow):
        ident = self.store.begin(workflow, '', node, phase='编译检查')
        message = compile_issue_text(issue, node)
        self.store.update(ident, {'问题': safe_value(issue), '节点': getattr(issue, 'node_id', ''),
                                 '卡片 ID': getattr(node, 'card_id', '—')},
                          status='错误' if getattr(issue, 'severity', 'error') == 'error' else '警告',
                          summary=message, finish=True)
        tools = getattr(self, '_af_breakpoints', None)
        if tools is not None:
            tools.last_message = message

    def _observe_window_errors(self):
        original = getattr(self.window, "_show_compile_errors", None)
        if original is not None:
            self._compile_original = original
            @functools.wraps(original)
            def show_errors(exc):
                try:
                    issues = getattr(exc, "issues", ())
                    for issue in issues or (exc,):
                        nid = str(getattr(issue, "node_id", "") or "")
                        node = next((n for n in self.window.scene.nodes.values() if str(n.node_id) == nid), None)
                        DebugController.record_compile_issue(self, issue, node, self.window.active_script)
                except Exception:
                    self.store.failures += 1
                return original(exc)
            self._compile_wrapper = show_errors
            self.window._show_compile_errors = show_errors
        from mainapp.zujian import run_prechecks
        original_collect = run_prechecks.collect_all_problems

        @functools.wraps(original_collect)
        def collect(snapshot):
            result = original_collect(snapshot)
            try:
                if result:
                    blocking, pending = run_prechecks.split_problems(result)
                    for problems, status, summary in ((blocking, "错误", "运行预检查未通过"),
                                                      (pending, "完成", "绑定窗口尚未打开，继续运行")):
                        for kind, (label, detail) in problems:
                            raw = next((n for n in snapshot.get("nodes", ())
                                if label.split("·成员", 1)[0] == run_prechecks._card_label(n)), {})
                            node = SimpleNamespace(node_id=raw.get("id", ""), card_id=raw.get("card_id", ""),
                                node_type=raw.get("type", "运行预检查"), display_name=raw.get("display_name", ""))
                            ident = self.store.begin(self.window.active_script, "", node, phase="运行预检查")
                            self.store.update(ident, {"问题类型": kind, "卡片": label, "问题": detail},
                                status=status, summary=summary + "：" + str(detail), finish=True)
            except Exception:
                self.store.failures += 1
            return result
        run_prechecks.collect_all_problems = collect
        self._precheck_original = original_collect
        self._precheck_wrapper = collect

    def close(self):
        self.store.clear()
        if hasattr(self, "preview"):
            try:
                self.preview.close()
            except RuntimeError:
                pass
        if hasattr(self, "timer"):
            try:
                self.timer.stop()
            except RuntimeError:
                pass
        self.manager.unsubscribe(self.on_event)
        if self.manager._executor_factory is self._debug_factory:
            self.manager._executor_factory = self._factory
        if getattr(self.window, "_show_compile_errors", None) is getattr(self, "_compile_wrapper", None):
            self.window._show_compile_errors = self._compile_original
        from mainapp.zujian import run_prechecks
        if run_prechecks.collect_all_problems is getattr(self, "_precheck_wrapper", None):
            run_prechecks.collect_all_problems = self._precheck_original


def install_runtime_debug(main_window):
    existing = getattr(main_window, "_af_runtime_debug", None)
    if existing is not None:
        return existing
    controller = DebugController(main_window)
    main_window._af_runtime_debug = controller
    return controller
