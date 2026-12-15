"""Local narration tests. Synthetic bytes are injected without opening any microphone or speaker."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import patch
import os
import subprocess
import unittest

from xm_mcp.test_timeline import seed
from mainapp.script_engine.framehub import Source
from mainapp.xm_control.narration import recognize, render, record, transcribe, save_captions, captions
from mainapp.xm_control.history import Archive, Library, HistoryError, options
from mainapp.xm_control.recorder import Recorder
from mainapp.xm_control.recording_control import manual_session
from mainapp.xm_control.clips import export_clip
from mainapp.xm_control.timeline import context, track_index
from PySide6.QtGui import QImage


class VoiceTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(prefix="xm-audio-")
        self.addCleanup(tmp.cleanup)
        self.lib = Library(Path(tmp.name)/"历史")

    def test_capture_synthetic_and_cut(self):
        session = manual_session()
        image = QImage(80,60,QImage.Format_RGB32)
        image.fill(0xff112233)
        source = Source((1,"sample"),("w",),(0,0,80,60),96,"client",lambda:(image,"test"))
        settings = options((80,60))
        self.assertFalse(settings.get("microphone"))
        rec = Recorder(self.lib,session,source,settings)
        rec.info["capture_start_ms"] = rec.info["start_ms"] = 0
        rec.start(capture=False)
        frames = []
        def deliver(now, stop, write):
            for i in range(10):
                raw = bytes([i,16])*1600
                frames.append(raw)
                write(i*100,raw)
        record(rec, deliver)
        with patch.object(rec,"now",return_value=1000):
            rec.stop()
        self.assertTrue(rec.done.wait(2))
        with self.lib.open(rec.key) as (db, info):
            self.assertTrue(info["audio"])
            self.assertEqual(render(db,50,250),frames[0][1600:]+frames[1]+frames[2][:1600])
        def recognize_part(raw, offset, cancel):
            self.assertEqual(len(raw),32000)
            return [dict(start_ms=offset+100,end_ms=offset+800,text="先等画面变化")]
        rows = transcribe(self.lib,rec.key,Event(),recognizer=recognize_part)
        save_captions(self.lib,rec.key,rows,0)
        preview = track_index(self.lib,rec.key)[0]
        self.assertEqual(len(preview["audio_marks"]),10)
        self.assertEqual(preview["cues"],rows)
        for include in (False,True):
            result = export_clip(self.lib,rec.key,100,900,narration=include)
            with self.lib.open(result["export_id"]) as (db,meta):
                self.assertEqual(meta["audio"],include)
                self.assertEqual(bool(captions(db)),include)
                self.assertEqual(render(db,100,900),b"".join(frames[1:9]) if include else bytes(25600))
        session.framehub.close()

    def test_manual_correction_and_conflicts(self):
        key = seed(self.lib)
        rows = [dict(start_ms=200,end_ms=4200,text="有红点才领取")]
        self.assertEqual(save_captions(self.lib,key,rows,0),1)
        with self.assertRaisesRegex(HistoryError,"REVISION_CONFLICT"):
            save_captions(self.lib,key,[],0)
        with self.assertRaisesRegex(ValueError,"时间越界"):
            save_captions(self.lib,key,[dict(start_ms=-1,end_ms=7,text="x")],1)
        result = context(self.lib,key,event_seq=1002,before_ms=100,after_ms=100)
        self.assertEqual(result["subtitles"],rows)
        self.assertTrue(result["requires_review"])
        with self.assertRaisesRegex(ValueError,"未保存语音"):
            transcribe(self.lib,key,Event())
        with self.assertRaisesRegex(ValueError,"离线语音组件"):
            recognize(b"test",0,Event(),Path("missing-XMSpeech.exe"))

    @unittest.skipUnless(os.environ.get("XM_TEST_RUNTIME") and
                         (Path(os.environ.get("XM_TEST_RUNTIME","")).parent/"XMSpeech.exe").is_file(),
                         "便携版 Windows 离线听写组件")
    def test_speech_helper_in_memory(self):
        exe = Path(os.environ["XM_TEST_RUNTIME"]).parent / "XMSpeech.exe"
        script = """
        $ErrorActionPreference = 'Stop'
        Add-Type -AssemblyName System.Speech
        $s = [System.Speech.Synthesis.SpeechSynthesizer]::new()
        $voices = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.Name -eq 'zh-CN' }
        $engines = [System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers()
        if (-not $voices -or -not $engines) {exit 77}
        $s.SelectVoice(($voices | Select-Object -First 1).VoiceInfo.Name)
        $m = [System.IO.MemoryStream]::new()
        $s.SetOutputToAudioStream($m,[System.Speech.AudioFormat.SpeechAudioFormatInfo]::new(16000,16,1))
        $s.Speak('早上好，今天天气很好。请等待界面加载完成，然后点击领取奖励。')
        $s.Dispose()
        $data = $m.ToArray()
        $m.Dispose()
        [Console]::OpenStandardOutput().Write($data,0,$data.Length)
        """
        ps = Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
        tts = subprocess.run([str(ps),"-NoProfile","-NonInteractive","-Command",script],
                             capture_output=True,timeout=20,creationflags=subprocess.CREATE_NO_WINDOW)
        if tts.returncode == 77:
            self.skipTest("没有可用中文语音模型")
        self.assertEqual(tts.returncode,0)
        rows = recognize(tts.stdout,120,Event(),exe)
        self.assertGreaterEqual(len(rows),2)
        self.assertGreater(rows[1]["start_ms"],rows[0]["start_ms"])
        self.assertTrue(all(r["start_ms"] >= 120 and r["start_ms"] < r["end_ms"] and r["text"] for r in rows))
