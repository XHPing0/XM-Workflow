"""Bounded pull-based snapshots. Consumers never own the shared pixel buffer."""
from __future__ import annotations

from collections import OrderedDict
from concurrent.futures import Future
from copy import deepcopy
from dataclasses import dataclass, field
from secrets import token_hex
from threading import RLock
from time import perf_counter_ns
from typing import Callable

from .errors import ResourceError


class Unavailable(ResourceError):
    """Missing evidence, never a negative recognition."""


@dataclass(frozen=True)
class Source:
    key: tuple
    signature: tuple
    rect: tuple[int, int, int, int]
    dpi: int
    space: str
    grab: Callable = field(compare=False, repr=False)
    check: Callable = field(default=lambda: None, compare=False, repr=False)
    grab_with_hint: Callable[[str], tuple] | None = field(default=None, compare=False, repr=False)


class _Results:
    def __init__(self):
        self.lock = RLock()
        self.entries = OrderedDict()

    def once(self, key, fn, limit=64):
        with self.lock:
            future = self.entries.get(key)
            if future is None:
                if len(self.entries) >= limit:
                    evict = next((k for k, f in self.entries.items() if f.done()), None)
                    if evict is None:
                        raise Unavailable("本轮识别并发超过限制。")
                    del self.entries[evict]
                self.entries[key] = future = Future()
                owner = True
            else:
                owner = False
        if owner:
            try:
                future.set_result(fn())
            except BaseException as exc:
                future.set_exception(exc)
        return future.result(), not owner


@dataclass(frozen=True)
class Snapshot:
    stream_id: str
    frame_id: int
    generation: int
    started_ns: int
    completed_ns: int
    captured_ms: float
    source: str
    descriptor: Source
    _image: object = field(compare=False, repr=False)
    _results: _Results = field(default_factory=_Results, compare=False, repr=False)

    def crop(self, region=None):
        width, height = self.descriptor.rect[2:]
        if region is None:
            return self._image.copy()
        x, y, w, h = map(int, region)
        if x < 0 or y < 0 or min(w, h) <= 0 or x+w > width or y+h > height:
            raise Unavailable("识别区域越过画面边界，请检查客户区坐标和缩放。")
        return self._image.copy(x, y, w, h)

    def info(self, cached=False):
        x, y, w, h = self.descriptor.rect
        return dict(stream_id=self.stream_id, frame_id=self.frame_id, generation=self.generation,
                    captured_ms=round(self.captured_ms, 3), source=self.source,
                    width=w, height=h, dpi=self.descriptor.dpi, coord_space=self.descriptor.space,
                    origin=[x, y], dip_to_px=self.descriptor.dpi / 96,
                    age_ms=round((perf_counter_ns() - self.started_ns) / 1e6, 3), cache_hit=cached)

    def infer(self, region, model_version, size, preprocess, options, fn):
        # The cache belongs to exactly one frame. Never mix thresholded results.
        value, hit = self._results.once((tuple(region), model_version, tuple(size), preprocess, options), fn)
        return deepcopy(value), hit


class _Channel:
    def __init__(self, src, generation):
        self.descriptor = src
        self.generation = generation
        self.stream_id = token_hex(12)
        self.last = None
        self.serial = 0
        self.pending = None
        self.readers = 0


