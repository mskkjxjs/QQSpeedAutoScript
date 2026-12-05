using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Windows.Forms;

namespace QQSpeedAutoScriptLauncher
{
    internal static class Program
    {
        private static string QuoteArg(string arg)
        {
            if (string.IsNullOrEmpty(arg))
            {
                return "\"\"";
            }
            if (arg.IndexOfAny(new[] { ' ', '\t', '"' }) == -1)
            {
                return arg;
            }
            var sb = new StringBuilder();
            sb.Append('"');
            int backslashes = 0;
            foreach (char c in arg)
            {
                if (c == '\\')
                {
                    backslashes++;
                }
                else if (c == '"')
                {
                    sb.Append('\\', backslashes * 2 + 1);
                    sb.Append('"');
                    backslashes = 0;
                }
                else
                {
                    if (backslashes > 0)
                    {
                        sb.Append('\\', backslashes);
                        backslashes = 0;
                    }
                    sb.Append(c);
                }
            }
            if (backslashes > 0)
            {
                sb.Append('\\', backslashes * 2);
            }
            sb.Append('"');
            return sb.ToString();
        }

        [STAThread]
        private static int Main(string[] args)
        {
            string rootDir = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\', '/');
            string normalized = rootDir.Replace('\\', '/');

            if (normalized.IndexOf("/Temp/Rar$", StringComparison.OrdinalIgnoreCase) >= 0 ||
                normalized.IndexOf("/Temp/360zip", StringComparison.OrdinalIgnoreCase) >= 0 ||
                normalized.IndexOf("/Temp/7z", StringComparison.OrdinalIgnoreCase) >= 0 ||
                normalized.IndexOf("/Temp/Temp1_", StringComparison.OrdinalIgnoreCase) >= 0)
            {
                MessageBox.Show(
                    "请先将压缩包完整解压到普通文件夹，再运行 QQSpeedAutoScript.exe！\n\nPlease unzip the archive to a normal folder before launching QQSpeedAutoScript.exe.",
                    "QQSpeedAutoScript",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Warning
                );
                return 1;
            }

            string[] candidates = new[]
            {
                Path.Combine(rootDir, "toolkit", "WebApp", "QQSpeedAutoScript.exe"),
                Path.Combine(rootDir, "webapp", "dist", "win-unpacked", "QQSpeedAutoScript.exe"),
            };

            // Apply any staged Electron app.asar hot-update before launching Electron
            try
            {
                string resourcesDir = Path.Combine(rootDir, "toolkit", "WebApp", "resources");
                string stagedAsar = Path.Combine(resourcesDir, "app.asar.new");
                string targetAsar = Path.Combine(resourcesDir, "app.asar");
                string oldAsar = Path.Combine(resourcesDir, "app.asar.old");
                if (File.Exists(oldAsar))
                {
                    try { File.Delete(oldAsar); } catch { }
                }
                if (File.Exists(stagedAsar))
                {
                    if (File.Exists(targetAsar))
                    {
                        File.Replace(stagedAsar, targetAsar, oldAsar);
                        try { File.Delete(oldAsar); } catch { }
                    }
                    else
                    {
                        File.Move(stagedAsar, targetAsar);
                    }
                }
            }
            catch
            {
                // Non-fatal: if another instance already holds app.asar, continue launching
            }

            string targetExe = null;
            foreach (string candidate in candidates)
            {
                if (File.Exists(candidate))
                {
                    targetExe = candidate;
                    break;
                }
            }

            if (targetExe == null)
            {
                MessageBox.Show(
                    "未找到桌面端运行文件：toolkit\\WebApp\\QQSpeedAutoScript.exe\n请确认压缩包已完整解压，或重新下载发行版。",
                    "QQSpeedAutoScript",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error
                );
                return 1;
            }

            var argBuilder = new StringBuilder();
            for (int i = 0; i < args.Length; i++)
            {
                if (i > 0) argBuilder.Append(' ');
                argBuilder.Append(QuoteArg(args[i]));
            }

            var psi = new ProcessStartInfo
            {
                FileName = targetExe,
                Arguments = argBuilder.ToString(),
                WorkingDirectory = rootDir,
                UseShellExecute = false,
            };

            try
            {
                Process.Start(psi);
                return 0;
            }
            catch (Exception ex)
            {
                MessageBox.Show(
                    "启动 QQSpeedAutoScript 失败：\n" + ex.Message,
                    "QQSpeedAutoScript",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error
                );
                return 1;
            }
        }
    }
}
