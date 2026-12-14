param([switch]$Baseline, [switch]$RealEditor)
$ErrorActionPreference = 'Stop'
$install = Split-Path -Parent $PSScriptRoot
$analysis = Join-Path (Split-Path -Parent $install) '.af_analysis'
$fixture = Join-Path $analysis ('startup_visibility_' + [Guid]::NewGuid().ToString('N'))
$null = New-Item -ItemType Directory -Path $fixture
foreach ($file in Get-ChildItem -LiteralPath $install -File | Where-Object { $_.Extension -in @('.exe','.dll','.pyd','.bin') -and $_.Name -notlike 'unins*' }) {
    if ($Baseline -and $file.Name -eq 'AF工作流编辑器_免登录.exe') {
        Copy-Item -LiteralPath (Join-Path $analysis 'offline_launcher_before_visibility.exe') -Destination (Join-Path $fixture $file.Name)
    } else {
        $null = New-Item -ItemType HardLink -Path (Join-Path $fixture $file.Name) -Target $file.FullName
    }
}
foreach ($directory in Get-ChildItem -LiteralPath $install -Directory | Where-Object { $_.Name -ne '免登录启动器' }) {
    $null = New-Item -ItemType Junction -Path (Join-Path $fixture $directory.Name) -Target $directory.FullName
}
$support = Join-Path $fixture '免登录启动器'
$null = New-Item -ItemType Directory -Path $support
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'startup_visibility.py') -Destination $support
$payload = @'
from pathlib import Path
import threading
import time
import sys
from PySide6.QtCore import QObject, QMetaObject, Qt, Slot, QTimer
from PySide6.QtWidgets import QApplication, QDialog, QMainWindow
class VisibilityWindow(QMainWindow):
    def _run_manager_activate_main(self):
        self.show()
        self.raise_()
        self.activateWindow()
