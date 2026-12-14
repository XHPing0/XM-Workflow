using System;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Windows.Forms;

[assembly: System.Reflection.AssemblyTitle("XM启动器")]
[assembly: System.Reflection.AssemblyProduct("XM工作流编辑器")]
[assembly: System.Reflection.AssemblyCompany("XM")]
[assembly: System.Reflection.AssemblyVersion("1.0.0.0")]
[assembly: System.Reflection.AssemblyInformationalVersion("1.0.0")]

internal static class Program
{
    // shortcut: 仅验证当前 v1.0.0，升级原程序时重新分析入口并更新指纹。
    const string ExpectedHash = "775fdaf01c300256b9c32f729cf03b3a3ef73d5a8da85c8284564e5816de16e8";
    static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;
    static readonly string Log = Path.Combine(Root, "XM启动日志.txt");
    const string ActivatePayload = @"
from pathlib import Path
import traceback
from PySide6.QtCore import QObject, QMetaObject, Qt, Slot
from PySide6.QtWidgets import QApplication

class ActivateEditor(QObject):
    @Slot()
    def activate(self):
        result = 'ready'
        try:
            app = QApplication.instance()
            window = getattr(app, '_af_offline_window', None)
            if window is None:
                raise RuntimeError('已有编辑器尚未进入主界面，请先完成或关闭该实例。')
            if window.isMinimized():
                window.setWindowState(window.windowState() & ~Qt.WindowMinimized)
            window._run_manager_activate_main()
            if not window.isVisible() or window.isMinimized():
                raise RuntimeError('无法恢复已有编辑器窗口。')
            modal = app.activeModalWidget()
            if modal is not None:
                modal.raise_()
                modal.activateWindow()
        except BaseException:
            result = traceback.format_exc()
        target = Path(STATUS_PATH)
        temporary = target.with_suffix('.tmp')
        temporary.write_text(result, encoding='utf-8')
        temporary.replace(target)

app = QApplication.instance()
if app is None:
    raise RuntimeError('已有编辑器的 Qt 应用尚未初始化。')
app._af_offline_activate = ActivateEditor()
app._af_offline_activate.moveToThread(app.thread())
QMetaObject.invokeMethod(app._af_offline_activate, 'activate', Qt.QueuedConnection)
";

