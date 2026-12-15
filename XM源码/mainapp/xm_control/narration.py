"""Local opt-in 16 kHz mono narration. No global input hooks, temporary WAV files or cloud client."""
from __future__ import annotations

from base64 import b64decode
import ctypes as ct
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from threading import Event, Thread
import time

from .history import HistoryError, put_info

RATE = 16000
BYTES_MS = 32
BLOCK = 3200


class Format(ct.Structure):
    _pack_ = 1
    _fields_ = [("tag",ct.c_ushort),("channels",ct.c_ushort),("rate",ct.c_uint),
                ("bytes",ct.c_uint),("align",ct.c_ushort),("bits",ct.c_ushort),("extra",ct.c_ushort)]


class Header(ct.Structure):
    _fields_ = [("buffer",ct.c_void_p), ("length",ct.c_uint), ("recorded",ct.c_uint),
                ("user",ct.c_size_t),("flags",ct.c_uint),("loops",ct.c_uint),
                ("next",ct.c_void_p),("reserved",ct.c_size_t)]


def _ok(code):
    if code:
        raise OSError(f"Windows 音频设备不可用，错误码 {code}")


def microphone(now, stop, deliver):
    # Called only in the explicitly selected local capture path.
    api = ct.WinDLL("winmm")
    handle = ct.c_void_p()
    fmt = Format(1,1,RATE,RATE*2,2,16,0)
    _ok(api.waveInOpen(ct.byref(handle),-1,ct.byref(fmt),0,0,0))
    prepared = []
    size = ct.sizeof(Header)
    try:
        for _ in range(6):
            buffer = ct.create_string_buffer(BLOCK)
            header = Header(ct.addressof(buffer),BLOCK)
            _ok(api.waveInPrepareHeader(handle,ct.byref(header),size))
            prepared.append((header,buffer))
            _ok(api.waveInAddBuffer(handle,ct.byref(header),size))
        if stop.is_set():
            return
        start = now()
        _ok(api.waveInStart(handle))
        recorded = index = 0
        while not stop.wait(.008):
            while not stop.is_set():
                header, buffer = prepared[index]
                if not header.flags & 1:
                    break
                if header.recorded:
                    duration = header.recorded / BYTES_MS
                    stamp = start + recorded / BYTES_MS
                    delta = now() - stamp - duration
                    if delta > 600:
                        start += delta
                        stamp += delta
                    deliver(stamp, buffer.raw[:header.recorded])
                    recorded += header.recorded
                header.recorded = 0
                _ok(api.waveInAddBuffer(handle,ct.byref(header),size))
                index = (index+1) % len(prepared)
    finally:
        api.waveInReset(handle)
        for header, buffer in prepared:
            api.waveInUnprepareHeader(handle,ct.byref(header),size)
        api.waveInClose(handle)


def captured(recorder, start, raw):
    if not raw or len(raw)>BLOCK or len(raw)%2:
        raise ValueError("音频块长度无效")
    return recorder.enqueue(dict(track="audio", kind="pcm16", t_ms=start, end_ms=start+len(raw)/BYTES_MS),
                            bytes(raw))


def record(recorder, provider=microphone):
    recorder.ready.wait()
    if recorder.stopped.is_set():
        return
    recorder.audio_active = True
    try:
        provider(recorder.now, recorder.stopped, lambda t, data: captured(recorder,t,data))
    except Exception:
        recorder.info["audio_error"] = "microphone_unavailable"
        recorder.enqueue(dict(track="gap", kind="microphone_unavailable", t_ms=recorder.now(), count=0))
    finally:
        recorder.audio_active = False


def chunks(db, start, end):
    sql = ("select t,media,digest from events where track='audio' and t>=? and t<? order by t,id")
    for stamp, data, digest in db.execute(sql, (max(0,start-100),end)):
        if not data or len(data) > BLOCK or sha256(data).hexdigest() != digest:
            continue
        lo = max(0,round((start-stamp)*RATE/1000))*2
        hi = min(len(data),round((end-stamp)*RATE/1000)*2)
        if lo < hi:
            yield stamp + lo/BYTES_MS, data[lo:hi]


def render(db, start, end):
    if end-start > 60000 or start >= end:
        raise ValueError("音频预览区间无效")
    result = bytearray(round((end-start)*16)*2)
    for stamp, data in chunks(db,start,end):
        index = max(0,round((stamp-start)*16)*2)
        size = min(len(data), len(result)-index)
        if size > 0:
            result[index:index+size] = data[:size]
    return bytes(result)