class StartVisibility(QObject):
    @Slot()
    def start(self):
        app = QApplication.instance()
        for window in app.topLevelWidgets():
            for timer in window.findChildren(QTimer):
                timer.stop()
            window.hide()
            if isinstance(window, QDialog):
                window.setModal(False)
                window.setWindowModality(Qt.NonModal)
        visibility = sys.modules.get('af_startup_visibility')
        if visibility is not None:
            visibility.finish()
        app._af_offline_window = VisibilityWindow()
        app._af_offline_window.setWindowTitle('AF visibility test editor')
        app._af_offline_window.resize(640, 400)
        app._af_offline_window.show()
        def settings():
            dialog = QDialog(app._af_offline_window)
            dialog.setWindowTitle('AF visibility test settings')
            dialog.resize(300, 180)
            QTimer.singleShot(100, dialog.accept)
            result = dialog.exec()
            assert result == QDialog.Accepted
            (Path(sys.executable).parent / 'settings_dialog_passed.txt').write_text('ready')
        QTimer.singleShot(150, settings)
        def snapshot():
            import json
            rows = [{'class': type(w).__name__, 'title': w.windowTitle(),
                     'visible': w.isVisible(), 'hidden_native': w.testAttribute(Qt.WA_DontShowOnScreen),
                     'rect': [w.x(), w.y(), w.width(), w.height()]}
                    for w in app.topLevelWidgets()]
            (Path(sys.executable).parent / 'visibility_widgets.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
        QTimer.singleShot(250, snapshot)
        Path(STATUS_PATH).write_text('ready', encoding='utf-8')
def queue_start():
    app = QApplication.instance()
    if app is None:
        return False
    app._fixture_visibility = StartVisibility()
    app._fixture_visibility.moveToThread(app.thread())
    QMetaObject.invokeMethod(app._fixture_visibility, 'start', Qt.QueuedConnection)
    return True
if not queue_start():
    def wait():
        for attempt in range(2500):
            if queue_start():
                return
            time.sleep(.01)
    threading.Thread(target=wait, daemon=True).start()
'@
Set-Content -LiteralPath (Join-Path $support 'offline_start.py') -Value $payload -Encoding UTF8
if ($RealEditor) {
    Copy-Item -Path (Join-Path $PSScriptRoot '*.py') -Destination $support -Force
    $actual = @'
from pathlib import Path
from mainapp.zujian import app_settings
app_settings.settings_path = lambda: str(Path(__import__('sys').executable).parent / 'isolated_settings.json')
'@ + "`n" + (Get-Content -LiteralPath (Join-Path $PSScriptRoot 'offline_start.py') -Raw -Encoding UTF8) + @'

class RealVisibilityProbe(QObject):
    @Slot()
    def check(self):
        app = QApplication.instance()
        dialog = QDialog(app._af_offline_window)
        dialog.setWindowTitle('AF visibility test settings')
        dialog.resize(300, 180)
        QTimer.singleShot(100, dialog.accept)
        assert dialog.exec() == QDialog.Accepted
        (Path(sys.executable).parent / 'settings_dialog_passed.txt').write_text('ready')
app._real_visibility_probe = RealVisibilityProbe()
app._real_visibility_probe.moveToThread(app.thread())
QMetaObject.invokeMethod(app._real_visibility_probe, 'check', Qt.QueuedConnection)
'@
    Set-Content -LiteralPath (Join-Path $support 'offline_start.py') -Value $actual -Encoding UTF8
}
Add-Type -ReferencedAssemblies System.Windows.Forms -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Windows.Forms;
public sealed class StartupVisibility : IDisposable {
    public sealed class Entry { public string title; public string kind; public bool visible; public int x; public int y; public int width; public int height; public long exStyle; public int opacity; public int pid; public long time; }
    [StructLayout(LayoutKind.Sequential)] struct Rect { public int left, top, right, bottom; }
    public readonly List<Entry> Entries = new List<Entry>();
    readonly string target;
    readonly Thread thread;
    readonly ManualResetEvent ready = new ManualResetEvent(false);
    IntPtr hook;
    uint threadId;
    WinEvent callback;
    public StartupVisibility(string path) {
        target = path;
        thread = new Thread(Run);
        thread.SetApartmentState(ApartmentState.STA);
        thread.Start();
        if (!ready.WaitOne(5000)) throw new Exception("Window event hook did not start");
        if (hook == IntPtr.Zero) throw new Exception("Window event hook failed");
    }
    void Run() {
        threadId = GetCurrentThreadId();
        callback = OnShow;
        hook = SetWinEventHook(0x8002, 0x8002, IntPtr.Zero, callback, 0, 0, 0);
        ready.Set();
        Application.Run();
        if (hook != IntPtr.Zero) UnhookWinEvent(hook);
    }
    void OnShow(IntPtr h, uint e, IntPtr w, int obj, int child, uint tid, uint time) {
        if (obj != 0 || child != 0 || GetAncestor(w, 2) != w) return;
        try {
            uint pid; GetWindowThreadProcessId(w, out pid);
            using (Process p = Process.GetProcessById((int)pid)) {
                if (!String.Equals(p.MainModule.FileName, target, StringComparison.OrdinalIgnoreCase)) return;
                var title = new StringBuilder(512); GetWindowText(w, title, title.Capacity);
                var kind = new StringBuilder(256); GetClassName(w, kind, kind.Capacity);
                Rect rect; GetWindowRect(w, out rect);
                uint color, flags; byte alpha = 255; GetLayeredWindowAttributes(w, out color, out alpha, out flags);
                lock (Entries) Entries.Add(new Entry { title = title.ToString(), kind = kind.ToString(), visible = IsWindowVisible(w), x = rect.left, y = rect.top, width = rect.right - rect.left, height = rect.bottom - rect.top, exStyle = GetWindowLongPtr(w, -20).ToInt64(), opacity = alpha, pid = (int)pid, time = time });
            }
        } catch (InvalidOperationException) {} catch (ArgumentException) {} catch (System.ComponentModel.Win32Exception) {}
    }
    public Entry[] Snapshot() { lock (Entries) return Entries.ToArray(); }
    public void Dispose() { PostThreadMessage(threadId, 0x12, UIntPtr.Zero, IntPtr.Zero); thread.Join(5000); ready.Dispose(); }
    delegate void WinEvent(IntPtr h, uint e, IntPtr w, int obj, int child, uint tid, uint time);
    [DllImport("user32.dll")] static extern IntPtr SetWinEventHook(uint a, uint b, IntPtr c, WinEvent d, uint e, uint f, uint g);
    [DllImport("user32.dll")] static extern bool UnhookWinEvent(IntPtr h);
    [DllImport("user32.dll")] static extern IntPtr GetAncestor(IntPtr w, uint flags);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr w, out uint pid);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr w, StringBuilder s, int max);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern int GetClassName(IntPtr w, StringBuilder s, int max);
    [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr w, out Rect rect);
    [DllImport("user32.dll")] static extern IntPtr GetWindowLongPtr(IntPtr w, int index);
    [DllImport("user32.dll")] static extern bool GetLayeredWindowAttributes(IntPtr w, out uint color, out byte alpha, out uint flags);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr w);
    [DllImport("kernel32.dll")] static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] static extern bool PostThreadMessage(uint tid, uint msg, UIntPtr a, IntPtr b);
}
'@
$target = Join-Path $fixture 'AF工作流编辑器.exe'
$launcher = Join-Path $fixture 'AF工作流编辑器_免登录.exe'
$monitor = [StartupVisibility]::new($target)
$result = [ordered]@{ fixture = $fixture; baseline = [bool]$Baseline }
try {
    $launch = Start-Process -FilePath $launcher -WorkingDirectory $fixture -WindowStyle Hidden -PassThru
    if (-not $launch.WaitForExit(60000) -or $launch.ExitCode -ne 0) { throw 'Isolated startup failed' }
    Start-Sleep -Milliseconds 500
    $entries = @($monitor.Snapshot())
    $expectedTitle = if ($RealEditor) { 'AF工作流编辑器 v1.5.8 - 免登录版' } else { 'AF visibility test editor' }
    $editors = @($entries | Where-Object { $_.visible -and $_.width -ge 32 -and $_.height -ge 32 -and $_.title -eq $expectedTitle })
    $firstEditor = ($editors | Measure-Object -Property time -Minimum).Minimum
    $unexpected = @($entries | Where-Object { $_.visible -and $_.width -ge 32 -and $_.height -ge 32 -and $_.time -le $firstEditor -and $_.title -ne $expectedTitle })
    $result.events = $entries
    $result.startup_windows_shown = $unexpected.Count
    $result.editor_shown = $editors.Count -gt 0
    $result.settings_dialog_passed = Test-Path -LiteralPath (Join-Path $fixture 'settings_dialog_passed.txt')
    $result.ok = ($result.editor_shown -and $result.settings_dialog_passed -and $(if ($Baseline) { $unexpected.Count -gt 0 } else { $unexpected.Count -eq 0 }))
    $suffix = if ($Baseline) { 'baseline' } elseif ($RealEditor) { 'real_editor' } else { 'fixed' }
    $result | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $analysis "startup_visibility_$suffix.json") -Encoding UTF8
    $result | ConvertTo-Json -Depth 6
    if (-not $result.ok) { throw 'Window visibility check failed' }
} finally {
    $monitor.Dispose()
    foreach ($process in @(Get-Process -Name 'AF工作流编辑器' -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $target })) {
        $process.Kill()
        $null = $process.WaitForExit(10000)
        $process.Dispose()
    }
    if ($launch) {
        if (-not $launch.HasExited) { $launch.Kill(); $null = $launch.WaitForExit(5000) }
        $launch.Dispose()
    }
}
