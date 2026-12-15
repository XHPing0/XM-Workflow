using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;
using System.Reflection;
[assembly: AssemblyTitle("XM工作流编辑器")]
[assembly: AssemblyProduct("XM工作流编辑器")]
[assembly: AssemblyCompany("XM")]
[assembly: AssemblyInformationalVersion("2.11.0")]
[assembly: AssemblyVersion("2.11.0.0")]

internal static class Entry {
    [STAThread]
    static int Main(string[] args) {
        bool check = args.Length == 1 && args[0] == "--self-test";
        try {
            string home = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "runtime");
            string exe = Path.Combine(home, "pythonw.exe");
            if (!File.Exists(exe) || !File.Exists(Path.Combine(home, "xm_app.py")) ||
                !File.Exists(Path.Combine(home, @"mainapp\qml_canvas\Canvas.qml"))) {
                throw new FileNotFoundException("请先完整解压，并保留与入口同级的 runtime 文件夹。");
            }
            string options = "-I -B -X utf8 xm_app.py" + (check ? " --self-test" : "");
            var start = new ProcessStartInfo(exe, options) {
                UseShellExecute = false, WorkingDirectory = home
            };
            using (var child = Process.Start(start)) {
                if (child == null) throw new InvalidOperationException("无法启动运行环境。");
                if (check) {
                    if (!child.WaitForExit(60000)) { child.Kill(); return 2; }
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