    [STAThread]
    static int Main(string[] args)
    {
        Process child = null;
        Mutex launchLock = null;
        bool ownsLock = false;
        string status = Path.Combine(Path.GetTempPath(), "af_offline_" + Guid.NewGuid().ToString("N") + ".txt");
        try
        {
            string target = Path.Combine(Root, "XM引擎.exe");
            string script = Path.Combine(Root, "启动器", "offline_start.py");
            using (var sha = SHA256.Create())
            using (var file = File.OpenRead(target))
                Require(BitConverter.ToString(sha.ComputeHash(file)).Replace("-", "").ToLowerInvariant() == ExpectedHash,
                    "原程序不是已经验证的 v1.0.0，请勿将此启动器用于其他版本。");
            Require(Environment.Is64BitProcess, "启动器必须编译为 x64。");
            IntPtr local = LoadLibraryEx(Path.Combine(Root, "python311.dll"), IntPtr.Zero, 1);
            Require(local != IntPtr.Zero, "无法读取程序附带的 Python 运行库。");
            long[] exports;
            try
            {
                exports = new long[] {
                    Export(local, "PyGILState_Ensure"), Export(local, "PyRun_SimpleString"),
                    Export(local, "PyGILState_Release"), Export(local, "Py_IsInitialized")
                };
            }
            finally { FreeLibrary(local); }
            Require(BuildCode(0x1000, 0x2000, 0x3000, 0x4000).Length <= 128, "启动代码超出预留空间。");
            Require(BuildCode(0x1000, 0x2000, 0x3000, 0x4000, 0x5000).Length <= 128, "初始化检查超出预留空间。");
            if (args.Length == 1 && args[0] == "--self-test")
            {
                Require(MutexName(target) == MutexName(target.ToUpperInvariant()), "单实例锁未忽略路径大小写。");
                File.WriteAllText(Log, "自检通过：程序哈希、x64 架构、运行库导出、启动代码长度及单实例锁。", Encoding.UTF8);
                return 0;
            }
            Require(args.Length == 0, "请直接双击启动器。");
            launchLock = new Mutex(false, MutexName(target));
            try { ownsLock = launchLock.WaitOne(100000); }
            catch (AbandonedMutexException) { ownsLock = true; }
            Require(ownsLock, "另一个启动器仍在处理启动请求，请稍后重试。");
            using (Process existing = FindExisting(target))
            {
                if (existing != null)
                {
                    AllowSetForegroundWindow((uint)existing.Id);
                    RunScript(existing, WaitForPython(existing, false), exports, ActivatePayload, status);
                    File.WriteAllText(Log, "已有编辑器正在运行，已显示原窗口。PID：" + existing.Id, Encoding.UTF8);
                    return 0;
                }
            }
            string guard = File.ReadAllText(Path.Combine(Root, "启动器", "startup_visibility.py"), Encoding.UTF8);
            string payload = File.ReadAllText(script, Encoding.UTF8);
            child = Process.Start(new ProcessStartInfo(target) {
                WorkingDirectory = Root, UseShellExecute = false, WindowStyle = ProcessWindowStyle.Hidden
            });
            Require(child != null, "无法启动编辑器。");
            long pythonBase = WaitForPython(child, true);
            RunScript(child, pythonBase, exports, guard, status);
            File.Delete(status);
            var guiClock = Stopwatch.StartNew();
            while (!child.HasExited && !child.WaitForInputIdle(0) && guiClock.ElapsedMilliseconds < 30000)
                Thread.Sleep(10);
            Require(!child.HasExited && child.WaitForInputIdle(0), "编辑器界面未能完成初始化。");
            RunScript(child, pythonBase, exports, payload, status);
            File.WriteAllText(Log, "启动成功：已直接打开本地编辑器，账号服务器连接已停用。", Encoding.UTF8);
            return 0;
        }
        catch (Exception error)
        {
            if (child != null && !child.HasExited) child.Kill();
            if (ownsLock) { launchLock.ReleaseMutex(); ownsLock = false; }
            File.WriteAllText(Log, error.ToString(), Encoding.UTF8);
            MessageBox.Show(error.Message + "\n\n详细信息：" + Log, "XM工作流编辑器启动失败", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
        finally
        {
            if (ownsLock) launchLock.ReleaseMutex();
            if (launchLock != null) launchLock.Dispose();
            if (File.Exists(status)) File.Delete(status);
            if (File.Exists(Path.ChangeExtension(status, ".tmp"))) File.Delete(Path.ChangeExtension(status, ".tmp"));
            if (child != null) child.Dispose();
        }
    }

    static void Require(bool condition, string message) { if (!condition) throw new InvalidOperationException(message); }
    static string B64(string value) { return Convert.ToBase64String(Encoding.UTF8.GetBytes(value)); }
    static string MutexName(string target)
    {
        using (var sha = SHA256.Create())
            return @"Local\AFOfflineLaunch_" + BitConverter.ToString(sha.ComputeHash(
                Encoding.UTF8.GetBytes(Path.GetFullPath(target).ToUpperInvariant()))).Replace("-", "");
    }

    static Process FindExisting(string target)
    {
        Process found = null;
        int session;
        using (var current = Process.GetCurrentProcess()) session = current.SessionId;
        Process[] candidates = Process.GetProcessesByName(Path.GetFileNameWithoutExtension(target));
        try
        {
            foreach (Process candidate in candidates)
            {
                try
                {
                    if (!candidate.HasExited && candidate.SessionId == session &&
                        String.Equals(candidate.MainModule.FileName, target, StringComparison.OrdinalIgnoreCase) &&
                        (found == null || candidate.StartTime < found.StartTime))
                        found = candidate;
                }
                catch (Exception) { if (!candidate.HasExited) throw; }
            }
            return found;
        }
        finally
        {
            foreach (Process candidate in candidates)
                if (candidate != found) candidate.Dispose();
        }
    }

    static long WaitForPython(Process process, bool starting)
    {
        var clock = Stopwatch.StartNew();
        while (clock.ElapsedMilliseconds < 30000 && !process.HasExited)
        {
            process.Refresh();
            foreach (ProcessModule module in process.Modules)
                if (String.Equals(module.FileName, Path.Combine(Root, "python311.dll"), StringComparison.OrdinalIgnoreCase))
                    return module.BaseAddress.ToInt64();
            Thread.Sleep(starting ? 10 : 100);
        }
        throw new InvalidOperationException("编辑器未在 30 秒内完成初始化；请查看是否有其他实例或系统提示。");
    }

    static void RunScript(Process process, long pythonBase, long[] exports, string payload, string status)
    {
        string code = "import base64;exec(compile(base64.b64decode('" + B64(payload) + "'),'<af-offline>','exec'),"
            + "{'__name__':'af_offline','STATUS_PATH':base64.b64decode('" + B64(status) + "').decode('utf-8')})";
        var clock = Stopwatch.StartNew();
        while (!RunPython(process.Id, pythonBase, exports, code))
        {
            Require(!process.HasExited && clock.ElapsedMilliseconds < 30000, "编辑器解释器未能完成初始化。");
            Thread.Sleep(10);
        }
        while (!File.Exists(status) && !process.HasExited && clock.ElapsedMilliseconds < 30000)
            Thread.Sleep(100);
        Require(File.Exists(status), "未收到编辑器启动或窗口恢复结果。");
        string result = File.ReadAllText(status, Encoding.UTF8);
        Require(result == "ready", result);
    }
    static long Export(IntPtr module, string name)
    {
        IntPtr address = GetProcAddress(module, name);
        Require(address != IntPtr.Zero, "运行库缺少导出：" + name);
        return address.ToInt64() - module.ToInt64();
    }

    static byte[] BuildCode(long ensure, long execute, long release, long text, long initialized = 0)
    {
        using (var stream = new MemoryStream())
        using (var writer = new BinaryWriter(stream))
        {
            writer.Write(new byte[] { 0x48, 0x83, 0xec, 0x38 });
            if (initialized != 0)
            {
                writer.Write(new byte[] { 0x48, 0xb8 }); writer.Write(initialized);
                writer.Write(new byte[] { 0xff, 0xd0, 0x85, 0xc0, 0x75, 0x0a,
                    0xb8, 0x02, 0x00, 0x00, 0x00, 0x48, 0x83, 0xc4, 0x38, 0xc3 });
            }
            writer.Write(new byte[] { 0x48, 0xb8 }); writer.Write(ensure);
            writer.Write(new byte[] { 0xff, 0xd0, 0x89, 0x44, 0x24, 0x20, 0x48, 0xb9 }); writer.Write(text);
            writer.Write(new byte[] { 0x48, 0xb8 }); writer.Write(execute);
            writer.Write(new byte[] { 0xff, 0xd0, 0x89, 0x44, 0x24, 0x24, 0x8b, 0x4c, 0x24, 0x20, 0x48, 0xb8 }); writer.Write(release);
            writer.Write(new byte[] { 0xff, 0xd0, 0x8b, 0x44, 0x24, 0x24, 0x48, 0x83, 0xc4, 0x38, 0xc3 });
            return stream.ToArray();
        }
    }

    static bool RunPython(int pid, long pythonBase, long[] exports, string source)
    {
        IntPtr process = OpenProcess(0x43a, false, pid);
        if (process == IntPtr.Zero) throw new Win32Exception();
        IntPtr memory = IntPtr.Zero, thread = IntPtr.Zero;
        try
        {
            byte[] text = Encoding.UTF8.GetBytes(source + "\0");
            memory = VirtualAllocEx(process, IntPtr.Zero, new UIntPtr((uint)(text.Length + 128)), 0x3000, 0x40);
            if (memory == IntPtr.Zero) throw new Win32Exception();
            byte[] code = BuildCode(pythonBase + exports[0], pythonBase + exports[1], pythonBase + exports[2],
                memory.ToInt64() + 128, exports.Length > 3 ? pythonBase + exports[3] : 0);
            byte[] block = new byte[text.Length + 128];
            Array.Copy(code, block, code.Length); Array.Copy(text, 0, block, 128, text.Length);
            UIntPtr written;
            if (!WriteProcessMemory(process, memory, block, new UIntPtr((uint)block.Length), out written) || written.ToUInt64() != (ulong)block.Length)
                throw new Win32Exception();
            thread = CreateRemoteThread(process, IntPtr.Zero, UIntPtr.Zero, memory, IntPtr.Zero, 0, IntPtr.Zero);
            if (thread == IntPtr.Zero) throw new Win32Exception();
            if (WaitForSingleObject(thread, 30000) != 0)
            {
                memory = IntPtr.Zero; // The target may still be reading the allocation.
                throw new TimeoutException("等待编辑器解释器超时。");
            }
            uint result;
            if (!GetExitCodeThread(thread, out result)) throw new Win32Exception();
            if (result == 2) return false;
            Require(result == 0, "编辑器未能执行启动脚本。");
            return true;
        }
        finally
        {
            if (thread != IntPtr.Zero) CloseHandle(thread);
            if (memory != IntPtr.Zero) VirtualFreeEx(process, memory, UIntPtr.Zero, 0x8000);
            CloseHandle(process);
        }
    }

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] static extern IntPtr LoadLibraryEx(string file, IntPtr reserved, uint flags);
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr GetProcAddress(IntPtr module, string name);
    [DllImport("kernel32.dll")] static extern bool FreeLibrary(IntPtr module);
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr OpenProcess(uint access, bool inherit, int pid);
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr VirtualAllocEx(IntPtr process, IntPtr address, UIntPtr size, uint type, uint protection);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool VirtualFreeEx(IntPtr process, IntPtr address, UIntPtr size, uint type);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool WriteProcessMemory(IntPtr process, IntPtr address, byte[] buffer, UIntPtr size, out UIntPtr written);
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr CreateRemoteThread(IntPtr process, IntPtr attributes, UIntPtr stack, IntPtr entry, IntPtr parameter, uint flags, IntPtr id);
    [DllImport("kernel32.dll", SetLastError = true)] static extern uint WaitForSingleObject(IntPtr handle, uint milliseconds);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool GetExitCodeThread(IntPtr thread, out uint code);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr handle);
    [DllImport("user32.dll")] static extern bool AllowSetForegroundWindow(uint pid);
}