class FrameHub:
    """One in-flight grab per source. A slow reader retains at most one reference."""
    def __init__(self, epoch_ns=None, capacity=6, max_pixels=32_000_000):
        self.epoch = perf_counter_ns() if epoch_ns is None else epoch_ns
        self.lock = RLock()
        self.streams = OrderedDict()
        self.capacity, self.max_pixels = capacity, max_pixels
        self.generation = self.barrier = self.dropped = self.hits = self.captures = 0
        self.closed = False

    def _channel(self, source):
        if self.closed:
            raise Unavailable("采集会话已结束。")
        item = self.streams.get(source.key)
        if item and item.descriptor == source:
            self.streams.move_to_end(source.key)
            return item
        if item:
            del self.streams[source.key]
        area = source.rect[2] * source.rect[3]
        if min(source.rect[2:]) <= 0 or area > self.max_pixels:
            raise Unavailable("采集区域为空或超出缓存上限。")
        while (len(self.streams) >= self.capacity or
               area + sum(c.descriptor.rect[2] * c.descriptor.rect[3] for c in self.streams.values()) > self.max_pixels):
            key = next((k for k, c in self.streams.items() if not c.readers and not c.pending), None)
            if key is None:
                raise Unavailable("共享采集资源已满。")
            del self.streams[key]
        self.generation += 1
        self.streams[source.key] = item = _Channel(source, self.generation)
        return item

    def status(self):
        with self.lock:
            return dict(streams=len(self.streams), subscribers=sum(c.readers for c in self.streams.values()),
                        queued=sum(int(bool(c.pending)) for c in self.streams.values()),
                        captured=self.captures, cache_hits=self.hits, skipped=self.dropped)

    def after_action(self):
        with self.lock:
            self.barrier = perf_counter_ns()
            return self.barrier

    def get(self, source, *, newer=None, max_age_ms=0, after_ns=0, token=None, subscription=None):
        """Return (frame, reused). Coalesce concurrent requests even with max_age_ms=0."""
        requested = perf_counter_ns()
        while True:
            if token is not None:
                token.throw_if_cancelled()
            source.check()
            with self.lock:
                if subscription is not None and (subscription.closed or
                        self.streams.get(source.key) is not subscription.channel):
                    raise Unavailable("订阅已关闭或采集源已变更。")
                item = self._channel(source)
                last = item.last
                cutoff = max(after_ns, self.barrier)
                if last and last.started_ns >= cutoff and (
                        last.started_ns >= requested or
                        bool(max_age_ms) and perf_counter_ns()-last.started_ns <= max_age_ms*1e6 or
                        newer is not None and last.stream_id == newer.stream_id and last.frame_id > newer.frame_id
                        and max_age_ms is None
                ) and (not newer or last.stream_id != newer.stream_id or last.frame_id > newer.frame_id):
                    self.hits += 1
                    return last, True
                pending = item.pending
                if pending is None:
                    item.pending = Future()
            if pending is not None:
                while not pending.done():
                    if token is not None:
                        token.throw_if_cancelled()
                    if self.closed or subscription and subscription.closed:
                        raise Unavailable("采集已取消。")
                    try:
                        pending.result(timeout=0.03)
                    except TimeoutError:
                        continue
                pending.result()
                requested = 0
                continue
            started = perf_counter_ns()
            try:
                # The last verified method belongs to this generation only. Never reuse its pixels here.
                if last is not None and source.grab_with_hint is not None:
                    image, method = source.grab_with_hint(last.source)
                else:
                    image, method = source.grab()
                if image is None or image.isNull() or (image.width(), image.height()) != source.rect[2:]:
                    raise Unavailable("采集失败或尺寸不符。")
                source.check()
                finished = perf_counter_ns()
                with self.lock:
                    if self.closed or self.streams.get(source.key) is not item:
                        raise Unavailable("采集期间窗口或会话已变更。")
                    item.serial += 1
                    self.captures += 1
                    snap = Snapshot(item.stream_id, item.serial, item.generation, started, finished,
                                    (started-self.epoch)/1e6, method, source, image.copy())
                    item.last = snap
                    item.pending.set_result(True)
                    item.pending = None
                    if started < max(self.barrier, after_ns):
                        self.dropped += 1
                        continue
            except BaseException as exc:
                with self.lock:
                    if item.pending is not None:
                        item.pending.set_exception(exc)
                        item.pending = None
                raise
            if token is not None:
                token.throw_if_cancelled()
            return snap, False

    def validate(self, stream_id, hwnd=None):
        with self.lock:
            item = next((c for c in self.streams.values() if c.stream_id == stream_id), None)
            if item is None:
                raise Unavailable("坐标对应的画面已失效。")
            source = item.descriptor
        if hwnd and source.space == "client" and source.key[0] != hwnd:
            raise Unavailable("参数坐标与动作窗口不一致。")
        source.check()

    def subscribe(self, source, fps=10, max_age_ms=100, region=None):
        if not 0 < fps <= 240 or not 0 <= max_age_ms <= 60000:
            raise ValueError("订阅频率或允许帧龄越界。")
        if region is not None:
            x, y, w, h = region
            if x < 0 or y < 0 or min(w, h) <= 0 or x+w > source.rect[2] or y+h > source.rect[3]:
                raise ValueError("订阅区域越界。")
        with self.lock:
            channel = self._channel(source)
            channel.readers += 1
            return Subscription(self, channel, fps, max_age_ms, region)

    def close(self):
        with self.lock:
            self.closed = True
            self.streams.clear()


class Subscription:
    def __init__(self, hub, channel, fps, max_age_ms, region):
        self.hub, self.channel, self.region = hub, channel, region
        self.interval_ns, self.age = int(1e9/fps), max_age_ms
        self.last, self.closed, self.skipped = None, False, 0

    def next(self, token=None, *, force=False):
        if self.closed or self.hub.closed:
            raise Unavailable("订阅已释放。")
        if not force and self.last and perf_counter_ns()-self.last.started_ns < self.interval_ns:
            return None
        result, _ = self.hub.get(self.channel.descriptor, newer=self.last, max_age_ms=self.age,
                                 token=token, subscription=self)
        with self.hub.lock:
            if self.closed or self.hub.closed:
                raise Unavailable("订阅已释放。")
            if self.last:
                skip = result.frame_id-self.last.frame_id-1
                self.skipped += skip
                self.hub.dropped += skip
            self.last = result
        return result

    def close(self):
        with self.hub.lock:
            if self.closed:
                return
            self.last, self.closed = None, True
            item = self.channel
            item.readers -= 1
            key = item.descriptor.key
            if not item.readers and self.hub.streams.get(key) is item:
                del self.hub.streams[key]
                item.last = None


class Round:
    """Share one immutable snapshot (including its failure) among all compatible members."""
    def __init__(self):
        self._results = _Results()

    def get(self, hub, source, token=None):
        (frame, hit), reused = self._results.once(source.key, lambda: hub.get(source, token=token))
        if source != frame.descriptor or frame.started_ns < hub.barrier or hub.closed:
            raise Unavailable("判定期间采集目标已改变，请使用新帧。")
        return frame, hit or reused