class Playback:
    """One bounded queue per active playback. A seek or pause resets the output device."""
    def __init__(self):
        self.cancel = Event()
        self.error = ""

    def stop(self):
        self.cancel.set()

    def start(self, library, key, start, end, rate=1.0, volume=1.0):
        self.stop()
        self.cancel = Event()
        self.error = ""
        Thread(target=self._play, args=(library,key,start,end,rate,self.cancel,max(0,min(1,volume))),
               name="xm-narration-output", daemon=True).start()

    def _play(self, library, key, start, end, rate, stop, volume=1.):
        try:
            api = ct.WinDLL("winmm")
            handle = ct.c_void_p()
            hz = int(RATE * rate)
            fmt = Format(1,1,hz,hz*2,2,16,0)
            _ok(api.waveOutOpen(ct.byref(handle),-1,ct.byref(fmt),0,0,0))
            queue = []
            size = ct.sizeof(Header)
            try:
                with library.open(key) as (db, _):
                    current = start
                    while (current < end or queue) and not stop.is_set():
                        while queue and queue[0][0].flags & 1:
                            header, data = queue.pop(0)
                            _ok(api.waveOutUnprepareHeader(handle,ct.byref(header),size))
                        if len(queue) < 3 and current < end:
                            right = min(end,current+200)
                            raw = render(db,current,right)
                            current = right
                            if not raw:
                                continue
                            if volume<1:
                                from array import array
                                raw=array("h",(round(v*volume) for v in memoryview(raw).cast("h"))).tobytes()
                            data = ct.create_string_buffer(raw)
                            header = Header(ct.addressof(data),len(raw))
                            _ok(api.waveOutPrepareHeader(handle,ct.byref(header),size))
                            queue.append((header,data))
                            _ok(api.waveOutWrite(handle,ct.byref(header),size))
                        else:
                            stop.wait(.01)
            finally:
                api.waveOutReset(handle)
                for header, data in queue:
                    api.waveOutUnprepareHeader(handle,ct.byref(header),size)
                api.waveOutClose(handle)
        except Exception:
            if not stop.is_set():
                self.error = "无法播放讲解，请检查本机音频输出设备。"


def recognize(raw, origin, cancel, executable=None):
    # The executable is supplied by the portable build, never by MCP or an .af graph.
    exe = executable or Path(sys.executable).parent / "XMSpeech.exe"
    if not exe.is_file():
        raise ValueError("未安装离线语音组件，请使用配套便携版或手动录入字幕。")
    if len(raw) > 60 * RATE * 2:
        raise ValueError("音频段超过 60 秒")
    proc = subprocess.Popen([str(exe)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        end = time.monotonic()+100
        while True:
            if cancel.is_set():
                raise HistoryError("CANCELLED","已取消转写。")
            if time.monotonic() > end:
                raise HistoryError("TIMEOUT","本地语音引擎超时。")
            try:
                data, _ = proc.communicate(raw,timeout=.25)
                break
            except subprocess.TimeoutExpired:
                raw = None
        if proc.returncode:
            raise ValueError("未找到可用的 Windows 离线听写引擎，请安装本地语音包或手动录入。")
        rows = []
        for line in data.splitlines():
            start, end, confidence, text = line.split(b"\t")
            rows.append(dict(start_ms=origin+float(start), end_ms=origin+float(end),
                             confidence=float(confidence), text=b64decode(text).decode("utf-8")))
        return rows
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.communicate()


def transcribe(library, key, cancel, recognizer=recognize):
    with library.open(key) as (db, info):
        if not info.get("audio"):
            raise ValueError("该记录未保存语音，可手动添加字幕。")
        start, end = info["start_ms"], info["end_ms"]
        rows = []
        while start < end:
            if cancel.is_set():
                raise HistoryError("CANCELLED", "已取消本地转写。")
            right = min(start+60000,end)
            raw = render(db,start,right)
            if any(raw):
                rows.extend(recognizer(raw,start,cancel))
            start = right
            if len(rows)>10000:
                raise ValueError("字幕超过一万条，请先选取片段。")
        return rows


def captions(db):
    return [json.loads(raw)["subtitles"] for (raw,) in db.execute(
        "select data from events where track='transcript' order by t,id limit 10000")]


def save_captions(library, key, rows, expected_revision, *, markers=()):
    if len(rows) > 10000:
        raise ValueError("字幕超过一万条")
    with library.lock, library.open(key,write=True) as (db,info):
        if key in library.busy or info["status"] not in ("ready","partial"):
            raise HistoryError("REVISION_CONFLICT","请等待录制或导出结束。")
        if info.get("transcript_revision",0) != expected_revision:
            raise HistoryError("REVISION_CONFLICT","字幕已经修改，请关闭后重新打开。")
        if info.get("protected"):
            raise HistoryError("PERMISSION_DENIED","记录已保护，修改字幕前请先取消保护。")
        free = library.allowance(key,info["settings"]["quota_bytes"],False)
        db.execute(f"pragma max_page_count={int(free//db.execute('pragma page_size').fetchone()[0])}")
        db.execute("delete from events where track='transcript'")
        for i, row in enumerate(rows):
            start, end = round(float(row["start_ms"]),3), round(float(row["end_ms"]),3)
            text = str(row["text"]).strip()
            if not (info["start_ms"] <= start < end <= info["end_ms"] and 0 < len(text) <= 2000):
                raise ValueError(f"第 {i+1} 条字幕缺少文字、过长或时间越界。")
            caption = dict(start_ms=start,end_ms=end,text=text)
            if row.get("confidence") is not None:
                caption["confidence"] = max(0,min(1,float(row["confidence"])))
            payload = dict(track="transcript",kind="subtitle",t_ms=start,end_ms=end,subtitles=caption)
            db.execute("insert into events(t,track,kind,data) values(?, 'transcript','subtitle',?)",
                       (start,json.dumps(payload,ensure_ascii=False)))
        for marker in markers:
            at=round(float(marker["t_ms"]),3)
            label=str(marker["label"]).strip()
            if not info["start_ms"] <= at <= info["end_ms"] or not 0 < len(label) <= 120:
                raise ValueError("标记时间或说明无效。")
            entry=dict(track="marker",kind="marker",t_ms=at,label=label)
            db.execute("insert into events(t,track,kind,data) values(?, 'marker','marker',?)",
                       (at,json.dumps(entry,ensure_ascii=False)))
        info.update(has_transcript=bool(rows),transcript_revision=expected_revision+1)
        put_info(db,info)
        return expected_revision+1
