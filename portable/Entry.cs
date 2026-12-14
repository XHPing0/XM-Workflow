using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;
using System.Reflection;
[assembly: AssemblyTitle("XM工作流编辑器")]
[assembly: AssemblyProduct("XM工作流编辑器")]
[assembly: AssemblyCompany("XM")]
[assembly: AssemblyInformationalVersion("1.0.0")]
[assembly: AssemblyVersion("1.0.0.0")]

internal static class Entry {
    [STAThread]
    static int Main(string[] args) {
        bool check = args.Length == 1 && args[0] == "--self-test";
        try {
            string home = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "runtime");
            string exe = Path.Combine(home, "XM启动器.exe");
            if (!File.Exists(exe) || !File.Exists(Path.Combine(home, "XM引擎.exe")) ||
                !File.Exists(Path.Combine(home, @"启动器\offline_start.py"))) {
                throw new FileNotFoundException("请先完整解压，并保留与入口同级的 runtime 文件夹。");
            }
            var start = new ProcessStartInfo(exe, check ? "--self-test" : "") {
                UseShellExecute = false, WorkingDirectory = home
            };
            using (var child = Process.Start(start)) {
                if (child == null) throw new InvalidOperationException("无法启动运行环境。");
                if (check) {
                    if (!child.WaitForExit(30000)) return 2;
                    return child.ExitCode;
                }
            }
            return 0;
        } catch (Exception error) {
            if (!check) MessageBox.Show(error.Message, "XM工作流编辑器", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}

